"""The search of Contacts (15) and Leads (35) finds both orders of a name (015 T054; spec FR-014a,
US2-13, US2-14; contracts/api.md; research.md §8).

Written before the change of the code. Everything goes through the API. Most tests run twice, for
Contacts and for Leads. FULL_WIDTH is the space of a Japanese keyboard (U+3000).
"""

from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.models import ROLE_SALES_MANAGER, ROLE_SALES_REP, Lead
from app.services.search import name_contains

FULL_WIDTH = "\u3000"

# First name 健, last name 佐藤: the four texts of the contract.
FOUR_TEXTS = {
    "first last, normal space": "健 佐藤",
    "first last, full-width space": f"健{FULL_WIDTH}佐藤",
    "last first, normal space": "佐藤 健",
    "last first, full-width space": f"佐藤{FULL_WIDTH}健",
}
four_texts = pytest.mark.parametrize("text", FOUR_TEXTS.values(), ids=FOUR_TEXTS.keys())


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    """Every time comes from the fake clock, never from the PC's real date."""
    return clock


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user(full_name="Aiko Tanaka"))


@pytest.fixture
def get(client, headers):
    """get(path, who=None, **params) -> the list in the answer."""

    def _get(path, who=None, **params):
        response = client.get(path, params=params, headers=who or headers)
        assert response.status_code == 200, response.text
        return response.json()

    return _get


@pytest.fixture(params=["/api/contacts", "/api/leads"], ids=["contacts", "leads"])
def path(request):
    return request.param


@pytest.fixture
def make(path, make_contact, make_lead):
    """make(owner=None, first_name=..., last_name=...): a Contact or a Lead, as `path` says."""
    return make_contact if path == "/api/contacts" else make_lead


def _ids(rows):
    return [row["id"] for row in rows]


# ---------------------------------------------------------------------------
# Both orders, both spaces (US2-13)


@four_texts
def test_both_orders_and_both_spaces_find_the_record(get, path, make, text):
    sato = make(first_name="健", last_name="佐藤")
    make(first_name="愛子", last_name="田中")

    found = get(path, q=text)

    assert _ids(found) == [sato.id]
    # The answer has the same form as for a search of today.
    assert found == get(path, q="佐藤")


@pytest.mark.parametrize("space", [" ", FULL_WIDTH], ids=["normal", "full-width"])
@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Ken", "Sato"),
        ("KEN", "SATO"),
        ("ken", "sato"),
        ("Sato", "Ken"),
        ("SATO", "KEN"),
        ("sato", "ken"),
    ],
)
def test_a_latin_name_in_upper_and_lower_case(get, path, make, first, second, space):
    ken = make(first_name="Ken", last_name="Sato")
    make(first_name="Aiko", last_name="Tanaka")

    assert _ids(get(path, q=f"{first}{space}{second}")) == [ken.id]


@pytest.mark.parametrize("space", [" ", FULL_WIDTH], ids=["normal", "full-width"])
@pytest.mark.parametrize(
    ("first", "second"),
    [("iko", "tan"), ("naka", "ai")],
    ids=["first last", "last first"],
)
def test_a_part_of_both_names(get, path, make, first, second, space):
    aiko = make(first_name="Aiko", last_name="Tanaka")
    make(first_name="Ken", last_name="Tanabe")

    assert _ids(get(path, q=f"{first}{space}{second}")) == [aiko.id]


def test_spaces_around_the_text_are_ignored(get, path, make):
    sato = make(first_name="健", last_name="佐藤")

    assert _ids(get(path, q=f" {FULL_WIDTH}佐藤{FULL_WIDTH}健{FULL_WIDTH} ")) == [sato.id]


def test_a_text_without_a_space_finds_the_same_as_before(get, path, make):
    """It can only be inside one of the two names, never across them."""
    sato = make(first_name="健", last_name="佐藤")

    assert _ids(get(path, q="佐藤")) == [sato.id]
    assert _ids(get(path, q="健")) == [sato.id]
    assert get(path, q="佐藤健") == []
    assert get(path, q="健佐藤") == []


def test_only_spaces_are_no_filter(get, path, make):
    make(first_name="健", last_name="佐藤")
    make(last_name="鈴木")

    assert get(path, q=f" {FULL_WIDTH} ") == get(path)
    assert len(get(path)) == 2


# ---------------------------------------------------------------------------
# Without a first name


