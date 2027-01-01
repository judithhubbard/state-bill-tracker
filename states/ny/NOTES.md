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
The site never says a bill IS in the budget: a matched bill says "A similar measure is in ..." (below).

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

states/ny/money.py's `in_budget()` gives each matched bill [budget bill, Part, the Part's line,
signed] (in its shard: below). A standalone bill matches a Part of an enacted Article VII bill of its session when one of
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

## The governor's budget and the one-house budgets (2026-11-30, the owner)

Where they're kept: `by_bill()` puts each bill's matches ({e: the enacted Part, d: the earlier prints' [stage, year,
print, Part, day, the Part's words], x: years dropped}) in the bill's shard (build_data.py's split_payload(); tracker.html's
`moneyOf(b)`, from `DATA.moneyFacts.bills` on a Claude copy), since only an opened bill reads them. Measured on the 2025-26
page: the list part went from 304 to 287 KB gzipped (it had carried 87 KB of matches before compression, 17 KB after), and
the 102 shards grew by 22 KB in all (242 bills carry matches; the largest shard 49 KB).

states/ny/money.py's `earlier()`: the same matching as `in_budget()`, on each Article VII
budget bill's earlier prints. **Downloads:** states/ny/budget_prints.py asks the Senate's API for each Article VII bill
(Senate and Assembly numbers, `/api/3/bills/<session>/<print>?view=no_fulltext`, about 50 KB) when it has a print the
saved copy lacks, 2 seconds apart, and keeps each print's day and act clause in data/ny/budget_prints_<session>.json.gz
(in git and the New York job's cache; states/ny/fetch.py runs it after the bills). 2023-26 took 40 requests (20 per
session) on 2026-11-30; then a few a year, as each print appears.

- **Which print is which,** by its day against money_facts()'s days: before the one-house day (or before it's known) the
  governor's (the bills as introduced; the 30-day amendments), the Senate's print as their copy; from it, the house's own
  ("B" prints, S3006B and A3006B; in 2024 A8809A/S8309A). The last print is the final one once the budget passed. The
  30-day amendments never dropped a matched Part in 2023-26.
- **A print has no summary,** so a Part's line is its own words in the act clause ("to amend the labor law, in relation
  to ..."). Checked on the enacted prints, where both exist: the act line finds 39 of in_budget()'s 42 pairs of 2023-24
  and 39 of 40 of 2025-26, and adds 4 and 1 (S6224 and S4831B, which the summary line had rightly dropped: 2 wrong).
- The clause is wrapped at 80 characters ("(Part\nK)"): whitespace is collapsed before splitting it into Parts.

**Precision, read 2026-11-30** (each pair: the print, the Part and the bill):

| Stage | 2025 (every match read) | 2026 (read) | 2023-24 (sample) |
|---|---|---|---|
| Governor's budget | 13 of 13 | 11 of 11 | 16 of 16 |
| Assembly's budget | 23 of 23 | 19 of 19 | 26 of 26 |
| Senate's budget | 129: none wrong, 6 partial (a loan-forgiveness program changed in another way, S6945; Part V's wage theft bundle) | 36 of 36 (every third) | 58: 1 wrong, 1 doubtful |

Every multi-subject Part's match was read too (30 in 2023-26): 4 weak, on a short generic subject in a bundle ("the
Opioid stewardship fund" and "reimbursement for telehealth services" in Part B of S8307B, an extender; "work zone safety";
"the ignition interlock program"). So about 97% for the Senate's and 100% for the others; all three are shown. The Senate's
one-house budgets carry many more members' bills (67 Parts in S3006B against 37 final): 129 matches in 2025, the
Assembly's 23.

**Counts** (bills with a match, by year): 2023: 86; 2024: 118; 2025: 142;
2026: 123. Of these, in the enacted budget too (in_budget()): 12, 20, 17, 9.

