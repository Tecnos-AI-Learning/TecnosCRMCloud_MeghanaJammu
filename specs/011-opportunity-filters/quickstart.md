# Quickstart: Opportunity Filters and Sorting (011)

Commands for PowerShell 5.1, one per line. No migration, no new setting. Never open or print `backend/.env`.

Every step says who does it:

- **[Developer]**: the "written manual browser check" of constitution V. Every scenario has one. Short rounds with real data and the real
  backend: about 14 minutes in phase 1, 13 in phase 2, 10 in phase 3 and 10 in phase 4. The data of section 2 is made once, before the round
  of phase 1 (about 5 minutes).
- **[VS Code]**: **extra** checks, as in 013. They do not count for constitution V *(2026-12-30, developer)*. The built page in headless Edge
  with invented answers: no login, no real backend, nothing is written into the database. The invented records are those of section 2 (K1 to
  K7, R1, R2), with others where a step names them.

## 1. Tests

```powershell
cd frontend
npm test
npm run texts:check
npm run texts:prove
npm run texts:list
npm run build
cd ..\backend
uv run pytest tests/test_amount_cases.py
uv run pytest tests/test_texts.py
uv run pytest
```

Expected: every test passes, and `npm test` does **not** say "tests 0". The full `uv run pytest` runs only once, in phase 4.

## 2. Data for the checks

People ([005 quickstart, section 3](../005-roles-access/quickstart.md)): **Ken** and **Rin** (Sales Reps, manager Mari), **Mari** (Sales Manager), **Taro** (Sales
Rep of another team), **Sato** (CEO, only reads), **Aiko** (my own administrator login). "Ken Opportunity" is on "Taro Account", which Ken cannot see.
In the scenarios of the spec, Mari is called "Mori" and Rin is called "Yui". Rin was made for 013
([013 quickstart, section 2](../013-activities-page/quickstart.md)). That section allows to make Rin inactive afterwards, so first check as Aiko that Rin is
**active**: ユーザー → Rin; if not, 編集 → 有効化.

The backend must be running. A window asks for the password. Never write a password into this file or into a script.

**Run this once in a new PowerShell window** (it stays open for all steps):

```powershell
function Open-Crm($email) { $l = Get-Credential -UserName $email -Message "Password of $email"; $b = @{ email = $l.UserName; password = $l.GetNetworkCredential().Password } | ConvertTo-Json; $a = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/auth/login" -ContentType "application/json" -Body $b; $script:h = @{ Authorization = "Bearer " + $a.access_token } }
function Send-Crm($path, $body) { Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api$path" -Headers $script:h -ContentType "application/json" -Body ($body | ConvertTo-Json) }
function New-Deal($name, $account, $stage, $amount, $days) { $null = Send-Crm "/opportunities" @{ name = $name; account_id = $account.id; stage = $stage; amount = $amount; expected_close_date = (Get-Date).AddDays($days).ToString("yyyy-MM-dd") } }
```

**Ken** (change the email if yours is another one):

```powershell
Open-Crm "ken@example.com"
$kobe = Send-Crm "/accounts" @{ name = "Filter Kobe" }
$osaka = Send-Crm "/accounts" @{ name = "Filter Osaka" }
New-Deal "Filter K1 kobe" $kobe "Negotiation" 999999 10
New-Deal "Filter K2 kobe" $kobe "Negotiation" 1000000 20
New-Deal "Filter K3 kobe" $kobe "Proposal" 2000000 30
New-Deal "Filter K4" $osaka "Negotiation" 2000001 20
New-Deal "Filter K5" $osaka "Proposal" $null -5
New-Deal "Filter K6" $osaka "Proposal" 1000000 -3
New-Deal "Filter K7" $osaka "Discovery" 0 40
```

**The empty list** (US1-9), before the script for Rin and only when Rin has no 商談 yet: as Rin in the browser, 商談 → 一覧で表示 → 商談はまだありません。 as today, no
number. (Rin has a 商談 already: leave it out; A6 checks it too.)

