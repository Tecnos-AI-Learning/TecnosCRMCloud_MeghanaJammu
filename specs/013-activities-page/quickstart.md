# Quickstart: Activities Page (013)

Commands for PowerShell 5.1, one per line. No migration, no new setting. Never open or print `backend/.env`.

## 1. Tests

```powershell
cd backend
uv run pytest tests/test_recent_activities.py
uv run pytest tests/test_recent_activities_timing.py -s
uv run pytest tests/test_texts.py
uv run pytest
cd ..\frontend
npm run texts:check
npm run texts:prove
npm run texts:list
npm run build
```

Expected: every test passes, 0 texts without Japanese, the frontend builds.

## 2. Data for the checks

The people of [005 quickstart, section 3](../005-roles-access/quickstart.md): **Ken** (Sales Rep, manager Mari), **Mari** (Sales
Manager), **Taro** (Sales Rep of another team), **Sato** (CEO), **Aiko** (Administrator). "Ken Opportunity" is on "Taro Account", which
Ken cannot see. New for 013: **Rin** (Sales Rep, manager Mari).

### The script

It logs Activities on one Account. Set the three variables at the top; the number at the end of the Account's address is its id. The
backend must be running. A window asks for the password. Never write a password into this file or into the script.

```powershell
$email = "ken@example.com"
$accountId = 1
$count = 60

$login = Get-Credential -UserName $email -Message "Password of $email"
$body = @{ email = $login.UserName; password = $login.GetNetworkCredential().Password } | ConvertTo-Json
$answer = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/auth/login" -ContentType "application/json" -Body $body
$headers = @{ Authorization = "Bearer " + $answer.access_token }
$today = (Get-Date).ToString("yyyy-MM-dd")
$types = "Call", "Visit", "Email", "Note"
foreach ($n in 1..$count) { $a = @{ account_id = $accountId; type = $types[$n % 4]; activity_date = $today; text = "Entry $n" } | ConvertTo-Json; $null = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/activities" -Headers $headers -ContentType "application/json" -Body $a }
```

### Ken (phase 1, before A1)

1. As Ken: 会社 → 会社の新規登録, 会社名 "Show more test", 登録.
2. The script with Ken's email, the id of "Show more test" and 60 (15 of each type).

### Rin (phase 2 before B6, phase 3 before C6)

1. Phase 2, as Aiko: ユーザー → ユーザーの新規登録, 氏名 "Rin", 役割 営業担当, 上司 Mari, an invented email and a password only you know,
   登録. Rin has no record until B6 is done.
2. Phase 3, only after B6, as Rin: 会社 → 会社の新規登録, two Accounts: "Old entries" and "New entries".
3. The script with Rin's email, the id of "Old entries" and 10. **Then** again with the id of "New entries" and 50. The order matters:
   the 50 must be the newer ones.

### Clean up at the end

**Mari** opens "Show more test" and "New entries" → 削除, and confirms ("Old entries" is already deleted in C6). Their Activities are
deleted too. A Sales Rep may not delete an Account. Rin is kept for later checks, or Aiko makes Rin inactive: ユーザー → 編集 → 無効化.

## 3. Phase 1: a look at the answer

In the same PowerShell window, after the script with Ken:

```powershell
$first = Invoke-RestMethod -Uri "http://localhost:8000/api/activities/recent" -Headers $headers
$first.activities.Count
$first.next
$second = Invoke-RestMethod -Uri ("http://localhost:8000/api/activities/recent?after=" + $first.next) -Headers $headers
$second.activities | Select-Object -First 3 id, type, text
```

- **A1**: the count is 50, `next` is a text, and the second answer goes on with "Entry 10" (when nothing else was logged after
  the 60).

## 4. Phase 2: browser checks, in Japanese

