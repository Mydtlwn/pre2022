# -*- coding: utf-8 -*-
"""Reserved analyzer interface for three pathogens (1.5.0).

Three YAML files live in ``analyzer/pathogens/``:

* ``sars_cov_2.yaml`` - the ACTIVE config with real content (the open-source
  regularity set compiled in 1.4.0; further user content is still pending).
* ``sars.yaml`` and ``mers.yaml`` - reserved interfaces, each with two
  objects whose attribute values are all empty strings.

The interface is deliberately independent of any concrete analyzer layer:
``PathogenFormatAnalyzer`` is the first consumer, others can be added later.
PyYAML is used when available; the package's standard-library YAML subset
parser is the fallback, so there is no new hard dependency.
"""
import os

CONFIG_DIR = os.path.dirname(os.path.abspath(__file__)) + "/pathogens"
PATHOGEN_FILES = {
    "sars": "sars.yaml",
    "sars_cov_2": "sars_cov_2.yaml",
    "mers": "mers.yaml",
}
DEFAULT_PATHOGEN = "sars_cov_2"


def load_yaml_file(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    try:
        import yaml                       # PyYAML is already a requirement
        return yaml.safe_load(text) or {}
    except ImportError:
        from agent_chat.profiles import mini_yaml   # standard-library fallback
        return mini_yaml(text)


class PathogenProfile:
    """Read-only view over one pathogen YAML file."""

    def __init__(self, name, doc, path=None):
        self.name = name
        self.doc = doc or {}
        self.path = path
        d = self.doc
        self.filled = bool(d.get("filled", False))
        self.status = d.get("status", "")
        self.pending_user_content = bool(d.get("pending_user_content", False))
        self.reference = d.get("reference", "")
        self.genome_length = d.get("genome_length")
        self.max_position = d.get("max_position")
        self.alphabet = list(d.get("nucleotide_alphabet") or [])
        conf = d.get("confusion_rules") or {}
        self.stable_letters = list(conf.get("stable_letters") or [])
        self.easy_confusion = list(conf.get("easy_confusion") or [])
        self.five_digit_leading = list(d.get("five_digit_leading") or [])
        self.length_ranges = d.get("length_ranges") or {}
        self.length_priors = d.get("length_priors") or {}
        self.neighbour_rules = list(d.get("neighbour_rules") or [])
        self.spectrum = d.get("nucleotide_spectrum") or {}
        self.recurrent = d.get("recurrent_spike_mutations") or {}
        self.named_patterns = d.get("named_patterns") or {}
        self.objects = d.get("objects") or []

    def is_reserved(self):
        return not self.filled or self.status == "reserved"

    def length_prior(self, length):
        return float(self.length_priors.get(str(length), 0.0))

    def length_range(self, length):
        r = self.length_ranges.get(str(length))
        if isinstance(r, dict):
            return r.get("min"), r.get("max")
        return None

    def spectrum_relative(self, ref, alt):
        v = self.spectrum.get(f"{ref}to{alt}")
        if isinstance(v, dict):
            return float(v.get("relative", 0.0))
        return 0.0

    def summary(self):
        return {"name": self.name, "status": self.status,
                "filled": self.filled, "path": self.path,
                "pending_user_content": self.pending_user_content,
                "genome_length": self.genome_length,
                "alphabet": self.alphabet,
                "spectrum_entries": len(self.spectrum),
                "recurrent_tokens": len(self.recurrent),
                "config_objects": len(self.objects),
                "reserved": self.is_reserved()}


def available_pathogens(config_dir=None):
    d = config_dir or CONFIG_DIR
    return [k for k, f in PATHOGEN_FILES.items()
            if os.path.isfile(os.path.join(d, f))]


def load_pathogen(name=DEFAULT_PATHOGEN, config_dir=None):
    """Load exactly one pathogen; unselected configs are never applied."""
    if name not in PATHOGEN_FILES:
        raise ValueError("unknown pathogen: %s (available: %s)" %
                         (name, ", ".join(PATHOGEN_FILES)))
    d = config_dir or CONFIG_DIR
    p = os.path.join(d, PATHOGEN_FILES[name])
    return PathogenProfile(name, load_yaml_file(p), os.path.relpath(
        p, os.path.dirname(CONFIG_DIR)))


def describe_all(config_dir=None):
    """Reporting only: load all three, do not activate any of them."""
    return {name: load_pathogen(name, config_dir).summary()
            for name in available_pathogens(config_dir)}
