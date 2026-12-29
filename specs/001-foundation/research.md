# Research: Foundation (001)

Each decision lists what was chosen, why, and what else was considered.

## 1. Login token (JWT)

- **Decision**: HS256 JWT made with **PyJWT**, sent as `Authorization: Bearer <token>`. Claims:
  `sub` (user id), `tv` (token version), `iat`, `exp` = login time + 8 hours. No refresh tokens.
- **Rationale**: the spec asks for a fixed 8-hour login (Clarification Q4), which is exactly a
  JWT `exp`. Without a refresh flow there is nothing extra to build.
- **Alternatives**: python-jose (no longer maintained); server-side session table (works, but the
  constitution names JWT); sliding expiry with refresh tokens (rejected in clarification).

## 2. Ending logins early (deactivation, admin password set, email change)

- **Decision**: a `token_version` integer on each user, copied into the token as `tv`. Every
  request loads the user from the database and refuses the token if the user is missing,
  inactive, or `user.token_version != tv`. An administrator setting a password, changing an
  email or deactivating a user increases `token_version` by 1 (FR-025). Reactivation does not
  change it, so tokens from before the deactivation never work again. The same applies when an
  administrator does this to their own account on the Users page, so their current token stops
  working too; the frontend then goes to the login page. Changing your own password on "My
  Password" does **not** increase it (FR-016).
- **Rationale**: the spec needs deactivation and these changes to take effect at the user's
  next action (FR-014, FR-025, SC-005). Loading the user on every request is cheap at this scale
  and also gives the latest user type, so a type change takes effect at once without ending
  the login.
- **Alternatives**: a token blocklist table (more data and cleanup); short tokens with refresh
  (more moving parts and against Q4).

## 3. Logout

- **Decision**: logout happens in the browser: the frontend deletes the stored token and goes to
  the login page. There is no logout endpoint.
- **Rationale**: FR-005 only needs the app to be unusable without logging in again; with the
  token gone, the Back button leads to the login page.
- **Trade-off accepted**: a copied token stays valid until it expires (at most 8 hours). Ending it
  on the server would mean increasing `token_version`, which would also log the user out on their
  other browsers. This is acceptable for an internal app.

## 4. Where the browser keeps the token

- **Decision**: `localStorage`.
- **Rationale**: the spec assumes users stay logged in after closing and reopening the browser,
  until expiry or logout. `sessionStorage` would lose the token when the tab closes.
- **Risk**: a script injected into the page (XSS) could read the token. React escapes output by
  default, and the app never inserts raw HTML, so this risk is low.

## 5. Login blocking (5 failures in 15 minutes)

- **Decision**: a `login_attempts` table keyed by the normalised email (lower-case, trimmed), with
  `failed_count`, `window_started_at` and `blocked_until`. Rules:
  1. If `blocked_until` is in the future: refuse with `429 login_blocked`, without checking the
     password, and without changing the row (the attempt neither counts nor extends the block).
  2. If `window_started_at` is more than 15 minutes ago (fixed window from the first failure),
     or the block has ended, start a new window at the next failure.
  3. A failure is: unknown email, wrong password, or an inactive user (even with the correct
     password). On failure, add 1; at 5, set `blocked_until = now + 15 min`.
  4. On success, delete the row.
  5. When an administrator sets a new password for a user, delete the row for that user's email.
     When an administrator changes a user's email, delete the row for the **old** email.
     Deactivation and reactivation do not touch the row.
  Unknown emails get rows as well, so real and unknown emails behave the same (spec Edge Cases).
- **Limits**: `LOGIN_MAX_FAILURES` (default 5), `LOGIN_WINDOW_MINUTES` (default 15) and
  `LOGIN_BLOCK_MINUTES` (default 15) come from settings. The `login_blocked` message is built from
  `LOGIN_BLOCK_MINUTES`, so it always states the real block length.
- **Rationale**: stored in the database, so blocks survive a server restart and testing doesn't
  depend on server memory.
- **Same-message rule**: for an unknown email, the server still runs one bcrypt check against a
  fixed dummy hash, so the answer takes about as long as for a real email (SC-004).
- **Time in tests**: all "now" values come from `app/clock.py`, which tests replace to jump
  forward 15 minutes.
- **Accepted risk** *(until 2026-12-23)*: two simultaneous first failed logins for an email that
  has no `login_attempts` row yet can both try to insert the row, so one of them fails with
  `500 internal_error`. Very unlikely in a small internal app; not tested.
  **Solved 2026-12-23 (review fix (a), §18)**: the row is now made with one MySQL
  `INSERT ... ON DUPLICATE KEY UPDATE` that changes nothing, then read with
  `SELECT ... FOR UPDATE`, so simultaneous failures wait for each other and are all counted;
  no 500. Rules 1 and 4 also check the block again, with the lock, after the password check.
  Tested with 8 failures at the same moment (`test_login_blocking.py`).
- *(2026-12-23, review fix (e), §18)* Rows whose window has passed and whose block, if any, has
  ended are deleted after a counted failure, so the table does not grow without end.
- **Alternatives**: in-memory counter (lost on restart; breaks with more than one worker); per
  source address (spec says per email); a rate-limit library (more than needed).

## 6. Standard error format

- **Decision**: every error response has this shape:
  ```json
  { "error": { "code": "validation_error", "message": "Some fields are not valid.",
               "fields": { "email": "Enter a valid email address." } } }
  ```
  `fields` appears only for field problems. Handlers in `app/errors.py` convert our own
  `AppError`, FastAPI's `HTTPException` and `RequestValidationError`, and any unexpected
  exception (500, general message, no internal details). The codes are listed in
  [contracts/api.md](./contracts/api.md).
- **Rationale**: one shape lets `api.js` show any error the same way: the message at the top,
  `fields` next to the inputs (FR-023). This is the format later features reuse (constitution,
  Technical Constraints).

## 7. Central permission check

