# Feature Specification: Japanese Switch

**Feature Branch**: `015-japanese`

**Created**: 2026-12-29

**Status**: Draft

**Input**: User description: "A Japanese switch: every screen in English and Japanese. A switch 'EN / 日本語' in
the header and on the login page works at once; the browser remembers the choice. Switching never loses
anything. Everything the app itself writes is translated, also all messages of the server; what users typed is
not. Stored values and the answers of the server stay English, and the English texts stay as they are. An
automatic check finds every text without Japanese." (Decisions 1 to 12, the words and three open questions given
by the developer on 2026-12-29.)

**Why**: the presentation on Jan 5 is in Japanese, and the users are a Japanese sales team.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Switch the language (Priority: P1)

A user chooses "EN" or "日本語" in the header or on the login page. The page changes at once, and the browser
remembers the choice.

**Why this priority**: without the switch nobody can see the Japanese texts.

**Independent Test**: switch on the login page, log in, switch in the header, log out and load the page again.

**Acceptance Scenarios**:

1. **Given** the login page in English, **When** the user chooses "日本語", **Then** the whole page is in Japanese
   at once, and it is still Japanese after logging in.
2. **Given** a logged-in user on any page, **When** they choose the other language in the header, **Then** the page
   changes at once, without a new login and without going to another page.
3. **Given** a chosen language, **When** the user logs out, loads the page again or closes and opens the browser,
   **Then** the same language is shown.
4. **Given** only a keyboard, **When** the user moves to the switch and presses Enter or Space, **Then** the language
   changes and the focus stays on the switch. A screen reader says which language is chosen.
5. **Given** a phone (375 px), **When** any page is open, **Then** the header is one row, and the switch needs at most
   one more tap (for example, opening the menu).
6. **Given** a browser in which nobody has chosen a language yet, **When** the app is opened, **Then** the language
   of FR-004 is shown.
7. **Given** either language, **When** the page is shown, **Then** the page tells the browser that language, also
   directly after a switch.

---

### User Story 2 - Work in Japanese on every page (Priority: P1)

A Japanese user does the daily work without meeting an English text of the app.

**Why this priority**: this is the purpose of the feature.

**Independent Test**: in Japanese, open every page, form and question as each role, and compare the words with the
word table below.

**Acceptance Scenarios**:

1. **Given** Japanese, **When** the user opens any page, **Then** the menu, headings, buttons, labels, hints, empty
   lists, "Loading…", tooltips and names for screen readers are Japanese.
2. **Given** Japanese, **When** a record, list, board or choice shows a stage, role, source, industry, reason,
   activity type or user status, **Then** the Japanese word is shown. After switching to English the same record
   shows the English word, because the stored value has not changed.
3. **Given** Japanese, **When** the user saves a form with a stage, source, industry or reason, **Then** the English
   value is stored, exactly as when it is saved in English.
4. **Given** Japanese, **When** an Administrator opens "Who can do what", **Then** the roles, the row names and words
   such as "Own and team" are Japanese.
5. **Given** an Account that a user named "Other" and a Lead with the company "Won", **When** they are shown in
   Japanese, also inside a question such as "Delete Other?", **Then** the names are unchanged.
6. **Given** Japanese, **When** "Email" is shown as a field, as an activity type and as a Lead source, **Then** each
   place has the word that fits there. The field is メールアドレス.
7. **Given** Japanese, **When** dates, times and amounts are shown, **Then** they look like 2026/12/25,
   2026/12/22 10:00 JST and ¥1,200,000.
8. **Given** Japanese at 375, 768 and 1280 px, **When** every page is checked, **Then** no text is cut off or covers
   another one, no button leaves its place, and only the parts that scroll sideways today do so.
9. **Given** English, **When** any page is opened, **Then** every text is exactly as before this feature.

---

### User Story 3 - Understand every message (Priority: P1)

When something is refused or goes wrong, a Japanese user reads the reason in Japanese.

