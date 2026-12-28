# Quickstart and Validation: Accounts and Contacts (002)

All commands are for PowerShell 5.1: run each command on its own line. Setup is the same as in
[001 quickstart](../001-foundation/quickstart.md); `backend/.env` needs no new settings.

## Update the database

```powershell
cd backend
uv run alembic upgrade head
```

Expected: migration `0002` runs and the tables `accounts` and `contacts` exist. Run
`uv run alembic current` and expect `0002 (head)`.

## Backend tests

```powershell
cd backend
uv run pytest
```

Expected: all tests pass: 001's tests unchanged (SC-007) and the new 002 tests.

## Frontend

```powershell
cd frontend
npm run build
npm run dev
```

Expected: the build finishes without errors; open `http://localhost:5173`.

## Acceptance scenario coverage

**T** = pytest test, **M** = manual browser check below. US = user story; the number after it is
the scenario number in [spec.md](./spec.md).

| Scenario | How | Where |
|---|---|---|
| US1-1..US1-3 create Account, required name | T + M | test_accounts.py; M2 |
| US1-4 list sorted by name | T + M | test_accounts.py; M2 |
| US1-5 edit Account | T | test_accounts.py |
| US1-6 Account page fields, owner, times in JST | T + M | test_accounts.py; M2, M7 |
| US1-7 cancel edit | M | M2 |
| US2-1..US2-3 create Contact, required last name, Account link | T + M | test_contacts.py; M3 |
| US2-4 Contacts list sorted by last, first name | T | test_contacts.py |
| US2-5 change / remove a Contact's Account | T | test_contacts.py |
| US2-6 chosen Account no longer exists | T | test_contacts.py |
| US3-1, US3-2 Account's Contacts section, empty state | T (API) + M | test_contacts.py (`account_id` filter); M3 |
| US3-3 New Contact from the Account page | M | M3 |
| US4-1..US4-4 search (any case, part of name, wildcards, spaces, no matches) | T + M | test_search.py; M4 |
| US5-1, US5-2 delete Contact, cancel | T + M | test_contacts.py; M5 |
| US5-3, US5-4 delete Account; Contacts kept without Account; count in the confirmation | T + M | test_accounts.py; M5 |
| US5-5 record deleted by someone else | T | test_accounts.py, test_contacts.py |
| US6-1 owner = creator, owner sent is ignored | T | test_owners.py |
| US6-2, US6-8, US6-9 change owner, active users only, refused without edit right | T + M | test_owners.py; M6 |
| US6-3..US6-5 every action / list asks the central check; refused → 403; hidden → not listed, 404 | T | test_record_permissions.py |
| US6-6 not logged in / deactivated | T + M | test_access_rules.py, test_sessions.py (001); M1 |
| US6-7 inactive owner still shown, record still editable | T + M | test_owners.py; M6 |
| US7-1..US7-3 sidebar entries, current section | M | M1 |
| FR-012, choices endpoints | T | test_choices.py |
| FR-022 field rules (lengths, NFKC, email, website, phone, postal code, industry) | T + M | test_field_rules.py; M2 |
| SC-001 create Account + Contact under 1 min each | M | M3 |
| SC-002 search 500 Accounts / 1,000 Contacts under 2 s | T + M | test_search.py (bulk rows); M4 |
| SC-003 every endpoint refused without login | T | test_access_rules.py |
| SC-004 refusal / hiding without screen changes | T | test_record_permissions.py |
| SC-005 owner = creator 100% | T | test_owners.py |
| SC-006 first-time user | M | M8 |
| SC-007 001 still works | T + M | full pytest run; M1 |

## Manual browser checks

- **M1 Sidebar**: *(2026-12-23)* replaced by 003 quickstart M1, which checks the whole sidebar
  (with "Opportunities") and that "Accounts" and "Contacts" are marked as current on their pages.
- **M2 Accounts**: create an Account with only a name; then one with every field. Save with an
  empty name: "Account name is required." next to the name. Type the website `example.com`:
  it is saved as `https://example.com` and opens in a new tab. Type `javascript:alert(1)`: it
  is refused next to Website. Type the phone in full-width (`０７８－１２３－４５６７`): it is
  saved as `078-123-4567`. The list is sorted by name and shows the owner. Start editing, then
  Cancel: nothing changes.
- **M3 Contacts from an Account (SC-001)**: open an Account with no Contacts: the Contacts
  section says there are none yet and offers "New Contact". Click it: the Account is already
  chosen. Save: you are back on the Account page and the Contact is listed. Time it: create
  Account (name, phone, city) and then a Contact from its page, each in under 1 minute.
- **M4 Search (SC-002)**: with a few Accounts and Contacts (see below), type "kobe" in the
  Accounts search and "tana" in the Contacts search; matching rows appear in under 2 seconds
  (the 500 / 1,000-row timing is checked by test_search.py). Search for
  something that does not exist: a "no matches" message and a way to clear the search.
- **M5 Delete**: delete a Contact (confirm): it is gone from the list and the Account page.
  Open a Contact from an Account's Contacts section and delete it (confirm): you are back on
  that Account's page, and the Contact is no longer listed there (US5-1). Opened from the
  Contacts list instead, deleting takes you back to the Contacts list.
  Delete again but cancel: nothing changes. Delete an Account with 2 Contacts: the confirmation
  says 2 Contacts will lose their Account; after confirming, both Contacts are still in the
  Contacts list with an empty Account.
  *(2026-12-23, from 003)* An Account with Opportunities cannot be deleted: see 003 quickstart
  M10.
  *(2026-12-24, developer, from 004)* The delete is sent 5 seconds after the confirmation, with
  "Undo" (004 quickstart M12).
  *(2026-12-28, from 009)* The Account's question now always ends with "Its Activities will be
  deleted too.", after the sentence about the Contacts when there is one (009 FR-013, 009
  quickstart M4). The Contact's question does not change.
- **M6 Owner**: on an Account you created, change the owner to another active user: the new
  owner's name is shown. The owner drop-down lists only active users and shows no emails.
  Then, as an administrator, deactivate a user who owns an Account. Open that Account's edit
  form: the owner drop-down shows that user as selected, marked "(inactive)". Change only the
  phone and save: the phone is saved and the owner is still the same (deactivated) user (US6-7).
- **M7 Japan time**: set the PC's time zone to something other than Japan (for example UTC)
  and reload an Account page: created / last-changed times are still shown in JST (9 hours
  ahead of UTC), with "JST".
- **M8 First-time user (SC-006)**: give someone who has not used the app only their login
  details; without help they create an Account, add a Contact to it, and find both again with
  the search.

### Sample data for M4

The tasks add a small test helper that creates 500 Accounts and 1,000 Contacts in the **test**
database for the SC-002 timing test. For the manual check, create a few Accounts and Contacts by
hand (for example "Kobe Steel Works", "kobe bakery", "Osaka Foods"; "Aiko Tanaka", "Ken
Tanabe").