**Rin**:

```powershell
Open-Crm "rin@example.com"
$nagoya = Send-Crm "/accounts" @{ name = "Filter Nagoya" }
New-Deal "Filter R1 kobe" $nagoya "Proposal" 1000000 -4
New-Deal "Filter R2" $nagoya "New" $null 15
```

Then in the browser, as Ken: 商談 → "Filter K7" → 受注に変更, and confirm. So one is closed.

## 3. Phase 1: the list

### [Developer], in Japanese, about 14 minutes

All on 商談 → 一覧で表示. "Search Filter" = 商談名で検索 "Filter", 検索.

- **A1 [Developer] As before** (Mari, 1 minute): the list opens with 完了予定日が早い順 and すべてのフェーズ, 絞り込み is closed, the search is empty. Search Filter → 商談9件
  above the table: K5, R1, K6, K1, R2, K2, K4, K3, and K7 (受注) last.
- **A2 [Developer] Stage and order** (Mari, Search Filter, 2 minutes):
  - フェーズ 交渉 and 並べ替え 金額が高い順 → K4, K2, K1; 商談3件.
  - 絞り込みをクリア → 9 again; the order and the search stay; the focus ring is on 絞り込み.
  - Now all nine in 金額が高い順 → K4, K3, R1, K6, K2, K1, K5, R2, K7.
- **A3 [Developer] Filters** (Mari, Search Filter, 完了予定日が早い順, 2 minutes):
  - 絞り込み, 所有者 Ken, 期限切れのみ → K5, K6; the button says 絞り込み（2）, also closed.
  - Clear. 金額（下限・円） `1,000,000`, 金額（上限・円） `２００００００`, Tab → R1, K6, K2, K3; 絞り込み（1）.
  - 受注 in addition → 条件に一致する商談はありません。 with 絞り込みをクリア, no table, no number.
  - Search "zzz", the filters stay → only 検索に一致するデータはありません。 with 検索をクリア, no number. 検索をクリア → all 商談 are searched again, and the filters
    are still chosen.
- **A4 [Developer] Choices, dates and roles** (4 minutes):
  - Mari: 絞り込みをクリア. 所有者 Ken, then search "Filter R" → 条件に一致する商談はありません。, and Ken is still chosen by name. クリア next to the search →
    Ken's are back.
  - Mari: 絞り込みをクリア, Search Filter again. 完了予定日（開始） = the date of K1, 完了予定日（終了） = the date of K2 → K1, R2, K2, K4; 商談4件.
  - Mari: 絞り込みをクリア. Search "kobe" with フェーズ 提案 → only names with "kobe" in 提案, among them R1 and K3. クリア next to the search → 提案 is
    still chosen, and only 提案 is shown.
  - Ken, 会社: no "Taro Account" and no 会社を表示できません. Choose "Filter Kobe" → "Ken Opportunity" is not there.
  - Sato and Aiko: the same controls, with names from all teams.
- **A5 [Developer] Wrong input and the finished press** (Mari, the list opened again, Search Filter, 絞り込み open, 3 minutes):
  - 金額（下限・円） `1.5`, Enter → 金額は0以上の整数（円）で入力してください。 at the field, nothing is filtered.
  - 金額（下限・円） `2000000`, 金額（上限・円） `1000000`, Tab → 金額は下限以上の値を入力してください。 at 金額（上限・円）, all nine are still there. Change
    金額（上限・円） to `3000000`, Tab → the message is gone; K4, K3.
  - 絞り込みをクリア. Type the date of K1 into 完了予定日（開始） digit by digit → no message while typing; K5, R1 and K6 are gone before the field is left.
  - Delete only the day and leave the field (click an empty place: Tab first goes through year, month and day) → 正しい日付を入力してください。 Type the
    day again → the message is gone before the field is left.
  - 絞り込みをクリア. 金額（下限・円） `1000000`, no Tab, click directly on the name "Filter K2 kobe" → its page opens, no other.
  - Open the list again, Search Filter, 絞り込み. The same with `1000001` → K2 disappears, no page opens.
  - Type １０００００ with the Japanese input: the Enter that ends the input does not apply, the next Enter does.
