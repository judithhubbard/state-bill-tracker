# Nebraska

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Nebraska (built 2026-11-13):** `python3 states/ne/fetch.py` reads
  nebraskalegislature.gov's pages (see its docstring; Crawl-delay 3) into data/ne/<first year>/; `python3
  states/ne/contacts.py` (add it to states.json's run after fetch.py) builds the contacts; `states/ne/towns.py` was run once.
  A page per two-year Legislature (`YEARS = 2`; the 109th is 2025-26): a 90-day session in the odd year (to early June) and a
  60-day one in the even year (to mid-April), each from the first Wednesday after the first Monday of January; bills carry
  over, and every bill still pending on the second session's last day is indefinitely postponed (`P.LAST_DAY` and
  `STATE.dated` hold each session's last day: add each new one). **One house:** the shared code's houses are one letter,
  "L" (`P.LOWER`, bills "LB 7", seats "L:12", "Sen."), `STATE.houses = { L: "Legislature" }`; tracker.html's `UNI` (one
  entry in `STATE.houses`) leaves out stage 2 ("passed one house": never used), the pipeline row, the second chamber in
  progress filters, the odds chart's step (`L3`), the month row, persistence and person-stats rows, the house choices in
  "Who works on what/with whom", the committees' second column, and words "Passed both houses" as `STATE.passedBothText`
  ("Passed the Legislature", `PASSED_BOTH`). A passed bill carries `passedS` and `passedA` both (data_check's "both houses"
  test). **Nonpartisan:** no party anywhere (contacts' party is empty; `C.parties()` is {}); `STATE.nonpartisan` (`NOPARTY`)
  hides the party filter, the party statistics and keys; states/legislatures.json `"nonpartisan": true` makes balance.py
  count members as "N" with no majority ("Legislature: nonpartisan" and the note in the header) and front_page.py give a
  neutral ring (home.html `.dot.N`, legend "Nonpartisan"). The governor is partisan (Jim Pillen, R). `states/ne/convert.py`
  reads each bill's history (oldest first after reversing the page): referral; "Notice of hearing" (every bill is heard);
  "Placed on General File [with AM..]" = the committee advanced it; General File, Select File and Final Reading are the
  three floor rounds (`statusDesc` "On the floor (Select File)"); "Passed on Final Reading 47-0-2" the passage ("with
  Emergency Clause" needs 33); "Presented to Governor on ...", "Approved by Governor [with line-item veto] on ...", "Returned
  by Governor without approval" (veto), "Became law without Governor's signature", "Failed to become law notwithstanding the
  objections ..." (override failed; 30 votes). Governor's lines are listed days late: their own wording dates them. Numbered
  motions ("Hunt MO506 Bracket until ... filed", then "MO506 prevailed") are read by their filed description: bracket and
  indefinite postponement kill, recommit sends back, cloture (33 votes) ends a filibuster; amendments' filed/withdrawn lines
  are dropped, adopted/lost kept. "Indefinitely postponed" on the Legislature's last day is "Died when the Legislature
  adjourned"; earlier, in committee it's a committee kill, on the floor a floor kill, except that at the end of each first
  session the bills whose text already went into another are postponed in a batch (148 in 2023, 46 in 2025): their line
  says so. "Provisions/portions of LB80 amended into LB814 by AM915" is on both bills: the source gets "Its provisions were
  amended into LB 814 (it became law)" and `STATE.endedNote()` shows "Amended into LB 814"; the host gets one line listing
  them. Priority designations ("Ballard priority bill", committee, "Speaker priority bill", "Speaker Major Proposal") are
  history lines; `STATE.rowTags()` (a shared hook) tags the row "Priority bill". "X name added" lines are the co-sponsors.
  **A bills** ("LB 304A", the appropriation for LB 304) are shown, marked `shell` (left out of the statistics and
  legislators' numbers, tagged "A bill": `STATE.shellTag`, `shellTip`, `shellNote`). Constitutional amendments are "LR 19CA"
  resolutions: three-fifths (30) on Final Reading, then the voters ("Presented to Secretary of State"), tagged "const",
  stage 3 (`amendmentOnce`; 2025's LR 19CA, term limits). Votes: every vote file linked from a bill's own steps, member by
  member: General File and Select File advances, Final Reading, cloture on the bill, override (labelled by round in the
  vote's committee slot; `STATE.voteWhat` names it); amendments' votes left out; roll-call names are surnames ("Cavanaugh,
  J."; a trailing "*" dropped), tied to current senators only (`VOTE_NAME_FIX`: plain "Meyer" is Fred Meyer in 2023-24,
  Glen Meyer in 2025 until Fred Meyer came back in January 2026). Totals match the Clerk's final worksheets bill for bill
  (`python3 -m states.ne.convert`, `checks()`): 108th 250 laws (67 A bills; LB 20 and LB 20A without signature; LB 818
  line-item veto; LB 814, the budget, line-item veto partly overridden), 2 vetoes standing (LB 25, LB 307; the override of
  LB 307 failed 27-20); 109th 364 laws (44 A bills; LB 1237 and LB 1237A without signature), 7 vetoes (LB 287, 319, 839,
  878, 929, 1029, 1256; every override failed), LR 19CA to the voters. Topics from the referral committee
  (`COMMITTEE_TOPICS`) and title words. "What it does" (`states/ne/texts.py`, from PDFs fetch.py's `statements()` saves as text in
  data/ne/<year>/docs/) is the committee statement's "Summary of purpose" when the committee advanced the bill (about 40%
  of bills), with its "Explanation of amendments" as what the committee changed (or as the statement itself when the
  amendment replaced the bill); vote tables, testifier lists and the section-by-section part are dropped. Otherwise it's
  the introducer's statement of intent, labelled as such (kept: the owner's decision 2026-11-14; about 98% of bills have
  one or the other). Committee statements
  are re-read when the bill is placed on General File again; A bills have none. Committee votes (2026-11-22): the same statement's "Roll Call Vote - Final Committee Action" ("Aye: 7 Senators Bosn, DeBoer, ...", "Nay: 1 Senator McKinney", "Absent:", "Present Not Voting:"; senators who share a surname are "Cavanaugh, M.") is the committee's vote to advance the bill, dated by its "Placed on General File" line (`committee_roll()` in convert.py; only bills advanced: committees vote in executive session and publish no vote on bills they hold). Checked on the 14 statements the local copy has; needs only a rebuild. The first copy is about 2,700 PDFs (about
  3 hours at the crawl delay) and never marks the state incomplete; the summary line is the one-line title. Earlier Legislature linked by the same title (six words or more) and
  introducer, never laws or appropriations. Contacts: 49 senators with Capitol room, phone, email, photo; 14 standing
  committees and the Executive Board with chairs and vice chairs (meeting days shortened by `meets()`); Speaker John Arch
  (`LEADERS`; the 110th Legislature elects its own in January 2027). A past Legislature's contacts are current senators who
  introduced bills in it; former senators are names only. Places (`towns.py`): cities, villages, Census-designated places and
  counties with their districts, one list (New Jersey's shape: a district has one senator). The governor's contact page and
  phone ((402) 471-2244) are from governor.nebraska.gov (checked by program 2026-11-13, not by the owner); Pillen ran again
  in November 2026: if a new governor takes office in January 2027, add them to `GOVERNORS` and legislatures.json.
- **Next Legislature (2026-11-22):** Nebraska has no prefiling: the 110th's bills (LB 1 on) come from its first day,
  January 6, 2027. fetch.py starts the new Legislature on January 5 (one search for LB 1 a run until it's there); a
  Legislature with LB 1 looked up and not found yet doesn't hold the state back, and convert.py's `sessions()` shows it
  from its first bill page.
- **Floor calendars (2026-11-22):** `floor_agendas()` in states/ne/fetch.py reads the daily agenda as CSV,
  `/calendar/agenda.php?day=YYYY-MM-DD&print=csv` (robots.txt allows it; the 3 s crawl delay kept), for today and the
  next three days, in session only (January to mid-June): up to four requests a run, into data/ne/<first year>/floor.json
  (`{day: [[section, document], ...]}`, a month kept; no time of day). convert.py's `agendas()` shows the bills on General
  File, Select File and Final Reading (consent calendars, priority bills, budget bills) as "Legislature floor", "listed":
  a bill can stay on the agenda for days (LB 753 of 2026: Final Reading April 7 and 8, passed April 9). Left out: A bills
  (not records), motions to return to Select File, resolutions other than constitutional amendments. Tested on ten 2026
  days (March 23 to April 9: 114 bills, all records but LR 298CA, which isn't a record): 73% had a floor vote (advanced or
  passed) that day or the next. The agenda is normally posted the evening before (not measured: no Last-Modified).

- **Omnibus asks (2026-11-30):** `omnibusAsks`, `itemVeto` and `omnibusHow` in profile.js. build_data.py's
  `omnibus_comms()` finds nine committees whose bills became law inside a larger bill from them (5 or more in a session):
  Appropriations (LB814 of 2023, 37; LB261 of 2025, 10), Revenue (LB727, 28), Health and Human Services (LB227, 25),
  Banking, Commerce and Insurance (LB92, 17), Judiciary, Education, Transportation and Telecommunications, Natural Resources,
  Government, Military and Veterans Affairs. The panel asks the chair to "put it on the committee agenda, or include it in a
  larger bill from the committee" until the latest day such a bill passed (June 1).

- **Older years left at the governor's desk, settled (2026-11-30):** 2017-21 from the Clerk's final worksheets (r1dayfinal/r2dayfinal.pdf): every law and veto, matching the worksheets' totals. states/ne/light.py's settle(), kept in states/ne/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Older years' bills that became law inside a larger bill (2026-12-01):** the light files carry `partOf` from the
  sources' own lines, "Provisions/portions of LB197 amended into LB324 by AM662" (LegiScan 2015-16, Open States 2017-22),
  by states/part_of.py's rules (states/light.py's mark_part_of(), `--partof`; states/LIGHT.md): 163 bills of 2015-16, 137 of
  2017-18, 216 of 2019-20, 223 of 2021-22 (2023-24: 423, 2025-26: 284). A sample of 20 read against nebraskalegislature.gov's
  bill pages: all 20 name that law. Open States lists A bills before their bills, so LB1034A (the appropriation) took
  LB1034's bills until part_of.py matched numbers as written first.
- **Veto letters (2026-12-02; checked on GitHub's copy the same night):** states/ne/vetoes.py reads the Legislative
  Journal page each vetoed bill's page links ("Returned by Governor without approval ..." / "Approved by Governor with
  line-item veto ..." -> /FloorDocs/109/PDF/Journal/r2journal.pdf#page=1705): fetch.py downloads the session's journal
  once a week at most while a vetoed bill's pages aren't saved, and keeps only those pages' text
  (data/ne/vetoes/<legislature>/<LB839>.txt). The letter runs from the salutation to "Sincerely" and must name the bill;
  the opening "With this letter, I am returning LB 839 without my signature ..." is dropped. GitHub's first run saved all
  11 letters, every veto of the Clerk's worksheets: 2023-24 LB 25, LB 307 and the joint line-item letter of LB 814 and
  LB 818; 2025-26 LB 287, LB 319, LB 839, LB 878, LB 929, LB 1029, LB 1256. As first written it kept only 6: the
  journal writes an emergency-clause bill "LB 287e" / "LB878e" (so the bill's number wasn't found: LB 287, 878, 814,
  818), LB 319's salutation is on the page before the one linked (its letter is read from "With this letter, I am
  returning LB 319 ..."), and the journal's running heads ("878 LEGISLATIVE JOURNAL", "SIXTIETH DAY - APRIL 17, 2026
  1703") and LB 307's footnote marks ("fentanyl. 1") were in the text; all fixed and read over. The governor's .txt
  letters (governor.nebraska.gov/sites/default/files/doc/press/Governor-letter-to-the-Legislature-LB-839.txt) are a
  second source.
- **The money step (2026-12-02, the owner's order for the January-March sessions; states/ne/money.py, tracker.html's
  moneyAhead() and fundStep()):** a bill with an A bill (Rule 5, Sec. 7(f), (g) of the 109th Legislature's rules: drafted
  from the fiscal note at the Appropriations chair's direction when a new or changed program needs an appropriation, placed
  straight on General File, "shall accompany the original bill through all stages"; the main bill is bracketed on Final
  Reading until the A bill reaches Final Reading and is voted on first) says "Its A bill, LB13A, carries the money it
  needs. Of bills with an A bill in 2023–24, 7 in 10 became law." (the rule in its tip). Measured from the records (A bills
  are records here): 108th Legislature 106 bills with A bills, 73 laws (6 whose A bill didn't pass); 109th 74 and 60 (16).
  "Most after the budget passed" is said only with 20 such laws in budget years and 60% after (2023: 18 of 19 on or after
  LB 814's May 18 passage; 2025: 48 of 60 counting 2026, LB 1071 April 1). Rule 8, Sec. 5: in a 90-day session General
  Fund A bills aren't read on Final Reading until the budget passes; the budget bills go on General File by the 70th day
  and are to pass by the 80th (40th and 50th in 60 days). Funding asks (`STATE.fundCal`): the governor's budget on or before
  January 15 of odd years (Neb. Rev. Stat. 81-125), then the Appropriations Committee's chair and your senator, until the
  mainline budget bill passes (money.py's budget(): LB 814 May 18, 2023, LB 261 May 15, 2025, LB 1071 April 1, 2026).

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** fetch.py's videos() reads each bill's get_video.php list when its page changed (crawl delay): hearings by committee, floor sessions (whole sessions, kept when the day has one). An A bill's list is its bill's,
card for card (all 16 of 2025-26 on 2026-12-03): left out (convert.py's videos()), and the A bill no longer borrows its
bill's videos or hearings by its number without the "A" (build_data.py's `named()`). The lists are wider than the bill
(LB13's 20 cards had Revenue, General Affairs, Judiciary and Business and Labor hearings; 789 of 1,195 committee cards
were in a committee the bill wasn't referred to), so since 2026-12-03 a committee card is kept only on a day the history
sets the bill's hearing for, in a committee it was referred to, and a floor session's only on a day of floor action
(`VIDEO_FLOOR`: advanced, amended, passed, a motion, cloture): on that day's copy 2,978 cards for 300 bills became 589 for 284 (LB13:
its January 22 hearing and its March 5 General File debate).

**Fiscal notes (2026-12-03; states/ne/fiscal.py, link only):** the Legislative Fiscal Office's notes. A bill's page
(already downloaded) links "Fiscal Note" (/bills/view_fiscal.php?DocumentID=<bill id>) only when it has one: 1,246 of
1,366 pages of 2025-26, 1,398 of 1,553 of 2023-24; the rest are nearly all "A" bills. That address redirects to the PDF
when there's one note (/FloorDocs/109/PDF/FN/LB1_20250109-140408.pdf) and lists them newest first when there are several
("Fiscal Note for LB50 submitted May 13, 2025 3:29pm"); that is the link. Checked 2026-12-03 on 11 bills (LB 1, 50, 120,
300, 420, 650, 777, 900, 1010, 1100, 1250; 4 s apart, robots.txt's crawl delay is 3): every one opened a note or a list.
No headline: 2026's notes are images; earlier ones are agency-by-agency tables beside the Fiscal Office's own estimate.
- **Votes that failed with more yeas than nays (2026-12-06).** Cloture (33 votes), and a final reading with the emergency
  clause (33): "Cloture failed: debate goes on, and the bill is set aside, 31-18 (33 votes needed)" read "Cloture: 31–18" as
  if carried (25 votes in 2023-26). states/vote_result.py marks them "F" from the record's line: "(failed)".
- **Special sessions (2026-12-10; docs/features.md):** `specials()` in fetch.py finds one by searching LB 1 (a page for the
  regular session and one per special session, whose documents end "_S1"), weekly, and reads its LBs into data/ne/2023-s1/;
  convert.py shows them as "LBXA34". The 108th's First (July 25-August 20, 2024): 81 LBs, 4 laws (LB 2, 3, 4 and 34), as its
  final worksheet (s1dayfinal.pdf) says. Left out: its two A bills (34A a law) and 24 constitutional amendments (none
  moved), whose numbers ("LB34A", "LR1CA") the shared special-session numbers don't hold.
