# Michigan

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Michigan (started 2026-10-31):** `python3 states/mi/fetch.py` downloads each bill's status XML from the Legislature's
  document server (https://www.legislature.mi.gov/documents/<session>/status/<house|senate>/xml/; no robots.txt; its
  policy allows one request a second), only files the folder listing shows as new or changed (date and size, kept in
  listing.json). Some files start with a byte-order mark. `states/mi/convert.py`: each history line's journal names the
  chamber; House lines are lower case, Senate capitals; "passed; given immediate effect Roll Call #4 Yeas 63 Nays 41" is a
  passage (tallies only: members' votes are in the journals), "PASSED BY HOUSE ..." in the Senate's journal isn't
  (until 2026-11-29 it was read as the Senate's passage, since it starts with "PASSED": 192 House bills of 2023-24 and 472
  of 2025-26 showed "Passed the Senate"; only `PASSAGES`, the converter's own words, count now; every such notice has the
  House's own passage line: 400 in 2023-24, 612 in 2025-26). Laws checked then: Public Acts 1-321 of 2023 (HB 4292, signed
  at year's end, is PA 321), 1-275 of 2024 (the Legislative Service Bureau's 2024 MCL table ends at Act 275) and 1-74 of
  2025 (the press's count), with no number missing or repeated; no official count of bills passed by each house was found;
  "ordered enrolled" means passed both houses; laws are "Public Act 2" (`STATE.lawWord`). Titles are the digest titles
  without the subject; topics from the subject categories (`CATEGORY_TOPICS`). "What it does" is the House and Senate Fiscal Agencies' bill analyses (`states/mi/texts.py`;
  `analyses()` in fetch.py reads the documents/<session>/billanalysis/house/pdf/ and senate/htm/ listings after the
  status files, each document once, never marking Michigan incomplete). A file's number is the bill's or a package's
  highest ("2025-HLA-0002" can be House Concurrent Resolution 2), so the bills and version come from each document's
  heading; the furthest version is used, the House's "SUMMARY:" without "Background" and the Senate's "CONTENT", labelled
  ("From the Senate Fiscal Agency's analysis of this bill and 2 others as passed by the Senate."). Joint resolutions
  have theirs since 2026-11-30 (lettered codes, "000F" or "SJRF"; texts.py). **Checked on GitHub's copy (2026-12-02):**
  the 2025-26 listings name 10 lettered documents (HLA 000A, 000B, 000E twice each, 000T, 000W; SFA 000F and SJRF, the
  same SJR F), all read: HJR A, B, E, T, W and SJR F have their analysis; 2023-24's listings have no lettered code (its
  HJR P has one from a numbered document). Fixed then: the newer House analyses write "FISCAL IMPACT: House Joint
  Resolution B would ..." on the heading's own line, and `house_parts()` kept that section's wrapped lines as the
  summary's ("of State's Bureau of Elections ... See Fiscal Information, below"): it now stops at such a line (34
  statements cleaner: HJR B of 2025, 33 bills of 2023-24). Also: HB 4906 of 2023 (a law) has the digest title "Sales
  tax: exemptions; Test", so its title was "Test"; `titled()` keeps the whole digest when one word is left (the only one). The first copy (about 6,200 documents) takes 4-6 runs. Bill pages are addressed by
  the year introduced ("2026-SB-0968"): a version's `link`. Legislators from the web service
  (https://legislature.mi.gov/litwebservices/litwebservices.asmx: GetLegislatorInformation for emails and phones,
  GetLegislatorInformationBySession for websites); party from the caucus website (housedems/senatedems = Democratic,
  gophouse or "rep..."/"senator..." sites = Republican; Open States for any other). Committees: the House's from www.house.mi.gov
  (each standing committee's page; the site omits its DigiCert intermediate certificate: `ca_bundle()` adds it, as for
  Illinois), the Senate's chairs and meeting times from senate.michigan.gov's committee list. Cities and townships by district (`towns.py`).
  Full-time Legislature; governor 14 days, Sundays included (Art. IV, sec. 33: "measured in hours and minutes"; the profile
  excepted Sundays until 2026-11-21).
