# Research: Expected Revenue (007)

The 8 decisions of the plan. The shapes are in [contracts/api.md](./contracts/api.md).

## 1. The column and migration 0008

- **Decision**: `opportunities.forecast`, `String(20)`, not null, **with the server default "By stage", which stays**. The model has the same
  `server_default` and also `default="By stage"`.
- **Reason**:
  - The migration is one single step: MySQL fills the existing rows while it adds the column. There is no `UPDATE`, so `updated_at` does not
    change, and nothing can stop half-finished.
  - The code of `main` does not know the column. With the server default it can still create Opportunities in the migrated database.
  - The `default` in the model gives the value to every `Opportunity(...)` without a Forecast, so old tests and Convert do not change.
  - 001 does the same with `is_active` and `token_version` of a user.
- **`alembic check`** compares the column, but by its standard setting not the server default. So the two texts are compared by eye in the review.
- **Backup**: one `mysqldump` before the migration, as in 005 ([quickstart.md](./quickstart.md) §1).
- **Rejected**: adding the column empty, filling it and then making it not null (three steps, and a half-finished state is possible);
  removing the server default afterwards (one more step, and `main` could not create Opportunities any more).

## 2. The list of choices

- **Decision**: `FORECASTS = ("By stage", "Commit", "Not counted")` and `DEFAULT_FORECAST` in `backend/app/models/opportunity.py`. The screen has
  the same small list in `frontend/src/forecasts.js`, as `activityTypes.js`. Each file names the other one in a comment.
- **Reason**: a new endpoint for the choices would need one more line in an old test, which is not allowed (D17).
- **Rejected**: the choices inside endpoint 33 (changes its answer and its test).

## 3. Create, edit, close, reopen

- **Check**: `fields.forecast`, for a field of type `Any` with `mode="before"`, like `open_stage`. Everything except the three texts, also `null`
  and "", gives "Choose a Forecast from the list.". It runs before the record is read, so it is the same for an open and a closed deal (FR-003).
- **Create**: a missing value is `DEFAULT_FORECAST`. `add_opportunity` gets an optional argument with this default, so Convert does not change.
- **Edit**: the value is saved only when it was sent **and** the deal is open. For a closed one it is ignored (D21).
- **A form older than the close**: no new code. The form always sends `opened_stage`, and `_check_state` answers 409 whichever fields changed.
  One test with only the Forecast changed.
- **Reopen** sets `DEFAULT_FORECAST` next to the other values it clears. Won, Lost and Move do not touch the value.
- **The form** sends the Forecast on create always, on edit only when it differs from the loaded one, as the stage. So a colleague's change stays.
- **Rejected**: 422 or 409 for a valid Forecast on a closed deal (against D21).

## 4. The endpoint and the rights

- **Decision**: 60 `GET /api/expected-revenue`, no id and no parameter, with its own router, service and schema.
- **Order**: `permissions.require(user, "read", "opportunity")`, then `permissions.visible_records(user, "opportunity", …)`, then the other
  conditions.
- **Reason**: 005 FR-016. Bars and both numbers come from the same rows, so none of them can count a hidden deal.
- **Rejected**: a part of the board endpoint (another window of time, and the board test compares exactly).

## 5. The calculation

- **One query** that reads only `stage`, `forecast`, `amount`, `expected_close_date` and `closed_date`: open deals that are not "Not counted", and
  Won deals closed from the first day of this month on.
- **In Python, with whole numbers only**: `(amount * probability + 50) // 100` for each deal. Half a yen goes up (¥5 at 50% = ¥3).
  Python's `round()` is wrong here: `round(2.5)` is 2.
- **The month of a deal** is its distance from this month: years x 12 + months. 0 to 5 is a bar; more is "after the last month". So the
  end of a month and the change of the year need no special case.
- **Today**: `clock.today_jst()` is called once for each request and given to the calculation.
- **Rejected**: one query for each month (six queries, and the borders are written twice); the sum in SQL (the probability is a list in
  Python, and the rounding would stand in two places).

## 6. The answer

- **Decision**: the server always sends everything: Overdue, six months with "2027-01", the two numbers, also when they are 0. The screen hides an
  Overdue of 0 and lines of 0.
- **The month in the line** "after {month}" is the last month of the answer. The screen never works out "today" or a month itself.
- **Each bar has its total from the server**, so the screen adds nothing up.

## 7. The chart on the screen

- **Decision**: `components/ExpectedRevenue.jsx` in a card under the welcome: heading, key, a list with one entry for each bar, then the two lines.
- **One entry**: name of the month (or the "Overdue" mark that exists) and the total; the bar; under it the parts above ¥0 with name and amount
  as text. The bar itself is `aria-hidden`; a screen reader reads the text of the entry, so month, part and amount belong together.
- **Length**: in percent of the largest total. A part above ¥0 is always a few pixels wide.
- **The parts differ also without color**: Won = full wine red; Commit = stripes in dark wine red on light wine red; By stage = light wine red
  with a wine red border. All from the variables in `styles.css`. No amber, and burnt orange only at the word "Overdue" (FR-017).
- **Width**: the bar has its own line at 375 px, and the texts may wrap between and inside the amounts, so long sums fit. Texts are 14 px or more.
- **Loading**: in an effect when the component is mounted, so each time Home is opened. An answer after leaving Home does nothing (a `cancelled` flag, as
  on the other pages). While it loads: "Loading…".
- **Failed**: always the one message of the spec and "Try again". The button goes away when it is pressed, so the focus goes to the heading.
- **No money**: when every total is 0, the one text stands in the place of the key and the bars. The lines follow their own rule.
- **Rejected**: a chart package (constitution IV); vertical bars (do not fit at 375 px); reading numbers only from a tooltip (not on a phone).

## 8. Language

- **Group of the list**: `forecasts` in `ja.json`, shown with `tw("forecasts", …)`. "Won" is `tw("opportunity_stages", "Won")`. "Overdue", "Try again"
  and "Loading…" exist. The message of the server goes into `server`; the other new texts into `texts`.
- **`formatMonth("2027-01")`** in `dates.js`, built and formatted in UTC like `formatDate`: "Jan 2027" and 2027年1月. Pages take it from
  `useLanguage()`, so it follows a switch without a new request. It uses the same English form as `formatDate`, so September is "Sept 2027".
- **`scripts/texts.mjs`** needs more than the entry for `forecasts.js`; no rule gets weaker:
  - `forecast` in `FIXED_LIST_FIELDS`, so that the check finds it when it is shown without `tw`;
  - `formatMonth` in `SAFE_FUNCTIONS` and in `ONLY_FOR_LANGUAGE_FILE`, like `formatDate`;
  - `long` in the entry for `dates.js` (the setting for 1月);
  - one entry for the technical names of the parts in `ExpectedRevenue.jsx`, if the code needs it.
- **Rules for later features**: `formatMonth` is also named in rules 5 and 9 of `specs/015-japanese/contracts/texts.md`.
