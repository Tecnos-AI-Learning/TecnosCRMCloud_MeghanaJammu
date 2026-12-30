# Research: Japanese Switch (015)

Decisions for [plan.md](./plan.md), each with its reason. §1 to §11 are the eleven points of the plan, §12 says what
does not fit. "Measured" means: tried on 2026-12-29 with the real code or the real `styles.css`, outside the project.

**How many texts there are** (counted with a parser, not by eye)

| Group | Number |
|---|---|
| Different texts written in the frontend | 275, of them 94 in more than one file; a few are technical |
| Messages of the server that a client can get | about 80 |
| Field labels inside "... must be at most N characters." | 18 |
| Words of the eight fixed lists (industries, stages, reasons, sources, activity types, roles) | 47 |
| Words of "Who can do what" | 22 |

Together about 440. Some are in two groups, so the final number of entries is a little smaller.

## 1. The dictionary

**Decision**: the English text in the code is the key. The Japanese is in **one file, `frontend/src/i18n/ja.json`**.
Node (frontend check) and Python (backend test) can both read it. It has six sections:

| Section | Holds |
|---|---|
| `texts` | texts written in the frontend |
| `server` | messages of the server, some with places for numbers |
| `labels` | the 18 field labels inside the message about the length |
| `lists` | the words of each fixed list, one group for each list; the names of all groups are in one table in [contracts/texts.md](./contracts/texts.md). "Email" and "Note" as activity types are here (FR-013) |
| `contexts` | the same English word with another meaning outside a list, for example "Converted" as a stage and as the head of a date (FR-013) |
| `technical` | messages that may stay English, each with its reason (FR-009) |

- Places for numbers and names look like `{count}` or `{name}`. They are filled **in one step**, so a name such as
  "{count}" or "$&" stays exactly as typed.
- A sentence is always one entry. Today some sentences are built from pieces ("← Back to " + "Accounts", the question
  for deleting an Account, "1 Contact" / "N Contacts"). Japanese has another word order, so each becomes a whole sentence.
  The English result stays the same (§11).
- An English text is in `texts` or in `server`, never in both. About 16 texts of the frontend are also messages of the server
  (for example "Enter a valid date."): they stand only in `server` and are shown with `tm`.

Four functions, used everywhere:

| Function | For |
|---|---|
| `t(text, values)` | a text written in the frontend |
| `tm(message)` | a message that is kept in the state of a page or came from the server |
| `tw(list, word)` | a word of a fixed list, or a word with a context |
| `mark(text)` | marks every English text that goes into a constant, into the state or into the login storage, also a text that is also a message of the server. It returns the English text; `t` or `tm` translates it when it is shown |

**Why**: the pages stay readable, the English texts cannot change by accident (FR-015), and a missing entry shows the
English text by itself (FR-018).

**Rejected**: keys such as `accounts.title` (every page would change more, and the English texts would move to a second
file); a translation library (a new package for four small functions); Japanese in a `.js` file (Python cannot read it).

## 2. Messages are translated when they are shown

**Decision**: the state of a page keeps the **English** message, as today. `tm()` translates it in the moment it is shown.

- About 45 places keep `err.message` in the state. None of them changes; only the line that shows the message changes.
- `FieldError.jsx` is the one place that shows messages next to fields, so one change (phase 1) is enough for all of them.
- Every page gets `tm` in the phase that opens it (phases 1 to 4), together with its texts. Phase 5 adds the Japanese of the
  server messages and searches once for places without `tm` *(2026-12-29, developer)*.
- **Joined messages** (phase 4): `formFailure` in `ActivityForm.jsx` is the only place that joins messages. It will give a list, and
  each one is translated by itself. In English they are still shown with a space between them, as today. (It joins only
  messages for something the form has no field for, so this is rare.) The server joins
  nothing: it sends one message for each field.
- **Message on the login page**: the browser storage keeps the English text; the login page translates it. So it follows
  a switch (US4-5), and `api.js` does not change for this.
- **Messages with a name**: only one is kept in the state, "Password set. {name} has been logged out ...". It is kept as
  text and values, not as a finished sentence.

