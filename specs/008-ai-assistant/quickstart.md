# Quickstart: AI Assistant (008)

Commands for PowerShell 5.1, one per line. No migration. One new package (`uv sync` after phase 1). Never open or print `backend/.env` in a chat or in
a screenshot. **Only invented data may be sent to the AI.**

## 1. Tests

```powershell
cd backend
uv sync
uv run pytest tests/test_ai_summary.py tests/test_ai_permissions.py tests/test_ai_failures.py tests/test_ai_waiting.py tests/test_ai_settings.py
uv run pytest tests/test_ai_note.py
uv run pytest tests/test_texts.py tests/test_access_rules.py
cd ..\frontend
npm test
npm run texts:check
npm run texts:list
npm run build
```

The full suite (`uv run pytest`) runs once at the end of each phase that changed `backend/app` (1, 2 and 3), and once more in phase 4 after the fixes. Never two pytest runs at the same
time. No test needs a key or the internet.

## 2. The key (you do this by yourself)

1. In the Anthropic Console, buy credits (at least $5) if there are none. Use a key that belongs to **one workspace**.
2. Open `backend/.env` in VS Code and add the line `AI_API_KEY=` with your key directly after it. The name must be exactly `AI_API_KEY`. If your key is there under
   another name, rename it. `AI_MODEL` and `AI_EFFORT` can be left out. Do not write `AI_MODEL=` with nothing after it: then the app does not start (D31).
3. Save, stop the backend with Ctrl+C and start it again: `uv run uvicorn app.main:app --reload`.
4. Load the page in the browser again (F5). The button "Prepare me for a visit" is there.

**Without a key**: put a `#` in front of the line, restart the backend, F5. Take the `#` away after check A1.

## 3. The stand-in for the AI

Slow, failed and wrong answers cannot be caused with the real AI. So a start script gives prepared answers (D29). It needs no key, costs nothing and sends nothing. It is not part of the app,
it uses an invented key and never your real one, and only this PC can reach it.

```powershell
cd backend
uv run python -m tests.manual_ai
```

Stop the normal backend first: both use port 8000. The data is your normal data. The stand-in looks for a word in the **rough note**, or for a summary in the **text of the
newest Activity**. So log an Activity with this text to choose the next answer. Words can be combined.

| Word | Answer |
|---|---|
| none | a short summary; for a note nothing |
| `[slow]` | the answer comes after 10 seconds |
| `[never]` | no answer |
| `[fail]` | the AI fails at once |
| `[html]` | a summary with `<b>`, `<script>` and a web address in its texts |
| `[long]` | a very long summary, also with one very long word |
| `[full]` | note: Visit, yesterday, "Visited Tanaka. Wants a new quote.", "Call Tanaka", due in 8 days |
| `[second]` | note: Email, 2 days ago, "Second text.", "Second action", due in 9 days |
| `[bad]` | note: an unknown type, tomorrow, 4,001 characters, "Call Tanaka", due in 8 days |
| `[bad2]` | as `[full]`, but the next action has 256 characters |
| `[early]` | as `[full]`, but the due date is 3 days ago |
| `[nodate]` | as `[full]`, also "Call Tanaka", but without a due date |
| `[onlydate]` | note: only a due date, in 12 days |

With `--calls-left 2` at the end of the command, each user has only 2 calls. Without it, the stand-in has no limit: its calls never use up the 20 of the real app.

## 4. Data for the checks

People: **Aiko** (Administrator), **Mari** (Sales Manager), **Ken** and **Rin** (Sales Reps of Mari), **Taro** (Sales Rep of another team), **Sato** (CEO). "Ken Opportunity" is on
"Taro Account", which Ken cannot see. Once, on the day of the checks after phase 1 (the dates must fit this day):

| # | Person | Make |
|---|---|---|
| 1 | Ken | Account "Checkup Foods", description "Invented company. Wants a new lunch menu." Contact "Hana Mori", job title "Head of Purchasing", on it. |
| 2 | Ken | Opportunity "Checkup Deal" on "Checkup Foods", stage Proposal, amount 1500000, expected close date next month |
| 3 | Ken | on "Checkup Deal" the five Activities below |
| 4 | Ken | Account "Stand-in Foods" and on it the Opportunity "Stand-in Deal", without Activities. Its own Account, so that words such as "[fail]" never get into a summary of the real AI. |
| 5 | Ken | Opportunity "Lost Check" on "Checkup Foods", then "Lost" with a reason and a note |
| 6 | Ken | on the Account "Checkup Foods" itself: Activity Call, 4 days ago, "Asked about parking.", next action "Send the parking map", due in 5 days |
| 7 | Aiko | on "Checkup Foods": Opportunity "Secret Deal" with an Activity, next action "Secret step", due today; Contact "Secret Person". Then change the owner of both to Taro. |

