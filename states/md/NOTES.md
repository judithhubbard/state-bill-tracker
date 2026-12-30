# Maryland

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Maryland (started 2026-10-31):** `python3 states/md/fetch.py` reads each regular session's bill list
  (https://mgaleg.maryland.gov/<year>RS/misc/billsmasterlist/legislation.json; no robots.txt: sponsors, committees, the date
  and result of each reading in each house, the Department of Legislative Services' synopsis ("What it does"), chapter
  number and status) and the members' pages (district, party, committees with "(Chair)", Annapolis phone, email). Each
  house's member list is read every run, each member's page once a day (members_read.json: the day each was read) and at
  once for a member the list names for the first time (2026-11-21: a second run the same day makes 2 requests, not 189).
  `states/md/convert.py` builds each bill's steps from those dates (floor votes: below). Every bill the General Assembly passes gets a chapter number unless vetoed, so
  after mid-June a passed bill without one is vetoed (some vetoed bills' statuses show a later motion on the veto).
  Constitutional amendments pass once by three-fifths and go to the voters at the next even-year election
  (`STATE.amendmentOnce`, `ballotEvenYears`); they get chapter numbers but aren't laws. 47 districts, each with a senator
  and three delegates, some from subdistricts ("44A"): as in New Jersey, a district's senator and all its delegates are its
  legislators ("S:44", "H:44a/b/c"); the towns list (cities, towns, Census-designated communities and counties) gives one
  district list for both houses. `dataName` is the bill list's form ("Ebersole", "Lewis, R."). One 90-day session a year.
- **Veto letters (2026-11-22):** fetch.py's `veto_letters()` reads the governor's letter for each bill governor_<year>.json
  shows vetoed, at the address the bill page links (/<year>RS/veto_letters/sb0448.pdf; text PDFs, no robots.txt), once,
  into data/md/vetoes/<year>/<SB448>.txt (pdftotext -layout); convert.py's `veto_message()` keeps the letter from "Dear
  President Ferguson:" (or ",") to "Sincerely". Checked on SB 448 of 2026 and SB 587 of 2025 (two pages).
  **Fixed 2026-12-02:** GitHub's copy had every letter (4, 4, 29 and 5 for 2023-26) but the site showed 3 of 18: fetch.py
  saves the files under governor_<year>.json's padded numbers (HB0557.txt) and convert.py looked for HB557.txt, so only
  four-digit bills matched. It now pads; the letters' opening ("In accordance with Article II, Section 17 of the
  Maryland Constitution, I have vetoed ..."; "Pursuant to ...") is left out; and a law passed over the veto keeps the
  letter (as in other states). Vetoes that stand, with a letter: 2023 3 of 3 (SB 217/HB 472 one record), 2024 4 of 4,
  2025 8 of 8, 2026 3 of 3; overridden laws with one: 2025 13, 2026 2.
- **The governor's dates and veto overrides (2026-11-19):** the bill list has no dates for the governor's actions and
  never shows an override: 2025's list, last saved by the General Assembly on 2025-12-01, still says "Vetoed" for the
  bills that became law over the veto in the special session of 2025-12-16 (SB 587, "Chapter 9 of 2025 Special Session";
  HB 270, Chapter 3), and the site showed every law and veto on the bill's last legislative day (SB 448 of 2026: April 9;
  vetoed May 22). `fetch.py` now reads each passed bill's page (its history table: "Post Passage" lines with the
  governor's dates, then "Overridden (111-23)" in each house and "Became law per Maryland Constitution ..."), into
  data/md/governor_<year>.json: a decided bill once, a vetoed one weekly while it can be overridden (this year and last),
  an undecided one daily, every year's vetoes first, at most 11 minutes a run (about 900 to 1,050 pages a year, about 30
  a minute; a first copy takes several runs). A special session's bills in a year's list (HB 2101 of 2026, August) have
  pages under its own code (2026S1). Checked 2026-11-19: 2025, 29 vetoes (May 16), 19 overridden on 2025-12-16, 10 left;
  2026, 5 vetoes (May 22: the veto guide's count), HB 862 and SB 426 overridden in August; 2024, 4 vetoes.
  `convert.py` dates the signature, veto and override from it (keyDates 5 and 6, so an overridden law reads "Became law
  over the governor's veto"); a special session's chapter number isn't kept as the bill's (it repeats the regular
  session's numbers). "Enacted under Article II, Section 17(c)" is a law without the governor's signature. A bill whose
  page isn't read yet keeps the old, undated reading.
- **Committee agendas (2026-11-22):** `agendas()` in states/md/fetch.py (before the governor's pages) reads the hearing
  schedule for yesterday to three weeks ahead in one page,
  /mgawebsite/Meetings/Day/<MMDDYYYY><MMDDYYYY>?budget=show&cmte=allcommittees&updates=show&ys=<year>rs (the address the
  page's own "Range" form goes to; about 1 MB a week in session; the site has no robots.txt), and writes
  data/md/agendas_<year>.json; `agendas()` in convert.py reads it and keeps meetings from today on. `parse_meetings()`:
  each committee banner (class senate/house/other: "Senate Finance", "House Appropriations Capital Budget Subcommittee",
  county delegations as "Joint Anne Arundel Delegation") and its meetings (bill hearings and voting sessions: the day,
  "1:00 PM - ..." (no time: T00:00:00), the bills linked as SB0325, read as SB325). Left out: meetings marked "Canceled",
  bills struck through (removed, "hearsched-strike") and the footer's "Withdrawn bills: HB46, HB 296, ...". The bill list's
  HearingDateTime columns aren't used (no cancellations). Tested 2026-11-22 against the page for 2026-02-16 to 02-20 (105
  meetings, 423 bills, all matched; SB 518 and 519, removed, left out) and live (12 interim meetings, no bills).
  Untested: a range spanning a new session's first weeks under ys=2027rs.
- **Next year's prefiled bills (2026-11-22):** from November fetch.py also reads next year's bill list
  (/2027RS/misc/billsmasterlist/legislation.json answered "[]" on 2026-11-22; prefiled bills are "BillType":
  "Pre-Filed"); legislation_<year>RS.json is written only once it lists a bill, so the session shows as upcoming from its
  first prefiled bill. The bill list never marks Maryland incomplete.
- **Floor votes member by member (2026-11-22).** Each house posts every recorded vote as a numbered PDF the minute it's
  taken: https://mgaleg.maryland.gov/<year>RS/votes/senate/0234.pdf and /votes/house/0234.pdf (both paths checked; no
  robots.txt). Text PDFs: "SEQ NO.", the calendar date and the legislative date, the bill and calendar ("SB 411 Third
  Reading (SB) Calendar No.84"), the question ("On Third Reading"; "Bill is on Third Reading for Final Passage." for the
  vote after the other house's amendments; amendments, special orders, committee reports and quorum calls too), the totals
  line ("42 Yeas 0 Nays 2 Not Voting 0 Excused 3 Absent") and the names in five columns under "Voting Yea", "Voting Nay",
  "Not Voting", "Excused from Voting" and "Excused (Absent)" ("Mr. President", "Speaker", "Washington, M.", "Lewis Young").
  Numbers have gaps (2026's Senate starts at 6) and end at about 1,350 (Senate) and 1,750 (House) a session; 2023's exist.
  `roll_calls()` in fetch.py (last in each run, at most MD_VOTE_MINUTES, 15, of what's left of FETCH_MINUTES) walks each
  year's numbers from 1, each PDF once (150-300 KB, kept as pdftotext text, about 3 KB, in data/md/votes/<year>/<house>.json),
  until 30 numbers in a row are missing; while this year's session can vote (through June), each run asks the next three
  again and numbers missing below the highest once a week (state.json). About 3,100 PDFs a year, 12,000 for 2023-26: a first
  copy takes several runs. `convert.py` uses a session's votes only once both houses' walks have reached their end (so a
  partial first copy never shows; MD_VOTES_PARTIAL=1 for tests). It keeps the third-reading roll calls ("On Third Reading")
  and matches each to the bill list's third reading in that house on its legislative day (the bill list dates readings by
  the house's legislative day, which runs weeks behind the calendar late in the session: a Senate vote on April 10, 2026 is
  dated March 24), the day's last when there are two. Names only when every group's count matches the totals line (else the
  tally alone); "- COPY -" stamped on reposted roll calls isn't a name. Codes: Nay N, Not Voting A, Excused from Voting B,
  Excused (Absent) E. A name ties to today's member written the same way in the bill list (`dataName`), else the one member of
  the house with that surname (and initial), only when that session's bill list names a sponsor of the house so (a member
  who has left or changed houses stays a name, "S?Name"); "Speaker" is Adrienne A. Jones through 2025, Joseline A.
  Peña-Melnyk from 2026 (`PRESIDING`), "Mr. President" Bill Ferguson. Not kept: the final-passage vote after concurrence and
  conference reports (the bill list gives them no day, so they'd have no history line) and override votes; special
  sessions' bills (HB 2101 of 2026) have no roll calls here. Tested 2026-11-22 on 29 PDFs of 2023-26 (every group's names
  matched its count once "- COPY -" was dropped; the six third readings matched their bills, every name tied to a seat).
  Before: no votes at all. Shows once the first copy is in (GitHub Actions).
  **Fixed 2026-12-06: History by the calendar.** Every reading date in the bill list (first, second and third, both
  houses) is the legislative day; ReportDate, the hearing and the committees' Vote Date are calendar days. The bill's page
  shows both ("Calendar Date 3/17/2025, Legislative Date 3/09/2025, Third Reading Passed (104-35)" for HB 1296 of 2025),
  and History put committee approvals after the passages they led to (931 / 774 / 860 of the 990 / 847 / 896 records with votes in 2024 / 2025 / 2026).
  `parse_roll()` now reads each roll call's "Calendar Date" too; a third reading and its vote take that day, and every
  other reading the calendar day its legislative day was held on, from all the house's roll calls (`calendar_day()`: the
  first such day on or after the bill's step before; a legislative day with no roll call falls between its neighbors'
  days, and never before its own date). Without the roll calls (a first copy not complete) the dates stay legislative.
- **Committee votes member by member (2026-11-22).** Each standing committee's voting record on a bill is a one-page
  text PDF linked from the bill's page, named for the bill and the committee: /<year>RS/votes_comm/sb0448_b&t.pdf,
  /votes_comm/hb0141_app.pdf (mgaleg.maryland.gov/robots.txt answered 404, an IIS "File or directory not found" page, on
  2026-11-22: no robots.txt). A checkmark grid: "Budget and Taxation Committee", "Bill/Resolution Number: SB 448", "Voting
  Record - 2026 Regular Session", "Vote Date: 2/25/2026" (the committee's own day, usually the day before the bill list's
  report date), "Final Action: FAV" (FWA with amendments, UNF unfavorable, WDR the sponsor's withdrawal), each member's mark
  under Yea, Nay, Abstain, Excused or Absent, and a Totals line. A joint referral's second committee has its own record
  (HB 141 of 2026: _gvc, _app, _fin). File names (`COMM_ABBR` in fetch.py, read off 2023-26 bill pages): b&t, eee, fin,
  jpr (Senate); app, ecm, ent, hgo (through 2025), hlt and gvc (from 2026), jud, hru, w&m (House). The Senate's Rules and
  Executive Nominations committees post none (SB 844 of 2026: no link; sb0844_rul.pdf 404). The names are predictable, so
  bill pages aren't read for them: fetch.py's `committee_votes()` (after the floor roll calls, at most MD_COMM_MINUTES, 10,
  of what's left of the run) asks for each committee the bill list shows reporting a bill (favorable, with amendments or
  unfavorable; withdrawn bills have a record too, of the withdrawal, not asked), each once, as text, into
  data/md/votes/<year>/committee.json; a 404 is noted in committee_state.json and asked again weekly while this year's
  session can still post it (through June); "complete" once every record wanted has been asked. About 2,400-2,850 a year
  (25-60 KB each), 10,000 for 2023-26: a first copy takes many runs. Never marks the state incomplete. convert.py's
  `committee_votes()` uses a session's records once that first copy is complete and its floor votes are in (so a session
  never shows committee votes without floor votes, which data_check reads as missing roll calls; MD_VOTES_PARTIAL=1 for
  tests), each as kind "C", named as the bill list names the committee, dated by the Vote Date. A record whose own bill
  number or year isn't the file's is left out. Names only when every row has exactly one mark, each column's marks add up
  to its total and no seat is named twice; else the tally alone. Codes: Nay N, Abstain B, Excused E, Absent A. Traps:
  (1) a long name's title wraps around its mark ("Rosapepe, J., Vice" / mark / "Chair"): the mark belongs to the row above.
  (2) "Chair generally does not vote": the chair has no mark and isn't in the totals; listed as B (present, not voting),
  since a member left out of the list reads as a yes. (3) An unfavorable report's record counts the votes for the motion to
  kill the bill (HB 344 of 2026: 17-0): its yeas are votes against the bill, so yes and no are swapped (shows as "Voted
  down ... 0-17"); test/data_check.py now checks every state for committee votes that say the opposite of the committee's
  report (it also found 3 Colorado bills, HB24-1218, HB24-1310 and SB26-97, whose 9-0 votes to postpone indefinitely read
  as approval: LOOK, not looked into). (4) Names are written without accents and by the whole surname ("Pena-Melnyk, J.",
  "White Holland, J.", "Palakovich Carr, J.", "Lewis Young, K."), where the bill list's names are "Peña-Melnyk", "Holland",
  "Carr", "Young": `vote_seat()` (shared with the floor votes) folds accents and ties a surname to the one member of the
  house whose full name ends with it. Tested 2026-11-22 on 17 records of 2023-26 (every one read, every column added up;
  every name tied to a seat except two former delegates, Jacobs and Otto). Before: no committee votes.
- **Cross-filed bills are one record (2026-11-29, as Virginia's; states/twins.py).** The bill list's CrossfileBillNumber
  names each bill's partner in the other house (HB 150 and SB 252 of 2025, Chapters 319 and 318); every link names its
  partner back but one (SB 1038 of 2025 names HB 275, which names none). `twins()` in convert.py pairs bills that name
  each other, except two that reached the governor with different results (one a session: one signed, one vetoed) and two
  laws whose titles and synopses share under 40% of their words (SB 596 and HB 750 of 2025, a Hagerstown exemption and a
  Washington County credit, amended apart; one in 2024 too). The record leads with the bill that got further (else the
  House bill) and answers to both numbers; each keeps its history, votes and sponsors. Pairs: 888 (2024), 808 (2025), 779
  (2026); bills 2,714 / 2,605 / 2,660 -> 1,826 / 1,797 / 1,881. Most pairs both pass: laws here 715 / 576 / 616, plus 333 /
  271 / 265 passed twice ("twinLaws", said in the Statistics tab's and /compare/'s "Became law" ⓘ) = 1,048 / 847 / 881,
  the chapters as before (highest chapter numbers 1,049 / 847 / 882). Vetoes: 2025's 29 are 21 here plus 8 pairs vetoed
  together ("twinVetoes", only in data_check's totals line). The light history (2017-22, Open States, no cross-file field)
  is paired by title (`light_twins()`: one House and one Senate bill alone with their title; on 2024-26 that finds 96-97%
  cross-filed pairs and about nine in ten of them): 2022's 2,504 bills -> 1,907, 592 laws + 182 passed twice = 774.
- **Older years' "What it does" (2026-11-29):** each light session's bills (2017-2022, from Open States) carry the DLS
  synopsis from that session's legislation.json (it exists for 2017RS-2022RS: one request a session; no robots.txt), as
  `what` (states/md/light.py's what(), `python3 states/light.py --what md`): 99-100% of bills.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** from the bill's own fields, never its cross-file's (the joined record keeps the lead's): ThirdReadingActionOppositeHouse "Passed with Amendments", not PassedByMGA and InteractionBetweenChambers not "Concurred"; `conf` when InteractionBetweenChambers or the status names a conference committee. 15 records in 2024 (3 in conference), 11 in 2025 (5), 29 in 2026 (5). The LOOK line's unmarked ones are pairs each passing its own house (HB 346 and SB 404 of 2024) and, until 2026-11-30, SB 623 of 2026: InteractionBetweenChambers "Concurred" (the Senate agreed to the House's amendments) but PassedByMGA false, the status "Special Order until later today": the Senate never passed it again. A "Concurred" without PassedByMGA now leaves `differ` set (the House's version). Checked: HB 152 of 2024, HB 78 of 2025, HB 139 of 2026.
- **Floor agendas (2026-12-02; fetch.py's `floor_agendas()`, convert.py's `floor_days()`).** Each house posts an agenda
  for each floor session, /mgawebsite/FloorActions/Agenda/senate-56-?ys=2026RS ("Senate Agenda for Proceedings No. 56";
  a continued session is "senate-17-A"): tables headed by their day (a committee report's "Second Reading Date", a third
  reading calendar's "Third Reading Date", else the session's day), each bill linked as SB0038 (read as SB38), with the
  committee's report per bill (unfavorable reports and bills "WITHDRAWN BY SPONSOR" are left out: no vote on the bill).
  Carried calendars (third reading calendars from earlier days still on the agenda) count for the agenda's day, the
  latest of its tables. Each run reads /FloorActions/Agenda/agendas (the current agendas' links; "Nothing Has Been
  Scheduled" out of session) and, January to April, each house's index (/FloorActions/Index/senate?ys=2026RS: the
  proceedings held) to try the next number (an agenda not posted answers 500; one try, no retries); an agenda is read
  again after 2 hours while its day is to come, into data/md/floor_<year>.json. Committee reports, special orders and
  third reading calendars are set votes; laid over calendars and the other house's amendments (concurrence) "listed";
  messages and introductions aren't votes. Measured on six agendas of 2026 (Senate 40, 56, 62; House 30, 40, 60; read
  2026-12-02, 8 requests with the two indexes), against the bills' second and third reading days (the bill list's are
  legislative days, mapped to calendar days through the indexes): House 149 of 157 (95%) that day, Senate 184 of 200
  (92%); within 2 days 96%. The posting time (likely the evening before) and how the agendas page links upcoming agendas
  in session are unverified: check in January 2027.

## Amendments shown as going to the voters (2026-12-02 audit)

- HB 788 / SB 619 of 2025 (Chapters 848 and 849, the Commission on Judicial Disabilities) showed as going to the voters in
  November 2026. SB 933 of 2026 (Chapter 878) withdrew and repealed it and proposed its own version, which went to that
  ballot instead. convert.py's `withdrawals()` reads it from the record: a bill that passed whose synopsis says "Withdrawing and
  repealing a certain (duplicate) proposed Constitutional amendment", whose statutes name the Acts of the amendment's year and
  whose title is the amendment's marks that amendment `offBallot` ("Withdrawn by the Legislature (March 2026, by SB933 of
  2026)"). HB 2101 of 2026, which withdrew a duplicate collective-bargaining amendment, names a title no 2026 amendment has.

- **Voters' results, November 2026 (2026-12-03):** three amendments went to the November 3, 2026 ballot (the State
  Board of Elections' 2026 ballot questions page): Question 1, the Arbitration Reform for State Employees Act of 2026
  (HB 604, Chapter 155; its twin SB 28, Chapter 156, was withdrawn as a duplicate by HB 2101, Chapter 882), Question 2,
  temporary appointments to the Commission on Judicial Disabilities (SB 933, Chapter 878), and Question 3, election
  districts (HB 2100, Chapter 881, from the August 2026 special session). HB 604 / SB 28 and HB 2100 change statutes
  too, so the Governor signed them ("Approved by the Governor, assigned a chapter number, enactment subject to
  constitutional referendum"), and convert.py read them as laws; since 2026-12-03 a ConstitutionalAmendment bill whose
  status says "subject to constitutional referendum" is an amendment going to the voters (stage 3, "const"), and
  `source_checks()` FAILs on an amendment with a chapter shown otherwise. No result entered yet: on 2026-12-03 the
  Board's results pages still read "Unofficial" (Question 1: 1,608,115 for, 500,180 against). The State Board of
  Canvassers certifies within 35 days of the election (about December 8, 2026; 2022's was December 7): enter the
  three then (states/md/ballot_results.json, keys "2026:HB604", "2026:SB933", "2026:HB2100"). **Entered 2026-12-09:**
  all three approved (Q1 76.28%, Q2 68.50%, Q3 62.13% yes), from the Maryland Manual's results page
  (msa.maryland.gov/msa/mdmanual/42electg/html/2026/2026const.html, the State Archives' copy of the Board's figures,
  dated December 7), certified in early December (news reports of the Board's release give December 3 and December 5;
  their Question 3 figures match). elections.maryland.gov is behind a Cloudflare challenge, so the Board's own certified
  page wasn't read. The 2024 ballot's
  Question 1 (reproductive freedom) came from the 2023 session, which the site doesn't show.
**Hearing video (2026-12-03; notes/hearing-video-survey.md):** the hearing schedule's "Stream Recording" link per meeting (agendas entries' "live"; past meetings' into videos_<year>.json) and the room. The schedule's address names this year's session, but in December it lists next year's prefiled bills too (each bill's link says "?ys=2027rs"), and the IT office held test meetings on 2026-12-10 for its test bills (HB 2000-2003, SB 2000-2003, "ITO Testing for 2027 ..."): `parse_meetings(page, year)` keeps a session's own bills and no test bill, and `agendas()` files next year's into its own files once its bill list exists (2026-12-11: HB2001, SB2000 and SB2001 had been filed as 2026's videos; a video whose link names another session is dropped from the file).

- **Fiscal notes (2026-12-03):** states/md/fiscal.py links each bill's Fiscal and Policy Note from the Department of
  Legislative Services, https://mgaleg.maryland.gov/<year>RS/fnotes/bil_000<last digit>/hb0484.pdf (no robots.txt: 404).
  The bill list has no flag for a note, so fetch.py (before the roll calls; 6 minutes a run, 2 s apart, this year's bills
  first; MD_FISCAL_MINUTES) asks for each HB and SB's note on GitHub and keeps data/md/fiscalnotes_<year>.json (status,
  Last-Modified, the note's version line, its "State Effect:" paragraph, the bill's BillVersion when read); only notes
  read are linked. **Revised notes:** DLS rewrites a note at the same address ("First Reader", "Third Reader - Revised",
  "Enrolled - Revised"), so a note is asked for again with If-Modified-Since (304 when unchanged) when the bill list's
  BillVersion moves on (F, T, E) and 3, 10 and 30 days after; a bill with no note yet (404) every 2 days January to May,
  weekly otherwise; once a session's year is over (from July) each note is read once (a missing one up to 3 times, 30
  days apart). Headline from the Fiscal Summary's State Effect paragraph only: "None." (alone, or followed only by why,
  with no figure or hedge: "The bill affects only Calvert County.") or "The bill does not affect State finances." ->
  "No cost to the state"; "The bill does not materially affect / is not anticipated (expected) to materially affect State
  operations or finances", "State finances are not anticipated to be materially affected" -> "No significant cost to the
  state"; anything else (a second sentence, "likely", a fund or agency, a figure) the link alone; no dollar lines (the
  figures come with ranges, minimums and fiscal-year spreads). The version shows as "as introduced", "as passed by the
  House/Senate" (Third Reader), "as passed by the General Assembly" (Enrolled). First branch run (20 minutes): 573 of
  2026's bills asked, 552 notes (21 none), 139 headlines (25%; 98 before "None." with a reason was allowed); about 10,300
  bills for 2023-26 take about 60 runs (5 days). Hand-checked 2026-12-03: 20 headlines against the notes themselves
  (fetched from here), 20 right; and 20 notes of 2025 read here, 5 headlines and 15 link-only, all right.
