# Alaska

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Alaska (built 2026-11-08):** `python3 states/ak/fetch.py` reads the
  Legislature's BASIS public service (see its docstring) into data/ak/<first year>/, a two-year Legislature a page (the 34th
  is 2025-26; `YEARS = 2`); `states/ak/contacts.py` builds the contacts from its members and committees files (no web pages).
  Special sessions belong to the Legislature: their bills (HB 1001 on) are shown with the rest, and regular bills can pass
  in them ("Chapter 1, FSSLA 2025"). **Since 2026-12-10** the special bills are labeled and out of the statistics: HB 3002
  is the third special session's (`SPECIAL` in convert.py), shown as "HBXC3002" (docs/features.md, "Special sessions"). 2023-24's
  one special session (May 18, 2023) had no bills of its own; 2025-26's four (August 2025, and three from May 21 to August
  25, 2026) have 12 bills in the first three (5 House and Senate pairs are the same bill; none passed a house), none in
  the fourth. `states/ak/convert.py` reads the action codes: 001 first reading with 091 the
  committees in order; 002 "L&C RPT ..." a committee's report (approved), followed by 063 each member's recommendation (DP
  do pass, NR, AM amend, DNP), shown as one line; a report moves the bill to the next committee in its list (usually with no
  "REFERRED TO" line; the record's Referrals keep the final list) and after the last to the Rules Committee (stage 0, "Rules",
  until 080 "RULES TO CALENDAR"); 020/024 the passage; 128, and 125 when it names a passage or concurrence, undoes the house's
  last vote; 083 sent back with the other house's changes, then 026 concur (027 refused: not passed both houses, HB 120 of
  2023-24), or a conference report both houses adopt (032/058; 074 failed); 090 "RETURN TO (S), TRANSMIT TO GOVERNOR NEXT" the
  second house passed it unchanged; 033 transmitted; 034/036/129 a chapter; 038 vetoed; 040/039 override in joint session.
  The governor's lines are entered in the journal weeks later: their own wording dates them (`text_date()`). Some histories
  stop before the governor (12 laws of 2024): the status text ("CHAPTER 38 SLA 24") decides laws and vetoes too, and the
  record's Vetoed flag stays set after an override. Floor roll calls member by member, on the bill's own questions
  (`floor_question()`: passage, concurrence, conference report, override; not amendments or effective-date clauses);
  committees have no roll calls. Seats: Senate districts are letters A-T, numbered 1-20 in seat ids ("S:1" is District A,
  `P.senate_number()`) and named by data/ak/district_names.json; tracker.html's `DNUM()` shows a one-letter name as
  "District A". House "H:1".."H:40"; each Senate district is two House districts. Members' code ("FIE") ties votes to seats;
  members who left are "H?Tilton"; a member who changed name has two active records (Robyn Niayuq Burke, now Frier: the
  "Name Changed" record is left out of contacts, its code kept for votes). Party "N" (nonpartisan or undeclared) is shown
  as "Independent". Bipartisan coalitions run both houses (legislatures.json `note`; seat counts show Republican majorities,
  so balance.py's "unified" and the front page's dots would mislead: fix before adding Alaska there). Titles (2026-11-26,
  the owner: the short titles read "US president elect. popular vote compact") are the official long title made readable
  (`shown_title()`: no "An Act relating to", leading article or effective-date clause; cut to its first clause when over 150
  characters and that clause has three in four of the short title's words), else the short title sentence-cased with
  abbreviations spelled out (`titled()`): a long title that lacks most of the short title's words misses the point (HB 215 of
  2023, "Abortion; right to privacy", is "relating to the definition of privacy in the Constitution"), as do amendments'
  ("relating to marriage" for "repeal marriage section"). In 2023-26 about 900 of 1,391 bills show the long title (about 70 of
  them its first clause). The summary is the official title when the title isn't all of it, else empty; the short title is
  kept as `aka` (issue matching reads it; topics and narrow_kind() still read the short title). Light sessions get the same
  through `light_record()`. No "What it does"
  (decided 2026-11-08; since 2026-11-22 a lead quoted from the bill's text, below): the only plain account is the sponsor statement (PDF), an advocate's case for the bill as introduced
  (HB 57 of 2025's is about phones in classrooms; the law became the education funding bill), with letterheads and staff
  contacts, and on about half the bills. Constitutional amendments (HJR/SJR "Proposing amendments to the Constitution"):
  two-thirds of each house's members, then the voters (`amendmentOnce`); none passed both houses in 2023-26. Governor 15
  days, Sundays excepted, in session, 20 after adjournment, counted from transmittal (often months after passage, so
  `passedBothBy` is the year's end, as New York's); overrides take two-thirds of the 60 legislators in joint session, or
  three-fourths for appropriations (legislatures.json "2/3", per house; the note says it). Sessions: the third Tuesday of
  January, 121 days (`STATE.dated` holds each year's last day: add each year's). Totals, matching the chapter numbering
  (1-N, none missing) and the news: 2023 26 chapters SLA 23 and 2 FSSLA 23, 3 vetoes; 2024 61 chapters, 9 vetoes; 2025 25
  chapters and 1 FSSLA 25, 9 vetoes (HB 57 and SB 183 overridden); 2026 61 chapters, 23 vetoes (HB 195 and HB 314
  overridden): 32 in the 34th Legislature, a record (31 reported by August 27, then HB 10 on August 31). Places (`towns.py`,
  run once): cities, Census-designated places, boroughs and census areas; a district counts for a place when it's 0.5% of
  the place's land or the place holds most of the district (Anchorage's urban districts). Leaders from the members file's
  comments; the 35th Legislature (January 2027) chooses new ones, and a new governor takes office December 7, 2026 (add to
  `GOVERNORS` and legislatures.json). The governor's phone and contact page haven't been checked by the owner.
- A Legislature of this year or later is shown from its first bill (`sessions()` in convert.py, 2026-11-22; older ones
  need more than 100): the 35th's prefiled bills (BASIS answers "Invalid Session Number" for session=35 on 2026-11-22;
  the first prefile release is the second Friday of January) appear when fetch.py starts reading it on January 1.