- **A12 [Developer] Keys, language, widths** (Mari, the list opened again, Search Filter, 2 minutes):
  - Only with keys: 絞り込み (Enter), 期限切れのみ (Space) → K5, R1, K6. 並べ替え 金額が高い順 (arrow keys) → R1, K6, K5. 絞り込みをクリア (Enter) → nine
    again, the focus ring is on 絞り込み.
  - 所有者 Ken, 金額（下限・円） `1.5`, Tab → the message. Switch to EN → the message is in English; Ken, `1.5`, the order and the rows stay. Back to 日本語 → the
    same.
  - DevTools at 375 and 768 px, 絞り込み open, in both languages (at 375 px the switch is in the menu) → the page does not scroll sideways.

### [VS Code]

- **A6 [VS Code] Every filter and order**:
  - The four orders with the nine records: as in A1 and A2; 金額が低い順 → K1, R1, K6, K2, K3, K4, K5, R2, K7; 完了予定日が遅い順 → K3, K2, K4, R2, K1, K6, R1, K5, K7.
  - 完了予定日（開始） = the date of K1, 完了予定日（終了） = the date of K2 → K1, R2, K2, K4. Then only one of the two. One limit of the amount alone.
  - 金額（上限・円） `0` → only K7. Two owners and two Accounts with the same name → each finds only its own.
  - Search "kobe" and フェーズ 提案 → only names with "kobe" in 提案; clear the search → 提案 is still chosen. A chosen owner who is not in the result of a search keeps
    the name. Search "zzz" with a filter → only the message of the search with 検索をクリア. 受注 and 期限切れのみ → the message for no match. No
    Opportunity at all → "No Opportunities yet." as today, in Japanese.
  - *(2026-12-31, FR-005)* The other filters do not shorten the choices, on the list **and on the board**: choose an owner → all Accounts are still choices; choose
    an Account → all owners are still choices.
  - A record without a visible Account: no choice for it, and it is gone with every chosen Account. The answers of `/me` of the four roles: the same controls.
  - Every case: the number above the table = the number of rows; the number on 絞り込み from 0 to 5, the stage is not counted.
- **A7 [VS Code] Wrong input and dates**:
  - `1.5`, `-1`, `abc` with Enter and with Tab → the message at the field, the other filters still apply. 13 digits → 金額は999,999,999,999円以下で入力してください。
    `1,000,000` and `１００００００` mean the same.
  - 2,000,000 and 1,000,000 → 金額は下限以上の値を入力してください。 at 金額（上限・円）, neither applies. Correct one and leave the field → the message is gone, both apply. Close 絞り込み with a
    message and open it → the message is still there, and it was not counted.
  - A date digit by digit → no message, the focus stays, it applies when the year is complete. A half date, then Tab → 正しい日付を入力してください。 Complete it →
    the message is gone before the field is left. 1999, 2101 and Feb 30 → the message after Tab.
  - *(2026-12-31)* A wrong date at 完了予定日（終了）, for example 1999, then Tab → the message. Change it to a valid date before 完了予定日（開始） → the old message is gone at
    once and no new one appears while typing; Tab → 完了予定日は開始日以降の日付を入力してください。
  - "From" after "to" → 完了予定日は開始日以降の日付を入力してください。, only when a field is left. 絞り込みをクリア → messages, wrong amounts and half dates are gone.
- **A8 [VS Code] The finished press** (mouse, then touch), each time with an amount that is typed and not applied yet:
  - on a name that matches → this page opens; on one that does not match → it disappears, no page opens; on ホーム in the menu → ホーム opens;
  - pressed on a link and released on a disabled button, outside the window, on an empty place; the right button; the window loses the focus while the
    button is down, and then it is released → the amount applies each time, no wrong page opens, nothing waits;
  - on 絞り込みをクリア (another filter is active) → everything is cleared directly: the typed amount never applies, also not for a moment, its field is
    empty without a message, and the focus is on 絞り込み.