- **Decision**: `app/permissions.py` contains the only permission rules:
  - `can(user, action, object_type, record=None) -> bool` and `require(...)` (raises 403
    `forbidden`), where `action` is one of `read`, `create`, `edit`, `delete`. In 001 it returns
    `user.is_active`.
  - `visible_records(user, object_type, query)` returns the query unchanged in 001; the Roles
    feature (006) filters it by owner.
  - `can_manage_users(user)` returns `user.is_active and user.user_type == "admin"`. The Profiles
    feature (005) replaces this.
  The `require_user_admin` dependency calls `can_manage_users`, so user management also goes
  through this one module.
  *Note (2026-12-28, 005, phase 1): `can_manage_users` now asks for the role Administrator instead of the user type
  (`specs/005-roles-access/spec.md` FR-004). The screens get the answer from the server as `allowed.manage_users`.*
- **Rationale**: FR-022 (a) actions, (b) list visibility, (c) user management, and SC-007.
  Profiles and roles later change only this file. Every later feature's list endpoint must pass
  its query through `visible_records`.
- **Owner**: `OwnedMixin` (`owner_id`, foreign key to `users.id`, not null) is defined now and
  used by every business table from 002 onwards.

## 8. Libraries beyond the core stack (constitution IV)

| Library | Why it clearly saves work |
|---|---|
| bcrypt | Required by constitution III. Used directly; passlib is unmaintained and breaks with new bcrypt versions. |
| PyJWT | Small, maintained JWT library; writing JWT signing by hand would be risky. |
| PyMySQL + cryptography | Pure-Python MySQL driver that installs on Windows without build tools; `cryptography` is needed for MySQL 8's default login method. |
| pydantic-settings | Reads `.env` into typed settings in a few lines. |
| email-validator | Needed by Pydantic's `EmailStr` for "valid email" checks. |
| Alembic | Later features add tables and columns (e.g. `profile_id` in 005); migrations keep existing data without hand-written SQL. |
| Uvicorn | The standard server for running FastAPI. |
| httpx | Needed by FastAPI's TestClient. |
| React Router | Protected routes, the admin-only route, the 404 page and correct Back-button behaviour; writing a router by hand would be more work and more bugs. |
| lucide-react *(2026-12-28, T072)* | About 20 icons in one style; drawing them ourselves costs more time. Details: §19. |

## 9. Email uniqueness and case

- **Decision**: emails are trimmed and lower-cased before saving and before every lookup, with a
  unique index on the stored value.
- **Rationale**: this meets the spec's case-insensitive rule without depending on the MySQL
  collation.
- **Accepted risk**: MySQL's default collation (`utf8mb4_0900_ai_ci`) also ignores accents, so
  for example `josé@…` and `jose@…` count as the same email, both at login and for the unique
  rule. Accepted because company emails use plain letters. Moving the column to an exact-compare
  collation (`utf8mb4_bin`) with a migration is future work.

## 10. First-administrator setup command

- **Decision**: `uv run python -m app.seed --name "<Full Name>" --email <email>`. The password is
  asked for twice with `getpass`, so it never appears on screen, in the command history or in a
  file. It refuses if any user exists (FR-008), or if the email or password is invalid.
- **Alternatives**: reading the password from `.env` (risks a forgotten admin password in a file);
  a web setup page (that would be a form of self-registration, which FR-006 forbids).

## 11. Test database

- **Decision**: tests use a real MySQL database, `tecnos_crm_test` (URL in `.env` as
  `TEST_DATABASE_URL`). Tables are created once per test run, and emptied before each test.
- **Rationale**: the tests then match how the app really behaves on MySQL (unique indexes,
  datetimes). SQLite could behave differently.
- **Guard (FR-027)**: before any table is created or emptied, `tests/conftest.py` stops the whole
  test run (`pytest.exit`, with a clear message) if `TEST_DATABASE_URL` is missing or empty, or
  if it points at the same database as `DATABASE_URL`. "Same" is compared on the parsed URL
  (host, port and database name, ignoring upper/lower case), not on the raw text, so a
  differently written URL for the same database is still caught. The app's own `get_db` is
  replaced by a test session, so no test can reach `DATABASE_URL`.

## 12. Startup check for JWT_SECRET

- **Decision**: `app/config.py` checks `JWT_SECRET` when the settings are loaded, which happens
  when the app starts. It stops startup with a clear message if the secret is missing or empty,
  shorter than 32 characters, or equal to the placeholder in `.env.example`
  (`change-me-to-a-random-secret-of-at-least-32-characters`). The setup command uses the same
  settings, so it refuses too.
