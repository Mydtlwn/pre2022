# -*- coding: utf-8 -*-
"""Stage 2: analyzers. Each layer answers one kind of biological question."""
from .base import Analyzer, AnalysisContext, AnalysisReport, Evidence, LayeredAnalyzer
from .sites import (AminoAcidSiteAnalyzer, NucleotideSiteAnalyzer,
                    spike_region, REGIONS)
from .residue_transition import ResidueTransitionAnalyzer, BLOSUM62
from .glycosylation import GlycosylationAnalyzer, sequon_starts
from .properties import ChargeAnalyzer, PropertiesAnalyzer
from .literal_evidence import LiteralEvidenceAnalyzer
from .site_literal import SiteLiteralAnalyzer, literal_profile


def default_analyzers():
    """Ordered layers: hard site checks first, then soft property evidence."""
    return LayeredAnalyzer([
        NucleotideSiteAnalyzer(),
        AminoAcidSiteAnalyzer(),
        ResidueTransitionAnalyzer(),
        GlycosylationAnalyzer(),
        ChargeAnalyzer(),
        PropertiesAnalyzer(),
        LiteralEvidenceAnalyzer(),
        SiteLiteralAnalyzer(),
    ])


__all__ = ["Analyzer", "AnalysisContext", "AnalysisReport", "Evidence",
           "LayeredAnalyzer", "default_analyzers", "AminoAcidSiteAnalyzer",
           "NucleotideSiteAnalyzer", "ResidueTransitionAnalyzer", "BLOSUM62",
           "GlycosylationAnalyzer", "sequon_starts", "ChargeAnalyzer",
           "PropertiesAnalyzer", "LiteralEvidenceAnalyzer",
           "SiteLiteralAnalyzer", "literal_profile",
           "spike_region", "REGIONS"]
