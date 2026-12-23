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
- **Accepted risk**: two simultaneous first failed logins for an email that has no
  `login_attempts` row yet can both try to insert the row, so one of them fails with
  `500 internal_error`. Very unlikely in a small internal app; not tested.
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
  - Tailwind or another CSS framework: against constitution IV (plain CSS).
  - An account drop-down menu with the name and Log out: more code, and one more click to log
    out.
  - Keeping the header in two rows on a phone (003 research §16): works, but takes more height
    and looks crowded.
