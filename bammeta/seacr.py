"""
seacr.py - Wrappers for BAM → BedGraph conversion and SEACR peak calling.

Typical SEACR workflow (stringent, no control):
    1. deeptools bamCoverage  → per-sample normalised BedGraph
    2. SEACR.sh               → per-sample stringent peak BED
"""

import logging
from pathlib import Path
from typing import Dict, List, Union

from .config import BamMetaConfig
from .utils import ensure_dir, run_cmd, sample_name

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# BAM → BedGraph
# ---------------------------------------------------------------------------

def bam_to_bedgraph(
    bam: Union[str, Path],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
    genome_size: Union[int, None] = None,
) -> Path:
    """
    Convert a filtered BAM file to a normalised BedGraph using deeptools
    bamCoverage.

    Parameters
    ----------
    bam:          Path to the input filtered BAM file (must be indexed).
    out_dir:      Directory where the BedGraph will be written.
    config:       BamMetaConfig instance with conversion settings.
    genome_size:  Override effective genome size (uses config value if None).

    Returns
    -------
    Path to the output BedGraph file.
    """
    ensure_dir(out_dir)
    name = sample_name(bam)
    bg_out = Path(out_dir) / f"{name}.bedgraph"

    eff_size = genome_size or config.effective_genome_size
    norm = config.normalization

    cmd: List[str] = [
        "bamCoverage",
        "--bam", str(bam),
        "--outFileName", str(bg_out),
        "--outFileFormat", "bedgraph",
        "--binSize", str(config.bin_size),
        "--normalizeUsing", norm,
        "--numberOfProcessors", str(config.number_of_processors),
    ]
    if norm == "RPGC":
        cmd += ["--effectiveGenomeSize", str(eff_size)]

    cmd += config.bam_extra_args

    run_cmd(cmd)
    logger.info("BedGraph written: %s", bg_out)
    return bg_out


# ---------------------------------------------------------------------------
# SEACR peak calling
# ---------------------------------------------------------------------------

def call_peaks_seacr(
    bedgraph: Union[str, Path],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
    control_bedgraph: Union[str, Path, None] = None,
) -> Path:
    """
    Call peaks with SEACR for a single sample.

    Parameters
    ----------
    bedgraph:         Normalised BedGraph produced by bam_to_bedgraph().
    out_dir:          Output directory for SEACR results.
    config:           BamMetaConfig instance with SEACR settings.
    control_bedgraph: Path to control BedGraph; uses config.seacr_threshold
                      numeric mode when None.

    Returns
    -------
    Path to the SEACR ".stringent.bed" (or ".non.bed") output file.
    """
    ensure_dir(out_dir)
    name = sample_name(bedgraph)
    out_prefix = Path(out_dir) / name

    ctrl = str(control_bedgraph) if control_bedgraph else str(config.seacr_threshold)

    cmd: List[str] = [
        "bash", "SEACR.sh",
        str(bedgraph),
        ctrl,
        config.seacr_control,   # "non" (no IgG normalisation)
        config.seacr_mode,      # "stringent"
        str(out_prefix),
    ]
    run_cmd(cmd)

    peak_file = Path(f"{out_prefix}.{config.seacr_mode}.bed")
    if not peak_file.exists():
        raise FileNotFoundError(
            f"SEACR output not found: {peak_file}. "
            "Check that SEACR.sh is on PATH and the command completed successfully."
        )
    logger.info("SEACR peaks written: %s", peak_file)
    return peak_file


# ---------------------------------------------------------------------------
# Batch helpers
# ---------------------------------------------------------------------------

def run_seacr_batch(
    bam_files: List[Union[str, Path]],
    out_dir: Union[str, Path],
    config: BamMetaConfig,
) -> Dict[str, Dict[str, Path]]:
    """
    Run bam_to_bedgraph() + call_peaks_seacr() for every BAM in *bam_files*.

    Returns
    -------
    dict mapping sample name → {"bedgraph": Path, "peaks": Path}
    """
    ensure_dir(out_dir)
    bg_dir = Path(out_dir) / "bedgraphs"
    peak_dir = Path(out_dir) / "peaks"

    results: Dict[str, Dict[str, Path]] = {}
    for bam in bam_files:
        name = sample_name(bam)
        logger.info("Processing sample: %s", name)
        bg = bam_to_bedgraph(bam, bg_dir, config)
        peaks = call_peaks_seacr(bg, peak_dir, config)
        results[name] = {"bedgraph": bg, "peaks": peaks}

    return results