def test_without_a_first_name_the_last_name_is_found(get, path, make):
    suzuki = make(last_name="鈴木")

    assert _ids(get(path, q="鈴木")) == [suzuki.id]
    assert _ids(get(path, q=f"鈴木{FULL_WIDTH}")) == [suzuki.id]


@pytest.mark.parametrize(
    "text",
    ["鈴木 健", "健 鈴木", f"鈴木{FULL_WIDTH}健", f"健{FULL_WIDTH}鈴木", "鈴木 鈴木"],
)
def test_without_a_first_name_another_word_finds_nothing(get, path, make, text):
    make(last_name="鈴木")

    assert get(path, q=text) == []


# ---------------------------------------------------------------------------
# Rights: visible_records comes first (US2-14)


@pytest.fixture
def team(make_user, auth_header):
    """Ken works for Mari, Yui for another Sales Manager."""
    mari = make_user(full_name="Mari", role=ROLE_SALES_MANAGER)
    other_manager = make_user(full_name="Taro", role=ROLE_SALES_MANAGER)
    ken = make_user(full_name="Ken", role=ROLE_SALES_REP, manager=mari)
    yui = make_user(full_name="Yui", role=ROLE_SALES_REP, manager=other_manager)
    return {
        "ken": ken,
        "ken_headers": auth_header(ken),
        "yui_headers": auth_header(yui),
        "mari_headers": auth_header(mari),
        "other_manager_headers": auth_header(other_manager),
    }


@four_texts
def test_a_hidden_record_is_not_found_by_any_text(client, get, path, make, team, text):
    sato = make(owner=team["ken"], first_name="健", last_name="佐藤")

    for who in ("yui_headers", "other_manager_headers"):
        hidden = client.get(path, params={"q": text}, headers=team[who])
        unknown = client.get(path, params={"q": "山本 一郎"}, headers=team[who])
        # Exactly the answer for a name that nobody has.
        assert (hidden.status_code, hidden.content) == (unknown.status_code, unknown.content)
        assert hidden.json() == []

    assert _ids(get(path, who=team["ken_headers"], q=text)) == [sato.id]
    assert _ids(get(path, who=team["mari_headers"], q=text)) == [sato.id]


# ---------------------------------------------------------------------------
# %, _ and / are normal characters, also in the new order


@pytest.mark.parametrize("space", [" ", FULL_WIDTH], ids=["normal", "full-width"])
def test_wildcards_are_normal_characters_in_the_new_order(get, path, make, space):
    percent = make(first_name="Ken", last_name="100%")
    make(first_name="Ken", last_name="1000")
    underscore = make(first_name="Yui", last_name="a_b")
    make(first_name="Yui", last_name="axb")
    slash = make(first_name="Aya", last_name="x/y")
    make(first_name="Aya", last_name="xy")

    assert _ids(get(path, q=f"100%{space}Ken")) == [percent.id]
    assert _ids(get(path, q=f"a_b{space}Yui")) == [underscore.id]
    assert _ids(get(path, q=f"x/y{space}Aya")) == [slash.id]
    assert _ids(get(path, q=f"%{space}Ken")) == [percent.id]
    assert get(path, q=f"_{space}Yui") == []


# ---------------------------------------------------------------------------
# The order of the list, account_id and group


def test_contacts_keep_the_order_of_the_list(get, make_contact):
    make_contact(first_name="Ken", last_name="Tanaka")
    akira = make_contact(first_name="Akira", last_name="Tanaka")
    aiko = make_contact(first_name="Aiko", last_name="Tanaka")
    kitanaka = make_contact(first_name="Aya", last_name="Kitanaka")

    everyone = _ids(get("/api/contacts"))
    found = _ids(get("/api/contacts", q="tanaka a"))

    assert found == [kitanaka.id, aiko.id, akira.id]
    assert found == [id_ for id_ in everyone if id_ in found]


def test_account_id_works_with_the_new_order(get, make_contact, make_account):
    kobe = make_account(name="Kobe")
    osaka = make_account(name="Osaka")
    in_kobe = make_contact(account=kobe, first_name="健", last_name="佐藤")
    in_osaka = make_contact(account=osaka, first_name="健", last_name="佐藤")
    without = make_contact(first_name="健", last_name="佐藤")

    assert _ids(get("/api/contacts", q="佐藤 健", account_id=kobe.id)) == [in_kobe.id]
    assert _ids(get("/api/contacts", q="佐藤 健", account_id=osaka.id)) == [in_osaka.id]
    assert _ids(get("/api/contacts", q="佐藤 健")) == [in_kobe.id, in_osaka.id, without.id]


