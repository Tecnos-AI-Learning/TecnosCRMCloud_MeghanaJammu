# Feature Specification: Leads and Lead Conversion

**Feature Branch**: `004-leads`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Leads and lead conversion. A Lead is one person and their company,
before they are a customer, with no linked Contacts. Fields: last name (required), first name,
company (required), job title, email and phone (at least one of the two), source (Website,
Referral, Exhibition, Phone call, Email, Other), description, owner. Stages New, Contacted,
Qualified (open), Converted, Not a fit; a new Lead starts in New; the open stages are chosen
freely in the edit form. 'Not a fit' has its own button with a reason (No need, No budget, No
reply, Wrong contact, Duplicate, Other; note required for Other) and can be reopened, as Lost and
Reopen in 003. Every change is checked against the Lead as it is at the save. Convert (from an
open Lead, on its own page) creates a Contact, a new Account or uses an existing one, and
optionally an Opportunity, all together or nothing; existing records are never changed; the
Lead's owner owns the new records; a converted Lead is kept read-only with links to the records.
A duplicate warning with 'Save anyway' on the create forms of Accounts, Contacts and Leads, which
never reveals hidden records except one neutral sentence for a hidden Account with the same name.
Leads list with Open / Not a fit / Converted / All and a search; no board; sidebar entry between
Home and Accounts; phone, tablet and PC. Delete for open and Not a fit Leads. A 5-second undo on
delete for Accounts, Contacts, Opportunities and Leads, as its own lowest-priority story and last
build phase. Permissions through the central permission check, as in 002 and 003. Out of scope: a
Lead board, Leads in My Day (009), import, merging duplicates, similar-name matching, undoing a
conversion, lead scoring, automatic assignment, roles (005)." (Full list of decisions A1 to J
given by the developer on 2026-12-23.)

## Clarifications

### Session 2026-12-23

- Correction (developer review): a delete that fails because someone else already deleted the
  record shows the not-found page with a link back to the list (Lead, Account, Contact) or the
  board (Opportunity), on all four record pages, as the Opportunity's page does today. Every other
  failure (refused, lost connection, server error) shows the message at the top of the page and
  puts the focus on the page heading. This is part of User Story 4, so it is also done if the undo
  (User Story 8) is cut (User Story 4 scenarios 3 and 4, User Story 8 scenario 6, FR-025; dated
  note in 002 User Story 5).
- Correction (developer review): Account matches, in the duplicate warning and on the Convert
  page, show the Account's name, city and owner, so that two Accounts with the same name can be
  told apart. The hidden-Account sentence stays without any detail (FR-012, FR-027).
- Correction (developer review): a Contact match (duplicate warning, Convert page) shows its
  Account only if the user may see that Account; otherwise no Account name, link or hint is given
  (FR-013, FR-027).
- Correction (developer review): on the Convert page, when the user changes the Account choice,
  the Contact matches (and the information line about a Contact with the same email) are worked
  out again and the Contact choice starts again by the rules of FR-013; the Opportunity fields
  keep what was typed (FR-013).
- Correction (developer review): on the Convert page, "Use existing" for the Account is not
  offered when the user may see no Accounts; "Use existing" for the Contact is not offered when
  the chosen Account has no Contacts the user may see. "Create new" is then chosen (FR-012,
  FR-013).
- Correction (developer review, User Story 8 only): on an Account's page, "Delete" can be used only
  after both the Contacts and the Opportunities sections have loaded or failed to load, so the
  immediate refusal of FR-039 is never missed. If the shown Opportunities are out of date, the
  user refreshes the page. Accepted (FR-039).
- Decision (developer review): Convert uses the Lead as it is at the moment of saving; the matches
  shown on the Convert page may be older. Accepted, no version tracking (Edge Cases).
- Decision (developer review): "Use existing" for a Contact offers all Contacts of the chosen
  Account that the user may see, matches first (FR-013).
- Decision (developer review): "Newest first" is by created time for Not a fit and All, and by
  converted time for Converted (FR-006).
- Decision (developer review): Delete checks only "converted or not", also when the delete is sent
  after the undo wait. Accepted (Edge Cases).
- Decision (developer review): the duplicate check runs only after the permission check: a user
  without the right to create the record gets the normal refusal "You do not have permission to do
  this." and learns nothing about matches (User Story 5 scenario 9, FR-026).
- Decision (2026-12-23, developer, plan review; was plan.md open question Q1): when the database
  reports a deadlock or a lock wait timeout at any step of a conversion (also while saving it at
  the end), nothing is saved and the user gets "Someone else changed these records at the same
  moment. Please try again." The Convert page shows it at the top and keeps everything chosen and
  typed. There is no automatic retry. Every other server failure stays "Something went wrong,
  please try again.", and other actions keep their behaviour (FR-018, Edge Cases).
  *Note (2026-12-24, 009): from 009 on, deleting an Account or an Opportunity also gives this message
  after a deadlock or a lock wait timeout, because its Activities are deleted with it
  (`specs/009-activities/spec.md` FR-040). Convert does not change.*
- Correction (2026-12-23, developer, `/speckit-analyze` review): opening the Convert page without
  the right to edit the Lead shows "You do not have permission to do this." with a link to the
  Lead's page, and no form (User Story 2 scenario 18, FR-023).
- Correction (2026-12-23, developer, `/speckit-analyze` review): when the Convert page cannot be
  loaded (lost connection or server error), it shows the message and a link to the Lead's page,
  and no form. When the Contact part cannot be loaded, the Contact part shows the message and a
  "Try again" button; "Convert" stays disabled until the Contact part has loaded, so that no
  match is missed; the Account choice and the Opportunity fields keep what was chosen and typed;
  after "Try again" the focus is never lost (User Story 2 scenario 19, FR-013, FR-023).

### Session 2026-12-24

- Decision (2026-12-24, developer): while no Account is chosen on the Convert page (a match
  exists and nothing is chosen, or "Use existing" is chosen without an Account from the list),
  the Contact part shows "Choose an Account first.", its Contacts are not loaded, and "Convert"
  can be used. "Convert" then sends nothing and shows "Choose an Account." (nothing chosen) or
  "Choose an Account from the list." ("Use existing" without an Account) next to the Account
  choice, with the focus there. "Convert" is disabled only while the Contact part is loading,
  after its loading failed, or while the conversion runs (FR-013).

## User Scenarios & Testing *(mandatory)*

The users are the same sales staff and administrators as in 001 to 003. In this feature, every
active logged-in user may do everything with Leads, because the central permission check still
allows everything. 005 Roles and access makes it stricter without changing anything in this
feature.

*Note (2026-12-28, developer, 005): 005 now does this (`specs/005-roles-access/spec.md` FR-002,
FR-013), and the screens hide what the user may not use (FR-026).*

**Lead stages used throughout this spec** (fixed, in this order):

| Stage | Kind | How it is reached |
|---|---|---|
| New | open | every new Lead starts here; or chosen in the edit form; or by reopening |
| Contacted | open | chosen in the edit form, or by reopening |
| Qualified | open | chosen in the edit form, or by reopening |
| Converted | closed, final | only by Convert (User Story 2) |
| Not a fit | closed | only by "Mark as Not a fit" (User Story 3) |

*Note (2027-01-02, 012): New, Contacted and Qualified can also be chosen in the stage bar on the Lead's page, not only in
the edit form. Converted and Not a fit in the bar start the same Convert page and the same question as the buttons
(`specs/012-stage-bar/spec.md` FR-007, FR-008).*

"Today" and every shown time use Japan time (JST), as in 003. A Lead's **name** is its full name
"First Last" (only the last name when there is no first name), as for Contacts in 002.
*Note (2026-12-30, 015): in Japanese the last name comes first (佐藤 健); see `specs/015-japanese/spec.md`
FR-014.*

### User Story 1 - Record and manage Leads (Priority: P1)

A salesperson meets a possible customer (for example at an exhibition) and records them as a
Lead: the person, their company and how to reach them. They open it later, update its stage as
they get in touch, and see all Leads they still have to work on in one list.

