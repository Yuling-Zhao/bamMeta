"""
test_utils.py - Unit tests for bammeta.utils
"""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bammeta.utils import ensure_dir, merge_beds, run_cmd, sample_name, sort_bed


# ---------------------------------------------------------------------------
# sample_name
# ---------------------------------------------------------------------------

def test_sample_name_plain():
    assert sample_name("sample1.bam") == "sample1"


def test_sample_name_path():
    assert sample_name(Path("/data/processed/my_sample.filtered.bam")) == "my_sample.filtered"


# ---------------------------------------------------------------------------
# ensure_dir
# ---------------------------------------------------------------------------

def test_ensure_dir_creates(tmp_path):
    new_dir = tmp_path / "a" / "b" / "c"
    result = ensure_dir(new_dir)
    assert result.is_dir()
    assert result == new_dir


def test_ensure_dir_idempotent(tmp_path):
    ensure_dir(tmp_path)  # already exists – should not raise
    assert tmp_path.is_dir()


# ---------------------------------------------------------------------------
# run_cmd
# ---------------------------------------------------------------------------

def test_run_cmd_success():
    result = run_cmd(["echo", "hello"])
    assert result.returncode == 0
    assert "hello" in result.stdout


def test_run_cmd_failure_raises():
    with pytest.raises(subprocess.CalledProcessError):
        run_cmd(["false"])


def test_run_cmd_no_raise_on_failure():
    result = run_cmd(["false"], check=False)
    assert result.returncode != 0


# ---------------------------------------------------------------------------
# sort_bed / merge_beds (integration, requires sort and bedtools)
# ---------------------------------------------------------------------------

BED_CONTENT_A = "chr1\t100\t200\nchr1\t300\t400\n"
BED_CONTENT_B = "chr1\t150\t250\nchr2\t500\t600\n"


def test_sort_bed(tmp_path):
    unsorted = tmp_path / "unsorted.bed"
    unsorted.write_text("chr1\t300\t400\nchr1\t100\t200\n")
    sorted_out = tmp_path / "sorted.bed"
    result = sort_bed(unsorted, sorted_out)
    lines = result.read_text().splitlines()
    starts = [int(l.split("\t")[1]) for l in lines if l]
    assert starts == sorted(starts)


@pytest.mark.skipif(
    subprocess.run(["which", "bedtools"], capture_output=True).returncode != 0,
    reason="bedtools not available",
)
def test_merge_beds(tmp_path):
    bed_a = tmp_path / "a.bed"
    bed_b = tmp_path / "b.bed"
    bed_a.write_text(BED_CONTENT_A)
    bed_b.write_text(BED_CONTENT_B)
    merged = tmp_path / "merged.bed"
    result = merge_beds([bed_a, bed_b], merged)
    assert result.exists()
    lines = [l for l in result.read_text().splitlines() if l]
    # chr1:100-200 + chr1:150-250 → chr1:100-250; chr1:300-400; chr2:500-600
    assert len(lines) == 3
