"""
deeptools.py - Wrappers for deeptools computeMatrix and plotProfile.

After SEACR peak calling across all conditions, peaks are merged into a
single unified reference set, then deeptools generates per-sample signal
matrices and metagene profile plots.
"""

import logging
from pathlib import Path
from typing import Dict, List, Union

from .config import BamMetaConfig
from .utils import ensure_dir, run_cmd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# computeMatrix
# ---------------------------------------------------------------------------

def compute_matrix(
    bigwig_files: List[Union[str, Path]],
    regions_bed: Union[str, Path],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
    matrix_name: str = "matrix",
) -> Path:
    """
    Run deeptools computeMatrix to build a signal matrix over unified peaks.

    Parameters
    ----------
    bigwig_files:  Ordered list of per-sample bigWig files (one per condition/
                   replicate).  Produced alongside BedGraph by bamCoverage, or
                   generated separately with bam_to_bigwig().
    regions_bed:   Unified (merged) peak BED file used as the reference regions.
    out_dir:       Output directory.
    config:        BamMetaConfig with matrix parameters.
    matrix_name:   Stem of the output .mat.gz file.

    Returns
    -------
    Path to the .mat.gz matrix file.
    """
    ensure_dir(out_dir)
    mat_out = Path(out_dir) / f"{matrix_name}.mat.gz"

    bws = [str(b) for b in bigwig_files]

    cmd: List[str] = [
        "computeMatrix", config.matrix_mode,
        "--scoreFileName", *bws,
        "--regionsFileName", str(regions_bed),
        "--outFileName", str(mat_out),
        "--binSize", str(config.bin_size_matrix),
        "--numberOfProcessors", str(config.number_of_processors),
    ]

    if config.matrix_mode == "reference-point":
        cmd += [
            "--referencePoint", config.reference_point,
            "--beforeRegionStartLength", str(config.before_region),
            "--afterRegionStartLength", str(config.after_region),
        ]
    else:  # scale-regions
        cmd += [
            "--beforeRegionStartLength", str(config.before_region),
            "--afterRegionStartLength", str(config.after_region),
        ]

    run_cmd(cmd)
    logger.info("Matrix written: %s", mat_out)
    return mat_out


# ---------------------------------------------------------------------------
# plotProfile
# ---------------------------------------------------------------------------

def plot_profile(
    matrix: Union[str, Path],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
    sample_labels: Union[List[str], None] = None,
    plot_name: str = "metagene_profile",
) -> Dict[str, Path]:
    """
    Run deeptools plotProfile on a computeMatrix output.

    Parameters
    ----------
    matrix:        Path to .mat.gz produced by compute_matrix().
    out_dir:       Output directory for the plot and (optionally) data table.
    config:        BamMetaConfig with plotting parameters.
    sample_labels: Optional list of labels for each bigWig track; must match
                   the order used in compute_matrix().
    plot_name:     Stem for output files.

    Returns
    -------
    dict with keys "plot" (PNG path) and "table" (tab-separated data path).
    """
    ensure_dir(out_dir)
    plot_out = Path(out_dir) / f"{plot_name}.png"
    table_out = Path(out_dir) / f"{plot_name}.tab"

    cmd: List[str] = [
        "plotProfile",
        "--matrixFile", str(matrix),
        "--outFileName", str(plot_out),
        "--outFileNameData", str(table_out),
        "--plotType", config.plot_type,
    ]

    if config.colors:
        cmd += ["--colors"] + config.colors

    if sample_labels:
        cmd += ["--samplesLabel"] + sample_labels

    if config.per_group:
        cmd.append("--perGroup")

    run_cmd(cmd)
    logger.info("Profile plot written: %s", plot_out)
    return {"plot": plot_out, "table": table_out}


# ---------------------------------------------------------------------------
# BAM → BigWig helper (alternative to BedGraph when only bw is needed)
# ---------------------------------------------------------------------------

def bam_to_bigwig(
    bam: Union[str, Path],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
    genome_size: Union[int, None] = None,
) -> Path:
    """
    Convert a filtered BAM to a normalised BigWig using deeptools bamCoverage.

    Use this when you need BigWig files (e.g. for computeMatrix) independently
    of the SEACR BedGraph files.  The pipeline.py reuses BedGraph→BigWig
    conversion automatically; call this function only for standalone use.
    """
    from .utils import sample_name  # local import to avoid circular issues
    ensure_dir(out_dir)
    name = sample_name(bam)
    bw_out = Path(out_dir) / f"{name}.bw"

    eff_size = genome_size or config.effective_genome_size
    norm = config.normalization

    cmd: List[str] = [
        "bamCoverage",
        "--bam", str(bam),
        "--outFileName", str(bw_out),
        "--outFileFormat", "bigwig",
        "--binSize", str(config.bin_size),
        "--normalizeUsing", norm,
        "--numberOfProcessors", str(config.number_of_processors),
    ]
    if norm == "RPGC":
        cmd += ["--effectiveGenomeSize", str(eff_size)]

    cmd += config.bam_extra_args
    run_cmd(cmd)
    logger.info("BigWig written: %s", bw_out)
    return bw_out
