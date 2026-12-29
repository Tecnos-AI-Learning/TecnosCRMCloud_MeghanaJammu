<!--
Sync Impact Report (2026-12-28, second change)
- Version change: 1.1.0 → 1.1.1 (PATCH: wording only, no rule changed; approved by the developer
  on 2026-12-28)
- Modified principles:
  - III. Security by Default: "Until profiles and roles are built" is now "Until roles and access
    (005) are built"
- Modified sections: introduction ("users, profiles, roles" is now "users, roles")
- Added sections: none
- Removed sections: none
- Templates: not modified (they read the constitution at runtime)
- Other documents updated: PROJECT_CONTEXT.md
- Deferred TODOs: none

Earlier report (2026-12-28)
- Version change: 1.0.0 → 1.1.0 (MINOR: principle I is expanded; approved by the developer on
  2026-12-28)
- Modified principles:
  - I. Always Working, Built in Slices: new point, a feature may be merged in parts; the point
    about unfinished features refers to it as its exception
- Modified sections: Development Workflow (one feature at a time: reference to principle I)
- Added sections: none
- Removed sections: none
- Templates: not modified (they read the constitution at runtime)
- Other documents updated: CLAUDE.md, PROJECT_CONTEXT.md, specs/009-activities/plan.md,
  specs/009-activities/tasks.md
- Deferred TODOs: none

Earlier report (2026-12-21)
- Version change: (template, unversioned) → 1.0.0
- Principles defined (first adoption):
  - I. Always Working, Built in Slices
  - II. Spec First
  - III. Security by Default
  - IV. Keep It Simple
  - V. Tested Against the Spec
  - VI. Original Product
- Added sections: Technical Constraints; Development Workflow; Governance
- Development Workflow: /speckit-checklist required for large features, optional for small
  ones; /speckit-clarify and /speckit-analyze required for every feature
- Removed sections: none
- Templates: not modified by this command (they read the constitution at runtime)
- Deferred TODOs: none
-->

# Tecnos CRM Cloud Constitution

Tecnos CRM Cloud is a sales CRM web app (leads, accounts, contacts, opportunities, users,
roles). It is a training project with a fixed deadline, built one feature at a time.

## Core Principles

### I. Always Working, Built in Slices

- Every feature MUST be its own spec folder, numbered in order (`specs/001-...`,
  `specs/002-...`).
- When a feature is finished, the whole app MUST still start and work.
- A later feature MUST NOT break an earlier one. Earlier features' tests MUST still pass.
- A feature that is not finished MUST be left out (not half-merged), and the app MUST still work
  without it. Exception: a feature merged in parts (next point).
- A feature MAY be merged in parts when the developer approves it. Each part MUST be complete in
  itself, reviewed and tested, and the app MUST work without the later parts. Another feature MAY
  be built between two parts. The feature is done only after its last part is Converged.

**Why**: with a fixed deadline, we can stop after any feature and still have a working product.

### II. Spec First

- Code for a feature MUST NOT be written until its `spec.md`, `plan.md` and `tasks.md` exist and
  the developer has reviewed them.
- If requirements change, the spec MUST be updated first, then the plan and tasks, then the code.

**Why**: the spec is the single source of truth; code that drifts from it cannot be checked.

### III. Security by Default

- Passwords MUST be hashed with bcrypt. Plain-text passwords MUST NEVER be stored or logged.
- Login MUST use JWT, sent as `Authorization: Bearer <token>`.
- Every API endpoint MUST require a logged-in user, except login and health.
- Every business record (lead, account, contact, opportunity, etc.) MUST have an owner (a user).
- All reads and writes of business records MUST go through one central permission-check layer.
  Until roles and access (005) are built, this layer allows everything. Later security features MUST
  plug into this layer without rewriting screens or endpoints.
- Database access MUST go through SQLAlchemy. SQL MUST NOT be built from strings.
- Secrets MUST live only in `.env` files, which are never committed. `.env.example` MUST hold
  placeholders for every required setting.

**Why**: adding security late means rewriting everything; one central check layer avoids that.

### IV. Keep It Simple

- Backend: Python 3.13 (managed by uv), FastAPI, SQLAlchemy 2.0, Pydantic v2, MySQL.
- Frontend: React + Vite, plain JavaScript, plain CSS, no state-management library.
- A new library MAY be added only when it clearly saves work, and the plan MUST say why.

**Why**: fewer moving parts means fewer surprises and faster learning before the deadline.

### V. Tested Against the Spec

- Every acceptance scenario in a spec MUST have either a backend test (pytest) or a written
  manual browser check.
- A feature is done only when `/speckit-converge` reports Converged AND the developer has tested
  it in the browser.

**Why**: "done" must mean "does what the spec says", proven, not assumed.

### VI. Original Product

- The app MUST use our own name, look and wording.
- Salesforce names, logos and design MUST NOT be used.
- General CRM terms (Lead, Account, Contact, Opportunity) are fine.

**Why**: this is our own product, not a copy of someone else's.

## Technical Constraints

- **API errors**: every API error MUST use one consistent JSON format across all endpoints
  (the exact shape is fixed in the first feature's plan and reused after that).
- **Developer environment**: Windows 11 with PowerShell 5.1. Commands given to the developer
  MUST NOT use `&&` or `<` redirection; each command goes on its own line.
- **Configuration**: all environment-specific settings (database URL, JWT secret, etc.) come
  from `.env`.

## Development Workflow

- Spec Kit commands are used in this order per feature: `/speckit-specify` → `/speckit-clarify`
  → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` →
  `/speckit-implement` → `/speckit-converge`.
- `/speckit-clarify` and `/speckit-analyze` MUST be run for every feature.
- `/speckit-checklist` MUST be run for large features (such as the foundation and
  opportunities) and MAY be skipped for small ones. The developer decides which size a feature
  is, and `plan.md` records whether the checklist was run or skipped.
- Only one feature is worked on at a time. For a feature that is merged in parts, see principle I.
- Commits, merges and pushes happen ONLY when the developer says so.

## Governance

- This constitution wins over every other project document, including `CLAUDE.md`, specs and
  plans. If they conflict, this document applies.
- Changes to this constitution MUST be approved by the developer before they are written.
- Versioning: MAJOR for removing or redefining a principle; MINOR for adding a principle or
  section or materially expanding one; PATCH for wording fixes and clarifications.
- Every `plan.md` MUST include a Constitution Check against these principles, and
  `/speckit-analyze` MUST treat any conflict with a MUST rule as a critical issue.

**Version**: 1.1.1 | **Ratified**: 2026-12-21 | **Last Amended**: 2026-12-28
