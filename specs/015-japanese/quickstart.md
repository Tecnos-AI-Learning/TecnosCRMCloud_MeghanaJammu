# Quickstart: Japanese Switch (015)

How to test and check 015. Commands for PowerShell 5.1, one per line. No migration and no new setting. Never open or print
`backend/.env`.

## 1. Tests

```powershell
cd backend
uv run pytest tests/test_texts.py
uv run pytest tests/test_name_order_search.py
uv run pytest
cd ..\frontend
npm run texts:check
npm run texts:prove
npm run build
npm run dev
```

Expected: every test passes, no old test file is changed, the check finds 0 texts without Japanese, the proof names every text
that was taken away, the frontend builds.

`uv run pytest` (the full suite) runs only at the end of phase 6, in the final phase, and after a fix that changes `backend/app`.
What runs at which stop is in [plan.md](./plan.md), Build order.

## 2. The word list, before the browser checks

```powershell
cd frontend
npm run texts:list
```

The list is written at the end of phase 5; you read it while phase 6 is built. Read `specs/015-japanese/word-list.md`. Tell the
corrections; they are made in `frontend/src/i18n/ja.json` in phase 7, and the list is written again. The browser checks start only when you have approved it (US5-4, SC-007).

## 3. Data for the checks

The users of [005 quickstart, section 3](../005-roles-access/quickstart.md): **Ken** (Sales Rep), **Mari** (Sales Manager),
**Sato** (CEO), **Aiko** (Administrator). Only invented names. As Ken, once
(5 as Taro, a Sales Rep of another team):

1. A Contact and a Lead, both first name 健, last name 佐藤; the Contact with an email (for the duplicate warning), the Lead with
   the company "Won".
2. A Contact and a Lead with only the last name 鈴木.
3. An Account named "Other", with one Activity of each type.
4. Two more Leads, converted, each with a new Contact 健 佐藤. As Aiko, give the Contact of the **second** one to Taro.
5. As Taro, a Contact and a Lead with the first name 一郎 and the last name 田中.
6. On the Account "Other", two Opportunities: an open one with the amount 1200000, and a closed one, marked as Lost with a reason
   and a note (for its reason on the page and for the question for Reopen).
7. A Lead marked as Not a fit, with a reason and a note (the same for a Lead).

## 4. Browser checks

These are the complete checks of phase 8. The short looks at the end of phases 1 to 6 (at most 5 points each) are in tasks.md.

- **B1 First language** (one width): open a private window → the language of the browser's settings. In the browser settings,
  put Japanese first, then English first with Japanese second; each time open a new private window → Japanese, then
  English. With Japanese first, choose "EN" and load the page again → English. *(US1-6, US1-8)*
- **B2 The switch**: on the login page type an email and a password, choose 日本語 → all Japanese at once, both fields are still
  filled. Log in → Japanese. Switch on two other pages → same page, no new login. Load the page again, log out, close and
  open the browser → the same language. In DevTools, `<html lang>` is `ja` or `en`, right after each switch. *(US1-1, 1-2, 1-3,
  1-7)*
- **B3 Keyboard and phone**: reach the switch with Tab, press Enter, then Space on the other one → it changes, the focus stays.
  With the screen reader of Windows (Narrator): it says which one is chosen. At 375 px: the header is one row, menu
  → switch, 2 taps, the menu stays open. *(US1-4, 1-5)*
- **B4 All pages in Japanese**: as **Aiko** open every page of the menu, every record page, form and question, the Users pages
  and "Who can do what"; no English except the app name, CEO, EN and JST. Look also at tooltips, empty lists (search for
  "zzz") and the choices in the forms. As **Ken**, **Mari** and **Sato** open each menu entry and one record of each kind; also
  `/users` by address (no permission) and `/accounts/999999` (not found). On the way:
  1. "Other" and "Won" stay as typed, also in the question for deleting "Other" (choose Cancel).
  2. "Email" as a field is メールアドレス; as an activity type and as a Lead source it has the word that fits.
  3. Dates, times and amounts look like 2026/12/25, 2026/12/22 10:00 JST and ¥1,200,000.
  4. Save a Lead with a stage and a source in Japanese, switch to English → the English words.

  *(US2-1 to 2-7, SC-001)*
