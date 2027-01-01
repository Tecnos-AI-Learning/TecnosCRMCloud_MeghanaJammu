# Quickstart: Leads and Lead Conversion (004)

How to set up, test and check 004 by hand. Commands for PowerShell 5.1, one per line. Never open
or print `backend/.env`.

## Setup and tests

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
uv run alembic check
uv run pytest
cd ..\frontend
npm run build
npm run dev
```

Expected: `alembic current` = `0005 (head)`, `alembic check` finds no differences, every test
passes (001–003 included, SC-009), the frontend builds. Backend on `localhost:8000` as before.

## Coverage

**T** = pytest file in `backend/tests/` (short names: `leads` = `test_leads.py`, `fields` =
`test_lead_fields.py`, `stages` = `test_lead_stages.py`, `convert` = `test_lead_convert.py`,
`conc` = `test_lead_concurrency.py`, `perm` = `test_lead_permissions.py`, `dup` =
`test_duplicates.py`, `match` = `test_matching.py`, `timing` = `test_lead_timing.py`,
`access` = `test_access_rules.py`). **M** = manual check below. **U** = belongs to the undo phase
(left out if phase 6 is cut).

| Spec item | Test | Manual |
|---|---|---|
| US1-1, 1-2, 1-6 (create, no stage, sources) | T leads | M2 |
| US1-3, 1-4, 1-5 (required, email or phone, 002 field rules, full-width) | T fields | M2 |
| US1-7, 1-8 (stage backwards; only open stages) | T stages | M3 |
| US1-9 (page) | T leads | M3 |
| US1-10, 1-11 (groups, order, search, no matches) | T leads (with `clock`) | M1 |
| US1-12 (cancel) | — | M2 |
| US2-1..2-3 (Convert page, Account matches, "Use existing", no visible Accounts, "Choose an Account.") | T convert | M5 |
| US2-4, 2-5 (Contact part again on Account change, information line) | T convert | M5, M6 |
| US2-6..2-8 (Opportunity part, field rules, box not ticked) | T convert | M5 |
| US2-9, 2-10 (existing never changed; owner, inactive owner) | T convert | — |
| US2-11 (a failure in each part saves nothing; full-length Lead converts) | T convert | M6 |
| US2-12 (two Converts at once; 1213 / 1205 → `convert_try_again`) | T conc | M7 |
| 42 / 43 need `edit`; 43 with a hidden or unknown `account_id` = without it (plan review D, E) | T perm | — |
| Creates 11, 16, 24 unchanged after the split (Account deleted between check and insert; plan review B) | T contacts, opportunities (existing POST tests + flush unit tests) | — |
| US2-13, 2-14, 2-15 (converted page, "—", "Not available", deletes not blocked) | T leads, perm *(corrected 2026-12-23, analyze: was "convert"; tasks.md T019)* | M6 |
| US2-18 (Convert page without the right to edit the Lead) *(added 2026-12-23)* | T perm (42 / 43 → 403) | — (a refusal cannot be produced in the browser before 005) |
| US2-19 (Convert page or its Contact part cannot be loaded; "Try again") *(added 2026-12-23)* | T convert (500 body) | M5, M6 |
| US2-16 (hidden Account sentence on the Convert page) | T perm | — (tests only before 005) |
| US2-17 (Not a fit: no Convert) | T stages, convert | M4 |
| US3-1..3-5 (Not a fit, reason, note, Reopen, edit of a Not a fit Lead) | T stages | M4 |
| US3-6..3-8 (old screens; page reload; form keeps typing) | T conc, stages | M7 |
| US4-1, 4-2 (delete; converted not deletable) | T leads, stages | M8 |
| US4-3 (failed delete on all four record pages) | T (404 answers exist) | M8 |
| US4-4 (deleted Lead everywhere) | T leads, stages, convert | M7 |
| US5-1..5-5, 5-8 (warning on 11, 16, 36; normalising; similar names; field errors first; edits; `save_anyway` true / false never reaches the model) | T dup, match | M9 |
| US5-6, 5-7, 5-9 (hidden Account, hidden Contact / Lead, refused create) | T dup, perm | — (tests only before 005) |
| US6-1, 6-2 (owner on create; owner change, inactive) | T leads | M3 |
| US6-3..6-7 (central check: spy, refuse, hide; each Convert part) | T perm | — |
| US6-8 (not logged in, deactivated) | T access | — |
| US7-1, 7-2 (sidebar) | — | M1 |
| US7-3, 7-4 (screen sizes, keyboard) | — | M10, M11 |
| US8-1..8-6 (undo) **U** | — | M12 **U** |
| Edge cases: trimming, lengths, comparison, empty first name, no email | T fields, dup, match | — |
| Edge cases: Convert uses the Lead at the save; values copied; existing + existing + no Opportunity | T convert | — |
| Edge cases: converted / Not a fit Convert page or edit form opened by address | T convert, stages | M7 |
| Edge cases: chosen Account / Contact deleted, hidden or moved | T convert, conc | — |
| Edge cases: database down | T convert (failing commit) | — |
| Edge cases: undo wait, Account page "Delete" waits **U** | — | M12 **U** |
| FR-001–FR-007 | T leads, fields | M1–M3 |
| FR-008–FR-010, FR-019, FR-020 | T stages, conc | M4, M7 |
| FR-011–FR-018, FR-021–FR-023 | T convert, conc, perm | M5–M7 |
| FR-024, FR-025 | T leads | M8 |
| FR-026–FR-028 | T dup, perm, match | M9 |
| FR-029–FR-033 | T leads, perm, access | — |
| FR-034–FR-036 | — (errors: every T file) | M1, M10, M11 |
| FR-037–FR-041 **U** | — | M12 **U** |
| SC-001, SC-002, SC-011 | — | M2, M5, M13 |
| SC-003 | T timing | — (by hand on Dec 27 with demo data) *Note (2027-01-01, 010): checked by hand with the demo data (20 Leads), under 2 seconds (010, TC-03; D19 of 010).* |
| SC-004, SC-005 | T convert, conc | — |
| SC-006, SC-007 | T access, perm | — |
| SC-008 | T dup | M9 |
| SC-009 | full suite | — |
| SC-010 | — | M10 |
| SC-012 **U** | — | M12 **U** |

Hidden and refused records cannot be produced in the browser before 005: they are tested only by
pytest (`hide`, `refuse`).

## Manual checks

Each check at **375, 768 and 1280 px** (device mode) unless it says otherwise; the page never
scrolls sideways, text is at least 14 px, phone fields 16 px, company style.

- **M1 Sidebar and list**: "Leads" between Home and Accounts, marked on every Leads page (list,
  page, form, Convert page); Users only for administrators. The list opens on "Open", oldest
  first; "Not a fit" shows the reason, "Converted" the converted date; search "kobe" / "tana"
  keeps the group and order; no matches shows a message and a way to clear. Phone: cards.
  *(Added 2026-12-23, analyze:)* this replaces the sidebar part of 003 quickstart M1 (the
  sidebar is now Home, Leads, Accounts, Contacts, Opportunities, [Users], My Password).
- **M2 Create**: only last name, company and email → page shows New, owner = me. All fields with
  source "Exhibition". Empty last name / company, no email and no phone (message next to both),
  a full-width email (converted). Cancel saves nothing. Timing SC-001 on a phone: under 1 minute.
- **M3 Page and edit**: every field, owner, created / changed in JST. Edit: stage Qualified →
  Contacted (no question); only open stages offered; change the owner; an inactive owner shows
  "(inactive)".
- **M4 Not a fit and Reopen**: Mark as Not a fit without a reason ("Choose a reason."), "Other"
  without a note, a normal reason; Cancel changes nothing; the edit form shows the stage as text
  with reason and note; no Convert offered; Reopen in Contacted with the warning; buttons disabled
  while saving; keyboard only, focus as on 003's Opportunity page.
- **M5 Convert, new company**: from a Qualified Lead: Account "Create new" chosen, Contact
  "Create new", box ticked, name = company, stage shown as New. Convert without a close date
  ("Expected close date is required." next to it), then with one → the converted page shows who,
  when (JST) and three links. Timing SC-002: under 2 minutes. *(Added 2026-12-23, US2-19:)* stop
  the backend and open the Convert page of an open Lead → "Something went wrong, please try
  again." with a link to the Lead's page, and no form; the link works after the backend is
  started again.
- **M6 Convert, existing company**: a Lead matching an Account by name with other case / spaces:
  the match shows name, city, owner; nothing chosen ("Choose an Account." on Convert). Choose it:
  Contact matches first, the focus stays on the Account choice; change to another Account and
  back: the Contact part is worked out again, the Opportunity fields keep their text. A Contact
  with the Lead's email in another Account: the information line with a link. Untick the box →
  converted without an Opportunity ("—"). Delete the created Contact → the Lead shows "—".
  *(Added 2026-12-23, US2-19:)* on the Convert page, type an Opportunity name and choose an
  existing Account; stop the backend; change the Account → the Contact part shows the message
  and "Try again", "Convert" is disabled, the Account choice and the typed name are kept; start
  the backend; choose "Try again" (also with the keyboard) → the Contact part loads for the
  Account chosen now, "Convert" works again, and the focus is never lost (it is on the Contact
  part's heading, not on the page's start).
  *(Added 2026-12-24, developer:)* with a matching Account and nothing chosen, the Contact part
  shows "Choose an Account first." and "Convert" can be used: Convert → "Choose an Account." next
  to the Account choice, focus there, nothing sent. Choose "Use existing" without an Account from
  the list → the same with "Choose an Account from the list.". A message at the top of the
  Convert page (for example the server stopped while converting) puts the focus on the page
  heading; a field error puts it on the first field with an error.
  *(Added 2026-12-24, developer, research §12 (a):)* the links in the information line about a
  Contact with the same email say "(opens in a new tab)" and open in a new tab; the Convert page
  keeps every choice and typed value.
- **M7 Two browsers** (1280 px is enough): convert the same Lead in both → the second gets "This
  Lead has already been converted." and nothing is created. Edit form open in A, Not a fit in B,
  save in A → message, typing kept, link to the Lead. Mark as Not a fit in A after B converted →
  message at the top, page reloads. Open `/leads/<id>/edit` and `/leads/<id>/convert` of a
  converted and a Not a fit Lead by address → message with a link, no form. Delete the Lead in
  B, act in A → not-found page with a link to the Leads list.
- **M8 Delete**: delete an open and a Not a fit Lead ("Delete <name>?", Cancel keeps it); a
  converted Lead offers no Delete. **On each of the four record pages** (Lead, Account, Contact,
  Opportunity): delete a record already deleted in a second browser → not-found page with the
  link to the list (board for Opportunities); delete while the server is stopped → message at the
  top, focus on the heading.
- **M9 Duplicate warning**: Account "  kobe  STEEL works " next to "Kobe Steel Works" → "This
  Account may already exist:" with name, city, owner as a link; the focus is on the warning and a
  screen reader announces it; "Save anyway" saves. "Kobe Steel Works" next to "Kobe Steel" → no
  warning. Contact with a known email; same full name in the same Account (warning) and in
  another Account (none). Lead with the email or full name and company of an open Lead (warning),
  of a Not a fit Lead (none). A field error and a match → only the field error first. Change a
  compared field after the warning → "Save anyway" goes away. Edit to a matching value → no
  warning.
  *(Added 2026-12-24, developer, research §12 (a)–(c):)* each link in the warning says "(opens
  in a new tab)" and opens in a new tab; the form keeps everything typed. Changing a field that
  is not compared (for example the Account's city) keeps the warning. "Save anyway" with a field
  made invalid meanwhile (for example a Contact's phone of 41 characters) → the warning goes
  away, the field error is shown, the focus is on that field. "Save anyway" with the backend
  stopped → the message at the top, the warning and the typing stay, the focus is on the
  warning. While a save runs, both buttons are disabled.
- **M10 Screen sizes**: list, page, form, Convert page (match lists as cards on a phone, one
  column), Not a fit and Reopen dialogs, duplicate warning: no sideways scrolling at 375 / 768 /
  1280 px.
- **M11 Keyboard only**: create, edit, Not a fit, Reopen, Convert (radio choices, lists), delete
  and "Save anyway" without the mouse.
- **M12 Undo** **U**: on each of the four record pages: delete and wait 5 seconds (deleted);
  delete and Undo (kept, focus back on Delete); delete and go to another page, refresh, close the
  tab, log out (kept each time); *(added 2026-12-23)* delete, leave through the address bar
  (type another address, for example `https://example.com`), press Back, wait more than 5
  seconds: the record still exists (check in a second tab or by refreshing); during the wait the
  other buttons are disabled and the focus is on Undo. The Contact's question is "Delete <name>?". An Account whose page shows an
  Opportunity: the refusal at once, focus on the heading; "Delete" is disabled until both
  sections have loaded or failed. Keyboard only. *(2026-12-24, developer, T076, S2:)* delete
  in tab 1 and log out in tab 2 within 5 seconds: when the wait ends tab 1 shows the login page;
  after logging in the record still exists. Delete in tab 1 as user A and log in as user B in
  tab 2 within 5 seconds: when the wait ends tab 1 loads again with user B's name in the header;
  the record still exists. *(2026-12-28, from 009:)* the questions of the Account and the
  Opportunity now end with "Its Activities will be deleted too."; the Contact and the Lead keep
  "Delete <name>?". During the wait the Activities section and an open Activity form cannot be
  used; after "Undo" the Activities and the typed text are still there (009 quickstart M4).
- **M13 First-time user** (SC-011, before the presentation): with only login details, create a
  Lead, convert it and open the new Account, Contact and Opportunity from the Lead's page.