- **Committee agendas (2026-11-22):** `agendas()` in fetch.py (after the legislators, before the status files) reads
  the meeting list, https://www.legislature.mi.gov/Committees/Meetings (each chamber's upcoming meetings; canceled ones
  struck through and marked "cancelled"), then each listed meeting's page (/Committees/Meeting?meetingID=6100; about
  20-40 a week in session, one a second) for its agenda: the bill links (/Search/ExecuteSearch?docTypes=House
  Bill&sessions=2025-2026&number=5317) and bills named in its text ("SB 979", "Senate Bill 878"). Into
  data/mi/<session>/agendas.json, meetings from yesterday to three weeks ahead; the committee is the list's name with its
  section's house ("Senate Local Government"). A failed list keeps the last file; a meeting page that fails is left out.
  Joint resolutions aren't read (lettered: build_data.py's lookup drops a final letter). Tested against an archived
  meeting list (2025-02-11: 6 of 10 meetings kept, the 4 canceled left out) and two 2026 meeting pages (HB 5317, SB 979,
  SB 960, SB 526; SB 878), all matched to records; the live list is empty now (November 2026). The RSS feed
  (documents/publications/RssFeeds/comschedule.xml) lists the same meetings but doesn't mark cancellations, so it isn't used.
- A session of this year or later is shown from its first bill (`sessions()` in convert.py, 2026-11-22; older ones need
  more than 1,000 status files), so 2027-28 shows from its first bills in January (Michigan has no prefiling; its status
  folders answer 404 until then).