**Why this priority**: Leads are where the sales cycle starts; without them there is nothing to
convert.

**Independent Test**: log in, create a Lead with only the required fields, then one with every
field filled in; open each from the list, edit one (including its stage, also backwards), switch
the list between its groups, search it, and check the order, stage, source and owner.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they create a Lead with a last name, a company and an
   email only, **Then** it is saved in stage "New", its page is shown, and its owner is the user
   who created it.
2. **Given** a user creating a Lead, **When** they fill in first name, last name, company, job
   title, email, phone, source "Exhibition" and description, **Then** all values are saved and
   shown on the Lead's page.
3. **Given** a user creating or editing a Lead, **When** the last name is empty (or only spaces),
   **Then** nothing is saved and "Last name is required." is shown next to it; **When** the
   company is empty, **Then** "Company is required." is shown next to it.
4. **Given** a user creating or editing a Lead, **When** both email and phone are empty, **Then**
   nothing is saved and "Enter an email or a phone number." is shown next to the email and phone
   fields; a Lead with only a phone number is saved.
5. **Given** a user creating or editing a Lead, **When** a field breaks the field rules of 002
   (length, email format, phone characters), **Then** nothing is saved and the same message as in
   002 is shown next to that field; full-width email and phone input is converted to half-width
   before checking, as in 002.
6. **Given** a user creating a Lead, **When** they look at the form, **Then** it has no stage
   choice (a new Lead always starts in New); the source choice offers Website, Referral,
   Exhibition, Phone call, Email, Other, or nothing; a source not on the list is refused with
   "Choose a source from the list."
7. **Given** an open Lead in Qualified, **When** a user edits it and chooses Contacted (or New) and
   saves, **Then** the stage changes backwards without any question.
8. **Given** a user editing an open Lead, **When** they look at the stage choice, **Then** it
   offers only New, Contacted and Qualified; **When** a request to set Converted or Not a fit by
   editing is sent anyway, **Then** nothing is saved and "Choose an open stage." is shown next to
   the stage field.
9. **Given** a Lead's page, **When** a user looks at it, **Then** they see its name, company, job
   title, email, phone, source, description, stage, the owner's full name, when it was created
   and last changed (JST), and, for a Not a fit Lead, its reason and note.
10. **Given** open, Not a fit and converted Leads, **When** a user opens the Leads list, **Then**
    the group "Open" is chosen, showing only Leads in New, Contacted and Qualified, oldest first;
    **When** they choose "Not a fit", "Converted" or "All", **Then** only that group (or every
    Lead) is shown, newest first (by created time; Converted by converted time); the "Not a fit"
    group also shows each Lead's reason.
11. **Given** Leads "Aiko Tanaka" (Kobe Steel Works) and "Ken Mori" (Osaka Foods), **When** a user
    searches for "kobe" or "tana", **Then** only Aiko Tanaka is shown, inside the chosen group and
    in its order; a search that matches nothing says so and offers a way to clear the search.
12. **Given** a user editing a Lead, **When** they cancel, **Then** nothing is changed.

---

### User Story 2 - Convert a Lead (Priority: P1)

When a Lead becomes a real business chance, the salesperson converts it. In one step the app
makes the person a Contact, puts them under a new or existing Account, and, if wanted, starts an
Opportunity, so nothing has to be typed twice. The Lead is kept as a record of where the customer
came from.

**Why this priority**: conversion connects Leads to the rest of the CRM; it is the reason Leads
exist.

**Independent Test**: convert a Lead whose company is new (new Account, Contact and Opportunity);
convert a Lead whose company and person already exist (use the existing Account and Contact,
without an Opportunity); choose an Account that does not match by name from the list; make one
part fail and check nothing was saved; with two browsers, convert the same Lead at the same time;
then delete one of the created records and check the converted Lead's links.

**Acceptance Scenarios**:

1. **Given** an open Lead (New, Contacted or Qualified), **When** the user chooses "Convert" on its
   page, **Then** the Convert page opens with three parts: Account, Contact and Opportunity.