- **A9 [VS Code] Widths, language, keyboard, screen reader**:
  - 375, 768 and 1280 px, 絞り込み open and closed, 日本語 and EN, with a very long name of an Account and with all messages: nothing scrolls sideways.
  - A change of a filter, of the order and of the language: **no request**. After a switch of the language the filters, a wrong amount and a half date stay, and no
    text is in the wrong language.
  - Only with keys: open, set every filter, sort, clear. The order of Tab is the order that is seen.
  - The `role="status"` changes once for a new number and not for the same number; after a search it may be told again (D19). The message for no match is in
    it, the button 絞り込みをクリア is not. 絞り込み has `aria-expanded`. Every field has a name, and its message belongs to it (`aria-describedby`).
- **A10 [VS Code] The stages cannot be loaded**: block `*/choices/stages*` → the list is there, フェーズ has only すべてのフェーズ and 問題が発生しました。もう一度お試しください。
  Take the block away, search → the six stages are there. A slow answer of the stages → only "Loading…" (in Japanese) until both are there.
- **A11 [VS Code] The other pages**: the Opportunities section of an Account and the page 活動履歴 have the same HTML as in the build before this
  feature, with the same invented answers, at the three widths.

## 4. Phase 2: the board

### [Developer], in Japanese, about 13 minutes

- **B1 [Developer] As before** (Mari, 1 minute): 商談 → すべて, 完了予定日が早い順, no フェーズ among the controls. DevTools → Network → `board?view=all` → Preview: `count` and
  `total` of the six columns are the numbers on the page.
- **B2 [Developer] Filter** (Mari, 2 minutes): 会社 "Filter Osaka" → 提案 商談2件 · ¥1,000,000 (K5, K6), 交渉 商談1件 · ¥2,000,001, 受注 商談1件 · ¥0, the others 商談0件 · ¥0 and
  商談なし. 金額が低い順 → in 提案 K6 stands before K5 (no amount = last). DevTools at 375 px → the stage buttons show 0, 0, 2, 1, 1, 0, and 新規 stays the
  shown stage. Back to 1280 px.
- **B3 [Developer] Views** (2 minutes):
  - Mari, who has "Mari Opportunity": 所有者 Ken, 自分の商談 → the message for no match, Ken is still chosen; すべて → Ken's cards.
  - **The empty board** (US2-9), Sato (CEO): first without a filter, 自分の商談 → every column says 商談なし. Then すべて, 期限切れのみ, 自分の商談 → the same as today,
    **without** 条件に一致する商談はありません。 A CEO cannot create a 商談 and cannot become the owner of one (`permissions.py`), but a user who became CEO keeps the
    old ones (005 spec, Edge Cases). So this works only when Sato has no 商談 from the time as 営業マネージャー. The test data of 005 gives Sato only an Account.
    If there is one, leave the step out; B6 checks it too.
- **B4 [Developer] Amount and a real drag** (Mari, 1280 px, 会社 "Filter Kobe", no reload in between, 3 minutes):
  - 金額（下限・円） `1000000`, no Tab, click 移動… on K2 → the list of K2 opens, K1 is gone. Escape.
  - Empty the field, Tab. Type `1000001`, no Tab, drag K2 → K2 disappears, nothing is dragged, no column is marked. Then drag K3 to 交渉 → it
    moves, and the mark goes away.
  - Empty the field, Tab. Type `2000000`, no Tab, drag K3 back to 提案 → it moves, then K1 and K2 are gone.
