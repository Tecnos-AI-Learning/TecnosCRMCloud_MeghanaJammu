"""Convert and the duplicate warning with each role (specs/005-roles-access US6-1 to US6-8; FR-032 to
FR-034, exception 1 of FR-017). Tests of 004 for the same endpoints: test_lead_convert.py and
test_duplicates.py; there everybody sees everything.

The rules are the real ones of the four roles, never the `hide` and `refuse` fixtures. Every expected
value is written by hand from the spec, never read from app/permissions.py.

Lock proof (T063): when Convert decides with the owner from the older snapshot,
test_the_owner_changed_after_the_convert_page_was_opened fails.
"""

import pytest
from sqlalchemy import update

from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Account,
    Contact,
    Lead,
    Opportunity,
    User,
)

# Fixtures, used by their names: requests on a session with an older snapshot, and every saved row.
from tests.test_hidden_no_wait import on_an_older_session, quiet_client  # noqa: F401
from tests.test_role_matrix import ask, everything  # noqa: F401

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}

NEW_NEW = {
    "account_choice": "new",
    "contact_choice": "new",
    "opportunity": {"name": "Renewal", "expected_close_date": "2027-02-15"},
}
KINDS = {"account": Account, "contact": Contact, "opportunity": Opportunity}
PATHS = {"account": "accounts", "contact": "contacts", "opportunity": "opportunities"}

# Ids that no other number in an answer can be, so an answer can be searched for them. Far apart: the
# next new record of each kind gets the number after these, which must not be the id of another kind.
HIDDEN_ACCOUNT_ID = 7_100_001
HIDDEN_CONTACT_ID = 7_200_001
HIDDEN_LEAD_ID = 7_300_001


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def people(make_user):
    """The people of the spec. Rei: a Sales Rep of Mari who is inactive."""
    mari = make_user(full_name="Mari Abe", role=ROLE_SALES_MANAGER)
    jun = make_user(full_name="Jun Ota", role=ROLE_SALES_MANAGER)
    return {
        "Mari": mari,
        "Ken": make_user(full_name="Ken Mori", role=ROLE_SALES_REP, manager=mari),
        "Rei": make_user(full_name="Rei Kato", role=ROLE_SALES_REP, manager=mari, is_active=False),
        "Taro": make_user(full_name="Taro Ito", role=ROLE_SALES_REP, manager=jun),
        "Sato": make_user(full_name="Sato Rin", role=ROLE_CEO),
        "Aiko": make_user(full_name="Aiko Tanaka", role=ROLE_ADMINISTRATOR),
    }


@pytest.fixture
def converted(db):
    """converted(lead_id) -> ({kind: id of the new record}, {kind: id of its owner}, the Lead)."""

    def _converted(lead_id):
        db.rollback()  # new snapshot: MySQL REPEATABLE READ
        db.expire_all()
        lead = db.get(Lead, lead_id)
        assert lead.stage == "Converted"
        ids = {kind: getattr(lead, f"converted_{kind}_id") for kind in KINDS}
        owners = {kind: db.get(model, ids[kind]).owner_id for kind, model in KINDS.items()}
        return ids, owners, lead

    return _converted


def _all(owner):
    return {"account": owner.id, "contact": owner.id, "opportunity": owner.id}


# ---------------------------------------------------------------------------
# Who owns the new records (US6-1, US6-2, US6-5, FR-032)

# (whose Lead, who converts, who then owns all three new records)
OWNERS = [
    ("Ken", "Mari", "Ken"),
    ("Ken", "Ken", "Ken"),
    ("Ken", "Aiko", "Ken"),
    ("Mari", "Aiko", "Mari"),
    ("Aiko", "Aiko", "Aiko"),
    ("Rei", "Mari", "Mari"),  # inactive
    ("Rei", "Aiko", "Aiko"),
    ("Sato", "Aiko", "Aiko"),  # a CEO
]


@pytest.mark.parametrize(("lead_of", "who", "expected"), OWNERS)
def test_who_owns_the_new_records(ask, people, make_lead, converted, lead_of, who, expected):  # noqa: F811
    lead_id = make_lead(owner=people[lead_of]).id
    response = ask(people[who], "POST", f"leads/{lead_id}/convert", NEW_NEW)
    assert response.status_code == 200, response.text
    _, owners, lead = converted(lead_id)
    assert owners == _all(people[expected])
    assert (lead.owner_id, lead.converted_by_id) == (people[lead_of].id, people[who].id)