| Date | Type | Text | Next action | Due date |
|---|---|---|---|---|
| 10 days ago | Visit | Showed our lunch menu. They liked the soup. | Send the price list | yesterday |
| 5 days ago | Call | They want to see the kitchen. | Book the test kitchen | today |
| 3 days ago | Email | Sent the first menu. | Show the new menu | in 7 days |
| 2 days ago | Note | Budget is decided in February. | | |
| yesterday | Call | Asked for the floor plan. | Ask for the floor plan | in 3 days; then press "Done" |

## 5. Checks after phase 1: the Opportunity

"Real" = normal backend with your key. "Stand-in" = section 3. The button is always "Prepare me for a visit".

The checks of sections 5 to 7 are in short rounds. Each round has one kind of AI, so the backend is started once for each round. **Keep the order inside a round**: some checks need the newest Activity of
the one before. The rights of every person were compared with `backend/app/permissions.py`: Mari may delete and change the records of Ken (her team), Aiko may do everything with every record, Ken may
not delete an Opportunity or change its owner, Sato may only read.

### Round 1: no key (section 2, "Without a key"), Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| A1 | no key | Ken | Open "Checkup Deal". | No AI button. Everything else works. |

### Round 2: real, Ken, at the end the three others

Take the `#` away again first and restart.

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| A2 | real | Ken | F12, Network. Open "Checkup Deal", wait, then press the button. | Before the press no `visit-summary`. Then the four parts in order, "Made by AI. Please check.", and under "Open next actions" the line "Listed from the Activities, not made by AI." |
| A3 | real | Ken | Look at "Open next actions" of A2. | "Send the price list" (Late), "Book the test kitchen", "Show the new menu", in this order. "Ask for the floor plan" is not there. No invented fact. |
| A4 | real | Ken | F5. Press the button, then open another page and come back. | Both times the summary is gone and the button is there. |
| A5 | real | Ken | "Lost Check", press. Then "Stand-in Deal", press. | "Lost Check": the lost reason is in the summary. "Stand-in Deal": "No Activities yet." and "No open next actions." |
| A7 | real | Ken | "Ken Opportunity", press. | A summary. Nothing about "Taro Account", and no words that something is hidden or missing. |
| A6 | real | Mari, Sato, Aiko | Each: "Checkup Deal", press. | Each gets a summary. |

### Round 3: stand-in, Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| A8 | stand-in | Ken | "Stand-in Deal": press. Log an Activity "[fail]", press. | The old summary stays. Directly above the button: "The AI could not answer. Please try again." with "Try again". Ken is still logged in. |
| A9 | stand-in | Ken | Log an Activity "ok" and press "Try again". | The message is gone, a new summary is there. |
| A10 | stand-in | Ken | Log "[fail]", F5, press. | Only the message. No part of a summary. |
| A11 | stand-in | Ken | Log "[slow]" with the next action "Test step", due tomorrow. Press twice quickly. While waiting: scroll, log an Activity, press "Done" on one. | One request in Network. "The AI is working…". All of it works. Then the summary comes, and nothing jumps. |
| A12 | stand-in | Ken | Log "[slow]", press, open "Checkup Deal" at once and wait 15 seconds. Again, but log out. | Nothing appears on the other page or on the login page. |

### Round 4: stand-in, first Mari, then Ken, at the end Aiko in another browser

A13 needs the Activity "[slow]" of A12.

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| A13 | stand-in | Mari | "Stand-in Deal" (newest Activity "[slow]"): press, then "Delete", wait 3 seconds, "Undo". Wait 15 seconds. | While "Undo" is there, the button cannot be used. No summary comes. Then the button works. |
| A14 | stand-in | Ken | Log "[never]", press, look at the clock. | The message comes between 28 and 30 seconds. |
| A15 | stand-in | Ken | Log "[html]" with the next action `<b>Call</b> https://example.com`, due tomorrow, press. | All of it is plain text. Nothing is bold, no link. |
| A17 | stand-in | Ken | Log an Activity with more than 1,000 characters, press. | "This record has a lot of data. Some of it was not read for this summary." It was not there in A2. |
| A16 | stand-in | Ken, Aiko | Ken opens "Stand-in Deal". In another browser Aiko changes its owner to Taro. Ken presses. Then Aiko gives it back to Ken. | "The requested item was not found." directly above the button. The page stays. |

