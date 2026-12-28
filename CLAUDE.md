# Tecnos CRM Cloud

A sales CRM web app (leads, accounts, contacts, opportunities, users, profiles, roles), built with spec-driven development using GitHub Spec Kit.

## Read first

- **Plan, schedule, build order and current status:** `PROJECT_CONTEXT.md`. Read it before starting any work, and update its status section when a step is finished.
- **Project rules:** `.specify/memory/constitution.md`. It wins over everything else here.
- **Feature documents:** `specs/<number>-<feature>/` (`spec.md`, `plan.md`, `tasks.md`).

## How we work

- Spec first: no code for a feature until its `spec.md`, `plan.md` and `tasks.md` exist and the developer has reviewed them.
- Use the Spec Kit skills in order: `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge`.
- One feature at a time. The app must still work after each feature is finished. *(2026-12-28, developer:)* exception: a feature that is merged in parts (constitution, principle I).
- Commit, merge and push only when the developer says so.
- Use our own name, look and wording. Do not use Salesforce names, logos or design.

## Environment

- Windows 11, PowerShell 5.1: no `&&` and no `<` redirection, so run each command on its own line.
- Secrets go only in `.env` files, which are never committed. `.env.example` holds placeholders.
- Searching: a hook blocks shell commands that search whole folders (`grep -r`, `Select-String -Recurse`), because they could read `.env`. Use the Grep, Glob and Read tools from the start. Never work around the hook.