- **B5 Names**: in Japanese 佐藤 健 in both lists, as a heading, in the question for deleting, in the "Deleting ..." bar, on the
  Convert page and in the duplicate warning (new Contact with the same email). 鈴木 without an extra space. The forms and the
  full name of a user are as before. Search in Contacts and in Leads for 佐藤 健, 健 佐藤, and both with a full-width space → found
  every time, in English too. As Ken, search for 田中 一郎 → nothing; as Taro → found. *(US2-10 to 2-14, US3-5)*
- **B6 Converted Lead** (Network tab open): the first converted Lead in English → no request for the Contact. Switch → 佐藤 健.
  Switch twice more → no new request. In DevTools block the address `*/api/contacts/*`, load the page again → 健 佐藤 as a link,
  no error message. The second converted Lead as Ken → the words for "Not available", no request for the Contact. With
  `npm run dev`, React sends the first request twice; this is normal. *(US2-15 to 2-17)*
- **B7 Messages and switching**, each time switch and look: the messages stay and change their language.
  1. Login with a wrong password. As Aiko, set a new password for Ken; Ken's next click goes to the login page with a message.
  2. A Contact form with an empty last name, a wrong email and a phone of 300 characters: message at the top and next to the
     fields, with the same number; everything typed stays, nothing is saved.
  3. An Activity without a text and with a next action of 300 characters: a message next to each of the two fields.
  4. Stop the backend and save → the general message. Start it again and save → works.
  5. Delete a Contact and switch during the 5 seconds → the time runs on; "Undo" works. Again without "Undo" → one DELETE in the
     Network tab.
  6. **Two tabs**: in the first open the question for Lost with a reason and a note; switch in the second → the question is open,
     in the new language, with both. The same with a half-filled Lead form with messages, and with an open question for Not a
     fit and for Reopen.

  *(US3-1 to 3-3, 3-6, US4-1 to 4-6, SC-003)*
- **B8 Three widths** in Japanese, at 375, 768 and 1280 px: every page once. Nothing is cut off or covered, no button leaves its
  place, the page does not scroll sideways. Look closely at: "Who can do what" at 768, the cards and buttons of the board, the
  labels on the phone cards, the buttons of the record pages, the header with a long user name. *(US2-8, SC-006)*
- **B9 English**: every page once in English, at one width → as before. *(US2-9, SC-005)*

B4 and B8 can be done in one round as Aiko: open a page, look at the words, then change the width.

## 5. Coverage

**T** = pytest, **P** = `npm run texts:prove`, **C** = `npm run texts:check`, **B** = check above.

| Spec item | Automatic | Manual |
|---|---|---|
| US1-1, 1-2, 1-3, 1-7 | – | B2 |
| US1-4, 1-5 | – | B3 |
| US1-6, 1-8 | P (the rule) | B1 |
| US2-1, 2-2, 2-4 | C, T `test_texts.py` | B4 |
| US2-3 | – | B4 |
| US2-5, 2-6 | P (a name "Won") | B4 |
| US2-7 | P | B4 |
| US2-8 | – | B8 |
| US2-9 | comparison of research §11 | B9 |
| US2-10, 2-11, 2-12 | P (order, no first name) | B5 |
| US2-13, 2-14 | T `test_name_order_search.py` | B5 |
| US2-15, 2-16, 2-17 | – | B6 |
| US3-1, 3-2, 3-3, 3-6 | C, T `test_texts.py` | B7 |
| US3-4 | P (15, another number, "1,000") | B7 |
| US3-5 | P | B4, B5 |
| US4-1 to 4-6 | – | B7 |
| US5-1, 5-2 | C, P, T `test_texts.py` | – |
| US5-3 | P (a missing entry) | – |
| US5-4 | – | section 2 |
| US5-5, 5-6 | T `test_texts.py` | – |
| Edge case: the language cannot be remembered, or the value is unknown | P (the rule) | – (storage blocked completely: the login of 001 does not work, as today; not part of 015) |
| Edge cases: answer after a switch | – | B6 |
| Edge cases: another user, browser's own question | – | B2, B4 |
| FR-015, FR-016, SC-005 | full suite, comparison and `git diff` of research §11 | B9 |
| FR-017 (forbidden words) | C | section 2 |
| FR-019, SC-002 | C, P, T `test_texts.py` | – |
| FR-020, SC-007 | – | section 2 |
| FR-021 | C runs with every build; [contracts/texts.md](./contracts/texts.md) | – |
| SC-001 | C | B4 |
| SC-003, SC-004 | – | B2, B3, B7 |
| SC-006 | – | B8 |