2. **Given** a Lead whose company matches no Account the user may see, **When** the Convert page
   opens, **Then** "Create new" is already chosen for the Account (named as the Lead's company),
   and "Create new" for the Contact; **When** the user chooses "Use existing" for the Account,
   **Then** they can choose any Account they may see from a list (for example "Kobe Steel" for a
   Lead from "Kobe Steel Works"); **When** the user may see no Accounts at all, **Then** "Use
   existing" is not offered and "Create new" is chosen.
3. **Given** a Lead from "kobe steel works" and a visible Account "Kobe Steel Works", **When** the
   Convert page opens, **Then** that Account is offered as a match, shown with its name, city and
   owner (so two Accounts with the same name can be told apart), nothing is chosen yet, and the
   user must choose either the match, another Account from the list, or "Create new"; **When**
   they convert without choosing, **Then** nothing is saved and "Choose an Account." is shown.
4. **Given** an existing Account chosen on the Convert page, **When** that Account has visible
   Contacts with the Lead's email or the Lead's full name, **Then** they are offered as matches
   and nothing is chosen for the Contact; the user must choose a match, another Contact of that
   Account (all its visible Contacts are offered, matches first), or "Create new" (else "Choose a
   Contact." is shown); **When** there is no match, **Then** "Create new" is already chosen;
   **When** that Account has no Contacts the user may see, **Then** "Use existing" is not offered
   and "Create new" is chosen. With a new Account, there are no Contact matches and "Create new" is
   the only choice. **When** the user changes the Account choice, **Then** the Contact matches and
   the information line of scenario 5 are worked out again, the Contact choice starts again by
   these rules, and the Opportunity fields keep what was typed.
5. **Given** a visible Contact outside the chosen Account (or with no Account) with the Lead's
   email, **When** the Convert page shows the Contact part, **Then** an information line says a
   Contact with this email already exists, with a link to it; the Contact's Account is shown only
   if the user may see that Account (otherwise no name, link or hint); converting stays possible.
6. **Given** the Convert page, **When** it opens, **Then** "Create an Opportunity" is ticked, the
   Opportunity name is the Lead's company (editable), the expected close date is empty, the amount
   is empty, and the stage is shown as New (not a choice); **When** the user converts without an
   expected close date, **Then** nothing is saved and "Expected close date is required." is shown;
   all other Opportunity field rules of 003 apply with their messages.
7. **Given** the Convert page with valid choices, **When** the user converts, **Then** in one step:
   the chosen or new Account is used; a new Contact (from the Lead's first name, last name, job
   title, email and phone, linked to that Account) is created, or the chosen Contact is used; if
   the box is ticked, an Opportunity in stage New on that Account is created with the typed name,
   expected close date and amount and the Lead's description; the Lead's stage becomes Converted;
   and the Lead's page is shown.
8. **Given** "Create an Opportunity" is not ticked, **When** the user converts, **Then** no
   Opportunity is created and the Opportunity fields are not checked.
9. **Given** an existing Account or Contact used by Convert, **When** the conversion is saved,
   **Then** that Account or Contact is not changed in any way (not its fields, owner or Account).
10. **Given** a Lead owned by Ken (active), **When** Aiko converts it, **Then** Ken owns the new
    Account, Contact and Opportunity; **When** the Lead's owner is inactive at that moment,
    **Then** Aiko owns them.
    *Note (2026-12-28, developer, 005): an owner who became CEO is treated like an inactive one
    (`specs/005-roles-access/spec.md` FR-032).*
11. **Given** a conversion where any part cannot be saved (for example the chosen Account was
    deleted in the meantime, a field is refused, or the server fails), **When** the user converts,
    **Then** no Account, Contact or Opportunity is created, the Lead stays exactly as it was, and
    the Convert page shows the reason and keeps everything the user chose and typed.
12. **Given** two users on the Convert page of the same Lead, **When** both convert at the same
    moment, **Then** only one conversion is saved; the other is refused with "This Lead has
    already been converted." and creates nothing.
13. **Given** a converted Lead, **When** a user opens its page, **Then** it shows the stage
    Converted, who converted it and when (JST), and links to the Account, the Contact and the
    Opportunity; it offers no Edit, Mark as Not a fit, Reopen, Convert or Delete.
14. **Given** a converted Lead whose Opportunity was not created, or was deleted later, **When**
    its page is shown, **Then** the Opportunity is shown as "—"; likewise for a deleted Account or
    Contact; **When** a linked record exists but the user may not see it, **Then** it is shown as
    "Not available", with no name and no link.
15. **Given** an Account, Contact or Opportunity created by a conversion, **When** a user deletes
    it, **Then** the delete follows the normal rules of 002 and 003; the converted Lead never
    blocks it and stays in the "Converted" group.
16. **Given** a Lead's company "Kobe Steel Works" and an Account with that name that the user may
    not see, **When** the Convert page shows the Account part, **Then** it shows the information
    line "An Account with this name already exists, but you do not have access to it. Ask your
    manager." with no owner, details or link; converting (also with "Create new") stays possible.
17. **Given** a Not a fit Lead, **When** a user looks at its page, **Then** it offers no
    "Convert"; **When** a convert request is sent anyway, **Then** it is refused with "Reopen this
    Lead before converting it." and nothing is created.
18. *(Added 2026-12-23, analyze review.)* **Given** a user whom the central permission check
    refuses the right to edit the Lead, **When** they open its Convert page, **Then** the page
    shows "You do not have permission to do this." with a link to the Lead's page, and no form.
    *Note (2026-12-28, developer, 005): with the role CEO this can now also be checked in the
    browser (`specs/005-roles-access/spec.md` User Story 5, scenario 6).*
19. *(Added 2026-12-23, analyze review.)* **Given** the Convert page, **When** loading the page
    fails (lost connection or server error), **Then** it shows the message and a link to the
    Lead's page, and no form; **When** loading the Contact part fails (when the page opens or
    after an Account change), **Then** the Contact part shows the message and a "Try again"
    button, "Convert" stays disabled until the Contact part has loaded (so that no match is
    missed), the Account choice and the Opportunity fields keep what was chosen and typed, and
    after "Try again" the focus is never lost.

---

### User Story 3 - Mark a Lead as Not a fit, and reopen it (Priority: P2)

Some Leads lead nowhere. The salesperson marks them as Not a fit with a reason, so the open list
stays short and the team can see why Leads were dropped. If the person comes back, the Lead is
reopened.

**Why this priority**: keeps the open list useful, but Leads can be recorded and converted
without it.

**Independent Test**: mark a Lead as Not a fit with and without a note and with "Other"; edit a
Not a fit Lead's fields, reason and owner; reopen it in each open stage; with two browsers, act
on a Lead the other browser has just marked, reopened or converted.

**Acceptance Scenarios**:

1. **Given** an open Lead's page, **When** the user chooses "Mark as Not a fit", **Then** they are
   asked for a reason, chosen from No need, No budget, No reply, Wrong contact, Duplicate, Other
   (in this order, none chosen at first), and a note; **When** they confirm with a reason,
   **Then** the stage becomes Not a fit and the reason and note are saved; **When** they cancel,
   **Then** nothing changes.
2. **Given** the reason question, **When** the user confirms without a reason (or a request sends
   a reason not on the list), **Then** nothing is saved and "Choose a reason." is shown; **When**
   the reason is "Other" and the note is empty (or only spaces), **Then** "Write a note to explain
   the reason." is shown; for any other reason the note may be empty.
3. **Given** a Not a fit Lead's page, **When** the user chooses "Reopen", **Then** they choose New,
   Contacted or Qualified and are warned "Reopen this Lead in <stage>? Its reason and note will be
   cleared."; **When** they confirm, **Then** the stage becomes the chosen one and the reason and
   note are cleared; **When** they cancel, **Then** nothing changes; **When** no stage or another
   stage is chosen, **Then** "Choose an open stage." is shown.
4. **Given** a Not a fit Lead, **When** a user edits its fields, reason, note or owner and saves,
   **Then** the changes are saved with the same rules as for an open Lead and as when marking it
   (scenario 2); the edit form shows the stage as text, not as a choice.
5. **Given** a Not a fit Lead, **When** a request tries to change its stage by editing, **Then**
   it is refused with "This Lead is already Not a fit. Reopen it to change its stage." and
   nothing changes.
6. **Given** a page or edit form showing an old state, **When** the user's action is saved after
   someone else changed the Lead's state, **Then** it is refused with the messages of FR-019 and
   nothing is saved: the Lead is never silently reopened, closed or converted by an old screen,
   and a converted Lead is never changed.
7. **Given** an action on the Lead's page (Mark as Not a fit, Reopen, Delete)
   refused because someone else changed or deleted the Lead, **When** the refusal is shown,
   **Then** the message is shown at the top of the page and the page reloads to the current state
   (for a deleted Lead, the not-found page with a link to the Leads list); the message stays
   through the reload and goes away at the user's next action or page change.
   *(2026-12-24, developer: "Convert button" removed from this list. "Convert" on the Lead's
   page only opens the Convert page, and the Convert page shows the refusal, as in Edge Cases
   and FR-019.)*
8. **Given** an edit form or the Convert page whose save is refused because someone else changed
   the Lead's state, **When** the refusal is shown, **Then** the form keeps everything the user
   typed, shows the message and gives a link to the Lead's page (to the Leads list when the Lead
   was deleted), and does not reload by itself.

---

### User Story 4 - Delete Leads (Priority: P2)

A salesperson removes a Lead entered by mistake. A converted Lead is kept, because it shows where
a customer came from.

**Why this priority**: keeps the data clean, but not needed to start using Leads.

**Independent Test**: delete an open and a Not a fit Lead; check that a converted Lead offers no
Delete and refuses a delete request; on each of the four record pages, make a delete fail because
the record was already deleted (check the not-found page and its link) and for another reason
(check the message and the focus).

**Acceptance Scenarios**:

1. **Given** an open or Not a fit Lead's page, **When** the user chooses "Delete" and confirms
   "Delete <name>?", **Then** the Lead is removed for good, the user is taken to the Leads list,
   and it no longer appears anywhere; **When** they cancel, **Then** nothing is deleted.
2. **Given** a converted Lead, **When** a delete request is sent (for example from a page opened
   before the conversion), **Then** it is refused with "This Lead has been converted and can no
   longer be changed." and nothing is deleted.
3. **Given** a delete that fails on the page of a Lead, Account, Contact or Opportunity, **When**
   the record was already deleted by someone else, **Then** "The requested item was not found." is
   shown and the page reloads to the not-found page with a link back to the list (Leads, Accounts,
   Contacts) or the board (Opportunities), as the Opportunity's page does today; **When** it fails
   for any other reason (refused, lost connection or server error), **Then** the message is shown
   at the top of the page and the focus goes to the page heading. (Today the Account and Contact
   pages lose the focus.) This is part of this story, so it is also done when User Story 8 is cut.
4. **Given** a Lead deleted by someone else, **When** a user opens, edits, marks, reopens, converts
   or deletes it, **Then** they see "The requested item was not found." (on the Lead's page: the
   not-found page with a link to the Leads list, as in scenario 3 and User Story 3 scenario 7) and
   nothing is created or changed.

---

### User Story 5 - Duplicate warning when creating (Priority: P2)

Before a salesperson creates a second record for the same company or person, the app shows the
existing ones. They can open them, or still save if it is really a different company or person.

**Why this priority**: keeps the customer data clean, which matters more once Leads are converted
into Accounts and Contacts; but nothing breaks without it.

**Independent Test**: on each of the three create forms, enter a record that matches an existing
one (also with different upper/lower case, extra spaces and full-width letters), check the
warning, the links and "Save anyway"; check that a similar but different name gives no warning,
that editing gives no warning, and (with automated tests that hide records or refuse the create)
that hidden matches are handled as in FR-027 and a refused create reveals no matches.

**Acceptance Scenarios**:

