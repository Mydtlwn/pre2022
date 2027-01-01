# -*- coding: utf-8 -*-
"""Layers 3b/3c: side-chain charge and other physicochemical properties.

These layers do not decide correctness on their own; they flag transitions
that are chemically unusual (a large charge jump, a huge volume change, a new
cysteine) so the voter can weigh them softly and the report can explain them.
"""
from .base import Analyzer, Evidence
from .sites import AA_TOKEN, spike_region

CHARGE = {"K": 1.0, "R": 1.0, "H": 0.1, "D": -1.0, "E": -1.0}
HYDROPATHY = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "Q": -3.5,
    "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9,
    "M": 1.9, "F": 2.8, "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9,
    "Y": -1.3, "V": 4.2,
}
VOLUME = {
    "A": 88.6, "R": 173.4, "N": 114.1, "D": 111.1, "C": 108.5,
    "Q": 143.8, "E": 138.4, "G": 60.1, "H": 153.2, "I": 166.7,
    "L": 166.7, "K": 168.6, "M": 162.9, "F": 189.9, "P": 112.7,
    "S": 89.0, "T": 116.1, "W": 227.8, "Y": 193.6, "V": 140.0,
}
AROMATIC = frozenset("FWY")
POLAR = frozenset("STNQHCYEDKR")
SPECIAL = {"C": "cysteine", "G": "glycine", "P": "proline"}


def charge_class(aa):
    c = CHARGE.get(aa, 0.0)
    return "basic" if c > 0 else "acidic" if c < 0 else "neutral"


class ChargeAnalyzer(Analyzer):
    name = "charge"
    layer = "charge"
    weight = 0.6

    def analyze(self, token, ctx):
        m = AA_TOKEN.match(token)
        if not m:
            return [], {}
        ref, alt = m.group(1), m.group(3)
        d = CHARGE.get(alt, 0.0) - CHARGE.get(ref, 0.0)
        facts = {
            "native_charge": CHARGE.get(ref, 0.0),
            "altered_charge": CHARGE.get(alt, 0.0),
            "charge_change": round(d, 2),
            "charge_class_change": f"{charge_class(ref)}->{charge_class(alt)}",
        }
        if abs(d) >= 1.9:
            ev = [Evidence(self.layer, -0.5,
                           f"large charge jump {d:+.1f}; uncommon for a single "
                           "OCR confusion, needs strong vote evidence")]
        elif abs(d) < 0.2:
            ev = [Evidence(self.layer, 0.3, "charge-neutral substitution")]
        else:
            ev = [Evidence(self.layer, 0.0, f"charge change {d:+.1f}")]
        return ev, facts


class PropertiesAnalyzer(Analyzer):
    name = "physicochemical_properties"
    layer = "other_properties"
    weight = 0.4

    def analyze(self, token, ctx):
        m = AA_TOKEN.match(token)
        if not m:
            return [], {}
        ref, pos, alt = m.group(1), int(m.group(2)), m.group(3)
        dh = HYDROPATHY[alt] - HYDROPATHY[ref]
        dv = VOLUME[alt] - VOLUME[ref]
        facts = {
            "hydropathy_native": HYDROPATHY[ref],
            "hydropathy_altered": HYDROPATHY[alt],
            "hydropathy_delta": round(dh, 2),
            "volume_delta": round(dv, 1),
            "aromatic_change": (alt in AROMATIC) - (ref in AROMATIC),
            "polar_change": (alt in POLAR) - (ref in POLAR),
            "special_residue_change": [SPECIAL[x] for x in (ref, alt)
                                      if x in SPECIAL],
            "region": spike_region(pos),
        }
        ev = []
        if abs(dh) > 3.0 or abs(dv) > 80:
            ev.append(Evidence(self.layer, -0.4,
                               "large hydropathy/volume jump; chemically unusual"))
        elif abs(dh) < 1.0 and abs(dv) < 30:
            ev.append(Evidence(self.layer, 0.3, "conservative substitution"))
        else:
            ev.append(Evidence(self.layer, 0.0, "moderate property change"))
        if "C" in (ref, alt) and ref != alt:
            ev.append(Evidence(self.layer, -0.2,
                               "cysteine gained or lost (disulfide risk)"))
        if any(alt in SPECIAL or ref in SPECIAL for _ in (0,)):
            ev.append(Evidence(self.layer, 0.0,
                               "special backbone residue involved"))
        return ev, facts
