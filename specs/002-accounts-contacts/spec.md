# Feature Specification: Accounts and Contacts

**Feature Branch**: `002-accounts-contacts`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Accounts and Contacts. Logged-in users can create, view, edit, delete
and list Accounts (companies we sell to) and Contacts (people). An Account has a name (required),
industry, phone, website, an address (street, city, prefecture/state, postal code, country) and a
description. A Contact has a first name, a last name (required), email, phone, job title, and can
belong to one Account. An Account's page lists its Contacts, and a new Contact can be added from
there. Every Account and Contact has an owner (a user), set to the person who created it. The
Accounts and Contacts lists can be searched by name and are sorted by name. Every read, create,
edit, delete and list goes through the central permission layer from 001 (permissions.can /
require / visible_records), which still allows everything for active users; Profiles (005) and
Roles (006) will restrict it later without changing these screens or endpoints. Errors use the
standard error format from 001. Sidebar entries 'Accounts' and 'Contacts' for all users. Our own
wording; no Salesforce names or design. Open questions for clarify: what happens to Contacts when
their Account is deleted; whether the owner can be changed and by whom; which fields have length
or format rules."

## Clarifications

### Session 2026-12-21

- Q: When someone deletes an Account that still has Contacts linked to it, what happens to those
  Contacts? → A: The Contacts stay and become Contacts with no Account; the confirmation says how
  many Contacts will lose their Account.
- Q: Can the owner of an Account or Contact be changed, and by whom? → A: Yes: any user who may
  edit the record (as decided by the central permission check) can change its owner to any
  active user.
  *Note (2026-12-28, developer, 005): no longer to any active user: the role decides who may be
  chosen (`specs/005-roles-access/spec.md` FR-020 to FR-024).*
- Q: Which length limits and format checks do Account and Contact fields have? → A: Length
  limits on every field; email must be a valid email address; website must start with http:// or
  https:// (https:// is added if no start is typed); phone may contain only digits, spaces and
  + - ( ); postal code only letters, digits, spaces and hyphens. Full-width characters in these
  four fields are converted to half-width before checking and saving.
- Q: Is an Account's industry picked from a fixed list or typed freely? → A: A fixed list kept by
  the app, or empty: Manufacturing, IT and Software, Finance and Insurance, Retail and Wholesale,
  Healthcare, Education, Construction and Real Estate, Transport and Logistics, Government and
  Public, Other.

## User Scenarios & Testing *(mandatory)*

The users are the same sales staff and administrators as in 001. In this feature, every active
logged-in user (administrator or standard user) may do everything with Accounts and Contacts,
because the central permission check still allows everything. Later features (005 Profiles,
006 Roles) make it stricter without changing anything in this feature.

*Note (2026-12-28, developer, 005): this is now 005 Roles and access. The role decides what a user
may do and see (`specs/005-roles-access/spec.md` FR-002, FR-013), and the screens hide what the user
may not use (FR-026).*

### User Story 1 - Keep a list of Accounts (Priority: P1)

A salesperson records a company they sell to as an Account, opens it later to see its details,
corrects its details when they change, and sees all Accounts in one list sorted by name.

**Why this priority**: Accounts are the base of the CRM. Contacts (and later Opportunities) hang
off them; with Accounts alone, the app already holds a basic customer list.

**Independent Test**: log in, create an Account with only a name, then one with every field
filled in; open each from the list, edit one, and check the list order and the shown owner.

**Acceptance Scenarios**:

1. **Given** a logged-in user on the Accounts list, **When** they create an Account with a name
   only, **Then** the Account is saved, its page is shown, and its owner is the user who created
   it.
2. **Given** a logged-in user, **When** they create an Account with name, industry, phone,
   website, street, city, prefecture/state, postal code, country and description, **Then** all
   values are saved and shown on the Account's page.
3. **Given** a user creating or editing an Account, **When** the name is empty (or only spaces),
   **Then** nothing is saved and "Account name is required." is shown next to the name field.
4. **Given** several Accounts, **When** a user opens the Accounts list, **Then** every Account
   they may see is listed, sorted by name A to Z without regard to upper/lower case, showing at
   least name, industry, phone, city and owner.