1. **Given** an Account "Kobe Steel Works", **When** a user creates an Account named "  kobe  STEEL
   works " (or with full-width letters), **Then** nothing is saved yet: the form keeps everything
   typed, says "This Account may already exist:", lists "Kobe Steel Works" as a link with its city
   and owner, and offers "Save anyway"; **When** they choose "Save anyway", **Then** the new Account is saved.
2. **Given** a visible Contact with email "aiko@example.com", **When** a user creates a Contact
   with that email (any Account or none), **Then** the warning lists it; **Given** a Contact "Aiko
   Tanaka" in Account "Kobe Steel Works", **When** a user creates "Aiko Tanaka" in the same
   Account, **Then** the warning lists it; **When** they create "Aiko Tanaka" in another Account,
   or with no Account (and another email), **Then** no warning is shown. A listed Contact shows its
   Account only if the user may see that Account (otherwise no name, link or hint).
3. **Given** an open Lead with email "aiko@example.com", or an open Lead "Aiko Tanaka" from "Kobe
   Steel Works", **When** a user creates a Lead with that email, or with that full name and
   company, **Then** the warning lists it; Not a fit and converted Leads are not matched.
4. **Given** an Account "Kobe Steel", **When** a user creates "Kobe Steel Works", **Then** no
   warning is shown (similar names are not matched).
5. **Given** a create form with a field problem and a match, **When** the user saves, **Then** only
   the field problems are shown; the duplicate check is made after they are fixed.
6. **Given** an Account with the same name that the user may not see, **When** they create an
   Account, **Then** the form shows "An Account with this name already exists, but you do not have
   access to it. Ask your manager." with no owner, details or link, and "Save anyway" is offered;
   **Given** both visible matches and such a hidden Account, **Then** both are shown.
7. **Given** a Contact or an open Lead that matches but that the user may not see, **When** they
   create a Contact or Lead, **Then** nothing is said about it; if there is no other match, the
   record is saved at once.
8. **Given** an existing Account, Contact or Lead, **When** a user edits it so that it matches
   another record, **Then** no warning is shown and the edit is saved.
9. **Given** a user whom the central permission check refuses the right to create an Account,
   Contact or Lead, **When** they save a create form that would match an existing record, **Then**
   they get "You do not have permission to do this." and nothing about matches (no list, no
   hidden-Account sentence), because the duplicate check runs only after the permission check.

---

### User Story 6 - Owners and the central permission check (Priority: P1)

Every Lead belongs to an owner, with the same owner rules as 002. Every action on Leads, every
list, search and duplicate check, and every part of a conversion goes through the central
permission check from 001. Today it allows everything for active users; 005 only changes that
check.

**Why this priority**: required by the constitution (security by default, owner on every business
record), and it is what lets 005 restrict access without touching these screens.

**Independent Test**: check that created Leads get the creator as owner and converted records the
Lead's owner; check (with automated tests that make the central check refuse or hide records)
every list, page, action, the Convert page and the duplicate warning; check that a logged-out
visitor is refused.

**Acceptance Scenarios**:

1. **Given** a user who creates a Lead, **When** it is saved, **Then** its owner is that user,
   whatever the request asked for.
2. **Given** an open or Not a fit Lead, **When** a user who may edit it chooses another active
   user as owner and saves, **Then** the new owner is saved and shown; an inactive or unknown user
   is refused with "Choose an active user as owner."; editing other fields keeps the owner; an
   inactive current owner is shown as their full name followed by "(inactive)" in the choice.
   *Note (2026-12-28, developer, 005): the choice depends on the role, and the text becomes "Choose
   an owner from the list." (`specs/005-roles-access/spec.md` FR-020 to FR-024).*
3. **Given** an active logged-in user, **When** they read, create, edit, mark as Not a fit,
   reopen, convert, delete, list or search Leads, **Then** the central permission check is asked
   first, and in this feature it allows the action and shows all Leads.
   *Note (2026-12-28, developer, 005): ended by 005: the role decides
   (`specs/005-roles-access/spec.md` FR-002, FR-013).*
4. **Given** the central permission check refuses an action (as it will under 005), **When** a
   user tries it (Mark as Not a fit and Reopen count as edits), **Then** it is refused with "You do
   not have permission to do this." and nothing changes.
5. **Given** the check refuses the right to edit the Lead, or to create an Account, a Contact or an
   Opportunity that the conversion would create, **When** the user converts, **Then** the whole
   conversion is refused with "You do not have permission to do this." and nothing is created or
   changed.
6. **Given** the check hides some Leads, **When** the user opens the list, a group, a search or
   the duplicate warning, **Then** hidden Leads do not appear; **When** they open a hidden Lead
   directly, **Then** they get "The requested item was not found."
7. **Given** the check hides some Accounts and Contacts, **When** the user opens the Convert page,
   **Then** hidden ones are never offered as matches or in the lists (except the one neutral
   sentence about a hidden Account with the same name); **When** a request uses a hidden Account
   or Contact anyway, **Then** it is refused with "Choose an Account from the list." or "Choose a
   Contact from the list." and nothing is created.
8. **Given** a visitor who is not logged in, or a deactivated user, **When** they try any Leads
   page or action, **Then** they are refused exactly as in 001.

---

### User Story 7 - Sidebar entry and every screen size (Priority: P1)

Every logged-in user finds Leads in the sidebar, at the start of the sales cycle, and can use
every Leads page on a phone, a tablet and a PC.

**Why this priority**: without a menu entry nobody reaches Leads; Leads are often entered on a
phone right after meeting someone.

**Independent Test**: log in as an administrator and as a standard user and check the sidebar;
at 375, 768 and 1280 px open the Leads list, a Lead's page, the Lead form, the Convert page and the
duplicate warning, and use each with the keyboard alone.

**Acceptance Scenarios**:

1. **Given** a logged-in standard user, **When** they look at the sidebar, **Then** it shows
   "Home", "Leads", "Accounts", "Contacts", "Opportunities" and "My Password"; an administrator
   also sees "Users" (in its 003 place).
2. **Given** a user on any Leads page (list, page, form, Convert page), **When** they look at the
   sidebar, **Then** "Leads" is marked as the current section; "Leads" opens the Leads list.
3. **Given** a window 375, 768 or 1280 px wide, **When** the user opens any Leads page, **Then** it
   follows the rules of 003 FR-038: no sideways scrolling of the page as a whole, the list (and
   the match lists on the Convert page) as cards on a phone, forms and the Convert page in one
   column on a phone, text at least 14 px, form fields at least 16 px on a phone, in the company
   style (wine red; errors in burnt orange).
4. **Given** a keyboard-only user, **When** they create, edit, mark, reopen, convert or delete a
   Lead, or answer the duplicate warning, **Then** everything can be done with the keyboard alone,
   with the focus rules of the Opportunity's page in 003.

---

### User Story 8 - Five seconds to undo a delete (Priority: P3)

A salesperson who deletes the wrong record by mistake has five seconds to take it back, on the
pages of Accounts, Contacts, Opportunities and Leads.

**Why this priority**: lowest. It is built as its own last phase and is the first part of 004
to be cut if time gets short; everything else in 004 (including a normal delete for Leads) is
complete without it.

**Independent Test**: on each of the four record pages, delete and let the five seconds pass;
delete and choose "Undo"; delete and leave the page during the wait (another page, refresh,
closing the tab, logging out), each time checking whether the record still exists; use the
keyboard only; delete an Account whose page shows Opportunities, one whose Opportunities are
hidden, and one whose Opportunities section failed to load.

**Acceptance Scenarios**:

1. **Given** the page of an Account, Contact, Opportunity or (open or Not a fit) Lead, **When** the
   user chooses "Delete" and confirms "Delete <name>?", **Then** the page shows "Deleting <name>…
   Undo" for 5 seconds, the focus is on "Undo", the page's other action buttons are disabled, and
   nothing is sent yet; after 5 seconds the delete is sent and everything continues as without the
   undo.
   *Note (2026-12-24, 009): the question of an Account and of an Opportunity now ends with "Its
   Activities will be deleted too."; the wait and "Undo" do not change
   (`specs/009-activities/spec.md` FR-013). The questions of a Contact and a Lead stay as they are.*
