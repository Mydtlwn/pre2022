# -*- coding: utf-8 -*-
"""Pathogen configuration interface (1.6.0).

Built-in configs live in ``analyzer/pathogens/``:

* ``sars_cov_2.yaml`` - the ACTIVE default configuration (SARS-CoV-2).
* ``sars.yaml`` and ``mers.yaml`` - reserved interfaces with empty values;
  selecting them without a complete configuration raises
  ``PathogenConfigError`` instead of silently running a partial analyzer.

Other pathogens are supported by creating a YAML/JSON config in a custom
``--pathogen-dir`` or by passing ``--pathogen-config <path-or-url>``.  A
config or its reference FASTA may be a local path, a ``file://`` URL, or an
http(s)/CDN URL.  Before a config is activated it is validated: reserved or
empty configs fail with a clear message listing the missing/empty fields.
"""
import json
import os
import re

from core.io_utils import load_reference, read_source_text

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "pathogens")
BUILTIN_FILES = {
    "sars": "sars.yaml",
    "sars_cov_2": "sars_cov_2.yaml",
    "mers": "mers.yaml",
}
# Backward-compatible alias used by earlier releases and tests.
PATHOGEN_FILES = BUILTIN_FILES
DEFAULT_PATHOGEN = "sars_cov_2"
CONFIG_EXTENSIONS = (".yaml", ".yml", ".json")

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_URL_RE = re.compile(r"^https?://", re.I)
_FASTA_SUFFIXES = (".fasta", ".fa", ".fna", ".fas", ".ffn", ".frn",
                   ".fasta.gz", ".fa.gz")


class PathogenConfigError(ValueError):
    """Raised when a pathogen config is missing, empty or unusable."""


def is_url(source):
    return bool(_URL_RE.match(str(source or "")))


def _safe_name(name):
    s = str(name or "").strip()
    if not s or s in (".", "..") or not _NAME_RE.match(s):
        raise PathogenConfigError(
            '非法病原体名称 "%s"：只允许字母、数字、点、下划线和连字符。'
            % (name,))
    return s


def _display_path(source):
    s = str(source)
    if is_url(s) or s.startswith("file://"):
        return s
    try:
        absolute = os.path.abspath(os.path.expanduser(s))
        rel = os.path.relpath(absolute, os.path.dirname(CONFIG_DIR))
        return absolute if rel.startswith("..") else rel
    except Exception:
        return s


def _looks_like_config_path(value):
    s = str(value or "").strip()
    if not s:
        return False
    if is_url(s) or s.startswith("file://"):
        return True
    if os.path.isfile(os.path.expanduser(s)):
        return True
    return s.lower().endswith(CONFIG_EXTENSIONS)


def _find_config_file(name, config_dir=None):
    """Find ``name`` in custom dir first, then the built-in pathogens dir."""
    candidates = ([BUILTIN_FILES[name]] if name in BUILTIN_FILES else
                  [name + ext for ext in CONFIG_EXTENSIONS])
    dirs = []
    if config_dir:
        dirs.append(os.path.abspath(os.path.expanduser(str(config_dir))))
    builtin = os.path.abspath(CONFIG_DIR)
    if builtin not in dirs:
        dirs.append(builtin)
    for d in dirs:
        for fn in candidates:
            path = os.path.join(d, fn)
            if os.path.isfile(path):
                return path
    # Case-insensitive match (useful on case-sensitive filesystems).
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in CONFIG_EXTENSIONS and stem.lower() == name.lower():
                return os.path.join(d, fn)
    return None


def _parse_config_text(text, source=None):
    try:
        import yaml                       # PyYAML is a requirement
        doc = yaml.safe_load(text)
    except ImportError:
        from agent_chat.profiles import mini_yaml
        doc = mini_yaml(text)
    except Exception as exc:
        raise PathogenConfigError("无法解析病原体配置 %s: %s" %
                                  (source or "<text>", exc))
    if doc is None:
        doc = {}
    if not isinstance(doc, dict):
        raise PathogenConfigError("病原体配置必须是键值对象: %s" %
                                  (source or "<text>",))
    return doc


def load_yaml_file(path):
    """Load YAML/JSON from a local path, file:// URL or http(s)/CDN URL."""
    try:
        text = read_source_text(path)
    except Exception as exc:
        raise PathogenConfigError("无法读取病原体配置 %s: %s" % (path, exc))
    return _parse_config_text(text, path)