**Why this priority**: an English error message in a Japanese screen stops the user's work.

**Independent Test**: in Japanese, cause messages at the top, next to a field, in a question and on the login page.

**Acceptance Scenarios**:

1. **Given** Japanese, **When** a form is saved with wrong values, **Then** the messages next to the fields are
   Japanese, also when two messages are shown together.
2. **Given** Japanese, **When** the server refuses an action, **Then** the message at the top of the page or in the
   open question is Japanese.
3. **Given** Japanese, **When** a login fails or the user is sent to the login page (login expired, logged out by an
   administrator, own email or password changed), **Then** the message there is Japanese.
4. **Given** a message with a number, such as "... must be at most 255 characters." or "... blocked for 15 minutes
   ...", **When** it is shown in Japanese, **Then** it has the same number, also when the setting is not 15.
5. **Given** a question or line with a name, such as "Delete <name>?" or "Deleting <name>…", **When** it is shown in
   Japanese, **Then** the sentence is Japanese and the name is unchanged.
6. **Given** Japanese and a server that cannot be reached, **When** the user saves, **Then** the general message is
   Japanese.

---

### User Story 4 - Switch without losing anything (Priority: P2)

A user switches in the middle of work, for example during the presentation, and goes on where they were.

**Why this priority**: lost input would make the switch dangerous to use; it needs stories 1 to 3 first.

**Independent Test**: fill in half a form, cause messages, switch twice and compare the page with before.

**Acceptance Scenarios**:

1. **Given** a form with typed text and chosen values, **When** the user switches, **Then** all of them are still
   there and nothing was saved.
2. **Given** messages on the screen, at the top and next to fields, **When** the user switches, **Then** the same
   messages stay and change their language.
3. **Given** an open question (Lost, Not a fit, Reopen) with a chosen reason and a typed note, **When** the language
   changes, **Then** the question stays open with both, in the new language (see "To settle in /speckit-clarify").
4. **Given** the 5 seconds of a delete are running, **When** the user switches, **Then** the time runs on and does not
   start again, "Undo" still works, and the record is deleted at most once.
5. **Given** a message on the login page after a logout, **When** the user switches there, **Then** the message
   changes its language, and a typed email and password stay.

---

### User Story 5 - No text is forgotten (Priority: P2)

The developer can be sure that every text has Japanese, now and after each later feature.

**Why this priority**: there are several hundred texts; reading all screens by eye would miss some.

**Independent Test**: take away one Japanese text and run the check; it names that text.

**Acceptance Scenarios**:

1. **Given** all texts have Japanese, **When** the check runs, **Then** it passes.
2. **Given** a text on a screen, a message of the server or a word of a fixed list without Japanese, **When** the
   check runs, **Then** it fails and names the text.
3. **Given** a text without Japanese in the running app, **When** it is shown in Japanese, **Then** the English text
   appears, never an empty place or an error.
4. **Given** the complete list of English and Japanese texts, **When** the developer has read it, **Then** the
   corrections are made before the browser checks start.

### Edge Cases

- **The browser cannot remember** (storage blocked), or the remembered value is unknown: the app works, the switch
  works until the page is loaded again, and then the language of FR-004 is shown.
- **An answer arrives after a switch**: it is shown in the language chosen now, not in that of the request.
- **Another user logs in on the same browser**: they see the language chosen last on this browser.
- **The browser's own questions** (for example "Delete <name>?"): the sentence is in the chosen language. While one
  is open the page cannot be used, so the language cannot be changed there.
- **Technical messages for wrong direct requests**, which no screen can cause: the English text may be shown
  (FR-018).
- **Long Japanese or English names** inside a Japanese sentence wrap as they do today.

### To settle in /speckit-clarify

Found while the spec was written; not decided here, in addition to the three marked questions.

- **An open question blocks the header.** While Lost, Not a fit or Reopen is open, the page behind it cannot be
  used, so nobody can reach the switch in the header. Recommendation: do not add a second switch to the questions;
  other open tabs follow a switch at once. User Story 4, scenario 3 is then checked with a second tab.