- **B5 [Developer] The notice, with Narrator** (Mari, first 絞り込みをクリア, then 期限切れのみ, 5 minutes):
  - Narrator on. 移動… on K6 → 受注, confirm → K6 disappears; フェーズを「受注」に変更しました。条件に一致しないため、この商談は表示されていません。 in grey, not red; the
    focus ring is on the heading 受注. Narrator says the heading, then the notice and the number, once.
  - 期限切れのみ off → the notice is gone, and Narrator says the new number once. Narrator off.
  - Reopen K6 (移動… → 提案, confirm), so that the data is as before.
  - **The board cannot be loaded** (US2-13): DevTools → Network, F5, right click on `board?view=all` → Block request URL. 期限切れのみ, 移動… on K6 → 受注, confirm
    → only the red message 問題が発生しました。もう一度お試しください。, no notice; the old board stays. Remove the block, F5 → K6 is in 受注. Reopen K6 (移動… → 提案,
    confirm).
  - **The phone does not show the stage** (US2-13): 375 px, only 会社 "Filter Nagoya", so that R2 is easy to find. 移動… on R2 → ヒアリング → no notice, 新規 stays the shown stage. Choose ヒアリング, 移動… on R2
    → 新規 → no notice. K6 is in 提案 and R2 in 新規 again, as before.

### [VS Code]

- **B6 [VS Code] Numbers and views**:
  - The board opened from the menu: the defaults, no stage filter. Without a filter: cards, order, numbers and totals = the invented answer. With each filter: number and
    total of every column = its cards; all six columns stay.
  - 375 px, 会社 "Filter Osaka": the stage buttons show 0, 0, 2, 1, 1, 0; 新規 stays the shown stage. Each order: every column by itself.
  - None matches → 条件に一致する商談はありません。 with 絞り込みをクリア above the empty columns. A board without cards → as today, without this message.
  - A change of the view, also one that fails: the filters and the order stay; a chosen owner who is not loaded keeps the name.
- **B7 [VS Code] Press, drag and moves**:
  - A typed amount, then 移動… by mouse, and by touch at 768 px → only the pressed card reacts. The cases of A8 on a card.
  - Drag a card that does not match the typed amount → no drag, no column is marked, the next drag works. Drag one that matches → no card moves during the
    drag; the amount applies at the drop, after Escape and after a drop outside. After each of them no mark stays and the next drag works. (A card cannot
    be removed during a drag, because no load can run then: research §4.)
  - While a move runs: all controls, 絞り込みをクリア and both view buttons are disabled. A move to a column without a shown card works.
  - Lost and Reopen: cancel; a refusal (Won without an amount: the red message, the card and the filters stay). 移動… offers all other stages.
- **B8 [VS Code] Notice and focus**:
  - A saved move of a card that no longer matches → at 1280 px the focus is on the heading of the target column, at 375 px on the heading of the shown stage.
    A card that still matches → its place in the order, and the focus as in 003.
  - 並べ替え, 絞り込み open or closed, the stage on a phone, going through an amount field with Tab → the notice stays. The next move, the other view, a changed or cleared filter → it is gone.
  - **The card is gone** (US2-13): the fresh board does not contain it → no notice. The board cannot be loaded again → only the red message. A card that
    matches in a stage that the phone does not show → no notice. A refused move with a reload → no notice.
- **B9 [VS Code] Widths, language, keyboard, screen reader**: as A9, on the board and also with the notice. Only the box of the board scrolls sideways. The notice
  changes with the language. The message area does not cover a field that gets the focus. Notice and number change in one step in one `role="status"`.

## 5. Phase 3: Back, Forward and refresh

### [Developer], in Japanese, about 10 minutes

- **C1 [Developer] List** (Mari, 3 minutes): search "kobe", 提案, 所有者 Ken, 金額が高い順, 絞り込み open, 金額（下限・円） `1.5`.
  - Open an Opportunity, the browser's Back → everything is there, the field of the amount is empty without a message. The address is only `/opportunities/list`.
  - F5 → the same.
- **C2 [Developer] Defaults** (Mari, from the filters of C1, 2 minutes): ボードで表示 → board with the defaults. Back → the list with its values. Menu 商談 → 一覧で表示 → defaults.
  - On the list with filters: click into the address bar, Enter → the filters are gone or they stay; both are right (D18). Write down which it is.
