# Quickstart: Demo Data and the Full Check

PowerShell 5.1, one command per line. The records are in [data-model.md](./data-model.md). English button names.

## Commands

Terminal 1, folder `backend`.

Fill the demo database (asks for a password twice; choose one with at least 8 characters and remember it):

```powershell
uv run python -m demo.fill
```

Only the eight users:

```powershell
uv run python -m demo.fill --users-only
```

Start the demo app. First stop the normal app with Ctrl+C, because both use the same port:

```powershell
uv run python -m demo.run
```

Back to the normal app: Ctrl+C, then as always:

```powershell
uv run uvicorn app.main:app --reload
```

Terminal 2, folder `frontend`, the same for both apps:

```powershell
npm run dev
```

Address: `http://localhost:5173`. Logins: `ken@example.com`, `mari@example.com`, `sato@example.com`, `aiko@example.com`, `rin@example.com`,
`jun@example.com`, `taro@example.com`, `nao@example.com`.

**Good to know**: after each new run of the fill command the old login in the browser is not valid any more. The login page appears; log in again.

## Automated tests (phases 1 and 2)

```powershell
uv run pytest tests/test_demo_target.py tests/test_demo_data.py
```

## TC-01 to TC-08

Do them in this order, because the numbers in TC-06 include the changes of TC-03 and TC-04. Write OK or what was wrong. About 30 minutes.

**Start**: the normal app runs and you are logged in. Terminal 1: Ctrl+C, then `--users-only`, then `demo.run`.

### TC-01 Login and roles (6 min.)

1. Refresh the page. → The login page, no data.
2. Log in as Ken. Opportunities → "New Opportunity". → "You need an Account first." with the link "New Account".
3. Third terminal, folder `backend`: `uv run python -m demo.fill`, answer `yes`, type the password twice. → 8 users, 20, 30, 40, 20, 118; no password.
4. Log in as each one and look at the menu and the Opportunities (list, without filters):

| Login | Opportunities | Menu and buttons |
|---|---|---|
| Ken | 16, only own | "New", no "Users" |
| Mari | 26: Ken, Rin and own | "New", no "Users" |
| Sato | 40 | no "New", no "Edit", no "Users" |
| Aiko | 40 | "New", "Users" |

Also once: start the normal app in the third terminal while the demo app runs. → It does not start, and the demo app still works.

### TC-02 Accounts and Contacts (3 min.), as Ken

1. Accounts, search `ひばり`. → Only 株式会社ひばり野フーズ, in under 2 seconds.
2. Open 霧坂精工株式会社. → 3 Contacts (黒田, 三浦, 野村), 3 Opportunities, 1 Activity.
3. Create a Contact テスト 太郎 there, edit the job title, delete it. → Each change is shown; the delete can be undone for 5 seconds.

### TC-03 Leads and Convert (4 min.), as Ken

1. Leads: look at each group; search `夕霧谷`. → Open 4, Not a fit 1, Converted 1, All 6; each list in under 2 seconds.
2. Open the converted Lead 西村 和也 (白樺台電子). → Links to the Account 白樺台電子株式会社, the Contact 西村 和也 and the Opportunity 検査データ管理システム.
3. Open the Lead 石田 美咲 (株式会社ひばり野フーズ), "Convert". → The Account 株式会社ひばり野フーズ and, with it, the Contact 石田 美咲 are shown as matches, in under 2 seconds.
4. Choose this Account and this Contact. Tick the Opportunity: name テスト商談, expected close date in this month, **amount empty**. Convert. → The new
   Opportunity has the stage New and the existing Account.

### TC-04 Opportunities, board and filters (5 min.), as Mari

1. List, stage Negotiation, highest amount first. → 生産管理システムの刷新 12,000,000; 調剤在庫システムの導入 7,500,000; 配送管理システムの導入 6,400,000; then
   年間保守契約の更新 and 運行管理アプリの導入, both 3,600,000.
