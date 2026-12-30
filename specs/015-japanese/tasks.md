---

description: "Task list for 015 Japanese Switch"
---

# Tasks: Japanese Switch

**Input**: `specs/015-japanese/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[contracts/api.md](./contracts/api.md), [contracts/texts.md](./contracts/texts.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they test.

**Organization**: the 8 build phases of plan.md in the same order, then the final phase. "§" = a section of research.md. B1 to B9 =
checks of quickstart.md section 4. EC = Edge Cases of the spec.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** =
done by the developer, not by the chat. Phases 7, 8 and the final phase have story labels only where a story is proved.

**Line numbers** are those of commit `f63d40b`. They move when a file is changed: search for the text, not for the number.

## Rules

**Chats and stops**

- **One phase = one VS Code chat.** At the start: read `PROJECT_CONTEXT.md`, `CLAUDE.md`, `.specify/memory/constitution.md`,
  `REVIEW.md`, "Rules" and the present phase of this file, contracts/texts.md, and the sections of the 015 documents that the
  tasks name. Check `git branch --show-current` = `015-japanese`. Never read `backend/.env`.
- At every stop: run its commands (PowerShell 5.1, one per line), report, then stop. The short browser look of the developer comes
  before the commit.
- **No commit, push or merge without the developer.**
- **The full suite** runs only at stop 6 and in the final phase. If a fix changes `backend/app` at another time, it runs at that stop.
- **No old test changes. No new package.** If one of them is needed: stop and tell the developer the reason.

**A page is opened once.** The task of a page does all of this together:

1. Every text through `t`. Every English text that goes into a constant, the state or the login storage gets `mark`, also the
   S-texts (contracts/texts.md, rule 8). The Japanese goes into `frontend/src/i18n/ja.json`, with the word table of the spec.
2. Fixed lists through `tw`, with the group names of contracts/texts.md. The words go into `lists`; the same task takes them out of
   "not yet" in `backend/tests/test_texts.py`.
3. **Messages**: every place that shows a message gets `tm`. The state keeps English.
4. The file leaves "not yet" in `frontend/scripts/texts.mjs`, and `npm run texts:check` passes.

**Never**

- `t`, `tm` or `tw` for something a user typed. No `key` with the language, and no `useEffect` of today gets the language (§4).
- A changed stored value: `value={...}`, `key={...}`, comparisons such as `stage === 'Lost'`, `data-drop-stage`,
  `data-stage-heading` and the ids of the board stay English (FR-016).
- A different English text. A sentence in **"Built from pieces"** becomes one entry with exactly the English shown there (SC-005).

**Texts that are also messages of the server** (S-texts). They get `mark` where they are written and `tm` where they are shown, stand
only in `server`, and get their Japanese in phase 5. Only `api.js:13` has no `mark` (015 does not change `api.js`):
`api.js:13`, `NoPermission.jsx:10`, `RecordNotFound.jsx:7`, `ActivityForm.jsx:30`, `AccountDetailPage.jsx:55`,
`LeadFormPage.jsx:63-67`, `LeadConvertPage.jsx:67, 68, 70, 71, 72`, `OpportunityFormPage.jsx:52`, `OpportunityBoardPage.jsx:298`.

**"The check cannot see"** = places where only the reader knows what the value is (§7, Limits). They are listed in the task of their
page; each one is ticked off by eye.

---

## Phase 1: Base (US1, start of US4 and US5)

**Goal**: the switch works on the login page and in the header, and loses nothing. Both checks exist.

**Independent test**: User Story 1, "Independent Test".

- [x] T001 [US5] New `frontend/scripts/texts.mjs` and `frontend/package.json` (`texts:check`, `texts:prove`, `texts:list`, `prebuild`; no package): the check of §7 with `parseSync` of Vite, the exceptions with reasons (class names, paths, stored values, the prop `backLabel`; `api.js:13`), the list "not yet" of files and the S-texts, and `texts:list` (FR-019, FR-020, FR-021, US5-1, US5-2, §7)
  - Every English text in a constant, the state or the login storage needs `mark`, also the S-texts; `mark` accepts an entry in `texts` or in `server` (or an open S-text). `api.js:13` is the only exception, with its reason
  - It fails when a marked constant is shown without `t` or `tm`, also when it is imported from another file
  - It fails when a file that is not in "not yet" any more imports `formatDate`, `formatDateTime` or `contactFullName` directly; `language.jsx` is the only exception
- [x] T002 [US5] `texts:prove` in `frontend/scripts/texts.mjs`, before the functions exist: small samples with a forgotten text of each kind, also a marked constant shown without `t` or `tm` (in its own file and imported) and a finished file that imports `formatDate`, `formatDateTime` or `contactFullName` directly; each entry taken away once is named; a file in "not yet" without an open text fails. For `translate.js`: 15, another number, "1,000"; a label in the length message; a name "Won", "{count}", "$&"; a missing entry gives English; the first language (`ja`, `ja-JP`, `en` first and `ja` second, remembered `en` with a Japanese browser, unknown value, storage that throws) (FR-004, FR-011, FR-012, FR-018, SC-002, US1-6, US1-8, US2-5, US3-4, US5-2, US5-3, EC "cannot remember the language")
- [x] T003 [P] [US5] New `backend/tests/test_texts.py`, first part: collect the messages with `ast`; the fixed lists and `rights_overview()` against `lists` in both directions; the field labels against `labels`; the list "not yet" with its four parts (messages, fixed lists, field labels, the words of "Who can do what"); each entry taken away in memory is named (FR-010, FR-019, SC-002, US5-1, US5-2, §7)
- [x] T004 [US5] New `frontend/src/i18n/ja.json` with its six empty sections (§1). Run `texts:prove` and `test_texts.py` **once now** and write in "Results" which were red and why
- [x] T005 [US1] New `frontend/src/i18n/translate.js`, without React: `t`, `tm`, `tw`, `mark`, the first language (§1, §3, §5). `t` without values leaves `{name}` in the text. `tm` looks in `texts` and in `server` (FR-004, FR-011 to FR-013, FR-018)
- [x] T006 [US1] New `frontend/src/i18n/language.jsx` (provider, `useLanguage()`) and `frontend/src/main.jsx`: the choice in `tecnos_crm_language`, written only by a click, in `try / catch`; its own "storage" listener for the other tabs; `lang` of the page before the first text and at every switch (FR-003, FR-005, FR-006, US1-3, US1-7, §4, §5)
- [x] T007 [US1] New `frontend/src/components/LanguageSwitch.jsx` and `frontend/src/styles.css`: two buttons with `aria-pressed` and their own `lang`, a named group, chosen = filled and underlined, 40 px high; `word-break: keep-all` for `:lang(ja)` (FR-001, FR-002, US1-4, §6, §10)
- [x] T008 [US1] `frontend/src/components/Header.jsx`, `Sidebar.jsx`, `Layout.jsx`, `frontend/src/nav.js`, `frontend/src/styles.css`: the switch in the header from 768 px, in the phone menu below the name at 375 px, exactly one shown; the menu stays open after a switch and its first focus stays "Home"; all texts of the frame (FR-001, FR-002, FR-008, US1-2, US1-5, SC-004, §6)
  - The check cannot see: `Sidebar.jsx:32` `entry.label` → `t`; `Header.jsx:34, 35` `menuLabel` (translated in `Layout.jsx:116`). Typed: `Header.jsx:48`, `Sidebar.jsx:24`
- [x] T009 [US1] `frontend/src/components/FieldError.jsx` (`tm`; from now on right for every form) and `frontend/src/pages/LoginPage.jsx` with the switch on the card. Messages: 53, 54 and the fields 69, 82. `api.js` and `auth.jsx` do not change (FR-001, FR-007, FR-009, US1-1, US3-3, US4-5, §2)
- [x] T010 [US4] **Early proof, by reading**: in the changed files no `key` and no old `useEffect` has the language, nothing writes the choice except the click, and no request starts with a switch; the result in "Results" (FR-006, SC-003, §4)
- [x] T011 [US1] **Stop 1**:

  ```powershell
  cd backend
  uv run pytest tests/test_texts.py
  cd ..\frontend
  npm run texts:check
  npm run texts:prove
  npm run build
  ```

  Expected: all pass; the pages of phases 2 to 4 are in "not yet"; in `test_texts.py` all four parts may still be open: messages, fixed lists, field labels, the words of "Who can do what"; `git status` shows no changed old test
- [x] T012 [US4] **(developer)** Short look, before the commit *(done 2026-12-30: all five points work)*. **Points 1 and 2 must work before phase 2 starts**:
  1. Login page: type an email and a password, choose 日本語 → Japanese at once, both fields are still filled (US1-1, US4-5).
  2. Two tabs with the login page, text typed in the first; switch in the second → the first follows at once and keeps the text (US4-6).
  3. Log in → the menu is Japanese; load the page again and log out → still Japanese (US1-3).
  4. Tab to the switch, Enter, then Space on the other one → it changes and the focus stays (US1-4).
  5. 375 px: the header is one row; menu, then switch (US1-5).

---

## Phase 2: Pages A (US2): Home, Users, My Password, "Who can do what", shared parts, dates

**Goal**: these pages are Japanese; roles, user statuses and the words of the rights come from the lists.

**Independent test**: User Story 2 as Aiko on the pages of this phase.

- [x] T013 [US2] `texts:prove` in `frontend/scripts/texts.mjs`, red first: dates and times in both languages (2026/12/25, 2026/12/22 10:00 JST, 00:05 after midnight, empty value; English "25 Dec 2026" and "22 Dec 2026, 10:00 JST" as today), amounts ¥1,200,000. Red ones into "Results" (US2-7, FR-015)
- [x] T014 [US2] `frontend/src/dates.js` with the language as an optional value (without it English, so pages that are not opened yet stay as they are; `todayInJapan` does not change), and `formatDate`, `formatDateTime` in `frontend/src/i18n/language.jsx` (US2-7, §10)
- [x] T015 [US2] Shared parts: `frontend/src/components/NoPermission.jsx`, `RecordNotFound.jsx`, `RequireLogin.jsx`, `SearchBox.jsx`, `NewTabLink.jsx`. Messages: `RequireLogin.jsx:32`; S-texts `NoPermission.jsx:15`, `RecordNotFound.jsx:12` (FR-008, FR-009, US2-1, US3-2)
  - Built from pieces: `NoPermission.jsx:17`, `RecordNotFound.jsx:14` "← Back to " + `backLabel`. One table of whole, marked sentences in `NoPermission.jsx`, found by `backLabel`, also used by `RecordNotFound.jsx`, so the calling pages do not change: "← Back to Home", "← Back to Accounts", "← Back to Contacts", "← Back to Leads", "← Back to Opportunities", "← Back to the Account", "← Back to the Contact", "← Back to the Lead", "← Back to the Opportunity"
  - The check cannot see: `SearchBox.jsx:30, 35` `label` (the calling page translates it in its own phase)
- [x] T016 [US2] `frontend/src/components/OwnerSelect.jsx`. Messages: 72 (through `FieldError`) (FR-008, FR-009, FR-012)
  - Built from pieces: 40 → "{name} (inactive)"
  - The check cannot see: 46 `currentLabel`, 68 `o.label` are typed names: never `t`
- [x] T017 [US2] `frontend/src/pages/HomePage.jsx`, `frontend/src/pages/NotFoundPage.jsx`, `frontend/src/pages/MyPasswordPage.jsx`. Messages: `MyPasswordPage.jsx:71, 72` and `FieldError` 29 (FR-008, FR-009, US2-1, US3-1)
  - Built from pieces: `HomePage.jsx:10` → "Welcome, {name}"
  - The check cannot see: `MyPasswordPage.jsx:20` `label` (translated by the caller, 76 to 81)
- [x] T018 [US2] `frontend/src/pages/UsersPage.jsx`, `frontend/src/userLabels.js` ("Active", "Inactive" marked). Messages: 50 (FR-008 to FR-010, US2-1, US2-2)
  - The check cannot see: 80 `u.role` → `tw` (`roles`); 88 `statusLabel(...)` → `t`. Typed: 74, 77, 83
- [x] T019 [US2] `frontend/src/pages/UserFormPage.jsx`. Messages: 134, 214, 404, 405 and `FieldError` 61, 96, 120. The two sentences for the login page (335, 380) stay English in the storage, with `mark` (FR-007 to FR-010, US2-2, US3-3, §2)
  - Built from pieces: 350 → "Deactivate {name}? They will be logged out and cannot log in until reactivated."; 383 → "Password set. {name} has been logged out and must log in with the new password.", **kept in the state as text and values**; 464 → "This user is {status}.", divided at `{status}`, so the bold status stays
  - The check cannot see: 92 `option.name`, 398 and 419 `target.role` → `tw` (`roles`); 400, 464 `statusLabel` → `t`; 52 `label`. Typed: 111, 396
- [x] T020 [US2] `frontend/src/pages/AccessOverviewPage.jsx`, `frontend/src/styles.css` (table heads and badges on one line in Japanese, the row names may wrap). Messages: 37 (FR-010, US2-4, §10)
  - Built from pieces: 72 → "{record}: {action}", the words from `rights_records` and `rights_actions`; 137 → "{name} (inactive)"
  - The check cannot see: 63 `role`, 75 `roles[index]` (`data-label`) → `tw` (`roles`); 76 `value` → `tw` (`rights_values`); 121 `title` (109 to 111)
- [x] T021 [US2] **Stop 2** (`test_texts.py` too, because this phase changes its "not yet" list; *2026-12-29, developer*):

  ```powershell
  cd backend
  uv run pytest tests/test_texts.py
  cd ..\frontend
  npm run texts:check
  npm run texts:prove
  npm run build
  ```

  Expected: all pass; "not yet" has only the files of phases 3 and 4. In `test_texts.py` may still be open: messages, field labels, and the fixed lists without `roles`; the words of "Who can do what" are done
- [x] T022 [US2] **(developer)** Short look, before the commit, in Japanese as Aiko *(done 2026-12-30: all five points work)*:
  1. Home and Users: all Japanese, roles and statuses too (US2-1, US2-2).
  2. "Who can do what" at 768 px: no role broken in the middle (US2-4).
  3. Edit a user: type a new name, switch → the typed name and the chosen role stay (US4-1).
  4. My Password with two different new passwords → the message is Japanese; switch → it changes too (FR-007).
  5. Users in English → as before (US2-9).

---

## Phase 3: Pages B (US2): Accounts, Contacts, Leads, Convert

**Goal**: these pages are Japanese, and the names of Contacts and Leads are in the right order.

**Independent test**: User Story 2 on the pages of this phase, with 健 / 佐藤 and a name without a first name.

- [x] T023 [US2] `texts:prove` in `frontend/scripts/texts.mjs`, red first: `personName` gives 佐藤 健 in Japanese and 健 佐藤 in English; without a first name only 鈴木, without a space; the sentences "Delete {name}?" and "Deleting {name}…" with it. Red ones into "Results" (FR-014, US2-10, US2-11, US3-5)
- [x] T024 [US2] `frontend/src/contactName.js` (the language as an optional value) and `personName` in `frontend/src/i18n/language.jsx` (FR-014, US2-10, US2-11)
- [x] T025 [US2] `frontend/src/components/ActionDialog.jsx`, `frontend/src/components/UndoBar.jsx`. Messages: `ActionDialog.jsx:142, 147` (FR-007, FR-009, US3-2, US4-3)
  - Built from pieces: `UndoBar.jsx:15` → "Deleting {name}…"
  - The check cannot see: `ActionDialog.jsx:139` `title`, 154 `confirmLabel` (translated by the calling dialog)
- [x] T026 [US2] `frontend/src/components/DuplicateWarning.jsx`. Messages: 123 (FR-009, FR-012, FR-014, US2-10)
  - Built from pieces: 89 → "City: {city}"; 90 → "Owner: {name}"; 102 → "Account:" before the link
  - The check cannot see: 133 `HIDDEN_ACCOUNT_SENTENCE` → `t` (`mark` in 22; the check names it as a marked constant)
  - Names: 97, 111 → `personName`. Typed: 88, 103, 112. The constant 22 is also used by `LeadConvertPage.jsx:458`
- [x] T027 [US2] `frontend/src/components/NotAFitDialog.jsx`, `frontend/src/components/LeadReopenDialog.jsx`: the lists `lead_stages` and `not_a_fit_reasons`. Messages: `listError` and `FieldError` 68, 75 and 65 (FR-010, US2-2, US4-3)
  - Built from pieces: `LeadReopenDialog.jsx:68` → "Reopen this Lead in {stage}? Its reason and note will be cleared.", with `tw` for the stage
  - The check cannot see: `NotAFitDialog.jsx:64` `r`; `LeadReopenDialog.jsx:61` `name` → `tw`
- [x] T028 [US2] `frontend/src/pages/AccountsPage.jsx`, `frontend/src/pages/AccountFormPage.jsx`: the list `industries`. Messages: `AccountsPage.jsx:52`; `AccountFormPage.jsx:129, 190` and `FieldError` 208, 221, 261 (FR-008 to FR-010, US2-1 to US2-3, US3-1)
  - Built from pieces: `AccountFormPage.jsx:187` → "← Back to the Account", "← Back to Accounts"; 189 → "Edit {name}"
  - The check cannot see: `AccountsPage.jsx:90` `a.industry`, `AccountFormPage.jsx:204` `name` → `tw`; 212 `f.label`, `f.hint` → `t`. Typed: `AccountsPage.jsx:87, 93, 96, 99`
- [x] T029 [US2] `frontend/src/pages/AccountDetailPage.jsx`: also the group `opportunity_stages` in `lists`, because the page shows them. Messages: 186, 205, 383, 478; the S-text 55 (FR-008 to FR-012, US2-1, US2-2, US2-5, US3-2, US3-5)
  - Built from pieces, 71 to 79, four whole sentences: "Delete {name}? Its Activities will be deleted too."; "Delete {name}? Its Contacts will be kept without an Account. Its Activities will be deleted too."; "Delete {name}? 1 Contact will be kept without an Account. Its Activities will be deleted too."; "Delete {name}? {count} Contacts will be kept without an Account. Its Activities will be deleted too."
  - The check cannot see: 259 `account.industry`, 508 `o.stage` → `tw`; 533 `label`; 335 `children`. Names: 409 → `personName`. Dates: 282, 283, 514
- [x] T030 [US2] `frontend/src/pages/ContactsPage.jsx`, `frontend/src/pages/ContactFormPage.jsx`. Messages: `ContactsPage.jsx:55`; `ContactFormPage.jsx:177, 252` and `FieldError` 275, 314. The order of the fields stays (FR-008, FR-009, FR-014, US2-1, US2-10, US2-12, US3-1)
  - Built from pieces: `ContactFormPage.jsx:249` → "← Back to the Account", "← Back to the Contact", "← Back to Contacts"; 251 → "Edit {name}"
  - The check cannot see: `ContactFormPage.jsx:257` `f.label` → `t`. Names: `ContactsPage.jsx:91`, `ContactFormPage.jsx:251` → `personName`. Typed: `ContactFormPage.jsx:271`, `ContactsPage.jsx:94, 98, 107`
- [x] T031 [US2] `frontend/src/pages/ContactDetailPage.jsx`. Messages: 138, 157. The name of the "Deleting" bar comes from `personName(contact)` when it is shown, not from the hook (FR-014, US2-10, US3-5, US4-4, §4)
  - Built from pieces: 93 → "Delete {name}?"
  - The check cannot see: 136, 150 `back.label` → `t` (47, 48); 238 `label`. Names: 92, 165. Dates: 227, 228
- [x] T032 [US2] `frontend/src/pages/LeadsPage.jsx`, `frontend/src/pages/LeadFormPage.jsx`: the list `lead_sources`. Messages: `LeadsPage.jsx:94`; `LeadFormPage.jsx:186, 309` and `FieldError` 296, 339, 353, 377, 384, 394; the S-texts 63 to 67 with `tm`, also 205 (FR-008 to FR-010, FR-013, FR-014, US2-1 to US2-3, US2-6, US2-10, US2-12, US3-1)
  - Built from pieces: `LeadFormPage.jsx:201, 304` → "← Back to the Lead", "← Back to Leads"; 203, 306 → "Edit {name}"
  - The check cannot see: `LeadFormPage.jsx:335` `s` (source), 349 `s` (stage), 359 `lead.stage`, 373 `r` → `tw`; 292 `label`, 313 `linkAfterError.label` → `t`; `LeadsPage.jsx:137` `lead.stage`, 141 the reason → `tw`; 86 `g.label`, 100 `groupInfo.empty` → `t`. Names: `LeadsPage.jsx:131`, `LeadFormPage.jsx:203, 306`. Dates: `LeadsPage.jsx:146`. Typed: `LeadsPage.jsx:134, 156`
  - The same word, another meaning: "Converted" is a group and a stage, and the head of a date (`LeadsPage.jsx:121, 145`); use a context (`contexts`) if one word does not fit all; it is the example of contracts/texts.md
- [x] T033 [US2] `frontend/src/pages/LeadDetailPage.jsx`, with everything except the name of the linked Contact (T061). Messages: 210, 235. The "Deleting" bar as in T031 (FR-008 to FR-010, FR-014, US2-1, US2-2, US2-10, US2-17, US3-5, US4-4)
  - Built from pieces: 185 → "Delete {name}?"
  - The check cannot see: 314 `lead.stage`, 317 the reason, 326 `lead.source` → `tw`; 384 `label`. Names: 184, 243. Dates: 332, 333, 337. Typed: 378 `link.name` (Account, Opportunity)
- [x] T034 [US2] `frontend/src/pages/LeadConvertPage.jsx`. Messages: 404, 429, 532 and `FieldError` 501, 515, 516, 588, 626, 627, 655, 669, 679; the S-texts 67, 68, 70 to 72 (FR-008 to FR-012, FR-014, US2-1, US2-5, US2-10, US3-1, US3-2)
  - Built from pieces: 440 → "Convert {name}"; 471 → "City: {city}"; 472 → "Owner: {name}"; 511 → "A new Account named {name}."; 598 → "A new Contact for {name}."; 613 → ", Account: " before the link
  - The check cannot see: 458 `HIDDEN_ACCOUNT_SENTENCE` (from `DuplicateWarning.jsx`) and 529 `CHOOSE_ACCOUNT_FIRST` → `t` (marked constants); 659 "New" is a stage → `tw` (`opportunity_stages`); 433 `top.link.label` → `t` (100, 154). Names: 415 (used in 440, 598), 555, 583, 609 → `personName`. Typed: 443, 444, 470, 497, 556, 584, 615
- [x] T035 [US2] **Stop 3**: the commands of stop 2, with `test_texts.py`. Expected: all pass; "not yet" has only the files of phase 4. In `test_texts.py` may still be open: messages, field labels, and of the fixed lists only `lost_reasons` and `activity_types`
- [x] T036 [US2] **(developer)** Short look, before the commit, in Japanese as Ken *(done 2026-12-30: all five points work)*:
  1. A new Contact 健 / 佐藤 → 佐藤 健 in the list, as the heading and in the question for deleting (Cancel) (US2-10).
  2. Save a Lead 健 / 佐藤 with a source and a stage, switch to English → the English words (US2-2, US2-3).
  3. Half-filled Lead form, save without a last name, switch → the typed text and the messages stay (US4-1). These messages are still English until phase 5.
  4. Delete that Contact, switch during the 5 seconds, press Undo → it is still there (US4-4).
  5. Open the Convert page of a Lead at 375 px: Japanese, nothing cut off (US2-8).

---

## Phase 4: Pages C (US2): Opportunities, board, Activities

**Goal**: the last pages are Japanese, and no file is in "not yet" any more.

**Independent test**: User Story 2 on the pages of this phase.

- [x] T037 [US2] `texts:prove` in `frontend/scripts/texts.mjs`, red first: "1 Opportunity" and "{count} Opportunities"; "Reopen this Opportunity in {stage}? ..." with the Japanese stage; "Email" as a field, an Activity type and a Lead source gives three times the right word. Red ones into "Results" (FR-011, FR-013, US2-6)
- [x] T038 [US2] `frontend/src/components/LostDialog.jsx`, `frontend/src/components/ReopenDialog.jsx`, `frontend/src/components/MoveToMenu.jsx` (the button in Japanese is short: 移動…): the list `lost_reasons`. Messages: `listError` and `FieldError` `LostDialog.jsx:66, 73`, `ReopenDialog.jsx:79` (FR-008 to FR-011, US2-2, US4-3, §10)
  - Built from pieces: `ReopenDialog.jsx:25` → "Reopen this Opportunity in {stage}? Its closed date, lost reason and note will be cleared."; 27 → "Reopen this Opportunity in {stage}? Its closed date will be cleared."; `MoveToMenu.jsx:58` → "Move {name} to"
  - The check cannot see: `LostDialog.jsx:62` `r`; `ReopenDialog.jsx:75` `name`; `MoveToMenu.jsx:62` `stage` → `tw`
- [x] T039 [US2] `frontend/src/components/ActivityForm.jsx`: the list `activity_types`. `formFailure` gives a list of messages, each shown with `tm`, in English still with one space between them. Messages: 163 and `FieldError` 123, 128, 135, 142, 147; the S-text 30 (FR-007, FR-009, FR-010, FR-013, US2-2, US3-1, US4-2, §2)
  - Built from pieces: 155 → "This follow-up will appear in {name}'s My Day."
  - The check cannot see: 119 `type` → `tw`; 167 `notFoundLink.label` → `t`
- [x] T040 [US2] `frontend/src/components/ActivitiesSection.jsx` (the words of `activity_types` are there since T039). Messages: 395, 496 (FR-008 to FR-013, US2-1, US2-2, US2-6, US3-2)
  - Built from pieces: 233 → "{name} (inactive)"; 445 → "Show all ({count})"; 475 → "Opportunity:" before the link; 484 → "Next action:"; 485 → "(due {date})"; 489 → "Logged by {name}"
  - The check cannot see: 470 `activity.type` → `tw` (`TYPE_ICONS` keeps the English key). Dates: 471, 485. Typed: 477, 481, 484
- [x] T041 [US2] `frontend/src/pages/OpportunitiesPage.jsx`, `frontend/src/pages/OpportunityFormPage.jsx`. Messages: `OpportunitiesPage.jsx:62`; `OpportunityFormPage.jsx:178, 274` and `FieldError` 290, 318, 338, 356, 363, 372, 381, 389; the S-text 52 (FR-008 to FR-012, US2-1 to US2-3, US3-1)
  - Built from pieces: `OpportunityFormPage.jsx:269` → "← Back to the Account", "← Back to the Opportunity", "← Back to Opportunities"; 271 → "Edit {name}"
  - The check cannot see: `OpportunitiesPage.jsx:107` `o.stage`, `OpportunityFormPage.jsx:325` the stage, 334 `s.name`, 352 `r` → `tw`; 278 `linkAfterError.label` → `t`; **300 `a.label` is a typed name, except "Account not available" (206)**: translate only that one, where the choices are made. Dates: `OpportunitiesPage.jsx:113`
- [x] T042 [US2] `frontend/src/pages/OpportunityDetailPage.jsx`. Messages: 233, 255 (FR-008 to FR-012, US2-1, US2-2, US2-5, US3-5)
  - Built from pieces: 207 → "Delete {name}? Its Activities will be deleted too."
  - The check cannot see: 329 `o.stage`, 344 `o.lost_reason` → `tw`; 230, 248 `back.label` → `t` (75, 76); 392 `label`. Dates: 336, 341, 356, 357. Typed: 263, 323
- [x] T043 [US2] `frontend/src/pages/OpportunityBoardPage.jsx`, `frontend/src/styles.css` (cards and column heads in Japanese). Messages: 477, 501 (FR-008 to FR-011, US2-1, US2-2, US2-8, US3-2, §10)
  - Built from pieces: 95 → "1 Opportunity", "{count} Opportunities"; 298 → two whole S-texts "Reopen this Opportunity before marking it as Won." and "Reopen this Opportunity before marking it as Lost.", chosen by the stage and kept in English in the state; 426, 430, 434, 439 → "Account: ", "Amount: ", "Expected close date: ", "Owner: " before the value
  - The check cannot see: 513 `c.stage`, 531 `column.stage` → `tw`; 491 `v.label` → `t`. Dates: 435. Typed: 423, 427, 440, 444
- [x] T044 [US2] **Stop 4**: the commands of stop 2, with `test_texts.py`. Expected: all pass; the list of files in "not yet" is empty, only the S-texts are open. In `test_texts.py` may still be open: messages and field labels; no fixed list and no word of "Who can do what"
- [x] T045 [US2] **(developer)** Short look, before the commit, in Japanese as Ken *(done 2026-12-30: all five points work)*:
  1. The board at 1280 and 375 px: stages, cards and buttons fit; drag one card to the next stage (US2-2, US2-8).
  2. Two tabs: in the first open the question for Lost with a reason and a note; switch in the second → the question stays, in the new language, with both (US4-3).
  3. Log an Activity of the type "Email" → its word is not メールアドレス (US2-6).
  4. As Mari, an Account "Other" of Ken or of Mari: the question for deleting keeps the name (Cancel) (US2-5). A Sales Rep may not delete an Account (005).
  5. An Opportunity with an amount: 2026/12/25 and ¥1,200,000 (US2-7).

---

## Phase 5: Messages (US3, US5)

**Goal**: every message of the server is Japanese, and both "not yet" lists are gone.

**Independent test**: User Stories 3 and 5, "Independent Test".

- [x] T046 [US5] `backend/tests/test_texts.py`, second part, first: the messages of Pydantic for the kinds of fields the request models have, an unknown kind fails; `technical`: an entry passes, a message taken out of it is named, an entry without a reason is named; the numbers and labels of the length message. Run it once; red ones into "Results" (FR-009, FR-019, SC-002, US5-5, US5-6, §7)
- [x] T047 [US3] `frontend/src/i18n/ja.json`, `server` and `labels`: Japanese for all messages of `backend/app`, with the S-texts, the two "String should ..." messages of §7 and the places for numbers (FR-009, FR-011, FR-017, US3-1 to US3-4, US3-6)
- [x] T048 [US5] `frontend/src/i18n/ja.json`, `technical`: the messages of the table in §7, each with the reason why no screen can cause it. Not sure → translate it (FR-009, US5-5, US5-6, EC "Technical messages")
- [x] T049 [US5] `backend/tests/test_texts.py` and `frontend/scripts/texts.mjs`: both lists "not yet" are deleted, with the code that reads them. The proof for "not yet" in `texts:prove` goes together with the list. From now on `mark` needs an entry in `texts` or in `server`, also for the S-texts; `api.js:13` stays the only text without `mark`, with its reason (FR-018, FR-019, US5-1, US5-2)
- [x] T050 [US3] Search for places without `tm`, with the Grep tool in `frontend/src`: `.message`, `alert`, `role="alert"`, `FieldError`, `setError`, `setNotice`, `setMessages`, `setTop`, `failure`. Compare with "Messages" in T009 to T043. The number of places and every one that was missing go into "Results" (FR-007, FR-009, US3-2, US4-2)
- [x] T051 [P] [US5] Dated notes "English and Japanese since 015": `specs/001-foundation/spec.md` (632), `specs/002-accounts-contacts/spec.md` (517), `specs/003-opportunities/spec.md` (1173), `specs/004-leads/spec.md` (967), `specs/009-activities/spec.md` (1026): "Only English wording is needed"; `specs/005-roles-access/spec.md` (760): the names of the roles are English in the data, shown in both languages. Also `specs/004-leads/spec.md` (119, 120), the name of a Lead is "First Last": in Japanese the last name comes first (FR-014) (spec, "Connected effects")
- [x] T052 [US5] **Stop 5**, then `npm run texts:list` as the last step of the phase:

  ```powershell
  cd backend
  uv run pytest tests/test_texts.py
  cd ..\frontend
  npm run texts:check
  npm run texts:prove
  npm run build
  npm run texts:list
  ```

  Expected: all pass without any "not yet", none of the four parts of `test_texts.py` is open; `specs/015-japanese/word-list.md` exists and has every section of §7 (FR-020, US5-1)
- [x] T053 [US3] **(developer)** Short look, before the commit, in Japanese *(done 2026-12-30: all five points work)*:
  1. Login with a wrong password → Japanese; switch → the message changes (US3-3, US4-2).
  2. A Contact with a wrong email and a phone of 300 characters → messages at the top and next to the fields, with the number (US3-1, US3-4).
  3. As Aiko set a new password for Ken; Ken's next click → a Japanese message on the login page (US3-3).
  4. Stop the backend and save → the general message in Japanese (US3-6). Start it again.
  5. As Mari delete an Account of Ken or of Mari with Opportunities → the refusal is Japanese (US3-2). A Sales Rep may not delete an Account (005).

**From here the developer can read `word-list.md`** (T064), while phase 6 is built.

---

## Phase 6: Names: search and converted Lead (US2; FR-014a, FR-014b)

**Goal**: both orders of a name are found, and a converted Lead shows its Contact as 佐藤 健.

**Independent test**: User Story 2, scenarios 13 to 17.

- [x] T054 [US2] New `backend/tests/test_name_order_search.py`, before the change: Contacts (15) and Leads (35) with `佐藤 健`, `健 佐藤`, `佐藤　健`, `健　佐藤`; a part of both names; without a first name; a hidden record is not found by any of the four, and the answer is the same as for an unknown name; `%`, `_` and `/`; the order of the list; `account_id` and `group` still work; the company of a Lead and the searches of Accounts and Opportunities unchanged (FR-014a, US2-13, US2-14, contracts/api.md, §8)
- [x] T055 [US2] Run `uv run pytest tests/test_name_order_search.py` **once before the change** and write into "Results" which tests are red and which are already green (MySQL may treat both spaces as equal, §8)
- [x] T056 [US2] `backend/app/services/search.py`: a second helper for the names of a person, built with SQLAlchemy; `name_contains` does not change (FR-014a, §8)
- [x] T057 [US2] `backend/app/services/contact_service.py` (144) and `backend/app/services/lead_service.py` (211): the new helper, after `visible_records`; the company as today. T054 is green (FR-014a, US2-13, US2-14)
- [x] T058 [US2] The unchanged old tests: `uv run pytest tests/test_search.py tests/test_contacts.py tests/test_leads.py` (SC-005, FR-016)
- [x] T059 [P] [US2] Dated notes: `specs/002-accounts-contacts/spec.md` FR-013 (416) and `contracts/api.md`, "Query parameters", `q` (72); `specs/004-leads/spec.md` FR-007 (648) and `contracts/api.md`, "Query parameters", `q` (90); not in the rows of the endpoint tables: the search also finds "Last First", and a full-width space (spec, "Connected effects")
- [x] T060 [US2] New `frontend/src/components/ContactLink.jsx`: the table of §9; its effect is the one that may depend on the language; a late answer and a second switch send and change nothing (FR-014b, US2-15 to US2-17, EC "An answer arrives after a switch")
- [x] T061 [US2] `frontend/src/pages/LeadDetailPage.jsx` (342 to 345): the Contact through `ContactLink`; nothing else in this file changes. "Not available" sends no request (FR-014b, US2-15 to US2-17)
- [x] T062 [US2] **Stop 6**, with the **full suite**:

  ```powershell
  cd backend
  uv run pytest
  cd ..\frontend
  npm run texts:check
  npm run build
  cd ..
  git diff --stat bfa7cda -- backend
  ```

  Expected: all pass (4384 old tests and the new ones); the diff shows only `search.py`, `contact_service.py`, `lead_service.py` and the two new test files (FR-016, SC-005)
- [x] T063 [US2] **(developer)** Short look, before the commit, after a restart of the backend, in Japanese as Ken *(done 2026-12-30: all three points work)*. First convert another Lead with a new Contact 健 佐藤 (for point 3):
  1. Search in Contacts for 佐藤 健, then 健 佐藤 → found both times (US2-13).
  2. The same in Leads with a full-width space (US2-13).
  3. A converted Lead: the Contact is 佐藤 健; switch to English → 健 佐藤 (US2-15).

---

## Phase 7: The word list (US5; FR-020)

**Goal**: the developer has approved all Japanese texts.

- [x] T064 [US5] **(developer)** Read `specs/015-japanese/word-list.md` ([quickstart section 2](./quickstart.md#2-the-word-list-before-the-browser-checks)), from the end of phase 5 on *(done 2026-12-30)*: the words, and polite and simple sentences. The formats of dates, times and amounts are already decided (spec, Assumptions). Send the corrections (FR-017, FR-020, US5-4)
- [x] T065 [US5] The corrections in `frontend/src/i18n/ja.json`, a changed word everywhere it appears; the word table of `specs/015-japanese/spec.md` first when one of its words changes. Then `npm run texts:list` again (FR-017, FR-020)
- [x] T066 [US5] **Stop 7**: the commands of stop 5. Expected: all pass, and the diff of `word-list.md` shows only the corrections
- [x] T067 [US5] **(developer)** Read the changed lines and approve the list. **Phase 8 does not start before this** (US5-4, SC-007) *(done 2026-12-30: the list is approved)*

---

## Phase 8: Browser checks of the developer

**Goal**: every scenario with a manual check has been seen in the browser.

- [x] T068 **(developer)** The data of [quickstart section 3](./quickstart.md#3-data-for-the-checks) *(done 2026-12-30)*
- [x] T069 [US1] **(developer)** B1, B2, B3: first language, switch, keyboard and phone (US1-1 to US1-8, SC-004, EC "Another user") *(done 2026-12-30)*
- [x] T070 [US2] **(developer)** B4 and B8 in one round, all four roles, 375, 768 and 1280 px (US2-1 to US2-8, SC-001, SC-006, EC "Long names", "The browser's own questions") *(done 2026-12-30)*
- [x] T071 [US2] **(developer)** B5 and B6: names, search, converted Lead (US2-10 to US2-17, US3-5) *(done 2026-12-30)*
- [x] T072 [US4] **(developer)** B7: messages and switching, also with two tabs (US3-1 to US3-3, US3-6, US4-1 to US4-6, SC-003, EC "An open question of the app") *(done 2026-12-30)*
- [x] T073 [US2] **(developer)** B9: every page once in English (US2-9, SC-005) *(done 2026-12-30)*
- [x] T074 Fix what the checks found, one point at a time; the spec first if a rule changes. Then the commands of stop 5, `texts:list` again if a text changed, and the full suite if `backend/app` changed. The developer repeats the check of each fixed point *(2026-12-30: the checks found nothing to fix)*

---

## Final phase: reviews, proof, documents

- [x] T075 `/code-review high`, **its own chat, report only**. Areas: (1) typed names never translated, all places of "The check cannot see"; (2) a switch: effects, keys, the 5 seconds, two tabs, `ContactLink.jsx`; (3) state and requests keep English; (4) the search and `visible_records`; (5) the checks themselves: what could pass by mistake; (6) `REVIEW.md` (FR-006, FR-012, FR-016)
- [x] T076 `/security-review`, **its own chat, report only**. Areas: (1) the search: rights first, no SQL from text, no hint about a hidden record; (2) `ContactLink.jsx`: no request and no hint for "Not available"; (3) Japanese texts only as text, never as HTML; (4) the browser storage: only `en` or `ja`, no secret; (5) names and messages in the patterns of `translate.js` (FR-014a, FR-014b)
- [x] T077 Sort the findings with the developer, then one fix prompt: a test first where one is possible, the spec first if a rule changes. A repeated look of the developer where a screen changed
- [x] T078 [US2] The comparison of §11 with a script outside the project: all texts of the frontend at `bfa7cda` against now. Every difference is one of the "Built from pieces" entries, compared by hand. Also `git diff --stat bfa7cda -- backend/app` (three files) and `-- backend/tests` (two new files), and `git diff bfa7cda -- frontend/package.json frontend/package-lock.json` (only scripts). The result into "Results" (FR-015, FR-016, SC-005, US2-9)
- [x] T079 Everything once more (SC-002, SC-005):

  ```powershell
  cd backend
  uv run alembic current
  uv run pytest
  cd ..\frontend
  npm run texts:check
  npm run texts:prove
  npm run build
  ```

  Expected: `0007 (head)`, no failed test, 0 texts without Japanese
- [x] T080 `PROJECT_CONTEXT.md` (the 015 row of section 6, at most 600 characters; build order; "Finished features"), `PROJECT_HISTORY.md` (a few lines at the end, with the date), `README.md` (015 done; the order of 007, 008 and 011 as in `PROJECT_CONTEXT.md`; the commands `texts:check` and `texts:list`). `REVIEW.md`: one rule under "Always check": every new text has both languages and passes both checks (`texts:check`, `test_texts.py`) (FR-021). Check that contracts/texts.md is still right for the later features
- [x] T081 `/speckit-converge`. New tasks are done and it runs again until it says Converged; then "Converged" goes into the 015 row
- [x] T082 **(developer)** The pull request (2026-12-30) pull request #7, merge e13b5ec
- [x] T083 **(developer)** The merge into `main`. 013 starts only after it (2026-12-30) pull request #7, merge e13b5ec

---

## Dependencies

- The phases run in their order. Exception: T064 (reading) runs beside phase 6. Phase 7 starts after T063 and T064.
- T001 to T004 before T005: the checks are there first and red. T012, points 1 and 2, before phase 2.
- T014 before every page with dates; T015 and T016 before the forms of phases 3 and 4.
- T024 to T027 before T028 to T034; T038 before T041 to T043; T039 before T040.
- T054 and T055 before T056. T056 before T057. T060 before T061.
- T067 before T068. T075 and T076 before T077. T081 before T082.
- **Parallel** ([P]): T003 beside T001 and T002; T051 beside T046 to T050; T059 beside T054 to T058. The page tasks are **not** parallel: all of
  them change `ja.json` and the list "not yet".
- **Smallest useful result**: phases 1 to 5 and the final phase, with a decision of the developer about FR-014a and FR-014b.
  Phase 1 alone is not merged: its pages are partly English.

## Results

Filled in while building.

**Red before the change**

| Task | Red | Already green, and why |
|---|---|---|
| T004 `texts:prove`, `test_texts.py` | `test_texts.py`, with an empty "not yet": 1 of 11, it named 171 texts without Japanese (84 messages, 47 words of lists, 18 labels, 22 words of "Who can do what"). `texts:prove`: 2, `translate.js` did not exist and `ja.json` was empty. `texts:check`: 22 open places in the frame and on the login page | The other 10 tests and 66 proofs: they test the checks themselves with small samples, and the checks were already written |
| T013 dates | `texts:prove`: 4 of 31, the date, the date with one digit, the time and the time after midnight in Japanese; `dates.js` knew only English | The other 27: English stays as today, also without a language; an empty or wrong value gives an empty text; the amounts are the same in both languages (`money.js` does not change) |
| T023 names | `texts:prove`: 3 of 11, the name 佐藤 健 in Japanese, the question for deleting and the "Deleting" bar with it; `contactName.js` knew only one order and `ja.json` did not have the two sentences | The other 8: English stays as today, also without a language; without a first name there is only one name, in both languages |
| T037 sentences, "Email" | `texts:prove`: 6 of 12, "商談1件" and "商談12件" (also with 0), the two questions "Reopen this Opportunity in ヒアリング? ..." and "Email" as an Activity type; `ja.json` did not have them. Run with the code of `595c8cb` in a copy outside the project | The other 6: English stays as today; "Email" as a field and as a Lead source has been there since phases 1 and 3 |
| T046 technical messages | `test_texts.py`: 1 of 16, the comparison with the real `ja.json`. It named 11 messages of Pydantic and FastAPI without Japanese and not in `technical` (which was empty): 10 technical ones and "Input should be a valid string, unable to parse raw data as a unicode string" | The other 15: 10 old ones, and the 5 new ones for `technical`, the kinds of fields and the values in a message, which test the check itself with small samples. "String should have at most 254 characters" fits the text in `schemas/auth.py`, which was still in "not yet" |
| T055 search | `test_name_order_search.py`: 35 of 87, every test that needs "Last First": the texts 佐藤 健 and 佐藤　健, the Latin names and a part of both names in this order, spaces around the text, `%`, `_` and `/` in the new order, the order of the list, `account_id`, `group`, and the rights (there only the last lines: the owner and their Sales Manager did not find the record). The search knew only "First Last" | The other 52. "First Last" with a **full-width** space (健　佐藤) was already found: MySQL treats both spaces as equal. Also green: a hidden record is not found, without a first name, a text without a space, the company of a Lead, Accounts and Opportunities. They show that nothing else changes |
| T077 the checks after the reviews | `texts:prove`: 63. All 62 new samples of wrong code: 5 for `<Detail>` and `hint`, 5 for a message through `t`, 26 for `t`, `tm` or `tw` in form values, requests, the state and comparisons, 8 for the messages next to fields, 16 for typed fields and names, 2 for `backLabel`. Also 1 of right code: `tm(fields.email)` was reported as typed. `test_texts.py`: 1 of 17, "{name} is already used." with Japanese in `ja.json` passed | 10 of the 11 new samples of right code and the test of the allowed places: they show that the stricter rules do not report too much. One more sample (two constants `body` in one file) came later, from a try with the real `UserFormPage.jsx`; the first version of the fix did not find it |

**Other results**

| Task | Result |
|---|---|
| T010 early proof | By reading: the only effect with the language is the new one that sets `lang` (`language.jsx`); no `key` has it; `setItem` for the choice is only in `chooseLanguage`, which only the two buttons call; no request in `i18n` or in the switch. Also measured with the built app in Edge, with invented answers of the server: two tabs, a filled login form with messages; the switch in the second tab kept the text and the messages in the first, the elements of the page were the same ones, 0 requests, 6 ms. Header 56 px high at 1280 and 768 px, 59 px at 375 px, as before |
| T025 to T034 the check itself | `texts.mjs` now also looks at what a function given as children returns (the dialogs) and at what a function of the same file returns (`deleteQuestion`, `textField`), instead of an exception for each; 3 new proofs |
| T035 stop 3 | `test_texts.py` 11 passed; `texts:check` 53 files done, 9 in "not yet"; `texts:prove` 558 proofs; the build passes. Also measured with the built app in Edge and invented answers of the server, 47 screens: every English text is the same as in the build of `18c4c01`; at 375, 768 and 1280 px in Japanese nothing is cut off and no page scrolls sideways; a switch during the 5 seconds changes the order of the name, the delete is sent once after 5.0 s, and after Undo never |
| T043 line breaks | Three small rules more in `styles.css`, only `:lang(ja)`: the lines of a card and the note of a column, texts of the app in table cells, the warning in a question and all messages wrap between phrases, because 完了 and 表示できません broke in the middle at 768 px |
| T037 the check itself | `texts.mjs` reads the same code only once in a run: `texts:prove` needs about 9 s instead of 26 s, with the same results. The exception by place for `value` is gone, nothing needs it any more |
| T044 stop 4 | `test_texts.py` 11 passed; `texts:check` 62 files done, 0 in "not yet", 15 messages wait for phase 5; `texts:prove` 668 proofs; the build passes. Also measured with the built app in Edge and invented answers of the server, 49 screens: every English text is the same as in the build of `595c8cb`; at 375, 768 and 1280 px in Japanese nothing is cut off, no word is divided, and tables scroll as far as in English. A drag, "Move to…", Lost, Reopen and an Activity send the English words; an open question and an open Activity form keep everything after a switch in the other tab; the focus after a move and after a failed save is as before |
| T046 the real messages | Two differences from the table of §7, corrected there: FastAPI sends "JSON decode error", not "Invalid JSON: ...", and there is one more, "Input should be a finite number". Seven kinds of fields; the messages come from a small app with the real error handlers |
| T050 places without `tm` | 93 places: 47 with `tm` (one of them inside `FieldError.jsx`) and 46 `FieldError`. They are the places named in T009 to T043; **none was missing**. The one green message with a name (`UserFormPage.jsx`, "Password set. {name} ...") goes through `t`, with its values, as planned (§2) |
| T052 stop 5 | `test_texts.py` 15 passed; `texts:check` 62 files, 245 texts and 85 messages with Japanese, 0 problems; `texts:prove` 664 proofs (668 without the 4 for "not yet"); the build passes. `word-list.md` has every section of §7. All 85 messages were also sent once through the real `tm`, with a number and a label in their places: all Japanese, with the same number |
| T058 old search tests | `test_search.py`, `test_contacts.py` and `test_leads.py`, not changed: 111 passed. The new file: 87 passed |
| T060, T061 `ContactLink.jsx` | Measured in Edge with invented answers of the server, the built app and development mode, the same results: every row of the table of §9 is right. Requests for the Contact: 0 in English, for "Not available" and for no link; otherwise 1, also after a failed request (404, 403, 500, connection lost), after a late answer on an English screen, after a switch back during the first request and after six switches. In development mode also 1, not 2: the effect has no "cancelled" flag, so StrictMode does not throw the answer away. An expired login goes to the login page with its Japanese message. The Account and the Opportunity do not wait |
| T061 `word-list.md` | Not written again in phase 6, because the developer is reading it. "Not available" now stands in two files, so it moves to "Texts on several pages" when the list is written again in phase 7. Its Japanese does not change |
| T062 stop 6 | Full suite: 4486 passed, 0 failed, 10 min 9 s (4384 old tests, 15 of `test_texts.py`, 87 new ones); `texts:check` 63 files, 245 texts and 85 messages with Japanese, 0 problems; `texts:prove` 664 proofs; the build passes. In `backend`, only `search.py`, `contact_service.py`, `lead_service.py` and the two new test files are different from `bfa7cda` |
| T066 stop 7 | All commands pass (`test_texts.py` 15 passed, `texts:prove` 664 proofs); `word-list.md` shows only the five corrections and the move of "Not available" (T061) |
| T068 to T073 browser checks | B1 to B9 done by the developer on 2026-12-30, all points work, nothing to fix |
| T075 `/code-review high` | 2026-12-30: no bug in the app, 9 gaps in the two checks |
| T076 `/security-review` | 2026-12-30: no findings |
| T077 the fixes | Gaps 1 to 7 fixed, 8 and 9 accepted as known limits (developer; §7, Limits). Only the checks and documents changed; the stricter checks found no mistake in the app. No screen changed, so no repeated look |
| T078 comparison of the English texts | All texts of `frontend/src` at `bfa7cda` (59 files) against now (63 files), read with the parser. Every sentence that is different is an entry of "Built from pieces"; each was compared by hand with its old pieces: the same English. The only other new texts are the switch itself ("Language", EN, 日本語), the names of the lists and technical words. `backend/app`: three files; `backend/tests`: two new files; `package.json`: only the four scripts; `package-lock.json`: no change |
| T079 everything once more | `0007 (head)`; full suite: 4489 passed, 0 failed, 8 min 4 s (4486 and 3 new ones in `test_texts.py`); `texts:check` 63 files, 245 texts and 85 messages with Japanese, 0 problems; `texts:prove` 738 proofs; the build passes; `texts:list` changes nothing in `word-list.md` |
| T080 documents | `PROJECT_CONTEXT.md`, `PROJECT_HISTORY.md`, `README.md` and `REVIEW.md` are up to date. contracts/texts.md is right for 013, 011, 007, 008 and 010, with two new rules (10 and 11) |
| T081 `/speckit-converge` | 2026-12-30: **Converged**. 23 FR (with FR-014a and FR-014b), 7 SC, 43 scenarios and 7 edge cases compared with the code: nothing missing or different, no new tasks. Run again: `test_texts.py` and `test_name_order_search.py` 105 passed, `texts:check` 0 problems, `texts:prove` 738 proofs. The full suite was not run again, because `backend/app` has not changed since T079 |

## Coverage

**Scenarios**

| Scenario | Tasks | Scenario | Tasks |
|---|---|---|---|
| US1-1 | T009, T012, T069 | US2-14 | T054, T057, T071 |
| US1-2 | T008, T069 | US2-15 to 2-17 | T033, T060, T061, T063, T071 |
| US1-3 | T006, T012, T069 | US3-1 | T009, T028 to T041, T047, T053, T072 |
| US1-4 | T007, T012, T069 | US3-2 | T015, T025 to T043, T047, T053, T072 |
| US1-5 | T008, T012, T069 | US3-3 | T009, T019, T047, T053, T072 |
| US1-6, 1-8 | T002, T005, T069 | US3-4 | T002, T047, T053, T072 |
| US1-7 | T006, T069 | US3-5 | T023, T029, T031, T033, T042, T071 |
| US2-1 | T015 to T043, T070 | US3-6 | T047, T053, T072 |
| US2-2 | T018, T019, T027 to T043, T070 | US4-1, 4-2 | T022, T036, T039, T050, T072 |
| US2-3 | T028, T032, T036, T041, T070 | US4-3 | T025, T027, T038, T045, T072 |
| US2-4 | T020, T022, T070 | US4-4 | T031, T033, T036, T072 |
| US2-5 | T002, T029, T034, T045, T070 | US4-5 | T009, T012, T072 |
| US2-6 | T032, T037, T040, T045, T070 | US4-6 | T006, T012, T072 |
| US2-7 | T013, T014, T045, T070 | US5-1, 5-2 | T001 to T004, T049, T052 |
| US2-8 | T020, T036, T043, T070 | US5-3 | T002, T005 |
| US2-9 | T022, T073, T078 | US5-4 | T064 to T067 |
| US2-10, 2-11 | T023, T024, T026, T030 to T034, T036, T071 | US5-5, 5-6 | T046, T048 |
| US2-12 | T030, T032, T071 | Edge Cases | T002, T048, T060, T069, T070, T072 |
| US2-13 | T054, T057, T063, T071 | | |

**Requirements**

| FR | Tasks | FR | Tasks |
|---|---|---|---|
| FR-001 | T007, T008, T009 | FR-012 | T002, T005, T016, T026, T029, T034, T040, T041, T075 |
| FR-002 | T007, T008 | FR-013 | T005, T032, T037, T040 |
| FR-003 | T006 | FR-014 | T023, T024, T026, T030 to T034 |
| FR-004 | T002, T005 | FR-014a | T054 to T059, T076 |
| FR-005 | T006 | FR-014b | T060, T061, T076 |
| FR-006 | T006, T010, T012, T072, T075 | FR-015 | T013, T078 |
| FR-007 | T009, T019, T025, T039, T050 | FR-016 | T058, T062, T075, T078 |
| FR-008 | T008, T015 to T043 | FR-017 | T001, T047, T064, T065 |
| FR-009 | T009, T015 to T043, T046 to T050 | FR-018 | T002, T005, T049 |
| FR-010 | T003, T018 to T020, T027 to T043 | FR-019 | T001, T003, T046, T049 |
| FR-011 | T002, T005, T029, T037, T047 | FR-020 | T001, T052, T064 to T067 |
| | | FR-021 | T001, T080 |

**Success criteria**

| SC | Tasks | SC | Tasks |
|---|---|---|---|
| SC-001 | T070 | SC-005 | T058, T062, T073, T078, T079 |
| SC-002 | T002, T003, T046, T079 | SC-006 | T070 |
| SC-003 | T010, T012, T072 | SC-007 | T067 |
| SC-004 | T008, T069 | | |