5. **Given** an existing Account, **When** a user edits any of its fields (other than the owner)
   and saves, **Then** the changes are shown on its page and in the list, and the owner does not
   change (owner changes: User Story 6).
6. **Given** an Account's page, **When** a user looks at it, **Then** they see every field, the
   owner's full name, and when the Account was created and last changed.
7. **Given** a user editing an Account, **When** they cancel, **Then** nothing is changed.

---

### User Story 2 - Keep a list of Contacts (Priority: P1)

A salesperson records the people they deal with as Contacts, optionally linking each one to the
Account (company) they work for, and sees all Contacts in one list sorted by name.

**Why this priority**: knowing whom to call at a customer is the second half of a basic customer
list.

**Independent Test**: create a Contact with only a last name, then one linked to an existing
Account with every field filled in; open, edit and list them.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they create a Contact with a last name only, **Then** the
   Contact is saved without an Account, its page is shown, and its owner is the user who created
   it.
2. **Given** existing Accounts, **When** a user creates a Contact with first name, last name,
   email, phone, job title and an Account chosen from the existing Accounts, **Then** all values
   are saved, and the Contact's page shows the Account name as a link to the Account's page.
3. **Given** a user creating or editing a Contact, **When** the last name is empty (or only
   spaces), **Then** nothing is saved and "Last name is required." is shown next to the field.
4. **Given** several Contacts, **When** a user opens the Contacts list, **Then** every Contact
   they may see is listed, sorted by last name and then first name (A to Z, ignoring upper/lower
   case), showing at least full name, Account, job title, email, phone and owner.
5. **Given** an existing Contact, **When** a user changes its Account to another Account, or
   removes the Account, **Then** the change is saved and the Contact appears only on the new
   Account's page (or on none).
6. **Given** a user choosing an Account for a Contact, **When** the chosen Account no longer
   exists (for example, deleted by someone else in the meantime), **Then** nothing is saved and
   the problem is shown next to the Account field.

---

### User Story 3 - See and add Contacts from an Account's page (Priority: P2)

On an Account's page, the salesperson sees everyone they know at that company and can add a new
person there without retyping the company.

**Why this priority**: makes the two lists work together, but Accounts and Contacts are already
usable without it.

**Independent Test**: open an Account, add a Contact from its page, and check that the new
Contact is linked to the Account and appears in the Account's Contacts section.

**Acceptance Scenarios**:

1. **Given** an Account with linked Contacts, **When** a user opens the Account's page, **Then** a
   Contacts section lists the linked Contacts they may see, sorted by last name then first name,
   each linking to the Contact's page.
2. **Given** an Account with no linked Contacts, **When** a user opens its page, **Then** the
   Contacts section says there are no Contacts yet and offers "New Contact".
3. **Given** an Account's page, **When** a user chooses "New Contact" there and saves a Contact,
   **Then** the Contact is linked to that Account (the Account is already filled in), and the user
   returns to the Account's page, where the new Contact is listed.

---

### User Story 4 - Search the lists by name (Priority: P2)

With many records, a salesperson types part of a name to find an Account or Contact quickly.

**Why this priority**: lists without search become slow to use as data grows, but small lists
work without it.

**Independent Test**: with several Accounts and Contacts, type part of a name in each list's
search box and check which records remain.

**Acceptance Scenarios**:

1. **Given** Accounts "Kobe Steel Works", "Osaka Foods" and "kobe bakery", **When** a user
   searches the Accounts list for "kobe", **Then** only "kobe bakery" and "Kobe Steel Works" are
   shown, still sorted by name.
2. **Given** Contacts "Aiko Tanaka" and "Ken Tanabe", **When** a user searches the Contacts list
   for "tana", **Then** both are shown; **When** they search for "aiko", **Then** only "Aiko
   Tanaka" is shown.
3. **Given** a search that matches nothing, **When** the list is shown, **Then** it says that no
   records match the search, and offers a way to clear the search.
4. **Given** a search with spaces at the start or end, **When** it is run, **Then** the spaces are
   ignored; an empty search shows the full list.

---

### User Story 5 - Delete Accounts and Contacts (Priority: P2)

A salesperson removes an Account or a Contact that was entered by mistake or is no longer needed.

**Why this priority**: needed to keep the data clean, but not needed to start using the lists.

