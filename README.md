# Tecnos CRM Cloud

A sales CRM web app built with **spec-driven development (SDD)** using [GitHub Spec Kit](https://github.com/github/spec-kit) and Claude Code.

Features, built one at a time so the app works after each one, in this order:

1. Login, users and the app layout (001): **done**
2. Accounts and Contacts (002): **done**
3. Opportunities and a pipeline board (003): **done**
4. Leads and lead conversion (004): **done**
5. Activities on Accounts and Opportunities (009, part 1): **done**
6. Icons and our own app logo (001): **done**
7. Roles and access: who sees and may do what (005): **done**
8. Japanese switch: every screen in English and Japanese (015): **done**
9. Activities page (013): **done**
10. Filter and sort for Opportunities (011): **done**
11. AI assistant: a summary before a visit, and a rough note that fills in an Activity (008): **done**
12. Expected revenue: a Forecast for each Opportunity and one chart by month on Home (007): **done**
13. Demo data and a full check of the app (010): **done**
14. My Day and the panel for quiet deals (009, part 2): built, not merged yet
15. Stage bar on Leads and Opportunities (012)
16. Automatic log of stage changes (014): future work, not built
17. Licenses with a seat limit (016): future work, not built

## Tech stack

| Part | Choice |
|---|---|
| Backend | Python 3.13 (uv), FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| Database | MySQL |
| Frontend | React + Vite, plain JavaScript and CSS |

## How this project is built

Every feature goes through the Spec Kit steps, and its documents are kept in `specs/<number>-<feature>/`:

| Step | Command | Output |
|---|---|---|
| Project rules (once) | `/speckit-constitution` | `.specify/memory/constitution.md` |
| What and why | `/speckit-specify` | `spec.md` |
| Questions on unclear points | `/speckit-clarify` | updates `spec.md` |
| How (technical design) | `/speckit-plan` | `plan.md` and design files |
| Quality check of the requirements | `/speckit-checklist` | `checklists/` |
| Task list | `/speckit-tasks` | `tasks.md` |
| Consistency check | `/speckit-analyze` | report |
| Build | `/speckit-implement` | code |
| Compare code with the spec | `/speckit-converge` | new tasks, or "Converged" |

## Run locally

You need uv, Node.js LTS and MySQL 8. The full steps (creating the databases, filling in
`backend/.env`, creating the first administrator, and the manual checks) are in
[specs/001-foundation/quickstart.md](specs/001-foundation/quickstart.md).

The commands are for Windows PowerShell 5.1: run each one on its own line.

Backend (first time: `uv sync`, `uv run alembic upgrade head`, then create the first
administrator with `uv run python -m app.seed --name "Your Name" --email you@example.com`):

```powershell
cd backend
uv run uvicorn app.main:app --reload
```

Frontend, in a second terminal (first time: `npm install`):

```powershell
cd frontend
npm run dev
```

Then open `http://localhost:5173`.

The AI assistant needs an Anthropic API key: `AI_API_KEY` in the settings file of the backend (the placeholder is in
`backend/.env.example`). Without a key the app works as before, only the AI buttons are not shown. Send only made-up customer
data to the AI.

Texts in English and Japanese: `texts:check` finds every text of the screens without Japanese (it also runs before every
build), and `texts:list` writes the word list `specs/015-japanese/word-list.md`:

```powershell
cd frontend
npm run texts:check
npm run texts:list
```

Frontend tests, with Node's own test runner: `npm test` in the folder `frontend`.

Backend tests (they use the separate test database from `TEST_DATABASE_URL`):

```powershell
cd backend
uv run pytest
```

### Demo data

An invented Japanese sales company, for a presentation or for trying the app: 8 users, 20 Accounts, 30 Contacts,
40 Opportunities, 20 Leads and 118 Activities. It is in a database of its own, `tecnos_crm_demo`.

Once, before the first use: the empty database `tecnos_crm_demo` (utf8mb4) must exist on this PC, and the database user of the
app needs all rights on it. No settings file changes.

Fill it, in the folder `backend`. **This replaces all data in the demo database, and never touches the normal one.** The command
asks before it removes something, and then for one password for all demo users. At the end it shows their email addresses:

```powershell
uv run python -m demo.fill
```

Or only the eight users, without records:

```powershell
uv run python -m demo.fill --users-only
```

All dates are counted from the day of the run, so run it again on the day you need it.

Start the app with the demo data. Stop the normal app first with Ctrl+C, because both use the same port. The terminal then shows
"DEMO DATABASE"; the frontend and its address stay the same:

```powershell
uv run python -m demo.run
```

Back to the normal app: stop the demo app with Ctrl+C, and use the normal start command, which has not changed:

```powershell
uv run uvicorn app.main:app --reload
```

A login of one app is not valid in the other, so you log in again after each change.
