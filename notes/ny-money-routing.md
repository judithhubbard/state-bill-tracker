# New York: which bills go through Finance or Ways and Means, and what that does to their timeline

Measured 2026-12-02 for the owner ("it matters to know early whether a bill will need to go through Finance / Ways and Means
and the budget, because that bill's timeline differs from a regular bill's"), on the sessions the site keeps with full
histories: 2017-18, 2019-20, 2021-22, 2023-24 and 2025-26 (the local copy of data/bills_2025.json was saved 2026-10-27, so
2026 is complete through the session and nearly so for the governor's actions). Notes only: nothing on the site changed.
The scripts were throwaway (scratchpad); the method is below so it can be rebuilt in states/ny/money.py.

Earlier work (states/ny/NOTES.md, "Not done, measured (2026-11-30)"): money words alone ("appropriates") and the sponsor
memo's fiscal section were too weak. This adds the laws a bill amends, what it does, the committee's own history and the
other house's companion, and asks a narrower question each signal can answer honestly.

## Summary

- **Routing is mostly predictable in the Assembly, much less in the Senate.** Of bills that left their first (policy)
  committee, 45% of Assembly bills went on to Ways and Means and 20% of Senate bills to Finance (25% of those leaving
  January to May; in June Senate committees send bills to Rules, and almost none go to Finance). The committee a bill sits
  in, split by whether the bill sets up a program, fund, grant, credit or reimbursement or amends a few money laws, gives
  a rate that held up on 2025-26 when worked out from 2017-24 alone: Assembly bills given 70-90% went 79%, given 90%+ went
  95%; Senate bills given 50-70% went 67%.
- **Money-committee bills wait for the budget.** Of bills that passed both houses after going through Finance or Ways and
  Means in their own house, 93% did so on or after the day that year's budget passed (77% of other bills); 77% passed in
  June. Of the bills that left a money committee, 93% (Assembly) and 88% (Senate) left on or after the budget's day.
- **They're vetoed twice as often, and for money.** 19% of such bills sent to the governor were vetoed (9% of others); 60%
  of their veto messages gave the budget as a reason (20% of others'). 85% of the vetoes that cite the budget were of
  bills that went through a money committee.
- **"Subject to appropriation" is rare in New York's laws** (see Part 3): 4 of a random 525 laws of 2023-26 make a program
  wait on an appropriation in so many words (10 have any appropriation wording), and the
  enacted appropriation bills almost never name the laws they fund, so the site can't tell from its data whether a law's
  program got money.
- **Recommendation:** a routing line ("Of bills like this that got out of the Assembly Health Committee, 8 in 10 went to
  Ways and Means next") where the rate is high, and for those bills a second set of asks, "fund it", on the budget's own
  calendar, shown from the time the bill is in its policy committee. Drafts at the end.

## Part 1: routing

### Method

- Unit: a bill (each printed base number, both houses' bills separately) in its own house, from data/bills_<session>.json's
  actions whose `chamber` is the bill's house. Budget bills and resolutions left out.
- The bill's committee is followed through its actions: "REFERRED TO X", "COMMITTED TO X", "AMEND (T) AND RECOMMIT TO X",
  "REFERENCE CHANGED TO X" put it in X; it leaves by "REPORTED AND COMMITTED TO Y", "COMMITTEE DISCHARGED AND COMMITTED TO
  Y" (Senate), "REPORTED REFERRED TO Y" (Assembly), or to the floor ("1ST REPORT CAL.", Assembly "REPORTED", "ADVANCED TO
  THIRD READING", "ORDERED TO THIRD READING ...", "RULES REPORT CAL."). Senate committee numbers ("CITIES 1") are dropped.
- "Left its first committee": the first time it left a committee that isn't Finance, Ways and Means or Rules. The outcome:
  did it go to Finance / Ways and Means at any point after that, before passing its house ("next" alone: 2,849 of 2,958
  Senate bills and 4,326 of 4,812 Assembly bills that went, went straight there; the rest through Codes or another committee).
- Signals, all from what the site already downloads:
  - *Laws amended*: the law names and sections in the record's `lawCode` ("Amd §606, Tax L; add §99-ss, St Fin L"). (The
    API's `relatedLaws` is empty for 2017-20 and for half of Assembly bills, so lawCode is used.)
  - *What it does*: words in the title, summary and act clause: sets up a program ("establishes ... program"), a body
    (office, commission, council, task force, board), a fund, grants, a tax credit, reimbursement, state aid, pensions and
    retirement, Medicaid and payment rates; also tried: exemptions, appropriations, salaries, "tax", studies, school districts.
  - *The committee's own history*: the share of bills that left that committee in earlier sessions and went to the money
    committee, by house.
  - *The other house's companion* ("same as"): already sent to its own money committee by the day the bill left its first
    committee.
- Honest rates: each rate a panel would show is worked out from other sessions only (every session left out in turn, and
  2025-26 from 2017-24 alone), then compared with what happened.

### Base rates

Bills by where they were first sent:

| House | Bills | First sent to the money committee | Left their first policy committee | ... then to the money committee |
|---|---|---|---|---|
| Senate | 47,088 | 2,004 (4.3%) | 14,871 | 2,958 (20%; Jan-May exits 25%) |
| Assembly | 53,601 | 3,665 (6.8%) | 10,684 | 4,812 (45%) |

Where bills went straight after leaving their first committee (2017-26): Senate: floor 49%, Rules 29%, Finance 19%,
another committee under 1%. Assembly: Ways and Means 40%, Codes 21%, Rules 20%, floor 19%.

By the month a bill left its first committee (share then sent to the money committee, 2017-26):

| | Jan | Feb | Mar | Apr | May | Jun |
|---|---|---|---|---|---|---|
| Senate | 21% | 24% | 28% | 30% | 24% | 0% (14 of 3,011) |
| Assembly | 25% | 41% | 44% | 47% | 48% | 53% |

The Senate's June is all Rules: in the last weeks its committees report bills to Rules, which sends them to the floor
without Finance. So for the Senate every rate below counts bills that left January to May.

By session the shares are steady: Senate (Jan-May) 25%, 25%, 21%, 26%, 28%; Assembly 47%, 42%, 44%, 48%, 44%.

What happens next: of Senate bills that left their first committee, 33% of those sent to Finance passed the Senate (63% of
the others); Assembly 35% (50%). Of bills sent to Finance, 47% ever got out (median 28 days in it for those that did); of
bills sent to Ways and Means, 74% (median 9 days: most go in May and June and out within the week).

### Signals one at a time (2017-26; precision = share of flagged bills that went; recall = share of all that went)

Words (Senate base 20% over all months, Assembly 45%):

| Signal | Senate n | precision | recall | Assembly n | precision | recall |
|---|---|---|---|---|---|---|
| sets up a program | 486 | 53% | 9% | 280 | 86% | 5% |
| reimbursement | 192 | 52% | 3% | 125 | 83% | 2% |
| Medicaid / payment rates | 127 | 50% | 2% | 131 | 90% | 2% |
| state aid / state share | 45 | 49% | 1% | 25 | 96% | 0.5% |
| pensions, retirement, service credit | 679 | 43% | 10% | 387 | 89% | 7% |
| tax credit | 408 | 43% | 6% | 180 | 58% | 2% |
| grants | 402 | 40% | 5% | 228 | 61% | 3% |
| a fund | 665 | 35% | 8% | 395 | 82% | 7% |
| sets up an office, commission, council, task force | 407 | 32% | 4% | 309 | 83% | 5% |
| appropriation | 159 | 27% | 1% | 133 | 62% | 2% |
| "tax" anywhere | 1,654 | 25% | 14% | 565 | 92% | 11% |
| a study or report | 512 | 26% | 4% | 396 | 71% | 6% |
| exemption | 887 | 17% | 5% | 546 | 76% | 9% |

Laws amended (n of 60 or more; whole laws, then sections):

- Senate, high: Social Services Law §131 75%, Tax Law §606 74% (credits), §612 70%, §210 69%, Retirement and Social Security
  Law §604 68% (the whole law 62%, n 312), State Finance Law §99 (funds) 57% (whole law 52%), Social Services Law §365
  (Medicaid) 55%, Elder Law 47%, Private Housing Finance Law 43%, Social Services Law 42%. Low: General Business Law 5%,
  Highway Law 9% (§344, memorial highway names, 1%), Penal Law 7%, Election Law 9%, Public Officers Law 6%, CPLR 6%.
- Assembly, high: Highway Law §344 (memorial highway names) 100% (138 of 138), Retirement and Social Security Law 99%, Real
  Property Tax Law 98%, Highway Law 96%, UDC Act 95%, Social Services Law §365 95%, §131 93%, State Finance Law 88%, Tax Law
  85% (most tax bills go to Ways and Means first), General Municipal Law 74%, Social Services Law 69%, Mental Hygiene Law 68%.
  Low: RPAP Law 3%, General Business Law 10%, Penal Law 9%, CPL 10%, CPLR 10%, Insurance Law 18%.

The two combined into one flag ("money signal": any of program, body, fund, grants, tax credit, reimbursement, state aid,
pensions, payment rates; or amends the Retirement and Social Security, State Finance, Social Services, Tax, Mental Hygiene,
Economic Development, Elder or Private Housing Finance Law or the UDC Act; in the Assembly also the Real Property Tax,
Highway, General Municipal and Public Authorities Law):

| | flagged | precision | recall | rate without the flag | base |
|---|---|---|---|---|---|
| Senate (Jan-May exits) | 3,470 | 46% | 54% | 16% | 25% |
| Assembly | 3,420 | 75% | 53% | 31% | 45% |

The other house's companion already in its money committee: Assembly bills 80% (vs 40% when the companion never went);
Senate bills 34% (vs 20%): the Assembly sends so much to Ways and Means that it says little about the Senate.

### The committee, with and without the signal

The committee is the strongest single signal, and the flag splits most committees clearly. 2017-26, Senate counts January
to May; "23-26" is the same share for 2023-26 alone.

| House | Committee | Left it | To money | 23-26 | With signal (n) | Without (n) |
|---|---|---|---|---|---|---|
| A | Real Property Taxation | 406 | 99% | 100% | 98% (209) | 99% (197) |
| A | Cities | 124 | 78% | 79% | 71% (17) | 79% (107) |
| A | Governmental Employees | 519 | 76% | 73% | 93% (364) | 35% (155) |
| A | Aging | 98 | 76% | 74% | 87% (75) | 39% (23) |
| A | Local Governments | 502 | 73% | 78% | 75% (156) | 71% (346) |
| A | Social Services | 193 | 69% | 74% | 77% (172) | 5% (21) |
| A | Mental Health | 191 | 63% | 69% | 63% (164) | 67% (27) |
| A | Education | 296 | 62% | 59% | 93% (81) | 51% (215) |
| A | Transportation | 511 | 59% | 62% | 96% (227) | 31% (284) |
| A | Health | 1,146 | 49% | 54% | 81% (379) | 34% (767) |
| A | Energy | 156 | 48% | 37% | 76% (62) | 30% (94) |
| A | Corporations, Authorities and Commissions | 468 | 44% | 48% | 61% (216) | 29% (252) |
| A | Correction | 294 | 44% | 46% | 71% (52) | 38% (242) |
| A | Economic Development | 255 | 42% | 49% | 79% (62) | 30% (193) |
| A | Higher Education | 254 | 41% | 36% | 88% (25) | 35% (229) |
| A | Governmental Operations | 665 | 39% | 43% | 82% (169) | 24% (496) |
| A | Labor | 324 | 33% | 34% | 51% (45) | 30% (279) |
| A | Environmental Conservation | 634 | 32% | 24% | 69% (75) | 27% (559) |
| A | Housing | 276 | 30% | 34% | 66% (91) | 12% (185) |
| A | Insurance | 383 | 16% | 13% | 29% (42) | 15% (341) |
| A | Codes | 571 | 14% | 14% | 30% (89) | 11% (482) |
| A | Judiciary | 624 | 13% | 17% | 40% (47) | 11% (577) |
| A | Consumer Affairs and Protection | 355 | 8% | 7% | 36% (45) | 4% (310) |
| S | Budget and Revenue | 185 | 80% | 76% | 81% (178) | 43% (7) |
| S | Social Services | 157 | 57% | 54% | 60% (142) | 27% (15) |
| S | Civil Service and Pensions | 535 | 56% | 76% | 65% (404) | 27% (131) |
| S | Aging | 163 | 44% | 51% | 55% (95) | 28% (68) |
| S | Procurement and Contracts | 115 | 40% | 44% | 55% (71) | 16% (44) |
| S | Children and Families | 218 | 40% | 47% | 48% (141) | 26% (77) |
| S | Crime Victims, Crime and Correction | 294 | 38% | 28% | 39% (38) | 38% (256) |
| S | Health | 962 | 34% | 37% | 51% (341) | 24% (621) |
| S | Housing, Construction and Community Development | 374 | 30% | 38% | 56% (125) | 17% (249) |
| S | Energy and Telecommunications | 410 | 28% | 31% | 57% (112) | 17% (298) |
| S | Agriculture | 211 | 27% | 18% | 74% (38) | 17% (173) |
| S | Labor | 297 | 25% | 27% | 41% (39) | 22% (258) |
| S | Environmental Conservation | 517 | 19% | 22% | 63% (70) | 12% (447) |
| S | Investigations and Government Operations | 871 | 16% | 8% | 24% (391) | 10% (480) |
| S | Transportation | 705 | 15% | 16% | 27% (75) | 14% (630) |
| S | Local Government | 803 | 13% | 16% | 22% (122) | 11% (681) |
| S | Judiciary | 544 | 12% | 12% | 26% (42) | 10% (502) |
| S | Insurance | 295 | 13% | 19% | 32% (41) | 9% (254) |
| S | Codes | 563 | 10% | 14% | 21% (56) | 9% (507) |
| S | Consumer Protection | 287 | 5% | 1% | 12% (34) | 4% (253) |

(The Assembly sends almost every bill that changes a real property tax exemption, a pension, or names a highway to Ways and
Means, whatever its cost.)

### The combined rule, and how honest its rates are

Rule: the rate for the bill's cell, (house, committee, money signal), from finished sessions, when the cell has 40 or more
bills; else the committee's rate (40 or more); else none. A panel shows it only when it differs from the house's average by
15 points or more (Assembly 45%, Senate 24%).

Worked out from 2017-24 and checked on 2025-26:

| | shown "higher" | went | shown "lower" | went | not shown | went |
|---|---|---|---|---|---|---|
| Senate (Jan-May) | 541 bills | 62% | 292 | 12% | 1,783 | 20% |
| Assembly | 568 | 81% | 631 | 19% | 642 | 37% |

Calibration (2025-26): Assembly bills given 50-70% went 71%; 70-90%, 79%; 90%+, 95%. Senate bills given 50-70% went 67%;
70-90%, 73%. Leaving each session out in turn, 2017-26, the Assembly's bands were within about 10 points of what they
said (90-100%: 96%); the Senate's were too except bills given 70-80%, which went 49% (157 bills): the Senate's few high
rates are the least steady, so the Senate's line should say "about half" or "6 in 10", not more, except Budget and Revenue.

As a yes/no flag ("likely to go to the money committee"):

| | Rule | Flagged (2025-26) | Precision | Recall |
|---|---|---|---|---|
| Assembly | cell 60% or more | 568 of 1,841 | 81% | 56% |
| Assembly | ... or the Senate companion already in Finance | 618 | 79% | 60% |
| Senate | cell 50% or more | 382 of 2,616 | 68% | 35% |
| Senate | cell 60% or more | 76 | 61% | 6% |

(The Assembly companion in Ways and Means doesn't help the Senate: 29% precision.)

So: in the Assembly a stated rate is reliable, and for about half the bills that end up in Ways and Means it's 6 in 10 or
more. In the Senate the rate is honest but rarely high: a handful of committees (Budget and Revenue, Social Services, Civil
Service and Pensions, Aging, Procurement) and program/fund bills in Health, Housing, Energy, Environmental Conservation and
Agriculture reach "about half" to 8 in 10.

## Part 2: the timeline

"Money bill" here: a bill sent to Finance or Ways and Means in its own house (the Assembly parks most Senate bills it
receives in Ways and Means, about 470 a session, while it moves its own: those don't count). 11,848 of 65,600 bills in
2017-26 (18%); 44% of the laws of 2023-26 (1,081 of 2,453).

### When they pass

Share of passages on or after the day that year's budget passed (states/ny/money.py's season facts: 2017-04-06,
2018-03-30, 2019-03-31, 2020-04-02, 2021-04-06, 2022-04-08, 2023-05-02, 2024-04-19, 2025-05-08, 2026-05-27):

| Years | | Passed both houses | after the budget | Passed the Senate | after | Passed the Assembly | after |
|---|---|---|---|---|---|---|---|
| 2017-26 (not 2020) | money | 3,554 | 93% | 5,302 | 84% | 4,325 | 86% |
| | other | 3,762 | 77% | 9,437 | 70% | 5,009 | 64% |
| 2023-26 | money | 1,549 | 89% | 2,321 | 78% | 1,756 | 80% |
| | other | 1,727 | 74% | 4,300 | 63% | 2,136 | 60% |

By year (passed both houses, after the budget): money 98, 97, 96, (2020: 93), 97, 94, 91, 92, 92, 79%; other 90, 79, 86, (69),
80, 70, 76, 74, 75, 68%. (2026's budget passed May 27, so more of everything passed "before" it, in its last weeks of May.)

By month (2017-26 without 2020; the share of each kind's passages):

| | Jan | Feb | Mar | Apr | May | Jun |
|---|---|---|---|---|---|---|
| Passed both, money | 1% | 1% | 1% | 2% | 16% | 77% |
| Passed both, other | 7% | 9% | 5% | 2% | 17% | 59% |
| Passed the Senate, money | 2% | 3% | 6% | 4% | 23% | 61% |
| Passed the Senate, other | 6% | 8% | 11% | 5% | 22% | 48% |
| Passed the Assembly, money | 3% | 2% | 5% | 4% | 26% | 61% |
| Passed the Assembly, other | 10% | 8% | 14% | 4% | 23% | 41% |

(2020's session ended in July; left out of the pooled rows.)

Leaving the money committee: of 5,241 Assembly bills reported out of Ways and Means, 93% left on or after the budget's day
(58% in June, 31% in May); Senate Finance 1,872 bills, 88% (39% in June, 41% in May). By session, Assembly 97, 96, 96, 93,
83%; Senate 98, 84, 89, 89, 75% (2025-26 lower: the late budgets of 2025 and 2026).

### What becomes of them

| Session | | Bills | Passed both | Laws | Vetoed (of sent) | Veto messages citing the budget | Folded into the budget* |
|---|---|---|---|---|---|---|---|
| 2017-18 | money | 2,697 | 708 (26%) | 543 | 164 (23%) | 104 of 163 (64%) | 6 |
| | other | 10,503 | 517 (5%) | 464 | 53 (10%) | 12 of 52 (23%) | 22 |
| 2019-20 | money | 2,137 | 626 (29%) | 495 | 131 (21%) | 68 of 127 (54%) | 5 |
| | other | 10,864 | 701 (6%) | 632 | 66 (9%) | 11 of 65 (17%) | 17 |
| 2021-22 | money | 2,259 | 809 (36%) | 672 | 135 (17%) | 76 of 133 (57%) | 18 |
| | other | 10,511 | 1,071 (10%) | 979 | 86 (8%) | 12 of 85 (14%) | 21 |
| 2023-24 | money | 2,332 | 807 (35%) | 648 | 156 (19%) | 100 of 155 (65%) | 10 |
| | other | 10,474 | 874 (8%) | 788 | 84 (10%) | 24 of 84 (29%) | 32 |
| 2025-26 | money | 2,423 | 741 (31%) | 471 | 88 (16%) | 48 of 87 (55%) | 15 |
| | other | 11,400 | 852 (7%) | 584 | 53 (8%) | 9 of 53 (17%) | 25 |
| All | money | 11,848 | 3,691 (31%) | 2,829 | 674 (19%) | 396 of 665 (60%) | 54 |
| | other | 53,752 | 4,015 (7%) | 3,447 | 342 (9%) | 68 of 339 (20%) | 117 |

\* money.py's `in_budget()`: a standalone bill whose act clause's subject is word for word an enacted budget Part's (about
half of such bills found). 2025-26's governor's actions on 2026's bills weren't all in the local copy.

"Passed both" is high for money bills because a bill sent there has already got out of one committee; it isn't a sign
the route is easier: of bills that left their first committee, those sent to the money committee passed their house about
half as often (Senate 33% vs 63%; Assembly 35% vs 50%).

Veto messages "citing the budget" are money.py's `NOT_BUDGETED` ("not accounted for in the State Financial Plan", "must be
addressed in the context of the annual budget negotiations", "unbudgeted"). 396 of the 464 such vetoes (85%) were of money bills.

Folded into the budget: most bills whose idea the enacted budget took up (117 of 171) never went to a money committee:
they sat in their policy committee while the idea moved in the governor's or a house's budget.

## Part 3: laws that need money to work

Asked by the owner on 2026-12-02: a passed bill "subject to appropriation" may do nothing without money.

### Method

- Every law of 2023-26 (signed, not a budget bill): its text as signed and the Senate sponsor's memo, from the Senate API
  (/api/3/bills/<session>/<print>, one request at a time, a random sample; see the count below). The site's own data has
  no bill text, so this was a one-time read for the measurement.
- Phrases: "subject to (the availability of) appropriation(s)", "contingent upon an appropriation", "to the extent funds
  are appropriated", "within amounts appropriated (therefor)", "within available funds", "limited to funds appropriated
  for such purpose", "from funds appropriated"; and laws carrying their own appropriation ("is hereby appropriated").
  The emergency appropriation bills that keep the state running when the budget is late (S9036 of 2024, S7766 of 2025,
  S10166 of 2026; not marked as budget bills in the API) left out.
- Funding: the enacted State Operations and Aid to Localities bills of 2023-26 (S4000D/A3003D, S8300D/A8803D,
  A3000D/S3003D, A10000D/S9003D; full texts, 2-4 MB each) searched for each law of 2023-25 by chapter ("chapter 481 of the
  laws of 2023") and by the name of the program, fund or body it creates.

### Results

A random sample of 525 of the 2,453 laws of 2023-26 (the emergency appropriation bills aside; 236 of them, 45%, went
through a money committee, as of all laws):

- 10 (1.9%) have any of the phrases; 8 of the 10 went through a money committee.
  - 4 make a program depend on money: S2399 of 2023 (secure choice savings program, "Subject to appropriation"), A6156 of
    2023 (a retirement incentive, "subject to the appropriation"), A3939 of 2025 (the Office for the Aging's guide, "to the
    extent funds are appropriated for such purpose"), A9076 of 2023 (library construction aid, "limited to funds
    appropriated for such purpose").
  - 4 are collective bargaining agreements that carry their own appropriation ("is hereby appropriated": S9820 of 2024,
    S8383 and S10655 of 2025, A11534 of 2026), and 2 pay "from funds appropriated" for a budget item (A9849 of 2024, teacher
    evaluations; S10102 of 2026, the fiscal plan).
- So under 1% of New York's laws say in so many words that they wait for an appropriation (about 20 of 2,453, scaled up).
  New York's laws that cost money usually just direct an agency to do something; whether it's done depends on the agency's
  budget, which the law doesn't mention.
- The Senate sponsor's memo isn't a better guide: half the sampled laws have no memo with a fiscal section (Assembly bills
  have none in the API), 42% say "None", "Minimal" or "To be determined", and of the 8% that say something else most are
  still not costs ("no budget implications", "potential increased tax revenue", "Click here to enter text").

- The appropriation bills almost never cite a law by chapter: 1 of 2,137 laws of 2023-25 (chapter 481 of 2023, the Early
  Mail Voter Act, in 2024's Aid to Localities). They fund by agency and purpose in their own words.
- Of 145 laws of 2023-25 that went through a money committee and name a program, fund or body they create, 9 have that
  name in a later enacted appropriation bill, and some of those are generic ("infrastructure trust fund", "disadvantaged
  communities"); 136 don't, including real programs ("community-based paramedicine demonstration program", S6749B of 2023;
  "minority and women-owned business enterprise fund", A989 of 2023). So matching names doesn't tell whether a law was funded.
- About 111 laws of 2023-26 (4.5%) create a program, fund, grant, credit, reimbursement or state aid by their title or
  summary's opening; 60 of them went through a money committee.

So the site can't honestly say "this law was funded" or "wasn't". It can say what's true of the kind: a law that sets up a
program needs money in a budget to start, and the place to ask is the next budget.

## Recommendation

What the panel should say, for which bills, and when. All for New York only, as `STATE.budgetSeason` and moneyFacts are now.

### 1. A routing line, while the bill is in its policy committee

For a bill in committee (stage 0, its current committee not Finance, Ways and Means or Rules), in the step's context lines
(where `stepOdds()`'s committee line is), when its cell's rate (above) differs from the house's average by 15 points or more
and the cell has 40 or more bills in the finished sessions shown. In the Senate only January to May (from June, Senate
committees send bills to Rules); in the Assembly all session.

- High: "Of bills like this that got out of the Assembly Health Committee in 2017–24, 8 in 10 went to Ways and Means
  next, where most bills wait for the budget."
  - "like this" has a tip naming the signal that applies, from the record: "bills that set up a program" / "a fund" /
    "grants" / "a tax credit" / "reimbursements" / "pension and retirement bills" / "bills changing the Social Services Law";
    with no signal and a committee-wide rate: "Of bills that got out of the Assembly Real Property Taxation Committee ...".
  - Rates as "N in 10" (rounded), the years named. Senate: "about half" for 45-55%.
- Low: shown only folded, under the committee's odds, as context, not as news: "Most bills that get out of the Senate Codes
  Committee go to the floor or to Rules next; 1 in 10 went to Finance."
- Already in a money committee (as now: `budgetStep()`) or with the Assembly bill's Senate companion already in Finance: "Its
  Senate version is in the Finance Committee; 8 in 10 Assembly bills like that go to Ways and Means too."

Data: a new `moneyRoute` in money.py's facts (by house and committee: [bills, went] with and without the signal), and each
bill's signal in its list-part flags (one bit). About 2 KB a session.

### 2. The timeline, said once, for likely money bills

In the same place, after the routing line (or alone when the bill is in Finance or Ways and Means): "Bills that go through
Ways and Means almost never pass before the budget: of those that passed both houses in 2017–26, 93% did so after it, most
in June." The numbers from `money_facts()` (the "after" counts it already keeps, per year, plus a passed-both count).

### 3. Two asks for a likely money bill: pass it, and fund it

Now `budgetStep()` (the funding rows) appears only when the bill is in Finance or Ways and Means and the decision looks
higher up (`holdUp()`). For a likely money bill (flag: the cell 60% or more in the Assembly, 50% or more in the Senate; or
the companion already in its money committee; or the bill in a money committee) show both, as two groups of rows:

- **To pass it** (as now): the committee's chair and members, your legislators, the leader when `holdUp()` says so.
- **To fund it** (budgetStep()'s rows, by season, from the day the bill is in its policy committee):
  - October to the governor's budget (season "prep"): "The governor's office is writing the budget now; it's due January
    21. If this bill passes, it will need money in the budget." Row: the governor's office, "include it in the executive
    budget". (The owner named the Division of the Budget: its director and its contact page could be a row here, once
    added to the contact book; the site has no Division of the Budget contact now.)
  - The governor's budget to the end of February ("hearings"): "Each legislator sends the leaders a list of budget priorities
    in January and February." Rows: your legislators, "put it on your budget priority list and in your house's budget"; the
    governor's office, "add it in the 30-day amendments" (until about Feb 20); the hearings' testimony.
  - March ("onehouse"): your legislators and the leaders, "put it in your house's budget".
  - From the one-house budgets to the budget's passage ("final"): the governor and the leaders, "include it in the final budget".
  - After the budget passes ("after"): one line, as now, plus the plain fact: "If its cost isn't in the budget, the governor
    often vetoes it (57 of 140 vetoes in 2025 gave that reason)."
  - Opposed: the same people, "keep it out of the budget" (as now).
- The funding rows go first from October to the budget's passage (that's what decides it then), and after the passage
  rows from the budget's passage to the session's end. A likely money bill in the "after" season keeps the one line only.

### 4. After it becomes law

For a law that went through a money committee and sets up a program, fund, grant, credit or reimbursement (about 60 laws in
2023-26), in budget season after it's signed: "Laws that set up a program need money in the budget to start. To fund it,
ask your legislators to put it in the 2027 budget." Rows: your legislators and the governor's office, with budgetStep()'s
seasons. Never "it wasn't funded": the site can't tell (Part 3).

### What not to do

- Don't flag Senate bills from words alone (46% precision), or Senate bills leaving committee in June.
- Don't use the sponsor memo's fiscal section (earlier note) or "subject to appropriation" (Part 3) to pick bills.
- Don't say a law was or wasn't funded.
