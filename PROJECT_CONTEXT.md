# PROJECT_CONTEXT.md: Tecnos CRM Cloud

Hand-off note for any new Claude chat. Read this, `CLAUDE.md` and `.specify/memory/constitution.md` first, then run `git log --oneline -10` and check section 6 to see where we are.

## 1. What this is

A training assignment: build a sales CRM web app (similar in features to a Sales Cloud CRM, but our own product) using **spec-driven development (SDD)** with [GitHub Spec Kit](https://github.com/github/spec-kit).

- GitHub: `https://github.com/Tecnos-AI-Learning/TecnosCRMCloud_MeghanaJammu` (branch `main`)
- Local folder: `C:\Users\jammu.meghana\Downloads\TecnosCRMCloud_MeghanaJammu`
- Managers review the whole project folder, so the `specs/` documents matter as much as the code.
- The developer knows Salesforce well (studied for the Platform Administrator exam), so Salesforce ideas such as profiles, roles and lead conversion can be used as a guide. But the name, look and wording must be our own (constitution principle VI).

## 2. Deadline and schedule

- **Presentation (PPT): Jan 5, 2027.** PPT is prepared on Jan 4.
- Holidays Dec 29 – Jan 3. Dec 28 is a company party: do not plan work for it.
- Available time: **Mon Dec 21, Wed Dec 23, Fri Dec 25: at least 6 hours each. Tue Dec 22, Thu Dec 24: at most 4 hours each.** About 26 hours on these five days.
- **Weekend added (Dec 22): the developer also works on Sat Dec 26 and Sun Dec 27.** Dec 28 (party) and Dec 29 – Jan 3 (holidays) stay free.
- Managers said: build as much as you can. So the **build order matters**: the app must work after every feature, and features not finished in time are simply left out.

## 3. How we work (two Claude chats)

- **Claude Code in VS Code** runs the `/speckit-*` skills and makes all code changes.
- **A second Claude chat** (Claude desktop app) plans with the developer, writes the prompts to paste into VS Code Claude, and reviews what VS Code Claude produced (specs, plans, code, tests).
- Commits, merges and pushes only when the developer says so.
- Work on each feature happens on its own branch (e.g. `001-foundation`), merged into `main` when the feature is finished.
- **Independent review (fixed step, from 002 on)**: in every feature's last phase, after the polish tasks and before `/speckit-converge`, run `/code-review high` and `/security-review` on the feature branch, fix what they find (spec / research first if a rule changes), then re-run the tests.

## 4. Build order (one spec per feature, each one a safe stopping point)

| # | Feature | Planned day | If we stop after this, the app has… |
|---|---|---|---|
| 001 | **Foundation**: login (JWT), users, first admin created by a seed script (no self-registration), app layout with sidebar, health check, the central permission-check layer (allows everything for now), the API error format | Mon Dec 21 | A working app shell with login |
| 002 | **Accounts + Contacts**: create, view, edit, delete, list; an account shows its contacts | Tue Dec 22 | A basic customer list |
| 003 | **Opportunities + pipeline board** ⭐ most important: stage, amount, close date, probability, linked account, a board by stage, won / lost; works on phone, tablet and PC (every page, including 001 and 002) | Wed Dec 23 | A real sales CRM |
| — | **001 review fixes** (branch `001-review-fixes`, list below in section 6) | Wed Dec 23, after 003 is merged | The same app, with the 001 findings fixed |
| 004 | **Leads + lead conversion**: lead stages New, Contacted, Qualified, Converted, Not a fit. A Lead is one person and their company, without linked Contacts. Converting creates a Contact, an Opportunity and a new Account, or uses an existing Account. Also a duplicate warning with "Save anyway" for Account names and for Contacts (same email, or same name in the same Account) | Wed Dec 23 as far as possible, finished Thu Dec 24 | The full sales cycle |
| 009 | **Activities + My Day**: log a call, visit, email or note in about 10 seconds on an Account or Opportunity, with a next action and due date. Home shows follow-ups due, overdue deals and quiet deals. On other pages, a movable panel shows the user's top 3 quiet deals; it can be made small but not closed. Quiet = open, with no change or activity for 14 days | Started Thu Dec 24, finished Fri Dec 25 | Daily follow-up for each salesperson |
| 008 | **AI assistant** (Anthropic API, key in `backend/.env` only, reads CRM data only through the central permission check): first a "Prepare me for a visit" summary on the Account and Opportunity pages, reading only records the user may see; then, if time allows, filling in an Account or Contact form from a photo | Fri Dec 25, after 009 | An AI assistant that reads CRM data only through the central permission check, so the rights of 005 apply to it without changes |
| 005 | **Roles and access** (required): four fixed roles, not editable in the app: **Sales Rep** (own records; cannot delete Accounts or Opportunities), **Sales Manager** (own and team's records), **CEO** (sees everything, changes nothing), **Administrator** (everything, and manages users). Each Sales Rep has a manager. The role replaces the user type from 001: administrators stay Administrators, standard users become Sales Reps. Administrators get a read-only "Who can do what" page with the team tree and the rights | Sat Dec 26 (required, must not slip), then the AI assistant (008) is tested again with each role | Security: what each user can do and whose records they see |
| 010 | **Demo data** (its own small spec, `specs/010-demo-data`; details below) **and a full check** of the whole app | Sun Dec 27 | A convincing demo for the presentation |
| 007 | **Dashboard**: pipeline by stage, won vs lost, amounts by month | Sun Dec 27, only if time is left | Charts |

**003 timing and merge (decided Dec 23).** 003's work may be committed after any of its 8 phases, but 003 is merged into `main` only after its phases 7 and 8 and a Converged result of `/speckit-converge`. If Dec 23 is not enough, 003 phase 7 (followed by phase 8 and `/speckit-converge`) moves to the morning of Thu Dec 24, before the 001 review fixes. **Each of 003, the 001 review fixes and 004 starts only after the one before it is merged** into `main`.

**Feature numbers (decided Dec 22; build order changed Dec 23).** The existing numbers are kept, because the finished specs refer to them. The build order is now 001, 002, 003, the 001 review fixes, 004, 009, 008, 005, 010 demo data and full check, then 007 if time is left (changed Dec 23: 008 now comes before 005). **Why 008 may come before 005**: the AI assistant reads all CRM data only through `permissions.require` and `permissions.visible_records`, so when 005 fills in the central permission check, the AI follows each role's rights without any change to 008. Number **006 is not used**: 005 Roles and access replaces both the old "005 Profiles" and "006 Roles", so older specs that mention "005 Profiles" or "006 Roles" mean 005 Roles and access. Custom roles made by an administrator are future work. **Demo data gets number 010** (decided Dec 22). Because the build order is not the number order, **every `/speckit-specify` prompt must name the exact folder** (for example `specs/009-activities`, `specs/010-demo-data`), so Spec Kit does not pick the next free number by itself.

The table only gives the outline: **the details of each feature are decided in its own spec.**

**Demo data (Dec 27, after 008 and 005, because it needs all the tables; its own small spec):**
- A setup command fills a separate demo database, never the normal or the test database, and refuses to run on any other one. It can be reset and run again.
- All dates are counted back from the day it runs, so quiet, overdue and recently closed deals are always right. It is run again on Jan 4 or 5.
- It creates one CEO, two Sales Managers and four Sales Reps, plus an Administrator, each rep with their own Leads, Accounts, Contacts, Opportunities and Activities. A few deals have a realistic history for the AI summary.
- All company and person names are invented; no real companies.
- The password for the demo users is typed in the terminal when it runs. It is never stored in code or documents.

**Connected effects to settle in each spec:**
- **005**: the owner drop-down offers only users the current user may hand records to; screens hide buttons the user may not use (needs a small change to the 001–004 and 009 screens). Replacing the user type with the role changes the 001 Users page, the user form, the first-admin setup command and the sidebar rule for "Users". Because 008 is built before 005, **005's spec must include tests of the AI assistant with each role** (Sales Rep, Sales Manager, CEO, Administrator).
- **009**: who may see an Activity follows its Account or Opportunity, not only the Activity's owner. My Day changes 001 FR-019 (Home).
- **004**: the duplicate warning must not reveal the owner or details of a record the user may not see. The duplicate warning changes the 002 Account and Contact create forms.
- **008**: reads only through the central permission check. Its tests use the shared `spy`, `refuse` and `hide` helpers in `backend/tests/conftest.py`, so refused and hidden records are tested before 005 exists. To settle in its spec: an AI summary is not saved, or a saved one is never shown to another user, because that user may have different rights.

**If we run late, cut in this order:** (1) photo to fields (008), (2) moving the quiet panel (009), (3) similar-name matching (004 duplicate warning). **Tests and browser checks are never skipped to save time.**

**Planned additions (only if time is left, after the demo data and full check):**
- Linking Contacts to an Opportunity (which people take part in a deal): out of scope in 003's spec; a possible later addition.
- Import from CSV for Accounts and Contacts (goes through the permission layer and sets the owner).
- Japanese screen language with an EN / 日本語 switch in the header.
- Multi-currency: more currencies on Opportunities, with exchange rates kept by an administrator, and totals converted to JPY.

Rules that keep later features safe to add or to leave out:
- **Every business record has an owner (a user) from the start**, so roles (005) only change who can see what, with no changes to the business tables. (005 does add a role and a manager to the `users` table.)
- **One central permission-check layer exists from 001** and allows everything. Roles and access (005) fill it in, so no screen or endpoint has to be rewritten. Until 005 is built, everyone simply has full rights.

**Out of scope** (put on a "future work" slide): record types, page layouts, permission sets and permission set groups, custom roles made by an administrator, a report builder, profile picture, data-science features (such as win probability or forecasting). The AI assistant (008) is **in scope**; only win probability and forecasting stay out.

## 5. Decisions so far

| Area | Decision |
|---|---|
| Backend | Python 3.13 (managed by uv, not installed system-wide; the system Python is 3.15), FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| Database | MySQL (already installed on the PC) |
| Frontend | React + Vite, plain JavaScript, plain CSS, no state library |
| Auth | bcrypt passwords, JWT as `Authorization: Bearer <token>` |
| Spec Kit | CLI 1.5.1, set up with `specify init --here --integration claude --script py` (Python scripts, so PowerShell 7 is not needed). No extensions installed (the git extension auto-commits, so it was left out). |
| Constitution | v1.0.0 (Dec 21): six principles. `/speckit-clarify` and `/speckit-analyze` are required for every feature. `/speckit-checklist` is required for large features (001, 003) and optional for small ones; `plan.md` records which. |
| AI | Anthropic API key provided; used only by the backend; the key lives only in `backend/.env`. **Only made-up customer data may be sent to the AI**, unless the company approves real data. |
| Times | Stored in UTC (as in 001); shown to every user in Japan time (Asia/Tokyo, JST), whatever their computer's setting. "Today" (e.g. an overdue close date) is counted in JST. Date-only fields (e.g. close date) have no time zone. |
| Currency | JPY is the main currency. From 003, every money amount is stored with a currency code (default and, for now, only choice: JPY), so multi-currency can be added later without changing tables. Confirmed in 003's spec (FR-010). |
| Screen language | English for now. All API errors have fixed codes, so a later Japanese toggle can translate messages on the screen by code. |

Foundation design decisions (details in `specs/001-foundation/`):

| Area | Decision |
|---|---|
| Error format | Every API error is `{"error": {"code", "message", "fields"}}` (`fields` only for validation errors) |
| Permissions | One module, `backend/app/permissions.py`: actions read / create / edit / delete, list visibility, user management. Allows everything for active users until 005 Roles and access |
| Record owner | `OwnedMixin` adds `owner_id` (→ users) to every business table from 002 |
| Ending logins | `token_version` on each user, carried in the JWT; raised to end all of a user's logins |
| Login blocking | Per email, 5 failures in a fixed 15-minute window from the first failure → blocked 15 minutes |
| Passwords | At least 8 characters, at most 72 bytes (UTF-8) |
| First admin | Setup command creates it only when no users exist |
| Tests | Separate test database; tests refuse to run if it is missing or the same as the real one |

## 6. Status

| Step | Status |
|---|---|
| Setup: Spec Kit, README, CLAUDE.md, .gitignore, GitHub repo | Done, pushed (Dec 21) |
| Constitution v1.0.0 | Written, reviewed (Dec 21) |
| Environment | `.env` safety hook committed (98e2cd6). MySQL databases `tecnos_crm` and `tecnos_crm_test` (utf8mb4) exist, user `tecnos_app` has rights on both; `backend/.env` filled in by the developer. Branch `001-foundation` pushed (Dec 21) |
| 001 Foundation | Spec, plan, checklist (39/39) and tasks (61) done; `/speckit-analyze` passed. Implementing in chunks, testing and committing after each. **Phase 1 Setup (T001–T004)**: done, committed (9dd1a17). **Phase 2 Foundational (T005–T023)**: done, committed (03d7fa7). **US1 + US2 (T024–T035)**: done, committed (e4b5175). **US3 + US4 (T036–T043)**: done, committed (8945317); browser checks M2 and M4 still to be done by the developer. Docs: contracts/api.md setup messages and two accepted risks in research.md (§5, §9) added. **US5 (T044–T053)**: done, committed (7363349); browser checks M5 and M6 still to be done by the developer. **US6 (T054–T056) + Polish (T057–T060)**: done, committed (a091916); 210 tests pass, frontend builds. **T061**: done Dec 21: the developer ran browser checks M1–M7 and all passed, including the timings (SC-001, SC-002); the SC-006 first-time-user check is **not done yet** and must be done before the presentation. **`/speckit-converge` (Dec 21): Converged**, no tasks added. **Merged into `main` (Dec 21)** (c6470ca). SC-006 first-time-user check still open |
| 002 Accounts + Contacts | Started Dec 21 on branch `002-accounts-contacts`. Spec done and clarified (4 questions: Contacts kept when their Account is deleted; owner changeable by editors to active users; field rules with full-width → half-width; fixed industry list). `/speckit-plan` done (Dec 21): plan, research, data model, contracts, quickstart; `/speckit-checklist` skipped (small feature). Plan reviewed; small document fixes (Dec 21): edit forms send owner / Account only when changed, inactive owner shown as "(inactive)", website scheme only at the start, dash characters in phone / postal code, no `passive_deletes`, M5 / M6 additions. `/speckit-tasks` done (Dec 21): 57 tasks in 5 phases (T001–T014 setup + foundational, T015–T028 Accounts + owners + "Accounts" sidebar entry, T029–T042 Contacts + "Contacts" sidebar entry, T043–T053 search + delete, T054–T057 polish and final checks). `/speckit-analyze` passed (Dec 21): 0 critical; all 13 findings fixed in the documents. **Phase 1 Setup + Foundational (T001–T014)**: done Dec 22, committed (97f4942): models, migration 0002, field rules, search helper, `/api/choices/*` (endpoints 20–22), fixtures, route check; 409 tests passed. **Phase 2 Accounts + owners + "Accounts" sidebar entry (T015–T028)**: done Dec 22, committed (f2a86c7): endpoints 10–13, `services/owners.py`, Accounts list / page / form, JST times, sidebar entry; 474 tests passed, frontend builds. The developer ran browser checks M1 (Accounts part), M2 (without search), M6 and M7: all passed. **Phase 3 Contacts + Account's Contacts section + "Contacts" sidebar entry (T029–T042)**: done Dec 22, committed (1ea9068): endpoints 15–18 (a Contact's `account` always checked through `visible_records`, one query per list), Contacts list / page / form, Contacts section on the Account page, sidebar entry, 001 quickstart M4 note; 543 tests passed, frontend builds. The developer ran browser checks M3 (with the SC-001 timing) and the full M1: both passed. **Phase 4 Search + delete (T043–T053)**: done Dec 22, committed (49ad7dc): `?q=` on endpoints 10 and 15 (applied after `visible_records`), endpoints 14 and 19 `DELETE` (204; the database's ON DELETE SET NULL keeps an Account's Contacts), search box on both lists, Delete on the Account page (count from its Contacts section) and the Contact page; 584 tests pass, frontend builds. SC-002 timing (500 Accounts, 1,000 Contacts, test database): Accounts search 0.014 s, Contacts search 0.016 s, Accounts full list 0.035 s, Contacts full list 0.071 s (limit 2 s). The developer ran browser checks M4 and M5: both passed. **Phase 5 Polish + final checks (T054–T057)**: done Dec 22, fixes committed (d242daf). Two phase 4 review fixes: the "every endpoint 10–22" spy check is now one parametrized test (one case per endpoint, each passes alone) instead of a shared set checked by a last test; on the Account page, Delete also works when the Contacts section fails to load (the question then gives no number). **T054** review: no problems found in the 002 backend files or screen text. **Independent review** (`/code-review high` + `/security-review` on the branch): 2 findings fixed (the Contact edit form now also sends an unchanged, non-empty `account_id`, so a save after its Account was deleted is refused next to the Account field; an Account deleted between the check and the commit gives the same 422 `account_id` instead of a 500) plus 1 security note fixed (`?account_id=` of an Account the user may not see answers `[]`, like an unknown one); research.md §1, §9, §13 updated. **T055**: 603 tests pass, `alembic current` = `0002 (head)`, frontend builds. **T056**: the developer ran M1, a final pass of M2–M7 and the "Account deleted while the Contact edit form is open" check: all passed. **M8 (SC-006, first-time user) still open**: to be done before the presentation. **T057**: this row. All 57 tasks done. **Commits**: phase 1 97f4942, phase 2 f2a86c7, phase 3 1ea9068, phase 4 49ad7dc, phase 5 fixes d242daf. **Merged into `main` (c341610), `main` pushed.** M8 (SC-006, first-time user) still open: to be done before the presentation |
| 003 Opportunities + pipeline board | Started Dec 22 on branch `003-opportunities`. Spec done (8 user stories) and clarified Dec 22 (5 questions: closed Opportunities stay editable except stage and closed date; Won needs an amount, 0 allowed; largest amount 999,999,999,999 yen; reopening from the board or page warns first; a note is required for lost reason "Other") plus 6 developer corrections (out-of-date screens never silently reopen or re-close; board reloads after a move refused because someone else changed the Opportunity; list shows open first; expected close date years 2000–2100; Account delete checks permission before the Opportunities rule; owner listed in FR-003), and 3 follow-up decisions on out-of-date edit forms and pages (FR-019). Short dated notes added to 001 FR-018 and 002 US5 / FR-004. **Phone, tablet and PC added Dec 22** (6cb5dd0): User Story 9 (P2), FR-038, SC-011, tested at 375 / 768 / 1280 px, for the login page and every page after login including 001 and 002; User Story 8 and FR-034 / FR-035 adjusted (on a phone the menu is hidden when a page opens; the remembered choice is for tablet and PC only); dated notes at the 001 and 002 "desktop browser" assumptions. **`/speckit-plan` done (Dec 22)**: plan, research, data model, contracts (endpoints 23–34, 14 changed; nine new 409 codes), quickstart (coverage table, manual checks M1–M17 at 375 / 768 / 1280 px). `/speckit-checklist` **will be run** (large feature). Build order in 8 steps (plan.md). **Plan review fixes (Dec 22)**: Account delete uses the foreign key only (ON DELETE RESTRICT; 409 only for MySQL 1451 on `fk_opportunities_account_id_accounts`, no read of Opportunities, so no exception to the constitution); phone up to 767 px, tablet 768–1023 px, PC from 1024 px (six board columns fit at 1280 px); phone move keeps the shown stage; Lost / Reopen dialogs stay open on 422, lost connection and 500; Lost edit rules use the values after the edit; locked read and all FR-019 edit rules in build step 2; permission test helpers move to `conftest.py`; touch check by emulation (real device optional). **`/speckit-checklist` done (Dec 22)**: `checklists/pipeline.md`, 40 items. **Checklist reviewed (Dec 23)**: 21 items satisfied as written; 19 gaps fixed in the spec and plan documents (one dated Clarifications entry): field-by-field last save wins on an open edit form; later move wins between open stages; reopen from a screen showing the other closed stage clears reason and note (accepted); Won refused for a missing amount reloads the board only when the card showed an amount; "Account not available" chosen in the edit form and not sent; a reload keeps the view and the phone's shown stage; amount comma / "¥" / leading-zero rules; "Overdue" in the Account section; six columns at 1280 px; tablet tables wrap or scroll in their own box; header may use two rows at 375 px; dialog and phone-menu focus; text at least 14 px (001 / 002 hint, error and badge texts in build step 7), fields 16 px on a phone; "Delete <name>?" and "Choose All or My Opportunities."; Lost / Reopen questions stay open or close by answer; message at the top until the next action; timings with start and end points. All 40 items ticked. **`/speckit-tasks` done (Dec 23)**: 88 tasks (T001–T088) in 8 phases, one per build step (1 table and shared rules; 2 list, page, form, edit, delete, Account delete rule, sidebar entry (MVP); 3 Won, Lost, reopen; 4 board with "Move to"; 5 drag and drop; 6 Account section and header menu button; 7 phone and tablet layout for the 001 / 002 screens; 8 polish, independent review, final checks). **Reviewed and corrected by the developer (Dec 23)**, 12 corrections: phone cards only for `.table-box .data-table`, stage cells no-break; temporary one-column phone layout (menu above the page until phase 6); wrapping of page header, buttons and search box plus smaller page padding moved to phase 2; 16 px phone fields with selectors as strong as the existing ones; tests never use the PC's real date; older-snapshot tests release their lock; a failed choices load is not cached; board reload keeps the old board, ignores older answers, keeps the board when the reload fails; drag-and-drop details; dialogs stay open for every status of 500 or above; small fixes (SC-003 checked by `test_board.py`, by hand later with the 010 demo data; "open first, then closed" checked by hand in phase 3); every phase updates this row before its commit; 003 merged only after phases 7, 8 and Converged (section 4). **`/speckit-analyze` (Dec 23)**: first run 0 critical, 2 high, 2 medium, 8 low; all 12 fixed in the documents (spec SC-009 wording; research §11, §12, §14; quickstart coverage and M9; tasks T018, T020, T023, T027, T034, T036, T037, phase 2 checks, coverage table); second run: 0 critical, 0 high (1 low wording note, fixed). **Two document fixes before the code (Dec 23)**: the older-snapshot tests (T021, T057, research §9) put back the `client` fixture's `get_db` override instead of only removing it; wrong value types (a number, `true`, a list, an object) never give a 500 (T006, T015, T026, T047, research §2; `description` and `lost_note` stay `str | None` as in 002). **Phase 1 Table and shared rules (T001–T017)**: done Dec 23: model and migration 0003 (`opportunities`, foreign key `fk_opportunities_account_id_accounts` ON DELETE RESTRICT), `clock.today_jst()`, the nine 409 codes, the Opportunity field rules, endpoints 33 / 34, `make_opportunity`, `spy` / `refuse` / `hide` moved to `conftest.py`; `alembic current` = `0003 (head)`, `alembic check` finds no differences; phase test files 317 passed, full suite **795 passed**, frontend builds. **Browser checks for phase 1 still open** (002 quickstart M1 and a short M2: the app works as in 002). **Next**: phase 2 (T018–T042) |
| 004, 005, 007, 008, 009, demo data | Not started (006 is not used, see section 4) |

**001 review findings (Dec 22)**

- To fix on a separate branch `001-review-fixes` (planned Dec 23, after 003 is merged and before 004). The 001 spec and research are updated first, then the code. Fix (b) may need a small database change, which would be the next migration after 0003:
  - (a) login blocking counted atomically (no lost updates, no 500 on the first insert);
  - (b) a limit on wrong current-password attempts on My Password;
  - (c) the logout race in `auth.jsx` that can loop between `/` and `/login`;
  - (d) settings `JWT_EXPIRE_MINUTES` and the `LOGIN_*` limits must be at least 1;
  - (e) delete expired `login_attempts` rows.
- Accepted, already documented in 001 `research.md`: changing your own password keeps your other logins (§2, §3); blocking per email only (§5); the last-administrator race (§14).

## 7. Environment notes (Windows)

- Windows 11, PowerShell 5.1: no `&&` and no `<` redirection, so run each command on its own line.
- `uv` and the `specify` CLI are installed for the user.
- MySQL asks for the root password. **Type the password in the terminal; never paste it into chat.**
- The Git name and email are set for this repo only (`git config` without `--global`).