> **Note (2026-12-22, 003)**: from 003 on, deleting an Account that has any Opportunity is refused
> and nothing changes. See `specs/003-opportunities/spec.md` (User Story 4, FR-015).

> **Note (2026-12-24, 004)**: from 004 on, after the delete question is confirmed on an
> Account's or a Contact's page, the page shows "Deleting <name>… Undo" for 5 seconds and only
> then sends the delete; "Undo", or leaving the page during the wait, deletes nothing. The
> Contact's question is "Delete <name>?". See `specs/004-leads/spec.md` (User Story 8, FR-037 to
> FR-040).

> **Note (2026-12-24, 009)**: from 009 on, deleting an Account also deletes its Activities, whoever
> logged them, and the Account's delete question always ends with "Its Activities will be deleted
> too." (without a number). See `specs/009-activities/spec.md` (User Story 1, FR-012, FR-013).

**Independent Test**: delete a Contact, then delete an Account (with and without linked
Contacts), and check the lists and the Account's page.

**Acceptance Scenarios**:

1. **Given** a Contact's page, **When** a user chooses "Delete" and confirms, **Then** the Contact
   is removed for good, the user is taken to the Contacts list (or back to the Account's page if
   they came from there), and the Contact no longer appears anywhere.
2. **Given** a user who chooses "Delete", **When** they cancel the confirmation, **Then** nothing
   is deleted.
3. **Given** an Account with no linked Contacts, **When** a user deletes it and confirms, **Then**
   the Account is removed for good and no longer appears in the list or in any Account choice.
4. **Given** an Account with linked Contacts, **When** a user deletes it and confirms, **Then**
   the Account is removed for good, and its Contacts are kept as Contacts with no Account (they
   stay in the Contacts list with an empty Account). Before confirming, the confirmation tells the
   user how many of the Account's Contacts (that the user may see) will lose their Account.
5. **Given** a record deleted by someone else, **When** a user opens it, edits it or saves it,
   **Then** they see "The requested item was not found." and nothing is created or changed.
   *Note (2026-12-23, 004): a delete on the Account's or Contact's page of a record someone else
   already deleted shows the not-found page with a link back to the list; any other failed delete
   shows the message at the top of the page with the focus on the page heading
   (`specs/004-leads/spec.md` User Story 4 scenario 3, FR-025).*

---

### User Story 6 - Owners and the central permission check (Priority: P1)

Every Account and Contact belongs to an owner (a user). Every action on them, and every decision
about which of them a user sees, goes through the central permission check from 001. Today it
allows everything for active users; later features only change that check.

**Why this priority**: required by the constitution (security by default, owner on every business
record), and it is what lets Profiles (005) and Roles (006) restrict access later without
touching these screens.

**Independent Test**: check that created records get the creator as owner; check (with automated
tests that make the central check refuse) that every list, page and action respects it; check
that a logged-out visitor is refused.

**Acceptance Scenarios**:

1. **Given** a user who creates an Account or a Contact, **When** it is saved, **Then** its owner
   is that user, whatever the request asked for.
   *Note (2026-12-23, 004): an Account or Contact created by converting a Lead is owned by the
   Lead's owner (by the converting user if that owner is inactive); see `specs/004-leads/spec.md`
   FR-017.*
2. **Given** an existing record, **When** a user who may edit it chooses another **active** user
   as owner and saves, **Then** the new owner is saved and shown; **When** they edit other fields
   without touching the owner, **Then** the owner stays the same.
3. **Given** an active logged-in user, **When** they read, create, edit, delete or list Accounts
   or Contacts, **Then** the central permission check is asked first, and in this feature it
   allows the action and shows all records.
   *Note (2026-12-28, developer, 005): in scenario 2 the new owner must be one the user may choose,
   and in scenario 3 the role now decides (`specs/005-roles-access/spec.md` FR-002, FR-013, FR-020
   to FR-024).*
4. **Given** the central permission check refuses an action (as it will under 005 / 006), **When**
   a user tries that action, **Then** it is refused with "You do not have permission to do this."
   in the standard error format, and nothing is changed.
5. **Given** the central permission check hides some records from a user (as it will under 006),
   **When** that user opens the lists, an Account's Contacts section, the Account choice on a
   Contact, or a search, **Then** the hidden records do not appear; **When** they open a hidden
   record directly by its address, **Then** they get "The requested item was not found."
