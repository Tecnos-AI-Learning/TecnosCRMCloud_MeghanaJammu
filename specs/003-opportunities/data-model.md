# Data Model: Opportunities and Pipeline Board (003)

Times are stored in UTC and shown in Japan time (as in 001 and 002). Dates without a time
(`expected_close_date`, `closed_date`) have no time zone. "Today" is `clock.today_jst()`
([research.md](./research.md) §6). Created by migration `0003_opportunities.py` (down revision
`0002`). No change to the `users`, `accounts` or `contacts` tables.

## opportunities

Uses 001's `OwnedMixin` (`owner_id`) and `TimestampMixin` (`created_at`, `updated_at`).

| Column | Type | Rules |
|---|---|---|
| id | integer, primary key, auto-increment | |
| name | varchar(255), not null | trimmed; required ("Opportunity name is required."); max 255 |
| account_id | integer, **not null**, FK `fk_opportunities_account_id_accounts` → accounts.id **ON DELETE RESTRICT**, indexed | an Account the user may see ("Choose an Account from the list.") |
| stage | varchar(20), not null | one of `STAGES` (below); create, edit, move and reopen accept open stages only ("Choose an open stage."); Won / Lost only through the Won / Lost actions |
| amount | decimal(18,2), null | whole yen 0 to 999,999,999,999; empty allowed, except while Won; API sends a whole JSON number ([research.md](./research.md) §4) |
| currency_code | char(3), not null | always `"JPY"` in 003 |
| expected_close_date | date, not null | `YYYY-MM-DD`, years 2000–2100; may be in the past |
| closed_date | date, null | set by the app to `today_jst()` on Won / Lost; null while open; never taken from a request |
| lost_reason | varchar(30), null | one of `LOST_REASONS` while Lost; null otherwise |
| lost_note | varchar(1000), null | trimmed; max 1,000; required when the reason is "Other"; null unless Lost |
| description | text, null | trimmed; max 4,000 (checked by the API) |
| forecast | varchar(20), not null, default and server default "By stage" | *(2027-01-01, 007; migration `0008`)* one of `FORECASTS` (below); changeable only while open ([007 data-model.md](../007-expected-revenue/data-model.md)) |
| owner_id | integer, not null, FK → users.id, indexed | OwnedMixin; the creator; changeable to an active user. *(2026-12-28, 005 build phase 3)* Only to a user in the choice of the person who saves (005 FR-020 to FR-023) |
| created_at | datetime(6), not null | TimestampMixin |
| updated_at | datetime(6), not null | TimestampMixin; changes on every save, move, Won, Lost and reopen |

**Indexes**:
- `ix_opportunities_account_id` (an Account's section, the Account delete check; MySQL also
  needs it for the foreign key);
- `ix_opportunities_owner_id` (from OwnedMixin; "My Opportunities", 005);
- `ix_opportunities_stage_expected_close_date` on (`stage`, `expected_close_date`): the board's
  open stages and their order, and the list's "open first" order;
- `ix_opportunities_closed_date`: the board's 30-day window for Won and Lost.

No index on `name`: the search is "contains" (`LIKE '%…%'`), which an index cannot speed up.

**Model**: `Opportunity(OwnedMixin, TimestampMixin, Base)` with
`ForeignKey("accounts.id", ondelete="RESTRICT", name=ACCOUNT_FK_NAME)` declared in the model too
(the tests build their tables with `create_all`). `ACCOUNT_FK_NAME =
"fk_opportunities_account_id_accounts"` (the name the naming convention in `models/base.py`
gives anyway) is written explicitly in the model and in migration 0003, because the Account
delete recognises its refusal by this name ([research.md](./research.md) §10). Relationships: `Opportunity.owner` (many-to-one to `User`). **No**
`Opportunity.account` relationship is used for answers, and **no** `Account.opportunities`
collection: the Account's name always comes from `visible_records` ([research.md](./research.md)
§1). Not unique: two Opportunities may share a name, also on the same Account.

Not stored: **probability** (from the stage), **open / closed** (from the stage), **overdue**
(from the stage, the expected close date and today).

## Fixed lists (`app/models/opportunity.py`)

**STAGES** (in this order):

| Stage | Probability | Kind |
|---|---|---|
| New | 10 | open |
| Discovery | 25 | open |
| Proposal | 50 | open |
| Negotiation | 75 | open |
| Won | 100 | closed |
| Lost | 0 | closed |

**LOST_REASONS** (in this order): Price, Competitor, No budget, No decision, Not a good fit,
Other.

Both are served by `GET /api/choices/stages` and `GET /api/choices/lost-reasons`.

**FORECASTS** *(2027-01-01, 007)* (in this order): By stage (default), Commit, Not counted. There is no endpoint for
this list.

## Derived values (in every Opportunity answer)

| Value | Rule |
|---|---|
| `probability` | from `STAGES` |
| `is_closed` | stage is Won or Lost |
| `is_overdue` | open **and** `expected_close_date < today_jst()`; never for closed ones |
| on the board | open, **or** closed with `closed_date >= today_jst() − 30 days` (board only) |

## Messages

