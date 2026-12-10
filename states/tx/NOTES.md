# Texas

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Texas (started 2026-10-30):** `python3 states/tx/fetch.py` downloads each bill's history XML from the Legislature's FTP
  site (see the tx-data-sources memory; its Acceptable Use file asks data users to use it, not the TLO website), only
  files whose listing date changed, six folders at a time (about a second a file: the first full copy of three sessions
  takes hours). `complete()` re-downloads files cut off mid-transfer. Sessions are the Legislature's codes (`code_of()`:
  2025 -> "89R"; special sessions: at the end of this file). `states/tx/convert.py` reads the action codes (H555 House passed, S576
  Senate passed, E015 sent to the governor, E020/E025/E030 signed/filed without signature/signed with line-item vetoes,
  E035 vetoed; H/S 0xx-1xx referrals, 25x/28x reports, H245/S275 "left pending"); a reported House bill is shown in the
  Calendars Committee until it's placed on a calendar. H825/S825 "Transmitted to the Governor" is NOT a sending (it's on
  bills still in committee). Identical companions are one record (below); other companions show as similar bills. Committee votes are totals from the histories (House committees' members from the HRO floor reports, below);
  floor votes by member come from the journals (`states/tx/journals.py`): the House Journal's record votes by the "RV#"
  numbers in the histories, and the Senate Journal by each bill's heading (it has no record numbers), including the
  Local and Uncontested Calendar's list format and a date's second journal ("...SJ04-12-F1.HTM"); "(Same as previous
  roll call)" means the vote just before, motions included. About 98% of Senate passages are found; every list's
  count matches its tally. `states/tx/contacts.py`: the House's member and
  committee JSON, each senator's page, parties from the Legislative Reference Library; `dataName` is the last name, or
  "Bell, Keith" where two members share it. Counties with each district's share (`states/tx/towns.py`, run once, from the
  Texas Legislative Council's r4.pdf district reports). "What it does": the bill analyses
  (`states/tx/texts.py`): the current session's every run, and (2026-11-22) each earlier session's with six minutes a
  run until all are read (2023: about 3,200 analyses, a few runs; then 2021), cached by address in <code>/analyses.json. Session dates are computed (`opens()`, `sessionEnds()` = day 140, House deadline day 122,
  governor 10 days without Sundays or 20 after adjournment). Leaders: the Speaker, and for the Senate the Lieutenant
  Governor (not a senator). Totals for 2025 to check against: 1,047 signed, 140 filed without signature, 26 vetoed
  (reports/signedbygov.htm etc. on the FTP site).
