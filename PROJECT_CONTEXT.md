# PROJECT_CONTEXT.md: Tecnos CRM Cloud

Hand-off note for any new Claude chat. Read this, `CLAUDE.md` and `.specify/memory/constitution.md` first, then run `git log --oneline -10` and check section 6 to see where we are. The story of finished steps is in `PROJECT_HISTORY.md`; read it only when you need it.

## 1. What this is

A training assignment: build a sales CRM web app (similar in features to a Sales Cloud CRM, but our own product) using **spec-driven development (SDD)** with [GitHub Spec Kit](https://github.com/github/spec-kit).

- GitHub: `https://github.com/Tecnos-AI-Learning/TecnosCRMCloud_MeghanaJammu` (branch `main`)
- Local folder: `C:\Users\jammu.meghana\Downloads\TecnosCRMCloud_MeghanaJammu`
- Managers review the whole project folder, so the `specs/` documents matter as much as the code.
- The developer knows Salesforce well (studied for the Platform Administrator exam), so Salesforce ideas such as profiles, roles and lead conversion can be used as a guide. But the name, look and wording must be our own (constitution principle VI).

## 2. Deadline and schedule

- **Presentation (PPT): Jan 5, 2027.** PPT is prepared on Jan 4.
- Holidays Dec 29 – Jan 3.
- *(2026-12-28, developer)* **Hours**: about 5 hours on Dec 28 and on Dec 29; about 4 hours a day from Dec 30 to Jan 2, more when possible.
- **Goal: all important work is finished on Jan 2.** Jan 3 is a reserve and the last day for code. Jan 4 is for the slides and practice.
- Managers said: build as much as you can. So the **build order matters**: the app must work after every feature, and features not finished in time are simply left out.

## 3. How we work (two Claude chats)

- **Claude Code in VS Code** runs the `/speckit-*` skills and makes all code changes.
- **A second Claude chat** (Claude desktop app) plans with the developer, writes the prompts to paste into VS Code Claude, and reviews what VS Code Claude produced (specs, plans, code, tests).
- Commits, merges and pushes only when the developer says so.
- Work on each feature happens on its own branch (e.g. `001-foundation`), merged into `main` when the feature is finished (or an approved part of it: constitution, principle I).
- **Independent review (fixed step, from 002 on)**: in every feature's last phase, after the polish tasks and before `/speckit-converge`, run `/code-review high` and `/security-review` on the feature branch, fix what they find (spec / research first if a rule changes), then re-run the tests.

## 4. Build order (one spec per feature, each one a safe stopping point)

**The build order that is valid now (2026-12-30, developer).** 008 comes before 007, because Mr. Okazaki suggested the AI summary and forecasting is an extra. The gradient backgrounds are not built (professional look, white company style). 016 is optional. *(2027-01-01, developer:)* **014 and 016 are not built**; they go on the "Future work" slide. 012 Stage bar is the last feature. The days and hours are in section 2.

| Order | Step | State |
|---|---|---|
| – | 001 Foundation, 002 Accounts + Contacts, 003 Opportunities + board, 001 review fixes and company style, 004 Leads + conversion | done |
| – | 009 Activities, part 1 (phases 1 to 3) | done |
| 1 | Icons and our own app logo (001, T072 to T076) | done |
| 2 | 005 Roles and access (required) | done |
| 3 | **015 Japanese switch** (`specs/015-japanese`), a must | done |
| 4 | 013 Activities page (before the presentation) | done |
| 5 | 011 Opportunity filter and sort (the stage filter is a must-have of the training guide) | done |
| 6 | 008 AI assistant | done |
| 7 | 007 Expected revenue (`specs/007-expected-revenue`): a Forecast field and one chart on Home | done |
| 8 | 010 Demo data and full check | done |
| 9 | 009 part 2 (My Day, quiet panel that can be moved and dragged, final phase), then **010 is run again** | **now**: built, checked, reviewed and Converged; only the merge is open |
| 10 | 012 Stage bar, **the last feature** *(2027-01-01)* | next |
| – | 014 Log stage changes automatically (an extra) | **not built** *(2027-01-01, developer)*: future work |
| – | 016 Licenses | **not built** *(2027-01-01, developer; before: optional, to be decided on Jan 2)*: future work |

**Rules for folders and merges**

- **Every `/speckit-specify` prompt must name the exact folder** (for example `specs/013-activities-page`), so Spec Kit does not pick the next free number by itself. The build order is not the number order.
- Number **006 is not used**: 005 Roles and access replaces both the old "005 Profiles" and "006 Roles". Older specs that mention one of them mean 005 Roles and access.
- A feature is merged into `main` only after `/speckit-converge` says Converged, and the next feature starts only after that merge. Exception: a feature merged in parts (constitution, principle I), now only 009.
- **The details of each feature are decided in its own spec.** This section gives only the outline and the decisions made before the spec exists.

### Finished features

- **001 Foundation** ([specs/001-foundation](specs/001-foundation/)): login, users, first administrator by a setup command (no self-registration), app layout, permission-check layer, API error format. Later in 001: review fixes, company style, icons and logo.
- **002 Accounts + Contacts** ([specs/002-accounts-contacts](specs/002-accounts-contacts/)): create, view, edit, delete, list, search.
- **003 Opportunities + pipeline board** ([specs/003-opportunities](specs/003-opportunities/)): stages, board, won / lost / reopen; every page works on phone, tablet and PC.
- **004 Leads + lead conversion** ([specs/004-leads](specs/004-leads/)): also the duplicate warning and the 5-second undo on delete (frontend only, no soft delete).
- **009 part 1** ([specs/009-activities](specs/009-activities/)): log and delete an Activity, Done / Not done, on Accounts and Opportunities.
- **005 Roles and access** ([specs/005-roles-access](specs/005-roles-access/)): four fixed roles (Sales Rep, Sales Manager, CEO, Administrator), who sees and does what, new owner, the page "Who can do what". Licenses with a seat limit are not part of it *(2026-12-29, developer)*: see 016 (not built, 2027-01-01).
- **015 Japanese switch** ([specs/015-japanese](specs/015-japanese/)): "EN / 日本語" in the header and on the login page, all texts and messages in both languages. Stored values stay English, and what users typed is never translated. Rules for new texts: [contracts/texts.md](specs/015-japanese/contracts/texts.md).
  - *(2026-12-28 and 2026-12-29, developer)* Decided words: Account = 会社, Contact = 担当者, Lead = 見込み客, Opportunity = 商談, Owner = 所有者; the other words as in the vocabulary sheet of the training tracker (for example フェーズ, 提案, 交渉, 受注, 失注, 金額, 完了予定日, 活動履歴).
- **013 Activities page** ([specs/013-activities-page](specs/013-activities-page/)): a read-only list of all visible Activities in the menu, newest first, with a link to each record, filters, "Show more" and the total number. The decisions (D1 to D19) are in its spec. Its cards stand side by side, up to 3 (D19).
- **011 Opportunity filter and sort** ([specs/011-opportunity-filters](specs/011-opportunity-filters/)): on the list and the board, filters for owner, Account, amount, expected close date and "Overdue only", on the list also the stage, and "Sort by". All in the browser; numbers and totals follow the filters. After Back, Forward and a refresh the values are there again.
- **008 AI assistant** ([specs/008-ai-assistant](specs/008-ai-assistant/)): "Prepare me for a visit" on the Account and Opportunity pages, and a rough note that fills in the "Log activity" form. It reads only what the user may see, answers in the chosen language, and saves nothing by itself. Without a key the app works as before.
  - For later features ([plan.md](specs/008-ai-assistant/plan.md), "What each change also affects"): 007 decided that the Forecast is not sent to the AI (D15). 014 decides if its automatic entries are (one place: `ai_data.py`, with a test that compares exactly); 014 is not built *(2027-01-01)*, so this is open only if it is ever built. 009 part 2 has no edit form, so nothing is to be decided about `RoughNote.jsx` there *(2027-01-01)*.
- **007 Expected revenue** ([specs/007-expected-revenue](specs/007-expected-revenue/)): the field Forecast on an Opportunity ("By stage", "Commit", "Not counted") and one chart on Home, the expected revenue of this month and the next five, with "Overdue" in front. Everyone sees only the money of the Opportunities they may see. The rules and decisions (D1 to D21) are in its spec.
- **010 Demo data and full check** ([specs/010-demo-data](specs/010-demo-data/)): two commands, run in `backend`. `uv run python -m demo.fill` fills a database of its own (`tecnos_crm_demo`, never another one), and `uv run python -m demo.run` starts the app with it.
  - Eight users (Administrator, CEO, two Sales Managers, four Sales Reps) and Japanese records with invented names. All dates are counted from the day of the run.
  - The browser keeps no copy of the API answers (`no-store`).
  - Run it again after My Day (009 part 2) and on January 5.

### Features that are not finished

**009 part 2: My Day and the quiet panel** (phases 4, 5, 7 and 8 of `specs/009-activities/tasks.md`; decisions of 2027-01-01: E1 to E10 in its spec)
- Home shows follow-ups due, overdue deals and quiet deals. Quiet = open, with no change or Activity for 14 days. My Day stands above the chart of 007. It shows only the user's own records. Its Japanese name is 今日のやること.
- On other pages, a panel shows the user's top 3 quiet deals; it can be made small but not closed. On tablet and PC the user can drag it anywhere in the page area, and one button (also for the keyboard) moves it to the bottom corner on the other side; the place is remembered. On a phone the panel is part of the page and starts small. None of these is cut.
- An Activity has a type (call, visit, email or note), a next action and a due date, and logging takes about 10 seconds. It belongs to exactly one Account or one Opportunity and is deleted with it. A follow-up belongs to the record's owner, not to the person who logged it. Leads are not part of My Day.
- Editing an Activity is not built *(2027-01-01, developer)*: delete it and log it again.
- *(2027-01-01)* Part 2 is built on the branch `009-my-day`, with `MY_DAY_EXISTS` = `true`. The five checks by hand, both reviews and the one fix step are done, and the result of `/speckit-converge` is Converged (T046 to T052). Open: only the merge.
- During the 5-second wait of a delete, a link in the panel ends the wait and nothing is deleted, also the link to the record that is already open.

**012 Stage bar on the Lead and Opportunity pages** (`specs/012-stage-bar`): clickable, our own design. It is the last feature *(2027-01-01, developer)*.
- PC and tablet: dots joined by a wine red line, with a check mark on finished stages.
- Phone: the current stage, "Step 3 of 5", a "Move to <next stage>" button and a list for the other stages.
- Lost and Not a fit are a mark at the end, not a step. It uses the existing actions and questions; "Converted" opens the Convert page.
- The 004 spec gets a dated note then, because today a Lead's open stage is chosen only in the edit form.

**014 Log stage changes automatically** (`specs/014-stage-log`, its own small spec), an extra. Until then the app logs nothing automatically. *(2027-01-01, developer:)* **not built**, future work: the app logs nothing automatically.

**016 Licenses with a seat limit** (`specs/016-licenses`, its own small spec), **optional**: the developer decides on 2027-01-02 if it is built. If so, it is built last, after 014 *(2026-12-30, developer)*. *(2027-01-01, developer:)* decided: **not built**, future work. The points below stay as the idea for later.
- The role decides the license; a license gives no rights. CRM Platform has 4 seats (Administrator, CEO, Sales Manager), Standard has 5 seats (Sales Rep). Only active users use a seat.
- Seats count only when 016 is built *(2026-12-29, developer)*; the demo users of 010 then use 4 of 4 CRM Platform seats (Administrator, CEO, two Sales Managers) and 4 of 5 Standard seats (four Sales Reps).
- The rules are already written in `specs/005-roles-access/spec.md`, User Story 9. The new spec starts from them; its folder is created only then.

### Connected effects to settle in each spec

- **005**: all points are settled in `specs/005-roles-access/spec.md`, each one checked against it on 2026-12-28. The points of the reviews of 009 part 1: 1 = FR-035, 2 = FR-037, 3 = FR-016, 4 = FR-038, 5 = FR-036 (accepted), 6 = FR-039, 7 = FR-040. Endpoints 27, 29 to 32, 38 to 41 and 44 never wait for a hidden record: FR-036. The effects of 005 on 008, 009 part 2, 010 and 013 are in its Assumptions, "Connected effects".
- **004**: nothing is open; the duplicate warning and the undo are built.
- **009**: who may see an Activity follows its Account or Opportunity, not only the Activity's owner. My Day changes 001 FR-019 (Home).

### Cut order, planned additions, out of scope

**If we run late, cut in this order** (none of these is cut now): (1) moving the quiet panel (009), (2) editing an Activity (009; delete it and log it again). *(2027-01-01, developer:)* both are decided: moving is built, with dragging; editing is not built. Logging, Done, My Day and the panel itself are not cut. The licenses are no longer part of 005; they are optional (016). *(2027-01-01, developer:)* 014 and 016 are cut: not built, future work. **Tests and browser checks are never skipped to save time.** *(2027-01-01, developer:)* since 2026-12-31 they are made in a short way: the main rules and rights, about five checks by hand for each feature, and one full suite before the merge. What is not made is written down.

**Planned additions (only if time is left, after the demo data and full check):**
- Linking Contacts to an Opportunity (which people take part in a deal): out of scope in 003's spec; a possible later addition.
- Import from CSV for Accounts and Contacts (goes through the permission layer and sets the owner).
- Multi-currency: more currencies on Opportunities, with exchange rates kept by an administrator, and totals converted to JPY.

**Rules that keep later features safe to add or to leave out:**
- **Every business record has an owner (a user) from the start**, so roles (005) only changed who can see and do what, with no changes to the business tables. (005 added a role and a manager to the `users` table.)
- **One central permission-check layer exists from 001.** Since 005 it holds the rights of the four roles. Every new screen and endpoint must use it.

**Out of scope** (put on a "future work" slide): record types, page layouts, permission sets and permission set groups, custom roles made by an administrator, a report builder, profile picture, photo forms (an Account or Contact form filled in from a photo), data-science features (predicting win probability or revenue), editing an Activity *(2027-01-01)*, the automatic log of stage changes (014) *(2027-01-01)*, licenses with a seat limit (016) *(2027-01-01)*. **In scope**: the AI assistant (008) and the simple calculation of 007 (amount x probability of the stage, Commit or Not counted). Only predictions with data science stay out.

## 5. Decisions so far

| Area | Decision |
|---|---|
| Backend | Python 3.13 (managed by uv, not installed system-wide; the system Python is 3.15), FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| Database | MySQL (already installed on the PC) |
| Frontend | React + Vite, plain JavaScript, plain CSS, no state library |
| Auth | bcrypt passwords, JWT as `Authorization: Bearer <token>` |
| Spec Kit | CLI 1.5.1, set up with `specify init --here --integration claude --script py` (Python scripts, so PowerShell 7 is not needed). No extensions installed (the git extension auto-commits, so it was left out). |
| Constitution | v1.1.1 (2026-12-28, developer; v1.0.0 was Dec 21): six principles. New in 1.1.0: a feature may be merged in parts when the developer approves it (principle I). 1.1.1 changes only wording ("profiles" is gone). `/speckit-clarify` and `/speckit-analyze` are required for every feature. `/speckit-checklist` is required for large features (001, 003, 005) and optional for small ones; `plan.md` records which. |
| AI | Anthropic API key provided; used only by the backend; the key lives only in `backend/.env`. **Only made-up customer data may be sent to the AI**, unless the company approves real data. |
| Times | Stored in UTC (as in 001); shown to every user in Japan time (Asia/Tokyo, JST), whatever their computer's setting. "Today" (e.g. an overdue close date) is counted in JST. Date-only fields (e.g. close date) have no time zone. |
| Currency | JPY is the main currency. From 003, every money amount is stored with a currency code (default and, for now, only choice: JPY), so multi-currency can be added later without changing tables. Confirmed in 003's spec (FR-010). |
| Screen language | English and Japanese, from 015 on (English until then). All API errors have fixed codes, so the messages can be translated on the screen. |
| Icons and logo | *(2026-12-28, developer)* Icons from **lucide-react** (ISC license), always next to the text; only `components/Icons.jsx` imports it. Our own logo **"Rising steps"** (three rising steps and a dot) in the header, on the login page and in the browser tab. The company logo is still used only if the manager allows it. No star and no crown. Details: 001 `research.md` §19 |

Foundation design decisions (details in `specs/001-foundation/`):

| Area | Decision |
|---|---|
| Error format | Every API error is `{"error": {"code", "message", "fields"}}` (`fields` only for validation errors; `matches` only for `409 possible_duplicate`, 004) |
| Permissions | One module, `backend/app/permissions.py`: actions read / create / edit / delete / change owner, list visibility, user management. Since 005, one table in it holds the rights of the four roles; an inactive user has no rights |
| Record owner | `OwnedMixin` adds `owner_id` (→ users) to every business table from 002 |
| Ending logins | `token_version` on each user, carried in the JWT; raised to end all of a user's logins |
| Login blocking | Per email, 5 failures in a fixed 15-minute window from the first failure → blocked 15 minutes |
| Passwords | At least 8 characters, at most 72 bytes (UTF-8) |
| First admin | Setup command creates it only when no users exist |
| Tests | Separate test database; tests refuse to run if it is missing or the same as the real one |

## 6. Status

One row for each step, at most 600 characters, without phases or findings. The story of a finished step is in `PROJECT_HISTORY.md`.

| Step | Status |
|---|---|
| Setup: Spec Kit, README, CLAUDE.md, .gitignore, GitHub repo | Done, pushed (Dec 21). Details: PROJECT_HISTORY.md |
| Constitution | v1.1.1 (Dec 28), wording only, approved. v1.1.0 (b0a7fee, Dec 28): a feature may be merged in parts. Details: PROJECT_HISTORY.md |
| Environment | Done. `.env` safety hook (98e2cd6). MySQL databases `tecnos_crm`, `tecnos_crm_test` and `tecnos_crm_demo` (utf8mb4), user `tecnos_app` with rights on all three; `backend/.env` filled in by the developer. Details: PROJECT_HISTORY.md |
| 001 Foundation | Done, Converged. Branch `001-foundation`, merged without a pull request (c6470ca, Dec 21). 210 tests passed. Open: SC-006 (first-time user). Details: PROJECT_HISTORY.md |
| 002 Accounts + Contacts | Done, Converged. Branch `002-accounts-contacts`, merged without a pull request (c341610, Dec 22). 603 tests passed. Open: M8 (first-time user). Details: PROJECT_HISTORY.md |
| 003 Opportunities + pipeline board | Done, Converged. Branch `003-opportunities`, pull request #1 (edf88e3, Dec 23). 1113 tests passed. Open: M16 (first-time user). Details: PROJECT_HISTORY.md |
| 001 review fixes, company style, `REVIEW.md` | Done. Branch `001-review-fixes`, pull request #2 (c764ed6, Dec 23). 1171 tests passed. Open: the company logo question. Details: PROJECT_HISTORY.md |
| 004 Leads + lead conversion | Done, Converged. Branch `004-leads`, pull request #3 (2f17dbd, Dec 24). 1987 tests passed. Open: M13 (first-time user). Details: PROJECT_HISTORY.md |
| 009 Activities and My Day | Done, Converged. Part 1: branch `009-activities`, pull request #4 (e8ea41a, Dec 28), migration 0006. Part 2: branch `009-my-day` (Jan 1), five checks by hand OK, both reviews done. 5823 backend tests and 238 frontend tests (`npm test`) passed, no migration, no new package. Open: merge, M13 (first-time user). Details: PROJECT_HISTORY.md |
| Icons and app logo (001, T072 to T076) | Done. Branch `001-icons-logo`, pull request #5 (838d048, Dec 28). No backend change, so the tests were not run again; the frontend builds. Details: PROJECT_HISTORY.md |
| 005 Roles and access | Done, Converged. Branch `005-roles-access`, pull request #6 (142c9b0, Dec 29). 4384 tests passed, migration 0007. Licenses are left for later (016; not built, Jan 1). Details: PROJECT_HISTORY.md |
| 015 Japanese switch | Done, Converged. Branch `015-japanese`, pull request #7 (e13b5ec, Dec 30). 4489 tests passed, no migration, no new package. Details: PROJECT_HISTORY.md |
| 013 Activities page | Done, Converged. Branch `013-activities-page`, pull request #8 (1906d37, Dec 30). 4653 tests passed, no migration, no new package. Details: PROJECT_HISTORY.md |
| 011 Opportunity filter and sort | Done, Converged. Branch `011-opportunity-filters`, pull request #9 (9f6e2ee, Dec 31). 4704 backend tests and 165 frontend tests (`npm test`) passed, no migration, no new package. Details: PROJECT_HISTORY.md |
| 008 AI assistant | Done, Converged. Branch `008-ai-assistant`, pull request #10 (23058b2, Jan 1). 5572 backend tests and 224 frontend tests (`npm test`) passed, new package `anthropic`, no migration. Open: the test data of the checks is kept for now. Details: PROJECT_HISTORY.md |
| 007 Expected revenue | Done, Converged. Branch `007-expected-revenue`, pull request #11 (a9fc498, Jan 1). 5670 backend tests and 228 frontend tests (`npm test`) passed, migration 0008, no new package. Details: PROJECT_HISTORY.md |
| 010 Demo data and full check | Done, Converged. Branch `010-demo-data`, pull request #12 (21c2cc5, Jan 1). 5753 backend tests and 228 frontend tests (`npm test`) passed, no migration, no new package. Details: PROJECT_HISTORY.md |
| 012 Stage bar | Not started. The last feature (Jan 1) |
| 014, 016 | Not built, decided by the developer on Jan 1: future work (006 is not used, see section 4) |

**001 review findings (Dec 22)**: all five fixed (001 T064 to T068, `research.md` §18): login blocking counted atomically, a limit on wrong current passwords, the logout race, settings of at least 1, expired attempt rows deleted.

**Company style** (001 `research.md` §16): wine red `#A61C4B`; amber `#FBAE40` for lines and marks only; errors, Delete and "Overdue" burnt orange `#B43A00`; orange `#F26B43` not used for now; white background, dark grey text, font Meiryo UI, a thin wine red line under page headings. Company logo only if the manager allows it. The template file is not added to the repository.

### Still open

**Before Jan 5**
- [ ] The manager's answer about the company logo.
- [ ] First-time-user checks: SC-006 (001 quickstart M1), M8 (002), M16 (003), M13 (004), and M13 (009) after part 2.

**With the demo data (010)**
- [x] "No Accounts yet" (003 quickstart M2), with the empty demo database, before it is filled. (2027-01-01, 010)
- [x] SC-003 of 003 by hand: the board and the search in under 2 seconds. (2027-01-01, 010)
- [x] SC-003 of 004 by hand: the Leads list, the search and the matches on the Convert page, each in under 2 seconds. (2027-01-01, 010)
- [ ] Run 010 again after My Day and the panel are built, and again on Jan 4 or 5.
- [x] API answers have no `Cache-Control`, so a browser may keep a copy on the PC (security review of 013, note B; the smallest fix is `cache: 'no-store'` in `api.js`). (2027-01-01, 010)

**009 part 2**
- [x] Phases 4, 5 and 7 on the branch `009-my-day` (phase 6, edit, is cut); `MY_DAY_EXISTS` is `true`. (2027-01-01)
- [x] T046 to T051: own check, five checks by hand, both reviews, the one fix step. (2027-01-01)
- [x] T052 with `/speckit-converge`: Converged. (2027-01-01)
- [ ] The merge.

**To settle in a later spec**
- [x] 008: is an AI summary saved or not, and who may see it (section 4, "Connected effects"). D5: not saved.
- [ ] 012: the dated note in the 004 spec.

## 7. Environment notes (Windows)

- Windows 11, PowerShell 5.1: no `&&` and no `<` redirection, so run each command on its own line.
- `uv` and the `specify` CLI are installed for the user.
- MySQL asks for the root password. **Type the password in the terminal; never paste it into chat.**
- The Git name and email are set for this repo only (`git config` without `--global`).
- The stand-in for the AI (checks by hand without the real AI): stop the normal backend, then in `backend` run `uv run python -m tests.manual_ai` (008 quickstart, section 3).