- **Members' votes from the journals (2026-11-22):** floor votes by name (none before) and committee votes, from the daily
  House and Senate Journals (states/mi/journals.py; www.legislature.mi.gov/documents/<session>/Journal/<House|Senate>/htm/
  <yyyy>-HJ-<mm>-<dd>-<nnn>.htm, -SJ- for the Senate; 2023-2024 has its own folder; no robots.txt, one request a second).
  fetch.py reads each listed journal once, newest days first, after the status files and analyses, and again when its
  listing entry changes (journals are rewritten months later: many of 2025's were relisted 2026-02-04; `listing_dates.same()`
  for the server's local clock), saved as plain text, gzipped (data/mi/<session>/journals/<name>.txt.gz, with
  listing.json); never marks Michigan incomplete. About 400 journals a session (House 203 and Senate 197 in 2025-26 so
  far, 189 and 214 in 2023-24), 45-57 MB of HTML per house and session (budget days are 5-10 MB each), about 12 MB kept in
  all; the first copy takes a few runs. Pages are UTF-8 or Windows-1252 (UTF-8 first: the Senate's 2025 pages read as
  "Yeasâ€”31" otherwise).
  - Floor votes: a history line's "Roll Call #241" (House lines add "Yeas 104 Nays 5 Excused 0 Not Voting 1"; most
    Senate lines give only the number, so those votes had no tally before) is that house's roll call of the year (numbers
    restart each January) in the journal of the line's day. Names only when the journal's yeas and nays are the line's,
    every group's names come to its count, and the bill the journal read just before ("Senate Bill No. 579, entitled";
    "Senate / Bill No. 716" can be split across lines) is the line's; else the tally alone. The Senate's roll calls name
    yeas, nays, excused and not voting; the House's only yeas and nays ("In The Chair: Smit" isn't a vote), so the others
    come from the day's opening roll ("Paiz—excused", "Xiong— e/d/s": entered during the session), as the line's counts
    say: all not voting when it says Excused 0 (the House's usual), all excused when Not Voting 0, else by the opening
    roll; a day whose roll doesn't leave exactly that many is tally only. Names: tab-separated columns, or space-separated
    short lists ("Albert Lindsey Nesbitt Runestad Bellino"); two-word names and initials ("St. Germaine", "McDonald Rivet",
    "Carter, B.", "Greene, J." even split over lines) are put back with the day's roll. A column run past its heading
    (the Senate's Roll Call 217 of 2026 prints two yeas under "Nays—0") goes back to the group short by as many. Seats are
    today's members (contacts_<current>.json) of that house with that surname and initial ("Myers-Phillips" is Tonya Myers
    Phillips) who sponsored a bill that session, else "H?Name" (2023-24: Filler, Fink, Beeler, Friske, Bezotte, Zorn ... ,
    former members).
  - Committee votes: the committee reports' "Favorable Roll Call / To Report Out: Yeas: Reps. VanderWall, ..., Brenda
    Carter, ... and Foreman / Nays: Rep. Meerman" (the Senate's "To Report Out: Yeas: Senators ... Nays: ..."; "To Refer:"
    too), kept when that journal's attendance report for the committee ("Meeting held on: Wednesday, March 4, 2026",
    "Present: ...", "Absent: ...", "Excused: ...") has every voter present (it lists the committee, so absent and excused
    members, and those present who didn't vote, "B", are named and nobody unnamed reads as a yes) and the bill's history
    has a line that day; the vote's day is the meeting's. A report whose attendance is in another day's journal is left
    out (counted as "committee vote without attendance").
  - Measured 2026-11-22 on 20 journals read locally (both houses, both sessions; GitHub reads the rest): before, 2023-24
    had 2,023 floor votes (tallies) and 2025-26 1,193, none naming anyone, no committee votes; after, 2,042 and 1,201
    (Senate lines without a tally now have the journal's), 95 and 119 tied to journals (89 and 119 naming someone: all
    yeas and nobody missing names no one), 13 and 11 committee votes; non-yes names tied to seats: 2025-26 1,114 of 1,114,
    2023-24 2,719 of 3,052 (the rest former members). No roll call's tally differed from its line, none sat on another
    day, no group's names failed to add up once the parsing above was in. Check after the first full copy:
    `VOTE_STATS` in convert.py (`python3 -m states.mi.convert` prints them: "no journal roll call" should fall to the Senate's few lines whose
    journal is missing, "House roster doesn't fit", "names don't add up", "journal reads another bill" near 0).

- **"What it does" from the bill's own text (2026-11-26):** bills with no fiscal agency analysis get a lead quoted from the
  bill as introduced (`states/mi/billtext.py`, states/billtext_lead.py): documents/<session>/billintroduced/{House,Senate}/
  htm/2025-HIB-4001.htm (the folder listings give names and dates). Word's HTML: `FormattedNew` spans are new wording,
  `FormattedStrike` deleted; a "Sec. 4c." whose heading is new wording is a section the bill adds, any other is amended
  (its MCL number from the anchor "sec_import_start_408_414") and only its new whole sentences count, not lone list items or
  definitions. The enacting sections are left out. `analyses()` in fetch.py runs it for the current session, at most 8
  minutes a run at one request a second (about 400 a run), laws first; sections in data/mi/<session>/leads.json. Michigan
  amends in small phrases, so about 45% of leads only named the laws amended ("Amends MCL 408.414 and 408.414b."): since
  2026-11-30 those are left out (84 of 189 in the local 2025-26 cache; no "What it does" is better than a statute list).
- **Older years' "What it does" (2026-11-29):** states/mi/light.py's `what()` reads each light session's fiscal agency
  analyses (2017-18, 2019-20, 2021-22; the light records come from Open States): the two folder listings, then for each
  bill number they name that the light file has, its newest document (a second or third only when the newest is a
  resolution's or has no summary), into texts_<session>.json by texts.py's own write(); kept as `what` (600 characters).
  2017-18 lists 3,397 House and 2,595 Senate documents for 1,006 and 1,025 numbers. Sample (120 random 2017-18 bills):
  40 had an analysis (all read, one document each, 1.7 s a document; their packages gave 69 bills), so about a third of the
  light records get one, mostly bills that moved. Measured on 2023-26 (test/issues/light_recall.py; only 43% of those
  bills have an analysis, yet the issue matches titles miss are nearly all among them): titles only 75%, with the
  analyses alone 93%. About 1,700-2,000 requests a session, 50-60 minutes. Two 2017-18 formats texts.py now reads (both
  checked on the sample's 69 statements, none starting mid-sentence): the Senate's HTML in windows-1252 (read as UTF-8
  its dashes and bullets were U+FFFD), and the House's bullets as Symbol's U+F0B7 (read as table rows and dropped, with
  the "do the following:" line before them) and "BRIEF SUMMARY: House Bill 5487 would ..." on the heading's own line.
  `gh workflow run light-history.yml -f state=mi -f sessions="2017 2019 2021" -f what=true` (pdftotext is installed there).

- **Older years left at the governor's desk, settled (2026-11-30):** 2015-21's 38 bills from each bill's status file (Public Act numbers, pocket vetoes; HB 5977 of 2017-18 never left committee). states/mi/light.py's settle(), kept in states/mi/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

- **Passed both houses in different versions (2026-12-03, the shared `differ`/`conf`):** a bill both houses passed that
  isn't ordered enrolled: the second house changed it ("returned from Senate with substitute (S-1)") and the first hasn't
  concurred ("Senate substitute (S-1) nonconcurred in", or no vote yet). "differ" is the house that passed it last, or the
  first house when it "CONCURRED IN AS SUBSTITUTED (S-1)" (agreed with a substitute of its own, SB 127 and SB 911 of
  2023-24), or the one house that adopted a conference report; `conf` from conferees or "referred to conference committee"
  since. 63 in 2023-24 (41 in conference: mostly the May-June 2024 budget bills, each house's own budget sent to
  conference while the final budget passed in another bill), 2 so far in 2025-26 (HB 4576, SB 95); the unmarked HB 5403,
  HB 5895-5897, HB 4032, HB 5254, HB 6231 and SB 702 are companions each passed by its own house. Checked against the
  status files' history: HB 4244, HB 4917, HB 5189, HB 5499, HB 5517, SB 127, SB 371, SB 748, SB 911 of 2023-24; HB 4576,
  SB 95 of 2025-26.
- **Older years' laws against the Public Acts Tables (2026-12-01):** the Legislative Service Bureau's tables
  (documents/<session>/publicacttable/pdf/<year>-PAT.pdf; three layouts: 2015-18, 2019-21, and 2022's with its letters
  spaced apart, `_pat_rows()`) list every Public Act with its bill and the governor's approval day. Open States' 2017-18
  file had 617 laws; the tables list 957 acts, 954 on bills (2018 PA 171, 337 and 338 are initiated laws). Its histories
  stop short: 187 of the laws showed as passed one house, 87 in committee, 30 weren't in the file. states/mi/light.py's
  settle() marks every act's bill a law with its number and day (new records for the 30, from their status files), and a
  law the table doesn't name is settled from its status file (LegiScan's HB 4001 of 2015, "chapter 433", died in
  committee). Vetoes from the status files of bills that got far (the folder listing's size 4,000 bytes or more; every
  Public Act's is 4,579 or more), read once, one a second: 2017-18 698 files. About one bill in twelve has no status file
  (SB 16 of 2017, PA 1, answers 404), so a veto among those would be missed. Now: 2015-16 832 / 9 (the tables: 269 + 563),
  2017-18 954 / 64, 2019-20 580 / 56 (178 + 402; chapters filled), 2021-22 445 / 75 (167 + 278 acts on bills; 2021 PA 77 an initiated law; chapters filled). Kept in
  light_outcomes_<session>.json ("acts", "swept", "titles").
- **Older years' bills that became law inside a larger bill (2026-12-01):** "FOR FINAL DISPOSITION OF BUDGET, SEE  HB 4323"
  on department budget bills (LegiScan 2015-16: "See Sb 0133", "See  S 801"; Open States 2017-18), read by states/part_of.py
  (states/light.py's mark_part_of(); the profile's `part_of_number()` reads "S  848" as SB848): 17 bills of 2015-16 into
  SB 133, HB 5294 and SB 801; 16 of 2017-18 into HB 4323, SB 848 and HB 5579; none in 2019-22 or 2023-26 (no such lines).
  All 33 read right.

## Attendance lists that ran into the next heading (2026-12-02)

journals.py read each committee attendance report from the journal flattened to one line, its lists ending only at a few
known words, so a report last before another section took that section as the last member's name: "Wilson Announcements
by the Clerk November 20, 2026 Received from the Auditor General ... Information (CEPI) – Postsecondary Applications"
(the House journal of 2026-12-01), "Xiong Second Reading of Bills ...", "Herzberg ______", "Damoose In the absence of all
Senators ...". The member lost an excused or present mark and a bogus name voted "excused" on each of that committee's
votes (data_check's "names with parentheses not tied to a seat" FAIL, 2026-12-02; 0.8% of named votes of 2025-26 not tied
to a seat). The lists are now read line by line: from the label (mid-line in the Senate's reports) to the line's end, or
the next line when the label stands alone, carried on while a list of several ("Reps.", "Senators") hasn't reached its
"and" or a line ends with a comma, "and", "St." or "Rep."; the "COMMITTEE / ATTENDANCE REPORT" and "Meeting / held on"
headings and dates may break across lines. Checked on 160 journals of 2023-26: 299 reports read the same, 24 changed, each
now ending at the right member; data_check mi: 0.0% not tied to a seat.
- **Veto messages (2026-12-02):** from the journals journals.py already keeps (no downloads of their own):
  `veto_messages()` finds "The following veto message from the Governor was received and read:" (House), the Senate's
  "Veto Message / ... the following message from the Governor was received:" and the budget's "The following line items
  veto message ...", takes the bills from the letter's first paragraph ("Today, I am vetoing Enrolled House Bills 4191,
  4192, 4193, and 4194. Because the session ... will not become law (1963 Const. Art. VI, sec. 33).", left out as it
  only names them) and the reasons to "Respectfully," / "Sincerely,". convert.py's `veto_memo()`: a whole veto's on the
  vetoed bill (or a law over it), a line-item letter on the law. 2023-24: 13 of 23 vetoes (HB 4191-4194, 5164, 5165,
  5571-5573, 5575, 5576, 5827, SB 976, all of 2025-01-17) plus HB 4437's line-item letter (FY 2024 budget). Missing: the
  9 bills of 2023-24 the House presented on 2026-07-10 after the court case and the governor vetoed that day (HB 4177,
  4665-4667, 4900, 4901, 5817, 5818, 6058): their status lines point to "House journal 57, page 1" of 2026-07-14, which
  is in neither folder's journals (2025-2026's journal 57 has only an executive order); and HB 5190 (a pocket veto, no
  letter). SB 747 of 2024 (items vetoed): the Senate journal prints only the signing notice. 2025-26: no vetoes yet.

- **Identical House and Senate bills as one record (2026-12-02):** members often introduce the same bill in both houses
  (a representative's and a senator's, drafted from separate requests, H00479'25 and S00479'25), and the status files name
  no companion: their `<tiebars>` are the opposite, bills tied so that neither takes effect without the other, and the
  fiscal agencies' "companion bill" lines mean packages. `twins()` in convert.py: states/twins.py's `same_words()` on the
  bill's whole text as introduced: billtext.py now keeps beside each bill's sections `full`, a hash (twins.py's
  `page_hash()`) of the introduced HTML from its long title ("A bill to amend ...", a new act's "An act to ...") to the
  end, letters and digits only, the bills it names counted as one word "bill" (each twin's tie-bars name its own house's
  bills: "Senate Bill No. 388" in one, "Senate Bill No.____ (request no. S01723'25) or House Bill No. 4527 (request no.
  H01723'25)" in the other). A pair is one House and one Senate bill with the same hash, the only two of the session,
  introduced within 60 days, not tie-barred to each other, their digest titles the same now or neither changed since
  introduced (no substitute, still "As Introduced"), and never two that both passed both houses when either was amended on
  the way (SB 32 and HB 4176 of 2023 are PA 44 and PA 43); appropriations bills never (each house's budget bill for a
  department is often introduced in the same words and becomes that house's budget); then choose()'s rules. Also fixed:
  a bill whose status file is on the server under two years' names (2025-SB-0764.xml and 2026-SB-0764.xml, introduced
  January 14, 2026) was two records with one number (data_check's FAIL once Michigan had pair counts); the file named for
  the year it was introduced is kept.
  - The hashes come from GitHub's runs: billtext.py, once the session's leads are read, reads the possible twins (bills
    whose digest title exactly one bill of the other house shares, about 760 a session, analysed or not), then every
    other bill read before the hash was kept (about 2,200 in 2025-26), at one request a second in its 8 minutes a run;
    fetch.py now runs it for 2023-24 too, the possible twins only (`pairs=True`). So no pairs join until those runs:
    `STATS`' "hashed" counts the bills read for it.
  - Expected counts: with every possible twin given the same hash (an upper bound) 241 pairs of 2023-24 and 182 of
    2025-26 (2023-24: 90 where one became law, 5 vetoed; 84 and 142 same-title pairs left apart as filed more than 60
    days apart, 2 and 1 refused); 60 of 70 sampled pairs had the same text (below), so about 205 and 155.
  - Read 2026-12-02: 70 random same-title pairs of both sessions (seed 11; their 140 introduced texts read here, one a
    second): 60 had the same hash and all 60 are the same proposal, a representative's and a senator's (HB 4398 / SB 264
    of 2025, Wortz and Bellino, the Sunday liquor-sales petitions; SB 614 / HB 5273 of 2023, Singh and Carter, financial
    disclosure, PA 2023; HB 4105 / SB 79 of 2025, Tisdel and Webber, the Broomfield Memorial Highway; HB 4177 / SB 136 of
    2023, the history museum authorities act, a new act). The 10 whose texts differ stay apart, each a real difference:
    HB 5803 / SB 911 of 2023 (retiree health contributions), SB 145 / HB 4290 of 2025 (one more subdivision), HB 4536 /
    SB 338 of 2023 (a 2025 date), SB 1135 / HB 6234 of 2025 (other sections cited), HB 4962 / SB 541 of 2025 ("only").
  - The light history (2015-22) isn't paired: its files keep no bill texts.


## Speaking up at a hearing (2026-12-03)

House committees only: the bill panel links house.mi.gov/SubmitTestimony (one form; committee, meeting and agenda item are chosen on it; open until 11:59 p.m. meeting day; public online). The form's meeting id equals legislature.mi.gov's meetingID, which fetch.py's agendas() reads but doesn't keep; the form takes no parameters, so it isn't needed. The Senate takes testimony by email (not wired).

- **The money step (2026-12-03, notes/todo.md item 19(a); states/mi/money.py, tracker.html's moneyAhead() and
  fundStep(), profile.js's `fundCal`):** the rules, read on legislature.mi.gov: "Any bill requiring an appropriation to
  carry out its purpose shall be considered an appropriation bill", and a house must pass or reject the general
  appropriation bills before passing one for items not in the budget (Const. 1963 art. IV, sec. 31); Senate Rule 3.602
  (appropriation bills reported by another committee go to Appropriations); the House's rules have no such rule (the
  Speaker refers, Rule 40(4)). The governor transmits the budget within 30 days after the Legislature convenes, 60 in a year
  a newly elected governor takes office (MCL 18.1363(1); 2027 is one: `fundCal.newGovernor`): February 8, 2023, February 7,
  2024, February 5, 2025, February 11, 2026. Due to the governor by July 1 (MCL 18.1365); fiscal year from October 1 (MCL
  18.1491). Each house writes its own budget bills at once (the SFA's Appropriations Process handbook, 2023); conference
  reports adopted June 28, 2023; June 27, 2024; October 3, 2025; July 3, 2026 (from the records; the SFA and the governor's
  releases agree). The fiscal agencies' analyses (MCL 4.1502, 4.1602) aren't kept here in bulk (texts.py keeps the
  summary), so they aren't a signal yet. Measured (2023-24, budget bills aside): bills sent to House Appropriations 80, 38
  laws; Senate 69, 21; nearly all as their first committee, and many are about fees, funds and state property, so the
  referral isn't a sign of cost: the line ("Of bills sent to the House Appropriations Committee in 2023-24 (the budget bills
  aside), 5 in 10 became law") has no asks. The asks are for a bill whose title says it provides funding ("Funding for the
  Lake Mitchell Sewer Authority; provide for": 26 such bills in 2023-24, 1 law): "Its title says it provides funding for one
  purpose." when it isn't in Appropriations. Seasons: the governor until the budget's release, then your legislators and
  each house's Appropriations chair, then the conference committees; none about a budget after December of the even year
  (`withinSession`).

- **Hearing video (2026-12-03; notes/hearing-video-survey.md):** the House's Video Archive (www.house.mi.gov/VideoArchive;
  robots.txt allows all; the intermediate certificate from contacts.py's `ca_bundle()`) lists the year's recordings by
  committee ("Agriculture", "Appropriations - Human Services", "Session" for the floor), each the House's own player,
  /VideoArchivePlayer?video=HAGRI-022626.mp4 (committee code and day; "-2" a second recording that day). Earlier years
  from the page's year filter (?handler=ArchiveVideoPartial&Year=2025&Type=All), once each after the year ends: 2023
  576, 2024 404, 2025 695, 2026 447 so far. `states/mi/videos.py` (after agendas() in fetch.py, once a day) keeps
  data/mi/videos.json and, from agendas.json, past House meetings and the bills on their agendas (met.json, from
  2026-12-03 on: no list of past meetings). convert.py's `videos()`: a House roll call's day to that day's "Session"
  recording when there's one (2023-24: 1,059 for 934 bills; 2025-26: 726 for 681); a past House meeting that listed the
  bill to that committee's one recording that day (names compared without "House", "Subcommittee on", "and" and
  punctuation; no match, no link). The Senate's video is on Castus (cloud.castus.tv), with no list on its own site:
  not linked. Possible later: past meetings' pages (legislature.mi.gov/Committees/Meeting?meetingID=N, numbered in
  order) to backfill committee links.
## Fiscal notes (2026-12-03)

Michigan has no separate fiscal note: the House and Senate Fiscal Agencies' bill analyses ("What it does",
states/mi/texts.py) each have a FISCAL IMPACT section, which the saved texts leave out. fetch.py's `analyses()` now keeps
that section apart, in data/mi/<session>/analyses/fiscal.json (texts.fiscal_part(); "What it does" is unchanged), for
every document it reads; documents saved before then are read again by states/mi/fiscal.py's `main()` (on GitHub only,
one request a second, 6 minutes a session a run, each bill's newest analysis only, newest first; a document failing on
five runs is left with the link alone; fiscal_fails.json). About 1,100 documents a session; GitHub's requests to the site
are slow (timeouts: 58 read and 12 timed out in 12 minutes on 2026-12-03), so the backlog takes about 3 days of runs. No robots.txt (404); the Legislature's one-request-a-second policy.
Each bill links its newest analysis (the furthest version, then the latest date, either agency's, as "What it does"
picks), labelled "House Fiscal Agency" or "Senate Fiscal Agency" · "Bill analysis", with its version ("as passed by the
Senate"). Headline only "No cost to the state", when the section's first sentence (a package's bill's own part, after a
"House Bill 4077" line) says the bill "would have no fiscal impact on (the) State", "... on State or local government",
"... on any units of state or local government"; what follows about local units doesn't matter (the line is about the
state), but "but", "however", "unless", courts, a fund, a department instead of the state do (the link alone), as does a
sentence naming other bills than this one, and "The bill" in a document covering several bills (SB 1052 of 2025's
analysis names HB 6107 as its companion). Appropriation totals aren't read: budget analyses are tables (the largest not
downloaded, the Senate's HTML ones letter-spaced). After three branch runs (2026-12-03): 480 bills' sections read
(2025-26 278, 2023-24 202), 67 headlines (14%; the survey's sample of 6 was 30%). Hand-checked: 28 headlines of 23 documents, against the documents fetched
from here, all right after two fixes (HB 5142 of 2023, whose package's first sentence named only HB 5143; HB 6107, the
companion); plus 22 documents' sections read for the reader, all right.
- **"Roll / Call No. 9" (2026-12-03).** 2025's Senate journals break lines anywhere, "Roll" at a line's end and "Call
  No. 9" on the next (192 of 2025's Senate roll calls, against 15 in 2026's), so `rolls()`, which wanted "Roll Call No."
  on one line, found few: 2025-26's Senate split floor votes named members 65% of 342 (the data check's "split floor
  votes naming members" LOOK), the House 98%. Now "Roll\s+Call\s+No." : Senate 338 of 342, 2023-24's 795 of 803.

## History dates still to come (2026-12-04)

A history line's `historydate` is the day of the journal that prints it, so a line written between session days carries
the next session day: on December 4, 26 bills of 2025-26 had "bill electronically reproduced 12/03/2026" dated December
15. convert.py's `day_of()` gives a line dated after today the day the line itself names (past lines keep the journal's
day, as before).

