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
12. Expected revenue: a Forecast for each Opportunity and one chart by month on Home (007): built, the merge is next
13. Demo data and a full check of the app (010): the next feature after it
14. My Day and the panel for quiet deals (009, part 2)
15. Stage bar on Leads and Opportunities (012)
16. Automatic log of stage changes (014)
17. Licenses with a seat limit (016), optional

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
