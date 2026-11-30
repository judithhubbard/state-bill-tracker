# New York: data notes

Most of New York's notes are still in CLAUDE.md (the site began as the Albany Bill Tracker). This file starts with what
came after.

## The budget calendar in the bill panel (2026-11-30)

The owner approved notes/budget-and-bills.md's recommendation 1. A bill in Senate Finance or Assembly Ways and Means
(`STATE.moneyCommittees`) in a live session gets the budget step that fits the day, instead of the single "include it in
the budget" ask (tracker.html's `budgetStep()`, called from `holdUp()`; its rows are `moneyRows()` in `taGroups()`).

**The days come from the budget bills** (states/ny/money.py, `DATA.moneyFacts.budget`, current session only):

| Year | Governor's budget | 30-day amendments | One-house budgets | Passed |
|---|---|---|---|---|
| 2023 | Feb 1 | Mar 6 | Mar 14 | May 2 |
| 2024 | Jan 17 | Feb 20 | Mar 11 | Apr 19 |
| 2025 | Jan 22 | Feb 21 | Mar 10 | May 8 |
| 2026 | Jan 21 | Feb 20 | Mar 9 | May 27 |

- "Governor's budget": the day the flagged budget bills were introduced. "30-day amendments" and "one-house budgets": the
  first and second days three or more of them were amended. "Passed": the day by which most of them had passed both
  houses (the deficiency bill that passes in March, S9002 of 2026, doesn't count).
- These match notes/budget-and-bills.md's table.
- Before the governor's budget is out, its due date is `STATE.budgetSeason.execDue(y)`: the second Tuesday after the
  Legislature convenes, or February 1 after a governor's election (2027). The bills come out about a day later.

**The seasons and their rows** (support; oppose asks the reverse):

| Season | When | Rows |
|---|---|---|
| prep | Oct 1 to the governor's budget (a live session only, so October-December of the first year, and January) | Governor's office: "include it in the executive budget" |
| hearings | Governor's budget to March 1 | Grey line: "The governor's budget came out Jan 21, 2026. Each house puts out its own budget in early March." Rows (the owner, 2026-11-30): your legislators: "put it in your house's budget"; Governor's office (until the 30-day amendments): "add it in the 30-day amendments"; last, "Groups: send written testimony to the budget hearings" (the Finance and Ways and Means chairs, at the hearings' testimony addresses; the hearing for the bill's subject and its date aren't in the data): "include it in the budget" |
| onehouse | March 1 to the one-house budgets | Your legislators and the leaders: "put it in your house's budget" |
| final | One-house budgets to passage | Governor's office and the leaders: "include it in the final budget" |
| after | Passage to the end of the session (not in the summer recess) | One grey line instead of two: "The budget passed May 27, 2026. If this bill's idea isn't in it, it can still pass on its own before the session ends in June, but the governor often vetoes bills whose cost isn't in the budget (57 of 140 vetoes in 2025)." Rows: each money committee's chair, the leader ("let it move out of committee"), your legislators; the committees' other members aren't asked (the owner, 2026-11-30). The share that left after the budget (2025: 299 of 371, 4 in 5; 2026, when it passed May 27: 158 of 365) is no longer shown. |

**In every season but "after", a second line (2026-11-30, the owner: a bill that costs money can pass on its own, after the budget or
before its money is found, but the governor often vetoes it for that):** "Bills that cost money usually wait for the
budget. One can pass on its own, but the governor often vetoes it if its cost isn't in the budget (57 of 140 vetoes in
2025 gave that reason)." The counts are states/ny/money.py's `vetoCost`: veto messages (the reasons after "NOT
APPROVED") naming the financial plan, the budget process or negotiations, unbudgeted costs, or a cost not accounted for
in or best addressed in the budget; 2023: 64 of 115, 2024: 60 of 124, 2025: 57 of 140. Every 2025 match was read and
gave that reason (most: "None of these costs are accounted for in the State Financial Plan"; "must be addressed ... in
the context of the annual budget negotiations"). A cost named alone ("$10 million annually", workers' compensation
premiums: 8 more in 2025) isn't counted. The line shows the last full year.

When both versions wait in money committees (S117/A1481), "Next:" names both ("Senate Finance and Assembly Ways and
Means"). Before passage the money committees' own rows (the chair's agenda, members' votes) are left out: the budget decides.
The site never says a bill IS in the budget (recommendation 3, later).

**Not done, measured (2026-11-30):**

- *Predicting which bills will go to a money committee.* Words in the title, summary or act clause ("appropriates",
  "making an appropriation"): of 2023-24 bills that left their first committee, 67 had them and 22 went on to Finance
  or Ways and Means (33%, below the 39% of all such bills). The Senate sponsor's memo's FISCAL IMPLICATIONS (a sample of
  300 such Senate bills of 2023-24, read from the API): memos stating a cost went to a money committee 55% of the time
  (34 of 62), memos saying "None"/"Minimal" 35% (72 of 204), no section 26% (9 of 34); a stated cost catches 30% of the
  bills that went. Too weak to show; and the memo's fiscal section isn't kept (fetch_bills.py keeps only the purpose
  and summary).
- *Budget-season asks for bills in policy committees whose subject a budget carried* (Good Cause eviction, phones in
  schools): the budget bills' Parts name a law and a subject ("to amend the education law, in relation to ..."), not
  sections, and the full texts aren't downloaded, so "the bill amends a section a recent Part amended" can't be decided
  from the site's data. Left out until recommendation 3 (the Parts' text) is done.
