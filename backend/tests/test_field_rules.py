"""Field rules for Accounts and Contacts, as unit tests on app/schemas/fields.py
(spec FR-022 and Edge Cases; data-model.md "Messages"; research.md §7, §8). No HTTP."""

import pytest

from app.models import INDUSTRIES
from app.schemas import fields

# ---------------------------------------------------------------------------
# Ids (005 FR-038)

NO_IDS = [0, -1, 2_147_483_648, 10**400, True, False, "5", 5.0, None, [5], {"id": 5}]


def test_only_a_whole_number_that_mysql_can_hold_is_an_id():
    assert fields.is_id(1) and fields.is_id(2_147_483_647)
    assert [value for value in NO_IDS if fields.is_id(value)] == []


# ---------------------------------------------------------------------------
# Maximum lengths, with the label in the message


TEXT_FIELDS = [
    # (function, label, maximum)
    (fields.account_name, "Account name", 255),
    (fields.street, "Street", 255),
    (fields.first_name, "First name", 100),
    (fields.last_name, "Last name", 100),
    (fields.job_title, "Job title", 100),
    (fields.city, "City", 100),
    (fields.prefecture_state, "Prefecture/State", 100),
    (fields.country, "Country", 100),
    (fields.description, "Description", 4000),
]


def _ids(items):
    return [label for _, label, _ in items]


@pytest.mark.parametrize(("check", "label", "max_len"), TEXT_FIELDS, ids=_ids(TEXT_FIELDS))
def test_text_at_the_limit_is_accepted(check, label, max_len):
    value = "a" * max_len
    assert check(value) == value


@pytest.mark.parametrize(("check", "label", "max_len"), TEXT_FIELDS, ids=_ids(TEXT_FIELDS))
def test_text_one_over_the_limit_is_refused(check, label, max_len):
    with pytest.raises(ValueError) as exc:
        check("a" * (max_len + 1))
    assert str(exc.value) == f"{label} must be at most {max_len:,} characters."


@pytest.mark.parametrize(("check", "label", "max_len"), TEXT_FIELDS, ids=_ids(TEXT_FIELDS))
def test_a_japanese_character_counts_as_one(check, label, max_len):
    assert check("東" * max_len) == "東" * max_len
    with pytest.raises(ValueError):
        check("東" * (max_len + 1))


def test_length_messages_match_the_spec_examples():
    with pytest.raises(ValueError, match=r"^City must be at most 100 characters\.$"):
        fields.city("a" * 101)
    with pytest.raises(ValueError, match=r"^Street must be at most 255 characters\.$"):
        fields.street("a" * 256)


def test_length_is_counted_after_trimming():
    assert fields.city("  " + "a" * 100 + "  ") == "a" * 100


def test_email_length():
    # 64 + 1 + 189 = 254 characters, and a valid address.
    domain = "a" * 63 + "." + "b" * 63 + "." + "c" * 57 + ".com"
    at_limit = "x" * 64 + "@" + domain
    assert len(at_limit) == 254
    assert fields.email(at_limit) == at_limit
    with pytest.raises(ValueError, match=r"^Email must be at most 254 characters\.$"):
        fields.email(at_limit + "m")


def test_phone_length():
    assert fields.phone("1" * 40) == "1" * 40
    with pytest.raises(ValueError, match=r"^Phone must be at most 40 characters\.$"):
        fields.phone("1" * 41)


def test_postal_code_length():
    assert fields.postal_code("1" * 20) == "1" * 20
    with pytest.raises(ValueError, match=r"^Postal code must be at most 20 characters\.$"):
        fields.postal_code("1" * 21)


# ---------------------------------------------------------------------------
# Trim, empty -> None, required


OPTIONAL_FIELDS = [
    fields.first_name, fields.job_title, fields.street, fields.city, fields.prefecture_state,
    fields.country, fields.description, fields.industry, fields.email, fields.website,
    fields.phone, fields.postal_code,
]


@pytest.mark.parametrize("check", OPTIONAL_FIELDS, ids=lambda f: f.__name__)
@pytest.mark.parametrize("empty", [None, "", "   ", "\u3000"])
def test_empty_optional_value_becomes_none(check, empty):
    assert check(empty) is None


def test_text_is_trimmed():
    assert fields.street("  1-2-3 Minatojima  ") == "1-2-3 Minatojima"
    assert fields.city("\u3000Kobe\u3000") == "Kobe"  # full-width spaces too
    assert fields.account_name("  Kobe Steel Works ") == "Kobe Steel Works"


@pytest.mark.parametrize("empty", [None, "", "   ", "\u3000"])
def test_account_name_is_required(empty):
    with pytest.raises(ValueError, match=r"^Account name is required\.$"):
        fields.account_name(empty)


@pytest.mark.parametrize("empty", [None, "", "   ", "\u3000"])
def test_last_name_is_required(empty):
    with pytest.raises(ValueError, match=r"^Last name is required\.$"):
        fields.last_name(empty)


# ---------------------------------------------------------------------------
# Industry


@pytest.mark.parametrize("value", INDUSTRIES)
def test_every_industry_in_the_list_is_accepted(value):
    assert fields.industry(value) == value


def test_other_is_accepted():
    assert fields.industry("Other") == "Other"


def test_industry_is_trimmed():
    assert fields.industry("  Healthcare ") == "Healthcare"


@pytest.mark.parametrize("value", ["Mining", "manufacturing", "IT", "Other industry"])
def test_unknown_industry_is_refused(value):
    with pytest.raises(ValueError, match=r"^Choose an industry from the list\.$"):
        fields.industry(value)


