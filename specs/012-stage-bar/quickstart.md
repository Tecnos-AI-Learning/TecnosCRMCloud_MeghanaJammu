# Quickstart: Stage Bar (012)

Commands for PowerShell 5.1, one per line. No migration and no new setting.

## 1. Tests of this feature

```powershell
cd backend
uv run pytest tests/test_lead_stages.py tests/test_texts.py
cd ..\frontend
npm test
npm run texts:check
npm run texts:prove
npm run texts:list
npm run build
```

Expected: everything passes, 0 texts without Japanese, the frontend builds. The full suite (`uv run pytest`) runs once, before the merge.

## 2. Browser check (developer, after phase 3)

The rights are from `backend/app/permissions.py`: a Sales Rep (Ken) may edit and convert own records and delete own **Leads**, but not delete Opportunities.
The CEO (Sato) sees everything and changes nothing.

Prepare as Ken: an Opportunity in Proposal **without an amount**, a second open Opportunity **with an amount** that is not in Negotiation,
and two Leads in Contacted. For check 3 there must be one converted Lead of Ken.

1. **Ken, PC, the Opportunity without an amount.** Click Negotiation, then Discovery (two back). → Saved at once; stage and probability in the details
   follow. Click Won and confirm. → The message about the amount is at the top, the bar still shows Discovery. Click Lost, give a reason. → All dots
   are empty, only Lost is coloured. Click Proposal. → The Reopen question has Proposal chosen; confirm. → Proposal is current.
   **The second Opportunity, with an amount.** Click Won, then Cancel. → Nothing changes. Click Won and confirm. → All five steps are finished, and
   Lost cannot be clicked. Click Proposal and confirm. → Proposal is current, and the deal is open again for check 4.
2. **Ken, PC, a Lead.** Click Qualified. → Saved at once. Click Not a fit, then Cancel. → The focus is back on Not a fit. Click it again and confirm with a
   reason. Press Reopen at the top. → No stage is chosen; Cancel: the focus is back on this button. Then click Contacted and confirm. → Contacted is current. Click Converted. → The Convert page opens; Cancel there. → Still Contacted.
3. **Sato, PC.** Open an open Opportunity and a converted Lead. → The stages are shown, nothing in the bar can be clicked. **Ken**, the owner: open
   the same converted Lead. → Nothing in the bar can be clicked. Then open the other **Lead**,
   press Delete and confirm. → The bar is locked until "Undo"; press it within 5 seconds. → The bar works again.
4. **Ken in two browsers.** First open the second Opportunity in both. Mark it as Lost in the first, click Negotiation in the second. → The message is at the top, and
   the bar shows Lost.
5. **Ken, Japanese** (日本語), both pages at 375, 768 (menu open) and 1280 px. → All names fit, nothing scrolls to the side. At 375 px use "Move to …"
   (「…」に変更) and "Other stages" (その他のフェーズ), once only with the keyboard; Escape closes the list. → The same results as on the PC.
   Also at 375 px, on an Opportunity in Proposal: tap "Move to Negotiation" twice quickly. → It is in Negotiation, only one stage further, and no
   question is open.