def test_an_inactive_ceo_as_owner(ask, people, make_user, make_lead, converted):  # noqa: F811
    lead_id = make_lead(owner=make_user(role=ROLE_CEO, is_active=False)).id
    assert ask(people["Aiko"], "POST", f"leads/{lead_id}/convert", NEW_NEW).status_code == 200
    assert converted(lead_id)[1] == _all(people["Aiko"])


@pytest.mark.parametrize("who", ["Mari", "Ken"])
def test_the_owner_and_the_sales_manager_see_all_new_records(
    ask, people, make_lead, converted, who  # noqa: F811
):
    """US6-1, US6-2: converted by either of them, seen by both, and not by Taro."""
    lead_id = make_lead(owner=people["Ken"]).id
    assert ask(people[who], "POST", f"leads/{lead_id}/convert", NEW_NEW).status_code == 200
    ids = converted(lead_id)[0]
    for name, status in (("Ken", 200), ("Mari", 200), ("Taro", 404)):
        for kind, path in PATHS.items():
            assert ask(people[name], "GET", f"{path}/{ids[kind]}").status_code == status, (name, kind)


# What a colleague saves about the Lead's owner -> does the owner still get the new records?
OWNER_CHANGES = {
    "becomes CEO": ("Ken", {"role": ROLE_CEO, "manager_id": None}, False),
    "becomes inactive": ("Ken", {"is_active": False}, False),
    "is no longer CEO": ("Sato", {"role": ROLE_ADMINISTRATOR}, True),
}


@pytest.mark.parametrize("change", OWNER_CHANGES)
def test_the_owner_changed_after_the_convert_page_was_opened(
    quiet_client, auth_header, people, make_lead, converted, on_an_older_session, change  # noqa: F811
):
    """US6-5: the session of the request still holds the Lead's owner as they were. The latest value
    decides. LOCK PROOF."""
    name, values, stays = OWNER_CHANGES[change]
    owner, aiko = people[name], people["Aiko"]
    owner_id, lead_id, headers = owner.id, make_lead(owner=owner).id, auth_header(aiko)
    page = quiet_client.get(f"/api/leads/{lead_id}/convert", headers=headers)
    assert page.status_code == 200, page.text

    response = on_an_older_session(
        [(Lead, lead_id), (User, owner_id)],
        [update(User).where(User.id == owner_id).values(**values)],
        lambda: quiet_client.post(f"/api/leads/{lead_id}/convert", json=NEW_NEW, headers=headers),
    )
    assert response.status_code == 200, response.text
    _, owners, lead = converted(lead_id)
    assert owners == _all(owner if stays else aiko)
    assert (lead.owner_id, lead.converted_by_id) == (owner_id, aiko.id)


# ---------------------------------------------------------------------------
# An Account that the Lead's owner may not see (US6-3, FR-033)


def test_an_account_of_another_team(ask, db, people, make_account, make_lead, converted):  # noqa: F811
    make_account(owner=people["Taro"], id=HIDDEN_ACCOUNT_ID, name="Hikari Foods")
    ken, aiko = people["Ken"], people["Aiko"]
    lead_id = make_lead(owner=ken, company="Hikari").id
    body = NEW_NEW | {"account_choice": "existing", "account_id": HIDDEN_ACCOUNT_ID}
    response = ask(aiko, "POST", f"leads/{lead_id}/convert", body)
    assert response.status_code == 200, response.text

    ids, owners, _ = converted(lead_id)
    assert ids["account"] == HIDDEN_ACCOUNT_ID
    assert owners == {"account": people["Taro"].id, "contact": ken.id, "opportunity": ken.id}
    opportunity = db.get(Opportunity, ids["opportunity"])
    contact = db.get(Contact, ids["contact"])
    assert (opportunity.account_id, contact.account_id) == (HIDDEN_ACCOUNT_ID, HIDDEN_ACCOUNT_ID)

    opportunity = ask(ken, "GET", f"opportunities/{ids['opportunity']}")
    contact = ask(ken, "GET", f"contacts/{ids['contact']}")
    lead = ask(ken, "GET", f"leads/{lead_id}")
    assert opportunity.json()["account"] is None
    assert (contact.json()["account"], contact.json()["account_hidden"]) == (None, True)
    assert lead.json()["converted_account"] == {"available": False}
    assert ask(ken, "GET", f"accounts/{HIDDEN_ACCOUNT_ID}").status_code == 404
    lists = [ask(ken, "GET", path) for path in ("opportunities", "contacts", "opportunities/board")]
    for answer in (opportunity, contact, lead, *lists):
        assert answer.status_code == 200
        assert "Hikari Foods" not in answer.text
        assert str(HIDDEN_ACCOUNT_ID) not in answer.text