- **Committee reports' signatures (2026-11-22, approved by the owner):** the 063 lines after each 002 report ("DP: CARRICK,
  SADDLER", "NR: NELSON", "AM: ...", "DNP: ...", lists carried onto the next line joined) are also kept as a vote of kind
  "R" (`[house, "R", committee, day, do pass + amend, do not pass, [[signer, wording], ...]]`), shown in History beside the
  votes as "House Finance Committee report · do pass: Foster, Stapp; no recommendation: Galvin" with an ⓘ (tracker.html's
  `reportLine()`). They aren't votes: the vote filter, legislators' floor-vote numbers and absences, "lastComm" and the
  data checks' vote checks all leave them out. Signers are matched by last name within the committee's house (`signer()`:
  "H:12|Carrick"; "S|Hughes" for a member who left; "H?Name" for no member); two members with one last name are written
  with an initial ("C.JOHNSON", "D.NELSON"), matched by first initial. data_check.py counts unmatched signers (FAIL over
  1%): 0 of 4,142 in 2023-24 and 0 of 4,223 in 2025-26.
- **"What it does" from the bill's text (2026-11-22):** `states/ak/billtext.py` reads each bill's text as introduced
  from BASIS's full-text page (/basis/Bill/Text/34?Hsid=HB0057A; robots.txt allows /basis/ and bars /PDF/, the same texts
  as PDFs, not read), five seconds apart, ten minutes a run (fetch.py, last; the current Legislature first, the bills acted
  on latest first). The page is a line-numbered <pre> with CR line ends: "* Section 1." / "* Sec. 2." begin sections, "is
  amended by adding a new section/subsection to read:" is new law (its "Sec. 14.33.300. Catchline." is dropped), new wording
  in an amended section is bold-underlined and deleted wording [IN CAPITALS IN BRACKETS]. `states/billtext_lead.py` quotes
  the opening sentence of each new section (or the sentences an amendment adds; a lead that would only be "Amends AS 14.17.500." is left out since 2026-11-30,
  as are the retroactivity clause, "If this Act takes effect after June 30, 2023, this Act is retroactive to June 30,
  2023." (HB 62 of 2023's whole lead), and "may adopt regulations necessary to implement the changes made by this Act"); sections kept
  in data/ak/<first year>/leads.json, leads written to texts_<first year>.json. Hand check of 25 bills of 2025-26: 16
  informative, 3 partly (a Medicaid state-plan clause rather than the change), 6 only "Amends AS ...". **Measured 2026-12-03 (the coverage
  chart's 77%):** 153 of 2023-24's 610 bills and 143 of 2025-26's 632 have no lead on the published site (HB 101, HB 308,
  SB 50, HB 155 of 2025: bills changing wording inside existing sections, whose lead would be only "Amends AS ...", as 6 of
  the 25 checked; akleg.gov answers 403 to the owner's computer, so the texts weren't read again here). Two ways to cover
  them, both the owner's call: quote each changed sentence as it would read (the BASIS text marks added wording and
  [DELETED WORDING] exactly, so the sentence is certain, but it reads as if all of it were new), or the agencies' fiscal
  notes, whose "Analysis" describes the bill (official and nonpartisan, on most bills sent to a committee; PDFs under
  /PDF/, allowed since 2026-12-02; to measure from GitHub, as akleg.gov refuses this computer).
