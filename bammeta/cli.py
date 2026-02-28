"""
cli.py - Command-line interface for bamMeta.

Usage examples
--------------
# Minimal (uses all defaults)
bammeta run sample1.bam sample2.bam sample3.bam

# Custom output directory and labels
bammeta run cond1_rep1.bam cond1_rep2.bam cond2_rep1.bam cond2_rep2.bam \
    --output-dir results/ \
    --labels cond1_r1 cond1_r2 cond2_r1 cond2_r2 \
    --normalization RPGC \
    --effective-genome-size 2407883318 \
    --seacr-mode stringent \
    --plot-type lines

# Show all options
bammeta run --help
"""

import argparse
import sys
from pathlib import Path
from typing import List

from .config import BamMetaConfig
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bammeta",
        description=(
            "bamMeta: CUT&Tag peak calling (SEACR) + metagene profiling (deeptools).\n"
            "Processes filtered BAM files → BedGraph/BigWig → SEACR peaks → "
            "unified peak set → computeMatrix → plotProfile."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # -----------------------------------------------------------------------
    # Sub-command: run
    # -----------------------------------------------------------------------
    run_p = sub.add_parser(
        "run",
        help="Run the full pipeline on a list of filtered BAM files.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    # Positional
    run_p.add_argument(
        "bam_files",
        nargs="+",
        metavar="BAM",
        help="Filtered BAM file paths (must have .bai index in the same directory).",
    )

    # Output
    run_p.add_argument(
        "-o", "--output-dir",
        default="bamMeta_output",
        metavar="DIR",
        help="Root directory for all outputs.",
    )
    run_p.add_argument(
        "--labels",
        nargs="*",
        default=None,
        metavar="LABEL",
        help="Sample labels for the profile plot legend (must match BAM order).",
    )

    # BAM conversion
    bam_grp = run_p.add_argument_group("BAM → BedGraph/BigWig")
    bam_grp.add_argument(
        "--normalization",
        default="RPGC",
        choices=["RPKM", "CPM", "BPM", "RPGC", "None"],
        help="Normalisation method for bamCoverage.",
    )
    bam_grp.add_argument(
        "--effective-genome-size",
        type=int,
        default=2407883318,
        metavar="INT",
        help="Effective genome size (RPGC normalisation only). Default: mm10.",
    )
    bam_grp.add_argument(
        "--bin-size",
        type=int,
        default=10,
        metavar="INT",
        help="Bin size (bp) for bamCoverage.",
    )
    bam_grp.add_argument(
        "--threads",
        type=int,
        default=8,
        metavar="INT",
        dest="number_of_processors",
        help="Number of CPU threads for deeptools.",
    )

    # SEACR
    seacr_grp = run_p.add_argument_group("SEACR peak calling")
    seacr_grp.add_argument(
        "--seacr-threshold",
        type=float,
        default=0.01,
        metavar="FLOAT",
        help="SEACR numeric FDR threshold (e.g. 0.01).",
    )
    seacr_grp.add_argument(
        "--seacr-mode",
        default="stringent",
        choices=["stringent", "non"],
        help="SEACR stringency mode.",
    )

    # computeMatrix
    mat_grp = run_p.add_argument_group("computeMatrix")
    mat_grp.add_argument(
        "--matrix-mode",
        default="reference-point",
        choices=["reference-point", "scale-regions"],
        help="deeptools computeMatrix mode.",
    )
    mat_grp.add_argument(
        "--reference-point",
        default="center",
        choices=["center", "TES", "TSS"],
        help="Reference point (reference-point mode only).",
    )
    mat_grp.add_argument(
        "--before",
        type=int,
        default=3000,
        metavar="INT",
        dest="before_region",
        help="bp upstream of reference point.",
    )
    mat_grp.add_argument(
        "--after",
        type=int,
        default=3000,
        metavar="INT",
        dest="after_region",
        help="bp downstream of reference point.",
    )

    # plotProfile
    plot_grp = run_p.add_argument_group("plotProfile")
    plot_grp.add_argument(
        "--plot-type",
        default="lines",
        choices=["lines", "fill", "se", "std", "overlapped_lines", "heatmap"],
        help="Plot type for plotProfile.",
    )
    plot_grp.add_argument(
        "--colors",
        nargs="*",
        default=None,
        metavar="HEX",
        help="Space-separated colour list (one per sample, hex or named).",
    )
    plot_grp.add_argument(
        "--per-group",
        action="store_true",
        help="Pass --perGroup to plotProfile.",
    )

    # Logging
    log_grp = run_p.add_argument_group("Logging")
    log_grp.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity.",
    )
    log_grp.add_argument(
        "--log-file",
        default="",
        metavar="FILE",
        help="Write log to this file (in addition to stdout).",
    )

    return parser


def main(argv: List[str] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        cfg = BamMetaConfig(
            normalization=args.normalization,
            effective_genome_size=args.effective_genome_size,
            bin_size=args.bin_size,
            seacr_threshold=args.seacr_threshold,
            seacr_mode=args.seacr_mode,
            matrix_mode=args.matrix_mode,
            reference_point=args.reference_point,
            before_region=args.before_region,
            after_region=args.after_region,
            plot_type=args.plot_type,
            colors=args.colors or ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"],
            per_group=args.per_group,
            output_dir=args.output_dir,
            log_level=args.log_level,
            log_file=args.log_file,
            number_of_processors=args.number_of_processors,
        )

        result = run_pipeline(
            bam_files=[Path(b) for b in args.bam_files],
            output_dir=args.output_dir,
            config=cfg,
            sample_labels=args.labels,
        )

        print("\nPipeline complete. Outputs:")
        for key, val in result.items():
            if isinstance(val, list):
                for v in val:
                    print(f"  [{key}] {v}")
            else:
                print(f"  [{key}] {val}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