2. **Given** the wait, **When** the user chooses "Undo", **Then** nothing is deleted, the line
   disappears, the buttons work again and the focus goes back to "Delete".
3. **Given** the wait, **When** the user opens another page, refreshes, closes the tab or logs out,
   **Then** nothing is deleted.
4. **Given** an Account whose page shows at least one Opportunity, **When** the user chooses
   "Delete", **Then** the refusal "This Account has Opportunities. Delete them or move them to
   another Account first." is shown at once, without a question and without a wait, and the focus
   goes to the page heading; **When** its Opportunities are hidden or its Opportunities section
   could not be loaded, **Then** the question and the wait come first and the refusal comes after
   the wait. "Delete" can be used only after both the Contacts and the Opportunities sections have
   loaded or failed to load. If the shown Opportunities are out of date (someone else added or
   removed one after the page opened), the user refreshes the page (accepted). The server rule of
   003 FR-015 does not change.
5. **Given** a Contact's page, **When** the user chooses "Delete", **Then** the question is
   "Delete <name>?" (it no longer ends with "This cannot be undone.").
6. **Given** a delete sent after the wait that fails, **When** the failure is shown, **Then** it
   follows User Story 4, scenario 3 (the not-found page when the record was deleted by someone else
   during the wait; otherwise the message at the top and the focus on the page heading).

---

### Edge Cases

- Text fields (names, company, job title, description, note) are trimmed of spaces at the start
  and end before saving; a field empty after trimming is stored as empty, and for last name,
  company (and the note with reason "Other") this is refused. Email and phone count as empty
  after trimming for the "email or phone" rule.
- A Lead with no first name is shown, sorted and searched by its last name only, as a Contact in
  002.
- Lengths: last name, first name and job title 100, company 255, email 254, phone 40, description
  4,000, note 1,000 ("<Field> must be at most N characters.", as in 002).
- Duplicate comparison ignores upper/lower case, spaces at the start and end, repeated spaces
  inside (counted as one) and full-width letters and digits (compared as half-width). "Kobe
  Steel" and "Kobe Steel Works" do not match; "Kobe Steel Works" and "ｋｏｂｅ steel  WORKS"
  do. The same comparison finds the Account and Contact matches on the Convert page.
- "Same full name" means the same first name and the same last name after this comparison; an
  empty first name matches only an empty first name.
- A Lead or Contact with no email is matched by name only (and a Contact without an Account and
  without an email is never matched).
- After the duplicate warning, if the user changes a compared field (Account name; Contact email,
  names or Account; Lead email, names or company), "Save anyway" goes away and the next save
  checks again. "Save anyway" saves what the form shows, with all field rules; it does not check
  for duplicates again.
- Two users create the same company at the same moment: both may be saved (no check is made at
  the save of "Save anyway", and two saves at the same moment are not compared). Accepted.
- The duplicate warning, the Convert page's matches and the hidden-Account sentence are worked
  out when the form is saved (or the Convert page opens; the Contact part again when the Account
  choice changes, FR-013); they are not otherwise updated live.
- Values used by Convert: the new Contact and the new Account's name are taken from the Lead as it
  is at the moment of converting (locked, fresh read), not as the Convert page showed it. The
  matches shown were worked out earlier (when the page opened, or the Contact part when the
  Account choice last changed). Accepted, with no version tracking: if someone edits the Lead's
  person or company fields while the Convert page is open, the new records use the newer values.