- **"What it does" from the agencies' fiscal notes (2026-12-03, the owner's decision on the gap above: "fiscal notes"):**
  `states/ak/analysis.py` gives the bills with no lead the "Analysis" section of their fiscal notes (BASIS's FiscalNotes;
  agency codes in the PDF's name, -DPS-N.PDF; the Legislature's and committees' own notes, LEG, FIN, CCS, have none and are
  skipped): the newest note first, the next when one only discusses the cost, up to four a bill; the account starts at the
  first sentence naming the bill ("This bill", "HB 170", "The legislation") and drops sentences about cost, staff, budgets,
  the agency's own work and the note; cut at a sentence near 600 characters; labelled "From the Department of Public
  Safety's fiscal note analysis." Read only on GitHub (fetch.py, 15 minutes a run after the bill texts, three seconds
  apart, each note once into data/<year>/analyses.json); billtext.py's `write_texts()` fills texts_<year>.json with them
  where a bill's text gave no lead. Branch test run 2026-12-03 on the cached data: 2025-26, 159 of 707 bills read had no
  lead, 102 notes read, 94 got an analysis (7 had none usable, 58 have no agency note: resolutions, bills never heard);
  2023-24, 168 without a lead, 110 notes, 101 (99 after the rules were tightened; the next notes are read for those two).
  Hand check of 20: 16 say what the bill does plainly (HB 242 of 2025, sexual assault by health care workers; HB 179,
  public notices online instead of newspapers), 3 cover only the part one agency handles (SB 140 of 2023, transportation
  and correspondence funding of a larger education bill; SB 180 of 2025, the LNG import exemption but not Susitna), 1 only
  the agency's work (HB 314 of 2023, licensing fees: "does not change the body of investigative work ... only how that
  work is funded"; that sentence is now dropped). Twin bills share their notes' wording (SB 1 / HB 48 of 2025).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house sent it back with its changes (code 083) and the first hasn't concurred (026) nor both adopted a conference report; `conf` from 027-032, 058, 074 after it. 3 in 2023-24 (1 in conference), 4 in 2025-26 (2: HB 381, the House rejecting the report 19-19). Checked: HB 214 and HB 381 of 2025, HB 120 of 2023.
