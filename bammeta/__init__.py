"""
bamMeta - CUT&Tag peak calling and metagene profile pipeline.

Processes filtered BAM files, calls peaks with SEACR (stringent, no control),
merges peaks across conditions, and generates metagene profiles with deeptools.
"""

__version__ = "0.1.0"
__author__ = "Yu-Ling Zhao"

from .pipeline import run_pipeline  # noqa: F401