- Changes at the same moment, checked against the Lead at the save (FR-019): an edit form opened
  on an open Lead and saved when it is open is accepted, field by field as in 003 (the stage and
  the owner are sent only when the user changed them, so another user's change to them is kept);
  between open stages the later save wins. An edit form opened on a Not a fit Lead and saved when
  it is still Not a fit is accepted, last save wins.
- Delete is checked only for "converted or not", also when the delete is sent after the undo wait
  (User Story 8): an open Lead marked Not a fit by someone else (or the reverse) while the delete
  question is open or during the wait is still deleted. Accepted.
- Opening the edit form or the Convert page of a converted Lead (for example by its address)
  shows "This Lead has been converted and can no longer be changed." (edit form) or "This Lead
  has already been converted." (Convert page), with a link to the Lead's page, and no form.
  Opening the Convert page of a Not a fit Lead shows "Reopen this Lead before converting it."
  with a link to the Lead's page.
- An existing Account chosen on the Convert page that was deleted or became hidden in the
  meantime: "Choose an Account from the list."; likewise an existing Contact that was deleted,
  became hidden or no longer belongs to the chosen Account: "Choose a Contact from the list."
  Nothing is created.
- The Lead's description is copied to a new Opportunity; with the box not ticked it stays only on
  the Lead. The source is never copied.
- A conversion that uses an existing Account and an existing Contact and creates no Opportunity
  is allowed: it only marks the Lead as Converted and links the two records.
- An Account deleted after a conversion: its Opportunities block the delete as in 003; once
  deleted, the converted Lead shows "—" for it. A Contact created by a conversion and later moved
  to another Account still shows on the Lead as a link.
- Opening an address for a Lead that does not exist shows "The requested item was not found."
  inside the layout, with a link back to the Leads list.
- If the database cannot be reached, users see "Something went wrong, please try again." (as in
  001); a conversion then saves nothing.
- *(Added 2026-12-23, plan review.)* Two conversions or a conversion and a delete that block each
  other in the database (a deadlock or a lock wait timeout, rare): the conversion saves nothing and
  shows "Someone else changed these records at the same moment. Please try again." at the top of
  the Convert page, keeping everything chosen and typed; the user tries again. No automatic retry
  (FR-018).
- Undo (User Story 8): the 5 seconds start when the user confirms the question. Nothing about the
  wait is stored: a second tab or another user sees the record until the delete is sent. A record
  deleted by someone else during the wait gives "The requested item was not found." after the
  wait and the not-found page with a link back to the list or board (User Story 4, scenario 3).
- Undo on an Account's page: "Delete" waits until both the Contacts and the Opportunities sections
  have loaded or failed to load (FR-039). Opportunities added or removed by someone else after the
  page opened are seen only after a refresh. Accepted.

## Requirements *(mandatory)*

### Functional Requirements

**Leads**

- **FR-001**: Users MUST be able to create a Lead with a last name (required), first name, company
  (required), job title, email, phone, source and description. At least one of email and phone
  MUST be given, on create and on edit: "Enter an email or a phone number." A new Lead MUST start
  in stage New; the create form MUST NOT offer a stage choice.
- **FR-002**: The source, if given, MUST be one of Website, Referral, Exhibition, Phone call,
  Email, Other (in this order): "Choose a source from the list." A Lead has no address, website or
  industry.
- **FR-003**: Lead fields MUST follow the field rules of 002 (FR-022 there) for the same kinds of
  fields: lengths (Edge Cases), trimming, full-width to half-width in email and phone, the dash
  conversion in phone, the email format and the phone characters, with the same messages.
- **FR-004**: Users MUST be able to view a Lead's page with all its fields, its stage, its reason
  and note (Not a fit), its owner's full name, when it was created and last changed (JST), and
  for a converted Lead, who converted it, when (JST), and its three links (FR-015).
- **FR-005**: Users MUST be able to edit an open or Not a fit Lead's fields and owner. For an open
  Lead the edit form MUST offer New, Contacted and Qualified, also backwards; Converted and Not a
  fit MUST NOT be offered, and a request for them MUST be refused with "Choose an open stage."
  For a Not a fit Lead the form MUST show the stage as text and also allow the reason and note
  (rules of FR-008); a stage change by editing MUST be refused with "This Lead is already Not a
  fit. Reopen it to change its stage."
  *Note (2027-01-02, 012): the stage bar on the Lead's page also changes the open stage, with one click
  (`specs/012-stage-bar/spec.md` FR-007).*
- **FR-006**: The Leads list MUST offer the groups Open (New, Contacted, Qualified; chosen when the
  list opens; oldest first by created time), Not a fit (newest first by created time; also shows
  the reason), Converted (newest first by converted time) and All (newest first by created time).
  It MUST show at least name, company, stage, email, phone and owner, each row linking to the
  Lead's page. There MUST be no board for Leads.
- **FR-007**: The list MUST have a search by person name (first, last or "First Last") and by
  company, inside the chosen group, with the rules of 002 FR-013 (part of the text, ignoring
  upper/lower case and spaces at the start and end; the group's order is kept; an empty search
  shows the whole group; no matches gives a clear message with a way to clear the search).
  *Note (2026-12-30, 015): the search also finds "Last First", and both orders also with a full-width space between the
  names (佐藤　健); the company is searched as before; see `specs/015-japanese/spec.md` FR-014a.*

**Not a fit and reopening**

- **FR-008**: Users MUST be able to mark an open Lead as Not a fit with its own button on the
  Lead's page, by choosing a reason from No need, No budget, No reply, Wrong contact, Duplicate,
  Other (in this order, none chosen at first) and an optional note (up to 1,000 characters). A
  missing or unknown reason MUST be refused with "Choose a reason."; with "Other", an empty note
  MUST be refused with "Write a note to explain the reason."
- **FR-009**: Users MUST be able to reopen a Not a fit Lead by choosing New, Contacted or
  Qualified and confirming "Reopen this Lead in <stage>? Its reason and note will be cleared."
  Reopening MUST clear the reason and note. Cancelling MUST change nothing. No stage or another
  stage MUST be refused with "Choose an open stage."
  *Note (2027-01-02, 012): reopening can also start from an open stage of the stage bar; the same question then opens with
  this stage already chosen (`specs/012-stage-bar/spec.md` FR-009).*
- **FR-010**: Marking as Not a fit and reopening count as edits for the permission check.

**Convert**

- **FR-011**: Users MUST be able to convert a Lead in New, Contacted or Qualified from a Convert
  page opened from the Lead's page. A Not a fit Lead MUST be reopened first ("Reopen this Lead
  before converting it."). The stage Converted MUST be set only by converting.
- **FR-012**: Account part: the user MUST choose "Create new" (an Account named as the Lead's
  company, other fields empty) or "Use existing". Visible Accounts whose name matches the Lead's
  company (Edge Cases comparison) MUST be offered as matches; the user MUST also be able to choose
  any other Account they may see from a list. Each match MUST show the Account's name, city and
  owner. With at least one match nothing MUST be chosen in advance ("Choose an Account." when
  nothing is chosen); with none, "Create new" MUST be chosen in advance. When the user may see no
  Accounts, "Use existing" MUST NOT be offered and "Create new" MUST be chosen.
- **FR-013**: Contact part: the user MUST choose "Create new" (from the Lead's first name, last
  name, job title, email and phone, linked to the conversion's Account) or "Use existing", which
  offers all visible Contacts of the chosen existing Account, matches first. Contacts of that
  Account with the Lead's email or full name MUST be offered as matches, with the same rule for
  the advance choice as FR-012 ("Choose a Contact."). With a new Account, or an existing Account
  with no Contacts the user may see, there MUST be no Contact matches and no "Use existing", and
  "Create new" MUST be chosen. A visible Contact outside the chosen Account with the Lead's email
  MUST be shown in an information line with a link to it, without blocking the conversion. A
  Contact's Account MUST be shown (in a match or in the information line) only when the user may
  see that Account; otherwise no Account name, link or hint MUST be given. When the user changes
  the Account choice, the Contact matches and the information line MUST be worked out again and
  the Contact choice MUST start again by these rules; the Opportunity fields MUST keep what was
  typed. *(Added 2026-12-23, analyze review:)* when loading the Contact part fails (lost
  connection or server error), the Contact part MUST show the message and a "Try again" button;
  "Convert" MUST stay disabled until the Contact part has loaded, so that no match is missed; the
  Account choice and the Opportunity fields MUST keep what was chosen and typed; after "Try
  again" the focus MUST never be lost. *(2026-12-24, developer:)* while no Account is chosen (a
  match exists and nothing is chosen, or "Use existing" without an Account from the list), the
  Contact part MUST show "Choose an Account first." and MUST NOT load its Contacts, and
  "Convert" MUST stay usable: it then sends nothing and shows "Choose an Account." (nothing
  chosen) or "Choose an Account from the list." ("Use existing" without an Account) next to the
  Account choice, with the focus there. "Convert" MUST be disabled only while the Contact part
  is loading, after its loading failed, or while the conversion runs.
- **FR-014**: Opportunity part: a box "Create an Opportunity", ticked when the page opens. When it
  is ticked, the conversion MUST create an Opportunity on the conversion's Account in stage New,
  with a name (prefilled with the Lead's company, editable), an expected close date (typed,
  required) and an amount (optional), the Lead's description, and the field rules and messages of
  003 (FR-009, FR-011 there). When it is not ticked, no Opportunity MUST be created and its fields
  MUST NOT be checked.
- **FR-015**: A conversion MUST set the Lead's stage to Converted and record who converted it,
  when, and which Account, Contact and Opportunity it used or created. The source and the
  description MUST stay on the Lead. The Lead's other fields MUST NOT change.
- **FR-016**: A conversion MUST NOT change an existing Account or Contact in any way.
- **FR-017**: The new Account, Contact and Opportunity MUST be owned by the Lead's owner, even if
  another user converts; if the Lead's owner is inactive at that moment, by the user who converts.
  This is an exception to 002 FR-014 and 003 FR-028, only for Convert.
  *Note (2026-12-28, developer, 005): this stays. Accepted: the Lead's owner may see "Account not
  available" when the converting user chose an Account the owner may not see
  (`specs/005-roles-access/spec.md` FR-033). An owner who is a CEO is treated like an inactive one
  (FR-032).*
- **FR-018**: A conversion MUST be saved completely or not at all: if any part is refused or
  fails, no record MUST be created, the Lead MUST stay as it was, and the Convert page MUST show
  the reason and keep everything the user chose and typed. Of two conversions of the same Lead at
  the same moment, only one MUST succeed; the other MUST be refused with "This Lead has already
  been converted." The Convert page MUST NOT show the duplicate warning or "Save anyway"; a hidden
  Account with the Lead's company as name MUST only be mentioned with the sentence of FR-027, as
  information. *(Added 2026-12-23, plan review:)* when the database reports a deadlock or a lock
  wait timeout at any step of a conversion, including the final save, the conversion MUST save
  nothing and answer "Someone else changed these records at the same moment. Please try again.";
  the Convert page MUST show it at the top and keep everything chosen and typed; there MUST be no
  automatic retry. Every other failure keeps the message "Something went wrong, please try
  again."
- **FR-019**: Every change of an existing Lead (edit, Mark as Not a fit, Reopen, Convert, Delete)
  MUST be checked against the Lead as it is at the moment of saving (locked, fresh read, as in
  003), so that a screen showing an old state never changes a converted Lead and never silently
  reopens, closes or converts a Lead:
  - every action on a converted Lead MUST be refused: Convert with "This Lead has already been
    converted."; edit, Mark as Not a fit, Reopen and Delete with "This Lead has been converted and
    can no longer be changed.";
  - an edit form opened while the Lead was open MUST be refused when the Lead is Not a fit at the
    save, whether or not the stage was changed: "This Lead is already Not a fit. Reopen it to
    change its stage.";
  - an edit form opened while the Lead was Not a fit MUST be refused when the Lead is open at the
    save: "This Lead was reopened by someone else. Open it again to edit it.";
  - Mark as Not a fit on a Not a fit Lead MUST be refused with "This Lead is already Not a fit.";
    its reason and note MUST stay as they were;
  - Reopen on an open Lead MUST be refused with "This Lead is already open."; its stage MUST NOT
    change;
  - Convert on a Not a fit Lead MUST be refused with "Reopen this Lead before converting it.";
  - an action on a deleted Lead MUST be refused with "The requested item was not found.";
  - nothing MUST be saved after any of these refusals. For an edit form only the state when the
    form was opened and the state at the save are compared (as 003 FR-019).
  After such a refusal, the Lead's page MUST show the message at the top and reload to the current
  state (a deleted Lead: the not-found page with a link to the Leads list); the edit form and the
  Convert page MUST show the message, keep everything typed and give a link to the Lead's page (to
  the Leads list for a deleted Lead), and MUST NOT reload by themselves.
