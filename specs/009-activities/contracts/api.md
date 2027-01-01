# API Contract: Activities and My Day (009)

Base path `/api`, JSON, `Authorization: Bearer <token>` on every endpoint. Errors use the one format
of [001](../../001-foundation/contracts/api.md#errors). Times are UTC with a `Z`; dates are
`YYYY-MM-DD`.

## Objects

**Activity** (46, 47, 49, 50, 53)

```json
{ "id": 51, "type": "Visit", "activity_date": "2026-12-24", "text": "Showed the new plan.",
  "next_action": "Send the offer", "due_date": "2026-12-28", "is_done": false,
  "logged_by": { "id": 2, "full_name": "Aiko Tanaka" },
  "record": { "type": "opportunity", "id": 31, "name": "Kobe Steel renewal",
              "owner": { "id": 3, "full_name": "Ken Mori", "is_active": true } },
  "created_at": "2026-12-24T06:00:00Z", "updated_at": "2026-12-24T06:00:00Z" }
```

- `record` is the Activity's own Account (`"account"`) or Opportunity (`"opportunity"`). Its `owner`
  is used for "This follow-up will appear in …'s My Day."
- `next_action` and `due_date` are both `null` or both set.

**Activities of a record** (46)

```json
{ "record": { "type": "account", "id": 7, "name": "Kobe Steel Works",
              "owner": { "id": 2, "full_name": "Aiko Tanaka", "is_active": true } },
  "activities": [ /* Activity, … all that the user may see, newest first */ ] }
```

**My Day** (51)

```json
{ "follow_ups": [
    { "id": 51, "next_action": "Send the offer", "due_date": "2026-12-20", "is_late": true,
      "is_done": false,
      "record": { "type": "opportunity", "id": 31, "name": "Kobe Steel renewal" },
      "account": { "id": 7, "name": "Kobe Steel Works" },
      "allowed": { "edit": true, "delete": true } } ],
  "overdue_deals": [
    { "id": 31, "name": "Kobe Steel renewal", "expected_close_date": "2026-12-10",
      "account": { "id": 7, "name": "Kobe Steel Works" } } ],
  "quiet_deals": [
    { "id": 32, "name": "Osaka line 2", "quiet_days": 20, "account": null } ] }
```

- `account: null` for an Opportunity = the user may not see it: "Account not available". For a
  follow-up on an Account, `account` is always `null` and the screen shows nothing for it.
- *(2027-01-01, developer, E8)* `allowed` of a follow-up has the same form as `allowed` of an Activity in 46
  (`permissions.allowed(user, "activity", record)`, 005 FR-027). The screen shows "Done" and "Not done" only when
  `allowed.edit` is true. For a CEO both values are `false`. It needs no extra query ([research.md](../research.md) §7).

**Quiet deals of the panel** (52): `[{ "id": 32, "name": "Osaka line 2", "quiet_days": 20 }]`, at most
three, in the order of My Day.

## Endpoints

Numbers continue from 004's 35–45. All are in `PROTECTED_ENDPOINTS` and in the permission list of the
tests from the phase that builds them.

| # | Method and path | Permission check | Success | Spec | Phase |
|---|---|---|---|---|---|
| 46 | `GET /api/activities?account_id=` or `?opportunity_id=` | record through `visible_records` (else 404), `require(read, "activity", record)`, Activities through `visible_records("activity")` | 200 Activities of a record | FR-008–FR-010, FR-046 | 2 |
| 47 | `POST /api/activities` | record through `visible_records`, first without a lock, then locked (each else 404), `require(create, "activity", record)` | 201 Activity | FR-001–FR-007 | 2 |
| 48 | `DELETE /api/activities/{id}` | `activity_service.get_locked` (else 404), `require(delete, "activity", record)` | 204 | FR-014 | 2 |
| 49 | `POST /api/activities/{id}/done` | as 48, action `edit` | 200 Activity | FR-016 | 3 |
| 50 | `POST /api/activities/{id}/not-done` | as 49 | 200 Activity | FR-016 | 3 |
| 51 | `GET /api/my-day` | `require(read)` for account, opportunity and activity, and `visible_records` for each | 200 My Day | FR-020–FR-028 | 4 |
| 52 | `GET /api/my-day/quiet-deals` | `require(read)` for opportunity and activity, and `visible_records` for each | 200 list | FR-029, FR-035 | 5 |
| 53 | `PATCH /api/activities/{id}` | as 49 | 200 Activity | FR-015 | 6, **cut (2027-01-01), not built** |

`create`, `edit` and `delete` of an Activity all need the right to **edit its record**; this rule is
only in `permissions.py` ([research.md §2](../research.md#2-permissions-the-activity-follows-its-record)).

*(2027-01-01, developer, E1)* **Endpoint 53 does not exist.** Its number stays unused. Every other line of this file about
53 or an edit is only for a later feature.

**Changed endpoints** (phase 2):

| # | Change |
|---|---|
| 14 `DELETE /api/accounts/{id}` | its Activities are deleted too; when refused because of Opportunities, none is. A database deadlock or lock wait timeout gives `409 try_again` |
| 28 `DELETE /api/opportunities/{id}` | its Activities are deleted too; `409 try_again` as 14. The Opportunity is first read without a lock, so a hidden one gives 404 at once ([research.md §3](../research.md#3-locks-and-changes-at-the-same-moment)) *(2026-12-24, analyze)* |

### Requests

- **46**: exactly one of the two parameters. For an Account: its own Activities and those of its
  Opportunities, as far as the user may see them.
- **47 log**: `{"account_id" or "opportunity_id", "type", "activity_date", "text", "next_action",
  "due_date"}`. Exactly one id. `type` and `activity_date` are required (the screen fills them in).
  `next_action` and `due_date` may be missing, `null` or `""`. `owner_id`, `is_done` and unknown fields
  are ignored.
- **48, 49, 50**: no body.
- **53 edit**: any of `type`, `activity_date`, `text`, `next_action`, `due_date`; only the fields sent
  change. `account_id`, `opportunity_id`, `owner_id` and `is_done` are ignored.

Field rules and messages: [data-model.md](../data-model.md#messages).

## Errors

| HTTP | code | When | Message |
|---|---|---|---|
| 401 | as in 001 | not logged in | as in 001 |
| 403 | `forbidden` | the central check refused | You do not have permission to do this. |
| 404 | `not_found` | unknown, deleted or hidden Activity or record | The requested item was not found. |
| 409 | `activity_no_next_action` | 49, 50 on an Activity without a next action | This Activity has no next action. |
| 409 | `try_again` | 47–50, 53, 14, 28 *(2026-12-28, 005 build phase 2: every save of a record except Convert)*: MySQL 1213 or 1205; nothing is saved | Someone else changed these records at the same moment. Please try again. |
| 422 | `validation_error` | field rules; both ids or none (field `record`) | Some fields are not valid. |
| 500 | `internal_error` | anything unexpected | Something went wrong, please try again. |

A whole number that is no existing id, however large, gives 404. An id of another type gives the 422
of the field `record` (47) or the normal 422 of a wrong parameter (46).

### Order of checks

1. login → 401
2. rules that need one value, and "exactly one record" → 422
3. the record, then the Activity (48–50, 53) → 404
4. `permissions.require` → 403
   *(2026-12-28, 005 build phase 2)* For 47–50 the record gives 404 and then 403 before the first lock, and both
   are asked again with the locked record and its fresh owner; the Activity is locked after that.
5. no next action (49, 50) → 409
6. rules with two fields, on the values after the edit (47, 53) → 422