- **Veto messages (2026-11-22):** the governor's objections, from two sources. (1) The journals the site already reads
  (`journal_vetoes()` in convert.py): a veto during the session is a message read in a house ("TO THE MEMBERS OF THE
  HOUSE OF REPRESENTATIVES AND SENATE ..." or "... SENATE AND HOUSE ...": "do hereby disapprove and veto House Bill No.
  353 ... due to the following objections:"), and the Senate Journal's last day prints every post-session proclamation
  for Senate bills (88R: 53). The reasons run from "the following objections:" to "Since the ... Legislature ... by its
  adjournment" / "Since you remain gathered" / "Respectfully submitted". (2) House bills vetoed after the session are in
  no journal read here: `states/tx/vetoes.py` (run by fetch.py, 8 minutes at most, never holds Texas back) reads the
  governor's scans by OCR (states/letters.py): the legislative statements' list (gov.texas.gov/news/category/legislative,
  2021's one post per veto, "HB_1193_Veto_Statement.pdf") and the 2025 special session announcement's
  VETO_proclamations_SCANS_2025-06-22_(2).pdf (34 pages, one proclamation a page), split by the bill each page vetoes
  into <code>/vetoes/<HB305>.json; data/tx/veto_pdfs.json lists the PDFs read, so none is read twice. Messages from
  scans carry `ocr` and the PDF's `url`. The General Appropriations Act's line-item proclamations (SB 1) are left out.
  Counts on 2026-11-22 (journals, plus 4 OCR'd locally as a test): 2021 9 of 20 (the other 11 House bills' posts come
  with the first CI run), 2023 55 of 76, 2025 18 of 26 (the rest of the 2025 scan with the first run). 2023's 21
  post-session House vetoes had no allowed source: the Legislative Reference Library's scans
  (lrl.texas.gov/scanned/vetoes/88/...) are barred by its robots.txt (Disallow: /*.pdf), the Texas Register
  (sos.texas.gov) answered 403, and gov.texas.gov posted none for 2023; they were read once with the owner's permission
  of 2026-12-02 (below, "2023's missing veto messages"). OCR quality: the typed proclamations read
  essentially word for word (HB 305, 413, 449 of 2025, HB 1193 of 2021 checked against the page images); only the
  blackletter heading ("Governor of the State of Cexaz") and signatures misread, and both are cut.
  **A file named for the wrong bill (checked 2026-12-02):** the governor's HB_2248_Veto_Statement.pdf of 2021 vetoes
  House Bill No. 2448 (printed twice; the objection, releasing people from jail against SB 4 of 2017, is HB 2448's bail
  bond bill, whose history ends "E035 Vetoed by the Governor 6/18/2021"; HB 2248, 9-1-1 services, was left pending in
  committee). The file name is the slip: vetoes.py files each proclamation by the number it prints, and convert.py's
  veto_message() attaches one only to a bill at stage 6, so a name never decides. Checked on GitHub's copy the same day:
  every veto of 2021 (20) and 2025 (26) has its message, no scan or journal message is on a bill that wasn't vetoed, and
  this is the only file name that differs from its printed number (the 2025 scans are one PDF; SB_474 and SB_0813 of
  2021 give no proclamation from the scan and take the journals').
- **House committee votes by member (2026-11-22):** `states/tx/hro.py` (run by fetch.py, 8 minutes a session at most,
  never holds Texas back) reads the House Research Organization's Daily Floor Report,
  hro.house.texas.gov/pdf/fr<yyyy>/<yymmdd><A|B|C...>.PDF (no robots.txt on that host, 404, checked 2026-11-22; the owner
  approved). Only those PDFs are read there: never house.texas.gov (its robots.txt bars ClaudeBot by name) or
  capitol.texas.gov. There's no listing to read, so the days are the House's second-reading calendar days in the saved
  histories (codes 420-435, 465, 515, 522: about 41 a session), each day's parts asked A, B, C ... until a 404 (about 120
  PDFs a session; a 404 is asked again once a day while the day is under three days old). Each part is kept as pdftotext
  -layout text in <code>/hro/<yymmdd><L>.txt. Each bill analysis names its House committee ("COMMITTEE: State Affairs —
  committee substitute recommended") and every member's vote ("VOTE: 11 ayes — C. Bell, Zwiener, ...; 0 nays; 2 absent —
  ..."; "present not voting" too). A group whose names don't number its count is dropped; names split across lines are
  joined ("Leo\n Wilson", "Gervin-\nHawkins"), and a name the House writes with a comma ("Curry, Garcia, Linda, Olcott",
  CSHB 149 of 2025) is put back together when the pair is a member's dataName. convert.py puts the names (nays "N",
  present not voting "B", absent "A") on the committee vote the history already has, when the analysis's committee and
  ayes-nays are the history's; never a second vote (an analysis matching no vote is counted, `HRO_STATS`). Names go to
  seats as the journals' do (`floor_vote()`: "C. Bell" picks Cecil Bell; only the current session's members are tied to
  seats, earlier sessions' names stay "H?Name", like their floor votes). Tested 2026-11-22 on five parts (2025-04-22 A
  and B, 2025-05-26 A, 2023-04-03 A, 2021-03-30 A; 2025-04-22 C answered 404): 59 analyses with a committee vote, every
  one matching the history's committee and tally; 2025's 548 names: all tied to seats but VanDeaver and Schatzline (no
  longer members), none off the committee's current roster, 38 of 46 votes naming the whole roster. Coverage before:
  0 of 2,710 / 2,828 / 2,498 House committee votes (2025 / 2023 / 2021) named anyone; the full download (first CI run)
  should name about the bills that reached a second-reading calendar (1,500-2,000 a session). Limits: a committee vote
  with every member present and voting yes names nobody (yes votes aren't listed), and the page then can't say how a
  member voted, as for other states' unanimous committee votes; bills that never reached the floor have no analysis.

- **"What it does" from the bill's own text (2026-11-26):** bills with no bill analysis (about two thirds of a session)
  get a lead quoted from the bill as introduced (`states/tx/billtext.py`, states/billtext_lead.py): the history XML's
  "Introduced" version on the FTP site (billtext/HTML/.../HB00010I.HTM), a table of printed lines (an indented line starts a
  paragraph). "SECTION n." marks the bill's sections; a new code section ("Sec. 465.0051.", "Art. 42A.5025.") is underlined
  and counts as a section of new law; an amended one keeps its "Sec." plain and only its new whole sentences count.
  Transition clauses ("The change in law made by this Act applies ...", "This Act applies beginning with the 2025-2026
  school year.", rules "as soon as practicable") are boilerplate. fetch.py reads them before texts.py, at most 8 minutes a
  run, four at a time (about 120 a minute), laws first, then bills that passed a house; sections in
  data/tx/<code>/leads.json (read once). 89R: about 5,900 bills, about six runs.
- **Chapters (2026-11-28):** the bill histories name none; `states/tx/chapters.py` (run by fetch.py, 4 minutes a run, the
  current session first) reads each law's (E020/E025/E030) page at the Legislative Reference Library
  (lrl.texas.gov/legis/billSearch/BillDetails.cfm: "Session Law Chapter: Acts 2025, 89th R.S., ch. 1065"; its robots.txt
  allows these pages for all agents but named AI crawlers) once, into <code>/chapters.json. 2025: 1,187 laws (matches the
  1,047 signed + 140 without signature), about five runs to fill.
- **Identical companions are one record (2026-11-29, as Virginia's; states/twins.py).** Each history's `companions` field
  lists the Texas Legislative Council's relationships as filed ("SB 1413 by Nichols, Identical | SJR 22 by Kolkhorst,
  Duplicate"; also "Very Similar", "Similar"). `twins()` in convert.py pairs a House and a Senate bill of the same kind (HB
  and SB, HJR and SJR) that name each other "Identical" and no other bill of the other house so (a bill identical to
  several stays apart: 163, 205, 208 links in 2021-25; links not named back: 58, 0, 79). Never two that reached the
  governor with different results (2023: 2), nor two laws whose captions share under 40% of their words (2025: 1). Pairs:
  1,073 (2021), 1,370 (2023), 1,360 (2025); bills 7,145 / 8,342 / 9,009 -> 6,072 / 6,972 / 7,649. The one that passes
  usually takes the other's place, so laws don't change: 2025's 1,185 + 2 pairs that both became law ("twinLaws") = 1,187
  (1,047 signed + 140 without signature); 2023 1,167 + 3 = 1,170; 2021 1,053. Vetoes unchanged (76, 26). The light
  history (2019, Open States, no companions field) is paired by caption (`light_twins()`: one House and one Senate bill
  alone with their caption; on 2021-25 82-85% of these are identical companions, most others "Similar" ones such as HB 1
  and SB 1, the budget, and they find about 80% of the identical pairs): 7,547 bills -> 6,419, 1,367 laws + 6 = 1,373.

- **Older years' "What it does" (2026-11-30):** states/tx/light.py's `what()` reads 2019's bill analyses (the light
  session) from the FTP's own folder listings (analysis/html/<kind>/<group>/: 3,389 bills, 6,349 files), the latest
  analysis of each, and texts.py's `statement()`; `--what tx 2019` adds them to the light file. Sample (400 bills): 390
  statements; issue matches 35 -> 53. Of the new matches 15 of 18 were right (after issues.py's cannabis rule stopped
  reading "THC", the Texas Historical Commission in these analyses, as the drug; wrong: a tips bill as minimum wage, two
  passing mentions of human trafficking).
  On 2026-11-30 (morning) ftp.legis.state.tx.us refused connections (port 21) after the sample was read the night before;
  `what()` returns None (nothing written) when any listing fails, so run it once the FTP answers again.
- **Passed both houses in different versions (2026-11-30, the shared `differ`/`conf`):** a bill at stage 2 whose own history
  has the first house's code 806 ("Senate passage as amended reported" on a House bill, "House passage as amended reported"
  on a Senate bill): `differ` is the second house; `conf` when a conference step (715-728: requested, granted, conferees
  appointed) follows. Decided per bill before twins are joined, so a pair each passing its own house stays unmarked (HB 1852
  / SB 1451 of 2021). 2021 29 (23 in conference), 2023 20 (14), 2025 8 (4). E.g. HB 4233 of 2025: the Senate passed it
  amended May 29, a House point of order sent it back May 30, and the session ended.

- **Older years left at the governor's desk, settled (2026-11-30):** 2019's 132 bills from the FTP's bill histories (all local bills whose "Transmitted to the Governor" is the local-bill notice; none reached the governor). states/tx/light.py's settle(), kept in states/tx/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
  Every 2019 law and veto checked the same way (2026-12-03, on GitHub: ftp.legis.state.tx.us and journals.*.texas.gov
  don't resolve from the owner's computer; light-history.yml's `settle` input): all 1,429 agree (1,373 laws, 56 vetoes).
  The vetoes against every House and Senate journal day (`journal_check()`): the 16 the journals print agree; the 40
  House bills vetoed after the session (June 15, 2019) are in no 86R journal and rest on their histories' E035.
- **2023's missing veto messages (2026-12-02).** On the live site 2023 has 55 of 76, 2025 25 of 26. The 21 without in
  2023 are exactly the House bills vetoed after the session (June 14-18, 2023: HB 181, 558, 729, 1466, 2138, 2416, 2629,
  2879, 2956, 3159, 3436, 4106, 4128, 4158, 4219, 4759, 4779, 5332, 5358, 5360, 5366; the House Journal's last day, DAY75,
  lists them in its appendix, without text); 2025's one is HB 4885 (vetoed 2025-06-22). Its proclamation was read
  (GitHub's 89R/vetoes/HB4885.json): its whole objection is "I veto this bill.", which convert.py dropped as too short
  (under 40 characters); a proclamation's reasons read between both markers are now kept however short (fixed
  2026-12-02). Other official places, checked 2026-12-02: (1) the Legislative
  Reference Library's vetoes database (lrl.texas.gov/legis/Vetoes/vetoesBySession.cfm?legSession=88-0; HTML allowed for "*",
  but each statement is a scan, /scanned/vetoes/88/HB2629.pdf, under "Disallow: /*.pdf"); (2) the Texas Register, where the
  Secretary of State prints each proclamation in full in the Governor section (48 TexReg 4447, August 18, 2023: "do hereby
  disapprove of and veto House Bill No. 4158"). sos.texas.gov now answers (its robots.txt bars only Drupal paths) but keeps
  only the last year's issues (from December 2025); older issues, the SOS's own PDFs (0818is.pdf), are on the Portal to
  Texas History (texashistory.unt.edu), which the SOS page names as the archive. Its robots.txt allows "*" (Crawl-delay 3,
  Request-rate 1/3) and bars ClaudeBot by name: a university library's host, so the owner decides. (3) The House Research
  Organization's "Major Issues of the 88th Legislature" summarizes the reasons in aggregate only. Recommended: ask the owner
  whether the Portal's 2023 issues (about ten weekly issues, June 23 to September 2023, each 5-10 MB) may be read once;
  else a request to the LRL (notes/data-requests.md, "Drafts not yet sent").
  **Done 2026-12-02, a one-time exception (the owner's decision, 2026-12-02):** the owner allowed downloading the LRL's 21
  scans, lrl.texas.gov/scanned/vetoes/88/<HB181>.pdf, despite its robots.txt's "Disallow: /*.pdf": only those 21 files,
  once, from the owner's computer, one request every 6 seconds, User-Agent "statebilltracker.org (a free, nonpartisan bill
  tracker)". The list came from the LRL's vetoes database page (vetoesBySession.cfm?legSession=88-0, HTML): its House
  bills less HB 1 (the line-item veto) and HB 279 (vetoed during the session, in the journal) are exactly the 21 above.
  The scans carry the LRL's own text layer, but it splits numbers ("House Bill No. 1 8 1", "3 159"); each was read again
  by tesseract (states/letters.py's ocr_pdf(), as vetoes.py does), which read all 21 cleanly (19 the same as the text
  layer, those two fixed). Only the reasons ("because of the following objections:" to "Since the ... Legislature ...")
  and the proclamation's day (June 14-18, 2023) are kept, in the checked-in **states/tx/vetoes_88_lrl.json** ({bill: {url,
  text, day, engine, read, source}}; the PDFs aren't kept), which convert.py's `_lrl_vetoes()` reads after the journals and
  before data/tx/<88R>/vetoes/, so it works on GitHub with no download. 2023: 76 of 76 vetoes with a message. **One-off:**
  no code reads lrl.texas.gov's PDFs, and future sessions' post-session House vetoes need permission (the draft request to
  the LRL in notes/data-requests.md stays for that), or the governor's own scans (vetoes.py) if posted.
- **Floor calendars (2026-12-02; states/tx/calendars.py, run by fetch.py; convert.py's `agendas()`).** **The owner's
  decision (2026-12-02, asked directly whether the site should read the floor calendars at capitol.texas.gov/tlodocs/
  even though robots.txt lists /TLODOCS/ in capitals): yes.** Her reasoning: the Legislature publishes its data on purpose
  and the capitalized rule looks like an oversight; the FTP site has no calendars (checked). Read only the upcoming House
  and Senate floor calendars, a few files a day, at least 4 seconds apart, identified as statebilltracker.org: the two RSS
  feeds of upcoming calendars (/MyTLO/RSS/RSS.aspx?Type=upcomingcalendarshouse / ...senate, an allowed path) at most every
  4 hours, then each calendar document they link (its HTML copy, /tlodocs/<code>/calendars/html/H1YYYYMMDD.htm), each at
  most once a day and 8 a run, into data/tx/<code>/calendars.json. Every HB, SB, HJR and SJR on a calendar is "listed" for
  its day. Measured on three House calendars of the 89th (May 6, 9 and 14, 2025; read 2026-12-02, 3 requests): 204 bills,
  read a second or third time, passed, failed or postponed in the House that day 29.9%, within 2 days 54.4% (the House's
  daily calendars list many bills that wait). The calendar format was read on those three; the RSS feeds' items were
  empty ("No calendars are available.") on 2026-12-02, so how they link calendars, and the Senate's calendar format, are
  unverified: check in January 2027 (`python3 states/tx/calendars.py <calendar.htm>` prints what a calendar says).
- **Committee minutes (2026-12-02): the owner's decision, asked directly ("May the site also read the committee minutes
  there [capitol.texas.gov/tlodocs/] slowly, identified as statebilltracker.org?"): "Yes, minutes too."** This extends the
  floor-calendar decision above to both houses' committee minutes (the committees' record votes by name, for committee
  votes by member: notes/committee-votes-survey.md). Terms: only committee minutes (listed by /Committees/
  MeetingsByCmte.aspx, an allowed path; files at /tlodocs/<code>/minutes/html/C<cmte><YYYYMMDD><n>.HTM), at Texas's
  existing pace or slower (4 seconds apart or more), each document read once, identified as statebilltracker.org; only
  votes on a bill's own question. capitol.texas.gov refuses TLS connections from the owner's computer (curl: "unexpected
  eof while reading", as www.cga.ct.gov does), so the reader was written against files fetched by branch runs of
  download.yml (its `artifact` input keeps the files read; a branch run never prunes main's caches).
  **Built (2026-12-02): `states/tx/minutes.py`** (run by fetch.py, 6 minutes a session a run, the current and last
  session; convert.py's committee-vote loop). Layout read on GitHub's copies:
  - /Committees/Committees.aspx?Chamber=H lists the committees ("CmteCode=C010"; 54 House, 26 Senate in 2025);
    /Committees/MeetingsByCmte.aspx?Leg=89&Chamber=H&CmteCode=C010 is a table (Date and Time | Hearing Notice | Minutes |
    Witness List | Handouts | Comments) linking /tlodocs/89R/minutes/html/C0102025032015001.HTM (committee, YYYYMMDD,
    hhmm, a sequence digit); a canceled meeting has no minutes link. Both pages take about 10-12 seconds each.
  - **House minutes** name every record vote: "The chair moved that SB 568, as substituted, be reported favorably to the
    full house with the recommendation that it do pass and be printed .... The motion prevailed by the following record
    vote: Ayes: Representatives Buckley; Bernal; ...; Schoolcraft (10). Nays: None (0). Present, Not Voting: None (0).
    Absent: Representatives Allen; Cunningham; Dutton; Leach; Talarico (5)." Names are semicolon-separated ("Johnson,
    Ann", "Morales, Christina"; "Leo Wilson").
  - **Senate minutes** give only tallies ("The motion carried with a record vote of 8 ayes, 2 nays, 0 present not
    voting, and 1 absent."; read on 8 files of May 2025), which the bill histories already have, so only the House's
    minutes are read (`HOUSES`). Calendars (C050) and Local & Consent Calendars (C380) vote on placing bills, never on
    reporting them: skipped (`SKIP`). Interim hearings and July's special-session meetings are left out (January-June
    of the session's year only).
  Only a motion that a bill (HB, SB, HJR, SJR, "CSHB 12") "be reported" counts; motions on amendments, reconsideration,
  calendars, subpoenas, adjournment and concurrent resolutions (HCR, SCR) don't. A vote is kept only when every group's
  names number its count. convert.py puts the nays ("N"), present not voting ("B") and absent ("A") on the history's
  committee vote whose committee and ayes-nays match (ayes stay unlisted, as everywhere), ahead of HRO's floor-report
  names; a motion to report that **failed** by record vote is added as its own vote with vote[7] "F" (the history keeps no
  tally for it); one that carried but matches no history tally is only counted (`MINUTES_STATS`). Names go to seats as
  the HRO's do (current session only; earlier sessions' stay "H?Name").
  Measured 2026-12-02 on GitHub's copy after four branch runs (167 House minutes of May 2023 and 2025 read, the newest
  first): 586 votes to report a bill (55 other record votes left out; one whose names didn't number its count dropped);
  2025: 334 of the history's House committee votes named from the minutes, 22 failed motions added ("F"), 11 that carried
  but match no tally; 2023: 205, 2, 11. Split House committee votes naming anyone: 2025 78 of 850 (HRO only) to 209 of 872,
  2023 51 of 614 to 99 of 616, with about a sixth of the minutes read. Every 2025 name is tied to a seat but Schatzline's
  (no longer a member). Ten votes checked by hand against the minutes' text and the bill history's committee tally: SB 1717,
  SB 2620, SB 276, SB 29 (9-3), SB 186, SB 2588 of 2023; SB 568, SB 2443, SB 2515 of 2025, and SB 2183 of 2025, which failed
  5-6 in Intergovernmental Affairs on May 14 (kept as "F") and was later reported 6-5 (the history's tally): all right,
  SB 568's five absent members tied to the right seats. Coverage before (HRO only): 2025 House 338 of 2,710 committee votes
  named, 2023 298 of 2,828; Senate 0 (and stays 0). `python3 test/data_check.py tx`: 0 FAIL, first-committee pass rates
  unchanged (35-41%). The first full
  copy is 595 House minutes of 2025 (January-June, all 54 committees listed) and about 400 of 2023 (196 from the first 26
  committees' lists), at roughly 25 a session a run: about two days of quick-lane runs. After that, each House
  committee's meeting list once a day while the session meets (54 pages, about 10 minutes a day) and each new minutes
  file once.
  `python3 states/tx/minutes.py --show <file.htm.gz>` prints a file's text and the votes read from it.
  votes on a bill's own question. **Not built yet (2026-12-02):** capitol.texas.gov refuses TLS connections from the
  owner's computer (curl: "unexpected eof while reading", as www.cga.ct.gov does), so neither the meeting lists' nor the
  minutes' format could be read here; the reader has to be written against files fetched from GitHub's runners (a
  `copy-data`-style run, or a one-off download job, on a pushed branch).

## Amendments shown as going to the voters (2026-12-02 audit)

- HJR 99 of 2021 (Proposition 2) and SJR 3 of 2025 (Proposition 14) were approved but challenged in court (a suit over the
  2021 ballot language; an election contest that holds 2025's certification): their entries carry "challenge", shown as
  "Approved by voters (November 2025); certification challenged in court". Both sources are news or filings, not the canvass:
  replace them when the canvass or a docket is read.
- **The money step (2026-12-02, the owner's order for the January-March sessions; states/tx/money.py, tracker.html's
  moneyAhead() and fundStep()):** what the records show: bills sent to House Appropriations or Senate Finance (the
  committee's name says the house), measured on the finished sessions: House 2021 67 sent, 11 laws; 2023 57, 8; 2025 65, 7;
  Senate 175, 63; 188, 53; 198, 54; of those laws, 25 of 26 (House) and 154 of 170 (Senate) passed in May. The line, for a
  bill in one of them: "Of bills sent to the Senate Finance Committee in 2021–25, 3 in 10 became law, most in May, the
  session's last month." The budget's calendar from the General Appropriations Act's history (money.py's budget(): each
  house's passage, the conference report adopted by both: 2021 Apr 6 / Apr 22 / May 27; 2023 Apr 17 (S) / Apr 6 (H) / May
  27; 2025 Mar 25 / Apr 11 / May 31); funding asks (`STATE.fundCal`, odd years only): your legislators before the session
  (the budget bills are the Legislative Budget Board's, filed in its first weeks: HB 1 and SB 1, January 22, 2025), then
  your legislators and each money committee's chair, then the conference. Not done: the LBB's fiscal notes (Senate Rule
  7.09(b): one before a committee's final vote) and the General Appropriations Act's Article IX contingency riders ("due to
  enactment of SB 14", Sec. 18.36 of the 2025 act), which would say which bills have a cost and which the budget funds:
  ftp.legis.state.tx.us and capitol.texas.gov don't answer the owner's computer (the download workflow's runs reach the
  FTP), and house.texas.gov's robots.txt bars Claude's crawlers. notes/todo.md.

- **Fiscal notes (2026-12-03, a mock behind ?fiscal=b):** states/tx/fiscal.py links each bill's newest LBB fiscal note
  (billtext/docTypes/fiscalNote in the history XML, capitol.texas.gov's HTML copy) and, from the note's text read on GitHub
  (fetch.py runs `fiscal.main()` 6 minutes a session; data/tx/<code>/fiscalnotes.json), its headline: the "Estimated
  Two-year Net Impact to General Revenue Related Funds" line or "No (significant) fiscal implication to the State".
  notes/fiscal-notes-survey.md.

- **Hearing video (2026-12-03; states/tx/videos.py, run by fetch.py; convert.py's `videos()`):** the House's video list
  (house.texas.gov/api/GetVideoEvents/<89>/R/published/committee and .../floor: each recorded meeting's day, time,
  committee name and house.texas.gov/videos/<id>) and the Senate's archive by month (senate.texas.gov/av-archive.php?
  sess=89&yr=2025&mo=04, January to June: day, title "Senate Committee on Education K-16 (Part II)", videoplayer.php?vid=<n>),
  8 requests a session, once a day while it can meet and once after (videos.json, "_whole"). robots.txt: house.texas.gov
  allows every agent but AI crawlers (ClaudeBot, GPTBot ...: not our fetcher, "statebilltracker.org"); senate.texas.gov
  bars only /_assets and a few pages. The history has no meeting ids or times, so a bill's "Considered in public hearing"
  day (215 House, 260 Senate) is tied to the committee it was referred to in that house (or a House subcommittee, "s/c on
  Workforce", as "S/C on Workforce") only when that committee has exactly one recording that day: 2025's 3,365 House and
  3,115 Senate hearing days gave 1,773 and 1,810 single matches; 1,489 and 1,257 days had two (a House committee meeting
  at 8:00 and again on adjournment; a Senate broadcast in parts) and are left out, as are formal meetings (often at the
  desk, unrecorded). Floor: a day the house acted on the bill on its floor (codes 500-699: readings, amendments, votes)
  with one recording that day (the House's "89th Legislative Session" days; the Senate's "Senate Session" when not in
  parts). 2025: 8,675 for 2,957 bills; 2023: 8,078; 2021: 7,222. Could do better: House committee minutes
  (minutes.py's files are named by the meeting's time, C<cmte><YYYYMMDD><hhmm>) would tell a committee's two meetings
  apart.

- **house.texas.gov's video list (the owner's decision, 2026-12-03):** its robots.txt allows all agents except named AI
  crawlers (ClaudeBot, GPTBot ...). The owner: "I think it's fine to keep reading Texas - StateBillTracker can operate
  independently from you, so it's not the same as someone prompting Claude to get data on the fly." states/tx/videos.py
  reads it as statebilltracker.org, about 8 requests a session. This decision covers house.texas.gov's video list only.

- **What changed since it was introduced (2026-12-03; states/tx/version_diffs.py, version_diff.py, states/version_common.py;
  notes/version-diffs.md section 7):** each bill's versions (billtext/docTypes/bill in the history XML: I, H the House
  committee's report, E engrossed, S the Senate committee's report, F enrolled) read once from the FTP site, four at a time,
  8 minutes a run (the session before: 4), laws first; each version compared word by word with the one before (Texas
  marks only new law, underlined, and struck current law, not what a version changed); a version with the same text (an
  unamended committee report) isn't an amendment. A version's day: the history's "Reported favorably ..." in that house,
  "Reported engrossed", "Reported enrolled". The House committee's bill analysis of a committee substitute (read once the
  substitute is known to differ) has "COMPARISON OF INTRODUCED AND SUBSTITUTE" (for a Senate bill "... SENATE ENGROSSED
  AND SUBSTITUTE"): its words lead, without the standard "While C.S.H.B. 45 may differ ... in minor or nonsubstantive
  ways" sentence. Senate Research Center analyses have no comparison; floor amendments have no account. Measured on the
  Oct 31 copy of 89R: 2,981 bills with more than one version (10,849 files, 2,672 House committee analyses); in 31 bills
  read by hand, 21 had a version that differed and 12 of those an analysis's comparison. Enrolled texts end at "I
  (hereby) certify that"; "Sec. 11.145. HEADING." inside the text becomes "§ 11.145. Heading." so a change is placed in
  its code section. Effective dates: "right away with a two-thirds vote in each house, else on September 1, 2025"; "if
  the voters approve the constitutional amendment it depends on".

## Special sessions (2026-12-10, the owner; docs/features.md, "Special sessions")

- The FTP site has a folder each, the Legislature's number then the special session's: 881-884 (the 88th's four, 2023) and
  891-892 (the 89th's two, 2025), listed by one request a run. (2021's 871-873 are before the window.) fetch.py's
  `specials()` reads each into data/tx/<891>/: histories, both journals (their files are "89C2DAY03FINAL.HTM" in the
  House's and "89S2SJ08-27-F.HTM" in the Senate's, in /892/), the House Research Organization's reports, chapters,
  analyses and bill texts; until 60 days after its last step ("finished" in the folder). Nothing in it marks Texas
  incomplete. Minutes, fiscal notes, amendments' diffs, videos and veto proclamations aren't read for one.
- `P.code_of()` takes a special session (states/special.py), so every helper finds its folder. convert.py's `specials()`
  and `load_session()`: shown as "HBXA1"; not paired with companions, no links to earlier sessions. texts.py merges
  their "What it does" into texts_<session>.json. `govDeadline()` gives no date for one.
- The histories of 883 stop on November 3, 2023, with SB 4 and SB 7 sent to the governor; the Legislative Reference
  Library has both as laws (88th 3rd C.S., ch. 2 and 1), so a bill sent and not vetoed with a chapter there is a law.
- Counts (2026-12-10): 2023's 881 66 bills, no law; 882 94, 2 laws and an amendment to the voters (HJR 2); 883 287, 2; 884
  161, 2. 2025's 891 408, no law; 892 408, 20 laws, 1 veto (SB 18).

The Legislative Reference Library's pages (chapters.py): its robots.txt bars Claude/Anthropic's own bots by name, not our
downloader's. The owner said on 2026-12-10 to keep the downloader reading them; don't read them by hand from Claude.