**"It was in ... but not the final one"** (`dropped`): only when the year's budget passed, in_budget() didn't match it,
no subject of the final prints' act clauses holds 60% of a subject's words (S72's "the housing access voucher program"
was enacted as "... pilot program", Part HH of S3006C), and no final Part's line in the budget bills' summaries has 40% of
its title's words (the governor's crimes of interference with religious worship, Part K of S9005, became Part QQ of
A10008C in other words; 2025's weigh-in-motion enforcement became a demonstration program). Bills said dropped: 2023: 30,
2024: 50, 2025: 67, 2026: 56; the rest (44, 48, 58, 58) say nothing. The 30 closest calls of 2025 and 15 of 2026 were
read against the final summaries: 1 partial (S113, the standards of need for public assistance: the final raised them
for aged, blind and disabled people only).

**On the panel** (tracker.html's `budgetDraft()`, after `budgetMatch()`; a live bill at stage 0-2, only prints out by
today). Before the budget passes it replaces the step's line, like the enacted match:

- Governor's budget out, before the one-house budgets: "A similar measure is in the governor's budget (Part K of S9005,
  Jan 21, 2026)." and "The governor proposed it. The Legislature and the governor decide the final budget, due Apr 1,
  2026." Rows: your legislators and the leaders, "keep it in your house's budget" (oppose: "take it out of ...").
