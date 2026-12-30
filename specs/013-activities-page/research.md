# Research: Activities Page (013)

The 11 decisions of the plan. *(2026-12-30)* §3, §5, §7, §10 and §11 were changed for the total number (D17, D18). "009 §8" means section 8 of the research of 009. The shapes are in
[contracts/api.md](./contracts/api.md).

## 1. The endpoint

- **Decision**: a new one, **57** `GET /api/activities/recent`, with `view` (`all`, `mine`), `type` and `after`.
  Endpoint 46 does not change, also not its 422 without an id.
- **Reason**: 46 answers "one record with all its Activities"; 57 answers "a part of a long list". The numbers 51 to 53
  (009 part 2) and 56 (005) are planned, so 57 is the next free one. `/recent` cannot be taken for an id: there is no
  `GET /api/activities/{id}`.
- **Shared code**: the order and the loading of the related records move from `list_for_record` into one small helper that both
  lists use, so their order can never differ. The tests of 46 stay unchanged and prove that 46 is the same.
- **Rejected**: 46 without an id (changes 46 and its tests).

## 2. "Show more": the place in the list

- **Decision**: the answer has `next`: the exact place of the last entry sent, or `null` when nothing follows. The page sends
  it back unchanged as `after`. The next step reads the visible entries **after this place** in the order of FR-002.
- **What is in it**: three parts: Activity date, `created_at` **with microseconds**, id. All three belong to an entry that the user
  has just received, so it says nothing about hidden records.
- **How it is compared** (SQLAlchemy, no text SQL): an older date; or the same date and an older `created_at`; or both the same and
  a smaller id. Only values are compared; the entry itself is not looked up, so it also works when that entry was deleted
  or hidden.
- **The trap**: `created_at` in an answer has whole seconds (`ApiDateTime`). The page must never build a place from it. Only the
  server makes places.
- **A wrong form or an impossible value → 422** at the field `after`, never a server error:
  - first the exact form (only ASCII digits, fixed lengths; the id 1 to 10 digits), so a long or strange text never gets further;
  - then a date and a time that exist, and `is_id` (005 §5).
- **A changed place in the correct form is accepted** (D15): it only starts somewhere else in the user's own visible list and gives
  no hint, because every request goes through `visible_records`.
- **Not in the place**: the user and the filters. With another filter the same place is still a correct place.
- **Rejected**: a signature of the place (more code, protects nothing, and the login secret stays only for the login); a count of
  rows (skips and repeats when rows are added or deleted); only the id of the last entry (fails when it
  is deleted); microseconds in `created_at` of the answers (changes 46).

## 3. "There are more", and the total number

- **Decision**: the query reads 51 visible entries and sends 50. `next` is set only when there was a 51st.
- **Reason**: hidden rows are removed in the query, before the limit, so they cannot cause a "Show more" (FR-008).
- **Rejected**: counting to find out whether more follow (the 51st says it, also in every later step); removing hidden rows after
  the limit (pages would be too short and give a hint).

**The total number** *(2026-12-30, D17, D18; before: "No number is sent")*

- **Decision**: the answer has `total`. Without `after` it is the number of all matching visible Activities, 0 when there are none.
  With `after` it is `null` and nothing is counted.
- **How**: the count is made from the **same query object** as the list, after `visible_records`, `view` and `type`, and before the
  place, the order, the joins and the limit.
- **Reason**: the rights and the filters of the number and of the list cannot differ, and `visible_records` is asked only once. Both
  queries run in one transaction and MySQL answers them from the same snapshot (REPEATABLE READ), so the number and the entries of
  one answer always agree.
- **Rejected**: a new count with every "Show more" (against D18, and one more query for nothing); the number of the entries sent
  (wrong from the 51st on); an endpoint of its own (it could differ from the list); a number with its own condition for the rights.

## 4. Rights

- **Decision**: first the three values are checked (422, as on the board and in the Leads list), then
  `permissions.require(user, "read", "activity")`, then `permissions.visible_records(user, "activity", …)`. The view
  "mine" and the type are only extra conditions **after** that.
- **Reason**: 005 FR-016, FR-019, FR-047. "Logged by me" can only make the list shorter, so an Activity on a record that was given
  away is gone (US2-5).
- **Rejected**: a rule for each role; a rule through `owner_id` of the Activity.

## 5. Number of queries

- **Decision**: one query for the list. The user who logged, the Account or Opportunity and its owner come with it, as in
  46 (009 §7). *(2026-12-30)* The first request has one more, for the total number (§3); "Show more" has not.
- **Proof**: a test counts the statements with 3 and with 50 entries, the second with more records, owners and people. The same test
  proves that a request with `after` needs one less.

## 6. Fields of the answer

- **Decision**: the Activity object of 46 **without `allowed`** (`ActivityValues`, made by `to_out`).
- **Reason**: the page has no buttons (FR-006), so it needs no rights. One shape, one function.
- **Account of an Opportunity**: `record` is the Activity's own record. For an Opportunity it has its id, name and owner, and
  nothing about its Account, also not that one is hidden (FR-004). A test compares the exact set of fields.
- **Rejected**: a smaller object only for this page (a second shape to keep right). `record.owner` is sent but not shown; everyone
  who sees the record may read it (005 FR-019).

## 7. Index

- **Decision**: no new index, **no migration**.
- **Reason**: the sorting of some thousand rows is far below 2 seconds in MySQL. The visible records are found with the indexes that
  exist (`owner_id`, `account_id`, `opportunity_id`). An index on the order would help only users who see nearly everything.
- **Proof** (measured, see tasks.md, "Results"): `test_recent_activities_timing.py` with 5,000 Activities, as Sales Manager who sees 2,000 of them
  (the longest rule) and as CEO who sees all: the first 50, the next 50, and a new filter, each under 2 seconds.