**How no page is missed**: the check (§7) fails when `.message`, or a value inside a message box, is shown without
`tm` or `t`.

**Why**: a translated message in the state would stay in the old language after a switch (FR-007).

**Rejected**: translating in `api.js` when the answer arrives (wrong after a switch); a Japanese answer from the server
(FR-016 forbids it).

## 3. Messages with a number, and typed names

**Decision**: `tm()` works in this order:

1. The whole message is an entry → its Japanese.
2. The message fits an entry with places, **from the first to the last character** → its Japanese with the same values.
   - A number place accepts only digits and commas ("1,000" stays "1,000").
   - The label place accepts only one of the 18 labels, and the label is translated too.
3. Otherwise the English text is shown.

These are three messages: the length message, and the blocked login and blocked password change ("... for {minutes}
minutes ..."). The number comes from the message, so it is right for every setting (US3-4).

**A typed name is never translated**:

- A name is only ever a **value** in `t("Delete {name}?", { name })`. Values are never looked up.
- No message of the server has a typed name in it (all were read), so `tm()` never meets one.
- Words of a list go through `tw(list, word)` and are looked up only in that list. An Account named "Other" is shown
  without any of the functions.
- The check fails when a field such as `name`, `full_name`, `company`, `text` or `note` is given to `t`, `tm` or `tw`.

**Rejected**: looking up every shown text in one large dictionary (an Account named "Other" would become その他).

## 4. A switch changes only the texts

**Decision**: a `LanguageProvider` around the whole app keeps the language in React state. A switch only renders again.

- No component gets a `key` with the language, so nothing is mounted again.
- **No existing `useEffect` gets the language.** All of them (about 45) were read: none reads a text. Only two new ones
  depend on the language: the `lang` of the page (§5) and the Contact of a converted Lead (§9).
- So typed text, chosen values, open questions and the 5 seconds of a delete stay, and no request starts again.
- The name in the "Deleting ..." bar of a Contact or Lead is built when it is shown, so its order follows a switch too.
  `useDelayedDelete.js` does not change.
- **Other tabs**: the provider has its own listener for the browser's "storage" event and reacts only to
  `tecnos_crm_language`. The listener in `auth.jsx` reacts only to the login token and stays as it is.
- The choice is written **only by a click**, never by an effect. So two tabs can never answer each other in a circle.
- While the browser's own question ("Delete ...?") is open in one tab, that tab follows directly after it is closed.

**Rejected**: loading the page again after a switch (loses input); `BroadcastChannel` (a second way for the same thing).

## 5. The first language

**Decision**: the language is read once, before the first display:

1. The remembered value, if it is `en` or `ja`.
2. Otherwise `ja` when the **first** language of the browser starts with "ja", else `en`.

- Reading and writing are inside `try / catch`. When storage is blocked or the value is unknown, step 2 counts, and a
  click works until the page is loaded again.
- Following the browser does not store anything. Only a click does (FR-004).
- `lang` of the page is set before the first text is painted, and again with every switch. `index.html` shows no text
  before React starts, so no text appears in the wrong language first.

**Rejected**: a script in `index.html` (the same rule in two places).

## 6. The switch

**Decision**: two buttons, **EN** and **日本語**, side by side.

- The group is named "Language" / "言語". Each button has `aria-pressed`. A screen reader reads, for example, "Language,
  日本語, button, pressed". Each button has its own `lang`, so 日本語 is read with a Japanese voice.
- The chosen one is filled **and** underlined, so colour is not the only sign.
- After a click the focus stays on the button.

**Where**, measured in Edge with the real styles; the switch is 100 px wide:

| Width | Free space in the header | Decision |
|---|---|---|
| 375 px | about 36 px. With the switch the app name breaks into 3 lines and the header grows from 59 to 89 px | In the **phone menu**, directly below the name of the user: 2 taps |
| 768 px | enough, the header stays 56 px high | In the header, between the name and Log out: 1 click |
| 1280 px | enough | the same |
| Login page | – | On the card, at every width: 1 tap |

- The buttons are 40 px high. With 44 px the header would grow to 61 px.
- On the phone the menu stays open after a switch. The first focus in the menu is still "Home", as today.
- At each width exactly one switch is shown.

**Rejected**: one button that shows the other language (it is not clear which language is on); a flag (a flag is a country,
not a language).

## 7. The automatic check

**Decision**: two parts, **no new package**. Both read `ja.json`.

### Frontend: `frontend/scripts/texts.mjs`

`vite` is already installed and exports `parseSync`, which reads JSX. **Measured**: it reads all 59 files of
`frontend/src` without an error.

| Command | What it does |
|---|---|
| `npm run texts:check` | the check; it also runs by itself before every `npm run build` (`prebuild`) |
| `npm run texts:prove` | shows that the check and the translation work (below) |
| `npm run texts:list` | writes the list for the developer's review |

The check turns the question around: **every** text in the code is an error, unless it goes through `t`, `tm`, `tw` or
`mark`, or is in a short list of "not a text" (class names, paths, stored values such as `'New'`), with a reason. So a
text that somebody forgot is found too, not only a missing entry. It looks at:

- text in JSX, and the attributes `aria-label`, `title`, `placeholder`, `alt`, `data-label` and own ones such as `label` and
  `hint`; also the `value` that a page gives to `<Detail>`, checked where it is written
- `window.confirm`, constants and helper files, texts with `${...}`
- values shown directly: `.message` or the message of a field (`fields.email`) without `tm`; stage, role, source, industry, reason
  or activity type without `tw`
- a message (`error`, `loadError`, `x.message`, `fields.email`) that goes through `t` or `tw` instead of `tm`. One exception: the
  notice of `UserFormPage.jsx`, a text with its values (§2)
- something typed that goes through `t`, `tm` or `tw`, also as `personName(...)` or with a call such as `c.name.trim()`
- `t`, `tm` or `tw` where the stored English is needed: the value of `<input>`, `<select>`, `<option>` and `<textarea>`, a request,
  the first value of `useState`, and both sides of `===` and `!==`
- every `backLabel`: a plain text with its sentence in `BACK_SENTENCES` of `NoPermission.jsx`; without it the page would crash
- **marked constants**: `mark` needs an entry in `texts` or in `server`. A marked constant that is shown without `t` or `tm` is
  an error, also when another file imports it (for example `HIDDEN_ACCOUNT_SENTENCE`). Only `api.js:13` is an English message
  without `mark`: 015 does not change `api.js`, and the text reaches the pages only as `err.message`
- **direct imports**: a file that is not in "not yet" any more and imports `formatDate`, `formatDateTime` or `contactFullName`
  itself is an error, because its dates and names would stay English. Only `i18n/language.jsx` may import them

It also fails for: an entry that nobody uses, places that differ between English and Japanese, an empty Japanese text, the
same key twice, and one of the four forbidden words of FR-017.

**The list "not yet"** (phases 1 to 4) names **files**, not texts: 94 texts stand in more than one file, so "Cancel" has Japanese
while some pages still show it without `t`. A file in the list without any open text is an error, so the list only gets
shorter. The texts that are also messages of the server are a second, short part, open until phase 5.

### Backend: `backend/tests/test_texts.py`

A new test file, run with `uv run pytest tests/test_texts.py`, and part of the full suite. It runs at the stops of phases 1
to 5 and 7 (2, 3 and 4 change its "not yet" list); the full suite only in phase 6 and the final phase *(2026-12-29, developer)*.

- It reads the **code** of `backend/app` with Python's own `ast` and collects every text that looks like a sentence, also
  texts with numbers inside. A new message is therefore found without telling the test about it.
- A message may have only `{label}` and the places for numbers named in `NUMBER_PLACES`, because `tm` accepts nothing else (§3).
- Not collected, by a short list with reasons: comments, log lines, texts of the setup command, of the settings and of
  programming errors.
- It imports the fixed lists and compares them with `lists` **in both directions**. A new fixed list in the models that the
  test does not know makes it fail.
- It calls `rights_overview()` and compares every row name and word.
- Field labels come from the calls that build the length message.
- **Its list "not yet"** has four parts: **messages**, **fixed lists**, **field labels** and **the words of "Who can do what"**.
  An open entry that already has Japanese is an error, so each part only gets shorter:

| After phase | Messages | Fixed lists | Field labels | Words of "Who can do what" |
|---|---|---|---|---|
| 1 | open | all eight open | open | open |
| 2 | open | open, without `roles` | open | done |
| 3 | open | only `lost_reasons` and `activity_types` | open | done |
| 4 | open | done | open | done |
| 5 | done | done | done | done; the list "not yet" is deleted |

### Technical messages (FR-009)

`_field_message` in `errors.py` passes on Pydantic's own English messages. All request bodies, addresses and query values
were looked through:

| Message | Can a screen cause it? | Decision |
|---|---|---|
| "String should have at most 254 characters" | **Yes**: a login email that is too long | translated, with the number |
| "Input should be a valid string, unable to parse raw data as a unicode string" | **Yes**: a login email with half of a character pair | translated |
| "Input should be a valid string" | No: the pages always send text as text | `technical` |
| "Input should be a valid integer", two longer variants of it, and "Unable to parse input string as an integer, exceeded maximum size" | No: numbers come from choices, or the page checks the address first. For a very long number only the message at the top is shown | `technical` |
| "Input should be a valid boolean", and one variant | No: the pages send only true or false | `technical` |
| "Input should be a valid dictionary or object to extract fields from" | No: the pages always send an object | `technical` |
| "Input should be a finite number" | No: numbers as above, and `JSON.stringify` never writes NaN or Infinity | `technical` *(found 2026-12-30, T046)* |
| "JSON decode error" *(corrected 2026-12-30, T046: this is what FastAPI sends, not "Invalid JSON: ...")* | No: the pages always send correct JSON | `technical` |

The test gets these messages from Pydantic itself, for the kinds of fields that the request models have. A new kind of field
that the test does not know makes it fail. An entry in `technical` without a reason fails too.

### Proof (SC-002)

In memory, without changing a file, **each** entry is taken away once, and the check must name exactly that text:
`texts:prove` does it for screens, `test_texts.py` for messages and fixed lists. `texts:prove` also runs the check on small
samples with a forgotten text of each kind (also a marked constant that is shown without `t` or `tm`, and a finished file that
imports a date or name function directly), and tests the translation itself: numbers, a name "Won", a name "{count}", a
missing entry, the first language.

### The list for the developer (FR-020)

`npm run texts:list` writes **`specs/015-japanese/word-list.md`**: English and Japanese side by side, sorted by page, then
texts on several pages, messages of the server, fixed lists, and the technical messages with their reasons. It is
**committed**, because it shows what the developer approved (SC-007). It is written at the end of phase 5 and read while
phase 6 is built. Corrections are made in `ja.json` in phase 7, then it is written again. Nobody edits it by hand.

**Limits, said openly**: the check cannot know where every value comes from. In a few choices the shown value is only called
`option.name`, `s.name` or `r`. These places are named in the tasks and in the browser checks.

*(2026-12-30, after `/code-review`)* Accepted as known limits:

- `tw` with the wrong list is not found. The word stays English, so the look in the browser shows it.
- Not collected: a message of the server of one word without a full stop, a message joined with `+`, and a text in attributes such
  as `name`, `kind`, `type` or `role` of our own components.
- A translated word is found in a request when it stands in the call or in a `const` of the file, not when it is added to an object
  later (`body.role = tw(...)`).

**Rejected**: a test library for the frontend or a separate parser (not needed); searching with regular expressions (misses
texts over several lines).

## 8. The search (FR-014a)

**Decision**: `name_contains` does not change. `search.py` gets a second small helper for the names of a person, used only
by `contact_service.py` and `lead_service.py`. It is today's condition, **or** one more:

- today's condition, with the text exactly as today
- or: "First Last" or "Last First" contains the text, after each full-width space in it became a normal space

What this means:

- **Accounts and Opportunities** call only `name_contains`, so their results cannot change. The company of a Lead is also
  compared only as today.
- **A text without a space** finds exactly the same as today: it can only be inside one of the two names.
- **Without a first name**, the last name is found as today. The text has no space at its ends, so nothing extra is found.
- `%`, `_` and `/` are still normal characters, and no SQL is built from text.
- The rights come first (`visible_records`), and the order of the list stays.

The new tests are in a **new file**, `test_name_order_search.py`: both orders, both spaces, Contacts and Leads, without a
first name, a hidden record, `%` and `_`, the order of the list, Accounts and Opportunities unchanged. MySQL may already
treat both spaces as equal. So each test runs once **before** the change, and it is written down which ones were red.

**Rejected**: changing `name_contains` (changes four searches); a new column with the full name (a migration, FR-016).

## 9. The converted Lead (FR-014b)

**Decision**: a small component of its own for this link. It reads the Contact (endpoint 17) only when **all** of these are
true: the language is Japanese, and the link is available.

| Situation | What is shown |
|---|---|
| English | the name from the server, as today; no request |
| Japanese, during the request | 読み込み中… ("Loading…") |
| Japanese, answer is there | the link with 佐藤 健 |
| Japanese, request failed (also: not found, no right) | the link with the name from the server, no message |
| "Not available" | the Japanese words for it, no request |
| Switch to English during the request | at once the name from the server; a late answer changes nothing on the screen |
| Switch back to Japanese | the name that was already read; no second request |

An expired login goes to the login page, as with every request. The rest of the page does not wait for this request.

**Rejected**: turning the name of the server around (nobody can know where a name with several words is divided); a new
field in the answer (FR-016).

## 10. Long texts and line breaks

**Decision**: only small rules in `styles.css`, all for `:lang(ja)`, so English cannot change.

**Measured** with Japanese words at 375, 768 and 1280 px: no page scrolls sideways.

| Place | Found | Rule |
|---|---|---|
| "Who can do what" at 768 px | the role 営業マネージャー broke in the middle | table heads and badges stay on one line. Doing the same for the row names made the table scroll by 68 px, so they may wrap. They and the words in the cells wrap between phrases (`word-break: auto-phrase`, Edge and Chrome), because すべて broke in the middle *(2026-12-30, T020)* |
| Buttons on the board | "フェーズを変更…" broke in two lines | a short word: 移動… |
| Buttons, headings, labels | a break in the middle of a word | `word-break: keep-all`: a break only between words |
| Column heads of the board | fit in 140 px on one line | – |
| "商談 12件 · ¥120,000,000", "2026/12/25 期限切れ" | two lines, nothing covered | allowed |
| Labels on the phone cards (7rem) | fit; words of more than 7 characters wrap | short words |
| A very long user name at 768 px | wraps, as today without the switch | – |

Dates: the browser's own `ja-JP` format gives 2026/12/25 and 2026/12/22 10:00. Its short form writes 0:05 after midnight, so
`dates.js` names every part of the time and gets 00:05 *(measured 2026-12-30, T013)*. Amounts do not change. The places are checked with the real pages in the quickstart (B8).

**Rejected**: a smaller font in Japanese (hard to read).

## 11. How "no English text is different" is proved (SC-005)

1. **Compared by a script**: all texts in the frontend at commit `bfa7cda` (before any code of 015) against those after the
   last phase. Expected: only the sentences that were built from pieces (§1). They are a short list, and each one is compared
   by hand with its old pieces. The script is used once and is not part of the project; its result is written in tasks.md.
2. `git diff bfa7cda -- backend/app` shows only `search.py`, `contact_service.py` and `lead_service.py`. So no message of the
   server can be different.
3. All old tests pass, and `git diff bfa7cda -- backend/tests` shows only two new files.
4. A short look at the pages in English (B9).

**Rejected**: screenshots before and after (needs a package, and the data differs).

## 12. What does not fit the spec

- **Blocked storage** (Edge Cases: "the app works"). The language part works. But `getToken()` in `api.js` (001) reads the
  storage without `try / catch`, so the app already cannot start today when the browser blocks storage **completely**. This
  was found by reading the code, not tried. **Decided** *(2026-12-29, developer)*: 015 does not touch the login code. The edge
  case in spec.md now says that it is only about the language; with storage blocked completely the login of 001 does not
  work, as today.