- From the one-house budgets: "The Senate's budget includes a similar measure (Part R of S9006B, Mar 9, 2026)." (or
  "Both houses' budgets include ...", "The governor's and the Senate's budgets include ...", "The governor's budget
  includes ..., but neither house's does") and "It isn't in the Assembly's. The governor, the Speaker and the Majority
  Leader now settle the final budget, due ...". Rows: the leader of the house that left it out, "agree to it in the
  final budget"; the governor's office, "keep it in" (or "agree to it in") the final budget; your legislator in that
  house, "urge your house to agree to it in the final budget". Oppose: "leave it out of the final budget".
- Both: a folded "Compare the two" (the Part's words in the act clause over this bill's "What it does", and the print on
  the Senate's site), and, for supporters, the sponsors last ("Ask how the budget's version compares with the bill.").
  The bill's own committee rows follow (it can still pass on its own); a money committee's are left out, as before.
- After the budget passed: one line added to the step, "It was in the Senate's budget but not the final one." ("the
  Senate's 2025 budget" for last year's), with the usual rows.
- budgetMatch() now waits for the budget bill's signing day (so a date set back shows the earlier stage).

**Limits:** matching needs the act clause's subject word for word, so recall is about half (as in_budget()'s); a Part's
line is the act clause's legal wording, not a plain summary; the hearings' testimony row isn't added for these bills.


**Contacts (2026-11-30):** legislators from Open States' current file (fetch_contacts.py's `people()`); a member Open
States has no page link or email for gets the Assembly member list's (matched by district and last name: Brook-Krasny,
Cashman, Valdez had no link). Still missing: a phone for John McDonald and Gabriella Romero (Open States has none; their
nyassembly.gov pages, which aren't read for contacts, list their offices).
**The Assembly's own member list first (2026-12-30):** nyassembly.gov/mem/ (one page, read with the committees) gives
every member's page, email, district offices with phones (Albany's left out, as before) and headshot; fetch_contacts.py
`assembly_roster()` reads it, and these replace Open States' for each Assembly seat (matched by district and last
name; a member Open States doesn't have yet takes the list's entry, party unknown until it does). Open States keeps
only the Assembly's parties, and the whole Senate (the Open Legislation API has emails for 16 of 62 senators, most at
the old senate.state.ny.us; nysenate.gov refuses scripts). Compared on 2026-12-30: 150 members (the list's old reader
missed Kwani O'Pharrow, whose page address has an apostrophe; Open States had her email as opharrk@); 40 emails and pages
differ, nearly all in capitals or a closing slash; O'Pharrow's photo was Ballotpedia's of Byron McCray, and 23 more
photos came from news, town and campaign sites: all 150 are now the Assembly's headshots (250 pixels where offered).
McDonald's and Romero's pages list no phone either.

## 2015-16 as light history (2026-12-01)

New York's full sessions start with 2017 (data/bills_2017.json.gz); 2015-16 is a light history file, data/light_2015.json.gz
(in data/ itself, like New York's other files: P.DATA), so Statistics, Trends, /compare/ and the issue pages have it like
every other state's 2015-16. `states/ny/light.py` reads the Senate's OpenLegislation API's bulk list,
/api/3/bills/2015?full=true, 100 records a request a second apart (267 requests, about 9 minutes; 26,612 records with
the resolutions, about 2 GB with the full texts the list can't leave out), slims each page with fetch_bills.slim() and
hands the file to convert.py's load_session(), so stages, chapters, vetoes, committees, topics and the "same as" pairing
are the full sessions' rules. `python3 states/light.py ny 2015` (LIGHT_KEEP keeps the pages for a resumed run).

- 12,458 records (6,831 led by a Senate bill, 5,627 by an Assembly bill; same-as pairs one record, resolutions out, 100
  constitutional amendments tagged "const"); 1,823 passed one house, 1,338 both.
- Laws: 1,108, every one with a chapter: chapters 1-589 of 2015 and 1-519 of 2016, none missing or repeated. NYPIRG's
  2016 Legislative Review counts 589 chaptered in 2015; the Legislative Gazette (NYPIRG's full-year count) 519 in 2016.
- Vetoes: 225 records. The API has 226 vetoed bills: 129 in 2015 (veto numbers 185-313: 1-184 are the April 2015
  budget's line-item vetoes), 96 in 2016 (211-306) and the NYRA bill's pocket veto on 2017-02-01 (S7918A, veto 307;
  Politico counted 97 for 2016 with it; the Gazette 99, NYPIRG 133 for 2015, neither saying how). The 226th, S1555 (mute
  swans, vetoed 2015-11-20), is in one record with its 2016 reintroduction, S6630/A9289 (chapter 457 of 2016), because the
  API's "same as" links join them (convert.py's union, as in the full sessions). A law with a veto date reads as a veto
  overridden (the odds chart and /compare/ showed one in 2015-16, when none was), so light.py's `records()` leaves out a
  law's veto date when no version both signed and vetoed it (the file written 2026-12-01 was corrected the same way
  without a second download). Nothing is left at the governor's desk.
- "What it does": every record has the API's summary, as the full sessions' records do; the Senate sponsors' memos (7,885)
  are read but add nothing (`what` is only for records with no summary). The Assembly's memos aren't read.
- Sponsors' parties: 218 sponsors from data/seat_parties.json (the seat held in 2015-16), as build_data.py's `_parties()`
  does for past sessions. 270 records have no topic before the build's `light_topics()`.

## The Senate API stopped listing full bills (2026-12-01)

From 2026-12-01 `/api/3/bills/<session>?full=true` answers HTTP 400 ("Bill search and listing no longer return full
bills"; legislation.nysenate.gov/static/docs/html/migration.html; the same for `fullBill` on the updates feed, `full` on
calendar listings, agenda and hearing search). fetch_bills.py had downloaded each session as 128 pages of full bills
whenever the updates list named any change; from that day every run failed ("Bills 2025: failed", "Prefiled bills 2027:
failed"), the job still green (the Download step is continue-on-error), and /ny/'s "updated" mark stuck at 2026-12-01.
Now (2026-12-02) it reads the updates list's tokens (each names its bill) and requests only those bills, one at a time,
`/api/3/bills/<session>/<print>?view=no_fulltext` (the same record as the old listing's: 25 random bills of 2025 compared
field by field, all equal); a first copy requests every bill (about 25,500), over several runs if it must
(data/ny/bills_<session>_partial.json). Single calendars with `full=true` (fetch_agendas.py), committees and members
listings (fetch_contacts.py) still answer 200. states/ny/light.py still lists with `full=true`: 2015-16's light file is
made; running it again needs the same change.

## The Assembly's floor list (2026-12-02)

The Senate's floor calendars come from the Open Legislation API (fetch_agendas.py's `senate_floor()`). The Assembly's come
from what fetch_agendas.py's `assembly()` already reads, with no new request: the Rules Committee's agenda (nyassembly.gov's
committee agenda pages). Rules meets off the floor while the Assembly sits and reports its bills to the third reading
calendar that day ("RULES REPORT CAL.N", "ORDERED TO THIRD READING RULES CAL.N"), so each bill on a Rules agenda also gets
["Assembly floor", that day, "floor", "listed"] ("On the Assembly calendar Tue, Jun 2"). Listed, not set: some wait a day or
more. Measured on bills_<year>.json (one case per bill and Rules report day; a hit is "PASSED ASSEMBLY" or the Assembly
taking up the Senate's bill in its place, "SUBSTITUTED BY S..."): 2025 74.4% that day, 82.9% within 2 days (2,326 cases);
2023 67.7%, 84.2% (2,334). Tested only on a stubbed page (nyassembly.gov can't be reached from the owner's computer and
isn't read in bulk from it): check the first Rules agenda of January 2027 in GitHub's run (`data/agendas_2027.json`'s
"Assembly floor" entries) and that the agenda list names the committee "Rules". The Debate List (nyassembly.gov/leg/
flooraction/, about 11 am the same day) would be a later, surer reader.

## What each amendment changed (2026-12-02)

`states/ny/version_diffs.py` (run by fetch.py after the budget prints): for each bill with an amended print, one request,
`/api/3/bills/<session>/<print>?fullTextFormat=TEMPLATE`, which answers with every print's text (not only the active
one; 2023 too) in its own case, new law in `<span class="ol-changed ol-added">`, old law to delete in
`[<span class="ol-changed ol-removed">]` (the default PLAIN format puts new law in capitals). Each print is kept compactly
(data/ny/version_texts_<session>.json.gz: about 4 KB a bill gzipped, about 15 MB for 2025-26's 3,500 amended bills) and
the records (version_diffs_<session>.json.gz, about 1.5 KB a bill) are worked out from them (states/ny/version_diff.py),
so a change in the wording rules (`RULES`) needs no requests. Newest actions first, 2 seconds apart, 5 minutes a run:
the first copy takes about 25 runs. In 2025-26, 3,535 of 21,527 bills (16%) have an amended print (4,732 prints after
the first); 2023-24 18%.

The sponsors' memos: 464 of 3,488 amended prints' memos (S 106, A 358) have a "DIFFERENCE BETWEEN ORIGINAL AND AMENDED
VERSION" section; 402 (11.4% of amended bills; S 85, A 317) say something there ("N/A", "None", "This is a new bill"
and an empty section left out by memo_change()). Those words lead the fold's list. On a sample of 20 bills the rest's
lists were: every line from the rules 5, rules and "Section N changed (...)" 14, only "Section N changed" 1; the
download's log prints the counts for every bill ("top list from: ...").

## The law sections a bill changes (2026-12-03)

The bill panel's "Laws it changes" (docs/features.md; measurements and the hand check in notes/statute-links.md). Source:
each bill's `lawCode` from the Senate's API ("Amd §§510.10 & 530.20, CP L; add §642-a, Exec L"), read by
states/ny/law_refs.py: 114 spellings of 101 laws mapped to the Senate's law ids ("Ed L" -> EDN, "CPLR" -> CVP, "RWB L"
-> PML); location ids in capitals ("7208-a" -> "7208-A"), the constitution's "Art 7 §3" -> "A7S3", CPLR rules "R2219"
-> "2219"; ranges of new sections, articles, "generally" (many sections); "sub", "¶" and "sub§" are parts of the
section just named (repealing one changes the section); "Ren §§1320 & 1321 to be §§1321 & 1322" names only the old
numbers. In 2025-26: 93% of bills have a law code, 89% name a section with a Senate page; the rest name only session
laws (2.5%), the New York City Administrative Code or Charter (1.2%), or nothing ("Amd Various Laws, generally" on the
budget bills). A hand check of 20 bills against their text: 20 right.

Headings: states/ny/law_heads.py (fetch.py step 2d, 3 minutes a run) asks for each named law's tree,
`/api/3/laws/<law id>` (headings, no text; Education Law 850 KB), again after a week; 99.5% of amended or repealed
sections have one. The rest are mostly sections the trees leave out (printed with a "*", two versions in force: Education
Law § 3602-ee is at `/api/3/laws/EDN/3602-EE/` but in no tree), asked one at a time. About 15% of the sections unsigned
bills add have a number an existing section already has (docs/data-traps.md): no heading or link for those until the
bill is law. test/data_check.py prints the shares (law_refs.py's `checks()`).

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** the 2022 Environmental Bond Act (Proposition 1, approved) was Part NN of the budget bill S 8008 of 2022: not marked, since the budget is law whatever the vote.
- **Same-as bills' votes (2026-12-06).** A record's votes on its same-as bill (the Senate's committee votes on S 15 under
  A 1365A) name it in History, "S15: Approved by the Senate Health Committee" (vote[9], `collect_votes()`); amended
  versions are the bill's own.
- **Delivered without the Senate's passage (2026-12-08).** A8392 of 2025 was "DELIVERED TO GOVERNOR" on 2026-12-08 with
  no Senate passage in the Senate's API or the Assembly's page (last: "REFERRED TO MENTAL HEALTH", 2026-03-09; its twin
  S10421 in committee). `bill_stage()` counts a delivery only with both passages, so it shows as passed by the Assembly,
  the delivery in its History; data_check LOOKs at such records. If the governor signs or vetoes it, data_check FAILs
  again: then look again.

## Proposed rules from the State Register (2026-12-31)

The Department of State publishes the State Register every Wednesday as one PDF (about 70 to 100 pages, two columns):
dos.ny.gov/state-register lists the last nine issues; each issue's address (/december-2-2026vol-xlviii-issue-48)
forwards to /system/files/documents/YYYY/MM/MMDDYY.pdf. robots.txt allows both. states/registers/ny.py reads each issue
once (one page and one PDF a week once the first nine are saved in data/ny/register/). What the notices hold, checked on
the Dec 2 issue and the eight around it:
- Every notice opens with the agency's name (only over its first notice in an issue), the kind ("PROPOSED RULE MAKING",
  "EMERGENCY/PROPOSED RULE MAKING", "REVISED RULE MAKING", "NOTICE OF ADOPTION", "NOTICE OF WITHDRAWAL"), "NO
  HEARING(S) SCHEDULED" or a hearing, the title, then "I.D. No. AGY-WW-YY-NNNNN-K" (K: P proposed, EP emergency and
  proposed, RP revised, E emergency, A adopted, W withdrawn; an adoption or withdrawal keeps the proposal's number).
- Then fixed labels: Proposed Action, Statutory authority, Subject, Purpose, "Substance of proposed rule (Full text is
  posted at the following State website: ...)" or "Text of proposed rule:" ("Text of emergency/proposed rule:" and
  "Substance of revised rule" in the others), "Text of proposed rule and any required statements and analyses may be
  obtained from" (a person, address, phone, email; the colon sometimes missing), "Data, views or arguments may be
  submitted to:" ("Same as above" or another person: the Public Service Commission's notices name its Secretary,
  secretary@dps.ny.gov), "Public comment will be received until:" ("60 days after publication of this notice", "45 days"
  for a revised one, "Five days after the last scheduled public hearing", or a day), then the impact statements.
- Comments go by email or letter to the person named; no agency named a web form in these issues. The Register's own
  guidance: no special form, a handwritten letter will do.
- On 2026-12-31: 109 proposals open, 42 of them about one company or one job title (marked narrow, left off the pages),
  67 shown. The Public Service Commission filed 44 of the 109 (24 shown). All 109 name an email, each in its agency's
  own domain.
- Howe Caverns' email gave Jan 29 for PKR-48-26-00001-P; the notice says 60 days after Dec 2, which is Jan 31 (a
  Sunday). The page shows the notice's date.
- The pages' running heads ("NYS Register/December 30, 2026", "Rule Making Activities") can follow a page's form feed
  inside a field: one in "Public comment will be received until:" once closed two open rules (docs/data-traps.md,
  2026-12-31). After the fix: 111 proposals open, 43 narrow, 68 shown; words split at a line's end are joined again.