| Field | Problem | Message |
|---|---|---|
| name | missing, empty, only spaces, `null` | "Opportunity name is required." |
| name | over 255 | "Opportunity name must be at most 255 characters." |
| account_id | missing, `null`, not a whole number, unknown, not visible, deleted before the save | "Choose an Account from the list." |
| stage (create, edit, move, reopen) | `null`, not text, Won, Lost, unknown; missing in move / reopen | "Choose an open stage." |
| opened_stage (edit) | missing | "This field is required." (001's message) |
| opened_stage (edit) | not one of the six stages | "Choose a stage from the list." |
| amount | negative, decimal, not a number, `true` / `false`, wrong comma groups ("1,5", "12,00"), a "¥" sign (leading zeros are allowed) | "Amount must be a whole number of yen, 0 or more." |
| amount | above 999,999,999,999 (also a very long number) | "Amount must be at most 999,999,999,999 yen." |
| amount | emptied on a Won Opportunity (edit) | "A Won Opportunity must have an amount." |
| amount | `currency_code` other than `"JPY"` | "JPY is the only currency available." |
| expected_close_date | missing, empty, `null` | "Expected close date is required." |
| expected_close_date | not `YYYY-MM-DD`, does not exist, year outside 2000–2100, not text | "Enter a valid date." |
| description | over 4,000 | "Description must be at most 4,000 characters." |
| lost_reason | missing, `null`, not in the list | "Choose a lost reason." |
| lost_note | over 1,000 | "Note must be at most 1,000 characters." |
| lost_note | empty while the reason is "Other" | "Write a note to explain the reason." |
| owner_id (edit) | inactive, unknown, not visible | "Choose an active user as owner." *(2026-12-28, 005 build phase 3)* Now "Choose an owner from the list.", also for a CEO and everyone else outside the choice |
| owner_id (edit) | `null` | "This field cannot be empty." (as in 002) |
| view (board query) | not `all` or `mine` | "Choose All or My Opportunities." |
| forecast *(2027-01-01, 007)* | not in the list, empty, `null` | "Choose a Forecast from the list." |

**Editing a Lost Opportunity**: the reason and note rules are checked against the values
**after the edit**: for each field, the value sent, or the saved one when it was not sent. So
sending only `lost_reason: "Other"` while the saved note is empty is refused on `lost_note`.

"Choose a stage from the list." (`opened_stage`) is API only: the screen always sends the stage
it showed, so the spec does not list it.

Where each rule is checked (request model or service) and in which order:
[research.md](./research.md) §2 and [contracts/api.md](./contracts/api.md#order-of-checks).

## Lifecycle and state rules

```text
                 create (open stage, owner = creator)
                               │
                               ▼
            ┌──────────── open: New ↔ Discovery ↔ Proposal ↔ Negotiation ◄───────────┐
            │                (move, or edit with a changed stage)                     │
   Mark as Won (needs an amount)                     Mark as Lost (reason, note)      │
            ▼                                                   ▼                     │
   Won (closed date = today)                     Lost (closed date = today)           │
            │                                                   │                     │
            └──── reopen (choose an open stage: closed date, reason, note cleared) ───┘

   Won → Lost and Lost → Won directly: refused ("Reopen this Opportunity before marking it as …")
   delete: from any stage, permanent
```

| Event | Effect |
|---|---|
| Create | stage = the open stage sent, or New; owner = caller; currency JPY; closed date, reason, note empty |
| Edit (open or closed) | the fields sent change (stage only when open, reason / note only when Lost); closed date never changes; FR-019 rules below. The screen sends stage, Account and owner only when changed, so a colleague's change to them is kept |
| Move | open only: stage = another open stage; nothing else changes. The stage the board showed is not checked: of two moves between open stages the later one wins |
| Mark as Won | open with an amount: stage Won, closed date = today; expected close date unchanged |
| Mark as Lost | open: stage Lost, closed date = today, reason and note saved; expected close date unchanged |
| Reopen | closed only: stage = the chosen open stage; closed date, lost reason and note cleared; amount and expected close date unchanged (may now be overdue). Which closed stage the screen showed is not checked (accepted: a screen showing Won reopens a now-Lost one and clears its reason and note). *(2027-01-01, 007)* The Forecast goes back to "By stage" |
| Delete | row removed; its Account unchanged |
| Delete its Account | refused while any Opportunity uses the Account, visible or not: the foreign key (RESTRICT) refuses the delete, which becomes `409 account_has_opportunities`; the Account, its Contacts (still linked) and its Opportunities are unchanged |
| Owner deactivated (001) | the Opportunity keeps the owner; the name is still shown |

**State rules per request** (checked against the row read under a lock,
[research.md](./research.md) §9):

| Request | Current stage | Answer |
|---|---|---|
| move (open stage) | open | 200 (same stage: nothing saved) |
| move | Won / Lost | 409 `already_closed` |
| won | open, amount set | 200 |
| won | open, no amount | 409 `amount_required_for_won` |
| won | Won | 409 `already_won` |
| won | Lost | 409 `reopen_before_won` |
| lost | open | 200 (then reason / note rules, 422) |
| lost | Lost | 409 `already_lost` |
| lost | Won | 409 `reopen_before_lost` |
| reopen (open stage) | Won / Lost | 200 |
| reopen | open | 409 `already_open` |
| edit, opened open | open | 200 |
| edit, opened open | Won / Lost | 409 `already_closed` |
| edit, opened Won / Lost | same closed stage | 200 (a `stage` sent → 409 `already_closed`) |
| edit, opened Won / Lost | open or the other closed stage | 409 `reopened_by_someone_else` |

## Relationships

- Opportunity → exactly one Account (required, never null). Account → zero or more
  Opportunities (read by query only, through `visible_records`).
- Opportunity → one owner (User). Users are never deleted (001).
- Opportunity ↔ Contacts: none in 003 (out of scope).