@pytest.mark.parametrize("who", ["Ken", "Mari"])
def test_a_hidden_account_cannot_be_used(
    ask, everything, people, make_account, make_lead, who  # noqa: F811
):
    """The other side of US6-3: "any existing Account they see" (FR-033)."""
    make_account(owner=people["Taro"], id=HIDDEN_ACCOUNT_ID, name="Hikari Foods")
    lead_id = make_lead(owner=people["Ken"]).id
    before = everything()
    answers = [
        ask(people[who], "POST", f"leads/{lead_id}/convert",
            NEW_NEW | {"account_choice": "existing", "account_id": account_id})
        for account_id in (HIDDEN_ACCOUNT_ID, 999_999)
    ]
    assert [answer.status_code for answer in answers] == [422, 422]
    assert answers[0].json() == answers[1].json()
    assert everything() == before


# ---------------------------------------------------------------------------
# The CEO (US6-4)


@pytest.mark.parametrize("lead_of", ["Ken", "Sato"])
def test_a_ceo_cannot_convert(ask, everything, people, make_lead, lead_of):  # noqa: F811
    lead_id = make_lead(owner=people[lead_of]).id
    before = everything()
    response = ask(people["Sato"], "POST", f"leads/{lead_id}/convert", NEW_NEW)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert everything() == before


# ---------------------------------------------------------------------------
# An Account with the same name (US6-6, exception 1 of FR-017)


@pytest.fixture
def hikari(people, make_account):
    """The Account "Hikari Foods" of Taro."""
    make_account(owner=people["Taro"], id=HIDDEN_ACCOUNT_ID, name="Hikari Foods", city="Nara")
    return {
        "id": HIDDEN_ACCOUNT_ID, "name": "Hikari Foods", "city": "Nara",
        "owner": {"id": people["Taro"].id, "full_name": "Taro Ito"},
    }


def _account_warning(records, hidden_account):
    return {"error": {
        "code": "possible_duplicate",
        "message": "This Account may already exist:",
        "matches": {"records": records, "hidden_account": hidden_account},
    }}


@pytest.mark.parametrize("who", ["Ken", "Mari"])
def test_a_hidden_account_with_the_same_name(
    ask, everything, people, make_lead, hikari, who  # noqa: F811
):
    """Only yes, which the screen shows as the one sentence: no record, id, city or owner."""
    lead_id = make_lead(owner=people["Ken"], company="Hikari Foods").id
    before = everything()

    create = ask(people[who], "POST", "accounts", {"name": "Hikari Foods"})
    assert (create.status_code, create.json()) == (409, _account_warning([], True))

    page = ask(people[who], "GET", f"leads/{lead_id}/convert")
    assert page.status_code == 200
    body = page.json()
    assert (body["account_matches"], body["accounts"], body["hidden_account"]) == ([], [], True)
    part = ask(people[who], "GET", f"leads/{lead_id}/convert/contacts?account_id={hikari['id']}")
    assert (part.status_code, part.json()) == (200, {"contacts": [], "email_elsewhere": []})
    for answer in (create, page, part):
        for hidden in ("Taro", "Nara", str(hikari["id"])):
            assert hidden not in answer.text
    assert everything() == before


def test_an_administrator_sees_the_account_and_not_the_sentence(
    ask, everything, people, make_lead, hikari  # noqa: F811
):
    lead_id = make_lead(owner=people["Ken"], company="Hikari Foods").id
    before = everything()
    create = ask(people["Aiko"], "POST", "accounts", {"name": "Hikari Foods"})
    assert (create.status_code, create.json()) == (409, _account_warning([hikari], False))
    body = ask(people["Aiko"], "GET", f"leads/{lead_id}/convert").json()
    assert body["account_matches"] == [hikari]
    assert body["accounts"] == [{"id": hikari["id"], "name": "Hikari Foods"}]
    assert body["hidden_account"] is False
    assert everything() == before


def test_a_ceo_hears_nothing_about_the_account(ask, everything, people, make_lead, hikari):  # noqa: F811
    lead_id = make_lead(owner=people["Ken"], company="Hikari Foods").id
    before = everything()
    for answer in (
        ask(people["Sato"], "POST", "accounts", {"name": "Hikari Foods"}),
        ask(people["Sato"], "GET", f"leads/{lead_id}/convert"),
        ask(people["Sato"], "GET", f"leads/{lead_id}/convert/contacts"),
    ):
        assert (answer.status_code, answer.json()) == (403, FORBIDDEN)
    assert everything() == before


