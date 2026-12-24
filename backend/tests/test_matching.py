"""The one comparison of the duplicate warning and the Convert page: app/matching.py
(specs/004-leads research.md §7; spec Edge Cases; T010). Unit tests, no database."""

import pytest

from app.matching import match_key, same


def test_case_spaces_and_full_width_are_ignored():
    assert same("Kobe Steel Works", "ｋｏｂｅ steel  WORKS")
    assert same("Kobe Steel Works", "  kobe  STEEL works ")
    assert match_key("  Kobe \t Steel\n Works  ") == "kobe steel works"


def test_full_width_space_counts_as_a_space():
    assert same("Kobe Steel", "Kobe\u3000Steel")


def test_a_shorter_name_is_not_a_match():
    assert not same("Kobe Steel", "Kobe Steel Works")
    assert not same("Kobe Steel Works", "Kobe Steel")


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("ハ", "バ"),
        ("ハ", "パ"),
        ("バ", "パ"),
        ("é", "e"),
        ("Café", "Cafe"),
        ("は", "ハ"),
    ],
)
def test_marks_and_kana_stay_different(a, b):
    assert not same(a, b)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("㈱", "(株)"),
        ("①", "1"),
        ("™", "TM"),
        ("ﬁ", "fi"),
        ("²", "2"),
        ("Ⅳ", "IV"),
        ("㍻", "平成"),
        ("ｶﾞ", "ガ"),
        ("ß", "ss"),
    ],
)
def test_accepted_nfkc_and_casefold_cases_match(a, b):
    # Accepted in research.md §7: NFKC and casefold make these equal.
    assert same(a, b)


@pytest.mark.parametrize("empty", [None, "", " ", "   ", "\u3000", "\t\n"])
def test_empty_values_never_match(empty):
    assert match_key(empty) == ""
    assert not same(empty, empty)
    assert not same(empty, "Kobe")
    assert not same("Kobe", empty)


def test_empty_values_do_not_match_each_other():
    assert not same(None, "")
    assert not same("", "   ")
    assert not same(None, "\u3000")


@pytest.mark.parametrize("value", [5, 5.5, True, ["Kobe"], {"name": "Kobe"}])
def test_values_that_are_not_text_never_match(value):
    assert match_key(value) == ""
    assert not same(value, value)


def test_equal_text_matches():
    assert same("Aiko", "Aiko")
    assert same("aiko@example.com", "AIKO@example.com")
