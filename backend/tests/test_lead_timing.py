"""SC-003 (specs/004-leads; tasks.md T062, research.md §7, §14): with 500 Accounts, 1,000
Contacts and 1,000 Leads in the test database, every Leads group, a search, the Convert page
(42), its Contact part (43) and a create with the duplicate check (11, 16, 36) each answer in
under 2 seconds. Run with `-s` to see the measured times.

Every time comes from the `clock` fixture (the bulk rows get fixed times), never from the PC's
real date.
"""

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Account, Contact, Lead

SC003_LIMIT_SECONDS = 2.0
BASE = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)


def test_sc003_leads_convert_and_duplicate_checks_are_fast(
    client, db, make_user, auth_header, bulk_insert, clock
):
    me = make_user(full_name="Aiko Sato")
    headers = auth_header(me)
    owners = [me] + [make_user() for _ in range(4)]

    bulk_insert(
        Account,
        [{"name": f"Company {n:04d}", "city": "Kobe", "owner_id": owners[n % 5].id}
         for n in range(500)],
    )
    account_ids = list(db.scalars(select(Account.id).order_by(Account.id)))
    assert len(account_ids) == 500

    bulk_insert(
        Contact,
        [
            {
                "first_name": f"First{n:04d}",
                "last_name": f"Person {n:04d}",
                "email": f"contact{n:04d}@example.com",
                # every second Contact in an Account (one per Account); the others in none
                "account_id": account_ids[(n // 2) % 500] if n % 2 == 0 else None,
                "owner_id": owners[n % 5].id,
            }
            for n in range(1000)
        ],
    )

    rows = []
    for n in range(1000):
        stage = ("New", "Contacted", "Qualified", "Not a fit", "Converted")[n % 5]
        created = BASE + timedelta(minutes=n)
        rows.append(
            {
                "first_name": f"Lead{n:04d}",
                "last_name": f"Buyer {n:04d}",
                # one Lead in ten names a Kobe company, for the search
                "company": f"Kobe Trading {n:04d}" if n % 10 == 0 else f"Company {n % 500:04d}",
                "email": f"lead{n:04d}@example.com",
                "stage": stage,
                "not_a_fit_reason": "No need" if stage == "Not a fit" else None,
                "converted_at": created + timedelta(days=1) if stage == "Converted" else None,
                "owner_id": owners[n % 5].id,
                "created_at": created,
                "updated_at": created,
            }
        )
    bulk_insert(Lead, rows)
    # An open Lead whose company is an existing Account name, to open its Convert page.
    lead_id = db.scalar(select(Lead.id).where(Lead.stage == "Qualified").order_by(Lead.id))

    timings = {}

    def measure(label, call, status, check=lambda body: True):
        start = time.perf_counter()
        response = call()
        timings[label] = time.perf_counter() - start
        assert response.status_code == status, (label, response.text)
        assert check(response.json()), label

    for group, count in [("open", 600), ("not_a_fit", 200), ("converted", 200), ("all", 1000)]:
        measure(f"list {group}", lambda: client.get(f"/api/leads?group={group}", headers=headers),
                200, lambda body, count=count: len(body) == count)
    measure("list ?q=kobe (all)", lambda: client.get("/api/leads?group=all&q=kobe",
                                                      headers=headers),
            200, lambda body: len(body) == 100)
    measure("42 convert page", lambda: client.get(f"/api/leads/{lead_id}/convert",
                                                   headers=headers),
            200, lambda body: len(body["accounts"]) == 500 and len(body["account_matches"]) == 1)
    measure("43 contact part",
            lambda: client.get(f"/api/leads/{lead_id}/convert/contacts?account_id={account_ids[0]}",
                               headers=headers),
            200, lambda body: len(body["contacts"]) == 1)
    measure("11 Account create (match)",
            lambda: client.post("/api/accounts", json={"name": "company 0007"}, headers=headers),
            409, lambda body: len(body["error"]["matches"]["records"]) == 1)
    measure("16 Contact create (match)",
            lambda: client.post("/api/contacts",
                                json={"last_name": "New", "email": "contact0001@example.com"},
                                headers=headers),
            409, lambda body: len(body["error"]["matches"]["records"]) == 1)
    measure("36 Lead create (no match)",
            lambda: client.post("/api/leads", json={"last_name": "New", "company": "Fresh Co",
                                                    "email": "fresh@example.com"},
                                headers=headers),
            201)

    print("\nSC-003 timings: " + ", ".join(f"{k} {v:.3f} s" for k, v in timings.items()))
    for label, seconds in timings.items():
        assert seconds < SC003_LIMIT_SECONDS, f"{label} took {seconds:.3f} s"
