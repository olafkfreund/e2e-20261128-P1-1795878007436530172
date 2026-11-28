"""Tests for the wordfreq package: counting, formatting, and the CLI surface."""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from wordfreq.cli import count_words, format_table, main

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_module(*args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    """Run `python -m wordfreq` from the repository root and capture its output."""
    return subprocess.run(
        [sys.executable, "-m", "wordfreq", *args],
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        cwd=REPO_ROOT,
        check=False,
    )


def feed_stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """Replace `sys.stdin` with an in-memory stream containing *text*."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))


def test_count_words_basic_ranking() -> None:
    text = "Apple banana apple, cherry! Banana apple."
    assert count_words(text) == [("apple", 3), ("banana", 2), ("cherry", 1)]


def test_format_table_tsv() -> None:
    assert format_table([("apple", 3), ("banana", 2)]) == "apple\t3\nbanana\t2"


def test_cli_top_and_min_len(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = tmp_path / "sample.txt"
    sample.write_text("to be or not to be that is the question", encoding="utf-8")
    rc = main([str(sample), "--min-len", "3", "--top", "2"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.strip().splitlines() == ["not\t1", "question\t1"]


# --- count_words: tokenisation, case, and filtering -------------------------


def test_count_words_tokens_are_ascii_alphanumeric() -> None:
    text = "don't re-use naïve café 42 x_y"
    assert count_words(text) == [
        ("42", 1),
        ("caf", 1),
        ("don", 1),
        ("na", 1),
        ("re", 1),
        ("t", 1),
        ("use", 1),
        ("ve", 1),
        ("x", 1),
        ("y", 1),
    ]


def test_count_words_lowercases_by_default() -> None:
    assert count_words("Hello HELLO hello") == [("hello", 3)]


def test_count_words_ignore_case_false_preserves_case() -> None:
    assert count_words("Hello HELLO hello", ignore_case=False) == [
        ("HELLO", 1),
        ("Hello", 1),
        ("hello", 1),
    ]


def test_count_words_min_len_filters_short_tokens() -> None:
    assert count_words("a an the cat at", min_len=3) == [("cat", 1), ("the", 1)]


def test_count_words_min_len_one_keeps_single_characters() -> None:
    assert count_words("a b a", min_len=1) == [("a", 2), ("b", 1)]


def test_count_words_empty_or_punctuation_only_returns_no_rows() -> None:
    assert count_words("") == []
    assert count_words("  !!! ?? --  ") == []


# --- count_words: tie-breaking and determinism ------------------------------


def test_count_words_ties_break_alphabetically() -> None:
    text = "pear apple mango apple pear mango zebra"
    assert count_words(text) == [
        ("apple", 2),
        ("mango", 2),
        ("pear", 2),
        ("zebra", 1),
    ]


def test_count_words_tie_order_ignores_input_order() -> None:
    forward = count_words("zebra mango apple")
    reverse = count_words("apple mango zebra")
    assert forward == reverse == [("apple", 1), ("mango", 1), ("zebra", 1)]


def test_count_words_is_repeatable() -> None:
    text = "one two three two one four"
    assert count_words(text) == count_words(text)


# --- count_words: top slicing and validation --------------------------------


def test_count_words_top_limits_rows() -> None:
    assert count_words("a a a b b c", top=2) == [("a", 3), ("b", 2)]


def test_count_words_top_zero_returns_no_rows() -> None:
    assert count_words("a a a b b c", top=0) == []


def test_count_words_top_larger_than_vocabulary_returns_all() -> None:
    assert count_words("a b", top=10) == [("a", 1), ("b", 1)]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"min_len": 0}, "min_len must be >= 1"),
        ({"min_len": -3}, "min_len must be >= 1"),
        ({"top": -1}, "top must be >= 0"),
    ],
    ids=["min-len-zero", "min-len-negative", "top-negative"],
)
def test_count_words_rejects_out_of_range_options(
    kwargs: dict[str, int], message: str
) -> None:
    with pytest.raises(ValueError, match=re.escape(message)):
        count_words("a b", **kwargs)


def test_count_words_accepts_boundary_options() -> None:
    assert count_words("a b", min_len=1, top=0) == []


# --- format_table -----------------------------------------------------------


def test_format_table_empty_returns_empty_string() -> None:
    assert format_table([]) == ""


def test_format_table_single_row_has_no_newline() -> None:
    assert format_table([("x", 1)]) == "x\t1"


# --- main: stdin and file input ---------------------------------------------


def test_main_reads_stdin_by_default(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "b a b\n")
    rc = main([])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == "b\t2\na\t1\n"
    assert captured.err == ""


def test_main_dash_path_reads_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "b a b\n")
    rc = main(["-"])
    assert rc == 0
    assert capsys.readouterr().out == "b\t2\na\t1\n"


def test_main_file_path_ignores_stdin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = tmp_path / "words.txt"
    sample.write_text("only file words", encoding="utf-8")
    feed_stdin(monkeypatch, "stdin should not appear")
    rc = main([str(sample)])
    assert rc == 0
    assert capsys.readouterr().out == "file\t1\nonly\t1\nwords\t1\n"


def test_main_case_sensitive_flag_preserves_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sample = tmp_path / "case.txt"
    sample.write_text("Apple apple APPLE", encoding="utf-8")

    assert main([str(sample)]) == 0
    assert capsys.readouterr().out == "apple\t3\n"

    assert main([str(sample), "--case-sensitive"]) == 0
    assert capsys.readouterr().out == "APPLE\t1\nApple\t1\napple\t1\n"


def test_main_top_option_limits_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "a a a b b c")
    assert main(["--top", "2"]) == 0
    assert capsys.readouterr().out == "a\t3\nb\t2\n"


def test_main_top_zero_succeeds_with_no_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "a a b")
    rc = main(["--top", "0"])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""


def test_main_min_len_option_filters_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "a an the cat at")
    assert main(["--min-len", "3"]) == 0
    assert capsys.readouterr().out == "cat\t1\nthe\t1\n"


# --- main: output termination -----------------------------------------------


def test_tsv_output_ends_with_single_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "apple apple banana banana banana")
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out == "banana\t3\napple\t2\n"
    assert out.endswith("\n")
    assert not out.endswith("\n\n")


def test_empty_tsv_output_writes_nothing(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "!!! ???")
    rc = main([])
    captured = capsys.readouterr()
    assert rc == 0
    assert captured.out == ""
    assert captured.err == ""


def test_json_output_is_array_and_ends_with_newline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "b a b")
    assert main(["--json"]) == 0
    out = capsys.readouterr().out
    assert out.endswith("\n")
    assert not out.endswith("\n\n")
    assert json.loads(out) == [
        {"word": "b", "count": 2},
        {"word": "a", "count": 1},
    ]


def test_json_empty_input_prints_empty_array(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "")
    assert main(["--json"]) == 0
    assert capsys.readouterr().out == "[]\n"


def test_json_top_zero_prints_empty_array(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "a b")
    assert main(["--json", "--top", "0"]) == 0
    assert capsys.readouterr().out == "[]\n"


def test_json_respects_case_sensitive(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed_stdin(monkeypatch, "Go go")
    assert main(["--json", "--case-sensitive"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {"word": "Go", "count": 1},
        {"word": "go", "count": 1},
    ]


# --- main: argument validation and errors -----------------------------------


@pytest.mark.parametrize(
    "argv",
    [
        ["--top", "-1"],
        ["--min-len", "0"],
        ["--min-len", "-2"],
        ["--top", "many"],
        ["--min-len", "x"],
        ["--no-such-option"],
    ],
    ids=[
        "top-negative",
        "min-len-zero",
        "min-len-negative",
        "top-not-int",
        "min-len-not-int",
        "unknown-option",
    ],
)
def test_invalid_arguments_exit_2_with_stderr(
    argv: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    feed_stdin(monkeypatch, "hello world\n")
    rc = main(argv)
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.out == ""
    assert captured.err != ""


def test_help_exits_0(capsys: pytest.CaptureFixture[str]) -> None:
    rc = main(["--help"])
    assert rc == 0
    assert "usage: wordfreq" in capsys.readouterr().out


def test_missing_file_exits_2_with_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.txt"
    rc = main([str(missing)])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.out == ""
    assert captured.err != ""
    assert "missing.txt" in captured.err


def test_invalid_utf8_file_exits_2_with_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe not utf-8")
    rc = main([str(bad)])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.out == ""
    assert captured.err != ""


# --- python -m wordfreq -----------------------------------------------------


def test_python_m_reads_stdin_by_default() -> None:
    result = run_module(stdin="b a b\n")
    assert result.returncode == 0
    assert result.stdout == "b\t2\na\t1\n"
    assert result.stderr == ""


def test_python_m_reads_file_argument(tmp_path: Path) -> None:
    sample = tmp_path / "words.txt"
    sample.write_text("Apple apple", encoding="utf-8")
    result = run_module(str(sample))
    assert result.returncode == 0
    assert result.stdout == "apple\t2\n"


def test_python_m_case_sensitive_and_top(tmp_path: Path) -> None:
    sample = tmp_path / "words.txt"
    sample.write_text("Apple apple apple", encoding="utf-8")
    result = run_module(str(sample), "--case-sensitive", "--top", "1")
    assert result.returncode == 0
    assert result.stdout == "apple\t2\n"


def test_python_m_json_output_is_array_with_trailing_newline() -> None:
    result = run_module("--json", stdin="b a b\n")
    assert result.returncode == 0
    assert result.stdout.endswith("\n")
    assert json.loads(result.stdout) == [
        {"word": "b", "count": 2},
        {"word": "a", "count": 1},
    ]


def test_python_m_empty_tsv_writes_nothing() -> None:
    result = run_module(stdin="!!!\n")
    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_python_m_invalid_argument_exits_2() -> None:
    result = run_module("--top", "-1", stdin="a b\n")
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr != ""


def test_python_m_missing_file_exits_2(tmp_path: Path) -> None:
    result = run_module(str(tmp_path / "missing.txt"))
    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr != ""
