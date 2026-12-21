# New Mexico

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **New Mexico (built 2026-11-13):** `python3 states/nm/fetch.py`
  reads www.nmlegis.gov (see its docstring) into data/nm/<year>/; `python3 states/nm/contacts.py` (every run; add it to
  states.json's run after fetch.py: check_site.py wants contacts_<year>.json fresh) builds the contacts; `states/nm/towns.py`
  was run once. A page a year (`YEARS = 1`): a session from the third Tuesday of January, 60 days in odd years and 30 in even
  years (only the budget, the governor's call and vetoed bills), `session_kind()` "long"/"short"; `opens()`/`sessionEnds()`
  in profile.js compute both (no `dated`). Memorials and joint resolutions other than constitutional
  amendments are left out. The converter reads no database: the Access file (LegInfo<yy>.zip) isn't needed (it was read
  once, by hand, with the pure-Python `access-parser` in a scratch environment, to check totals; it fails on LegInfo25), so
  nothing beyond Python's standard library is needed on GitHub. `states/nm/convert.py` reads each bill page's spelled-out
  actions (with calendar days) and, where they're short, the coded ActionText ("[5] HHHC/HJC-HHHC [8] DP-HJC ... SGND BY GOV
  (Mar. 21) Ch. 13."; key in data/nm/abbreviations.html): "Sent to HHHC - Referrals: HHHC/HJC" lists the committees in order,
  and there's no line when the bill moves on, so the referral list is followed (a report sends it to the next committee, the
  last one's to the floor; "Referred to:", "re-ref", "HAFC ref w/drn", "SCC referral removed" change it); "Withdrawn from
  committee ... for subsequent action" goes to the floor or the committee the ActionText's "w/drn-HTRC" names. Committee
  reports: "Do Pass", "Do Not Pass but ... Do Pass ... on Committee Substitution", "without a recommendation", "Do Not Pass,
  Bill Has Died", "Tabled Indefinitely". In 30-day sessions the Senate Committees' Committee (SCC = SXCC) rules each Senate
  bill germane first ("Reported by committee to fall within the purview of a 30 day session"); "Not Printed" ("not prntd-HRC")
  bills go to House Rules (HRC = HXRC): both are `STATE.gates`. "Passed in the House of Representatives - Y:64 N:0" is the
  passage; "Failed to Pass in the Senate, Bill Has Died" takes its tally from the ActionText. Second-house amendments (its
  committee's amendments or substitute, "Senate Floor Amendment", "fl/aaaa", "Floor substitute adopted") need "House has
  concurred", the other house receding, or both houses' "Report Adopted" (conference). The governor's lines have no calendar
  day: "Signed by Governor - Chapter 13 - Mar. 21", "LAW WITHOUT SIGNATURE." (day and chapter from the ActionText),
  "Vetoed by Governor" (dated from the governor's message), "Pocket Veto" (dated the governor's last day, 20 days after the
  session), "(partial veto)" in the ActionText (line items), "Veto Override Passed in House" (HB 65 of 2025: the Senate never
  voted, the veto stands). Chapters come from the ActionText: the spelled-out line is wrong twice (below). "Succeeding
  entries: H 2": folded into HB 2 (HB 3 each year). "Action Postponed Indefinitely": the session ended. Totals match the
  pages' "Current Location" bill for bill and the Legislature's own counts: 2024 69 laws, 1 veto, 2 pocket vetoes (LegStats:
  69 chapters, 1 veto, 72 to the governor), line items on HB 2, HB 252, HB 308, SB 246, SB 275; 2025 160 laws, 18 vetoes, 17
  pocket vetoes (the Legislature's and the press's count; LegStats unreadable), line items on HB 2, HB 450, SB 5, SB 31, SB
  425; 2026 71 laws, 2 vetoes, 1 pocket veto (LegStats the same), line items on HB 2, HB 332, SB 240, SB 273. Chapters run
  1-N with none missing or repeated. No law without signature but SB 104 of 2026. Constitutional amendments are joint
  resolutions whose short title ends ", CA": a majority of each house's members, then the voters (`amendmentOnce`,
  `ballotEvenYears`); "Signed by one or both houses ... SGND (C.A. 3)" is passed (2024 SJR 1, SJR 16; 2025 HJR 2; 2026 HJR 1,
  HJR 5, SJR 1), tagged "const", stage 3, never the governor. Votes: floor votes member by member from the vote PDFs' text
  (`read_roll()`: two columns of names, each X placed under its nearest column heading; YEA/NAY/PNV/EXC/ABSENT, Senate
  YES/NO/ABS/EXC/REC; file names vary, "HJR01HSVOTE", "SJR0016SVOTE", so the house comes from the text), matched to the
  passage lines by house and tally: 173 of 174 (2024), 509 of 511, 200 of 203 (the rest have a later or earlier roll call
  than the one PDF). Committee votes from the committee reports ("The roll call vote was 9 For 1 Against"; House reports name
  the no, excused and absent members, Senate reports the yes votes too) and the tabling reports ("Motion to TABLE PASSED":
  shown as the committee's vote against the bill, with a "Tabled by" line): 476, 1,413, 494. Names are matched to that year's
  members.txt within the vote's house, whose third column is the roll calls' tag ("Martinez, A.", "Romero, GA"); members who
  served that year but aren't on it (2024 lacks four senators; Herrera, Ferrary, Reeb left in 2026) come from their own pages
  (members/<code>.html, "Years of Service"); a member whose seat someone else now holds, or (this year's page) who no longer
  serves, is named ("H?Herrera"), not given the seat; all other names match. "What it does" is the Legislative Finance
  Committee's fiscal impact report synopsis ("From the Legislative Finance Committee's fiscal impact report."): the bill's
  (or its newest committee substitute's), then later amendments' (the report lists them newest first), page footers dropped
  and paragraphs split by page breaks rejoined; 62%, 89% and 67% of bills have one (2024-26). Titles are the short titles in title case
  (each word as the reports' "SHORT TITLE" writes it). Topics from committees (`COMMITTEE_TOPICS`), else title and synopsis
  words. Earlier years linked by the same short title and prime sponsor code, one bill each year, never laws or
  appropriations. Contacts: each year's members.txt (Capitol room and (505) 986 phone, several shared; email), names and
  pages from the members' pages, committees with chairs from committees.json; this year's page lists only members serving
  now (House 37 and 64 vacant). Leaders: Speaker Javier Martínez, President Pro Tempore Mimi Stewart (the Lieutenant
  Governor presides over the Senate); the Legislature elected in November 2026 organizes in January 2027: update `LEADERS`.
  Governor Michelle Lujan Grisham (D), term-limited: a new governor takes office January 1, 2027: add them to `GOVERNORS` and
  legislatures.json. Governor 3 days (Sundays excepted) in session, else law without signature; 20 days after adjournment
  for bills passed in its last 3 days, then a pocket veto (`govDeadline()`); override two-thirds. **The pocket veto ends
  with the 2027 session** (2026-12-21): voters approved Constitutional Amendment 1 (HJR 2 of 2025, Art. IV sec. 22 B and
  D; certified by the State Canvassing Board 2026-11-24; the Legislative Council Service's booklet: amendments take
  effect on approval): a bill presented in the last 3 days becomes law unless vetoed within 20 days after adjournment,
  and every veto, whole or line-item, includes a substantive explanation. profile.js's `oldRule(session)` (before 2027)
  keeps the old wording for older sessions; `pocketVetoTip` explains older pocket vetoes. **After the 2027 session's 20
  days (about April 2027):** read how the Legislature's pages record a bill that became law this way, and check the
  converter makes it a law (stage 5, not "Sent to the governor, no action"). The governor's phone,
  address and contact page are from governor.state.nm.us/contact-the-governor/ (checked by program 2026-11-13, not by the
  owner). Places (`towns.py`): cities, towns, villages, Census-designated places and counties, separate Senate (42) and
  House (70) lists.
- **Committee agendas (2026-11-22):** `agendas()` in states/nm/fetch.py (every full run, before the bills) reads the
  Session Calendar page (/Calendar/Session), which during a session links each committee's hearing agenda
  (/Agendas/Standing/HJCageFeb04.26.pdf: code, "age", day) and each house's daily schedule of committee hearings
  (hSched020426.pdf, sSched020426.pdf; a day's schedule also lists the next days' hearings); when it links none, it reads
  the year's archive instead (/Calendar/Session_Archive?Year=2026, the page the "Archive" button goes to, which lists
  every agenda and schedule posted that year with its hearing day and posting time). The PDFs dated (by file name) from
  yesterday to three weeks ahead are read each run, as text by pdftotext: a hearing is a heading ("HOUSE JUDICIARY
  COMMITTEE - Christine Chandler, Chair"; the Senate's schedule leaves out "SENATE": "FINANCE COMMITTEE - ..."; a long
  heading wraps: "HOUSE RURAL DEVELOPMENT, LAND GRANTS AND CULTURAL - LINDA SERRATO, CHAIR" / "AFFAIRS COMMITTEE"), its day
  and time ("Wednesday, February 4, 2026 - 1:30 PM or 15 minutes after the floor - Room 309") and its bills ("HB 70",
  "CS/HB 49", "SB 3/a", "HJR 1 /a"; memorials and resolutions left out). A committee's own agenda (often "REVISED")
  replaces what the schedule says about its hearing that day. Committee names: "House Judiciary", "Senate Tax, Business
  and Transportation" ("&" as "and"). Into data/nm/<this year>/agendas.json; `agendas()` in convert.py keeps meetings from
  today on. Tested as of 2026-02-04 with the 2026 archive (16 PDFs for February 3-4): 23 hearings, 88 bills, all matching
  2026 records. Untested: the live Session Calendar's own list during a session (its committee lists say "No Committee
  Schedule Found" now; the archive is the fallback). The HTML committee calendar (/Entity/House/Committee_Calendar) is
  empty between sessions and wasn't used. A failed request keeps the last file; without pdftotext it's skipped.
- **Light history, 2015-2017 (2026-11-29):** see states/LIGHT.md. A page whose steps have no calendar day, or none but the
  governor's lines, is read from its coded ActionText (`coded_actions()` in convert.py: the same records as the pages'
  own lines for every 2024-26 bill); committees of earlier years are named from the abbreviations key (`OLD_COMMITTEES`),
  with topics in profile.py's COMMITTEE_TOPICS. 2015-2017 (and 2018-2022, for committee topics) wait to be written again.
- **Older years' "What it does" (2026-11-29):** the fiscal impact reports the light runs read (the converter's
  texts_<session>.json) are now kept as the light records' `what`; they come with the pending rerun (states/LIGHT.md).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's floor or committee amendments with no "has concurred with ... Amendments" or recession (`amended_by`); `conf` from "failed to recede", conference reports. 1 in 2024, 2 in 2025, 1 in 2026 (none in conference); checked HB 149, HB 346 of 2025, SB 100 of 2026.

- **Older years left at the governor's desk, settled (2026-11-30):** 2015 HB 130, HB 379, SB 159 and 2022 SB 38, from each bill's page (by hand). states/nm/light.py's settle(), kept in states/nm/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **2017's vetoes against the count (2026-12-01):** the Legislature's own database (LegInfo17.zip in /Sessions/17%20Regular/
  other/, an Access file; read with the access-parser package) agrees with data/nm/light_2017.json.gz bill for bill: 74
  "VETO." and 56 "POCKET VETO." in Legislation.ActionText (130 bills), 147 laws, 3 of them with line-item vetoes ("(partial
  veto)": HB 1, HB 2, SB 113); LegStats' bills sent to the governor (84 + 107 + 53 + 33) are 277 = 147 + 130; the
  ExecMessages folder holds a message for each of the 74 vetoes and none for the pocket vetoes. No memorial or resolution
  was vetoed. The press's 140-141 doesn't match any count of this session's bills (with the line-item vetoes, 133; with the
  May special session's SB 2 veto and three line-item vetoes, 137); nothing changed. LegStats' chapter and veto columns are
  mostly empty for 2017 (7 + 4 chapters): don't use them. HB 126's chapter is blank in the database and its page.
- **Veto messages: every veto but the pocket vetoes (2026-12-02).** The live site had messages for 33 of 76 vetoes of
  2023-26 (the survey's 47 counts line-item messages on laws too); of the 43 without, 41 are pocket vetoes: 2023 21 of 35 without (all 21 pocket vetoes), 2024 2 of 3 (both pocket),
  2026 1 of 3 (pocket), 2025 19 of 35: 17 pocket vetoes plus SB 17 and HB 65, whose ExecMessages PDFs are scans with no text
  layer (pdftotext gave nothing, so they were saved empty). A pocket veto has no message (the governor simply doesn't sign:
  N.M. Const. art. IV, § 22), so those stay without; the status line says "a pocket veto". fetch.py now reads a message
  with no text layer by OCR (`ocr_message()`, states/letters.py; the job installs tesseract-ocr) and saves it with a first
  line "[OCR <engine>]"; a message saved empty before is read again once (`empty_scan()`); convert.py's `veto_message()`
  turns OCR text into the letter's paragraphs (`L.ocr_letter()`, from the salutation, "President Pro Tempore Stewart and
  Members of the Senate:", the page footer "State Capitol * Room 400 ..." dropped) and marks the record `ocr` with the
  PDF's `url`. Tested on both letters (read word for word but for the letterhead, which is cut): 2025 now 18 of 18
  messages for the vetoes that have one.
- **Floor calendars (2026-12-02; fetch.py's `floor_calendars()` and `floor_calendar()`, called from `agendas()`;
  convert.py's `agendas()`).** Each house's daily calendar is a text PDF, /Agendas/Floor/hFloor021226.pdf (sFloor... the
  Senate's; "_Supplemental", "_Supplemental2", "_SupplementalConcurrence" added through the day), linked from the same
  Session Calendar page (or the year's archive) `agendas()` already reads, posted the evening before; robots.txt bars only
  *.axd. The file's date can differ from the day it's for (sFloor021126.pdf is headed Tuesday, February 10), so the day is
  the heading's. Each calendar dated (by file name) from yesterday on is read once, into data/nm/<year>/floor.json. House:
  its "Third Reading Calendar" table ("1   HB 111", "4   HJC Sub. for / HB 164", "HB 108/a"). Senate: "THIRD READING OF
  LEGISLATION", each entry spelled out over several lines of its first column ("(2)  SENATE TAX BUSINESS AND /
  TRANSPORTATION COMMITTEE / SUBSTITUTE FOR SENATE / ... / BILL 20": the last measure named), up to "BUSINESS ON
  PRESIDENT'S TABLE"; memorials left out. The Senate's are votes set for that day; the House's "listed". Measured on four
  calendars of 2026 (February 5 and 12, each house; read 2026-12-02, with the archive page 5 requests), against the
  records' steps in that house: Senate 9 of 12 (75%) that day, 12 of 12 by the next; House 16 of 35 (46%) that day, 63%
  by the next (its calendar carries bills for days).
- **Identical House and Senate bills as one record (2026-12-02):** members file the same bill in both houses, and the
  Legislative Finance Committee's fiscal impact report says so near its top, among its notes on related bills: "Duplicates
  Senate Bill 68" (HB 89 of 2025), "Duplicates Senate Bill 295 and duplicates Senate Bill 249 in part" (HB 344: only SB 295).
  `twins()` in convert.py reads every report saved for a bill (firs/, already downloaded for "What it does") with `DUP`
  and joins the pairs with states/twins.py's `pair_up(mutual=False)`: only bills with a report say it, so one report naming
  the other is enough; a bill naming or named by two of the other house is left out ("several"); "in part", lists ("House
  Bills 11 and 12"), another session's bill ("from the 2025 Legislative Session") and "an appropriation in the LFC
  recommendation" don't count. Pairs: 31 of 2024, 37 of 2025, 13 of 2026 (fewer reports name related bills in 2026's
  short session), none left apart, none both laws. Every pair read (both short titles and sponsors): all the same
  proposal, including SB 316 of 2024 (a "public peace, health, safety and welfare" dummy bill whose substitute duplicates
  HB 274's advanced energy equipment credit, per its report) and HB 95 / SB 35 of 2026 (duplicates as filed; both later
  amended to add the 1st district's judgeship). The rest have no report or a report without the line: bills with no fiscal
  impact rarely get one, so these are the pairs the record names, not every pair.
- **Photos (2026-12-03):** the Legislature's own by sponsor code, the contacts' "id" (/Images/Legislators/Senate/STHOR.jpg,
  about 40 KB, as the member pages show; robots.txt bars only .axd): photos.py's PATTERNS. 88 of 110 before, 110 after.


## Speaking up at a hearing (2026-12-03)

fetch.py's comment_address() reads a Senate committee's own agenda for its written-comment address ("please email SJC.Zoom@nmlegis.gov") into the agenda entry's `{"email"}`; the House's agendas name an address only for amendments and handouts, so House hearings get no row. Tested on 2026's SJC, SFC, SHPAC, SCONC and SEC agendas.
- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** the general obligation bond acts, each several bond questions: HB 308 of 2024 (Questions 1-4, all approved) and HB 248 of 2026 (Questions 1-3, all approved), from the Secretary of State's official results; the entry's words give the range and its yes the lowest.
- **Special sessions (2026-12-10):** fetch.py's `special_sessions()` reads those in the bill list page's session menu
  ("2025 2nd Special": `year=25s2`, /Sessions/25%20Special2/) into data/nm/2025S2/, until 45 days after the last step. Since
  2023: July 2024 (17 bills, HB 1 a law), October 2025 (11, five laws), November 2025 (2, HB 1 a law), as the
  Legislature's own list gives them. The agendas and floor calendars dated after the regular session go to the year's
  latest special session's bills (one session's HB 1 isn't the other's).