- **Veto messages (2026-12-02):** `states/ak/vetoes.py` (called at the end of fetch.py): for each veto (action 038, or the
  status) and line-item veto (035), the Legislature's copy of the governor's letter, www.akleg.gov/PDF/<legislature>/Vetoes/
  <HB23>.pdf (robots.txt on 2026-12-02: "Allow: /" for all but named AI crawlers; it once barred /PDF/), else the journal
  pages the action names (/basis/Journal/Pages/...; never needed so far). Each read once (own text, else OCR: most are
  scans; tesseract installed in the job) into data/ak/vetoes/<first year>/<HB23>.json. akleg.gov answers 403 to this
  computer (Cloudflare); GitHub's runners read every file. Kept: the reasons, without the opening formula ("Under the
  authority vested in me by Article II, Section 15 ... I have vetoed the following bill:"), the bill's number and title and
  the closing "Accordingly, I have vetoed this bill." Read 2026-12-02: all 44 whole vetoes (12 of 2023-24, 32 of 2025-26,
  the overridden HB 57, HB 195, HB 314 included). Line-item vetoes: only the capital budgets' cover letters say anything
  (SB 187 of 2024, SB 57 of 2025, one or two sentences); the operating and mental health budgets' files (HB 39, 41, 268, 270,
  53, 55, 263, 265, SB 214) are the enrolled bill with the items struck, no reasons, and show nothing.
- **Identical House and Senate bills as one record (2026-12-02):** many bills are filed in both houses: the governor's,
  by request, through each house's Rules Committee (HB 49 / SB 48 of 2023, the carbon offset program), and members'
  companions; BASIS names no companion. `twins()` in convert.py: states/twins.py's `same_words()` on the whole text as
  introduced: billtext.py now keeps beside each bill's sections `full`, a hash (`full_hash()`, twins.py's `page_hash()`)
  of the BASIS text page from the title ('"An Act ...') on, without the line numbers, and with bill numbers ("HB0053a",
  "HB 53") counted as one word and the drafting code ("34-GH1052\A") dropped, since a twin's running heads differ. Once a
  Legislature's texts are all read, billtext.py reads its possible twins again for the hash (bills whose title as
  introduced exactly one bill of the other house shares: 274 of the 33rd, 294 of the 34th), five seconds apart in its 10
  minutes a run (about three runs). A pair: the same hash, the only two, introduced within 60 days, the full titles the
  same now or neither changed (a committee or sponsor substitute, a floor amendment: the bill's name, "CSHB 61(JUD) AM",
  says so), never two that both passed both houses when either was changed; no appropriation bills (the governor files
  the operating, capital and supplemental budgets in both houses, HB 53 / SB 56 of 2025, and each becomes its house's own);
  then `choose()`.
  - akleg.gov answers 403 to this computer, so the hashes come only from GitHub's runs: no pairs join until then (`STATS`'
    "hashed"). Measured 2026-12-02 with the cached sections (billtext_lead's compact copy of each bill's sections, plus its
    introduced title) standing in for the hash: 81 pairs of 2023-24 and 89 of 2025-26 (14 and 12 same-title pairs filed
    more than 60 days apart, 23 and 26 refused); the full texts can only split some of these, so expect up to that many.
    A random 50 read (titles, sponsors, sections): all the same proposal, mostly the governor's bills (HB 293 / SB 208 of
    2023, vehicle registration; HB 3001 / SB 3001 of 2025, oil and gas property tax) and members' companions (HB 23 / SB
    30 of 2023, Filipino American History Month, a law; HB 149 / SB 130 of 2023, the nurse licensure compact); in every
    pair one bill never left committee. data_check ak with them: 0 problems.