6. **Given** a visitor who is not logged in, or a deactivated user, **When** they try any Accounts
   or Contacts page or action, **Then** they are refused exactly as in 001 (sent to the login page,
   or "Please log in." / "You have been logged out. Please log in again.").
7. **Given** a record whose owner has since been deactivated, **When** a user views it, **Then** it
   still shows that owner's full name, and the record can be used as normal.
8. **Given** a user changing a record's owner, **When** the chosen user is inactive or does not
   exist, **Then** nothing is saved and "Choose an active user as owner." is shown next to the
   owner field. The owner choice lists only active users, sorted by full name.
   *Note (2026-12-28, developer, 005): the choice depends on the role, and the text becomes "Choose
   an owner from the list." (`specs/005-roles-access/spec.md` FR-020 to FR-023).*
9. **Given** the central permission check refuses a user the right to edit a record, **When** they
   try to change its owner, **Then** it is refused with "You do not have permission to do this."
   and nothing is changed.

---

### User Story 7 - Sidebar entries (Priority: P1)

Every logged-in user finds Accounts and Contacts in the sidebar.

**Why this priority**: without menu entries, nobody can reach the new pages.

**Independent Test**: log in as an administrator and as a standard user, and check the sidebar.

**Acceptance Scenarios**:

1. **Given** a logged-in standard user, **When** they look at the sidebar, **Then** it shows
   "Home", "Accounts", "Contacts" and "My Password".
2. **Given** a logged-in administrator, **When** they look at the sidebar, **Then** it shows
   "Home", "Accounts", "Contacts", "Users" and "My Password".
3. **Given** a user on any Accounts page, **When** they look at the sidebar, **Then** "Accounts" is
   marked as the current section (and likewise "Contacts" on Contacts pages).

---

### Edge Cases

- Text fields are trimmed of spaces at the start and end before saving; a field that is empty
  after trimming is stored as empty (no value), and for a required field this is refused.
- Two Accounts may have the same name (different companies can share a name, and branches are
  entered separately); no duplicate check is made. The same applies to Contacts.
  *Note (2026-12-23, 004): from 004 on, creating an Account or Contact shows a duplicate warning
  with "Save anyway" (still allowed); edits are not checked. See `specs/004-leads/spec.md` User
  Story 5, FR-026 to FR-028.*
- Name search ignores upper/lower case and matches any part of the name ("contains"). For
  Contacts it matches the first name, the last name, or the full name "First Last".
- Sorting ignores upper/lower case. Records with the same sort name are shown in the order they
  were created.
- A Contact without a first name is shown and sorted by its last name only.
- Two users edit the same record at the same time: the last save wins (as for users in 001).
- A user edits a Contact while another user deletes its Account: saving with the deleted Account
  still chosen is refused, with the problem shown next to the Account field (User Story 2,
  scenario 6); the user can save again with another Account or none. A Contact never points at
  an Account that no longer exists.
- Deleting an Account also clears the Account of linked Contacts the user may not see (once
  Roles, 006, hide some); those Contacts are kept too.
- Opening an address for an Account or Contact that does not exist shows "The requested item was
  not found." inside the layout, with a link back to the list.
- If the database cannot be reached, users see "Something went wrong, please try again." (as in
  001).
- Full-width input in email, website, phone and postal code (for example "０３－１２３４－５６７８"
  or "ｉｎｆｏ＠ｅｘａｍｐｌｅ．ｃｏｍ") is converted to half-width ("03-1234-5678",
  "info@example.com") before it is checked and saved; the converted value is what is shown
  afterwards. Lengths are checked after conversion and trimming.
- In phone and postal code, common dash characters that this conversion does not change (the
  katakana long-vowel mark "ー" U+30FC, the minus sign "−" U+2212, and U+2010 to U+2015 such as
  "‐" and "–") are also converted to "-" before checking and saving (for example "078ー123ー4567"
  is saved as "078-123-4567").
- A phone number with words in it (such as "ext. 12") is refused under the phone rule (FR-022);
  extensions go in the description.
- A website typed as "example.com" is saved as "https://example.com"; one starting with any other
  scheme (such as "ftp://" or "javascript:") is refused.
- A record whose owner was later deactivated can still be edited and saved without changing the
  owner; only a newly chosen owner must be active.