# ---------------------------------------------------------------------------
# A Contact and an open Lead with the same email (US6-7, FR-034)

EMAIL = "yamada@hikari.example.com"
NEW_LEAD = {"last_name": "Suzuki", "company": "Suzuki KK", "email": EMAIL}
NEW_CONTACT = {"last_name": "Suzuki", "email": EMAIL}


@pytest.fixture
def same_email(people, make_account, make_contact, make_lead):
    """A Contact and an open Lead of Taro, both with EMAIL."""
    taro = people["Taro"]
    account = make_account(owner=taro, name="Yamada KK")
    make_contact(owner=taro, account=account, id=HIDDEN_CONTACT_ID, last_name="Yamada", email=EMAIL)
    make_lead(owner=taro, id=HIDDEN_LEAD_ID, last_name="Yamada", company="Yamada KK", email=EMAIL)
    return {
        "contact": {
            "id": HIDDEN_CONTACT_ID, "first_name": None, "last_name": "Yamada", "email": EMAIL,
            "account": {"id": account.id, "name": "Yamada KK"},
        },
        "lead": {
            "id": HIDDEN_LEAD_ID, "first_name": None, "last_name": "Yamada",
            "company": "Yamada KK", "email": EMAIL,
        },
    }


@pytest.mark.parametrize("who", ["Ken", "Mari"])
def test_hidden_contacts_and_leads_are_never_mentioned(ask, people, same_email, who):  # noqa: F811
    me = people[who]
    lead = ask(me, "POST", "leads", NEW_LEAD)
    assert lead.status_code == 201, lead.text
    path = f"leads/{lead.json()['id']}/convert"
    page, part = ask(me, "GET", path), ask(me, "GET", f"{path}/contacts")
    assert (part.status_code, part.json()) == (200, {"contacts": [], "email_elsewhere": []})
    assert (page.status_code, page.json()["hidden_account"]) == (200, False)
    contact = ask(me, "POST", "contacts", NEW_CONTACT)
    assert contact.status_code == 201, contact.text
    for answer in (lead, page, part, contact):
        for hidden in ("Yamada", "Taro", str(HIDDEN_CONTACT_ID), str(HIDDEN_LEAD_ID)):
            assert hidden not in answer.text


def test_an_administrator_gets_the_warning_with_the_match(
    ask, everything, people, make_lead, same_email  # noqa: F811
):
    aiko = people["Aiko"]
    lead_id = make_lead(owner=people["Ken"], email=EMAIL, stage="Not a fit").id
    before = everything()
    for path, body, message, match in (
        ("contacts", NEW_CONTACT, "This Contact may already exist:", same_email["contact"]),
        ("leads", NEW_LEAD, "This Lead may already exist:", same_email["lead"]),
    ):
        answer = ask(aiko, "POST", path, body)
        assert (answer.status_code, answer.json()) == (409, {"error": {
            "code": "possible_duplicate",
            "message": message,
            "matches": {"records": [match], "hidden_account": False},
        }})
    assert everything() == before

    assert ask(aiko, "POST", f"leads/{lead_id}/reopen", {"stage": "New"}).status_code == 200
    part = ask(aiko, "GET", f"leads/{lead_id}/convert/contacts").json()
    assert part == {"contacts": [], "email_elsewhere": [same_email["contact"]]}


# ---------------------------------------------------------------------------
# After a wrong conversion (US6-8)


@pytest.mark.parametrize("who", ["Mari", "Aiko"])
def test_a_wrong_conversion_is_cleaned_up_by_the_sales_manager(
    ask, db, everything, people, make_lead, converted, who  # noqa: F811
):
    ken = people["Ken"]
    lead_id = make_lead(owner=ken).id
    assert ask(ken, "POST", f"leads/{lead_id}/convert", NEW_NEW).status_code == 200
    ids = converted(lead_id)[0]
    account, opportunity = f"accounts/{ids['account']}", f"opportunities/{ids['opportunity']}"

    before = everything()
    for path in (opportunity, account):
        answer = ask(ken, "DELETE", path)
        assert (answer.status_code, answer.json()) == (403, FORBIDDEN)
    assert ask(people[who], "DELETE", account).json()["error"]["code"] == "account_has_opportunities"
    assert everything() == before

    for path in (opportunity, account):
        assert ask(people[who], "DELETE", path).status_code == 204
    db.rollback()
    db.expire_all()
    assert db.get(Account, ids["account"]) is None
    assert db.get(Opportunity, ids["opportunity"]) is None