- **Floor calendars (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** BASIS's action lines (journal-dated, already downloaded) name the calendar a bill is set on, 1-4 days ahead:
  "ADVANCED TO THIRD READING 4/20 CALENDAR" (House) / "... 5/15 CAL" (Senate), a vote set for that day; "HELD TO 4/22
  CALENDAR", "HELD IN SECOND/THIRD READING TO ... CAL" and "NOT TAKEN UP 4/20 - ON 4/22 CALENDAR" put it off to a day it may
  come up ("listed"). The year is the journal line's. "RULES TO CALENDAR 4/20/2025" is dated the day itself and isn't read.
  Measured on every line, a vote (passed, failed, third reading, reconsideration) in that house that day (within 2 days):
  2025-26 advanced House 85.9% (96.2%), Senate 91.5% (93.2%); held/not taken up 61-75% (78-100%); 2023-24 advanced House
  82.3% (83.5%), Senate 83.5% (94.8%), held House 41.5% (54.9%). Replayed with FLOOR_TODAY=2026-05-15: 10 bills. How soon
  BASIS shows a journal's lines is unverified (check in January 2027).

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** AllMeetings' HasVideo with the meeting's BASIS page (Url), for meetings that took the bill up. Unverified: akleg.gov challenges our requests, so the owner should click one once live (notes/todo.md); rooms from Location.

**"Heard and held" is a step (2026-12-07, the owner found it on SB 124 of 2025).** convert.py keeps each committee's
"Heard & Held" (code T, the committee's own line, dated the hearing) as "Heard and held in the Labor and Commerce
Committee", but profile.js's `routine` lists it (so a hearing isn't "New" in the Watchlist), and the latest step
(billfacts.js's `realStep()`) skipped routine lines: SB 124 / HB 131, heard on Mar 27, 2026, read "Referred to the Labor
and Commerce Committee · Mar 10, 2025", and History, built from key dates and votes, not the action lines, said "1 step,
last Mar 10, 2025" with the hearing's Video on an uncounted line below. 211 bills of 2023-24 and 227 of 2025-26 showed a
latest step older than their last hearing. Now `realStep()` counts a hearing that took place (billfacts.js's `HEARD`)
even when it's routine (main's "Hearings are news" of the same day also took it out of `routine`, so it is "New" too),
and History shows it as a line of its own (its video on it), counted in the fold's "N steps, last ...". The status words ("Died in the Labor and Commerce Committee", "It never got out
of committee") are unchanged.

**Fiscal notes (2026-12-03).** `states/ak/fiscal.py` links each bill with notes to its BASIS page's Fiscal Notes tab
(`https://www.akleg.gov/basis/Bill/Detail/34?Root=HB%20133#tab2_4`, the anchor read from a bill page on GitHub), "State
agencies · Fiscal notes ›": 2023-24 402 of 684 bills, 2025-26 420 of 707. The records fetch.py keeps list every note
(FiscalNotes: Preparer, PublishedDate, FiscalImpact "N"/"Y", Url ending in the same flag, ...-ADM-N.PDF), one per
agency or budget component for each version. Headline "No cost to the state" only when every note the bill has had is
"N" (which notes are the current version's can't be told from the list, so an older "Y" note also means the link alone:
162 bills of 2023-24 and 194 of 2025-26 have only "N" notes) AND each of those notes' Analysis section has been read and
doesn't call the cost uncertain (`UNSURE`: indeterminate, unknown, cannot be estimated, could, up to $, at least $,
partial: HB 324 of 2025's CED note is "N" but says "The fiscal impact of this legislation is indeterminate"). The
analyses are those states/ak/analysis.py keeps (data/ak/<year>/analyses.json, same reader, same file, each note read once
for both): fetch.py's `fiscal.main()` reads the all-"N" bills' notes not yet read, 5 minutes a run, 3 s apart, on GitHub
only (akleg.gov answers 403 to the owner's computer; robots.txt allows /PDF/ and /basis/). Hand-check: a probe run on
GitHub read 54 notes (22 all-"N" bills, every note): all 52 "N" notes had every total 0.0 or were OMB's "Statement of
Zero Fiscal Impact"; 18 bills got the headline, each note's analysis saying zero ("submits a zero fiscal note", "does not
anticipate a fiscal impact"), 4 were dropped by `UNSURE` (HB 324 rightly; SB 9's DPS note "future costs could arise").
A branch run of the download (91 notes of 2025 read): 82 headlines of the 91 bills fully read, 12 more read by hand, all
zero notes. 30 of 30 right. The headlines fill in over the first runs (about 280 notes of 2025-26 and 330 of 2023-24).

**The law's date (2026-12-06).** A law over a veto is dated by the override (code 040, "GOVERNOR VETO OVERRIDDEN"), not "ASSIGNED CHAPTER" (129) weeks later (HB 314 of 2025-26: Jun 19, not Aug 18); since 2026-12-06 (4 laws of 2025-26).
- **Failed votes with more yeas than nays (2026-12-06).** A floor vote whose history line says it failed ("Failed to pass the
  House, 22-18": HJR 7 of 2024, short of two-thirds) carries vote[7] "F" ("House floor (failed): 22–18").