- **FR-020**: The Not a fit and Reopen questions MUST stay open and keep what was typed after a
  field error, a lost connection or a server error, and MUST close after "You do not have
  permission to do this.", "The requested item was not found." or a refusal of FR-019 (as 003
  FR-024). A message after a refused or failed action on the Lead's page MUST be shown at the top
  of the page, stay through a reload and go away at the user's next action there or when another
  page opens. While an action runs, the page's buttons and the question's buttons MUST be
  disabled.
- **FR-021**: A converted Lead MUST be kept and be read-only: no edit, owner change, reopen,
  convert or delete, and its page MUST NOT offer them. A conversion cannot be undone; the created
  records can be deleted by hand with the normal rules, and the Lead stays Converted.
  *Note (2026-12-28, developer, 005): a Sales Rep may not delete Accounts or Opportunities, so a
  Sales Manager or an Administrator does this (`specs/005-roles-access/spec.md` FR-002).*
- **FR-022**: On a converted Lead's page, each of the three links MUST be shown as the record's
  name with a link when the user may see it; as "Not available", without name or link, when it
  exists and the user may not see it; and as "—" when it was never created or was deleted later.
  A converted Lead MUST NOT block the deletion of an Account, Contact or Opportunity.
- **FR-023**: A conversion MUST need the right to edit the Lead and the right to create each kind
  of record it creates (Account, Contact, Opportunity). An existing Account or Contact MUST be
  usable only if the user may see it; otherwise "Choose an Account from the list." or "Choose a
  Contact from the list." A refusal of any right MUST refuse the whole conversion.
  *(Added 2026-12-23, analyze review:)* a user without the right to edit the Lead who opens its
  Convert page MUST see "You do not have permission to do this." with a link to the Lead's page,
  and no form. When the Convert page cannot be loaded (lost connection or server error), it MUST
  show the message with a link to the Lead's page, and no form.

**Delete**

- **FR-024**: Users MUST be able to delete an open or Not a fit Lead after the question "Delete
  <name>?"; the user then goes to the Leads list. Deletion is permanent. A converted Lead MUST NOT
  be deletable (FR-019, FR-021).
- **FR-025**: After a failed delete on the page of a Lead, an Account, a Contact or an Opportunity:
  when the record was already deleted by someone else, the page MUST show "The requested item was
  not found." and reload to the not-found page with a link back to the list (Leads, Accounts,
  Contacts) or the board (Opportunities), as the Opportunity's page does in 003; for every other
  failure (refused, lost connection, server error) the message MUST be shown at the top of the
  page and the focus MUST go to the page heading. This is part of User Story 4 and applies also
  when User Story 8 is cut.

**Duplicate warning**

- **FR-026**: When an Account, Contact or Lead is created (never on edit), after the central
  permission check allows the create and the field rules pass, the app MUST look for matches. A
  user refused the right to create MUST get "You do not have permission to do this." and nothing
  about matches (no list, no hidden-Account sentence). The matches are: an Account with the same name; a Contact with the same
  email, or with the same full name in the same Account (a Contact without an Account: email
  only); an open Lead with the same email, or with the same full name and company. The comparison
  MUST ignore upper/lower case, extra spaces and full-width letters (Edge Cases); similar names
  MUST NOT be matched.
- **FR-027**: When there is a match, nothing MUST be saved yet: the form MUST keep everything typed,
  say "This <Account / Contact / Lead> may already exist:", list the matches the user may see as
  links (an Account with its name, city and owner; a Contact with its name, email and its Account,
  the Account only when the user may see it, otherwise no Account name, link or hint; a Lead with
  its name, company and email), and offer "Save anyway" and Cancel. A hidden Account with the same name MUST be mentioned
  only with "An Account with this name already exists, but you do not have access to it. Ask your
  manager.", with no owner, details or link; "Save anyway" stays possible. Hidden Contacts and
  hidden Leads MUST NOT be mentioned in any way. Visible matches and the hidden-Account sentence
  MUST be shown together when both apply.
- **FR-028**: The check for a hidden Account with the same name MUST be one small yes / no
  question answered inside the central permission check (constitution III) and nowhere else. It
  is the **one written exception** to "never reveal hidden records" (REVIEW.md "Hidden records";
  002 FR-016). It MUST reveal only "yes" or "no", never a count, owner, id or detail, and it MUST
  be used only by the Account create form (FR-027) and the Convert page (FR-018).

**Owner and permissions**

- **FR-029**: Every Lead MUST have an owner, with the rules of 002 FR-014: the creator on create,
  ignoring any owner sent; a user who may edit the Lead (open or Not a fit) may change it to any
  active user; an inactive or unknown user MUST be refused with "Choose an active user as owner.";
  an inactive current owner MUST be shown as their full name followed by "(inactive)".
  *Note (2026-12-28, developer, 005): "any active user" ends: the role decides who may be chosen,
  and the refusal text changes (`specs/005-roles-access/spec.md` FR-020 to FR-024).*
- **FR-030**: Every read, create, edit, Mark as Not a fit, Reopen, Convert and delete of a Lead,
  every list, group, search and duplicate check, and every record used or created by a conversion
  MUST go through the central permission check from 001 before anything is shown or changed. A
  refusal MUST return "You do not have permission to do this." and change nothing. Hidden Leads
  MUST NOT appear anywhere; a hidden Lead opened directly MUST be answered with "The requested
  item was not found."
- **FR-031**: In this feature the central permission check MUST keep its 001 behaviour: allow
  everything for active logged-in users and refuse everyone else. No permission rule for Leads
  may live outside it.
  *Note (2026-12-28, developer, 005): ended by 005: the role decides
  (`specs/005-roles-access/spec.md` FR-002, FR-013).*
- **FR-032**: Every Leads page and request MUST require a logged-in active user, with the
  refusals of 001.
- **FR-033**: Automated tests MUST cover refused and hidden records for every Leads action, list
  and search, for each part of Convert (Lead, Account, Contact, Opportunity; new and existing),
  and for the duplicate warning on all three create forms (hidden Account, hidden Contact, hidden
  Lead, visible and hidden together, a visible Contact whose Account is hidden, and a refused
  create that reveals no matches).

**Layout, wording**

- **FR-034**: The sidebar MUST show "Leads" to every logged-in user, between "Home" and
  "Accounts", opening the Leads list, and MUST mark it as the current section on every Leads page.
- **FR-035**: Every Leads page MUST work at 375, 768 and 1280 px with the rules of 003 FR-038, in
  the company style (001 research.md §16). Focus and message rules on the Lead's page MUST be
  those of the Opportunity's page in 003; everything MUST be usable with the keyboard alone.
- **FR-036**: All errors MUST use the standard error format from 001, with field problems next to
  their fields and no technical details. All names, wording and look MUST be the app's own; no
  Salesforce names, logos or design.

**Five-second undo (User Story 8; its own last build phase, cut first)**

- **FR-037**: On the pages of Accounts, Contacts, Opportunities and Leads, after the delete
  question is confirmed, the page MUST show "Deleting <name>… Undo" for 5 seconds and only then
  send the delete. "Undo" MUST stop it, and nothing is deleted. Leaving the page during the wait
  (another page, refresh, closing the tab, logging out) MUST mean nothing is deleted. There is no
  recycle bin and nothing about the wait is stored. *(2026-12-24, developer, T076, security
  review S2:)* a login that changed during the wait (logging out, or another login in a second
  tab) MUST also mean nothing is deleted.
- **FR-038**: During the wait the focus MUST be on "Undo" and the page's other action buttons MUST
  be disabled; after "Undo" the focus MUST go back to "Delete".