## 6. Checks after phase 2: the Account

### Round 5: real, first Mari, then Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| B1 | real | Mari | "Checkup Foods", press. | The same button, parts and hint. The open next actions of all visible deals together, each with the name of its Opportunity, and "Send the parking map" of the Account without such a name. Nothing of "Secret Deal" and "Secret Person". |
| B2 | real | Ken | The same. | The same. Also no hint that something is hidden. |
| B3 | real | Ken | New Account "Empty Check" with only a name, press. | A summary with "No Activities yet." and "No open next actions." |

### Round 6: stand-in, Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| B4 | stand-in | Ken | On the Account "Stand-in Foods" log an Activity "[fail]", press. Log "ok", press "Try again". | As A8 and A9. |
| B5 | stand-in | Ken | Open a Contact and a Lead. | No AI button. |
| B6 | stand-in | Ken | F12, Network. App in English: on the Account "Stand-in Foods" press. Switch to Japanese. Switch back to English. Switch to Japanese again and press. | In Japanese the hint 「この要約は、言語を切り替える前に作成されたものです。新しく作成するには、もう一度ボタンを押してください。」 is there, the text of the AI stays English, and no request goes out. Back in English the hint is gone. The last press gives a new Japanese summary without the hint. |

## 7. Checks after phase 3: the rough note

Always "Log activity" on "Stand-in Deal", if nothing else is said. The button is "Fill in with AI".

### Round 7: stand-in, Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C1 | stand-in | Ken | "Log activity". Type a text, "Save". | "Rough note" is above the other fields, the focus was in "Text", the due date was empty. Saved as before. |
| C2 | stand-in | Ken | Note "[full]", press. | Five fields filled in: Visit, yesterday, the text, "Call Tanaka", in 8 days. Directly above the button: "The form was filled in. Made by AI. Please check." The note is still there. Nothing is in the list. |
| C3 | stand-in | Ken | Go on: change the text, "Save". Again "[full]", then "Cancel". | The first is saved with his text, logged by Ken, without the note. The second is not saved. |
| C4 | stand-in | Ken | A new form each: "[bad]", "[bad2]", "[early]". | No error. "[bad]": only next action and due date. "[bad2]": type, date, text. "[early]": all but the due date. |
| C5 | stand-in | Ken | Type a text, "[full]", press. New form: "[slow] [full]", press, then type a text while waiting. | Both times his text stays, the other four are filled in, no question. |

### Round 8: stand-in, Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C6 | stand-in | Ken | "[full]", press. Correct the text. Note "[second]", press. Then make the text empty, press. | First his text stays and four fields are new. Then the text is "Second text." too. |
| C7 | stand-in | Ken | Type a next action "Something" and due date 2 days ago, "[full]", press. | His due date stays, the date stays today, type and text are filled in. |
| C8 | stand-in | Ken | Type only the next action "Send the quote", "[full]", press, "Save". New form: type the next action "Call Tanaka", "[full]", press. | The next action stays, the due date stays empty. "Save" asks for the due date. The second time the due date is empty too. |
| C18 | stand-in | Ken | "[second]", press. Then "[nodate]", press, "Save". New form: "[full]", press, then "[nodate]", press. New form: "[full]", press, change the due date to in 10 days, "[nodate]", press. | First the next action is "Call Tanaka" and the due date is empty; "Save" asks for the due date. Second: the next action is "Call Tanaka" again, and the due date is empty. Third: his due date stays. Never an error after the AI button. |
| C19 | stand-in | Ken | New form: "[full]", press, then "[onlydate]", press. Then note "[fail]", press. | "Call Tanaka" and the due date in 8 days stay. Directly above the button: "The AI did not change the form. …" and "Made by AI. Please check." After "[fail]": "The AI could not answer. Please try again." with "Try again", and still "Made by AI. Please check." All values stay. |

### Round 9: stand-in, Ken

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C9 | stand-in | Ken | No note, press. Only spaces, press. Run `Set-Clipboard ("a" * 2001)`, paste it as the note, press. | "Rough note is required." twice, then "Rough note must be at most 2,000 characters.", each at the note. |
| C10 | stand-in | Ken | Note "hello", press. New form: choose Email and the date 3 days ago, type a text, a next action and a due date, "[full]", press. | Both times "The AI did not change the form. …", directly above the button, without "Made by AI. Please check." |
| C11 | stand-in | Ken | Type a text, note "[fail]", press. Fill in the rest by hand, "Save". | The message with "Try again" directly above the button. Note and text stay. It is saved. |
| C12 | stand-in | Ken | "[slow] [full]", press, "Cancel", open the form again, wait 15 seconds. | The new form stays empty, its button works. |
| C13 | stand-in | Ken | "[slow] [full]", press, "Save" at once with an empty text. Wait 15 seconds, then press the AI button. | "Text is required." The late answer changes nothing. "The AI is working…" was gone at once. The button works again. |

