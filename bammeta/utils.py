"""
utils.py - Helper functions for file I/O, path management, and subprocess calls.
"""

import logging
import os
import subprocess
from pathlib import Path
from typing import Iterable, List, Union

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def setup_logging(level: str = "INFO", log_file: Union[str, None] = None) -> None:
    """Configure root logger for the package."""
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    handlers: List[logging.Handler] = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO),
                        format=fmt,
                        handlers=handlers)


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

def ensure_dir(path: Union[str, Path]) -> Path:
    """Create directory (and parents) if it does not exist; return Path."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def sample_name(bam_path: Union[str, Path]) -> str:
    """Derive a sample name from a BAM file path (stem without extension)."""
    return Path(bam_path).stem


# ---------------------------------------------------------------------------
# Subprocess wrapper
# ---------------------------------------------------------------------------

def run_cmd(cmd: Union[str, List[str]], *, cwd: Union[str, None] = None,
            env: Union[dict, None] = None, check: bool = True) -> subprocess.CompletedProcess:
    """
    Run an external command and stream stdout/stderr to the logger.

    Parameters
    ----------
    cmd:   Command string or list of arguments.
    cwd:   Working directory (optional).
    env:   Environment variables dict (optional; inherits current env if None).
    check: Raise CalledProcessError on non-zero exit if True.
    """
    if isinstance(cmd, str):
        cmd_str = cmd
        shell = True
    else:
        cmd_str = " ".join(str(c) for c in cmd)
        shell = False

    logger.info("Running: %s", cmd_str)
    result = subprocess.run(
        cmd,
        shell=shell,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        logger.debug("STDOUT:\n%s", result.stdout.strip())
    if result.stderr:
        logger.debug("STDERR:\n%s", result.stderr.strip())
    if check and result.returncode != 0:
        logger.error("Command failed (exit %d): %s", result.returncode, cmd_str)
        raise subprocess.CalledProcessError(result.returncode, cmd_str,
                                            result.stdout, result.stderr)
    return result


# ---------------------------------------------------------------------------
# BedGraph / BED file utilities
# ---------------------------------------------------------------------------

def sort_bed(bed_in: Union[str, Path], bed_out: Union[str, Path]) -> Path:
    """Sort a BED/BedGraph file by chromosome then start position."""
    cmd = f"sort -k1,1 -k2,2n {bed_in} > {bed_out}"
    run_cmd(cmd)
    return Path(bed_out)


def merge_beds(bed_files: Iterable[Union[str, Path]],
               merged_out: Union[str, Path]) -> Path:
    """
    Concatenate BED files, sort, and merge overlapping intervals.

    Requires bedtools to be available on PATH.
    """
    inputs = " ".join(str(f) for f in bed_files)
    tmp = str(merged_out) + ".tmp"
    run_cmd(f"cat {inputs} | sort -k1,1 -k2,2n > {tmp}")
    run_cmd(f"bedtools merge -i {tmp} > {merged_out}")
    os.remove(tmp)
    return Path(merged_out)


def check_tool(name: str) -> str:
    """Return full path of *name* or raise EnvironmentError if not found."""
    result = subprocess.run(["which", name], capture_output=True, text=True)
    if result.returncode != 0:
        raise EnvironmentError(
            f"Required tool '{name}' not found on PATH. "
            "Please install it and make sure it is accessible."
        )
    path = result.stdout.strip()
    logger.debug("Found %s at %s", name, path)
    return path