## Requirements *(mandatory)*

### Functional Requirements

**Accounts**

- **FR-001**: Users MUST be able to create an Account with a name (required) and, optionally,
  industry, phone, website, street, city, prefecture/state, postal code, country and description.
  *Note (2026-12-23, 004): before a new Account is saved, the duplicate warning of
  `specs/004-leads/spec.md` FR-026 to FR-028 is shown when one with the same name exists.*
- **FR-002**: Users MUST be able to view an Account's page, showing all its fields, its owner's
  full name, when it was created and last changed, and its Contacts section (FR-011).
- **FR-003**: Users MUST be able to edit every Account field listed in FR-001. An empty name MUST
  be refused with "Account name is required."
- **FR-004**: Users MUST be able to delete an Account after confirming. Deletion is permanent.
  Its linked Contacts MUST NOT be deleted: they MUST be kept with no Account. The confirmation
  MUST say how many of the linked Contacts that the user may see will lose their Account.
  *Note (2026-12-22, 003): from 003 on, the delete is refused when the Account has Opportunities;
  see `specs/003-opportunities/spec.md` FR-015.*
  *Note (2026-12-24, 004): after the confirmation, the delete is sent only after a 5-second wait
  with "Undo" (`specs/004-leads/spec.md` FR-037, FR-038); the confirmation still says how many
  Contacts will lose their Account. On an Account's page that shows an Opportunity, the refusal
  of 003 FR-015 comes at once, without the confirmation (004 FR-039).*
  *Note (2026-12-24, 009): the Account's Activities are deleted with it, and the confirmation always
  ends with "Its Activities will be deleted too." (`specs/009-activities/spec.md` FR-012, FR-013).*
  *Note (2026-12-28, developer, 005): a Sales Rep and a CEO may not delete Accounts
  (`specs/005-roles-access/spec.md` FR-002).*
- **FR-005**: The Accounts list MUST show the Accounts the user may see, sorted by name (ignoring
  upper/lower case), with at least name, industry, phone, city and owner, each row linking to the
  Account's page.

**Contacts**

- **FR-006**: Users MUST be able to create a Contact with a last name (required) and, optionally,
  first name, email, phone, job title and one Account.
  *Note (2026-12-23, 004): before a new Contact is saved, the duplicate warning of
  `specs/004-leads/spec.md` FR-026 to FR-028 is shown (same email, or same full name in the same
  Account).*
- **FR-007**: Users MUST be able to view a Contact's page, showing all its fields, its Account (as
  a link), its owner's full name, and when it was created and last changed.
- **FR-008**: Users MUST be able to edit every Contact field listed in FR-006, including changing
  or removing its Account. An empty last name MUST be refused with "Last name is required."
  *Note (2026-12-28, developer, 005): a Contact whose Account the user may not see says "Account not
  available"; saving without changing it keeps the link (`specs/005-roles-access/spec.md` FR-017,
  FR-018).*
- **FR-009**: Users MUST be able to delete a Contact after confirming. Deletion is permanent and
  does not affect its Account.
  *Note (2026-12-24, 004): the confirmation is "Delete <name>?", and the delete is sent only after
  a 5-second wait with "Undo" (`specs/004-leads/spec.md` FR-037, FR-038, FR-040).*
  *Note (2026-12-28, developer, 005): a CEO may not delete Contacts; a Sales Rep only own ones
  (`specs/005-roles-access/spec.md` FR-002).*
- **FR-010**: The Contacts list MUST show the Contacts the user may see, sorted by last name and
  then first name (ignoring upper/lower case), with at least full name, Account, job title, email,
  phone and owner, each row linking to the Contact's page.
- **FR-011**: An Account's page MUST list the Contacts linked to it that the user may see, and MUST
  offer "New Contact", which opens the Contact form with that Account already chosen and returns
  to the Account's page after saving.
- **FR-012**: The Account of a Contact MUST be chosen from existing Accounts the user may see
  (by name); a Contact MUST NOT be linked to an Account that does not exist or that the user may
  not see.

**Field rules**