- **C3 [Developer] Board** (Ken, 2 minutes; K5 and K6 are overdue): 自分の商談, 期限切れのみ, 金額が低い順, 絞り込み open.
  - Open a card, Back → everything is there. F5 → the same. ← 商談一覧に戻る from a card → defaults.
- **C4 [Developer] A name that is hidden now** (2 minutes): Mari chooses 会社 "Filter Nagoya" on the list, then ホーム. In another browser Aiko gives the Account "Filter
  Nagoya" to Taro (編集 → 所有者). Mari: Back → すべての会社, and "Filter Nagoya" is nowhere.
- **C5 [Developer] Another user** (same browser, 1 minute): Ken sets filters on the list, opens ホーム, ログアウト. Rin logs in and presses Back until the list opens →
  defaults, nothing of Ken.

### [VS Code]

- **C6 [VS Code] The way back**, on the built page and once with `npm run dev` (only there `StrictMode` does things twice):
  - List and board: every value is there after Back, Forward, a refresh and Back from another site; the records are loaded again; the shown stage on a phone is
    新規. The address has no value.
  - **The address of ホーム typed, then the list, filters, a record, Back → the values are there** (the browser still says "navigate"). The address of the list opened
    again as a new navigation → defaults; an older entry keeps its values.
  - **A jump inside the same page**, on the list and on the board: the page with values 1, a record, the page opened again with values 2, then Back over
    everything between them in one step (`history.go(-n)`, as when Back is held down) → values 1 with their search or view, the records are loaded fresh; Forward in one step →
    values 2. The same while a request runs, and on the board while a move runs → its answer changes nothing on the new page: no message, no notice, no
    focus. Each entry keeps its own values.
  - The menu entry of the open page, then a record, Back → the values are there. List and board one after the other → each has its own values. Opened by the menu, by
    "Show as list" / "Show as board" and by "← Back to Opportunities" → defaults.
  - A typed amount, directly a click on a name, Back → the amount is there. A wrong limit and a half date do not come back.
  - A change of a filter: no request, also not `/me`; the phone menu behaves as before.
- **C7 [VS Code] Nothing hidden, nothing of others**: all Opportunities of the chosen Account are gone from the fresh answer → すべての会社, and its name is not in the page at
  any moment, also with a slow answer. The same for the owner. Another user in the same tab → defaults. Kept values that are broken → defaults, no crash.
- **C8 [VS Code] First load after Back**: the stages fail → the list is there with すべてのフェーズ and the message, and a kept stage does not apply. The stages are slow
  → only "Loading…" (in Japanese). The Opportunities fail → only the message.

## 6. Phase 4: last checks

### [VS Code]

- **D1 [VS Code] Speed** (SC-005): the built page in headless Edge with 1,000 **invented** answers (all stages, equal and empty amounts), on the list and on the board. Nothing
  is written into the database. Measured from the change until the new picture is there: each order, one filter, 絞り込みをクリア, an amount with Enter → each
  under 1 second. Typing an amount changes no row and no card.

### [Developer], in Japanese, about 10 minutes

- **D2 [Developer] The other browser** (3 minutes): the two clicks of A5, and B4, once in Chrome if the rounds before were in Edge, or the other way round.
- **D3 [Developer] The old pages** (Mari, 2 minutes): the page of "Filter Kobe" shows its 商談 as before; 活動履歴 has its own filters as before.
- **D4 [Developer] Moves as in 003** (Mari, no filter, 5 minutes): one move with 移動…, one drag, one 失注 with a reason, 失注 → 受注 (refused), one reopen.
- **D5 [Developer] The choices stay complete (FR-005)** *(2026-12-31)* (Mari, the list): 絞り込み, 所有者 Rin → 会社 still offers "Filter Kobe" and "Filter Osaka".
  "Filter Nagoya" is not there, because it belongs to Taro since C4.

**Clean up at the end** (Aiko; an Administrator may delete every record). The first command only shows what will be deleted: look at it, then run the second one.

