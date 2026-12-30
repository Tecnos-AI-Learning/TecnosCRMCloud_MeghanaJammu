# Review rules

For every code review of this project. The constitution (.specify/memory/constitution.md) wins over this file.

## Compare with the spec

- Compare the code with the feature's spec.md in specs/, including its dated notes. A difference is a finding.
- Something the spec or research.md names as an accepted risk is not a finding.

## Always check

- **Permissions**: every read and write of a business record goes through backend/app/permissions.py: visible_records for reading, require for actions. No endpoint or service has its own permission rule.
  - Rules about roles are only in permissions.py; the rules for saving a user are in services/user_service.py. No role rule in a screen or in another service (005 FR-047). A role name as a plain heading or text is fine.
  - An Activity's rights follow its Account or Opportunity, never the user who logged it. The rule is only in permissions.py.
- **Hidden records**: no answer, message, count or error reveals that a record the user may not see exists, or who owns it. An exception must be written in the feature's spec. All written exceptions are in 005 FR-017.
  - The hidden-Account sentence (permissions.hidden_account_named, 004 FR-028) answers only yes or no.
  - "Not available" on a converted Lead is allowed by 004 FR-022. It shows only that a link exists, as "Account not available" in 003.
  - "Account not available" on a Contact is allowed only on its page, in the list and in its form, never in the duplicate warning and never on the Convert page (005 FR-017, FR-018).
  - A request about a hidden record never waits for someone else's save. The waiting of a visible record because of a linked one is accepted (005 FR-036) and is not a finding.
- **Changes at the same moment**: every change of an existing Account, Contact, Opportunity or Lead uses the locked, fresh read (get_locked in account_service, contact_service, opportunity_service and lead_service). Every change of an existing Activity uses activity_service.get_locked: first the record, then the Activity. All of them go through services/record_access.py. A hidden record is never locked. Counting wrong passwords goes through services/attempt_limits.py.
- **User changes**: creating and editing a user takes the one lock first (user_lock.start_user_change) and compares with other users only after it. Setting a password and My Password do not need it.
- **Login**: every endpoint needs a logged-in user, except login and health.
- **Secrets**: no password, token or key in code, logs, error messages or documents.
- **Errors**: every API error uses the one standard format from 001. Wrong input never gives a 500.
- **Database**: only through SQLAlchemy, never SQL built from strings. A changed table has a migration.
- **Dates**: times are stored in UTC and shown in Japan time. "Today" comes from clock.today_jst().
- **Texts**: every new text has English and Japanese and passes both checks: `npm run texts:check` in frontend and backend/tests/test_texts.py. The rules are in specs/015-japanese/contracts/texts.md.
- **Tests**: every acceptance scenario has a test or a written browser check. Tests never use the PC's real date.

## Do not report

- Small style points: naming, formatting, comment wording.
- Ideas for features that are not in the spec.

## How to report

For each finding: file and line, what goes wrong, a concrete example of how it happens, and how serious it is. Say which areas were checked, also when nothing was found.