- **A veto overridden, shown vetoed (2026-12-03, states/LIGHT.md "Vetoes overridden later").** The 2017 light file (Open
  States) had HB 978 vetoed; both houses overrode it April 6, 2017 (chapter 29). 2017: 849 laws, 85 vetoes.
- **The money step (2026-12-05, notes/todo.md item 19(a); states/md/money.py, profile.js's `moneyLine` and `fundCal`).**
  The rules (Md. Const. art. III, sec. 52, read on the Maryland Manual's copy): the governor submits the budget the third
  Wednesday in January (a newly elected governor within ten days of the session's start: `fundCal.govDue` doesn't know
  this; next possible 2031); since fiscal 2024 the General Assembly can cut, add or move executive items but not raise
  their total (52(6b)), and the Budget Bill is law once both houses pass it; the governor's supplemental budgets can fund
  pending bills (52(5)); a law that prescribes a program's funding binds later budgets (52(11)-(12)); a bill appropriating
  money outside the budget needs its own tax and waits for the budget (52(8)); not passed a week before the session ends,
  the session is extended for it (52(10)). **Which bills:** the committees are by subject (Budget and Taxation takes the
  Senate's tax bills; Appropriations pensions, higher education, personnel), so a referral there isn't a sign of cost
  (2024-25, sent first to House Appropriations: 170 bills, 50 laws; Senate Budget and Taxation 281, 116; about 4 in 10 of
  all bills became law). The sign is the DLS synopsis's clause naming the Governor and the budget (`kind()`): "req"
  ("requiring the Governor to include in the annual budget bill an appropriation of $50,000 ..."), "chg" (altering,
  extending or repealing such a requirement), "auth" ("authorizing the Governor to include ...", "may include", "it is the
  intent ... that the Governor include"). Every such clause of 2025 and 2026 read (48 and 39 bills): all sorted right; left
  out on purpose SB 1034 of 2025 (the item veto), HB 865 of 2025 (a budget amendment transfer), SB 764 of 2024 (a report to
  the Governor). 2024-25: req 65 bills, 20 laws; auth 30, 21; chg 9, 3. No rate on the page: the synopsis is the last
  version's, and a requirement amended into an allowance counts as "auth", so the shares mix first and last forms.
  **The panel** (a bill at stage 0-2 in a live session): "It would require the governor to put money for it in the budget."
  (the mandate rule in the tip), "It would let the governor put money for it in the budget, but wouldn't require it.", or
  "It would change money the law requires in the governor's budget." (no asks: it may cut). Asks for req and auth:
  October to the budget's day, the governor; then each house's budget committee chair ("move money to it within the
  budget") and your legislators; once one house has passed the Budget Bill, the other house's chair (`oneBill`); then the
  conference; after the final vote, "If this bill passes, the money for it would come in a later year's budget." **The
  budget's days** are calendar days: the bill list dates readings by the legislative day (HB 350 of 2025 passed the House
  March 26, listed March 11), so money.py reads the Budget Bill's roll calls' "Calendar Date" (data/md/votes/<year>/,
  GitHub's copy), else `KNOWN` (read off the bills' pages: 2024 Jan 17, Senate Mar 14, House Mar 21, final Apr 5; 2025 Jan
  15, House Mar 26, Senate Apr 1, Apr 7; 2026 Jan 21, Senate Mar 18, House Mar 26, Mar 30), else the bill list (weeks
  early). Check in March 2027 that the roll calls give 2027's days.
- **Sponsors the member list names otherwise (2026-12-06).** The bill list names a sponsor "Delegate Palakovich Carr",
  "Delegate White Holland", "Senator Lewis Young", "Delegate Pena-Melnyk" or "Delegate Lewis, R.", and the member list's
  dataName is "Carr", "Holland", "Young", "Peña-Melnyk", "Lewis": those bills kept the short name and had no party (the
  sponsors' party badge empty for 297 of 2025's 1,797 bills, 249 of 2026's 1,881). convert.py's `by_end()` now takes the
  one member of the house whose name ends so (accents dropped, with the initial's first letter): 281 and 236, the rest
  committees, county delegations, the presiding officers' bills and members who left before the member list was read
  (2025's Mangione, Senator Jackson, M.: the member list is only today's).
- **After a veto, and future dates (2026-12-08).** A veto not overridden can carry a motion in the next session: "Motion
  Special Order vote on veto until next session (Delegate Moon) Adopted" (a delay) or "Motion to Postpone Indefinitely
  (Senator King) Adopted" (the veto stands, no vote). They stay in History; the row's latest action is the veto
  (billfacts.js's AFTER_VETO). The bill list dates a prefiled bill's first reading by the opening day and a hearing by
  its scheduled day: convert.py drops steps dated after today, keeping the committee. 2027's first listed bill, HB 2000
  (and SB 2000), "ITO Testing for 2027 Legislative Session Bill 1", is the IT office's test record: left out (TEST_BILL),
  and fetch.py doesn't count it as a prefiled bill.

- **Special sessions (2026-12-10; docs/features.md, "Special sessions"):** shown with their year's. fetch.py's `specials()`
  reads each one's own bill list (/2026S1/misc/billsmasterlist/legislation.json; a blank file for a session with no bills;
  404 for none) into data/md/legislation_2026S1.json, and `governor("2026S1", ...)` its passed bills' pages. Since 2023: one
  of December 16, 2025 (vetoes and a new Speaker; no bills), and one of August 3-4, 2026: HB 2100-2102 and SB 2100-2102,
  four records (HB 2100, Chapter 881, sent to the voters; HB 2101, Chapter 882, a law). The regular list once held them
  (it doesn't now; load() would leave them out of it). Their roll calls are numbered on with the year's under the year's
  address (House 1730-1756), so roll_calls()'s files already have them; the walk goes on for a month after a special session.
  states/md/ballot_results.json's key is the number on the page ("2026:HBXA2100"). Committee votes aren't read.

- **Photos from the member pages (2026-12-30):** fetch.py's `member()` keeps each page's portrait ("/2027RS/images/attar02.jpg"
  on mgaleg.maryland.gov, the files Open States links, year folders and all); contacts.py uses it. The pages are read once a
  day already, so no requests are added.
