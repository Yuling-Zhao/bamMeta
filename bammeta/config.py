"""
config.py - Default configuration values for bamMeta.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class BamMetaConfig:
    # -----------------------------------------------------------------------
    # BAM → BedGraph conversion (deeptools bamCoverage)
    # -----------------------------------------------------------------------
    normalization: str = "RPGC"          # RPKM | CPM | BPM | RPGC | None
    effective_genome_size: int = 2407883318  # mm10 default; set to 0 to auto
    bin_size: int = 10                   # bp bin size for bamCoverage
    bam_extra_args: List[str] = field(
        default_factory=lambda: ["--extendReads", "--ignoreDuplicates"]
    )

    # -----------------------------------------------------------------------
    # SEACR peak calling
    # -----------------------------------------------------------------------
    seacr_threshold: float = 0.01        # numeric FDR or "non"/"stringent"
    seacr_mode: str = "stringent"        # "stringent" | "non"
    seacr_control: str = "non"           # "non" (no control) | path to ctrl bedgraph

    # -----------------------------------------------------------------------
    # Peak merging
    # -----------------------------------------------------------------------
    merge_distance: int = 0              # bp gap allowed when merging; 0 = only overlaps

    # -----------------------------------------------------------------------
    # deeptools computeMatrix / plotProfile
    # -----------------------------------------------------------------------
    matrix_mode: str = "reference-point"  # "reference-point" | "scale-regions"
    reference_point: str = "center"       # center | TES | TSS (for reference-point)
    before_region: int = 3000             # bp upstream
    after_region: int = 3000              # bp downstream
    bin_size_matrix: int = 50             # bin size for computeMatrix
    number_of_processors: int = 8
    plot_type: str = "lines"              # lines | fill | se | std | overlapped_lines | heatmap
    colors: List[str] = field(
        default_factory=lambda: ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    )
    per_group: bool = False               # --perGroup flag in plotProfile

    # -----------------------------------------------------------------------
    # Output
    # -----------------------------------------------------------------------
    output_dir: str = "bamMeta_output"
    log_level: str = "INFO"
    log_file: str = ""                    # empty = log to stdout only
