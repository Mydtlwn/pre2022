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
from .pathogens import (PathogenProfile, PathogenConfigError,
                        available_pathogens, load_pathogen, describe_all,
                        create_pathogen_config, DEFAULT_PATHOGEN,
                        PATHOGEN_FILES)
from .pathogen_format import PathogenFormatAnalyzer
from .notes_v1 import NotesV1Analyzer


def default_analyzers(pathogen=None, notes=None):
    """Ordered layers: hard site checks first, then soft property evidence.

    ``pathogen`` is optional: when a PathogenProfile is supplied, the
    reserved pathogen format layer is appended.  With no argument the eight
    layers stay exactly as in 1.4.0.
    """
    layers = LayeredAnalyzer([
        NucleotideSiteAnalyzer(),
        AminoAcidSiteAnalyzer(),
        ResidueTransitionAnalyzer(),
        GlycosylationAnalyzer(),
        ChargeAnalyzer(),
        PropertiesAnalyzer(),
        LiteralEvidenceAnalyzer(),
        SiteLiteralAnalyzer(),
    ])
    if pathogen is not None:
        layers.add(PathogenFormatAnalyzer(pathogen))
    if notes is not None:
        layers.add(NotesV1Analyzer())
    return layers


__all__ = ["Analyzer", "AnalysisContext", "AnalysisReport", "Evidence",
           "LayeredAnalyzer", "default_analyzers", "AminoAcidSiteAnalyzer",
           "NucleotideSiteAnalyzer", "ResidueTransitionAnalyzer", "BLOSUM62",
           "GlycosylationAnalyzer", "sequon_starts", "ChargeAnalyzer",
           "PropertiesAnalyzer", "LiteralEvidenceAnalyzer",
           "SiteLiteralAnalyzer", "literal_profile",
           "spike_region", "REGIONS", "PathogenProfile",
           "available_pathogens", "load_pathogen", "describe_all",
           "PathogenConfigError", "create_pathogen_config",
           "DEFAULT_PATHOGEN", "PATHOGEN_FILES", "PathogenFormatAnalyzer",
           "NotesV1Analyzer"]