- **FR-039**: On an Account's page that shows at least one Opportunity, "Delete" MUST give the
  refusal of 003 FR-015 at once, without a question and without a wait. When the Opportunities
  are hidden or the section could not be loaded, the refusal MUST come after the wait. On an
  Account's page, "Delete" MUST be usable only after both the Contacts and the Opportunities
  sections have loaded or failed to load, so the immediate refusal is never missed; if the shown
  Opportunities are out of date, the user refreshes the page (accepted). The server rule of 003
  FR-015 MUST NOT change.
- **FR-040**: The Contact's delete question MUST become "Delete <name>?".
- **FR-041**: The first task of the undo phase MUST be to write dated notes in the earlier specs
  (not before, because they would be untrue if the undo is cut): 002 User Story 5, FR-004, FR-009
  and the "no recycle bin or undo" assumption; 003 User Story 4 and FR-004; for FR-039 also 003
  User Story 4 scenario 3 and FR-015.

### Key Entities

- **Lead**: one person and their company before they are a customer. Last name (required), first
  name, company (required), job title, email and phone (at least one), source (fixed list or
  empty), description, stage (fixed list), Not a fit reason and note (only while Not a fit; note
  required for "Other"), owner (a user), when created and last changed; once converted, who
  converted it, when, and its links to an Account, a Contact and an Opportunity (each may be
  empty). Has no linked Contacts.
- **Lead stage**: fixed list New, Contacted, Qualified (open), Converted, Not a fit. Not stored or
  edited by users.
- **Not a fit reason**: fixed list No need, No budget, No reply, Wrong contact, Duplicate, Other.
- **Lead source**: fixed list Website, Referral, Exhibition, Phone call, Email, Other.
- **Account, Contact** (from 002) and **Opportunity** (from 003): may be created by a conversion;
  are never changed by one; never blocked from deletion by a converted Lead.
- **User** (from 001): owner of every Lead; the converting user is recorded on a converted Lead.
- **Permission check** (from 001): the one decision point for Leads, including the single yes /
  no question "does an Account with this name exist that this user may not see?" (FR-028).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create a Lead with name, company and email in under 1 minute, also on a
  phone.
- **SC-002**: A user can convert a Qualified Lead into a new Account, Contact and Opportunity in
  under 2 minutes, from the Lead's page to the converted Lead's page.
- **SC-003**: With 1,000 Leads, 500 Accounts and 1,000 Contacts, each list group and a search show
  their rows in under 2 seconds, and the Convert page shows its matches in under 2 seconds.
- **SC-004**: In 100% of tested conversions where one part fails (each part in turn), no record is
  created and the Lead is unchanged; of two conversions of the same Lead at the same moment,
  exactly one succeeds.
- **SC-005**: In 100% of tested cases where a page or form shows an old state (the Lead was
  marked, reopened, converted or deleted by someone else), the action is refused with the message
  of FR-019, nothing is saved, and a converted Lead is never changed.
- **SC-006**: 100% of Leads pages and actions are refused to visitors who are not logged in.
- **SC-007**: 100% of Leads actions, lists, searches, Convert parts and duplicate checks consult
  the central permission check: with refused and hidden records in automated tests, every action
  is refused, every list leaves hidden records out, and no answer reveals a hidden record except
  the one sentence of FR-027.
- **SC-008**: In 100% of tested create cases, a match by the rules of FR-026 shows the warning and
  saves nothing until "Save anyway"; similar names, edits, Not a fit and converted Leads never
  give a warning.
- **SC-009**: All tests from 001, 002 and 003 still pass (with the sidebar checks updated for
  "Leads", the 002 create checks updated for the duplicate warning, and, only with User Story 8,
  the delete checks updated for the wait and the Contact question).
  *(Note 2026-12-23, analyze: the automated 001–003 tests that change are only the endpoint
  lists of research.md §14 (`test_access_rules.py`, `test_record_permissions.py`). The sidebar
  and the undo have no automated tests (they are checked by hand), and an existing 002 create
  test changes only if T061 finds that it now matches.)*
- **SC-010**: At 375, 768 and 1280 px, 100% of Leads pages (list, page, form, Convert page,
  duplicate warning) can be used without the page scrolling sideways, checked by hand.
- **SC-011**: A first-time user, given only their login details, can create a Lead, convert it,
  and find the new Account, Contact and Opportunity from the converted Lead's page, without help.
- **SC-012** *(User Story 8)*: In 100% of manual checks on the four record pages, "Undo" or
  leaving the page during the wait deletes nothing, and the record is deleted only after 5
  seconds.

## Assumptions

- Action names on the Lead's page: "Edit", "Mark as Not a fit", "Convert", "Delete" (open Lead);
  "Edit", "Reopen", "Delete" (Not a fit Lead); none (converted Lead). "Reopen" is the "open
  again" of the description, named as in 003.
- The create form has no stage choice, because a new Lead always starts in New.
- Field lengths follow 002: last name, first name, job title 100; company 255 (as an Account name,
  so a new Account from it always fits); email 254; phone 40; description 4,000 (as an
  Opportunity's, so it always fits); note 1,000 (as the lost note in 003).
- "Enter an email or a phone number." is shown next to both the email and the phone field.
- "Newest first" means by created time for Not a fit and All, and by converted time for
  Converted; ties by name, then creation order. "Oldest first" for Open is by created time.
- The list's columns are name, company, stage, email, phone and owner; Not a fit adds the reason;
  Converted adds the converted date. Source is shown on the Lead's page only.
- "Use existing" Contact offers all the visible Contacts of the chosen existing Account (matches
  first), and only those, because a conversion never changes a Contact's Account (FR-016).
- The Opportunity created by Convert has no stage choice (always New), and its currency is JPY.
- The new Account gets only its name; all its other fields stay empty.
- The duplicate warning's heading is "This Account may already exist:" (Contact / Lead
  likewise); matches are listed as links: Accounts with their name, city and owner; Contacts with
  their name, email and Account (only an Account the user may see); Leads with their name, company
  and email (FR-027).
- The Convert page shows all its choices even when the user lacks a create right; the refusal
  comes on converting. Hiding buttons the user may not use is part of 005.
  *Note (2026-12-28, developer, 005): no role may edit a Lead but not create the new records, so
  this case no longer exists (`specs/005-roles-access/spec.md` FR-002). Buttons are hidden
  (FR-026).*
- A successful conversion needs no extra success message: the Lead's page shows the Converted
  stage, who and when, and the links.
- The undo is frontend only (PROJECT_CONTEXT.md, section 4): nothing is stored about the wait,
  and the server's delete rules are unchanged.
- Only English wording is needed; the app is used in a web browser on a phone, a tablet or a PC.
  *Note (2026-12-30, 015): English and Japanese since 015; see `specs/015-japanese/spec.md`.*
- Out of scope: a board for Leads, Leads in My Day (009), import, merging duplicates, matching
  similar names, undoing a conversion, lead scoring, assigning Leads automatically, roles (005),
  a duplicate warning on edit or on Opportunities, changing an existing record during Convert,
  and any Salesforce names or design.
- Changes to earlier features, with dated notes written now in the 002 and 003 specs: the
  duplicate warning on the 002 create forms; the owner of records created by Convert (002 and 003);
  the one hidden-Account exception (002 FR-016); "Leads" in the sidebar (002 FR-020); the Convert
  page as a second way to create Opportunities (003 FR-001). The undo notes (FR-041) are written
  only at the start of the undo phase. *(Added 2026-12-23, analyze:)* "Leads" in the sidebar also
  changes 003 User Story 8 scenarios 1 and 2 and 003 quickstart M1 (today's sidebar check); their
  dated notes are written with the sidebar entry in build phase 2 (tasks.md T028).
  *(2026-12-24, developer:)* the 003 sidebar list is in User Story **7** scenarios 1 and 2, not
  8; the notes are written there.
- Dependencies: 001 Foundation (login, users, layout, central permission check, error format),
  002 Accounts and Contacts (field rules, owner rules, Account and Contact create forms), 003
  Opportunities (Opportunity field rules, locked fresh read, page focus and message rules, phone
  and tablet rules), and the company style of the 001 review fixes.