- *(2026-12-30)* The first 50 and a new filter are timed with the total number, which reads all matching visible rows. The times are
  in tasks.md, "Results".
- If this test fails, the work stops and the developer is asked, because an index needs a migration.

## 8. One card for the page and the section

- **Decision**: a new `components/ActivityCard.jsx` gets the read-only part of `ActivityItem`: the `<li>`, the head with the icon, the
  line of the record, the text, the next action, "Logged by", and `TYPE_ICONS`. `ActivityItem` stays in `ActivitiesSection.jsx` and
  gives its messages and buttons to the card as `children`.
- **The line of the record**: the card shows it only when it is asked to. The section asks as today (only for an Opportunity on an
  Account's page, with `fromAccountId` for the "← Back" link). The page always asks, without `fromAccountId` (D12).
- **Reason**: the HTML of the section stays the same, element for element, so its focus rules, buttons and messages
  (009 §8 (h), (i), (o)) are not touched (FR-020). `load`, `runOnActivity`, `clickMark` and the focus effect do not change.
- `frontend/scripts/texts.mjs` names shown values by file: the three entries for `activity.record.name`, `activity.text` and
  `activity.next_action` move to the new file (the name can now also be that of an Account), and the page's technical words
  are added. The check stays as strict.
- **Rejected**: a copy of the card (the two would differ one day); the page uses `ActivitiesSection` with switches (the largest
  change in the most difficult file).

## 9. At most 3 lines

- **Decision**: CSS only, for `.activities-page .activity__text`: `display: -webkit-box`, `-webkit-box-orient: vertical`,
  `-webkit-line-clamp: 3`, `overflow: hidden`. `white-space: pre-wrap` stays, so line breaks are kept.
- **Reason**: Chrome and Edge both know it, and it counts shown lines, so it is right at every width and in Japanese. The section
  has no class `activities-page`, so it does not change.
- **To check**: also in the built version (`npm run build`, `npm run preview`), because the build tool may remove rules with a
  prefix.
- **Rejected**: cutting after a number of characters (wrong for line breaks, widths and Japanese); measuring with JavaScript.

## 10. The page

- **Requests**: one counter as in `LeadsPage.jsx` for the first load **and** "Show more". Only the answer of the latest request is
  used. A change of a filter raises the counter, so a running "Show more" is ignored (US3-8). Leaving the page does too.
- **A change of a filter** at once clears the entries, the total number, `next` and both messages, and shows "Loading…".
- **The total number** *(2026-12-30, D17, D18)*: one small muted line between the filters and the cards, only when there are entries.
  `total` of the first answer is kept in the same state as the entries, so a change of a filter clears it with them, and "Show
  more" keeps it (its answer has `null`).
- **Double click**: a ref is set before the request, so a second click sends nothing.
- **An entry already on the page** (same id) is not added again (D10).
- **The button while it runs**: `aria-disabled`, **not** `disabled` (the style exists). A disabled button loses the focus; this one
  keeps it, so after a failure the focus is still there.
- *(2026-12-30, after the review)* **The button while it runs also takes the second click of a double click**, so the focus stays on it.
  The general style of `aria-disabled` lets clicks through to the page behind (`pointer-events: none`), and such a click takes the
  focus away; only on this page it is `auto`. The second click is ignored through `event.detail` (above 1), as in `clickMark`
  (009 §8 (i)), also when the first request has already failed. The keyboard (`detail` 0) always works.
- **Focus after success**: the first new entry; without a new one the last entry of the list (D13), also when "Show more" goes
  away. It is moved after the render, as in 009 §8. It is moved only when the focus is still on the button or nowhere: a user who
  has meanwhile gone to another field is not pulled away, the same idea as 009 §8 (h) (D16).
- **First load failed**: only the message; no entries, no "Show more", no text for an empty list. The filters can still be used;
  another choice loads again.
- **"Show more" failed**: the entries and the button stay, the message is directly above the button with `role="alert"`. The next try
  removes it.
- *(2026-12-30, developer)* **This message stays directly above the button.** Reasons: below the button, at the end of the page, it
  could be outside the screen, and all messages of the app stand directly above their button (009 FR-047). **Accepted**: at the first
  failure the message moves the button down, so the second click of a double click can hit the message, and the focus is lost. Only one
  request is sent, the message is shown, and one more click tries again.
- **Empty list**: the text depends on the filters of the answer that is shown, as `shownGroup` in `LeadsPage.jsx`.
- **Rejected**: endless scrolling (no way to the end by keyboard, against D4); keeping the filters in the address (against D5).

## 11. Language

| Text | Function |
|---|---|
| Menu entry; names of the filter buttons in a constant | `mark`, shown with `t` |
| Heading, "Which Activities", "Type", "All types", "Show more", both empty texts, "Loading…", "Account:", "Opportunity:" | `t` |
| Call, Visit, Email, Note: in the list of types and on the cards | `tw("activity_types", …)` |
| Messages of a failed load or "Show more" | the state keeps the English text, `tm` shows it |
| "Total: {count}" | `t` with `{ count }`, as "Show all ({count})"; no format for the number |
| Names, text, next action | shown as typed |

- No `useEffect` depends on the language, so a switch starts no request and keeps everything (FR-018).
- **Server messages**: wrong `type` → "Choose a type from the list."; wrong `view` → "Choose a group from the list." (both exist);
  wrong `after` → **one new message**: "This place in the list is not valid. Please open this page again." Its Japanese goes
  into the group `server` (confirmed, Q2 in plan.md).
- No screen shows these three texts: the page shows the general message of a 422, "Some fields are not valid."
