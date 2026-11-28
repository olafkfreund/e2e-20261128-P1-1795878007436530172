# Criterion (AC#4, python -m wordfreq CLI behaviour):
# Verify `python -m wordfreq` run as a subprocess reads stdin, prints ranked TSV,
# and exits 2 on a missing file.
#
# Target: wordfreq/cli.py::main
# Import root: wordfreq

import subprocess
import sys

import pytest


def _run_cli(args, stdin_text=""):
    return subprocess.run(
        [sys.executable, "-m", "wordfreq", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_cli_stdin_input_exits_zero():
    result = _run_cli([], stdin_text="the cat the dog the end\n")
    assert result.returncode == 0


def test_cli_stdin_input_prints_ranked_tsv_most_frequent_first():
    result = _run_cli([], stdin_text="cat dog the the the cat\n")
    rows = [line.split("\t") for line in result.stdout.splitlines() if line.strip()]
    words = [row[0] for row in rows]
    assert words[0] == "the"


def test_cli_stdin_input_prints_tab_separated_rows():
    result = _run_cli([], stdin_text="the cat the\n")
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert all("\t" in line for line in lines)


def test_cli_missing_file_exits_2(tmp_path):
    missing = tmp_path / "does_not_exist.txt"
    result = _run_cli([str(missing)])
    assert result.returncode == 2