def test_industry_list_matches_the_spec():
    assert INDUSTRIES == (
        "Manufacturing",
        "IT and Software",
        "Finance and Insurance",
        "Retail and Wholesale",
        "Healthcare",
        "Education",
        "Construction and Real Estate",
        "Transport and Logistics",
        "Government and Public",
        "Other",
    )


# ---------------------------------------------------------------------------
# Full-width -> half-width (NFKC) and dash characters


def test_full_width_phone_is_converted():
    assert fields.phone("０３－１２３４－５６７８") == "03-1234-5678"


def test_full_width_email_is_converted():
    assert fields.email("ｉｎｆｏ＠ｅｘａｍｐｌｅ．ｃｏｍ") == "info@example.com"


def test_full_width_website_is_converted():
    assert fields.website("ｅｘａｍｐｌｅ．ｃｏｍ") == "https://example.com"


def test_full_width_postal_code_is_converted():
    assert fields.postal_code("６５０－００４５") == "650-0045"


def test_full_width_space_inside_phone_is_converted():
    assert fields.phone("03\u30001234") == "03 1234"


DASHES = ["ー", "−", "‐", "\u2011", "\u2012", "–", "—", "―", "ｰ"]


@pytest.mark.parametrize("dash", DASHES, ids=lambda d: f"U+{ord(d):04X}")
def test_dashes_in_phone_become_hyphens(dash):
    assert fields.phone(f"03{dash}1234{dash}5678") == "03-1234-5678"


@pytest.mark.parametrize("dash", DASHES, ids=lambda d: f"U+{ord(d):04X}")
def test_dashes_in_postal_code_become_hyphens(dash):
    assert fields.postal_code(f"650{dash}0045") == "650-0045"


def test_names_and_description_are_not_converted():
    half_width_katakana = "ｶﾌﾞｼｷｶﾞｲｼｬ"
    assert fields.account_name(half_width_katakana) == half_width_katakana
    assert fields.last_name(half_width_katakana) == half_width_katakana
    assert fields.first_name("ＡＢＣ") == "ＡＢＣ"
    assert fields.description("ｶﾀｶﾅ　ＡＢＣ") == "ｶﾀｶﾅ　ＡＢＣ"
    assert fields.street("１－２－３") == "１－２－３"


# ---------------------------------------------------------------------------
# Email


@pytest.mark.parametrize(
    "value", ["ken@kobe-steel.example.com", "Aiko.Tanaka@Example.COM", "a+b@example.co.jp"]
)
def test_valid_email_is_accepted_as_typed(value):
    assert fields.email(value) == value  # not lower-cased


@pytest.mark.parametrize(
    "value", ["not-an-email", "a@", "@example.com", "a b@example.com", "a@@example.com"]
)
def test_invalid_email_is_refused(value):
    with pytest.raises(ValueError, match=r"^Enter a valid email address\.$"):
        fields.email(value)


# ---------------------------------------------------------------------------
# Website (research.md §8)

WEBSITE_MESSAGE = r"^Enter a web address starting with http:// or https://\.$"


@pytest.mark.parametrize(
    ("value", "saved"),
    [
        ("example.com", "https://example.com"),
        ("https://example.com", "https://example.com"),
        ("http://example.com/path", "http://example.com/path"),
        ("HTTP://Example.com", "HTTP://Example.com"),
        ("HttpS://example.com", "HttpS://example.com"),
        ("example.com:8080/page", "https://example.com:8080/page"),
        ("example.com/go?to=http://x", "https://example.com/go?to=http://x"),
        ("  www.example.co.jp  ", "https://www.example.co.jp"),
    ],
)
def test_website_accepted(value, saved):
    assert fields.website(value) == saved


@pytest.mark.parametrize(
    "value",
    [
        "ftp://x",
        "FTP://example.com",
        "javascript:alert(1)",
        "JavaScript:alert(1)",
        "mailto:a@b.c",
        "data:text/html,x",
        "vbscript:x",
        "exam ple.com",
        "https://exam ple.com",
        "https://",
        "http://",
        "https:///path",
    ],
)
def test_website_refused(value):
    with pytest.raises(ValueError, match=WEBSITE_MESSAGE):
        fields.website(value)


def test_website_length_is_checked_after_adding_https():
    at_limit = "a" * 243 + ".com"  # 247 characters + "https://" = 255
    assert fields.website(at_limit) == "https://" + at_limit
    too_long = "a" * 248 + ".com"  # 252 characters + "https://" = 260
    with pytest.raises(ValueError, match=r"^Website must be at most 255 characters\.$"):
        fields.website(too_long)


# ---------------------------------------------------------------------------
# Phone and postal code


@pytest.mark.parametrize("value", ["03-1234-5678", "+81 (78) 123-4567", "0120 123 456"])
def test_phone_accepted(value):
    assert fields.phone(value) == value


@pytest.mark.parametrize("value", ["ext. 12", "03-1234-5678 ext. 12", "03/1234", "tel:0312345678"])
def test_phone_with_other_characters_is_refused(value):
    with pytest.raises(ValueError, match=r"^Phone may contain only digits, spaces and \+ - \( \)\.$"):
        fields.phone(value)


@pytest.mark.parametrize("value", ["650-0045", "SW1A 1AA", "10115"])
def test_postal_code_accepted(value):
    assert fields.postal_code(value) == value


@pytest.mark.parametrize("value", ["〒650-0045", "650_0045", "650/0045", "650.0045"])
def test_postal_code_with_other_characters_is_refused(value):
    with pytest.raises(
        ValueError,
        match=r"^Postal code may contain only letters, digits, spaces and hyphens\.$",
    ):
        fields.postal_code(value)
