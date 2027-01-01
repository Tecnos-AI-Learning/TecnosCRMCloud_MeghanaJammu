# Quickstart: Expected Revenue (007)

Commands for PowerShell 5.1, one per line. Never open or print `backend/.env`. No password is written in a command.

## 1. Backup and migration (once, phase 1)

Stop the backend. Replace `YOUR_USER`. The backup stays **outside the project folder**, because it contains data and password hashes.

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\crm-backup"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe" -u YOUR_USER -p --databases tecnos_crm --add-drop-database --single-transaction --no-tablespaces --default-character-set=utf8mb4 --result-file="$env:USERPROFILE\crm-backup\before-0008.sql"
Get-Content "$env:USERPROFILE\crm-backup\before-0008.sql" -Tail 1
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u YOUR_USER -p tecnos_crm -e "SELECT COUNT(*), MAX(updated_at) FROM opportunities"
```

Go on only when the last line of the file says "Dump completed". Then:

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
uv run alembic check
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u YOUR_USER -p tecnos_crm -e "SELECT COUNT(*), MAX(updated_at) FROM opportunities; SELECT forecast, COUNT(*) FROM opportunities GROUP BY forecast"
```

Expected: `0008 (head)`, no differences, the same number and the same time as before, and every Opportunity has "By stage".

If something went wrong: restore as in [005 quickstart, section 1](../005-roles-access/quickstart.md#1-back-up-the-development-database-first), with
the file `before-0008.sql`. Delete the backup file after the merge.

## 2. Tests of this feature

Never two pytest runs at the same time.

```powershell
cd backend
uv run pytest tests/test_forecast_field.py tests/test_expected_revenue.py
uv run pytest tests/test_opportunities.py tests/test_access_rules.py tests/test_texts.py
cd ..\frontend
npm test
npm run texts:check
npm run texts:prove
npm run texts:list
npm run build
```

Expected: everything passes, 0 texts without Japanese, the frontend builds. In phase 1 `test_expected_revenue.py` does not exist yet. The full suite
(`uv run pytest`) runs once, before the merge.

## 3. Browser check (developer, after phase 2)

Before it, read the texts marked "Proposed" in the spec, "New texts".

1. Create a deal with Forecast "Commit", an amount and an expected close date in this month, today or later. → Its page shows Forecast "Commit", and Home
   shows the full amount in this month.
2. Change it to "By stage", then to "Not counted". → On Home the amount becomes amount x probability, then it is gone.
3. Mark it as Won. → Forecast is gone from its page and its edit form, and the bar shows the part Won. Reopen it. → Forecast is "By stage".
4. Log in as a Sales Rep, then as the CEO. → The sums are different.
5. Switch to Japanese (日本語) and look at Home at 375 px. → All texts and months are Japanese, nothing scrolls to the side. Stop the backend and
   go to another page and back to Home with the menu (not F5: without the backend a refresh shows only the message of 001). → The welcome, the message and "Try again" (再試行). Start the backend, press it. → The chart is there.
