"""
pipeline.py - End-to-end pipeline orchestrator for bamMeta.

Steps
-----
1. Per-sample: BAM → BedGraph (deeptools bamCoverage, RPGC-normalised)
2. Per-sample: BAM → BigWig  (deeptools bamCoverage, for computeMatrix)
3. Per-sample: SEACR peak calling (stringent, no control)
4. Unified peak set: concatenate + sort + merge all per-sample peak BEDs
5. deeptools computeMatrix over unified peaks (all BigWig tracks)
6. deeptools plotProfile → metagene PNG + data table
"""

import logging
from pathlib import Path
from typing import Dict, List, Union

from .config import BamMetaConfig
from .deeptools import bam_to_bigwig, compute_matrix, plot_profile
from .seacr import bam_to_bedgraph, call_peaks_seacr
from .utils import ensure_dir, merge_beds, sample_name, setup_logging

logger = logging.getLogger(__name__)


def run_pipeline(
    bam_files: List[Union[str, Path]],
    output_dir: Union[str, Path, None] = None,
    config: Union[BamMetaConfig, None] = None,
    sample_labels: Union[List[str], None] = None,
    genome_size: Union[int, None] = None,
) -> Dict[str, object]:
    """
    Run the full bamMeta pipeline on a list of filtered BAM files.

    Parameters
    ----------
    bam_files:      Ordered list of filtered BAM file paths.  Each BAM must
                    have a corresponding .bai index in the same directory.
    output_dir:     Root directory for all outputs.  Defaults to
                    config.output_dir if not supplied.
    config:         BamMetaConfig instance.  A default config is used when
                    None.
    sample_labels:  Human-readable labels corresponding to *bam_files* (used
                    in the profile plot legend).  Derived from BAM file stems
                    when not provided.
    genome_size:    Effective genome size override; uses config value if None.

    Returns
    -------
    dict with keys:
        "bedgraphs"     – list of per-sample BedGraph Paths
        "bigwigs"       – list of per-sample BigWig Paths
        "peaks"         – list of per-sample SEACR peak BED Paths
        "unified_peaks" – Path to the merged peak BED
        "matrix"        – Path to the computeMatrix .mat.gz file
        "plot"          – Path to the metagene profile PNG
        "table"         – Path to the plotProfile data table
    """
    # -----------------------------------------------------------------------
    # Setup
    # -----------------------------------------------------------------------
    if config is None:
        config = BamMetaConfig()
    if output_dir is None:
        output_dir = config.output_dir

    out = Path(output_dir)
    setup_logging(config.log_level, config.log_file or None)
    logger.info("=== bamMeta pipeline started ===")
    logger.info("Output directory: %s", out)
    logger.info("Samples (%d): %s", len(bam_files), [str(b) for b in bam_files])

    if sample_labels is None:
        sample_labels = [sample_name(b) for b in bam_files]

    ensure_dir(out)

    # -----------------------------------------------------------------------
    # Step 1 & 2: BAM → BedGraph and BigWig
    # -----------------------------------------------------------------------
    bg_dir = out / "bedgraphs"
    bw_dir = out / "bigwigs"
    bedgraphs: List[Path] = []
    bigwigs: List[Path] = []

    for bam in bam_files:
        logger.info("--- BAM conversion: %s", bam)
        bg = bam_to_bedgraph(bam, bg_dir, config, genome_size=genome_size)
        bw = bam_to_bigwig(bam, bw_dir, config, genome_size=genome_size)
        bedgraphs.append(bg)
        bigwigs.append(bw)

    # -----------------------------------------------------------------------
    # Step 3: SEACR peak calling (per sample)
    # -----------------------------------------------------------------------
    peak_dir = out / "peaks"
    peaks: List[Path] = []

    for bg in bedgraphs:
        logger.info("--- SEACR: %s", bg)
        peak = call_peaks_seacr(bg, peak_dir, config)
        peaks.append(peak)

    # -----------------------------------------------------------------------
    # Step 4: Merge all peaks into a unified set
    # -----------------------------------------------------------------------
    unified_peaks = out / "unified_peaks" / "unified_peaks.bed"
    ensure_dir(unified_peaks.parent)
    logger.info("--- Merging %d peak files into unified set", len(peaks))
    merge_beds(peaks, unified_peaks)
    logger.info("Unified peaks: %s", unified_peaks)

    # -----------------------------------------------------------------------
    # Step 5: computeMatrix over unified peaks
    # -----------------------------------------------------------------------
    matrix_dir = out / "matrix"
    logger.info("--- deeptools computeMatrix")
    matrix = compute_matrix(
        bigwig_files=bigwigs,
        regions_bed=unified_peaks,
        out_dir=matrix_dir,
        config=config,
        matrix_name="bamMeta_matrix",
    )

    # -----------------------------------------------------------------------
    # Step 6: plotProfile
    # -----------------------------------------------------------------------
    plot_dir = out / "plots"
    logger.info("--- deeptools plotProfile")
    plot_result = plot_profile(
        matrix=matrix,
        out_dir=plot_dir,
        config=config,
        sample_labels=sample_labels,
        plot_name="metagene_profile",
    )

    logger.info("=== bamMeta pipeline complete ===")

    return {
        "bedgraphs": bedgraphs,
        "bigwigs": bigwigs,
        "peaks": peaks,
        "unified_peaks": unified_peaks,
        "matrix": matrix,
        "plot": plot_result["plot"],
        "table": plot_result["table"],
    }