def _empty(value):
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) == 0
    return False


def _positive_int(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def _number(value, lo=0.0, hi=1.0):
    if isinstance(value, bool) or value is None:
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if lo <= v <= hi else None


def _letter_list(value):
    if not isinstance(value, (list, tuple)) or not value:
        return None
    out = []
    for x in value:
        if not isinstance(x, str) or len(x.strip()) != 1:
            return None
        out.append(x.strip().upper())
    return out


class PathogenProfile:
    """Read-only view over one pathogen YAML/JSON config."""

    def __init__(self, name, doc, path=None):
        self.name = str(name or "")
        self.doc = doc or {}
        self.path = path
        d = self.doc
        self.filled = bool(d.get("filled", False))
        self.status = d.get("status", "") or ""
        self.pending_user_content = bool(d.get("pending_user_content", False))
        self.reference = d.get("reference", "") or ""
        self.reference_fasta = (d.get("reference_fasta") or
                                d.get("reference_path") or
                                d.get("reference_url") or
                                d.get("reference_file") or "")
        self.genome_length = d.get("genome_length")
        self.max_position = d.get("max_position")
        self.token_shape = d.get("token_shape", "") or ""
        self.alphabet = list(d.get("nucleotide_alphabet") or [])
        conf = d.get("confusion_rules") or {}
        self.confusion_rules = conf if isinstance(conf, dict) else {}
        self.stable_letters = list(self.confusion_rules.get("stable_letters") or [])
        self.easy_confusion = list(self.confusion_rules.get("easy_confusion") or [])
        self.stable_similarity = _number(
            self.confusion_rules.get("stable_similarity"))
        self.easy_confusion_similarity = _number(
            self.confusion_rules.get("easy_confusion_similarity"))
        self.identical_similarity = _number(
            self.confusion_rules.get("identical_similarity"))
        self.five_digit_leading = list(d.get("five_digit_leading") or [])
        self.length_ranges = d.get("length_ranges") or {}
        self.length_priors = d.get("length_priors") or {}
        self.neighbour_rules = list(d.get("neighbour_rules") or [])
        self.spectrum = d.get("nucleotide_spectrum") or {}
        self.recurrent = d.get("recurrent_spike_mutations") or {}
        self.named_patterns = d.get("named_patterns") or {}
        self.objects = d.get("objects") or []

    def is_reserved(self):
        return not self.filled or str(self.status).lower() == "reserved"

    def reference_source(self):
        """Return a configured FASTA path/URL, if the config supplies one."""
        for value in (self.doc.get("reference_fasta"),
                      self.doc.get("reference_path"),
                      self.doc.get("reference_url"),
                      self.doc.get("reference_file")):
            if not _empty(value):
                return str(value).strip()
        ref = str(self.doc.get("reference") or "").strip()
        if not ref:
            return ""
        if is_url(ref) or ref.startswith("file://"):
            return ref
        expanded = os.path.expanduser(ref)
        if os.path.isfile(expanded) or ref.lower().endswith(_FASTA_SUFFIXES):
            return ref
        return ""

    def letter_similarity(self, expected, observed):
        """Similarity using this config's alphabet/confusion rules."""
        e, o = str(expected).upper(), str(observed).upper()
        if e == o:
            return (self.identical_similarity
                    if self.identical_similarity is not None else 1.0)
        easy = {str(x).upper() for x in self.easy_confusion}
        stable = {str(x).upper() for x in self.stable_letters}
        if e in easy and o in easy:
            return (self.easy_confusion_similarity
                    if self.easy_confusion_similarity is not None else 0.85)
        if e in stable or o in stable:
            return (self.stable_similarity
                    if self.stable_similarity is not None else 0.12)
        return 0.35

    def validate(self):
        """Return a list of human-readable problems; [] means usable."""
        d = self.doc
        if not isinstance(d, dict) or not d:
            return ["配置文件为空"]
        if self.is_reserved():
            return ["没有配置数据 (filled=false 或 status=reserved)"]

        issues = []
        if _empty(d.get("pathogen")):
            issues.append("属性为空或缺失: pathogen")
        if _empty(d.get("reference")) and not self.reference_source():
            issues.append("属性为空或缺失: reference（或 reference_fasta / "
                          "reference_path / reference_url）")

        glen = _positive_int(d.get("genome_length"))
        if glen is None:
            issues.append("属性无效或缺失: genome_length（需要正整数）")
        mpos = _positive_int(d.get("max_position"))
        if mpos is None:
            issues.append("属性无效或缺失: max_position（需要正整数）")
        if glen is not None and mpos is not None and mpos < glen:
            issues.append("max_position 不能小于 genome_length")

        for key in ("token_shape", "neighbour_rules", "theory_frequency_order",
                    "recurrent_spike_mutations", "named_patterns"):
            if key in d and _empty(d.get(key)):
                issues.append("属性为空: %s" % key)
        if _empty(d.get("token_shape")):
            # token_shape is required for format matching even if omitted.
            if "属性为空: token_shape" not in issues:
                issues.append("属性为空或缺失: token_shape")

        alphabet = _letter_list(d.get("nucleotide_alphabet"))
        if alphabet is None:
            issues.append("属性为空或缺失: nucleotide_alphabet"
                          "（需要单字母碱基列表，如 [T, C, A, G]）")
            alpha_set = set()
        else:
            if len(set(alphabet)) != len(alphabet):
                issues.append("nucleotide_alphabet 含重复字母")
            alpha_set = set(alphabet)

        conf = d.get("confusion_rules")
        if not isinstance(conf, dict) or not conf:
            issues.append("属性为空或缺失: confusion_rules")
        else:
            for key in ("stable_letters", "easy_confusion"):
                letters = _letter_list(conf.get(key))
                if letters is None:
                    issues.append("confusion_rules.%s 为空或缺失" % key)
                elif alpha_set and any(x not in alpha_set for x in letters):
                    issues.append("confusion_rules.%s 含不在 "
                                  "nucleotide_alphabet 中的字母" % key)
            for key in ("stable_similarity", "easy_confusion_similarity",
                        "identical_similarity"):
                if _number(conf.get(key)) is None:
                    issues.append("confusion_rules.%s 需要 0..1 数值" % key)

        if mpos is not None and mpos >= 10000:
            leading = d.get("five_digit_leading")
            if not isinstance(leading, (list, tuple)) or not leading:
                issues.append("属性为空或缺失: five_digit_leading"
                              "（max_position >= 10000 时必填）")
            else:
                for x in leading:
                    if not str(x).isdigit():
                        issues.append("five_digit_leading 只能包含数字位")
                        break

        max_digits = len(str(mpos)) if mpos is not None else 0
        if max_digits:
            lr = d.get("length_ranges")
            if not isinstance(lr, dict) or not lr:
                issues.append("属性为空或缺失: length_ranges")
            else:
                for length in range(1, max_digits + 1):
                    r = lr.get(str(length), lr.get(length))
                    if not isinstance(r, dict):
                        issues.append("length_ranges.%d 缺失" % length)
                        continue
                    mn = _positive_int(r.get("min"))
                    mx = _positive_int(r.get("max"))
                    if mn is None or mx is None or mx < mn:
                        issues.append("length_ranges.%d 需要有效的 min/max" %
                                      length)
            lp = d.get("length_priors")
            if not isinstance(lp, dict) or not lp:
                issues.append("属性为空或缺失: length_priors")
            else:
                vals = []
                for length in range(1, max_digits + 1):
                    v = lp.get(str(length), lp.get(length))
                    if v is None:
                        issues.append("length_priors.%d 缺失" % length)
                        continue
                    fv = _number(v, lo=0.0, hi=float("inf"))
                    if fv is None:
                        issues.append("length_priors.%d 需要非负数值" % length)
                    else:
                        vals.append(fv)
                if vals and max(vals) <= 0:
                    issues.append("length_priors 至少需要一个正数")

        spectrum = d.get("nucleotide_spectrum")
        if not isinstance(spectrum, dict) or not spectrum:
            issues.append("属性为空或缺失: nucleotide_spectrum")
        else:
            for key, val in spectrum.items():
                if not isinstance(val, dict):
                    issues.append("nucleotide_spectrum.%s 需要包含 relative"
                                  % key)
                    continue
                rel = _number(val.get("relative"), lo=0.0, hi=float("inf"))
                if rel is None:
                    issues.append("nucleotide_spectrum.%s.relative 需要非负数值"
                                  % key)
        for key in ("reference_fasta", "reference_path", "reference_url"):
            if key in d and _empty(d.get(key)):
                issues.append("属性为空: %s" % key)
        return issues

    def ensure_usable(self):
        issues = self.validate()
        if not issues:
            return self
        if self.is_reserved():
            raise PathogenConfigError(
                '病原体 "%s" 没有配置数据：%s 的配置为空或未填写'
                '（filled=%s, status=%s）。请手动创建并填写配置文件，'
                '或使用命令行 `--create-pathogen %s --pathogen-dir <目录>` '
                '生成模板，也可用 `--pathogen-config <本地路径或CDN URL>` '
                '提交完整配置。' %
                (self.name, self.path or "<unknown>", self.filled,
                 self.status or "unknown", self.name or "NAME"))
        raise PathogenConfigError(
            '病原体 "%s" 的配置不能用于判定（%s）：%s。'
            '请手动编辑配置文件补全，或使用命令行 `--create-pathogen %s` '
            '生成模板 / `--pathogen-config <本地路径或CDN URL>` 提交完整配置。'
            % (self.name, self.path or "<unknown>",
               "；".join(issues), self.name or "NAME"))

    def length_prior(self, length):
        return float(self.length_priors.get(str(length), 0.0))

    def length_range(self, length):
        r = self.length_ranges.get(str(length))
        if isinstance(r, dict):
            lo = _positive_int(r.get("min"))
            hi = _positive_int(r.get("max"))
            return lo, hi
        if isinstance(r, (list, tuple)) and len(r) == 2:
            return _positive_int(r[0]), _positive_int(r[1])
        return None, None

    def spectrum_relative(self, ref, alt):
        v = self.spectrum.get("%sto%s" % (str(ref).upper(), str(alt).upper()))
        if isinstance(v, dict):
            rel = _number(v.get("relative"), lo=0.0, hi=float("inf"))
            return float(rel) if rel is not None else 0.0
        return 0.0

    def summary(self):
        issues = self.validate()
        return {"name": self.name, "status": self.status,
                "filled": self.filled, "path": self.path,
                "pending_user_content": self.pending_user_content,
                "genome_length": self.genome_length,
                "alphabet": self.alphabet,
                "spectrum_entries": len(self.spectrum),
                "recurrent_tokens": len(self.recurrent),
                "config_objects": len(self.objects),
                "reserved": self.is_reserved(),
                "usable": not issues,
                "issues": issues}


def available_pathogens(config_dir=None):
    """List config stems found in ``config_dir`` (default: built-ins)."""
    d = os.path.abspath(os.path.expanduser(str(config_dir or CONFIG_DIR)))
    if not os.path.isdir(d):
        return []
    stems = set()
    for fn in os.listdir(d):
        if not os.path.isfile(os.path.join(d, fn)):
            continue
        stem, ext = os.path.splitext(fn)
        if ext.lower() in CONFIG_EXTENSIONS:
            stems.add(stem)
    return sorted(stems)


def load_pathogen(name=DEFAULT_PATHOGEN, config_dir=None, config_path=None,
                  validate=True):
    """Load one pathogen config; validate it before it can be used.

    Resolution order:
      1. explicit ``config_path`` (local path, file://, or http(s)/CDN URL);
      2. ``name`` itself if it looks like a config path/URL;
      3. ``<name>.yaml/.yml/.json`` in ``config_dir``, then built-in dir.

    With ``validate=True`` (default), reserved/empty/incomplete configs raise
    ``PathogenConfigError`` with an actionable message.
    """
    source = None
    safe = None
    if config_path is not None:
        source = str(config_path).strip()
        if not (_looks_like_config_path(source) or
                os.path.isfile(os.path.expanduser(source))):
            raise PathogenConfigError(
                "找不到病原体配置文件: %s。请检查路径/URL，或使用 "
                "`--create-pathogen <名称>` 创建配置。" % source)
    elif _looks_like_config_path(name):
        source = str(name).strip()
    else:
        safe = _safe_name(name)
        source = _find_config_file(safe, config_dir)
        if source is None:
            hint_dir = os.path.expanduser(str(config_dir or CONFIG_DIR))
            raise PathogenConfigError(
                '未找到病原体 "%s" 的配置文件（目录: %s）。请手动创建 '
                '%s.yaml，或使用命令行 `--create-pathogen %s --pathogen-dir '
                '<目录>` 生成模板，也可用 `--pathogen-config <本地路径或CDN URL>` '
                '提供配置。' % (name, hint_dir, safe, safe))
    doc = load_yaml_file(source)
    pname = str(doc.get("pathogen") or safe or "").strip()
    if not pname:
        base = os.path.basename(str(source).split("?", 1)[0])
        pname = os.path.splitext(base)[0] or "custom"
    profile = PathogenProfile(pname, doc, path=_display_path(source))
    if validate:
        profile.ensure_usable()
    return profile


def describe_all(config_dir=None):
    """Reporting only: inspect configs without activating or validating hard."""
    out = {}
    for name in available_pathogens(config_dir):
        try:
            p = load_pathogen(name, config_dir=config_dir, validate=False)
            out[name] = p.summary()
        except PathogenConfigError as exc:
            out[name] = {"name": name, "status": "", "filled": False,
                         "path": None, "pending_user_content": False,
                         "genome_length": None, "alphabet": [],
                         "spectrum_entries": 0, "recurrent_tokens": 0,
                         "config_objects": 0, "reserved": True,
                         "usable": False, "issues": [str(exc)]}
    return out


def _dump_yaml(doc, header=""):
    try:
        import yaml
        body = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True,
                              default_flow_style=False)
    except ImportError:
        body = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    return (header.rstrip() + "\n\n" if header.strip() else "") + body