- **B1 Page and link** (Ken): on "Ken Opportunity" 活動を記録 with 6 lines of text, 次のアクション and 期限; 保存; then 完了.
  - 活動履歴 → it is on top, with 3 lines and "…", 次のアクション, 完了 and 記録者.
  - It has 商談： with a link, which opens the Opportunity. "Taro Account" is named nowhere.
  - An "Entry" of the script is complete, without "…" and without a line 次のアクション. Its link after 会社： opens "Show more test".
  - No entry has a button, and there is no 活動を記録, 削除 or 未完了 on the page.
- **B2 Filters** (Mari, then Sato): Mari logs a 訪問 on "Ken Account".
  - 自分の記録 → only Mari's own. Then 種類 訪問 → only Mari's visits.
  - すべて → the visits of the team, and 訪問 stays chosen.
  - Leave the page and come back → すべて and すべての種類.
  - Sato: the same buttons and types; 自分の記録 → 条件に一致する活動はありません。
- **B3 Show more** (Ken, keyboard):
  - Go to さらに表示 with Tab, press Enter → the focus ring is on the first new entry. After the last entry the button is gone.
  - 自分の記録 → the list starts again with 50 entries and さらに表示.
  - Stop the backend, choose さらに表示 → a message, all entries and the button stay.
  - Start the backend, choose it again → the message is gone, the next entries are there.
- **B4 The old section** (Mari, page of "Ken Account"): 活動を記録, 完了, 未完了, 削除 and すべて表示 work as before, and a long text is
  complete.
  - *(2026-12-30, after the review)* The way back (FR-020, D12). Data: an Opportunity on "Ken Account" with one Activity; Ken creates it
    when there is none ("Ken Opportunity" does not fit, it is on "Taro Account").
  - Open "Ken Account", in its 活動履歴 choose the link after 商談： → the Opportunity's page has ← 会社のページに戻る, and it leads back to
    "Ken Account".
  - Open the same entry from the page 活動履歴 → the Opportunity's page has ← 商談一覧に戻る.
- **B5 Widths and language** (Aiko): first make an Account with a name of 200 letters without spaces, and log a text of 200 letters
  without spaces on it.
  - At 375, 768 and 1280 px nothing scrolls sideways; the long name and the long text wrap inside the card.
  - At 375 px: open the menu, 活動履歴, the link of an entry → 3 clicks.
  - After さらに表示 switch to EN with the Network tab open → no new request, all entries stay, no Japanese text of the app is left.
  - At the end Aiko deletes the long Account.
- **B6 Menu and empty page** (Ken, Aiko, Rin):
  - Ken: 活動履歴 with its icon is directly after 商談, and there is no ユーザー. On the page it is marked as the current entry.
  - Aiko: 活動履歴 is between 商談 and ユーザー.
  - Rin, before Rin has any record: 活動はまだありません。 and 活動は、会社または商談のページで記録します。
- **B7 Errors and a deleted record** (Ken): stay on ホーム and stop the backend.
  - Choose 活動履歴 in the menu (not by the address) → only the message, no entries and no text for an empty list.
  - Switch to EN and back → the message stays, each time in the right language.
  - Choose another type → again only the message. Start the backend, choose a type → the entries are there.
  - Ken makes the Opportunity "Short deal" on "Ken Account", logs an Activity on it and opens 活動履歴. In another browser Mari opens
    "Short deal" → 削除, confirms and waits until the 5 seconds with 元に戻す are over. Ken chooses the link →
    お探しのデータは見つかりませんでした。

- **B8 The total number** (phase 2b, D17, D18; Ken, then Mari and Sato, with the data that exists; nobody logs or deletes meanwhile):
  - Ken: 活動履歴 shows 全N件 between the filters and the cards. Write N down. さらに表示 until the button is gone: 全N件 stays the
    same all the time, and at the end there are N cards. (Count in the Console of the browser:
    `document.querySelectorAll('.activities-page [data-activity-id]').length`)
  - Another 種類, then 自分の記録 → each time the number of this choice. The numbers of the four types together are the number of
    すべての種類.
  - Switch to EN with the Network tab open → "Total: N", no new request. Then back to 日本語.
  - Mari: すべて and すべての種類 → the number is not smaller than Ken's N.
  - Sato: 自分の記録 → only 条件に一致する活動はありません。, no number.