- **How to make a secret** (in quickstart.md):
  `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- **Rationale**: FR-026. A weak or known secret would let anyone create valid login tokens.
- *(Added 2026-12-23, review fix (d), §18)* The same check also refuses `JWT_EXPIRE_MINUTES`,
  `LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES` and `LOGIN_BLOCK_MINUTES` below 1, with
  `<SETTING> in backend/.env must be at least 1.`, so the server and the setup command refuse to
  start (0 or a negative number would make every login expire at once, or block every login).

## 13. Password length in bytes

- **Decision**: one shared check, used by every request model and the setup command:
  `len(password) >= 8` (Python counts Unicode characters, so 8 Japanese characters pass) and
  `len(password.encode("utf-8")) <= 72`. Passwords are never trimmed or otherwise changed,
  anywhere (FR-001). A too-long password gives the
  field message "Password must be at most 72 bytes (fewer if it has non-English characters)."
  A too-short one gives "Password must be at least 8 characters."
- **Rationale**: bcrypt silently ignores everything after 72 bytes, so two different long
  passwords could both work. Counting bytes, not characters, matters for Japanese text (3 bytes
  per character, FR-015). The login form itself does not check the length, so existing users
  always get the normal "Email or password is incorrect." message.

## 14. Last active administrator

- **Decision**: in `user_service`, before an edit that would deactivate an active administrator
  or change one to `standard`, count the users with `user_type = admin` and `is_active = true`.
  If the change would leave zero, refuse with `409 last_admin` ("At least one active
  administrator must remain."). No rows are locked. The self-check (`cannot_remove_own_access`)
  runs first, so an administrator acting on their own account gets that message instead.
- **Rationale**: FR-028, kept simple (constitution IV). Combined with the self-check, this
  covers every case where one change happens at a time.
- **Accepted risk** (spec Assumptions): two administrators deactivating or demoting each other
  at the same moment could both pass the count and leave no active administrator. Recovery is by
  hand in the database. There is no concurrency test.
- **Alternative rejected**: locking the active administrator rows (`SELECT ... FOR UPDATE`)
  during the check. It is safe against simultaneous changes, but adds complexity and a test that
  is hard to write, for a very unlikely case.
- **Where**: this is a data-safety rule, not a permission rule, so it lives in the service and
  not in `permissions.py`. Who may manage users at all is still decided by `can_manage_users`.
- *Note (2026-12-28, 005, phase 1)*: the count now looks at the role Administrator. The accepted risk above has ended: create
  and edit of a user take one lock (a row in `app_locks`) before they read, and `test_user_concurrency.py` tests two
  administrators at the same moment (`specs/005-roles-access/research.md` §4).

## 15. Frontend handling of 401

- **Decision**: `api.js` treats every `401` the same: it clears the token and goes to `/login`,
  passing the message from the error. Codes: `session_expired` → "Your session has expired.
  Please log in again."; `session_ended` (deactivated, or password/email changed by an
  administrator, or a login from before a deactivation) → "You have been logged out. Please log in again."; `not_authenticated` → no
  message.
- **Exception**: a 401 from `POST /api/auth/login` (`invalid_credentials`) is a normal login
  failure: it does not clear the token or redirect, and the login page shows its message.
- **Noticing changes at the next click**: `RequireLogin` calls `GET /api/me` on every route
  change, so expiry, deactivation and administrator changes are noticed even on pages that call
  no other API (Home, Page not found). The fresh user from that call is stored in `AuthContext`
  and used by the header, the sidebar and `RequireAdmin`, so a changed user type shows at once.
- **Rationale**: one place handles FR-004, FR-014 and FR-025 for every page, including pages
  that later features add.
- *(Added 2026-12-23, review fix (c), §18)* Late answers: `api.js` handles a 401 (clear the
  token, go to `/login`) only if the token the request was sent with is still the stored one; a
  request sent without a token keeps the behaviour above. `auth.jsx` uses an answer of
  `GET /api/me` (first load and `refreshUser`) only if the stored token is still the one it was
  sent with. `LoginPage` goes to Home only when a token is stored (no longer when only a user is
  in memory).
  *(Changed 2026-12-23, T069, §18 (f) 4 and 5)* A request sent without a token is no longer an
  exception: its 401 is handled only if still no token is stored. `refreshUser` asks again with
  the new token when the stored token changed while it was waiting.

## 16. Company style

*(Added 2026-12-23, branch `001-review-fixes`, task T062; spec FR-024 note.)*

- **Decision**: the app takes the look of our company's PowerPoint template instead of the
  green it had. Only the look changes: no layout, wording or behaviour, no backend change, no
  new library, no logo, no new image or font file. The template file is not added to the
  repository. All colours are CSS variables at the top of `frontend/src/styles.css`; no `.jsx`
  or `.js` file has a fixed colour.

  | Variable | Value | Use |
  |---|---|---|
  | `--color-brand` | `#A61C4B` (wine red) | header, main buttons, links, focus rings, the line under page headings |
  | `--color-brand-dark` | `#7F1239` | hover on main buttons and links, text on light wine red |
  | `--color-brand-soft` | `#FBEAF0` | the current menu entry, "Move to…" stages, the drop target column |
  | `--color-brand-soft-hover` | `#F5D5E0` (new) | hover on a "Move to…" stage |
  | `--color-accent` | `#FBAE40` (amber) | lines and marks only (the current menu entry's left bar); never text |
  | `--color-bg` | `#FFFFFF` | the page background (only in `:root`) |
  | `--color-subtle` | `#F5F5F5` (new) | light grey areas on the white page: table headings, the "Inactive" badge, stage counts, hover on menu entries and white buttons |
  | `--color-column` | `#EFEFEF` (new) | board columns |
  | `--color-surface` | `#FFFFFF` (unchanged) | cards, tables, fields, dialogs |
  | `--color-border` | `#D9D9D9` | borders |
  | `--color-text` | `#333333` (dark grey) | normal text |
  | `--color-text-muted` | `#5F6368` | hints, labels, inactive rows |
  | `--color-error` | `#B43A00` (burnt orange) | errors, Delete, "Overdue" |
  | `--color-error-soft` | `#FFF0E6` | background of error messages, "Overdue" and the Delete hover |
  | `--color-success`, `--color-success-soft` | `#1e7a3c`, `#e7f5ec` (unchanged) | success messages, the "Active" badge |

  Font: `"Meiryo UI"` first, then the earlier list unchanged (`"Segoe UI", system-ui,
  -apple-system, "Helvetica Neue", Arial, sans-serif`). Sizes, spacing and font sizes do not
  change: all text stays at least 14 px and phone fields 16 px (003 FR-038).

  Rules:
  - The page is white, so every area ON the page that used the old page colour (`--color-bg`)
    now uses `--color-subtle`; otherwise it would be invisible on white. Only the page
    background in `:root` keeps `--color-bg`.
  - A thin wine red line (2 px) under the page heading (`h1`) only: under the whole
    `.page-header` when it holds the `h1` (`.page-header:has(> h1)`, so the line also runs
    below the buttons), and under the `h1` itself where it stands alone (form pages, Home, My
    Password, Page not found, the login page). Section headings (`h2`, such as an Account's
    Contacts and Opportunities) and the Lost and Reopen dialogs get no line.
    *Note (2026-12-28, developer, T076): the line under a whole `.page-header` was missing in the
    built version. The build tool drops `.page-header:has(> h1)` when it shares one rule with `h1`
    (`h1, .page-header:has(> h1) { ... }`). The two are now two separate rules with the same look.*
  - Shadows, backdrops (`rgba(...)`) and the white header button rules stay as they were.

  Contrast (WCAG 2 formula; at least 4.5:1 is needed for text):

  | Text on background | Contrast |
  |---|---|
  | white on wine red `#A61C4B` | 7.27:1 |
  | white on `#7F1239` | 10.25:1 |
  | wine red on white | 7.27:1 |
  | `#7F1239` on `#FBEAF0` | 8.85:1 |
  | `#7F1239` on `#F5D5E0` | 7.56:1 |
  | text `#333333` on white / `#F5F5F5` / `#EFEFEF` | 12.63 / 11.59 / 10.99:1 |
  | muted `#5F6368` on white / `#F5F5F5` / `#EFEFEF` | 6.05 / 5.55 / 5.26:1 |
  | muted `#5F6368` on `#FBEAF0` | 5.22:1 |
  | error `#B43A00` on white / on `#FFF0E6` | 5.92 / 5.32:1 |
  | success `#1e7a3c` on white / on `#e7f5ec` | 5.38 / 4.78:1 |
  | amber `#FBAE40` on white (not used for text) | 1.87:1 |
  | orange `#F26B43` on white (not used) | 3.02:1 |

- **Rationale**:
  - The old error red `#b42318` is too close to the wine red (both are dark reds; hue about
    4° against about 340°), and so is a pure red. Errors, Delete and "Overdue" must be clearly
    different from the main colour, so they are burnt orange `#B43A00` (hue about 19°). The
    two colours are about equally dark (contrast between them only 1.23:1), so the difference
    is the hue (red-purple against orange), not the lightness; error texts also always say
    what is wrong in words.
  - The template's orange `#F26B43` is not used for now, because it is too close to the new
    error colour; a second orange would make errors harder to recognise.
  - Amber `#FBAE40` is only for lines and marks, never text on white (contrast 1.87:1).
  - Green stays only for success messages and the "Active" badge, because there it has a
    meaning (done, active). Everywhere else the green is gone.
  - Meiryo UI is installed on Windows PCs (our company PCs). Other devices (phones, Mac) do
    not have it and use the fallback fonts, which is why the earlier list stays behind it.
  - All colours sit in variables, so the change is one file and no screen code changes
    (constitution IV).
- **Alternatives rejected**:
  - Keeping the green: does not match the company template used in the presentation.
  - Keeping the old error red `#b42318` or a pure red: too close to the wine red.
  - Using the template's orange `#F26B43` as a second accent: too close to the error colour, and
    only 3.02:1 on white.
  - Adding the company logo: only if the manager allows it; until then no logo.
    *Note (2026-12-28, developer): this stays true for the company logo. The app now has its own logo
    (§19), and its colours are the only fixed colours in a `.jsx` file.*
  - Adding a web font file for Meiryo UI: not allowed to redistribute and not needed; Windows
    has it and other devices use the fallback.

## 17. Header with icons

*(Added 2026-12-23, branch `001-review-fixes`, task T063; spec US3-1 and FR-017 notes; changes
003 US8-1, US9-8, US9-9, FR-034, FR-038 as noted there.)*

- **Decision**: the header gets three simple line icons, drawn by us as inline SVG in
  `frontend/src/components/Icons.jsx` (menu: three lines; person; log out: a door with an
  arrow). Each is 20–24 px, `stroke="currentColor"` (so it is white in the header),
  `aria-hidden="true"` and `focusable="false"`. Only the look of the header changes: no backend
  change, no new library, no logo, and Layout's behaviour is the same.
  - **Menu button**: only the three-lines icon, no visible text, at every width. "Hide menu" /
    "Show menu" stays its accessible name (`aria-label`) and tooltip (`title`), with the same
    rules as before (003 research §15). `aria-expanded`, `aria-controls="app-sidebar"`, the
    keyboard, the focus rules and the remembered choice do not change.
  - **Log out**: on tablet and PC the icon plus the text "Log out"; on a phone only the icon.
    Its accessible name and tooltip are always "Log out" (`aria-label`, `title`), so it keeps its
    name on a phone where the text is not shown. It stays a real `<button>` and does the same as
    before (log out, then `/login` with `replace`).
  - **Full name**: on tablet and PC in the header, after a small person icon. On a phone not in
    the header but at the top of the opened phone menu, above "Home", as plain text (not a
    link). It is never cut off: a long name wraps (`overflow-wrap: anywhere`). Exactly one of
    the two places is displayed at each width (the other has `display: none`), so a screen
    reader never reads the name twice. When the phone menu opens, the focus still goes to its
    first entry, "Home" (the name is not a link, so Layout's "first link" rule is unchanged).
  - **Phone (up to 767 px, the existing limit `767.98px`)**: the header is one row: menu icon,
    app name, Log out icon at the right edge. The app name has `margin-right: auto`, which also
    pushes the full name and Log out to the right on tablet and PC.
  - **Header buttons**: no border, a light hover (white at 12 %, as before) and the white 2 px
    focus ring. Each is at least 40 × 40 px, on a phone at least 44 × 44 px. "Log out" text 15 px
    (at least 14 px, 003 FR-038).
  - **The row can still grow**: the header row stays `minmax(var(--header-height), auto)`. The
    header no longer wraps its items onto a second row (`flex-wrap: nowrap`); instead a long full
    name wraps inside itself (tablet and PC), and on a phone the app name may wrap between its
    words, so larger browser text or zoom makes the header taller, never wider.
  - **One row fits at 375 px**: content width 375 − 2 × 11.25 (header side padding 0.75 rem) =
    352.5 px. Menu button 44 + gap 15 + app name about 150–170 ("Tecnos CRM Cloud", 16.5 px,
    bold, letter spacing 0.02 em; the higher value for a wide fallback font) + gap 15 + Log out
    44 = about 268–288 px, leaving about 65–85 px to spare. At 768 px: content about 730 px;
    menu 40 + app name ≤ 170 + person icon and gap 26 + Log out about 96 (icon 20, gap 6,
    "Log out" about 55, padding 15) + three gaps 45 = about 377 px, so a full name up to about
    350 px stays on one line and a longer one wraps inside its place.
- **Rationale**: icons are cleaner and widely known (three lines = menu, a door with an arrow =
  log out); on a phone one row leaves more height for the page. The full name stays visible on
  a phone, one tap away at the top of the menu, so 001 FR-017's information is not lost.
  `aria-label` and `title` keep the same names for screen readers, voice control and mouse
  users. 44 × 44 px is the usual minimum touch target on a phone; 40 × 40 px is enough for a
  mouse.
- **Alternatives rejected**:
  - An icon package: too much for three icons (constitution IV: a new library only when it
    clearly saves work).
    *Note (2026-12-28, developer, T072): changed. The app now uses about 20 icons, so a package
    clearly saves work. The three icons drawn by us are replaced by icons of the library; the header's
    behaviour, names, tooltips and sizes do not change. See §19.*
  - Tailwind or another CSS framework: against constitution IV (plain CSS).
  - An account drop-down menu with the name and Log out: more code, and one more click to log
    out.
  - Keeping the header in two rows on a phone (003 research §16): works, but takes more height
    and looks crowded.

## 18. Review fixes

*(Added 2026-12-23, branch `001-review-fixes`, tasks T064–T068; the five findings of the 001
review, PROJECT_CONTEXT.md section 6. Spec notes at FR-003, FR-016, FR-026, US6-5, US6-6 and
Edge Cases.)*

### (a) Login failures counted without lost updates (T064)

- **Decision**: rules of §5, with these steps in `auth_service.login`:
  1. First check, a plain read without a lock: blocked → `429 login_blocked`, the password is
     not checked (unchanged).
  2. The password check (slow bcrypt) runs **outside** any lock.
  3. Wrong password (or unknown email, or inactive user): make sure the row exists with one
     `INSERT ... ON DUPLICATE KEY UPDATE` (`sqlalchemy.dialects.mysql.insert`, `failed_count`
     0) that changes nothing in an existing row. Then read the row with `SELECT ... FOR UPDATE`
     and `populate_existing` (the request's session may hold an older copy from step 1). If the
     email is blocked by now → `429 login_blocked`, without counting and without extending the
     block. Otherwise apply the window rules of §5, count, commit → `401`. The attempt that
     reaches the limit still gets `401`.
  4. Correct password: read the row with the lock (no insert). Blocked by now → `429`, the row is
     not deleted. Otherwise delete the row, commit → `200`.
- **Rationale**: the old code read the row, added 1 in Python and saved it, so two failures at
  the same moment could both read the same count (a lost update), and two first failures could
  both insert the row (one `500`). With the row lock, failures at the same moment are counted
  one after another, and the re-check means a burst of parallel guesses that all passed step 1
  can never get more than `LOGIN_MAX_FAILURES` password checks counted, nor a correct password
  through after the email was blocked. Keeping bcrypt outside the lock keeps the lock short.
- **Alternatives**: `UPDATE ... SET failed_count = failed_count + 1` in SQL (also atomic, but
  the window and block rules would have to be written in SQL a second time); catching the
  duplicate-key error and retrying (more code, still lost updates); a lock around the whole
  login including bcrypt (slow attempts for one email would queue for seconds).

### (b) A limit on wrong current passwords on My Password (T065)

- **Decision**: a new table `password_change_attempts` (data-model.md), keyed by `user_id`, with
  the same three columns and the **same rules** as `login_attempts`, and the same settings
  (`LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES`, `LOGIN_BLOCK_MINUTES`). The window and lock rules
  exist once, in `app/services/attempt_limits.py`, used by both `login_throttle.py` and
  `password_change_throttle.py`; the three columns exist once, in `AttemptWindowMixin`
  (`app/models/base.py`). `auth_service.change_own_password`:
  1. Blocked (plain read) → `429 password_change_blocked` "Too many wrong attempts. Changing
     your password is blocked for N minutes; please try again later." (N =
     `LOGIN_BLOCK_MINUTES`), without checking the password, also for the correct one.
  2. The current password is checked outside any lock; for a correct one the new hash is also
     made before the lock.
  3. Wrong: lock the user's `users` row, then count with the same locked re-check as (a); blocked
     by now → `429`, otherwise `422` "Current password is incorrect." (also on the 5th wrong
     try).
  4. Correct: lock the `users` row, re-check with the lock; blocked by now → `429`; otherwise
     save the new hash and delete the row.
  *(Changed 2026-12-23, T069, (f) 1 and 2: for a correct current password the new hash is now
  made only after the locks and the re-check, inside the lock, and the locked `users` row is
  compared with the one that was checked first.)*
  An administrator setting a password (endpoint 9) also deletes the row. A new password refused
  for its length is refused by the request model before step 1, so it never counts.
  Login and My Password never read or change each other's table, and the user stays logged in.
- **Lock order** *(corrected 2026-12-23, T069, review finding F10)*: every transaction takes
  its locks in one order: **`login_attempts`, then `users`, then `password_change_attempts`**.
  - Login touches only `login_attempts` (the user is read without a lock).
  - My Password locks the `users` row explicitly (`SELECT ... FOR UPDATE`) before it touches
    `password_change_attempts`. Inserting that row checks its foreign key on `users`, so
    without this order a correct and a wrong try at the same moment could deadlock.
  - Endpoint 9 (an administrator sets a password) makes the new hash before the first lock,
    then deletes the `login_attempts` row, then writes the `users` row (flush), then deletes
    the `password_change_attempts` row.
  - Endpoint 8 with a new email deletes the old email's `login_attempts` row; the `users` row
    is written only at the commit, after it (the session does not flush automatically).
  - The expired-row cleanup ((e)) deletes `login_attempts` rows, then `password_change_attempts`
    rows, without locking `users`. This is harmless: a delete does not check the foreign key,
    so it never waits for a `users` lock.
  Before T069, endpoint 9 wrote `users` first and `login_attempts` after it, the opposite of
  endpoint 8, so an administrator setting a password and another changing the same user's
  email at the same moment could deadlock (finding F1).
- **Rationale**: without a limit, a stolen login (an unlocked PC) could try any number of
  current passwords on My Password. A separate table keeps the two limits independent, and the
  same numbers mean no new settings.
- **Alternatives rejected**: counting in `login_attempts` (one wrong try on My Password would
  count toward a login block, so a user could lock themselves out of logging in, and the user
  on the PC could block the real owner's login); logging the user out after 5 wrong tries (more
  disruptive for a typo, and the login could be taken again at once with the same token
  anyway, since logout happens in the browser only, §3); a new set of settings (not needed).

### (c) The logout race (T066)

- **Decision**: three small changes in the frontend (§15 note): `api.js` remembers the token a
  request was sent with and handles a 401 only if that token is still the stored one (a request
  sent without a token behaves as before); `auth.jsx` uses a `GET /api/me` answer (first load
  and `refreshUser`) only if the stored token is still the one the request was sent with, and
  the first load still ends "Loading…" either way; `LoginPage` goes to Home only when a token
  is stored.
  *(Changed 2026-12-23, T069, (f) 4 and 5: `refreshUser` asks again when the token changed, and
  a request sent without a token is no longer an exception in `api.js`.)*
- **Rationale**: clicking a menu entry and then at once "Log out" left `GET /api/me` running.
  Its late answer put the user back into memory; `LoginPage` then sent them to `/`, and
  `RequireLogin` (no token) sent them back to `/login`, again and again. In the same way, a
  late 401 of an old login could clear a new login's token. Comparing tokens ties every answer
  to the login it belongs to.
- **Alternatives**: cancelling requests with `AbortController` on logout (every page would need
  it); a login counter in `AuthContext` (the token already identifies the login).

### (d) Settings at least 1 (T067)

- **Decision**: `check_settings` in `app/config.py` refuses `JWT_EXPIRE_MINUTES`,
  `LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES` and `LOGIN_BLOCK_MINUTES` below 1 with a
  `ConfigError` that names the setting (§12). The server and the setup command already stop on
  a `ConfigError`.
- **Rationale**: 0 or a negative number gives tokens that are expired at once, a block after 0
  failures, or a window that is always over; a clear message at startup is better than a
  strange app.
- **Alternatives**: Pydantic `Field(ge=1)` (its error message would not follow our format and
  would not be a `ConfigError`); silently using the default (hides a typo).

### (e) Expired rows are deleted (T068)

- **Decision**: after a failure has been counted and committed (login or My Password), the same
  request deletes expired rows in **both** tables, in a separate transaction. Expired = the
  window has passed (`window_started_at <= now - LOGIN_WINDOW_MINUTES`) AND there is no block
  or it has ended (`blocked_until` is null or `<= now`). First the keys of at most 100 expired
  rows per table are read without a lock, then those keys are deleted with the expiry
  condition repeated in the `DELETE`, so a row that got a new failure in between is kept. If
  the cleanup fails, it is rolled back and logged with only the error type (never an email or
  user id), and the normal answer is still given.
- **Rationale**: unknown emails also get rows (§5), so without cleanup the table grows forever.
  An expired row has no effect (the next failure starts a new window anyway), so deleting it
  changes no answer. Reading a few keys first and deleting by key avoids locking a range of the
  table; 100 per failure is far more than new rows per failure (at most one).
- **Alternatives**: a scheduled job (one more process to run and to forget); deleting with one
  `DELETE ... WHERE <expired>` (locks every row and gap it scans, and so can block logins);
  cleaning on every login, also successful ones (more work on the common path).

### (f) After the independent review (T069)

*(Added 2026-12-23. `/code-review high` and `/security-review` on branch `001-review-fixes`;
decisions approved by the developer on 2026-12-23. Spec notes at FR-016 and Edge Cases.)*

1. **Timing on My Password** (security review). Before, a correct current password made the
   new hash (slow bcrypt) before the lock, also when the locked re-check then answered `429`.
   During a block a correct guess therefore took clearly longer than a wrong one, so the
   answer time could show that a guess was right. **Decision**: the current password is still
   checked outside the lock; for a correct one, first the `users` row is locked and the block
   checked again, and only after that, inside the lock, the new hash is made. A correct guess
   during a block does no extra slow work. The lock is held for one bcrypt hash longer, but
   only for that one user's row.
2. **The administrator's new password always wins** (F3). Before, a My Password change that
   had checked the old password could overwrite a password an administrator set in the
   meantime. **Decision**: `change_own_password` remembers the `password_hash` and
   `token_version` it checked. For a correct current password, after locking the `users` row
   it reads that row fresh (`FOR UPDATE` with `populate_existing`) and compares, before the
   block check:
   - `token_version` changed (the administrator set a password, changed the email or
     deactivated the user) or the user is inactive: save nothing, `401 session_ended` (the
     existing code and message);
   - only `password_hash` changed (the user changed it in another window): save nothing,
     `422` "Current password is incorrect.", not counted.
3. **One lock order everywhere** (F1, F10): see "Lock order" in (b). `user_service.set_password`
   now clears `login_attempts`, then flushes the `users` change, then clears
   `password_change_attempts`; the new hash is made before the first lock. `update_user`
   already used this order.
4. **No endless "Loading…" in a second tab** (F5). Before, when tab A was loading and in tab B
   the user logged out and in again, tab A's `GET /api/me` answers belonged to the old token
   and were not used, so tab A stayed on "Loading…". **Decision**: in `auth.jsx`, when
   `refreshUser` finds that the stored token changed while it was waiting (after an answer or
   an error) and a token is stored, it asks again with the new token. When no token is stored
   any more, it returns `null`. When the token did not change, errors are thrown as before.
   Accepted: if the logout and the new login in the other tab fall exactly between two
   answers of the first tab, it can still show "Loading…"; a reload solves it.
5. **`api.js`** (F6): a 401 is handled only if `getToken() === token` (the token the request was
   sent with), also for a request sent without a token. Before, a late 401 of a request sent
   without a token could clear a token stored by a login made after it.
6. **Long emails at login** (F12). Some characters become two characters when lower-cased
   (for example "İ"), so an email of at most 254 characters could become longer after
   `normalize_email` and give a `500` when it was saved in `login_attempts`. **Decision**:
   `LoginRequest` refuses an email that is longer than 254 characters after `normalize_email`
   with `422` on the field `email` and the same message as a too long email before ("String
   should have at most 254 characters"); never a `500`, and not counted.

**Accepted after the review** (no change):
- **F2**: the cleanup's read of expired keys ((e)) has no index on `window_started_at` /
  `blocked_until`, so it reads the whole table. It runs only after a counted failure,
  without locks, and the slow password check limits how fast rows can be added; expired rows
  are deleted, so the table stays small.
- **F4**: a login at the same moment as an administrator's change (new password, new email or
  deactivation) can still receive a token. That token belongs to the old `token_version`, so
  the user's next click ends it with "You have been logged out. Please log in again.".
  *(2026-12-29, developer)* The sentence "That token belongs to the old `token_version`" was not true in the
  code until now; see (i), A.
- **F7**: the settings have no upper limit (for example a very large `JWT_EXPIRE_MINUTES`).
  They are set by the person who runs the server; the lower limit ((d)) only prevents a
  broken app.
- **F11**: a browser without `:has()` shows no line under the heading of the list pages
  (`.page-header:has(> h1)`, §16). Only the look is affected; current browsers support it.
- **F13**: emails that differ only by accents (for example `josé@…` and `jose@…`) count as the
  same email; already accepted in §9.

### (g) A login in another tab (T070)

*(Added 2026-12-28, developer; found by the reviews of 009 part 1. Spec note at Edge Cases.)*

- **Decision**: `auth.jsx` listens once to the browser's `storage` event, with a cleanup. When the stored
  token changed in another tab to a different token that is not empty, this tab loads again
  (`window.location.reload()`), so it shows the user who is logged in now.
- **Rationale**: all tabs share one stored token. Before, a tab opened by user A kept A's name, page and
  open forms after user B had logged in in another tab, but its next request was sent with B's token. So B
  could save something on a page that still showed A.
- **Every place that writes the token**: `setToken` is called only by `login` in `auth.jsx`. `clearToken` is
  called by `logout` in `auth.jsx` and by `goToLogin` in `api.js` (a 401, and `UserFormPage` after
  administrators change their own password or email). Nothing else writes it.
- **No loop, and no reload in the same tab**: the browser sends `storage` only to the *other* tabs, never to
  the one that wrote. A reload writes no token; at most it removes one (a 401), and a removed token is
  ignored. So a reload never causes another one.
- **Only removed** (a logout in another tab): nothing new. The next request goes to the login page.
- **Accepted**: text typed in the old tab is lost. A new login of the *same* user also loads the other tabs
  again, because every login has a new token. A page that the browser shows again with Back (back / forward
  cache) may have missed the event; its next page change shows the right user, as before. *(2026-12-29,
  developer: no longer accepted, such a page loads again; see (i), C.)*
- **What stays**: the check of the token directly before a delayed delete (004 research §13 (e)). It also
  covers the moment between the login and the reload. M10 and M11 still hold; in M11 (4) tab A now loads
  again by itself.
- **Alternatives**: showing the message "Another user has logged in" (one more state on every page);
  `sessionStorage` (a login for each tab, against §4); `BroadcastChannel` (the `storage` event already
  exists for this).

### (h) Half of a character pair (T071)

*(Added 2026-12-28, developer; found by the reviews of 009 part 1. Spec note at Edge Cases.)*

- **Decision**: a text with only one half of a character pair (for example `"\ud83d"` in JSON) has no UTF-8
  form, so MySQL and bcrypt cannot take it. The function `saveable_text` in `schemas/fields.py` (009
  research §5) refuses it with `422` next to its field: "This text contains a character that cannot be
  saved." In 001 it is used where the answer was a `500` before: the full name (endpoints 6 and 8), the
  password at login (endpoint 2) and the current password (endpoint 4).
- **Not counted**: the request model refuses the text before the login or the password change starts, so
  neither `login_attempts` nor `password_change_attempts` changes. The answer is the same for every email.
- **Already `422` before, not changed**: emails (login, Users) and new passwords (endpoints 4, 6 and 9).
  *(2026-12-28, 005 FR-040, build phase 7)* New passwords are changed now: they get the text of `saveable_text`
  too, before the two length rules. The rule is in `validate_password`, so it also counts for the setup command.

### (i) After the reviews of 005 (005 T081)

*(Added 2026-12-29, developer. Three mistakes that are older than 005, found by its two reviews.)*

- **A. The login token gets the `token_version` that belongs to the checked password.** `login` made the token
  after its commit. The commit makes SQLAlchemy load the user again, so a login with the old password during an
  administrator's change (new password, new email, deactivation) got the **new** `token_version` and stayed
  valid. **Decision**: the token is made before the commit, from the values read before the password check. The
  answer stays `200`; such a token has already ended with the next request (F4, accepted).
- **B. The database adds 1 to `token_version`** (`User.token_version + 1`), in `set_password` and in
  `update_user`. Before, Python added 1 to a value read earlier. `set_password` does not use the lock for user
  changes, so of two changes at the same moment one increase could be lost, and a login made between them stayed
  valid. An email change together with a deactivation still adds exactly 1. The lock order ((b)) does not change.
- **C. A page shown again with Back loads again.** When the browser shows a page from its memory (event
  `pageshow` with `persisted` true), `auth.jsx` calls `window.location.reload()`: the page may have missed a
  login or a logout in another tab ((g)). **No loop**: after a reload the page comes from the server, and
  `persisted` is false. Accepted: text typed on that page before it was left is lost.
- **Alternatives**: refusing the login of A (one more read and one more answer, for the same result); the lock
  for user changes in `set_password` (it would wait for unrelated changes, 005 research §4); for C, comparing
  the token (the page may also show old data).

## 19. Icons, our own logo, shorter hints

*(Added 2026-12-28, developer, branch `001-icons-logo`, tasks T072–T075; spec notes at FR-017 and
FR-024. Frontend only: no backend change, no migration, no new setting.)*

### (a) The library

- **Decision**: **lucide-react** (version 1.96.0 when it was added; its React range includes our
  React 19). It has no other dependencies.
- **Reason** (constitution IV): about 20 icons in one style; drawing them ourselves costs more time.
- **License**: ISC. Some of its icons come from the Feather project and are under the MIT license. Both
  allow use in a company app; the license text is in the package.
- **One file**: `frontend/src/components/Icons.jsx` is the only file that imports it, each icon by name
  (no `import *`, no dynamic loading), so only the used icons are in the built file. It exports our own
  names (what the icon means here, for example `DeleteIcon`), so another library would change only this
  file.
- **Every icon is decoration**: always `aria-hidden="true"`, `focusable="false"` and class `icon`. The text
  next to it, or the `aria-label` of the header buttons, is the name. No accessible name changes.

### (b) The icons

| Where | Icons (name in the library) |
|---|---|
| Header (as §17) | menu Menu, person UserRound, log out LogOut |
| Menu | Home House, Leads UserPlus, Accounts BuildingComplex, Contacts BookUser, Opportunities Handshake, Users Users, My Password KeyRound |
| Buttons | every "New ..." button and link and "Log activity" Plus; "Edit" on the record pages Pencil; every "Delete" Trash; every button that saves a form Save (it stays during "Saving…"); "Search" Search |
| Type in the list of Activities | Call Phone, Visit MapPin, Email Mail, Note StickyNote (not in the form's drop-down) |
| Section headings (`h2`) | Contacts, Opportunities and Activities on the record pages; Account, Contact and Opportunity on the Convert page. The same icon as in the menu; Activities ListChecks |
| Empty lists | the icon of that kind of record, larger, in the muted text colour, before "No ... yet." and before the texts of the empty Leads groups |

- The library renamed two icons: Building2 is now BuildingComplex and Trash2 is now Trash. The drawings
  are the same; we use the new names.
- **No icons**: board cards and board columns, table rows, page titles (`h1`), dialogs, "No records match
  your search.", Log in, Cancel, Clear, Undo, Mark as Won, Mark as Lost, Mark as Not a fit, Reopen,
  Convert, Done, Not done, Save anyway, Move to, Deactivate, Reactivate. Too many icons make a page
  harder to read, not easier.
- **No star and no crown** (constitution VI: they are too close to another product).

### (c) The logo "Rising steps"

- **Decision**: our own logo, not the company logo: three rising steps and a dot. `components/Logo.jsx`
  has it as inline SVG in two versions:
  - **normal**: wine red square `#A61C4B`, white steps, amber dot `#FBAE40`;
  - **reversed**, for the wine red header: white square, wine red steps, amber dot.
- **Header**: the reversed version, 28 px, directly before the app name, at every width. Not a link.
- **Login page**: the normal version, 48 px, above "Tecnos CRM Cloud".
- **Browser tab**: the normal version as `frontend/public/favicon.svg`, linked in `index.html`.
- In the header and on the login page it is `aria-hidden`, because the app name is next to it.
- The colours are written in the file, not taken from the CSS variables, because a logo does not change
  with the style and the browser tab cannot read the variables. If the wine red or the amber ever changes,
  `Logo.jsx` and `favicon.svg` are changed by hand.
- **One row still fits at 375 px** (§17): about 268–288 px plus logo 28 and gap 8 = about 304–324 px of
  352 px.

### (d) Style rules

- Icons take the text colour (`currentColor`). 16 px in buttons, 20 px in the menu, 20 px in the
  section headings (18 px on the Convert page, where the headings are smaller), 24 px in empty lists.
- **No button gets taller.** `.btn` keeps its display value (`inline-block`), so texts wrap as before. The
  icon inside it has its own rule: `inline-block`, `vertical-align`, a small margin on the right.
- The menu entries are flex rows, so a long text wraps next to its icon, not below it.
- Nothing is wider than the screen at 375, 768 and 1280 px. The board gets no icons in its columns, so the
  six columns still fit at 1280 px.
- Refs, `data-button`, `tabIndex`, aria attributes, handlers and the order of the elements do not change,
  so every focus rule works as before.

### (e) Shorter hints

| Where | Before | Now |
|---|---|---|
| Account form, Website | "https:// is added if you leave it out." | "https:// is optional." |
| My Password | "At least 8 characters. You stay logged in after the change." | "At least 8 characters. You stay logged in." |
| User page, own email | "If you change your own email, you will be logged out and must log in with the new one." | "Changing your email logs you out." |
| User page, own new password | "You will be logged out and must log in with the new password." | "This logs you out." |
| User page, another user's new password | "The user will be logged out everywhere and must log in with the new password." | "This logs the user out everywhere." |
| Empty lists | 'No ... yet. Use "New ..." to add the first one.' | "No ... yet." |
| Leads group "Open", empty | 'No open Leads. Use "New Lead" to add one.' | "No open Leads." |

- Only the words change, not what happens. Errors, questions, dialogs and the Home text stay.
- 001 to 009 quote none of the old texts, so no other document needs a note.

### (f) Alternatives rejected

- **Drawing about 20 icons ourselves**: takes hours, and one style is hard to keep.
- **An icon font**: one more font file to load, all icons at once, and screen readers may read the signs.
- **Emoji**: look different on every device and do not take our colours.
- **Icons without text**: unclear, and worse for screen readers and first-time users.
- **The company logo**: only if the manager allows it (§16).
