# Early signals that a bill will go through a money committee or the budget

Survey, 2026-12-02, for the owner's question: "Is there any system where it's published, when bills are assigned, that a
bill will need to go through a money committee / the budget?" Obvious and hidden ways, every state, DC and Congress.
No code changed. New York's routing is measured separately (notes/ny-money-routing.md, another agent); New York's earlier
numbers are in states/ny/NOTES.md ("Not done, measured").

**How it was measured.** Each state's converter was run on its last finished session from the data already on this
computer (annual states 2025, two-year states 2023-24; NJ 2024-25), and where a signal sits in the raw files (NV's bill
pages, NH's LSRs file, WI's relating clause, MT's and DE's bill records, WY's fiscal notes, OR's history file, NC's
referral lines, FL's Open States actions, HI's actions, NJ's MAINBILL synopsis) it was read from there. No requests to any
legislature were made; two robots.txt files were read (fiscal.wa.gov: none, 404). Scripts were throwaway (scratchpad).

- **Precision** = of bills carrying the signal that left their first (policy) committee, the share that then went to the
  money committee. Restricting to bills that got out matters: most bills die in their first committee whatever the signal
  says. Where that couldn't be told apart, the base is "all bills whose first committee isn't the money committee", said so.
- **Recall** = of bills that went to the money committee after a policy committee, the share that carried the signal.
- Bills sent straight to the money committee at introduction are left out of both (their route is plain already).
- **(K)** = from general knowledge of the state's process or rules, not checked against a source or the data here: verify
  before the site says it.

---

## Answer in brief

**Yes, and in three different ways.**

1. **The referral itself names the money committee, on the day the bill is introduced.** In some states the presiding
   officer refers a bill to all its committees at once, in order, and the money committee is on the list. That is not a
   prediction; it is the route. Measured: **Florida** (half of all bills; the filing-day "Referred to Health Policy;
   Appropriations Committee on Health and Human Services; Fiscal Policy"), **Hawaii** ("Referred to HLT, CPC, FIN"),
   **Alaska** ("referred to Labor and Commerce, then Finance"), **New Mexico** ("HHHC/HAFC"), **Mississippi** ("Also referred
   to ... Appropriations, after the first"), **North Carolina** ("Ref to the Com on Health, if favorable, Appropriations, if
   favorable, Rules"), **West Virginia** ("then Finance"), **Oregon** ("with subsequent referral to Ways and Means"). Arizona
   does the same (every committee assigned at first reading, APPROP among them) (K; the site's Open States actions don't
   carry it).
2. **A fiscal flag published on the bill at or near introduction.** California's "Fiscal committee: yes" (already used);
   **Nevada**'s fiscal-note line printed on every bill ("Effect on the State: Yes / No / Contains Appropriation (not)
   included in Executive Budget") and the Fiscal Analysis Division's "Notice of eligibility for exemption" two to three
   weeks later; **New Hampshire**'s FN / A / L codes (the "-FN-A-LOCAL" in a bill's number); **Wisconsin**'s "(FE)" at the
   end of the relating clause; **Montana**'s "Fiscal Note Probable" drafting step and fiscal-note flag; **Delaware**'s
   "Fiscal Note/Fee Impact" field ("F/N" vs "Not Required"); **Wyoming**'s LSO fiscal note printed with the bill;
   **Virginia**'s DPB fiscal impact statement ("Budget Amendment Necessary", already built); **DC**'s "Subject to
   Appropriations" note.
3. **A hold or funding list that names the bill**, later but exact: California's suspense file (built), **Tennessee**'s
   "Placed behind the budget" (285 lines in 2023-24), **Maine**'s "Special Appropriations Table" (310), **Nevada**'s
   "Exemption effective" on re-referral; and budgets that name the bills they fund: **Washington**'s budget provisos ("$X
   ... is provided solely for implementation of Substitute House Bill No. 1234. If the bill is not enacted by June 30, the
   amount provided in this subsection shall lapse", in the governor's, each house's and the final budget), **Virginia**'s
   budget amendments (built), **Minnesota**'s omnibus summaries (built), **DC**'s "Bill fully funded via Act 26-416", Texas's
   Article IX contingency riders and Article XI "wish list" (K), Utah's "bill of bills" (K).

**Count:** 16 jurisdictions publish an early signal measured here as usable (CA, VA built; FL, HI, AK, NM, MS, NC, WV, OR,
NV, NH, WI, MT, DE, WY), Arizona very likely a 17th (K). Five more publish an exact late hold or a budget that names bills
(TN, ME, WA, DC; MN built), and Texas and Utah probably do (K). About 20 more publish fiscal notes with a stated cost but route bills by
judgment, so a note says "costs money", not "goes to the money committee"; several of those notes are barred by robots.txt
(Colorado's downloads, West Virginia's /FiscalNotes/, Minnesota House's /Fiscal2/).

---

## Table

"Down." = already downloaded by the site (yes; partly; no). Effort: S = a converter change on data in hand; M = a new
small download or parse; L = new source, PDFs, or matching.

| State | Signal | Where | Down. | Measured (session) | Effort |
|---|---|---|---|---|---|
| **AK** | Referral at first reading names Finance ("referred to Resources, then Finance"); "Finance referral added/removed" lines | API Actions | yes (converter keeps the line) | precision 87%, recall 78% (2023-24); 52% of bills that got out named it | S |
| AK | Fiscal notes (zero / with cost) listed per bill | API Fiscalnotes | partly (list, PDFs not read) | not measured | M |
| AL | Budget isolation resolution before every early passage (Const. §71.01): not about cost; "Fiscal note" on reported bills (K) | ALISON | partly | none usable | - |
| AR | BillsInCommitteesWithFiscalImpacts.txt (DFA fiscal impacts) | bulk file | yes | 2 rows in the saved copy: too few | - |
| AZ | Committee assignments at first reading include APPROP (K) | apps.azleg.gov BillStatus | no (Open States actions lack it) | not measured | M (paced 10 s) |
| **CA** | "Fiscal committee: yes" on each version (BILL_VERSION_TBL); suspense file and "held under submission" | pubinfo | yes, **used** (aheadLine, suspenseStep) | 84% / 83% of flagged bills that left a policy committee went to Appropriations (2023-24 / 2025-26) | done |
| CO | Fiscal note (Legislative Council Staff) states state expenditures and "appropriation required"; bills with costs "Refer to Appropriations" (K) | leg.colorado.gov /bill_files | dates only; **robots.txt bars the downloads** | 556 Appropriations referrals in the dump | blocked |
| CT | Every bill "referred to OLR, OFA"; Appropriations/Finance referral after the Joint Favorable report (K: Joint Rule 15) | FTP history | yes | 421 + 427 such referrals (2023-24); no early flag | - |
| DC | "FISCAL NOTE - This bill is Subject to Appropriations"; later "Bill fully funded via Act 26-416" (the Budget Support Act) | LIMS description notes | yes (convert.py keeps the notes) | ~100 notes 2023-26 | S |
| **DE** | "Fiscal Note/Fee Impact": "F/N (Complete/Incomplete)", "F/I", "Not Required" | bill detail JSON | yes | precision 73%, recall 94% (2023-24) | S |
| **FL** | Filing-day references list every committee, money ones included ("Appropriations Committee on ...", "Fiscal Policy", House "... Budget Subcommittee") | Open States actions / flsenate pages | yes (converter drops the list) | 50% of policy-first bills named one; 95% of bills that reached a money committee were named at filing (2025) | S |
| FL | Senate "Bill Analysis and Fiscal Impact Statement" | flsenate | yes (summary part read) | not measured | S |
| GA | No routing signal; fiscal notes only for retirement bills and on request (K) | - | - | - | - |
| **HI** | Referral at introduction names FIN (House) / WAM (Senate) ("Referred to HLT, CPC, FIN.") | Open States / capitol actions | yes (converter keeps one committee at a time) | precision 86% / 84%, recall 90% / 98% (2023 / 2025) | S |
| IA | "Fiscal note." history lines (LSA); Appropriations / Ways and Means referrals | legis.iowa.gov | yes | too few local pages to measure | S |
| ID | Statement of Purpose / Fiscal Note (cost stated); no money-committee routing (JFAC takes only appropriation bills) | wp-content PDFs | yes | n/a: a cost line, not a route | S |
| IL | "Fiscal Note Requested/Filed" (a tactic, not a route); appropriations committees are first referrals | ILGA FTP | yes | not useful | - |
| IN | "Recommitted to Ways and Means pursuant to House Rule 127" (K: the rule number), Senate "reassigned to Appropriations pursuant to Senate Rule 68(b)"; LSA fiscal notes | IGA API | lines yes, notes no | 73 W&M recommittals + 66 Appropriations reassignments (2025); early signal would be the LSA note | M |
| KS | Division of the Budget fiscal note per version | KLISS | partly (bills with no supplemental note) | routing rare (32 recommittals to Appropriations) | - |
| KY | LRC fiscal notes, local mandate notes (K) | apps.legislature.ky.gov PDFs | no | not measured | M |
| LA | "Recommitted to Appropriations" (House Rule 6.8, K) / "to Finance"; LFO fiscal notes | legis.la.gov | lines yes, notes no | 68 + 78 recommittals (2025) | M |
| MA | Nearly every reported bill goes to Ways and Means: no information | - | - | - | - |
| MD | DLS fiscal and policy note for every bill, at introduction, "Fiscal Summary" and "mandated appropriation" (K) | mgaleg.maryland.gov /fnotes/ (no robots.txt) | no | not measured; no routing (money committees are first referrals) | M |
| **ME** | "PLACED ON THE SPECIAL APPROPRIATIONS TABLE" after enactment (late, exact) | bill histories | yes | 310 placed, 206 taken from it (2023-24) | S |
| MI | House and Senate Fiscal Agency analyses carry a fiscal impact section (cut off by texts.py) | HFA/SFA | yes (text) | routing rare (296 Appropriations referrals) | S |
| MN | MMB fiscal notes (www.house.mn.gov /Fiscal2/ barred by robots.txt); omnibus folding already used | - | no | - | blocked |
| MO | Oversight Division fiscal note per version; House "Fiscal Review", Senate "Fiscal Oversight" referrals for costly bills (K) | house.mo.gov PDFs | lines yes, notes no | 106 Fiscal Review + 59 Fiscal Oversight referrals (2025) | M |
| **MS** | "Also referred to the House Appropriations A Committee, after the first" (double referral at introduction) | history XML | yes | precision 87%, recall 99% (2025); 15% of bills | S |
| **MT** | "(C) Fiscal Note Probable" (drafting, before introduction); hasFiscalNote; "Missed the deadline for appropriation bills" | API | yes | any fiscal note: precision 40%, recall 96%; "Probable": 40% / 64% (2023) | S |
| NC | Fiscal Research Division fiscal notes (editions' fiscalNote) | ncleg.gov | yes (link) | not measured | S |
| **NC** | Serial referral at introduction ("Ref to the Com on Health, if favorable, Appropriations, if favorable, Rules") | BillLookup history | yes (converter splits it) | precision 93%, recall 62% (2023-24; the Senate refers one at a time) | S |
| ND | Latest fiscal note per bill (about one in five) | ndlegis.gov | yes (GitHub copy only) | not measured locally | S |
| NE | LFO fiscal note per bill; "A bill" companions (LB 123A) carry the money, introduced as the bill advances (K) | nebraskalegislature.gov | notes no; A bills yes | not measured | S (A bills) |
| **NH** | LSR codes: fiscalimpactcode (FN), appropriationcode (A), localcode (L); "Refer to Finance Rule 4-5" (Senate) | LSRs file | yes | FN: precision 23%, recall 97% (2025); without FN 1% go | S |
| NJ | "appropriates $X" in the synopsis; OLS fiscal estimates (BILLWP DocType "FE", written at the second referral) | DB<year>_TEXT.zip | yes | "appropriates": precision 88%, recall 7% (2024-25): 55% of reported bills go to a money committee | S (weak) |
| **NM** | Referral at introduction lists all committees ("HHHC/HAFC", "STBTC/SFC") | nmlegis.gov | yes (converter's "Its committees, in order") | recall 99%; 43% of named bills that got a do-pass reached Finance (they stall between) (2025) | S |
| NM | LFC fiscal impact report (FIR): FISCAL IMPLICATIONS table, appropriation | /firs/ | yes (summary part) | not measured | S |
| **NV** | Fiscal note line on every introduced bill: "Effect on the State: Yes / No / Contains Appropriation (not) included in Executive Budget"; "Notice of eligibility for exemption" (Joint Standing Rule 14.6, K) | bill Overview pages | yes | Eligibility notice: 49% (104/212) vs 2.5% without, recall 91% (2025); 40% / 97% (2023). "Contains Appropriation": 95% reach a money committee | S |
| NY | Senate memo's FISCAL IMPLICATIONS; the API's `budget` flag | Senate API | partly | 55% / 30% (states/ny/NOTES.md); routing being measured elsewhere | - |
| OH | LSC fiscal notes and local impact statements per version (K) | legislature.ohio.gov (blocks bots) | no | - | blocked? |
| OK | Senate "referred to X Committee then to Appropriations Committee" (rare in 2023-24) | LegiScan | yes | 5 lines: too few | - |
| **OR** | "Referred to Judiciary with subsequent referral to Ways and Means" at first reading (House), "..., then Ways and Means" (Senate); "Subsequent referral ... rescinded" | MeasureHistoryActions | yes | precision 83% / 88%, recall 58% / 49% (2025 / 2023); the rest are added by a committee's "be referred to Ways and Means" | S |
| OR | LFO fiscal impact and LRO revenue impact statements, "minimal fiscal impact" (K) | OLIS documents | no | not measured | M |
| PA | Almost every bill is re-referred to Appropriations before final passage: no information | - | - | 1,179 referrals (2023-24) | - |
| RI | Bills with costs go straight to House Finance at introduction (K) | - | - | - | - |
| SC | RFA fiscal impact statement link | scstatehouse.gov | yes (flag) | no relation: money committees are first referrals; 4% of linked bills later reach one | - |
| SD | "Fiscal Note Requested" (rare); Appropriations first referrals | API | yes | 1 line | - |
| **TN** | "Placed behind the budget" in Finance, Ways and Means (late, exact: the bill waits for funding); fiscal notes by the Fiscal Review Committee at introduction (K) | LegiScan histories; capitol.tn.gov | lines yes, notes no | 285 lines (2023-24); about 170 bills in 2025, 80 of them funded (press) | S (line); M (notes) |
| TX | LBB fiscal note per version ("No significant fiscal implication" vs a cost table) on the FTP; Article IX contingency riders and Article XI (bills considered but not funded) in the GAA (K) | ftp.legis.state.tx.us /fiscalnotes/ | no | not measured; no second referral in Texas | M |
| UT | "received fiscal note from Fiscal Analyst" on every bill; the fiscal note's cost; Executive Appropriations' "bill of bills" funds fiscal-note bills (K) | le.utah.gov | lines yes | 856 lines (2025) | M |
| **VA** | DPB fiscal impact statements ("Budget Amendment Necessary: Yes"); members' budget amendments naming the bill | LIS, budget.lis | yes, **used** | built 2026-12-01 | done |
| VT | "Rule 31 suspended and bill not referred to Committee on Finance/Appropriations" (Senate); House Rule 35 referrals (K) | VT API / LegiScan | yes | 12 suspensions; the rule makes the referral automatic for bills with appropriations (K) | S |
| **WA** | Budget provisos naming bills, in the governor's (December), each house's (March) and the final budget | fiscal.wa.gov (no robots.txt) | no | confirmed by search; not counted | M |
| WA | OFM fiscal notes (fnspublic.ofm.wa.gov); "Referred to Appropriations" after the policy cutoff | OFM | no | robots.txt didn't answer | M |
| **WI** | "(FE)" at the end of the relating clause (a fiscal estimate is required); "making an appropriation"; Senate Rules 41(1)(e) and 46(2)(c) re-referrals to Joint Finance | docs.legis bill pages | yes | (FE): precision 17%, recall 93%; "making an appropriation": 40% / 31% (2023-24) | S |
| WV | Double reference at introduction: "To Health and Human Resources then Finance" | wvlegislature.gov | yes | precision 100%, recall 60-88% (2025); 8% of bills; fiscal notes barred by robots.txt | S |
| **WY** | LSO fiscal note printed with the introduced bill, with a dollar figure or "no fiscal impact" | wyoleg.gov API (fiscalNoteHTML) | yes | a dollar figure: 35% of policy-first bills reached Appropriations vs 2% without; recall 86% (2025) | S |
| US | CBO cost estimates (after a committee reports); "There are authorized to be appropriated" sections; joint referral to Appropriations (rare: 31 House bills); Budget Act points of order (§302(f), §425) (K); member funding requests to Appropriations (Community Project Funding, programmatic requests, deadlines in spring) (K) | congress.gov API (cboCostEstimates), bill text | no | not measured | M |

Bold rows are the measured usable ones.

---

## State notes (what's subtle, and what to watch)

- **Florida.** The richest early signal, already on disk and thrown away. The converter keeps one "REFERRED TO ..."
  line per committee as the bill reaches it; Open States' first-day actions list every reference ("Referred to Criminal
  Justice; Appropriations Committee on Criminal and Civil Justice; Fiscal Policy"). In the House the money step is a
  "Budget Subcommittee" (Justice Budget, Health Care Budget), easy to miss by name. 876 of 1,744 policy-first bills of 2025
  had one; only 19 bills reached a money committee without it.
- **Hawaii.** Same idea, coded: "Referred to EEP, FIN, referral sheet 1." (FIN = House Finance, WAM = Senate Ways and
  Means). The misses in precision are bills that stalled in a middle committee (JDC before FIN), not wrong referrals.
- **Nevada (subtle, strong).** Three published facts. (1) The fiscal note line on the introduced bill, set by the Fiscal
  Analysis Division: "Effect on the State: Yes", "No", or "Contains Appropriation included / not included in Executive
  Budget" (2025: 611 Yes, 347 No, 94 not included, 58 included). The last tells the funding ask outright: a bill whose money
  isn't in the governor's budget needs Ways and Means/Finance to add it. (2) "Notice of eligibility for exemption", a
  history line a median 16-17 days after first reading (90th percentile 42-53 days): the bill is exempt from the committee
  deadlines because it has a fiscal effect, so it can go to the money committee later. (3) "Rereferred to Committee on Ways
  and Means. Exemption effective." when it gets there.
- **Oregon.** "with subsequent referral to Ways and Means" at first reading; "Subsequent referral to Ways and Means rescinded
  by order of the Speaker" undoes it (16% of named bills that got out of committee, 2025). About half of Ways and Means bills
  get the referral only when a policy committee adds it ("Do pass with amendments ... and be referred to Ways and Means"),
  typically once the amendment and the LFO fiscal statement show a cost.
- **North Carolina.** The House writes the whole chain at introduction ("if favorable, Appropriations, if favorable, Rules");
  the Senate refers to one committee and re-refers later ("Re-ref to Appropriations/Base Budget. If fav, re-ref to Rules"),
  hence the 62% recall. "Serial Referral To Appropriations Stricken / Added" lines correct it.
- **Alaska.** "Finance referral added after judiciary" / "Finance referral removed" lines (about 50 and 21 in 2023-24)
  explain the misses both ways; the site's own lines keep them.
- **New Mexico, Mississippi, West Virginia.** Referral lists at introduction, already in the converters' text. In New Mexico
  most named bills never get a Finance hearing (they die waiting), so "goes to House Appropriations and Finance next" is
  exact while "will be heard" isn't. Mississippi's "after the first" is literal and catches 99%.
- **New Hampshire (subtle).** The FN/A/L letters in a bill's full number (HB 1-FN-A-LOCAL) come from the LSR codes, set at
  drafting. FN is broad (half of all bills), and only bills the LBA's fiscal note shows a real cost for are re-referred, so
  FN means "may", the absence means "almost certainly not" (1%).
- **Wisconsin (subtle).** "(FE)" at the end of the relating clause means a fiscal estimate is required; "Fiscal estimate
  received" lines follow. Like NH's FN, a necessary, not sufficient, condition (93% recall, 17% precision); "making an
  appropriation" in the relating clause is the stronger one (40%), since an appropriation sends a bill to Joint Finance by
  rule.
- **Montana (subtle).** "(C) Fiscal Note Probable" is a drafting-stage action, before the bill is introduced; then "Fiscal
  Note Requested / Received / Signed / Printed". Montana also gives appropriation and revenue bills later transmittal
  deadlines ("Missed the deadline for appropriation bills to pass their first house": 56 lines), a hidden marker of which
  bills count as appropriation bills.
- **Delaware.** "F/N (Incomplete)" means a fiscal note is required but not yet written: an early version of the same
  signal.
- **Wyoming.** The fiscal note comes with the bill. A dollar figure in it is the signal; "no fiscal impact" bills reach
  Appropriations 2% of the time.
- **New Jersey.** Bills that cost anything get a second reference to Assembly Appropriations or Senate Budget and
  Appropriations when reported, more than half of all reported bills, so a synopsis's "appropriates $X" is precise but
  rare. The OLS fiscal estimate ("FE" in BILLWP) is written around that second reference, not before.
- **Tennessee and Maine (late, exact holds).** Tennessee's Finance, Ways and Means committees "place behind the budget" the
  bills with a fiscal note cost; after the budget is set, some are funded and move ("about 170 placed in 2025, 80 funded":
  press accounts found by search). Maine enacts bills with costs and then lays them on the Special Appropriations Table until
  the Appropriations Committee funds them at the session's end. Both are California's suspense file in another form: the
  key day is the end of the budget, and the ask is to the money chair and leaders.
- **Washington (funding, exact).** The operating budgets name the bills they fund, with "If the bill is not enacted by June
  30, the amount provided in this subsection shall lapse". The governor's proposal (December), the House's and Senate's
  (March) and the final one are all on fiscal.wa.gov. Reading them would say "The Senate's budget funds this bill" the way
  NY's budget prints are used now, but by bill number, without matching. Best funding signal found.
- **DC (funding, exact).** "Subject to Appropriations" laws don't take effect until the budget funds them; the Secretary's
  notes later say "Bill fully funded via Act 26-416". The funding ask after passage: the Council's budget (the committee
  chair, the Chair) in the spring budget.
- **Texas (K, worth checking).** The GAA's Article IX holds contingency riders for bills ("Contingency for HB 2"), and
  Article XI lists items the conference committee considered but didn't fund. The LBB's fiscal notes are on the FTP the site
  already reads.
- **Congress.** Authorizing bills never go to Appropriations; their money comes, if at all, in an appropriations bill. The
  real signals: an "authorization of appropriations" section, a CBO estimate with discretionary costs "subject to
  appropriation", and the Appropriations Committees' member request process (each member's Community Project Funding and
  programmatic requests are published by the committee in spring) (K).
- **Blocked or awkward:** Colorado's fiscal notes (robots.txt bars /bill_files/*/download), West Virginia's /FiscalNotes/,
  Minnesota House's /Fiscal2/, Ohio's LSC site (bots blocked, per the oh-data-sources memory). Per the standing rule, ask
  the owner before any approach to these.

---

## Recommended order for the money step's early line and the funding ask

The line: "This bill will likely go through [the money committee] after [the policy committee]" with the step's odds, and,
where the record names it, the funding ask ("its cost isn't in the governor's budget: ask the Ways and Means chair to
include it"). Biggest value first (people reached, precision, effort):

1. **Florida**: filing-day references (data in hand; S). Exact route, half of all bills, a large state.
2. **Nevada**: the fiscal note line and the eligibility notice (pages in hand; S), plus "included / not included in
   Executive Budget" as the funding ask, the clearest funding fact any state prints on the bill.
3. **Hawaii**: the referral list (S). Exact route for about 60-65% of bills.
4. **Washington**: budget provisos naming bills (M: about six budget documents a year from fiscal.wa.gov), like NY's
   budget prints but by number. The funding ask at each stage (governor, each house, final).
5. **North Carolina** and **Oregon**: referral chains at introduction (S), with the "rescinded / stricken" lines.
6. **Alaska, New Mexico, Mississippi, West Virginia**: referral lists the converters already write (S; one shared helper).
7. **Tennessee and Maine**: "behind the budget" and the Special Appropriations Table as a hold step with its day and the
   ask, like California's suspense step (S).
8. **Delaware, Wyoming, Montana**: fiscal-note flags with measured odds (S): "Bills with a fiscal note like this one go to
   Appropriations about 3 times in 4 (DE)".
9. **New Hampshire and Wisconsin**: FN / (FE) as "may go", and their absence as "probably won't" (S). Weaker; useful
   mostly to keep the money step off bills that won't need it.
10. **DC**: "Subject to Appropriations" and "funded via Act ..." for passed bills, the spring budget ask (S).

Later, after these: Texas's fiscal notes and GAA riders (M), Maryland's DLS fiscal notes ("mandated appropriation") (M),
Indiana's LSA notes (M), Arizona's committee assignments from apps.azleg.gov (M, paced), Congress's CBO estimates (M).
Not worth building: PA, MA, NJ (nearly every reported bill goes), SC, IL, GA, AL, SD, OK (no usable signal in the data).