## Requirements *(mandatory)*

### Functional Requirements

**The switch**

- **FR-001**: A switch "EN / 日本語" MUST be in the header of every page after login and on the login page. The two
  names MUST be the same in both languages, and the chosen one MUST be recognisable, not only by its colour.
- **FR-002**: Switching MUST work at once, without a new login and also by keyboard. At 375 px the header MUST stay one
  row, and the switch MUST need at most one more tap.
- **FR-003**: The browser MUST remember the choice, also after a logout. It MUST NOT be saved in the database.
- **FR-004**: Before anyone has chosen, the app MUST show [NEEDS CLARIFICATION: English, or the language of the
  browser? Recommendation: the language of the browser: Japanese when it is set to Japanese, otherwise English. A
  Japanese sales team then sees Japanese from the first page.]
- **FR-005**: The page MUST always tell the browser its present language, so that fonts and screen readers are right.
- **FR-006**: Switching MUST NOT lose or send anything: typed text, chosen values, an open form, an open question and
  the running 5 seconds of a delete MUST stay as they are.
- **FR-007**: Messages that are already on the screen MUST change their language too.

**What is translated**

- **FR-008**: Everything the app itself writes on a screen MUST be shown in the chosen language: menu, headings,
  buttons, labels, hints, empty lists, "Loading…", questions, tooltips and names for screen readers.
- **FR-009**: Every message of the server MUST be shown in the chosen language, wherever it appears: at the top, next
  to a field, in a question, and on the login page after a logout.
- **FR-010**: Stages, roles, sources, industries, lost and Not a fit reasons, activity types, user statuses, and the
  row names and words of "Who can do what" MUST be shown in the chosen language.
- **FR-011**: Texts with a number or a name inside MUST work in both languages, with the same number and name.
- **FR-012**: What users typed (names, notes, addresses), email addresses and the app name "Tecnos CRM Cloud" MUST
  NOT be translated, also when a typed name is itself an English word of the app.
- **FR-013**: The same English word MUST be able to have different Japanese words in different places, for example
  "Email" or "Note" as a field and as an activity type.
- **FR-014**: In Japanese, the name of a Contact or a Lead MUST be shown [NEEDS CLARIFICATION: with the last name
  first (佐藤 健)? Recommendation: yes, with a space, wherever the app puts the two names together. Forms keep their
  order of fields, and the full name of a user stays as typed. Two effects need an answer too: (1) the search finds
  "健 佐藤" but not "佐藤 健"; recommendation: allow one small exception to FR-016, so the search finds both orders.
  (2) On a converted Lead the server sends the Contact's name already put together, first name first; recommendation:
  the page reads that Contact to show its name in the right order, without a change of the server.]

**What does not change**

- **FR-015**: The English texts MUST stay exactly as they are today.
- **FR-016**: Stored values MUST stay English, and the server MUST still answer in English. The database and the
  answers of the server MUST NOT change, and no old test may change. The setup command stays English.

**Words and completeness**

- **FR-017**: The Japanese words MUST follow the word table below. Sentences MUST be polite, simple Japanese
  (です・ます), and buttons MUST use short nouns (保存, 削除). The words 取引先, 取引先責任者, リード and 取引開始 MUST NOT be used.
- **FR-018**: If a text has no Japanese, the English text MUST be shown, never an empty place or an error.
- **FR-019**: An automatic check MUST find and name every text without Japanese, on the screens, in the messages of
  the server and in the fixed lists.
- **FR-020**: The developer MUST be able to read all English and Japanese texts in one complete list, and MUST approve
  it before the browser checks.
- **FR-021**: Every later feature (013, 007, 008 and all others) MUST bring both languages from the start and pass the
  check of FR-019.

### Words

"Decided": the developer, 2026-12-28 and 2026-12-29. "To be checked": a proposal, to be checked by the developer.

