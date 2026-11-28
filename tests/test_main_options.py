# AC#3: main reads stdin by default, honors --case-sensitive/--top/--min-len
# Subtask main-stdin-and-options: Verify main reads stdin by default or for '-',
# honors --case-sensitive, --top, --min-len, and returns 0.

import io
import sys

import pytest

from wordfreq.cli import main


@pytest.fixture
def stdin_text(monkeypatch):
    def _set(text):
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))

    return _set


def test_main_reads_stdin_by_default_returns_zero(stdin_text, capsys):
    stdin_text("hello world hello\n")
    assert main([]) == 0


def test_main_reads_stdin_by_default_reports_word(stdin_text, capsys):
    stdin_text("hello world hello\n")
    main([])
    assert "hello" in capsys.readouterr().out


def test_main_reads_stdin_for_dash_returns_zero(stdin_text, capsys):
    stdin_text("hello world hello\n")
    assert main(["-"]) == 0


def test_main_reads_stdin_for_dash_reports_word(stdin_text, capsys):
    stdin_text("hello world hello\n")
    main(["-"])
    assert "world" in capsys.readouterr().out


def test_main_case_sensitive_keeps_distinct_casing(stdin_text, capsys):
    stdin_text("Apple apple\n")
    main(["--case-sensitive"])
    out = capsys.readouterr().out
    assert "Apple" in out and "apple" in out


def test_main_default_folds_case_into_one_entry(stdin_text, capsys):
    stdin_text("Apple apple\n")
    main([])
    out = capsys.readouterr().out
    assert "Apple" not in out


def test_main_top_limits_output_to_one_word(stdin_text, capsys):
    stdin_text("apple apple apple banana banana cherry\n")
    main(["--top", "1"])
    out = capsys.readouterr().out
    assert "banana" not in out


def test_main_top_keeps_most_frequent_word(stdin_text, capsys):
    stdin_text("apple apple apple banana banana cherry\n")
    main(["--top", "1"])
    assert "apple" in capsys.readouterr().out


def test_main_min_len_excludes_short_words(stdin_text, capsys):
    stdin_text("a bb ccc dddd\n")
    main(["--min-len", "3"])
    out = capsys.readouterr().out
    assert "bb" not in out


def test_main_min_len_keeps_words_at_threshold(stdin_text, capsys):
    stdin_text("a bb ccc dddd\n")
    main(["--min-len", "3"])
    out = capsys.readouterr().out
    assert "ccc" in out and "dddd" in out


def test_main_options_combined_returns_zero(stdin_text, capsys):
    stdin_text("Apple apple APPLE banana\n")
    assert main(["--case-sensitive", "--top", "2", "--min-len", "3"]) == 0