- **FR-022**: Account and Contact fields MUST follow these rules, checked when creating and
  editing, with each problem shown next to its field and nothing saved:
  - Maximum lengths (in characters, after trimming): Account name, street and website 255; first
    name, last name, job title, city, prefecture/state and country 100; email 254; phone 40;
    postal code 20; description 4,000. Message: "<Field> must be at most N characters." (for
    example "City must be at most 100 characters.").
  - Industry, if given, MUST be one of this fixed list, shown in this order: Manufacturing, IT
    and Software, Finance and Insurance, Retail and Wholesale, Healthcare, Education,
    Construction and Real Estate, Transport and Logistics, Government and Public, Other. Any other
    value MUST be refused: "Choose an industry from the list."
  - Before checking, full-width letters, digits, symbols and spaces in email, website, phone and
    postal code MUST be converted to half-width. In phone and postal code, common dash characters
    that this conversion does not change (the katakana long-vowel mark "ー" U+30FC, the minus sign
    "−" U+2212, and U+2010 to U+2015 such as "‐" and "–") MUST also be converted to "-".
  - Email, if given, MUST be a valid email address: "Enter a valid email address."
  - Website, if given, MUST start with "http://" or "https://"; if it has no scheme, "https://"
    MUST be added in front. Any other scheme MUST be refused: "Enter a web address starting with
    http:// or https://."
  - Phone, if given, MUST contain only digits, spaces and the characters + - ( ): "Phone may
    contain only digits, spaces and + - ( )."
  - Postal code, if given, MUST contain only letters, digits, spaces and hyphens: "Postal code may
    contain only letters, digits, spaces and hyphens."

**Search**

- **FR-013**: The Accounts list and the Contacts list MUST each have a search by name: part of the
  name, ignoring upper/lower case and spaces at the start and end (Edge Cases). Results keep the
  list's sort order; an empty search shows the full list; no matches shows a clear "no matches"
  message.
  *Note (2026-12-30, 015): the search of Contacts also finds "Last First", and both orders also with a full-width space
  between the names (佐藤　健); see `specs/015-japanese/spec.md` FR-014a.*

**Owner and permissions**

- **FR-014**: Every Account and Contact MUST have an owner (a user). On create, the owner MUST be
  set to the logged-in user, ignoring any owner sent with the request. A user who may edit the
  record (decided by the central permission check, as for any edit) MUST be able to change its
  owner to any active user; an inactive or unknown user MUST be refused with "Choose an active
  user as owner." Editing other fields MUST NOT change the owner. Changing an Account's owner
  MUST NOT change the owners of its Contacts.
  *Note (2026-12-23, 004): one exception, only for Convert: an Account or Contact created by
  converting a Lead is owned by the Lead's owner, or by the converting user if that owner is
  inactive (`specs/004-leads/spec.md` FR-017).*
  *Note (2026-12-28, developer, 005): "any active user" ends: the role decides who may be chosen,
  and the refusal text changes (`specs/005-roles-access/spec.md` FR-020 to FR-024). Edits and
  deletes check the right again at the moment of saving (FR-035).*
- **FR-015**: Every read, create, edit and delete of an Account or Contact MUST be decided by the
  central permission check from 001 (FR-022 there) before anything is shown or changed. A refusal
  MUST return "You do not have permission to do this." and change nothing.
- **FR-016**: Every list of Accounts or Contacts (the two lists, searches, an Account's Contacts
  section, and the Account choice on a Contact) MUST be limited to the records the central
  permission check says the user may see. A record the user may not see MUST be answered with
  "The requested item was not found." when opened directly, so its existence is not revealed.
  *Note (2026-12-23, 004): one written exception: when an Account is created or a Lead is
  converted, the app may say "An Account with this name already exists, but you do not have
  access to it. Ask your manager." (a yes / no answer of the central permission check, no
  details); see `specs/004-leads/spec.md` FR-027, FR-028.*
- **FR-017**: In this feature the central permission check MUST keep its 001 behaviour: allow
  everything and show all records to every active logged-in user; refuse everyone else. No
  permission rule for Accounts or Contacts may live outside that one check.
  *Note (2026-12-28, developer, 005): ended by 005: the role decides
  (`specs/005-roles-access/spec.md` FR-002, FR-013).*
- **FR-018**: Every Accounts and Contacts page and request MUST require a logged-in active user,
  with the same refusals as 001 (FR-014, FR-020 there).

**Errors, layout, wording**

