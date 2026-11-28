# Criterion (AC#3): terminate non-empty TSV and --json output with a final \n;
# write nothing for empty TSV output; --top 0 exits 0 with no rows.

import pytest

from wordfreq.cli import main


@pytest.fixture
def corpus_file(tmp_path):
    path = tmp_path / "corpus.txt"
    path.write_text("the cat the dog the end\n", encoding="utf-8")
    return path


@pytest.fixture
def empty_corpus_file(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")
    return path


def test_main_tsv_nonempty_output_ends_with_newline(corpus_file, capsys):
    main([str(corpus_file)])
    out = capsys.readouterr().out
    assert out.endswith("\n")


def test_main_tsv_nonempty_output_ends_with_single_newline(corpus_file, capsys):
    main([str(corpus_file)])
    out = capsys.readouterr().out
    assert not out.endswith("\n\n")


def test_main_json_output_ends_with_newline(corpus_file, capsys):
    main([str(corpus_file), "--json"])
    out = capsys.readouterr().out
    assert out.endswith("\n")


def test_main_json_output_ends_with_single_newline(corpus_file, capsys):
    main([str(corpus_file), "--json"])
    out = capsys.readouterr().out
    assert not out.endswith("\n\n")


def test_main_empty_tsv_output_writes_nothing(empty_corpus_file, capsys):
    main([str(empty_corpus_file)])
    out = capsys.readouterr().out
    assert out == ""


def test_main_top_zero_exits_zero(corpus_file):
    exit_code = main([str(corpus_file), "--top", "0"])
    assert exit_code == 0


def test_main_top_zero_outputs_no_rows(corpus_file, capsys):
    main([str(corpus_file), "--top", "0"])
    out = capsys.readouterr().out
    assert out.strip() == ""
