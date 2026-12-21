# Tecnos CRM Cloud

A sales CRM web app built with **spec-driven development (SDD)** using [GitHub Spec Kit](https://github.com/github/spec-kit) and Claude Code.

Planned features, built one at a time so the app works after each one:

1. Login, users and the app layout
2. Accounts and Contacts
3. Opportunities and a pipeline board
4. Leads and lead conversion
5. Profiles (what each user may do)
6. Roles (whose records each user can see)
7. Dashboard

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

Backend tests (they use the separate test database from `TEST_DATABASE_URL`):

```powershell
cd backend
uv run pytest
```