### Round 10: stand-in, Mari, then Aiko, then Sato

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C14 | stand-in | Mari | Text "abc", note "[slow] [full]", press, then "Delete" of the record, "Undo". Wait 15 seconds. | Note and text are there, nothing else was filled in, the button works. |
| C15 | stand-in | Mari, Aiko, Sato | Each opens "Stand-in Deal". Mari and Aiko use "[full]". | It works for Mari and Aiko. Sato has no "Log activity" and no rough note. |

### Round 11: stand-in with `--calls-left 2`, Ken, then Mari

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C17 | stand-in, `--calls-left 2` | Ken, Mari | Ken: one summary, one "[full]", then the summary again and "[full]" again. Then Mari: a summary. | The third and fourth: "You can use the AI 20 times per hour. Please try again later.", each directly above its button. Mari's works. |

### Round 12: real, Ken

On "Checkup Deal", because the real AI is asked.

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| C16 | real | Ken | Note "visited tanaka yesterday, wants new quote, call him next friday". | Visit, yesterday, a clean English text, a next action, the Friday of next week. |

## 8. Last checks (phase 4)

Two rounds: first the stand-in with D1, D3, D5, D6, D7. Then the real AI with D2 and D4, and D8 at the very end, because it changes the key. The 12 checks of "The real AI" are done earlier in phase 4,
because they decide between `low` and `medium`.

The newest Activity decides the answer for a summary. So D3 and D5 to D7 say which Activity to log on "Stand-in Deal" **before** each summary. The words for the form go into the rough note.

| # | AI | Person | Steps | Expected |
|---|---|---|---|---|
| D1 | stand-in | Ken | Read the 008 texts in `specs/015-japanese/word-list.md` first. In Japanese: C2, C4 and A8. | All texts of the app are Japanese. |
| D2 | real | Ken | In English a summary of "Checkup Deal". Switch to Japanese. Press again. | After the switch no request; the AI's text stays English, next actions stay as typed; titles, hints, dates and "Late" (期限超過) are Japanese, and the hint 「この要約は、言語を切り替える前に作成されたものです。…」 is there (D33). The new summary is Japanese, next actions as typed, without this hint. |
| D3 | stand-in | Ken | In English: note "[full]", press, switch the language. "[fail]", press, switch. "Cancel". Then log an Activity "[slow]", press the summary button and switch while waiting. | Messages change, note and values stay. The summary comes in the language of the press, at once with the hint that it was made before the switch (D33). |
| D4 | real | Ken | App in English, a Japanese note: 「昨日田中さんを訪問。新しい見積が欲しいとのこと。来週の金曜日に電話する。」 | Text and next action are Japanese, the type is "Visit". |
| D5 | stand-in | Ken | Log an Activity "[long]", press the summary button. Look at the summary and at the form with a long note at 375, 768 and 1280 px, in both languages. Then log "[fail]", press, and look at the message in the same way. | Nothing scrolls sideways, everything can be read and used. |
| D6 | stand-in | Ken | Keyboard only. Log an Activity "ok", press the summary button. Log "[fail]", press. Log "ok", press "Try again". Then the form: note "[full]", "Fill in with AI". | Every button can be reached. The focus is always visible, also after "Try again", an answer and a failure. |
| D7 | stand-in | Ken | Narrator (Ctrl + Windows + Enter), app in English. Log an Activity "[fail]", press the summary button (a failure). Form: note "[full]", press (a filled form), "Cancel". Log "ok", press the summary button (a summary), then switch the app to Japanese and read the summary. | Start, end and failure are read once each. The three AI parts are read as English, the next actions as other text. |
| D8 | real | Ken | Change the last letter of the key, restart, press. Then the right key and the Wi-Fi off, press. | The message both times. Still logged in. |

### The real AI (SC-005, SC-006)

Write a line for each. Measure with `AI_EFFORT=medium`. **First the 6 summaries, then the 6 notes**, because the Activities saved from the notes would change the summary of "Checkup Deal". If more than
one is too slow: delete the 6 Activities of the notes, set `low`, restart and do all of them again in the same order.