def create_pathogen_config(name, config_dir=None, target_path=None,
                           reference_fasta=None, force=False):
    """Create a new pathogen config template and return its local path.

    ``name`` may be any safe identifier; this is not limited to the three
    built-in pathogens.  ``reference_fasta`` may be a local FASTA path or an
    http(s)/CDN URL; when it can be read, genome_length and max_position are
    pre-filled from its sequence length.  The template starts with
    ``filled: false``; the caller must fill the empty fields and set
    ``filled: true`` / ``status: active`` before using it for decisions.
    """
    safe = _safe_name(name)
    if target_path is not None:
        target = os.path.expanduser(str(target_path).strip())
        if is_url(target) or target.startswith("file://"):
            raise PathogenConfigError(
                "创建配置文件只支持本地目标路径；CDN URL 可用 "
                "--pathogen-config 直接加载。")
        if not target.lower().endswith(CONFIG_EXTENSIONS):
            target += ".yaml"
        parent = os.path.dirname(os.path.abspath(target))
    else:
        parent = os.path.abspath(os.path.expanduser(
            str(config_dir or CONFIG_DIR)))
        target = os.path.join(parent, safe + ".yaml")
    if os.path.exists(target) and not force:
        raise PathogenConfigError(
            "配置文件已存在: %s；如需覆盖请加 --force。" % target)
    os.makedirs(parent, exist_ok=True)

    ref = str(reference_fasta).strip() if reference_fasta else ""
    glen = None
    mpos = None
    if ref:
        try:
            seq = load_reference(ref)
            glen = len(seq)
            mpos = len(seq)
        except Exception:
            # Keep the path/URL in the template; the caller can fill sizes.
            glen = None
            mpos = None
    doc = {
        "pathogen": safe,
        "filled": False,
        "status": "draft",
        "pending_user_content": True,
        "user_notes": "",
        "reference": ref,
        "genome_length": glen,
        "max_position": mpos,
        "token_shape": "letter + digits + letter",
        "nucleotide_alphabet": [],
        "confusion_rules": {
            "stable_letters": [],
            "easy_confusion": [],
            "stable_similarity": None,
            "easy_confusion_similarity": None,
            "identical_similarity": None,
        },
        "five_digit_leading": [],
        "length_ranges": {},
        "length_priors": {},
        "theory_frequency_order": [],
        "neighbour_rules": [],
        "nucleotide_spectrum": {},
        "recurrent_spike_mutations": {},
        "named_patterns": {},
    }
    header = (
        "# Pathogen config template created by mutation_panel_ocr 1.6.0\n"
        "# Fill every empty field, set filled: true and status: active,\n"
        "# then run --check-pathogen to verify before analysis.\n"
        "# reference may be a local FASTA path or an http(s)/CDN URL;\n"
        "# explicit reference_fasta / reference_path / reference_url keys\n"
        "# are also accepted.\n"
    )
    with open(target, "w", encoding="utf-8") as f:
        f.write(_dump_yaml(doc, header))
    return target
