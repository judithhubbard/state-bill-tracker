# Montana

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Montana (built 2026-11-09):** `python3 states/mt/fetch.py` reads the Legislature's API (api.legmt.gov, the one the
  Bill Explorer uses; Crawl-delay 10; see its docstring) into data/mt/<year>/; `python3 states/mt/contacts.py` (every
  session; add it to states.json's run after fetch.py) builds the contacts. A page per two-year Legislature named by its
  session's year (`YEARS = 2`, label "2025"): the Legislature meets in regular session only in odd years, from the first
  Monday of January (January 2 when that's New Year's Day), 90 legislative days; `STATE.dated` holds each session's last
  day (add each new one). Special sessions and joint resolutions (HJ/SJ: studies, letters) are left out. Two formats:
  2025 on from the current system (status names "(H) 3rd Reading" with a result enum, member-by-member floor votes,
  committee "executive actions" member by member, co-sponsors), 2023 from the archive (plain-English actions newest
  first, "(S) 3rd Reading Concurred", tallies only, sponsors by law-entity id); `states/mt/convert.py` reads both into one
  list of steps (`steps_current()`, `steps_archive()`). Committees hear every bill and vote "do pass" ("be concurred in"
  in the second house) or table it (`heldAction` "Tabled in committee": most bills that die); "Take from Committee; Place
  on 2nd Reading" is a blast motion; second reading is the floor's real vote (amend, pass, "indefinitely postponed"),
  third reading the passage; "Missed Deadline for General Bill Transmittal" (and revenue, appropriation, referendum)
  ends a bill (`STATE.endedNote()` words floor defeats and missed deadlines). Passed both houses: "Returned to House"
  (unamended), the first house concurring on third reading, a conference report adopted on third reading by both, or
  enrollment; "Returned with Governor's Amendments" (amendatory veto) takes it back from the governor until it's
  transmitted again. Two traps in the current system's results: a committee report's result is often
  "BILL_NOT_CONCURRED_AS_AMENDED" after the committee voted "be concurred in as amended" (reports are only of approved
  bills: ignored), and some failed floor votes are marked passed ("BILL_CONCURRED" on HB 93 of 2025's 24-26 third
  reading; ties 25-25 and 50-50): with a roll call, a motion for the bill carries only with more ayes than noes, and a
  "Do Not Concur" motion decides by its own tally (`decide()` in `record()`); "Do Not ..." roll calls aren't listed as
  members' votes. A few committee records have no members' votes (dropped). The member list keeps one record per member
  overwritten with their latest house and district (13 members in 2025: House members since elected to the Senate show
  as senators, two senators as House members): the house comes from the roll calls and `P.SEAT_FIX` (checked against
  Open States 2026-11-09); members who left (Mercer, Stafman, Bertoglio, Marshall) are "H?Mercer" in votes. Laws are
  decided by the chapter number (`sessionLawChapterNumber`; "Chapter 479", `STATE.lawWord` "Chapter"), which runs 1-N
  with none missing or repeated: 2023 783 laws, 25 vetoes of which 4 overridden by mail poll (HB 29, HB 693, HB 868,
  SB 4), so 21 stand, and HB 5's line-item vetoes; 2025 778 laws, 45 vetoes (the news's count), 2 overridden by mail
  poll (HB 368, HB 643), 43 stand, line-item vetoes on HB 2. Laws without the governor's signature (about 7 a session)
  show only "Transmitted to Governor" and a chapter. Constitutional amendments are bills with the subject CAP, tagged
  "const": two-thirds of all 150 legislators (100 votes, both houses counted together), then the voters at the next
  general election (`amendmentOnce`, `ballotLine()`); "3rd Reading; 2nd Chamber Vote Required" is a house's vote short of
  two-thirds, and one that passed each house without reaching 100 (HB 372 and HB 517 of 2023) dies there; none passed in
  2023 or 2025. Governor (Greg Gianforte, R) 10 days after delivery, in or out of session (Constitution Art. VI, sec. 10,
  as amended: no Sundays rule and no 25-day rule any more); bills reach the governor weeks after the session
  (`passedBothBy` is 60 days after it); vetoes after adjournment are overridden by the Secretary of State's mail poll,
  two-thirds of each house's members (legislatures.json "2/3"). The data has only short titles (the summary is empty);
  "What it does" is the bill's full title (below, 2026-11-22). Titles are the short titles. Topics from the Legislative Services Division's subject codes
  (`SUBJECT_TOPICS`) and title words. Earlier sessions linked by short title (same prime sponsor, or one bill each), or
  the same prime sponsor with 60% of the title's words; never laws or appropriations. Bill links: the Bill Explorer,
  bills.legmt.gov/#/laws/bill/<session id>/<LC number> (2025) and /#/bill/20231/<LC number> (the archive; read from the
  site's own script, not checked in a browser). Contacts: emails from the member list; phones from Open States (about a
  third; the Legislature's own list first since 2026-12-29, below) plus the session message line (406) 444-4800 for all (not checked by the owner); committees with chairs and vice
  chairs. Leaders: Speaker Brandon Ler, Senate President Matt Regier (`LEADERS`); the 70th Legislature organizes in January
  2027. The governor's phone and contact page are from gov.mt.gov/contact (checked by program 2026-11-09, not by the owner).
  Places (`towns.py`, run once): cities, towns, Census-designated places and counties, separate Senate (50) and House
  (100) lists (Senate District n is House Districts 2n-1 and 2n).
