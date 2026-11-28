# AC#2: format_table formats rows as word\tcount and returns '' for empty input.
#
# Written from the acceptance criterion alone. Expected values are taken
# verbatim from the criterion: rows are rendered as "word<TAB>count", joined
# with "\n", and an empty input yields the empty string.

from wordfreq.cli import format_table


def test_format_table_two_rows_joined_with_newline_as_word_tab_count():
    rows = [("apple", 3), ("banana", 1)]

    assert format_table(rows) == "apple\t3\nbanana\t1"


def test_format_table_single_row_formatted_as_word_tab_count():
    rows = [("apple", 3)]

    assert format_table(rows) == "apple\t3"


def test_format_table_empty_input_returns_empty_string():
    assert format_table([]) == ""