```powershell
Open-Crm "YOUR ADMINISTRATOR EMAIL"
$accounts = Invoke-RestMethod -Uri "http://localhost:8000/api/accounts?q=Filter" -Headers $h
$accounts | Select-Object id, name
```

Only the three Accounts "Filter Kobe", "Filter Osaka" and "Filter Nagoya" may be in the list. Then:

```powershell
foreach ($a in $accounts) { $deals = Invoke-RestMethod -Uri "http://localhost:8000/api/opportunities?account_id=$($a.id)" -Headers $h; foreach ($d in $deals) { $null = Invoke-RestMethod -Method Delete -Uri "http://localhost:8000/api/opportunities/$($d.id)" -Headers $h }; $null = Invoke-RestMethod -Method Delete -Uri "http://localhost:8000/api/accounts/$($a.id)" -Headers $h }
```

## 7. Coverage

N = `opportunityFilters.test.js`, P = `test_amount_cases.py`. The written manual browser check of constitution V is the column [Developer]: every scenario has
one. The columns Automatic and [VS Code] are extra.

| Spec item | Automatic | [VS Code] | [Developer] |
|---|---|---|---|
| US1-1 | – | A6, C6 | A1, C2 |
| US1-2 | N | A6 | A2 |
| US1-3 | N | A6 | A3 |
| US1-4 | N | A6 | A3 |
| US1-5 | N | A6 | A4 |
| US1-6, 1-7 | N | A6 | A2 |
| US1-8 | N (match) | A6 | A4 |
| US1-9 | – | A6 | A3; the empty list: section 2 (Rin) |
| US1-10 | N (count) | A6, A7 | A2 |
| US1-11 | N (choices) | A6 | A4 |
| US1-12 | – | A6 | A4 |
| US1-13, 1-14 | N (kept values) | C6 | C1 |
| US1-15 | N (another user) | C7 | C5 |
| US1-16 | N (choices) | A6 | A4 |
| US1-17 | N (`dropUnknown`) | C7 | C4 |
| US2-1 | N (numbers) | B6, C6 | B1 |
| US2-2, 2-4 | N | B6 | B2 |
| US2-3 | N | B6 | B2 |
| US2-5 | – | B6, B8 | B3, B4 |
| US2-6 | N (decision) | B8 | B5 |
| US2-7 | N (order) | B8 | B4 |
| US2-8 | – | B7 | B4, D4 |
| US2-9 | – | B6 | B3; the empty board: B3 (Sato) |
| US2-10 | N (kept values) | C6 | C3 |
| US2-11 | N (choices) | B6 | B3 |
| US2-12 | – | B8 | B5 |
| US2-13 | N (decision) | B8 | B5. Not by hand: somebody deletes the card, or it leaves the view, at the same moment. The reload follows the saved move directly, so nobody can do this in between by hand; it stays with B8 and N |
| US3-1 | N, P | A7 | A5 |
| US3-2 | N | A7 | A5 |
| US3-3 | N, P | A7 | A3 |
| US3-4 | – | A9, B9 | A12 |
| US3-5 | – | A9, B9 | B5 |
| US3-6, 3-7 | `texts:check` | A9, B9 | A12 |
| US3-8 | N (`readDate`) | A7 | A5 |
| US3-9 | – | A8, B7, C6 | A5, B4 |
| US3-10 | – | B7 | B4 |
| SC-001, SC-002 | N | A6, B6 | A2 to A4, B2 |
| SC-003 | N (choices) | A6, C7 | A4, C4 |
| SC-004 | – | – | A2, A3 |
| SC-005 | N (functions) | D1 | – |
| SC-006 | `texts:check` | A9, B9 | A12 |
| FR-005 | N (choices) | A6 | D5 |
| FR-023, SC-007 | full suite | A11 | D3, D4 |
| D17 (controls with the first answer) | – | A10, C8 | – |
| D18 (same address again) | – | C6 | C2 |
| D19 (number after a search) | – | A9 | – |
| D20 (stages not loaded) | N (`dropUnknown`) | A10, C8 | – |