@four_texts
def test_account_id_of_a_hidden_account_gives_nothing(
    get, make_contact, make_account, make_user, team, text
):
    """Also for a Contact of one's own: a hidden Account looks like an unknown one."""
    hidden_account = make_account(owner=make_user(), name="Hidden")
    own = make_contact(
        owner=team["ken"], account=hidden_account, first_name="健", last_name="佐藤"
    )
    ken = team["ken_headers"]

    assert get("/api/contacts", who=ken, q=text, account_id=hidden_account.id) == []
    assert get("/api/contacts", who=ken, q=text, account_id=999999) == []
    assert _ids(get("/api/contacts", who=ken, q=text)) == [own.id]


def _on(day):
    return datetime(2026, 12, day, 9, 0, 0, tzinfo=timezone.utc)


def test_leads_are_found_inside_the_group_in_its_order(get, make_lead, clock):
    def sato(day, **fields):
        clock.now = _on(day)
        return make_lead(first_name="健", last_name="佐藤", **fields).id

    old_open = sato(1, stage="Contacted")
    not_a_fit = sato(2, stage="Not a fit", not_a_fit_reason="No need")
    young_open = sato(3)
    early_converted = sato(5, stage="Converted", converted_at=_on(6))
    late_converted = sato(4, stage="Converted", converted_at=_on(7))
    make_lead(first_name="愛子", last_name="田中")

    text = "佐藤 健"
    assert _ids(get("/api/leads", q=text)) == [old_open, young_open]
    assert _ids(get("/api/leads", q=text, group="open")) == [old_open, young_open]
    assert _ids(get("/api/leads", q=text, group="not_a_fit")) == [not_a_fit]
    assert _ids(get("/api/leads", q=text, group="converted")) == [
        late_converted,
        early_converted,
    ]
    assert _ids(get("/api/leads", q=text, group="all")) == [
        early_converted,  # created Dec 5
        late_converted,  # Dec 4
        young_open,  # Dec 3
        not_a_fit,  # Dec 2
        old_open,  # Dec 1
    ]


# ---------------------------------------------------------------------------
# What does not change: the company of a Lead, Accounts, Opportunities


@pytest.mark.parametrize(
    "text",
    [
        "Kobe Steel",
        "Steel Kobe",
        f"Kobe{FULL_WIDTH}Steel",
        f"Steel{FULL_WIDTH}Kobe",
        "Osaka Foods",
        f"Osaka{FULL_WIDTH}Foods",
        "Kobe Steel 佐藤",
        "佐藤 Kobe Steel",
    ],
)
def test_the_company_of_a_lead_is_compared_as_before(db, get, make_lead, text):
    """Only with the text exactly as typed: the same Leads as with the unchanged name_contains
    on the company alone. One company has a normal space in its name, one a full-width space."""
    make_lead(last_name="佐藤", company="Kobe Steel")
    make_lead(last_name="田中", company=f"Osaka{FULL_WIDTH}Foods")

    as_before = db.scalars(
        select(Lead.id).where(name_contains([Lead.company], text)).order_by(Lead.id)
    )

    assert _ids(get("/api/leads", q=text)) == list(as_before)


def test_the_company_is_found_and_not_turned_around(get, make_lead):
    lead = make_lead(first_name="健", last_name="佐藤", company="Kobe Steel")

    assert _ids(get("/api/leads", q="kobe st")) == [lead.id]
    assert get("/api/leads", q="Steel Kobe") == []
    assert get("/api/leads", q="Kobe Steel 健") == []


def test_accounts_and_opportunities_are_not_turned_around(
    get, make_account, make_opportunity
):
    account = make_account(name="Kobe Steel")
    opportunity = make_opportunity(account=account, name="New Robot")

    assert _ids(get("/api/accounts", q="Kobe Steel")) == [account.id]
    assert get("/api/accounts", q="Steel Kobe") == []
    assert get("/api/accounts", q=f"Steel{FULL_WIDTH}Kobe") == []
    assert _ids(get("/api/opportunities", q="New Robot")) == [opportunity.id]
    assert get("/api/opportunities", q="Robot New") == []
    assert get("/api/opportunities", q=f"Robot{FULL_WIDTH}New") == []