**6 summaries**: English and Japanese each for "Checkup Deal", "Lost Check" and the Account "Checkup Foods". Good when 5 of 6 come within 20 seconds and **all 6** have no
invented fact, name, date or amount. Take a screenshot of a good one for the demo (D14).

**6 notes**, on "Checkup Deal". Good when 5 of 6 need at most one correction and each is saved within 60 seconds after the form opened.

| # | Note |
|---|---|
| 1 | visited hana yesterday, liked the soup, send new price list by monday |
| 2 | called, nobody there, try again tomorrow |
| 3 | mail from hana today: budget ok, meeting january 15 |
| 4 | 昨日訪問。スープが好評。来週の月曜日までに価格表を送る。 |
| 5 | 今日電話した。担当者は休み。明日もう一度電話する。 |
| 6 | メモ：予算は2月に決まるとのこと。 |

### Clean up

As Mari (a Sales Rep may not delete an Account or Opportunity): delete "Checkup Deal", "Stand-in Deal", "Lost Check", then the Accounts "Stand-in Foods" and "Empty Check". As Aiko: "Secret Deal", "Secret Person", then "Hana Mori" and "Checkup Foods".

## 9. Coverage: every scenario

"pytest" and the checks of the developer count (constitution, principle V). Node tests and checks in headless Edge are extra and are not in this table.
There are 73 scenarios. S = `test_ai_summary.py`, P = `test_ai_permissions.py`, N = `test_ai_note.py`, F = `test_ai_failures.py`, W = `test_ai_waiting.py`, K = `test_ai_settings.py`.

| Scenario | pytest | By hand | | Scenario | pytest | By hand |
|---|---|---|---|---|---|---|
| US1-1 | S | A2 | | US4-8 | | C5 |
| US1-2 | | A2 | | US4-9 | | C6 |
| US1-3 | S | | | US4-10 | N | C9 |
| US1-4 | S | A3 | | US4-11 | N (no value) | C10 |
| US1-5 | S | A3 | | US4-12 | P | C15 |
| US1-6 | S | A5 | | US4-13 | P | |
| US1-7 | S | A17 | | US4-14 | P | C15 |
| US1-8 | | A4 | | US4-15 | | C1 |
| US1-9 | | A8, A9 | | US4-16 | | C7 |
| US1-10 | S | A5 | | US4-17 | | C8 |
| US1-11 | | A15 | | US5-1 | F | A14 |
| US2-1 | P | A6 | | US5-2 | F | A8, D8 |
| US2-2 | P | | | US5-3 | | A9 |
| US2-3 | P | | | US5-4 | | C11 |
| US2-4 | P | A7 | | US5-5 | K | A1 |
| US2-5 | P | B2 | | US5-6 | F | C17 |
| US2-6 | P | B1, B2 | | US5-7 | F | |
| US2-7 | P | | | US5-8 | F | |
| US2-8 | P | | | US5-9 | F | |
| US2-9 | P | A16 | | US5-10 | | A11 |
| US2-10 | P | | | US5-11 | | A11 |
| US2-11 | S | A7 | | US5-12 | | A12 |
| US3-1 | | B1, B4 | | US5-13 | | C12, C13 |
| US3-2 | S | B1 | | US5-14 | | A13, C14 |
| US3-3 | S | | | US5-15 | W | |
| US3-4 | S | B1, B3 | | US5-16 | F | |
| US3-5 | | B5 | | US5-17 | F | A10 |
| US4-1 | | C1 | | US5-18 | | A8, C2, C11 |
| US4-2 | N (values) | C2 | | US6-1 | S (language sent) | D1, D2 |
| US4-3 | | C3 | | US6-2 | | B6, D2 |
| US4-4 | | C3 | | US6-3 | | D3 |
| US4-5 | N (single values) | C4 | | US6-4 | | D3 |
| US4-6 | N | | | US6-5 | N (type stored) | D4 |
| US4-7 | N | | | US6-6 | | D5 |
| US4-18 | | C18 | | US6-7 | | D6 |
| US4-19 | | C19 | | US6-8, US6-9 | | D7 |

SC-001 to SC-003: P, S, N, F. SC-004: F, A8, A14, C11. SC-005, SC-006: section 8, with a first look in A2 and C16. SC-007: W, and measured by VS Code in phase 4. SC-008: D1 to D6. SC-009: the full
suite; the second safety (research §21) lets no test reach the internet.