## 5. Phase 3: last checks

- **C1 Built version**: `npm run build`, then `npm run preview` → a long text still has 3 lines, in Chrome and in Edge.
- **C2 Changes in between** (two browsers): Ken opens 活動履歴; the 50th entry is "Entry N". Mari opens "Show more test", すべて表示, and
  deletes "Entry N". Ken chooses さらに表示 → the next entry is the one before N, no entry twice, none missing. The total number
  stays as it was (D18). After the page is loaded again it is one less.
- **C3 Quick changes** (Ken, Network tab on "Slow 4G"):
  - さらに表示, then at once 種類 メール → only emails.
  - *(2026-12-30, after the review)* 種類 訪問, then メール, then 自分の記録, quickly one after the other → at the end only the list and the
    number of the last choice (own emails) are shown, also after all answers have arrived.
  - A double click on さらに表示 → one request.
  - さらに表示 with Enter, then at once Shift+Tab (to the link in the last entry) → the focus stays on that link (D16).
  - *(2026-12-30, after the review)* Stop the backend, double-click さらに表示 → the message is there, one request in the Network tab, all entries
    and the button stay. Start the backend, one click → the next entries come.
- **C4 Narrator** (Ken): it says which button and which type are chosen.
- **C5 Address without rights**: log out, open `/activities` → the login page.
- **C6 Nothing more is found** (D13, the very last one; first the data of Rin, section 2):
  - Rin opens 活動履歴 → 50 entries, all on "New entries", and さらに表示.
  - Mari opens "Old entries" → 削除, confirms, and waits until the 5 seconds are over and the list of 会社 opens.
  - Rin chooses さらに表示 with Enter → nothing is added, no message, the button goes away, the focus ring is on the last entry. 全60件
    stays above the 50 cards (D18). After the page is loaded again it is 全50件.

If `npm run preview` cannot reach the backend, look only at the CSS: the built file in `frontend/dist/assets` must have
`-webkit-line-clamp:3` and `-webkit-box-orient:vertical`.

## 6. Coverage

T = `test_recent_activities.py`, M = `test_role_matrix.py`, S = timing test.

| Spec item | Automatic | Manual |
|---|---|---|
| US1-1 | – | B6 |
| US1-2, 1-3, 1-5 | T | B1 |
| US1-4, 1-6 | – | B1, C1 |
| US1-7, SC-001 | M | B2 |
| US1-8 | T | – |
| US1-9 | – | B1 |
| US1-10 | T (empty answer) | B6 |
| US1-11 | T (403) | B7 |
| US1-12 | – | B7 |
| US2-1, 2-9 | – | B2, C4 |
| US2-8 | – | C3 |
| US2-2, 2-3, 2-5 to 2-7 | T, M | B2 |
| US2-4 | – | B3 |
| US3-1 to 3-6, SC-002, SC-003 | T | B3, C2 |
| US3-7, 3-8, 3-9 | – | B3, C3 |
| D17, D18, the number in FR-008, FR-012 to FR-014 | T, M | B8, C2, C6 |
| D13, D16 | – | C6, C3 |
| Long names and texts, language with a message (Edge Cases) | – | B5, B7 |
| FR-018, FR-019, SC-006 | `texts:check`, `test_texts.py` | B5 |
| D12, the way back | – | B4 |
| Double click on "Show more", also when it fails | – | C3 |
| FR-020, SC-007 | full suite | B4 |
| FR-021 | T, `test_access_rules.py` | C5 |
| SC-004 | – | B1, B5 |
| SC-005 | S | – |