**The law's date (2026-12-06).** historydate is the journal's day, which can be weeks after or even before the governor's action the line names: "APPROVED BY GOVERNOR 11/18/2025 1:32 PM" dated 2025-12-02 (SB 596); "approved by the Governor 04/05/2023" dated 2023-03-23 (HB 4006 of 2023). Since 2026-12-06 presented, approved and vetoed lines take the day they name (states/named_day.py), then the history is re-sorted by day: 574 records of 2023-24 and 164 of 2025-26 changed.

- **Veto letters from the Public and Local Acts (2026-12-07).** journals.py's `fetch_letters()`: the Legislature's yearly
  "Public and Local Acts" page (www.legislature.mi.gov/Home/Publication?id=65 is 2024's; ids aren't in year order, so the
  ids from 60 up are probed once a week for a year not yet found, and kept in data/mi/<session>/vetoes/state.json) lists
  the governor's letters as PDFs, /documents/publications/PublicandLocalActs/2024/2024-mpla-4177_4665_..._6058-veto.pdf.
  Each is read once (pdftotext, kept gzipped beside state.json); each year's page weekly, since an old year can gain one
  (the nine bills of 2023-24 vetoed 2026-07-10 are filed under 2024). Left out: "-pocket veto.pdf" (the Clerk's notice,
  no reasons) and "_appropriation-veto.pdf" (the act with the vetoed items marked: SB 747 of 2024 has no reasons there).
  `veto_messages()` takes a journal's copy first, these for the rest. Read locally 2026-12-07: 2024's page has 6 letters
  for 22 bills, among them the nine of 2026-07-10 (HB 4177, 4665-4667, 4900, 4901, 5817, 5818, 6058): 2023-24 is now 22
  of 23 vetoes, the 23rd HB 5190, a pocket veto. Its action now reads "VETOED (a pocket veto: ...)" (convert.py), so the
  bill panel says why there's no letter (profile.js `pocketVeto`).