2. Clear the stage, "Overdue only". → 3 deals: 書店向けPOSの更新, 年間保守契約の更新 (Ken), 学習動画の配信基盤 (Rin). Then owner Rin. → Only the last one.
3. Board: column Discovery. → 4 cards, ¥11,200,000. Move 会員アプリの開発 from New to Discovery. → 5 cards, ¥15,200,000. **Move it back.** Board and search in under 2 seconds.
4. Mark 運行管理アプリの導入 as Won. → Closed today, in the column Won. 服薬指導タブレットの導入 and 勤怠管理クラウドの導入 (closed 40 and 52 days ago) are only in the list.
5. Log in as Rin, open 工場向け安全教育プログラム. → "Account not available".

### TC-05 Activities (3 min.)

1. As Sato: Activities. → Total 118; first 50 entries, "Show more" twice shows all. Filter type Note. → 11.
2. As Ken: open 電子カルテ連携基盤の構築. → 32 Activities, newest first. Log a call with a next action for tomorrow. → It is on top (33). Mark it as Done. → Done.

### TC-06 Chart on Home (4 min.)

Each time in under 2 seconds. In this order, in yen, **after TC-03 and TC-04**:

| Bar | Mari | Sato and Aiko (the same) | Ken |
|---|---|---|---|
| Overdue | 8,450,000 | 9,750,000 | 5,850,000 |
| This month | 25,700,000 | 35,575,000 | 14,600,000 |
| Month 2 | 12,000,000 | 18,750,000 | 12,000,000 |
| Month 3 | 5,200,000 | 15,450,000 | 4,800,000 |
| Month 4 | 8,000,000 | 8,000,000 | 7,500,000 |
| Month 5 | 12,280,000 | 12,830,000 | 3,280,000 |
| Month 6 | 1,500,000 | 16,500,000 | 1,500,000 |
| Line "expected to close after …" | 1 | 2 | 1 |
| Line "without an amount" | 3 | 3 | 2 |

Last, as Ken: change the Forecast of 配送管理システムの導入 to "Not counted". → "This month" is now 9,800,000.

Directly after a fresh run, without TC-03 and TC-04, the numbers are those of data-model.md, section 10.

### TC-07 AI assistant (3 min.), as Ken. Two real calls

1. Open 店舗在庫クラウドの導入, "Prepare me for a visit". → The summary fits the history and names the open next action: the visit to a shop that uses the system, due 38 days ago.
2. "Log activity" → a rough note, for example `今日 原田様に電話。見学は来週希望。金曜までに候補日を送る。` → The form is filled in. Cancel. → Nothing is saved.

### TC-08 Japanese and the phone width (2 min.), as Ken

1. Switch to 日本語. F12, width 375 px. Open Home, the board, 株式会社あかね雲メディカル, the Lead 坂口 健太, Activities. → All texts of the app are Japanese, nothing scrolls sideways.
   (Stored names and notes are Japanese anyway.)
2. F12 → Network. Open a list, another page and the list again. → No answer of `/api/…` has "(disk cache)" or "(memory cache)" in the column Size.

## The morning of January 5

"Due today", "this month" and the quiet days are right only on the day of the run, and practice changes the data. So, in this order:

1. Check that MySQL runs. Terminal 1, folder `backend`: stop any app with Ctrl+C.
2. Fill the database, answer `yes`, type the password:

```powershell
uv run python -m demo.fill
```

3. Start the demo app and read the line "DEMO DATABASE":

```powershell
uv run python -m demo.run
```

4. Terminal 2, folder `frontend`:

```powershell
npm run dev
```

5. Log in as Ken. Home must show 14,600,000 for this month and 5,850,000 for Overdue.
6. Open 店舗在庫クラウドの導入 and try "Prepare me for a visit" once: this checks the internet and the AI key.
7. Log out. Do not change records before the presentation. If you did: steps 1 to 3 again, under 2 minutes.
