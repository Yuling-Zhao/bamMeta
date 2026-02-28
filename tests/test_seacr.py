"""
test_seacr.py - Unit tests for bammeta.seacr (mocked external calls)
"""

from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

from bammeta.config import BamMetaConfig
from bammeta.seacr import bam_to_bedgraph, call_peaks_seacr, run_seacr_batch


CFG = BamMetaConfig()


# ---------------------------------------------------------------------------
# bam_to_bedgraph
# ---------------------------------------------------------------------------

@patch("bammeta.seacr.run_cmd")
def test_bam_to_bedgraph_output_path(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0)
    result = bam_to_bedgraph("sample1.bam", tmp_path, CFG)
    assert result == tmp_path / "sample1.bedgraph"


@patch("bammeta.seacr.run_cmd")
def test_bam_to_bedgraph_includes_normalization(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0)
    bam_to_bedgraph("s.bam", tmp_path, CFG)
    cmd = mock_run.call_args[0][0]
    assert "--normalizeUsing" in cmd
    assert "RPGC" in cmd


@patch("bammeta.seacr.run_cmd")
def test_bam_to_bedgraph_custom_genome_size(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0)
    bam_to_bedgraph("s.bam", tmp_path, CFG, genome_size=1234567)
    cmd = mock_run.call_args[0][0]
    assert "1234567" in cmd


# ---------------------------------------------------------------------------
# call_peaks_seacr
# ---------------------------------------------------------------------------

@patch("bammeta.seacr.run_cmd")
def test_call_peaks_seacr_missing_output_raises(mock_run, tmp_path):
    """SEACR ran but didn't produce expected output → FileNotFoundError."""
    mock_run.return_value = MagicMock(returncode=0)
    with pytest.raises(FileNotFoundError):
        call_peaks_seacr(tmp_path / "s.bedgraph", tmp_path, CFG)


@patch("bammeta.seacr.run_cmd")
def test_call_peaks_seacr_returns_path(mock_run, tmp_path):
    mock_run.return_value = MagicMock(returncode=0)
    # Create dummy output that SEACR would normally produce
    peak_file = tmp_path / "s.stringent.bed"
    peak_file.write_text("")
    result = call_peaks_seacr(tmp_path / "s.bedgraph", tmp_path, CFG)
    assert result == peak_file


# ---------------------------------------------------------------------------
# run_seacr_batch
# ---------------------------------------------------------------------------

@patch("bammeta.seacr.call_peaks_seacr")
@patch("bammeta.seacr.bam_to_bedgraph")
def test_run_seacr_batch_keys(mock_bg, mock_peaks, tmp_path):
    mock_bg.side_effect = lambda bam, d, cfg: Path(d) / f"{Path(bam).stem}.bedgraph"
    mock_peaks.side_effect = lambda bg, d, cfg: Path(d) / f"{bg.stem}.stringent.bed"

    bams = ["a.bam", "b.bam"]
    results = run_seacr_batch(bams, tmp_path, CFG)
    assert set(results.keys()) == {"a", "b"}
    for name, paths in results.items():
        assert "bedgraph" in paths
        assert "peaks" in paths
