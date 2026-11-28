# AC#1: count_words extracts tokens, case handling, min_len, sort order.
# Criterion: count_words extracts alnum tokens, lowercases by default,
# preserves case when ignore_case=False, filters by min_len and sorts by
# (-count, word).

import pytest

from wordfreq.cli import count_words


def _as_pairs(result):
    """Normalize count_words output to an ordered list of (word, count) pairs."""
    return [tuple(pair) for pair in result]


def _as_dict(result):
    return dict(_as_pairs(result))


def test_count_words_extracts_alnum_tokens_splits_on_punctuation():
    result = _as_dict(count_words("hello, world! 42 times", min_len=1))
    assert set(result) == {"hello", "world", "42", "times"}


def test_count_words_extracts_alnum_tokens_drops_punctuation_only_input():
    result = _as_pairs(count_words("!!! ... ???", min_len=1))
    assert result == []


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Hello HELLO hello", {"hello": 3}),
        ("Python PYTHON python PyThOn", {"python": 4}),
    ],
    ids=["mixed-case-title-upper-lower", "alternating-case-variants"],
)
def test_count_words_lowercases_by_default(text, expected):
    result = _as_dict(count_words(text, min_len=1))
    assert result == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Hello hello", {"Hello": 1, "hello": 1}),
        ("Python PYTHON python", {"Python": 1, "PYTHON": 1, "python": 1}),
    ],
    ids=["two-case-variants", "three-case-variants"],
)
def test_count_words_preserves_case_when_ignore_case_false(text, expected):
    result = _as_dict(count_words(text, ignore_case=False, min_len=1))
    assert result == expected


def test_count_words_min_len_filters_short_tokens():
    result = _as_dict(count_words("a bb ccc", min_len=2))
    assert result == {"bb": 1, "ccc": 1}


def test_count_words_min_len_keeps_tokens_at_exact_threshold():
    result = _as_dict(count_words("ab abc", min_len=3))
    assert result == {"abc": 1}


def test_count_words_sorts_by_descending_count():
    result = _as_pairs(count_words("b a b c c c", min_len=1))
    assert result == [("c", 3), ("b", 2), ("a", 1)]


def test_count_words_sorts_ties_alphabetically_by_word():
    result = _as_pairs(count_words("zeta alpha", min_len=1))
    assert result == [("alpha", 1), ("zeta", 1)]


def test_count_words_sort_orders_by_count_then_word():
    result = _as_pairs(count_words("pear apple pear kiwi kiwi banana", min_len=1))
    assert result == [("kiwi", 2), ("pear", 2), ("apple", 1), ("banana", 1)]