| English | Japanese | State |
|---|---|---|
| Account | 会社 | Decided |
| Contact | 担当者 | Decided |
| Lead | 見込み客 | Decided |
| Opportunity | 商談 | Decided |
| Stage | フェーズ | Decided |
| Proposal | 提案 | Decided |
| Negotiation | 交渉 | Decided |
| Won | 受注 | Decided |
| Lost | 失注 | Decided |
| Amount | 金額 | Decided |
| Expected close date | 完了予定日 | Decided |
| Activities | 活動履歴 | Decided |
| Create | 登録 | Decided |
| Edit | 編集 | Decided |
| Delete | 削除 | Decided |
| Save | 保存 | Decided |
| Search | 検索 | Decided |
| List | 一覧 | Decided |
| Industry | 業種 | Decided |
| Full name | 氏名 | Decided |
| Email (field) | メールアドレス | Decided |
| Company (of a Lead) | 会社名 | Decided |
| Password | パスワード | Decided |
| Sales Rep | 営業担当 | To be checked by the developer |
| Sales Manager | 営業マネージャー | To be checked by the developer |
| CEO | CEO | To be checked by the developer |
| Administrator | 管理者 | To be checked by the developer |
| Manager (of a Sales Rep) | 上司 | To be checked by the developer |
| New (stage) | 新規 | To be checked by the developer |
| Discovery | ヒアリング | To be checked by the developer |
| Contacted | 連絡済み | To be checked by the developer |
| Qualified | 有望 | To be checked by the developer |
| Not a fit | 対象外 | To be checked by the developer |
| Convert | 変換 | To be checked by the developer |
| Converted | 変換済み | To be checked by the developer |
| Reopen | 再開 | To be checked by the developer |
| Owner | [NEEDS CLARIFICATION: 所有者? Recommendation: yes. 担当者 is already the word for Contact, so it cannot also mean the owner.] | Open |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On every page, form and question, as each of the four roles, 0 English texts of the app are seen in
  Japanese, except the app name, "CEO", "EN" and "JST".
- **SC-002**: The automatic check finds 0 texts without Japanese. When one is taken away on purpose, on a screen, in a
  message of the server or in a fixed list, it is named in 100% of the tries.
- **SC-003**: A switch shows the other language in less than 1 second, and in 100% of the checked cases of User Story 4
  nothing typed, chosen or running is lost.
- **SC-004**: From any page, a user changes the language with 1 tap or click, and at 375 px with at most 2.
- **SC-005**: 100% of the old tests pass without a change, and 0 English texts are different from before.
- **SC-006**: Every page is checked in Japanese at 375, 768 and 1280 px, including buttons, tables, the board and the
  header, with 0 texts cut off or on top of each other.
- **SC-007**: The developer has read and approved 100% of the Japanese texts before the browser checks.

## Assumptions

- **Formats in Japanese** (proposal, to be checked by the developer): dates 2026/12/25, times 2026/12/22 10:00 JST,
  amounts ¥1,200,000 as now. In English all three stay as they are today.
- The date picker and the OK / Cancel buttons of the browser's own questions follow the language of the browser. We
  cannot change that.
- The order of lists, and what a search finds, do not depend on the language (for the search see FR-014).
- The choice belongs to the browser, not to the user: on another computer it is made again.
- Only made-up names are used in checks and screenshots.

**Out of scope**: translating typed data, a language setting for each user in the database, a third language, search
by reading (kana), new features on any page.

**Connected effects** (the notes in the older specs are written only in the build phase that makes them true)

- "Only English wording is needed" in the Assumptions of **001, 002, 003, 004 and 009**, and "The names of the roles
  are English" in the Assumptions of **005**, need dated notes.
- Every page is checked in Japanese at 375, 768 and 1280 px: buttons, tables, the board and the header.
- **008** (AI assistant) answers in the chosen language. **007**, **010** and **013** use the same words.

**Dependencies**: 001 to 005 and 009 part 1, all merged.
