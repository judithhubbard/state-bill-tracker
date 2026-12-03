# Bills and the budget: what to ask for, whom to ask, and when

Research notes, 2026-11-30, for the owner's question: "What bills in NY and other states need to be included in the
budget to move forward? I'm not sure how bills relate to the budget." Written so the site can tell visitors what to
ask for, whom, and when, and tell them when a bill's idea is already in a published budget.

Sources are linked after each claim. **(data)** means counted from this repo's own downloaded data on 2026-11-30.
**(K)** means from general knowledge of the state's process, not checked against a source for these notes: verify
before the site says it. NCSL and Ballotpedia were not fetched (they bar robots).

---

## One-page summary (plain words)

**Two ways a bill depends on the budget.**

1. **The budget can *be* the bill.** In many states the budget isn't just numbers. New York's budget comes as ten
   bills: five that spend money and five "Article VII" bills that change ordinary law, each split into dozens of
   "Parts". A Part can do exactly what a stand-alone bill proposes. Bail changes, discovery rules, Good Cause eviction,
   phones in schools and involuntary commitment all became law this way, inside the budget (table below). When that
   happens the stand-alone bill never moves. It sits "in committee" forever, though its idea is law.
2. **A bill that costs money waits for the budget.** Bills with a cost go to the money committee (New York: Senate
   Finance, Assembly Ways and Means), which usually holds them until the budget is settled. In New York, most bills
   that leave the money committees do so in May and June, after the budget (data). In California, bills with a cost
   are decided all on one day, the Appropriations "suspense file" hearing, in mid-May (and mid-August for the other
   house's bills). About a quarter to a third are killed that day, without debate.

**New York's calendar and who to ask (support; reverse the ask to oppose):**

| When | What happens | What to ask | Whom |
|---|---|---|---|
| Oct–Dec (now) | The governor's budget office writes the executive budget | "Put this in the executive budget" | Governor's office (Division of the Budget, the agency) |
| Mid/late January (by Feb 1 after a governor's election, so by Feb 1, 2027) | Executive budget published | If it's in: thank the governor, ask legislators to keep it. If not: ask for it in the 30-day amendments or the one-house budget | Governor; your legislators |
| Late Jan–late Feb | Joint budget hearings (anyone may send written testimony); 30-day amendments (about Feb 20) | Testify; ask the governor to add it | Senate Finance and Assembly Ways and Means chairs; governor |
| Early March (Mar 9–13 recently) | Each house publishes its "one-house budget" | "Put it in your house's budget" (before it's printed: late Feb–early March) | Your senator and assemblymember, the Majority Leader and Speaker, the money committee chairs |
| Mid-March to April 1 (often May) | Leaders and governor negotiate the final budget | "Keep it in the final budget" / "Take it out" | Governor, Speaker, Senate Majority Leader |
| After the budget passes (April–June) | Money committees release bills with costs; session ends in early June | "Move the bill out of Finance / Ways and Means" | Money committee chair, the leader |

**Can the site tell when a bill's idea is in a budget?** For New York, partly, and better than in most states. The
Senate's API already serves every version of each budget bill: the governor's original, the 30-day amendments, each
house's one-house version and the final one, each with a list of its Parts and what each does. The budget bills
**don't name the stand-alone bills** they replace. A match has to come from the subject. A first test on the 2025
education/labor/housing bill found convincing matches for about a third of its Parts (the unemployment benefit for
striking workers, S4476/A3654; the housing access voucher program, S72/A1704), all still shown "In committee" today.
Matching by wording alone isn't safe to show as fact. It is safe as a hint ("A similar measure is in the governor's
budget, Part HH of S.9006"), or once a person confirms it.

**Elsewhere:** Minnesota is the one state whose official summaries name the source bill of each provision, and the
site already uses them. Congress links bills through congress.gov's "related bills" and "incorporated" lines. In
California, trailer bills and suspense dates are clear, but trailer bills name subjects, not bills. Most other states
range from "the budget carries policy and names no bills" to "the budget is money only, so nothing to match."

**Ranked suggestions** are at the end (section 5). The top three:

1. A dated New York "budget season" line on bills likely to depend on the budget: who to ask at each step.
2. California suspense-file dates and odds on bills placed on suspense.
3. New York "in the budget" hints for stand-alone bills, from the budget bills' Parts in each version.

---

## 1. New York in depth

### 1.1 The rules

- **Article VII of the Constitution governs the budget.** The governor submits appropriation bills (state operations,
  aid to localities, capital projects, debt service, and the Legislature and judiciary) plus "Article VII bills" that
  change state law on programs and revenues. Division of the Budget, Citizen's Guide:
  https://www.budget.ny.gov/pubs/archive/fy26/ex/book/citizensguide.pdf (the fetch failed on 2026-11-30, so this is
  taken from the search engine's quotation of it). The summary of budget documents is at
  https://www.budget.ny.gov/pubs/archive/fy23/ex/book/summaryofbudgetdocs.pdf.
- **Submission date:** on or before the second Tuesday after the Legislature convenes, or by February 1 in the year
  after a governor's election (same Citizen's Guide). In the data, the budget bills were introduced 2023-02-01,
  2024-01-17, 2025-01-22 and 2026-01-21 (data). **2027 follows the 2026 election, so the budget is due by Feb 1, 2027.**
- **30-day amendments:** the governor may amend the budget bills within 30 days of submission (Citizen's Guide). In
  the data these are the "A" prints: 2025-02-21 and 2026-02-20 (data).
- **The Legislature can't rewrite the governor's appropriation bills.** It "may not alter an appropriation bill
  submitted by the governor except to strike out or reduce items therein". It may add items only "stated separately",
  and those additions need the governor's approval (Art. VII §4:
  https://www.nysenate.gov/legislation/laws/CNS/A7S4). The Court of Appeals upheld that limit in 2004 (*Pataki v.
  NYS Assembly* / *Silver v. Pataki*). The plurality said a governor "should not put into such a bill essentially
  non-fiscal or non-budgetary legislation", but it found no violation and set no remedy. The dissent said the
  Legislature "must either accept the conditions imposed by the Governor or refuse to fund the program"
  (https://law.cornell.edu/nyctap/I04_0160.htm). This is why the governor has so much leverage over policy placed in
  the budget. Art. VII §6 (no provision in an appropriation bill "unless it relates specifically to some particular
  appropriation") is the only explicit limit (same decision).
- **Article VII language bills are amended by agreement.** In practice the houses and the governor negotiate, and the
  final versions are agreed texts (the Citizen's Guide says the houses "amend the Governor's proposed bills to reflect
  their agreement").
- **Conference committees:** the 2007 Budget Reform Act called for joint budget conference committees early in the
  process (https://nysenate.gov/newsroom/in-the-news/2007/john-j-flanagan/senator-flanagan-announces-budget-reform-signed-law).
  Senators have said since that they were often skipped
  (https://nysenate.gov/newsroom/press-releases/2007/liz-krueger/statement-state-senator-liz-krueger-2007-new-york-state?page=25).
  The real decisions are made by the governor, the Speaker and the Senate Majority Leader ("three people in a room").
  (K, but universally reported.)
- **Joint legislative budget hearings:** for the 2026–27 budget these ran January 27 to late February 2026. Anyone
  may send written testimony to wamchair@nyassembly.gov and financechair@nysenate.gov by 5 p.m. on the hearing day,
  and in-person requests were due January 28
  (https://www.nysenate.gov/newsroom/press-releases/2026/liz-krueger/legislature-announces-2026-joint-legislative-budget;
  form: https://www.assembly.ny.gov/comm/WAM/2026hearing_signup).
- **One-house budgets:** each house passes a budget resolution and prints its own versions of the budget bills. In
  2025 the Senate unveiled its resolution March 11 and passed it (R.488) on March 13
  (https://www.nysenate.gov/newsroom/press-releases/2025/jeremy-cooney/senator-cooney-announces-passage-senate-one-house-budget;
  transcript https://www.nysenate.gov/transcripts/2025-03-13t1125). Members' releases name what they won in it, for
  example "$22 million for the implementation of Daniel's Law (S3670)"
  (https://www.nysenate.gov/print/pdf/node/12057361). In the data, each house's own amended prints ("B") are dated
  2025-03-10 and 2026-03-09 (data).
- **Final budget, and how late it has come** (the last Article VII or appropriation bill to pass both houses, data):

  | Fiscal year | Last budget bill passed | Signed |
  |---|---|---|
  | 2017–18 | Apr 9, 2017 | Apr 10–20 |
  | 2018–19 | Mar 30–31, 2018 | Apr 12 |
  | 2019–20 | Mar 31, 2019 | Apr 12 |
  | 2020–21 | Apr 2, 2020 | Apr 3–15 |
  | 2021–22 | Apr 7, 2021 | Apr 16–19 |
  | 2022–23 | Apr 8–9, 2022 | Apr 9–21 |
  | 2023–24 | May 2, 2023 | May 3–12 |
  | 2024–25 | Apr 20, 2024 | Apr 20–May 1 |
  | 2025–26 | May 8, 2025 | May 9–20 |
  | 2026–27 | May 27, 2026 | May 26–Jun 9 |

  The fiscal year starts April 1. Since 2023 the budget has passed one to two months late. Interim "extender" bills
  keep the government running meanwhile; they aren't flagged as budget bills in the API's data.

### 1.2 What kinds of policy go into the budget: examples checked in the data

Each was checked in the enacted Article VII bill's own summary (Senate API, `data/bills_<year>.json`):

| Year | Bill (chapter) | Part | What it did |
|---|---|---|---|
| 2019 | S1509C (REV, ch. 59) | JJJ, LLL | Bail ("securing orders") and new criminal discovery rules |
| 2019 | S1508C (TED, ch. 58) | H | Plastic carryout bag ban |
| 2020 | S7506B (ELFA, ch. 56) | UU, GGG | Bail changes ("securing orders and pretrial proceedings"); the emergency or disaster treatment protection act |
| 2021 | S2509C (REV, ch. 59) | Y | Mobile sports wagering |
| 2022 | S8006C (ELFA, ch. 56) | UU | Bail and discovery changes; involuntary commitment pending release |
| 2023 | A3006C (ELFA, ch. 56) | VV, S | Bail ("relates to setting bail"); minimum wage increases |
| 2024 | S8306C (ELFA, ch. 56) | HH | Good Cause eviction law |
| 2025 | S3006C (ELFA, ch. 56) | C, LL | Phones ("internet-enabled devices") in schools; discovery reform |
| 2025 | S3007C (HMH, ch. 57) | EE | Involuntary admission and assisted outpatient treatment |
| 2026 | S9005C (PPGG, ch. 55) | LL (subparts) | Mask ban for police interacting with the public; immigrant protections ("sensitive location protection act") |

A former budget official argues that about half of the 176 provisions in a recent budget's Article VII bills were
non-fiscal, and that before 2015 such items were rare (E.J. McMahon, commentary:
https://ejmcmahon.substack.com/p/new-yorks-budget-is-more-overstuffed).

**What tends to go in:** the governor's own priorities (program bills she wants to negotiate as a package), anything
with a big cost or revenue effect (school aid, Medicaid, taxes, tax credits, housing programs), "extenders" of
expiring laws, and trades among the three leaders, including criminal-justice and housing deals the houses wouldn't pass
alone. **What can't wait for the budget:** a bill with no cost and no tie to the governor's agenda simply goes through
the regular committees, usually after the budget, in May–June.

### 1.3 Bills with costs: the money committees

- New York's profile text: "Any bill that costs the state money goes here after its subject committee"
  (states/ny/profile.js, Finance).
- **When they move (data):** of the 3,245 bills of 2025–26 sent to Ways and Means or Finance, about 1,750 moved on.
  Of those, 789 left in May–June 2025 and 558 in May–June 2026, against about 140 in January–April 2025 and 246 in
  January–April 2026. In 2023–24 the pattern was the same (825 in May–June 2023, 720 in May–June 2024). About 45% never
  moved on. So **a bill with a cost mostly moves after the budget**, in the session's last six weeks.
- The site already says this for NY bills stuck in a money committee whose members mostly sponsor them, before the
  budget passes: "include it in the budget" (tracker.html `holdUp()`, `budgetPassed()`, which reads the API's `budget`
  flag and treats the budget as passed once a flagged bill passes both houses this year).

### 1.4 Can the site tell when a bill's idea is in a published NY budget?

**What the published documents contain:**

- **The budget bills themselves (Senate API, which the site already downloads).** Each Article VII bill's
  `actClause` lists its Parts ("to amend the education law, in relation to ... (Part C)"), and the bill's summary
  lists the Parts in plain words. Checked 2026-11-30 on 2025's S3006: the summary is 6,378 characters, and the API
  keeps **every version**:

  | Version | Date | What it is | Parts |
  |---|---|---|---|
  | (none) | 2025-01-22 | Governor's executive budget | 27 |
  | A | 2025-02-21 | 30-day amendments | 27 (S3005A: 30 → 34) |
  | B | 2025-03-10 | Each house's one-house version (S3006B is the Senate's, A3006B the Assembly's; they differ) | Senate 67, Assembly 38 |
  | C | 2025-05-07 | Final, enacted | 37 |

  So the API can show, for each Part, whether it was in the governor's budget, in either house's one-house budget, and
  in the final one. Today's fetch (fetch_bills.py) keeps only the active version's summary and act clause, so the
  earlier versions would need one more request per budget bill (about 20 bills a year).
- **Do they cite stand-alone bill numbers? No.** The full texts of S3005, S3006 and S3007 (every version, 230,000 to
  670,000 characters each) contain almost no other bill numbers. The few there ("S.6559/A.8403", "S.7578-C/A.8549-C")
  are other bills of the same year that the budget amends or refers to, not the sources of its Parts. The Division of
  the Budget's memoranda and the houses' budget summaries describe subjects. Members' press releases sometimes name a
  bill ("Daniel's Law (S3670)", above), but not systematically.
- **The one-house budget resolutions** (Senate R.488 of 2025) are resolutions, which the site leaves out. Their
  narratives name programs and dollar amounts, not bill numbers (K).

**How reliable matching would be:** the Legislative Bill Drafting Commission drafts both the budget and most
stand-alone bills, so a Part's "in relation to ..." words often match a stand-alone bill's act clause. A quick test
(2026-11-30) compared each Part of S3006C (2025) with every 2025–26 stand-alone bill's act clause by word overlap:

- High overlap (0.6 or more) found the right stand-alone bill for about a dozen Parts:
  - striking workers' unemployment, BB: S4476/A3654
  - housing access voucher pilot, HH: S72/A1704
  - unemployment benefit maximum, KK: A3904
  - Mount Vernon schools monitor, FF: A7575
  - Buffalo parking authority, JJ: A7281
  - shelter rent tax, L: S7123/A7987
  - condo conversion for homeownership, GG: S1354/A4954
  - child care maintenance of effort, CC
  - child labor penalties, W: S7653/A6868

  Nearly all are still shown "In committee" in 2026.
- Low overlap was wrong or meaningless. "Discovery reform" (Part LL) matched 0.2 to unrelated discovery bills, and
  "internet-enabled devices" (Part C) matched a crosswalk bill. Broad Parts ("contracts for excellence; foundation aid
  ...") match nothing.
- Bills introduced after the budget passed (S2001 of June 2026, S9418) matched, and must be excluded: only bills that
  existed before the version's date count.
- **Verdict:** on act-clause overlap alone, precision is perhaps 80% at a strict threshold, and recall is unknown and
  probably low for broad Parts. Good enough for a hint worded as "similar", or as a candidate list for the owner to
  confirm. Not good enough to change a bill's status to "became law in the budget" without review. Comparing sections of
  law amended (each Part names the law and often the section; the site keeps `lawSection`/`laws` for stand-alone bills)
  would sharpen it.

**Done (2026-11-30):** the enacted budget's Parts (money.py's `in_budget()`), then the earlier prints, the governor's
and each house's (`earlier()`, states/ny/budget_prints.py): about 97-100% right when read; states/ny/NOTES.md has the
measurements and the panel's wording.

**How it changes the ask** (for the site's wording):

| Where the idea is | Supporter's ask | Opponent's ask | Whom |
|---|---|---|---|
| Not in any budget yet (Oct–Jan) | "Include it in the executive budget" | (none yet; watch) | Governor's office |
| In the executive budget (Jan–Feb) | "Keep it in the budget" | "Take it out of the budget" | Your legislators; money committee chairs |
| In one house's budget only (March) | "Keep it in the final budget" | "Leave it out of the final budget" | The other house's leader; the governor |
| In both houses' budgets, not the governor's | "Agree to it in the final budget" | (same, reversed) | Governor |
| In the enacted budget | No ask: the stand-alone bill's push is over ("Became law in the budget, Part HH of S.3006C") | Repeal or chapter-amendment bills; the next budget | (none) |
| Dropped from the final budget | Push the stand-alone bill after the budget (May–June) | (none) | Committee chair; the leader |

---

## 2. California: the suspense file and trailer bills

- **Suspense file.** Bills costing $150,000 or more (Assembly), or $50,000 to the General Fund or $150,000 to a
  special fund (Senate), go on Appropriations' suspense file after their regular hearing. They are then decided at a
  vote-only hearing before the fiscal deadline, "alphabetically by author" with "no public testimony". Bills either
  go to the floor or are "held in committee and under submission". Senate Rule 28.8 sends bills with insignificant
  costs straight to the floor (Senate Appropriations FAQ: https://sapro.senate.ca.gov/FAQs). The chairs decide in
  advance, in private, and the hearing announces the results. In May 2025 the Senate held 29% of 432 bills and the
  Assembly 35% of 666 (CalMatters:
  https://calmatters.org/politics/2025/05/california-legislature-budget-deficit-suspense-file/).
- **In the site's data (data):** 2,440 of 4,821 AB/SB bills of 2023–24, and 2,359 of 4,243 of 2025–26, went on an
  Appropriations suspense file at least once (about half of all bills). Over a session, Assembly Appropriations held
  about 22–24% of bills taken up and Senate Appropriations about 17–19%. Suspense days, read from the "Held under
  submission" lines:

  | Session | Assembly (May, own bills) | Senate (August/September, Assembly bills) |
  |---|---|---|
  | 2023 | May 18 | Sept 1 |
  | 2024 | May 16 | Aug 15 |
  | 2025 | May 23 | Aug 29 |
  | 2026 | May 14 | Aug 13 |

  The Senate's own suspense day for its bills falls the same May day. So for any bill with a real cost, **the
  suspense day is the key day of its year**, bigger than the budget for most bills.
- **Who to ask, and when:** the Appropriations chair, your own legislator, and the Speaker or Pro Tem (leadership
  shapes the lists), in the two weeks before the suspense day. Sponsors also amend bills to cut costs (K).
- **The budget and trailer bills.** The budget bill must pass by June 15. Related bills ("budget bill junior",
  trailer bills) are "other bills providing for appropriations related to the budget bill", passed by majority vote
  and effective at once, and only if the budget bill names them (Cal. Const. art. IV §12:
  https://law.justia.com/constitution/california/article-iv/section-12/; commentary:
  https://capitolweekly.net/constitutional-rules-for-the-state-budget/). Trailer bills carry real policy (K: e.g.
  housing and CEQA changes in 2025). They start as placeholder bills in January ("Budget Act of 2025.", which
  states/omnibus.py already leaves out) and are filled in late June. Their Legislative Counsel's Digest (the site has
  digests) describes changes by subject and doesn't cite stand-alone bills (K). Matching would have to use subject and
  code sections, as in New York.
- **Detection:** "on the suspense file" and "held under submission" are exact, already in the history. Suspense day
  can be predicted from the Joint Rule 61 calendar or from the committee's hearing list (the site reads committee
  hearings: convert.py's hearings). Trailer-bill matching works like New York's, but with no "versions by house" step.
  The houses don't publish one-house trailer bills; they publish a joint legislative budget plan in June (K).

---

## 3. Other states, grouped by how the budget meets ordinary bills

### 3.1 The groups: key decision point, when, who decides

**A. The budget carries policy: governor proposes, leaders negotiate a policy-laden budget package.** New York;
Wisconsin (the biennial budget bill "can include the major public policy items supported by the governor and the
legislators", LRB Blue Book:
https://docs.legis.wisconsin.gov/misc/lrb/blue_book/2021_2022/110_legislature_and_state_budget.pdf; a 2015 bill
proposed stripping nonfiscal items: https://docs.legis.wisconsin.gov/2015/related/proposals/ab329); and (K) Ohio,
North Carolina, Massachusetts (the budget's "outside sections"), Connecticut ("implementer" bills), Illinois (the
"BIMP" budget implementation bill), Pennsylvania (Fiscal Code, School Code and Tax Code bills alongside the general
appropriation bill), New Hampshire (HB 2, the policy "trailer" to HB 1), Maine and Rhode Island (budget Parts or
Articles), Vermont ("big bill"), Maryland (BRFA), Kansas and Iowa (omnibus appropriation bills with policy), Michigan
("boilerplate"), Virginia (budget "language amendments"), New Jersey (budget language), Delaware (epilogue language)
and DC (the Council's Budget Support Act).

- *Decision points:* the governor's proposal (Jan–Feb, or the year before in biennial states); each house's version
  (spring); the final conference or leaders' deal (spring to June 30).
- *Who:* governor and budget office, then the money committee chairs and the leaders.
- *Citizen ask:* get it into the governor's proposal (fall); get it into a house's version (through your legislator
  and the money committee chair); keep it in or out of the final deal.
- **Virginia is a special case worth showing:** members file budget amendments in January. The House deadline is
  usually 5 p.m. on the first Friday of the session; it was January 16, 2026 (House Appropriations FAQ:
  https://hac.virginia.gov/general/faq.htm; form:
  https://hac.virginia.gov/Committee/files/2026/2026%20House%20Budget%20Amendment%20Form%2012-17-25%20-%20Form%20Fillable.pdf).
  So "ask your delegate to file a budget amendment by mid-January" is a concrete, datable ask. Amendments are public at
  budget.lis.virginia.gov (https://budget.lis.virginia.gov/amendment/2026/2/HB30/Enrolled/GR/).

**B. The budget is money only; policy goes in named companion bills.**

- California: trailer bills, above.
- Florida: the General Appropriations Act may not carry other subjects (Art. III §12), so an annual "implementing
  bill" (HB 5003) and "conforming bills" change statutes to match it (Florida Bar Journal:
  https://www.floridabar.org/the-florida-bar-journal/evaluating-proviso-in-the-state-budget-is-the-florida-legislature-complying-with-the-constitution/;
  HB 5003 of 2024: https://flsenate.gov/Session/Bill/2024/5003/ByVersion).
- Washington: the operating budget plus bills "necessary to implement the budget", which are exempt from cutoff
  deadlines (cutoff lists: https://leg.wa.gov/media/l0kbdc25/2026-2nd-cutoff.pdf).
- Arizona: budget reconciliation bills by subject (K).
- Colorado: the Long Bill and "orbital" bills (K).
- Texas: the General Appropriations Act and its riders, plus separate bills (Article IX contingency sections name bills: checked 2026-12-02, below).
- Missouri: HB 1–13, appropriations only (K).
- Georgia, Alabama, Mississippi, Louisiana (HB 1), Tennessee, Oklahoma, Kentucky, Indiana, South Carolina (whose
  one-year "provisos" do carry policy), Arkansas, Idaho, Montana (HB 2), Wyoming, North and South Dakota, West
  Virginia, Alaska, New Mexico (HB 2) (K).
- *Decision point:* the companion bill is drafted in the final weeks, usually by leaders and money committee staff.
  For ordinary bills with costs, the money committee's decision matters more.

**C. Bills with a cost go to the money committee and wait on budget decisions.** Almost every state does this to some
degree. The strongest, most datable forms:

- **California's suspense file** (above): one day, mid-May and mid-August.
- **Oregon (checked 2026-12-02):** the presiding officer may name the Joint Committee on Ways and Means behind a bill's
  policy committee when it's first referred, and may rescind it at the committee's request (House Rule 9.01(3)-(4),
  Senate Rule 8.40; oregonlegislature.gov's 2025-26 rules). (The LFO link once given here,
  2008-2_referral_of_measure_JWM.pdf, is about park closures.) Ways and Means is exempt from the committee deadlines (HCR 15
  of 2025). Measured: of policy bills sent there, 103 of 420 (2023) and 108 of 498 (2025) became law (LFO's 2025-27 Budget
  Highlights: "494 policy bills were referred ... 108 were passed out"), nearly all leaving it in June. Built:
  states/or/money.py.
- **Nebraska (checked 2026-12-02):** a bill needing an appropriation for a new or changed program gets an "A bill" (LB
  123A), drafted from the fiscal note at the Appropriations chair's direction, voted on right after the main bill (Rule 5,
  Sec. 7(f)-(g)); General Fund A bills wait for the budget in a 90-day session (Rule 8, Sec. 5). Measured: 73 of 106
  (2023-24) and 60 of 74 (2025-26) bills with an A bill became law. Built: states/ne/money.py.
- **Utah (checked 2026-12-02):** a "fiscal note bill" ($20,000 or more to the General Fund, Income Tax Fund or Uniform
  School Fund) is held by the other house until legislators rank them near the end; each is passed or defeated by noon on
  the 44th day (Joint Rule JR4-4-101); Executive Appropriations makes the final decisions by the last Friday (JR3-2-402).
  Measured: 244 of 282 held bills became law in 2024-26, most in the last three days. Built: states/ut/money.py.
- **Texas (checked 2026-12-02, in part):** LBB fiscal notes before a committee's final vote (Senate Rule 7.09(b)); the
  General Appropriations Act's Article IX contingency sections fund named bills "due to enactment of" them (Sec. 18.36 of
  the 2025 act, from search excerpts; the text wasn't reachable from here). Measured: bills sent to House Appropriations
  (26 of 189 laws, 2021-25) and Senate Finance (170 of 561), nearly all passed in May. Built: states/tx/money.py.
- **Wisconsin (checked 2026-12-03, Wis. Stats. and LFB Informational Paper 80, 2025):** bills that appropriate money or
  change revenue go to the Joint Committee on Finance before passing (s. 13.093(1)); in a budget year none costing over
  $10,000 a year may pass either house until the budget has passed both, except emergency bills (s. 16.47(2)). The
  governor's budget is due the last Tuesday in January unless extended (s. 16.45; 19 of the last 20 were). Joint Finance's
  first vote in 2023 struck all 143 non-fiscal policy items from the governor's budget. Measured: 55 of 76 bills sent to
  Joint Finance in 2023-24 became law, 51 after the budget (81, 54, 49 in 2025-26). Built: states/wi/money.py.
- **Ohio (checked 2026-12-03, LSC's Guidebook, Chapter 8):** the governor's budget within four weeks of the General
  Assembly's organization, or by March 15 in a new governor's first year (2027); House Finance, the House (April), Senate
  Finance, the Senate (June), a conference committee by June 30. Measured: bills sent to House Finance 15 of 100 became law
  (2021-24), Senate Finance 16 of 49. Built: states/oh/money.py.
- **Pennsylvania (checked 2026-12-03, the House's and Senate's 2025-26 rules on palegis.us; 71 P.S. § 233):** a bill that
  may cost the state or local governments money, or lose revenue, gets no final vote until it has gone to Appropriations
  for a fiscal note (House Rule 19(a), Senate Rule 12(p)(1)(ii)); the budget by the first full week in February (March for
  a governor elected to a first term), due June 30 and late each of the last four years (Aug 3, 2023; Jul 11, 2024; Nov
  12, 2025; Jul 12, 2026). Measured (2023-24): 552 House bills sent to Appropriations after a policy committee, 522 then
  passed the House; Senate 410, 317: a fiscal note step, not a sign of cost. Built: states/pa/money.py.
- **Illinois (checked 2026-12-03, FindLaw's copies; ilga.gov bars robots):** the budget address the third Wednesday in
  February (15 ILCS 20/50-5); after May 31 a bill needs three-fifths of each house to take effect before the next June 1
  (Const. art. IV, sec. 10); fiscal notes before second reading when requested (25 ILCS 50/1). Measured (2021-24):
  appropriation bills ("$" titles) 6 of 917 became law; bills sent to appropriations committees: House 45 of 621, Senate
  18 of 422. Built: states/il/money.py.
- **North Carolina (checked 2026-12-03, ncleg.gov):** House Rule 38(a) and Senate Rule 42(a): bills carrying a state
  appropriation (or, in the House, needing substantial state money) go to Appropriations before the floor; 38(b) and 42(b):
  revenue, tax, fee and bond bills go to Finance; both exempt from crossover. The governor's budget on a day set by joint
  resolution (G.S. 143C-3-5); due June 15 (odd years) or June 30 (even), else spending continues at last year's level
  (143C-5-4); the 2025-27 budget was enacted July 2026. Measured (2023-24): House bills sent straight to Appropriations 240,
  none became law; Appropriations named behind a policy committee 67, 4. Built: states/nc/money.py.
- **Michigan (checked 2026-12-03, legislature.mi.gov):** a bill needing an appropriation is an appropriation bill, and a
  house acts on the budget bills before passing one for items not in the budget (Const. art. IV, sec. 31); Senate Rule
  3.602 sends appropriation bills to Appropriations, the House has no such rule. Measured (2023-24): bills sent to House
  Appropriations 80, 38 laws; Senate 69, 21; many about fees and property, so the asks are only for "Funding for ...;
  provide for" titles. Built: states/mi/money.py.
- **New Jersey (checked 2026-12-03, the 2026-27 rules):** Senate Rule 12:11 and General Assembly Rule 10:18a: a bill
  involving $100,000 or more goes to the money committee once its first committee reports it. Measured (2022-25): second
  references Assembly 919 versions, 446 laws; Senate 1,055, 388. Built: states/nj/money.py.
- **Massachusetts (checked 2026-12-03, malegislature.gov):** House Rule 33 and Senate Rule 27 send bills that spend public
  money to Ways and Means; no other appropriation bill before the general one except on the governor's recommendation
  (Amend. art. 63, secs. 3-4). Measured (2023-24): House Ways and Means 811 bills, 20 laws; Senate 727, 32. Built:
  states/ma/money.py.
- **Georgia (checked 2026-12-03, O.C.G.A. in FindLaw's copy):** the governor's budget report within five days of
  organization (§ 45-12-74); the Appropriations Committees take little but the budget bills; a retirement bill with a cost
  gets an actuarial investigation (§ 47-20-36) and takes effect only if concurrently funded (§ 47-20-50); fiscal notes for
  bills with a significant fiscal effect (§ 28-5-42). Measured: 10 bills with an actuarial investigation in 2023-24, 5
  laws; 16 with a fiscal note, 7. Built: states/ga/money.py.
- **Hawaii, Nevada, New Mexico, Colorado, Montana, West Virginia, Delaware** have money-committee referral or
  deadline exemptions (K).
- *Who:* the money committee chair and the leaders.
- *When:* usually the session's last weeks, after the revenue forecast and the budget deal.

**D. Omnibus states: Minnesota.** Committees merge many bills into omnibus "finance and policy" bills, one per area.
The single-subject clause (Art. IV §17) is read liberally (Senate Counsel memo, 2018:
https://www.lrl.mn.gov/docs/2018/Other/180713.pdf; House Research:
https://www.house.mn.gov/hrd/pubs/singsubtitle.pdf). *Decision point:* getting the bill heard and "rolled into" the
division's omnibus bill, before the committee deadlines (March–April), then conference committee (May). *Who:* the
finance division chair, then the conferees and leaders. Minnesota's own summaries name each provision's source bill,
and the site already reads them (states/mn/folded.py: "[H.F. 764]"; 2023–24: 104 bills; 28 of 30 sampled provisions
found in the enacted text).

**E. Congress.** Twelve regular appropriations bills; policy "riders" (limitations on spending); continuing
resolutions and omnibus packages as must-pass vehicles; the NDAA; and budget reconciliation, where the Senate's Byrd
rule strikes "extraneous" (non-budgetary) matter unless 60 senators waive it (CRS R48640:
https://www.congress.gov/crs_external_products/R/PDF/R48640/R48640.5.pdf; RL30862). *Decision points:* the
President's budget (February), committee markups (May–July), floor passage, then the end-of-year or deadline package
(Sept 30, or later by CR). *Who:* the appropriations subcommittee chairs and the leadership. Congress.gov links
related bills ("identical", "related", "text similarities", "incorporated"); the site already reads "Senate
incorporated this measure in H.R. 2670" lines.

### 3.2 Every jurisdiction at a glance

Columns:

- **Policy in budget:** whether the budget carries policy that ordinary bills also propose.
- **Published stages:** budget documents published, in order: G = governor's proposal, H = each house's version,
  F = final/conference, T = trailer or implementing bills.
- **Cites bills:** whether the budget names the stand-alone bills it absorbs.
- **Site has budget bills:** whether the site's data holds the budget bills. "Marked" = states/omnibus.py recognizes
  them by title (a state of its own in `STATE`, or the generic patterns), with section lists noted where the site keeps
  them.
- **Detection:** how reliably the site could tell a bill's idea is in the budget.

Rows marked (K) rely on general knowledge, not checked against a source for these notes.

| State | Group | Policy in budget | Published stages | Cites bills | Site has budget bills | Detection |
|---|---|---|---|---|---|---|
| NY | A | Heavy (Parts) | G, G-amended, H×2, F, all in the API | No | Yes, flagged; summary lists Parts; other versions one request away | Good hints (subject + law section) |
| CA | B+C | Trailer bills | G (Jan), May Revision, F (June 15), T | No (K) | Yes; digests | Suspense: exact. Trailers: subject only |
| MN | D | Heavy (omnibus) | G, H, S, conference | **Yes** (summaries) | Yes, marked; folded.py | Good, already done |
| US | E | Riders, reconciliation | President, House/Senate bills, final | Partly (related-bills links) | Yes; CRS sections | Good for "incorporated"; subject otherwise |
| WI | A | Heavy (143 non-fiscal policy items in the governor's 2023 budget, all struck by Joint Finance) | G (Feb, odd years; s. 16.45), JFC, each house, F | No | Generic marker (K) | Subject only; LFB papers itemize. Money step built 2026-12-03 (states/wi/money.py) |
| OH | A | Heavy | G (Feb; March 15 for a new governor), H, S, conference (LSC Guidebook ch. 8) | No (K) | Marked (`oh`) | Subject; LSC comparison doc itemizes. Money step built 2026-12-03 (states/oh/money.py) |
| NC | A | Heavy | G (by joint resolution, G.S. 143C-3-5), H, S (one after the other), conference; due June 15 / June 30 (143C-5-4; checked 2026-12-03) | No (K) | Generic (K) | Subject. Money step built 2026-12-03 |
| MA | A | Outside sections (135 in the FY2027 act) | G (H.1/H.2, three weeks after convening, eight for a new governor: Amend. art. 107), House (April), Senate (May), conference (June-July); checked 2026-12-03 | No (K) | Generic (K) | Subject; outside sections numbered. Money step built 2026-12-03 |
| CT | A | Implementers | G, Approps/Finance, F | No (K) | Generic (K) | Subject |
| IL | A | BIMP | G (third Wednesday of Feb, 15 ILCS 20/50-5), F (by May 31, else three-fifths; checked 2026-12-03) | No (K) | Marked (`il`) | Subject; late and fast. Money step built 2026-12-03 |
| PA | A | Code bills | G (first full week of Feb, 71 P.S. § 233), F (due June 30, late 2023-26; checked 2026-12-03) | No (K) | Generic (K) | Subject. Money step built 2026-12-03 |
| NJ | A | Budget language | G (fourth Tuesday of Feb, N.J.S.A. 52:27B-20; later by law for a new governor), F (June 30; checked 2026-12-03) | No (K) | Marked (`nj`); some sections | Weak. Money step built 2026-12-03 |
| VA | A | Language amendments | G (Dec 17), member amendments (House deadline 5 p.m. first Friday of session; public ~a week later), both committees' budgets on one Sunday (day 26 of 46, day 40 of 60), conference (last Tuesday), governor's amendments (checked 2026-12-01: HAC's Budget Process page, the budget bills' histories) | **Amendments name the patron, and 30% name the bill by number** (2026: 606 of 1,991) | Budget bills HB 1400/SB 800 (2023), HB 30/SB 30 + HB 29/SB 29 (2024, 2026), HB 1600/SB 800 (2025), read from budget.lis; DPB fiscal impact statements say "Budget Amendment Necessary" | Built 2026-12-01 (states/va/money.py) |
| MD | A | BRFA | G (Jan), H, S, conference | No (K) | Generic (K) | Subject |
| NH | A | HB 2 | G (Feb, odd years), H, S, conference | No (K) | Generic (K) | Subject |
| ME, RI, VT | A | Parts/Articles | G, committee, F | No (K) | Generic (K) | Subject |
| KS, IA, MI | A | Omnibus appropriations | G, H, S, conference (MI checked 2026-12-03: G within 30 days of convening, 60 for a newly elected governor, MCL 18.1363; due July 1, MCL 18.1365) | No (K) | Marked (`ks`, `ia`, `mi`); KS sections | Subject; sections help. MI money step built 2026-12-03 |
| DE | A/C | Epilogue | G, JFC, F | No (K) | Marked (`de`); sections | Subject |
| DC | A | Budget Support Act | Mayor, Council, F | No (K) | Generic (K) | Subject |
| FL | B | Implementing + conforming | G, H, S, conference | Conforming bills are their own bills (K) | Generic | Conforming bills are visible as bills |
| WA | B | NTIB bills | G (Dec), H, S, F | No | Marked (`wa`) | NTIB bills are ordinary bills |
| TX | B | Riders | LBB/G, H, S, conference (odd years) | No (K) | Generic | Subject; riders |
| AZ, CO | B | BRBs, orbitals | G, F | No (K) | Generic (K) | Orbital/BRB bills are bills |
| GA, AL, MS, LA, TN, OK, KY, IN, SC, AR, ID, MT, WY, ND, SD, WV, AK, NM, MO, UT, NV, HI, OR, NE | B/C | Light (K) | G, H, S, F | No (K) | Marked where listed in omnibus.py (ga, al, la, ky, in, ne, hi); else generic or none | Little to match; the money committee step is the thing to show |

---

## 4. What the site's data can and can't show

**Can:**

- NY: the budget bills, each version's Parts, every bill's path into and out of Finance and Ways and Means, and the
  day the budget passed.
- CA: every suspense placement, hold and release, with dates.
- MN: bills folded into omnibus bills.
- VA: bills "incorporated" into others.
- Congress: incorporations and related bills.

**Can't:**

- Why a money committee held a bill.
- Private negotiations, and which items the three leaders are trading.
- Whether a budget Part is "the same" as a bill, without matching by subject.
- One-house budget resolutions' priorities (resolutions are left out, and they rarely cite bills).
- Most states' trailer bills' sources.

---

## 5. What the site could do, ranked by usefulness and feasibility

1. **New York budget calendar in the bill panel (high value, easy).** For bills in Finance or Ways and Means (or any
   bill tagged with a costly subject), replace the single "include it in the budget" with the step of the season,
   using dates the data already shows:
   - before the executive budget's introduction: "Ask the governor's office";
   - from then until the "B" prints (one-house budgets): "Ask your legislators and the Speaker/Majority Leader to put
     it in their house's budget";
   - from the B prints until the budget passes: "Ask the governor and leaders to keep it in the final budget";
   - after `budgetPassed()`: the money committee chair.

   Add the joint-hearing written-testimony line (late Jan–Feb). All triggers are detectable: budget bills' print dates
   and passage.
2. **California suspense-file line (high value, easy).** "On the suspense file. Appropriations decides on May 14
   (vote only, no testimony). About 1 in 4 are held. Ask the chair and your legislator before then." The date comes
   from committee hearings or the yearly pattern. Use the past held share by house.
3. **New York "in the budget" hints (high value, medium effort).**
   - Fetch every version's act clause and summary for the ~20 budget bills a year (one API request each).
   - Split them into Parts.
   - Match stand-alone bills introduced before the version's date by act-clause words plus law sections.
   - Show "A similar measure is in the governor's budget (Part HH of S.9006)", and later "in the Senate's budget" and
     "in the final budget". Change the ask per the table in 1.4.
   - Once the budget is enacted, a confirmed match could mark the bill "Became law in the budget" (part_of, kind
     "budget"). Confirmation should be by the owner, or a strict rule (same law section and high overlap).
   - Test precision on 2023–2026 before showing.
4. **Virginia budget amendments (medium value, medium effort).** Read the members' budget amendments
   (budget.lis.virginia.gov) and link them to the patron's bills on the same item. Show the mid-January filing
   deadline ("ask your delegate to file a budget amendment by Jan 15"). **Done 2026-12-01** (states/va/NOTES.md): tied by
   the bill's number, not the item (precision first).
5. **Money-committee wait lines for other states (medium value, easy where data shows the referral).** Oregon's
   subsequent referral to Ways and Means, Nebraska's "A bills", Utah's and Hawaii's money committees: "Waiting on
   budget decisions, usually made in the session's last weeks; ask the [money committee] chair and the leaders."
6. **Trailer and omnibus matching beyond NY and MN (lower value or harder).**
   - California trailer bills, Wisconsin, Ohio, Massachusetts: subject matching only, as in NY but without versions by
     house. Worth trying only after NY's matcher proves itself.
   - Congress: use congress.gov's related-bills relationships (already near the data).
7. **Not recommended:** inferring "in the budget" from dollar lines (no one names bills there) or from press releases.