## What changed since it was introduced (2026-12-10; states/mi/version_diff.py, version_diffs.py)

- The sources: /documents/2025-2026/ keeps one Word HTML file for each version of a bill: billintroduced (HIB, SIB),
  billengrossed (HEBH, HEBS, SEBS, SEBH: the bill's house, then the house that passed it), billconcurred (HCB, SCB: as
  both houses agreed, a conference committee's version too), billenrolled (HNB, SNB: the last one's words without the
  marks, so not read: checked on five). A committee's substitute has none until the house passes it. The folders'
  listings give the names; their dates change for every file when the server's copy is made again (many "10/27/2026"),
  so a file is read again when its size changes.
- The days are the history's. Some votes' lines are dated weeks late (HB 4420 of 2025's Senate passage "2025-12-02",
  between lines of 2025-10-30): days() takes the next lines' day.
- The section anchors in the files can be wrong (HB 4420's "Sec. 364a." under "sec_import_start_18_1365a"): the number is
  read from the words. A "?" left for a curly mark ("the applicant?s") is mended; "October 1,2026" gets its space.
- 2025-26 on 2026-12-10: 993 bills passed a house (190 enrolled); 2,334 files, 110 MB: at 8 minutes a run (about 300
  files) eight runs, laws first. 3 budgets are over the size limit (2.5 MB; MAX_WORDS for shorter ones) and have no record. The
  records are about 2.5 KB a bill gzipped, so about 2.5 MB, 30-odd pieces; the saved texts about 10 MB in the cache.
- Read here against the official files (17 bills with changes, 4 with none): wholly rewritten SB 596, HB 4420, HB 4162,
  SB 163; trivial HB 4122 (a date), SB 532, SB 686; HB 4180, 4579, 4595, 4808, 4824, 5807, SB 178, 413, 433, 512. And the 65
  texts' words matched a second reading of the same files by Python's HTML parser.

**New members' details from the houses' own lists (2027-01-02).** In a new Legislature's first days the web service lists only
part of the members (114 on January 2). `fill_from_lists()` in contacts.py takes a missing email, phone, site or party from
www.house.mi.gov/AllRepresentatives and senate.michigan.gov/senators/all-senators/ (both robots.txt allow them), for the same
seat and the same person only, and asks them only while something is missing. All 58 were there. Three representatives'
emails differ between the two (Alexander, Cavitt, Green); the web service's is kept.