- **FR-019**: All errors MUST use the app's standard error format from 001, with field problems
  shown next to their fields, and MUST NOT contain technical details.
- **FR-020**: The sidebar MUST show "Accounts" and "Contacts" to every logged-in user, after
  "Home", and mark the current section.
  *Note (2026-12-23, 004): "Leads" now comes between "Home" and "Accounts"
  (`specs/004-leads/spec.md` FR-034).*
- **FR-021**: All names, wording and look MUST be the app's own; no Salesforce names, logos or
  design may be used.

### Key Entities

- **Account**: a company we sell to. Name (required), industry, phone, website, street, city,
  prefecture/state, postal code, country, description, owner (a user), and when it was created
  and last changed. Has zero or more Contacts. Later, Opportunities (003) and lead conversion
  (004) link to it.
- **Contact**: a person. First name, last name (required), email, phone, job title, at most one
  Account, owner (a user), and when it was created and last changed.
- **User** (from 001): the owner of every Account and Contact. Users are never deleted, so an
  owner never disappears.
- **Permission check** (from 001): the one decision point for "may this user read, create, edit or
  delete this Account / Contact?" and "which Accounts / Contacts may this user see?".

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create an Account with a name, phone and city in under 1 minute, and a
  Contact linked to it from the Account's page in under 1 minute.
- **SC-002**: With 500 Accounts and 1,000 Contacts, a user finds a record by typing part of its
  name and sees the matching rows in under 2 seconds.
- **SC-003**: 100% of Accounts and Contacts pages and actions are refused to visitors who are not
  logged in (checked against the full list).
- **SC-004**: 100% of Accounts and Contacts actions and lists consult the central permission
  check: when the check is made to refuse or to hide records in automated tests, every action is
  refused and every list hides those records, with no change to any screen or request.
- **SC-005**: 100% of created Accounts and Contacts have the creating user as owner.
  *Note (2026-12-23, 004): except Accounts and Contacts created by converting a Lead, which are
  owned by the Lead's owner (`specs/004-leads/spec.md` FR-017).*
- **SC-006**: A first-time user, given only their login details, can create an Account, add a
  Contact to it, and find both again with the search, without help.
- **SC-007**: All tests from 001 still pass after this feature (with the 001 sidebar checks
  updated to include the new entries).

## Assumptions

- An administrator-editable industry list is out of scope (the fixed list is in FR-022).
- Country and prefecture/state are free text (no fixed list), so foreign customers can be entered.
- Deletion is permanent: there is no recycle bin or undo. Audit history is out of scope (as in
  001).
  *Note (2026-12-24, 004): there is still no recycle bin, but a delete can now be undone during
  the 5 seconds before it is sent (`specs/004-leads/spec.md` User Story 8, FR-037); nothing about
  the wait is stored, and once sent the delete is permanent.*
- Lists show all matching records on one page; the data is small enough (hundreds to a few
  thousand records) that paging is not needed in this feature.
- Search is by name only; searching other fields (email, phone, city) and filters are out of
  scope.
- The website, email and phone values are shown as plain text (or simple links); there is no
  calling, emailing or map integration.
- 001's sidebar rule (FR-018 there: "Later features add their own entries") allows the new
  entries; the 001 sidebar acceptance checks are updated to include them.
- Created and last-changed times are shown in Japan time (JST), as decided in PROJECT_CONTEXT.md.
- Only English wording is needed; the app is used in a desktop browser.
  *Note (2026-12-22, 003): from 003 on, every page, including the 002 pages, must work on a phone,
  a tablet and a PC; see `specs/003-opportunities/spec.md` User Story 9, FR-038.*
  *Note (2026-12-30, 015): English and Japanese since 015; see `specs/015-japanese/spec.md`.*
- Out of scope: Opportunities (003), Leads (004), Profiles (005), Roles (006), the AI assistant
  (008), importing or exporting records, merging duplicates, account hierarchies (parent
  companies), a Contact belonging to more than one Account, activity history, and any Salesforce
  names or design.
  *Note (2026-12-24, 009): Activities (calls, visits, emails and notes) on Accounts and
  Opportunities now come with 009 (`specs/009-activities/spec.md`).*
- Dependencies: 001 Foundation (login, users, layout, central permission check, error format,
  owner column for business records).