- **Veto letters (2026-11-22, read by OCR, the owner's decision):** `veto_letters()` in fetch.py asks, for each bill whose
  record mentions a veto (34 in 2023, 58 in 2025: vetoes, line-item vetoes, amendatory vetoes), the Bill Explorer's
  documents list (docs/v1/documents/getBillOther?legislatureOrdinal=69&sessionOrdinal=20251&billType=HB&billNumber=182;
  2023 is legislatureOrdinal 68, sessionOrdinal 20231), takes the letter (DocumentType "VetoLetter"; 2023's have no type,
  so a file name like "HB0033GovVeto.pdf", never the "VetoPoll"; a re-upload "HB0002GovVeto(1).pdf" after the original)
  and reads it once by OCR (states/letters.py's `scanned()`) into <year>/vetoes/<HB182>.json. Two requests a letter at the
  10-second delay, at most 10 minutes a run; a bill listed with no letter (amendatory vetoes have none) is asked again a
  week later (vetoes/asked.json). The link is docs.legmt.gov's download ticket, the one the Bill Explorer links (the same
  ticket each time it's asked). `veto_message()` in convert.py keeps the letter after "Dear Speaker ... and President
  ...:" up to "Sincerely" (`tidy()` drops margin specks read as marks, "They’ ve", the budget's footnote numbers);
  vetoed bills show it, HB 2 (2025) and HB 5 (2023) as line-item vetoes; laws passed over a veto keep it unshown. Quality
  (HB 182 and HB 2 of 2025, HB 33 of 2023, checked against the page image): typed letters, near word-perfect ("officialsk—"
  for "officials—" in HB 33).
- **Veto polls (2026-12-08, the owner: a failed poll is an override that failed, with its tally):** the bill's record
  says only that the mail poll decided ("Veto Override Failed in Legislature", result VETO_NOT_OVERRIDDEN, no vote); the
  tally is in the Secretary of State's poll, a one-page PDF with a text layer among the same documents (DocumentType
  "PollingResult"; 2023's file names "HB0033VetoPoll.pdf"), each member's FOR or AGAINST and "HOUSE TOTALS 44 44 SENATE
  TOTALS 16 23". `veto_polls()` in fetch.py reads it once for each bill whose history shows a poll decided, into
  <year>/polls/<HB182>.json ({url, house: [for, against], senate: [...]}), two requests at the 10-second delay, at most
  10 minutes a run (a bill listed with no poll, an override voted in session, is asked again a week later). convert.py
  writes "The veto stood: the legislators' poll fell short of two-thirds (House 44-44, Senate 16-23)" (and "The
  legislators overrode the veto by mail poll (House ..., Senate ...)"); without the file, the old lines. The row and
  History read "Override failed: House 44–44, Senate 16–23" (billfacts.js's `overrideWords()`). The old line "fell short
  of two-thirds of each house" was loose: HB 33 of 2023 had 34-12 in the Senate (two-thirds) and 55-30 in the House.
  A line-item veto is polled item by item (2026-12-11): HB 5 of 2023 has 11 files "HB0005-<item>-Section-56-VetoResults.pdf",
  kept as polls/HB5.json `{"items": [{name, url, house, senate}, ...]}`; its line reads "The legislators' poll failed to
  override any of the 11 line-item vetoes (each fell short of two-thirds)" (row: "Override failed on all 11 line-item
  vetoes").
- **What it does (2026-11-22): the bill's full title.** No plain summary exists: the Bill Explorer has the short title,
  and fiscal notes ("Description of Proposed Legislation") are scans, on about half the bills (769 of 1,641 flagged in
  2025), and describe cost. The full title the Legislative Services Division's drafters put at the top of every bill
  lists what the act does: "AN ACT CREATING A SENIOR CITIZEN CENTER GRANT PROGRAM ...; PROVIDING AN APPROPRIATION;
  AMENDING SECTIONS ..., MCA; AND PROVIDING AN EFFECTIVE DATE AND A TERMINATION DATE." (HB 182 of 2025; short title
  "Provide grant funding for senior citizen centers"). `titles()` in fetch.py and states/mt/texts.py read each House and
  Senate bill's text, a PDF with a text layer, from the documents service (robots.txt re-read 2026-11-22: api.legmt.gov
  and docs.legmt.gov "User-agent: * / Crawl-delay: 10", nothing disallowed). Only the enrolled text (as passed) or the
  introduced one: amended versions in between show amendments in place, and struck words stay in the text layer (trap:
  a title read from them could keep words taken out). 2025 on, docs/v1/documents/getBillText?legislatureOrdinal=69&
  sessionOrdinal=20251&billType=HB&billNumber=182 (the latest version's PDF itself, one request) for bills never amended
  and for laws and vetoed bills (enrolled: no 'A BILL FOR AN ACT ENTITLED' wrapper); otherwise, and for 2023
  (getBillText answers 404 there), getBillVersions and the "_x" (enrolled) ticket, else "_1", two requests. Labels "From
  the bill's full title as passed by the Legislature." or "... as introduced." The title goes in
  <year>/titles/<HB182>.json with the bill's version (re-read when versionNumber changes); a bill with no text is asked again a week later (titles/asked.json). Laws first, then the bills with the
  longest histories; 15 minutes a run for every session together (TITLE_MINUTES, about 90 texts at the delay); the first
  copy (1,516 bills of 2025, 1,534 of 2023: about 4,000-5,000 requests) takes about 50 runs. texts_<year>.json is written every
  run: the title in sentence case, each word as the bill's own text writes it after a lower-case word ("Montana",
  "Title 75", "June"; Montana's statutes write agencies and courts in lower case, so the titles do too), without the
  lists of sections amended or repealed, effective and applicability dates (a termination date is kept as "providing a
  termination date") and "providing definitions"; introduced bills' 'A BILL FOR AN ACT ENTITLED: "..."' wrapper and line
  numbers are dropped; a budget's long title is cut at a clause after 1,500 characters; a title that then adds fewer
  than two words to the short title is left out. Checked by
  hand on HB 182 and HB 93 of 2025, SB 44 and HB 2 of 2023. Never holds Montana back (a refusal stops the step; errors
  are logged).
- **Light history's vetoes checked (2026-11-24)** against each bill's official history (api.legmt.gov archive/v1, the
  light reader's own source, re-read 2026-11-24): 2015 53 bills with "Vetoed by Governor" (our stage 6: the same 53; the
  10 "Returned with Governor's Proposed Amendments" are amendatory vetoes, read apart, and 5 line-item vetoes are laws);
  2021 16 bills vetoed (15 stood, SB 227 overridden in session and a law; HB 691's line-item veto a law, chapter 577),
  our 15 at stage 6 the same bills. News counts: 2017 56 and 2019 36 (AP, Montana Free Press) match ours; 2015's "29"
  (Helena Independent Record, AP) was a count at adjournment, before the post-session vetoes; 2021's "14" (NBC Montana,
  2023) is short of the Legislature's own record. No converter change was needed.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** "Returned to House with Amendments" (`second_amended`) with no third-reading concurrence or report adopted by both; `conf` from "(Free) Conference Committee Appointed" and reports. 12 in 2023 (10 in conference), 5 in 2025 (3); checked HB 174, SB 2 of 2025, SB 89 of 2023. (The refusal line now reads "refused to agree to the Senate's amendments".)
- **2023's members' votes from the House and Senate Journals (2026-11-30):** the archive gives 2023's floor votes as
  tallies only. `states/mt/journals.py` reads the Legislature's journals, a PDF a legislative day for each house with a
  text layer (archive.legmt.gov/bills/2023/HJrnl/HJ0057.pdf, .../SJrnl/SJ0057.pdf; no robots.txt there, it answers with
  an HTML page; Montana's pace kept anyway: one request at a time, 10 seconds apart). fetch.py's `journals()` saves each
  one's text (pdftotext -layout) once into 2023/journals/H057.txt, at most JOURNAL_MINUTES (10) a run, for archive
  sessions only; days with no journal (88-90 in 2023) are noted in journals/asked.json. 2023: 87 legislative days, 174
  journals, 180 requests (about 33 minutes; the first GitHub copy takes about four runs).
  Each roll call reads "Yeas: ... Total N / Nays: ... / Voted absentee: Fern, Aye; Nicol, No. / Excused: ... / Absent or
  not voting: ..."; names are last names, with an initial for namesakes ("Smith F", "Regier A"), "Mr. Speaker" and "Mr.
  President" (the archive member list's positions). Members who voted absentee are in the yeas or nays and among the
  excused; a member's "A" is the excused not in either group, plus the absent. Only the bill's own question is kept
  (second reading's "do pass" / "be concurred in", "Thereupon, the Senate reverted to the original motion", third
  reading, concurrence in amendments, conference reports, the governor's amendments), as 2025's: amendments, "do not
  pass", "be not concurred in", indefinite postponement, cloture and procedural motions aren't members' votes here. Names
  are kept only when each group numbers its "Total N" (or, when only the excused or absent are off, every seat is named
  once: HB 224, January 30, "Excused: None. Total 2"). convert.py's `journal_votes()` ties each to the archive's floor
  vote with the same house, day, bill, yeas and nays, and the reading (the journal's SECOND / THIRD READING section;
  SB 436 of 2023's 2nd reading is 28-22 in the archive, 27-23 in the journal, and its 3rd reading 28-22 must not take the
  2nd's place); a vote the archive dates up to a week from an unused roll call with the same tally takes the nearest
  (SB 155: third reading "January 20" in the archive, January 24 in the journal). Members' districts the archive's list
  lacks come from the journals (`districts()`: the first day's roll by district; "vacant due to the resignation of Doug
  Flament" for HD 29, who resigned January 10, 2023); Gayle Lammers, with no house in the list, is matched among the
  members without one.
  Quirks met: page headers and lone page numbers inside a list, names split across lines and pages ("Seekins-" / page
  break / "Crowe", "Smith" / "F"), a stray "Nays: None. Total 0" after the real nays (HB 52, January 12), "Nays: None."
  without its total, "Excused: Stewart Peregoy" without its period, "Voted absentee None." without its colon, an
  absentee line that disagrees with the groups (HB 96: Smith F "No" but among the 97 yeas; HB 334 "Stewart Perego": the
  groups, which number their totals and the archive's tally, are kept), a group longer than its total (HB 61, January
  10: 94 yeas named, "Total 93", the archive 93-3: dropped), "HB 286 – Representative Gunderson moved for cloture" (an en
  dash).
  Result (2026-11-30): of 4,636 floor votes in 2023, about 97% are tied to a journal roll call; split votes naming
  members 3,375 of 3,467 (97%; 0% before), every named vote's ayes plus names adding to the house (100 or 50; 99 in the
  House while a seat was vacant), every name tied to a seat. Left as tallies (about 100): the Senate Journal of April 12
  (day 72) records no second-reading roll calls though the archive lists about 40 that day; about 30 where the archive's
  tally differs from the journal's by a vote or two (HB 213: 66-33 vs. 67-33; SB 56: 45-5 vs. 46-4); about 20 where the
  archive's step is a "be not concurred in" or "do not pass" motion; a few whose groups don't add up. Checked by hand
  against the journal text: HB 2's second reading (March 22, absentees Nicol aye, Fern no), HB 403's third reading,
  SB 30's failed third reading in the House, HB 301's reverted motion and HB 127 in the Senate (all March 22).
- **Floor calendars (2026-12-02; convert.py's `agendas()`).** No new download: the current system's statuses "(H)
  Scheduled for 2nd Reading" / "(S) Scheduled for 3rd Reading" carry the floor session's time as their timeStamp ("13:00"
  for most). The latest per house is a vote set for that day (states/floorcal.py's `named()`), unless a later step in
  that house comes before it. Measured on 2025 (4,091 such statuses): another step in that house on the day named 99.9%.
  Entered ahead: ordering every 2025 status by its id (the order they were entered) and taking the latest day of the
  ordinary statuses entered before each "Scheduled" one, 84% were entered a day or more before their floor day (1 day
  69%, 2-4 days 14%), 10% the same day. A replay (FLOOR_TODAY) takes the day before the floor day as the line's own.
  Only the current system (2025 on); the archive's sessions (2023) aren't upcoming. Check in January 2027 that the
  statuses reach the API ahead of the day and whether a postponement changes them.
- **Identical House and Senate bills: measured, none to pair (2026-12-02).** The record names no companion, and each bill
  is its own drafting request (LC number) with Legislative Services; members don't file one draft in both houses. One House
  and one Senate bill whose short titles are the only two alike: 6 in 2023, 9 in 2025, and Montana's short titles are
  generic ("Generally revise criminal procedure laws": HB 612 and SB 444 of 2025 both became law, chapters 324 and 404;
  HB 155 / SB 75 of 2023, chapters 97 and 749), so these are different bills. Nothing is paired.
- **Committee motions voted again, and tabling (2026-12-06).** A committee's motion to recommend that it amended and voted
  on again that day isn't its vote (HB 174 of 2025: "be concurred in" 8-0, amended, "as amended" 4-4, then tabled; the
  8-0 read "Approved by"): the last one stands, and a carried motion "to_table" is "Tabled by the ... Committee · 8–0"
  (vote[7] "H").
- **Photos and phones from the Legislature's member list (2026-12-29).** Open States' photo addresses
  (www.legmt.gov/wp-content/uploads/.../<n>-400x500.jpg) began answering 404, so photos.py dropped 29 members' photos.
  contacts.py now reads the list the Legislature's member site (legislators.legmt.gov) reads,
  www.legmt.gov/wp-json/legmt/v1/people/legislators: one request a run (robots.txt bars nothing; crawl delay 10 s;
  copy kept in data/mt/legmt_people.json), matched by its "lawsId" (the API's member id) with a last-name check. Every
  current member has a photo there (photo.sizes.lowres, 400×500), and 121 of 150 a phone, so own phones went from 54 to
  139 of 150. Open States' photo and phones are the fallback. The session message line no longer repeats when Open States
  lists (406) 444-4800 as "Capitol".
