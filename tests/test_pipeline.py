"""
test_pipeline.py - Integration tests for bammeta.pipeline (mocked externals)
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bammeta.config import BamMetaConfig
from bammeta.pipeline import run_pipeline


CFG = BamMetaConfig(output_dir="")


@patch("bammeta.pipeline.plot_profile")
@patch("bammeta.pipeline.compute_matrix")
@patch("bammeta.pipeline.merge_beds")
@patch("bammeta.pipeline.call_peaks_seacr")
@patch("bammeta.pipeline.bam_to_bigwig")
@patch("bammeta.pipeline.bam_to_bedgraph")
def test_run_pipeline_returns_all_keys(
    mock_bg, mock_bw, mock_peaks, mock_merge, mock_matrix, mock_plot, tmp_path
):
    """All output keys must be present in the result dict."""
    # Wire up mocks to return plausible Paths
    mock_bg.side_effect = lambda b, d, cfg, **kw: Path(d) / f"{Path(b).stem}.bedgraph"
    mock_bw.side_effect = lambda b, d, cfg, **kw: Path(d) / f"{Path(b).stem}.bw"
    mock_peaks.side_effect = lambda bg, d, cfg: Path(d) / f"{bg.stem}.stringent.bed"
    mock_merge.return_value = tmp_path / "unified_peaks.bed"
    mock_matrix.return_value = tmp_path / "bamMeta_matrix.mat.gz"
    mock_plot.return_value = {
        "plot": tmp_path / "metagene_profile.png",
        "table": tmp_path / "metagene_profile.tab",
    }

    result = run_pipeline(
        bam_files=["cond_0h.bam", "cond_4h.bam"],
        output_dir=str(tmp_path),
        config=CFG,
        sample_labels=["0h", "4h"],
    )

    for key in ("bedgraphs", "bigwigs", "peaks", "unified_peaks", "matrix", "plot", "table"):
        assert key in result, f"Missing key: {key}"


@patch("bammeta.pipeline.plot_profile")
@patch("bammeta.pipeline.compute_matrix")
@patch("bammeta.pipeline.merge_beds")
@patch("bammeta.pipeline.call_peaks_seacr")
@patch("bammeta.pipeline.bam_to_bigwig")
@patch("bammeta.pipeline.bam_to_bedgraph")
def test_run_pipeline_sample_count(
    mock_bg, mock_bw, mock_peaks, mock_merge, mock_matrix, mock_plot, tmp_path
):
    """Number of bedgraphs/bigwigs/peaks == number of BAM inputs."""
    mock_bg.side_effect = lambda b, d, cfg, **kw: Path(d) / f"{Path(b).stem}.bedgraph"
    mock_bw.side_effect = lambda b, d, cfg, **kw: Path(d) / f"{Path(b).stem}.bw"
    mock_peaks.side_effect = lambda bg, d, cfg: Path(d) / f"{bg.stem}.stringent.bed"
    mock_merge.return_value = tmp_path / "unified.bed"
    mock_matrix.return_value = tmp_path / "m.mat.gz"
    mock_plot.return_value = {"plot": tmp_path / "p.png", "table": tmp_path / "t.tab"}

    bams = ["a.bam", "b.bam", "c.bam"]
    result = run_pipeline(bams, str(tmp_path), CFG)

    assert len(result["bedgraphs"]) == 3
    assert len(result["bigwigs"]) == 3
    assert len(result["peaks"]) == 3
