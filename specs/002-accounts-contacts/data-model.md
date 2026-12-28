# Data Model: Accounts and Contacts (002)

All times are stored in UTC (as in 001) and shown in Japan time on screen
([research.md](./research.md) §10). Both tables use 001's `TimestampMixin` (`created_at`,
`updated_at`) and `OwnedMixin` (`owner_id`, not null, foreign key → `users.id`, indexed).
Empty optional text is stored as NULL. Created by migration
`0002_accounts_and_contacts.py` (down revision `0001`).

## accounts

| Column | Type | Rules |
|---|---|---|
| id | integer, primary key, auto-increment | |
| name | varchar(255), not null, **indexed** | trimmed; required ("Account name is required."); max 255 |
| industry | varchar(50), null | one of `INDUSTRIES` (below) or empty: "Choose an industry from the list." |
| phone | varchar(40), null | NFKC, then dashes (U+30FC, U+2212, U+2010–U+2015) → "-", trimmed; only digits, spaces and `+ - ( )`; max 40 |
| website | varchar(255), null | NFKC, trimmed; a scheme only counts at the very start and must be http/https; `https://` added if none; max 255 after adding it ([research.md](./research.md) §8) |
| street | varchar(255), null | trimmed; max 255 |
| city | varchar(100), null | trimmed; max 100 |
| prefecture_state | varchar(100), null | trimmed; max 100 (label "Prefecture/State") |
| postal_code | varchar(20), null | NFKC, then dashes (as phone) → "-", trimmed; only letters, digits, spaces, hyphens; max 20 |
| country | varchar(100), null | trimmed; max 100 |
| description | text, null | trimmed; max 4,000 characters (checked by the API) |
| owner_id | integer, not null, FK → users.id, **indexed** | OwnedMixin; set to the creator; changeable to an active user. *(2026-12-28, 005 build phase 3)* Only to a user in the choice of the person who saves (005 FR-020 to FR-023) |
| created_at | datetime(6), not null | TimestampMixin |
| updated_at | datetime(6), not null | TimestampMixin |

Indexes: `ix_accounts_name` (sort and search), `ix_accounts_owner_id` (from OwnedMixin; used by
006).

**INDUSTRIES** (in this order, `app/models/account.py`): Manufacturing, IT and Software, Finance
and Insurance, Retail and Wholesale, Healthcare, Education, Construction and Real Estate,
Transport and Logistics, Government and Public, Other. The stored value is the text itself.

Not unique: two Accounts may share a name (spec Edge Cases).

There is **no** `contacts` collection on the Account model: an Account's Contacts are always
read with a query through `permissions.visible_records` ([research.md](./research.md) §1).

## contacts

| Column | Type | Rules |
|---|---|---|
| id | integer, primary key, auto-increment | |
| first_name | varchar(100), null | trimmed; max 100 |
| last_name | varchar(100), not null | trimmed; required ("Last name is required."); max 100 |
| email | varchar(254), null | NFKC, trimmed; valid email ("Enter a valid email address."); max 254; not unique |
| phone | varchar(40), null | as accounts.phone |
| job_title | varchar(100), null | trimmed; max 100 |
| account_id | integer, null, FK → accounts.id **ON DELETE SET NULL**, **indexed** | an Account the user may see ("Choose an Account from the list.") or empty. *(2026-12-28, 005 stop 4b)* This is for a value that is sent. The stored one may be an Account the user may not see: the answer then has `account: null` and `account_hidden: true`, and an edit without `account_id` keeps the link |
| owner_id | integer, not null, FK → users.id, **indexed** | OwnedMixin; as accounts.owner_id |
| created_at | datetime(6), not null | TimestampMixin |
| updated_at | datetime(6), not null | TimestampMixin |

Indexes: `ix_contacts_last_name_first_name` on (`last_name`, `first_name`) for sorting,
`ix_contacts_account_id` (an Account's Contacts section), `ix_contacts_owner_id`.

Model relationships: `Contact.account` (many-to-one) to read the Account's name;
`Account.owner` and `Contact.owner` (many-to-one to `User`) to read the owner's full name. No
one-to-many collections, so no `passive_deletes` setting is needed: the database rule
`ON DELETE SET NULL` clears the link. The model's column still declares
`ForeignKey("accounts.id", ondelete="SET NULL")`, because the tests build their tables with
`Base.metadata.create_all` ([research.md](./research.md) §5).

## Messages (spec FR-022 and scenarios)

| Field | Problem | Message |
|---|---|---|
| any text field | too long | "<Field> must be at most N characters." (e.g. "City must be at most 100 characters.") |
| name | empty, only spaces, or sent as `null` (create and edit) | "Account name is required." |
| last_name | empty, only spaces, or sent as `null` (create and edit) | "Last name is required." |
| name, last_name | missing from a create request | "This field is required." (001's message for a missing field) |
| owner_id | sent as `null` on edit | "This field cannot be empty." (as in 001's user edit) |
| industry | not in the list | "Choose an industry from the list." |
| email | not an email | "Enter a valid email address." |
| website | other scheme, no host, spaces | "Enter a web address starting with http:// or https://." |
| phone | other characters | "Phone may contain only digits, spaces and + - ( )." |
| postal_code | other characters | "Postal code may contain only letters, digits, spaces and hyphens." |
| account_id | unknown or not visible | "Choose an Account from the list." |
| owner_id | inactive, unknown or not visible | "Choose an active user as owner." *(2026-12-28, 005 build phase 3)* Now "Choose an owner from the list.", also for a CEO and everyone else outside the choice |

Field labels used in the length message: Account name, Street, Website, First name, Last name,
Job title, City, Prefecture/State, Country, Email, Phone, Postal code, Description.

## Lifecycle

```text
 create (owner = creator) ──► exists ──► delete (permanent)
                                │  ▲
                   edit fields, │  │ change owner (to an active user)
                                ▼  │
                               exists
```

| Event | Effect |
|---|---|
| Create Account / Contact | `owner_id` = the logged-in user; any owner sent is ignored |
| Edit (without `owner_id`) | changed fields saved; owner unchanged, even if the owner is now inactive |
| Change owner | new owner must be active and visible to the user; an Account's Contacts keep their own owners. *(2026-12-28, 005 build phase 3)* Only with the right to change owners, and only to a user in the choice |
| Delete Contact | row removed; its Account is unchanged |
| Delete Account | row removed; MySQL sets `account_id = NULL` on all its Contacts (visible or not) in the same statement; their `updated_at` is not changed ([research.md](./research.md) §5) |
| Owner deactivated (001) | records keep the owner; the owner's name is still shown |

## Relationships

- Account → one owner (User). Contact → one owner (User). Users are never deleted (001), so an
  owner never disappears.
- Contact → zero or one Account. Account → zero or more Contacts (read by query only).
