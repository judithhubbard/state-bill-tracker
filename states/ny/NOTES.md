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

## "A similar measure is in the enacted budget" (2026-11-30, recommendation 3, the enacted budget first)

states/ny/money.py's `in_budget()` puts `DATA.moneyFacts.inBudget` ({bill number: [budget bill, Part, the Part's line,
signed]}) in the current page. A standalone bill matches a Part of an enacted Article VII bill of its session when one of
its act clause's subjects ("in relation to ...") is word for word one of the Part's (stop words aside, three words or
more; boilerplate like "making conforming changes" left out), 40% or more of its title's or summary's opening words are in
the Part's line in the budget bill's summary, the Part names no more than 5 subjects, the bill was introduced before the
budget passed and isn't a law itself, and a bill that "Repeals" what the Part doesn't repeal is left out.

**Measured, 2023-26** (each budget bill's final print only, from the bills the site already has; no extra requests):
82 bills (2023-24: 42 bills, 36 Parts; 2025-26: 40 bills, 37 Parts).

- Precision: every match was read. No clear error after the rules above; 5 are uncertain (three bills on FDNY service
  retirement matched to a broad Part ZZ of A10008C, two on county-wide shared services panels to Part U of A8805C), so
  94-100%. Before the title check, 3 of 146 exact-subject pairs were wrong (A5517 and S6224, electronic communications
  records, to Part U of S4007C, health information; S4831, a different cannabis tax change); before the boilerplate rule,
  five 2025 bills matched Part D on "making conforming changes"; S203 of 2025 repeals the mobility tax Part VV raises.
- Looser rules didn't hold: subjects 80-99% alike (instead of word for word) added 31 pairs, about 70% right (police vs
  corrections pensions, opposite directions, Part A of the school-aid bill matching pre-K bills).
- Recall: of the nine matches notes/budget-and-bills.md found by hand for S3006C of 2025, it finds four (S4476/A3654,
  A7281, S7123, S1354); it misses "pilot program" for "program" (S72), a differently worded act clause (A3904), an act
  clause without "in relation to" (A7575), and child care maintenance of effort. So about half.

**On the panel** (tracker.html's `budgetMatch()`, in planFor()), for a live bill at stage 0-2: the step's line is replaced
by "A similar measure is in the enacted budget (Part BB of S3006C, signed May 9, 2025): decreases the length of ...".
Support (or no side), the owner's wording (2026-11-30): "That's now law. If this bill does more than the budget did, the
rest still needs to pass.", then a folded "Compare the two" (the Part's line, labeled "The budget (Part BB of S3006C)",
over this bill's "What it does", and the budget bill on the Senate's site), and the rows: the bill's prime sponsors first
("Ask whether the budget covered everything in the bill, and what's left."), then the usual rows in case the rest still
needs to pass (a sponsor who chairs the committee isn't asked twice). Oppose: "Changing it now would take a new bill." and one row, your legislators: "introduce a bill to
change Part BB of S3006C". A bill not matched keeps the budget calendar's lines.

**Not done:** the governor's proposal and the one-house budgets ("A similar measure is in the governor's budget"). The site
keeps only each budget bill's active print; the earlier prints' act clauses (the "", A and B versions) need one more API
request per budget bill (about 20 a year, fetch_bills.py), and their precision would need the same reading.
