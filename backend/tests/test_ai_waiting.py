"""While the AI works, nobody else waits (specs/008-ai-assistant US5-15; FR-033; SC-007; research.md §5, §6).

The test makes its data, ids and headers first and then closes its own session. Else the test itself would
hold a connection.
"""

import threading
import time
from datetime import date

from sqlalchemy import select, update

from app.models import Account, Contact, Opportunity

WAIT = 15  # no test hangs


def test_no_connection_and_no_lock_while_waiting(
    client, ai, db, test_engine, TestSession, make_user, make_opportunity, make_activity, auth_header
):
    """In the moment of the wait no connection is checked out, and another session locks and changes the
    same record at once."""
    user = make_user()
    deal = make_opportunity(user, name="Before")
    make_activity(user, opportunity=deal, next_action="Call", due_date=date(2027, 1, 5))
    deal_id, headers = deal.id, auth_header(user)
    db.close()
    seen = {}

    def during():
        seen["checked out"] = test_engine.pool.checkedout()
        with TestSession() as other:
            row = select(Opportunity.id).where(Opportunity.id == deal_id)
            seen["locked"] = other.scalar(row.with_for_update(nowait=True))
            other.execute(update(Opportunity).where(Opportunity.id == deal_id).values(name="After"))
            other.commit()

    ai.during = during
    response = client.post(
        "/api/ai/visit-summary", json={"opportunity_id": deal_id, "language": "en"}, headers=headers
    )
    assert seen == {"checked out": 0, "locked": deal_id}
    assert response.status_code == 200
    assert ai.sent[0]["opportunity"]["name"] == "Before"


def test_no_connection_and_no_lock_while_waiting_for_an_account(
    client, ai, db, test_engine, TestSession, make_user, make_account, make_contact, make_opportunity,
    make_activity, auth_header
):  # fmt: skip
    """The same for an Account, for everything that was read with it."""
    user = make_user()
    account = make_account(user, name="Before")
    deal = make_opportunity(user, account, name="Before")
    make_activity(user, opportunity=deal, next_action="Call", due_date=date(2027, 1, 5))
    ids = [(Account, account.id), (Contact, make_contact(user, account).id), (Opportunity, deal.id)]
    account_id, headers = account.id, auth_header(user)
    db.close()
    seen = {"locked": []}

    def during():
        seen["checked out"] = test_engine.pool.checkedout()
        with TestSession() as other:
            for model, id_ in ids:
                row = select(model.id).where(model.id == id_)
                seen["locked"].append((model, other.scalar(row.with_for_update(nowait=True))))
            other.execute(update(Account).where(Account.id == account_id).values(name="After"))
            other.commit()

    ai.during = during
    response = client.post(
        "/api/ai/visit-summary", json={"account_id": account_id, "language": "en"}, headers=headers
    )
    assert seen == {"checked out": 0, "locked": ids}
    assert response.status_code == 200
    assert ai.sent[0]["account"]["name"] == "Before"
    assert response.json()["open_next_actions"][0]["opportunity"] == "Before"


def test_10_users_wait_and_another_one_works(client, ai, db, make_user, make_opportunity, auth_header):
    """SC-007: open, change and delete a record, also the same one, in under 2 seconds."""
    users = [make_user() for _ in range(11)]
    deal_id = make_opportunity(users[0]).id
    *waiting, other = [auth_header(user) for user in users]
    db.close()
    arrived, answer_now, statuses = threading.Semaphore(0), threading.Event(), []

    def during():
        arrived.release()
        answer_now.wait(WAIT)

    def summary(headers):
        body = {"opportunity_id": deal_id, "language": "en"}
        statuses.append(client.post("/api/ai/visit-summary", json=body, headers=headers).status_code)

    ai.during = during
    threads = [threading.Thread(target=summary, args=(headers,), daemon=True) for headers in waiting]
    try:
        for thread in threads:
            thread.start()
        for _ in threads:
            assert arrived.acquire(timeout=WAIT), "not all 10 are waiting"
        path = f"/api/opportunities/{deal_id}"
        start = time.monotonic()
        opened = client.get(path, headers=other)
        changed = client.patch(path, json={"opened_stage": "New", "name": "Changed"}, headers=other)
        deleted = client.delete(path, headers=other)
        seconds = time.monotonic() - start
        still_waiting = statuses == []
    finally:
        answer_now.set()
        for thread in threads:
            thread.join(WAIT)
    assert (opened.status_code, changed.status_code, deleted.status_code) == (200, 200, 204)
    assert changed.json()["name"] == "Changed"
    assert still_waiting and seconds < 2
    assert statuses == [200] * 10


def test_10_users_wait_and_another_one_opens_pages(
    client, ai, db, make_user, make_account, make_opportunity, make_activity, auth_header
):
    """SC-007, T057: an Opportunity, an Account and its Activities, each in under 2 seconds."""
    users = [make_user() for _ in range(11)]
    account = make_account(users[0])
    make_activity(users[0], account=account)
    account_id, deal_id = account.id, make_opportunity(users[0], account).id
    *waiting, other = [auth_header(user) for user in users]
    db.close()
    arrived, answer_now, statuses = threading.Semaphore(0), threading.Event(), []
    pages = {
        "Opportunity": f"/api/opportunities/{deal_id}",
        "Account": f"/api/accounts/{account_id}",
        "Activities": f"/api/activities?account_id={account_id}",
    }
    codes, seconds = {}, {}

    def during():
        arrived.release()
        answer_now.wait(WAIT)

    def summary(headers):
        body = {"opportunity_id": deal_id, "language": "en"}
        statuses.append(client.post("/api/ai/visit-summary", json=body, headers=headers).status_code)

    ai.during = during
    threads = [threading.Thread(target=summary, args=(headers,), daemon=True) for headers in waiting]
    try:
        for thread in threads:
            thread.start()
        for _ in threads:
            assert arrived.acquire(timeout=WAIT), "not all 10 are waiting"
        for name, path in pages.items():
            start = time.monotonic()
            codes[name] = client.get(path, headers=other).status_code
            seconds[name] = time.monotonic() - start
        still_waiting = statuses == []
    finally:
        answer_now.set()
        for thread in threads:
            thread.join(WAIT)
    print("\nT057:", ", ".join(f"{name} {value:.3f} s" for name, value in seconds.items()))
    assert codes == dict.fromkeys(pages, 200)
    assert still_waiting and max(seconds.values()) < 2
    assert statuses == [200] * 10
