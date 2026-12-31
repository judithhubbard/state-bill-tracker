# Oklahoma

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.
This state's data comes from LegiScan: the shared design (legiscan.py, the budget, states/legiscan_convert.py) is in states/LEGISCAN.md.

- **Oklahoma (built 2026-11-08 from LegiScan):** `states/ok/convert.py` (the `Oklahoma` rules), `contacts.py` (run after
  legiscan.py), `towns.py` (run once: 672 places and counties). Two-year Legislatures (2025 is the 60th, 2025-26; `YEARS = 2`),
  sessions each year from the first Monday in February to the last Friday in May at the latest (`STATE.dated` holds each
  year's last day, 2026's was May 14: add each year's). Bills carry over to the second year with the same numbers, and
  LegiScan's even-year session holds the whole Legislature's bills, so `Rules.session_folders()` (a shared hook) reads the
  2026 folder as session 2025 and the 2024 folder as 2023 (the odd year's folder is a subset, used only until the even one
  exists). Only HB/SB, and HJR/SJR proposing amendments to the Oklahoma Constitution (titles opening "Constitutional
  amendment;", "Oklahoma Constitution;", "Constitution;"; a majority of each house's members, then the voters at the next
  general election or a special election: `amendmentOnce`, `ballotLine()`); the joint resolutions approving agencies' rules
  (which do go to the governor, about 10 a year) and applications to Congress are left out. History lines: since 2025 a
  House bill goes to an oversight committee and, within it, a policy committee ("Second Reading referred to Judiciary and
  Public Safety Oversight", "Referred to Civil Judiciary"); a referral followed directly by another, or one the bill was
  withdrawn from (most House bills of 2025-26 were parked in Rules first: "Withdrawn from Rules Committee"), is kept as
  written, so the first committee is the one that heard it. "Policy recommendation to the X committee; Do Pass Y" and
  "Recommendation to the full committee; Do Pass ... Subcommittee" are the policy committee's or subcommittee's report and
  send it to X / Appropriations and Budget; "CR; Do Pass X Committee" and the Senate's "Reported Do Pass ... X committee;
  CR filed" report it; "Failed in Committee - X" kills it. A house's second passing vote ("Fourth Reading, Measure passed",
  or the Senate's "Measure passed" after "HAs adopted"/"CCR adopted") is `concur`/`ccr`, so a second-house passage alone
  (marked amended) never makes "passed both houses": enrollment ("Referred for enrollment", "Enrolled, ...") or that
  agreement does. Undone: "Motion to reconsider adopted" and "Third Reading, advancement rescinded" only when the vote just
  before was the passage (not "Special Election failed" or the emergency clause); "Fourth Reading and signing rescinded"
  and "Recalled from enrollment" (HB 4248 of 2026). The decoder looks along each bill's history (`_at()`). Governor:
  "Approved by Governor", "Becomes law without Governor's signature", "Vetoed", "Pocket veto" (a veto: 15 days after sine
  die without a signature), "Veto overridden" in each house (two-thirds; three-fourths for bills with an emergency clause:
  legislatures.json `note`), "Line item vetoed" (the rest is law). A veto overridden in one house only stands (24 in
  2023-26, e.g. SB 123 of 2023, 45-0 in the Senate; the row reads "Override failed", docs/data-traps.md); checked
  2026-12-08 against the journals: the House's at former.okhouse.gov/Journals/HJ2025/2025%20HLeg%20Day65.pdf (no
  robots.txt), the Senate's at accessible.oksenate.gov/sites/default/files/<month>/sj20250529.pdf (allowed); in each
  the second house received it and never voted before sine die. No chapter numbers (since 2026-12-18 from the Secretary
  of State's file, below), summaries or committee members in the data; "What it does" isn't shown. Committee roll calls are dated the day before (or a weekend before) the history's
  report line, so `comm_vote_days = 4` (a shared option, default 0). 2023-24's Senate committee votes don't say
  "Committee" ("Senate: Judiciary: DO PASS"). Shell bills ("Schools; Education Reform Act of 2026; effective date."; about
  1,250-1,450 a Legislature) that never got past a committee are `shell` (`STATE.shellTip`/`shellNote` word them), and
  build_data.py's `similar_bills()` now leaves all states' shells out. Titles drop the stock "effective date; emergency;
  codification" items; topics from the title's first item (its subject: `SUBJECT_TOPICS`), committees and words. Earlier
  Legislatures linked by title without its subject. LegiScan's own status is wrong for pocket vetoes (shown as passed) and
  line-item vetoes (shown as vetoed). Totals by year of the governor's action (bills only): 2023 378 laws and 35 vetoes
  standing (55 vetoes, 5 of them pocket, 20 overridden); 2024 452 and 28 (33 vetoes, 5 overridden); 2025 494 and 27 (69 vetoes
  plus 5 pocket, 47 overridden; 148 signed, 299 without signature: matches KGOU's 147 + 1 line-item, 69, 47, 5 and 305
  counting the rules resolutions); 2026 447 and 36 (37 vetoes plus 3 pocket, 4 overridden; the Municipal League's 40 and 4
  match, KGOU's "vetoed 59" doesn't, and the data's sent bills add up without it). Leaders: Speaker Kyle Hilbert,
  President Pro Tempore Lonnie Paxton (the 61st Legislature elects new ones in January 2027: change `LEADERS`). Governor
  Kevin Stitt is term-limited: the new governor takes office January 11, 2027 (add to `GOVERNORS` and
  states/legislatures.json). The governor's contact page and phone haven't been checked by the owner.
- **Committee agendas (2026-11-22):** from each bill's LegiScan `calendar` (its hearings: date, time, room, description), read with the bill (no queries of their own): `agendas()` calls legiscan_convert.agendas() (states/LEGISCAN.md). Today's and later meetings only. LegiScan's calendar has no cancellations; an entry dropped from a notice goes when the bill is next read, which within the daily getBill allowance can be hours after the change. Revised agendas ("2ND REVISED") keep only the latest revision for that committee and day. Tested against 2026's saved calendars (886 bills, all matched). January check: House and Senate entries both appear.
- **Veto messages (2026-11-22):** LegiScan has none. `states/ok/vetoes.py` (run last in the legiscan job) reads the
  governor's yearly veto page on oklahoma.gov (robots.txt "Allow: /"), weekly through the next year, into
  data/ok/vetoes_<year>.html: each veto under a "House Bill 3660 Veto Message" heading with a paragraph of his reasons
  (the headings' links to the Secretary of State's letters lead to that office's home page now). `veto_reasons()` in
  convert.py reads it; legiscan_convert.py's `Rules.veto_memo()` is the hook (None for the other LegiScan states). Only
  2026's page is in `PAGES`: 2025's (gov--stitt-s-2025-veto-list.html) is laid out differently and 2023-24's weren't
  found; add each year's page by hand. 33 of 2026's vetoes matched on 2026-11-22. Shows after the next legiscan run.
  **2023-25 (2026-12-02):** the governor's vetoes index, oklahoma.gov/governor/vetoes.html (one 0.9 MB page, every veto
  since 2019), read weekly into data/ok/vetoes_index.html: folded items titled "59th legis. 2R House Bill:3186" (year =
  1907 + 2 x (Legislature - 1) + session - 1; "(overridden)" after some; special sessions' "1S ... Bill:1005x" left out),
  each with the reasons paragraphs (`index_reasons()`; the yearly page wins where both have a bill; 2026's items are only
  links to the Secretary of State's copies, which now lead to that office's home page). One item opens with the formal
  "Pursuant to the authority vested in me by Section 11 of Article VI ..., I have vetoed Enrolled House Bill 1796"
  (`OPENING`, dropped). Vetoes standing, with a message (2026-12-02): 2023 35, 30; 2024 28, 28; 2025 27, 22; 2026 36,
  33. Every one missing is a pocket veto (2023: HB 1929, HB 2513, SB 27, SB 486, SB 703; 2025: HB 2513, HB 2645, HB 2646,
  HB 2753, SB 207; 2026: SB 237, SB 423, SB 1894), which has no message: the index lists them with no text.
- **Staff summaries (2026-11-22, approved by the owner: laws, and vetoed bills too):** "What it does" for each law and
  vetoed bill is the House or Senate staff's bill summary of its latest whole version (conference report, the Senate's
  "House Amendment to Senate Bill" analysis, engrossed, committee substitute, introduced, in that order of preference by
  date; amendment-only summaries and fiscal impact statements left out). They're PDFs on oklegislature.gov's /cf_pdf/,
  which robots.txt bars: never read there. LegiScan keeps copies as each bill's supplements ("Fiscal Note/Analysis",
  "House: Engrossed"), one getSupplement query each: legiscan.py's `read_supplements()` reads them after the bills, only
  when no status change, major action or new bill waits, at most 60 a day (and a third of the day's allowance, counted in
  it); states/ok/summaries.py picks them, reads the analysis with pdftotext and keeps each for good in
  data/ok/summaries.json. About 1,900 documents (2025-26: 1,003 laws and vetoes; 2023-24: 892), so about a month at 60 a
  day, newest Legislature first, plus a retry for each summary whose analysis is "Pending" (then the bill's next one).
  Label: "From the Oklahoma House (or Senate) staff's bill summary, via LegiScan." Traps: HB 2110 of 2025 carries SB
  2110's summary (dated ten months after the law; a document dated over 60 days after the governor acted, or whose
  "Bill No.:" names another bill, isn't used); HB 2236 of 2023's conference summary says only "Pending". Two laws have
  only a floor amendment's summary (SB 1196 of 2024, HB 2513 of 2025) and get none. `python3 states/ok/summaries.py`
  prints the coverage.
  **Every other bill (2026-12-02, the owner: "What it does" for bills with no summary, an official one where there is
  one).** No allowed Oklahoma site has bill texts or summaries: oklegislature.gov and its file server bar all agents; the
  House's new site (www.okhouse.gov, no robots.txt) has a page per measure (/measure/2300_hb1001) with only its title,
  authors and amendments ("description": null in its page data); accessible.oksenate.gov (robots.txt allows its pages)
  has no bill pages, only links to oklegislature.gov; www.oksenate.gov answers with a script challenge, not worked
  around. So the staffs' own summaries through LegiScan, the same documents and route as the laws': `wanted()` now lists,
  after every law and vetoed bill, each other House and Senate bill's best whole-version summary (the introduced
  version's, a committee substitute's, the engrossed bill's), shells left out, newest Legislature first, then those that
  went furthest (LegiScan's status), then the latest acted on; convert.py's `what()` shows one for any bill. A staff
  summary beats quoting the text, and costs the same one query a bill that getBillText would. Coverage (LegiScan's
  supplement lists, 2026-12-02): 2025-26, 2,487 of 4,687 bills that aren't laws or vetoes have one listed (shells,
  about 1,300 a Legislature, and bills no committee took up have none); 2023-24, 2,364 of 4,302. With the laws and
  vetoes, about 61% of 2025-26's House and Senate bills (3,491 of 5,691), against 18% from laws and vetoes alone. Cost:
  about 4,850 getSupplement queries, at SUPPLEMENT_DAY (60) a day after the laws' and vetoes' (about 1,800 left on the
  local copy): roughly three months, in March 2027 at the cap; in session supplements wait whenever bills wait for their
  full record, so later. December's old-text reads (states/LEGISCAN.md) get what supplements leave of the day, as
  before. A new version's summary is wanted when LegiScan lists it; the last one read shows meanwhile. Checked: 15 read
  summaries of the kinds these bills have (introduced, committee substitute, engrossed: HB 4322 of 2026, "HB 4322, as
  introduced, removes the requirement for funeral directors overseeing a funeral establishment to hold a license as an
  embalmer."), all the bill's own staff summary and to the point; the reader is unchanged.
- **Photos (2026-11-22):** the House's own from its roster page (www.okhouse.gov/representatives, no robots.txt): the
  page data lists every member's district and portrait; the 400x500 "small" size is used (about 35 KB). The Senate's site
  (oksenate.gov) answers its pages with a script challenge (Sucuri), so its roster isn't read; Open States' links to its
  photo files (/sites/default/files/, allowed) still load and are copied small. **Since 2026-12-30 the Senate's own
  roster** from its accessible site (accessible.oksenate.gov/senators, the same Drupal files, no challenge): contacts.py
  `senate_members()` reads each senator's name, district, party (the photo's "r"/"d" mark) and photo every run (one
  request), and their page (/senators/<slug>) for the Capitol phone and room when the last copy lacks one or a month
  has passed (3 s apart, at most 90 s a run; data/ok/senate_pages.json). It replaces Open States' Senate (and the
  hand-made elected_2026.json) for the sitting Legislature; emails stay Open States' (the pages give a form). On
  2026-12-30: 48 senators (R 40, D 8), the 2026 winners in seats 17, 18, 24, 26, 32, 34 and 38 (24 was empty in the local
  copy); the 4 to 7 senators whose only photo was Ballotpedia's (Reinhardt, Wingard, McIntosh, Sacchieri, Mann, Nice,
  Grellner) now have the Senate's.
- **Prefiled bills (2026-11-23).** LegiScan gives each prefiled bill its "First Reading" and "Authored by" lines on the day
  the session opens (HB 1001 of 2027, filed November 4, 2026: "2027-02-01 First Reading"). The shared reader
  (legiscan_convert.py's `bills()`) leaves out lines dated after today; until then the bill has no history and settle()
  dates it by its file. And 2027's LegiScan people came with phones for 7 of 146 members: contacts.py keeps the last
  contacts file's id, phone and office for a member in the same seat (as Tennessee's): 143 of 146.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** states/legiscan_convert.py's `work_out()` (states/LEGISCAN.md). 146 in 2023-24 (115 in conference: "HAs rejected, conference requested", GCCA), 65 in 2025-26 (32); checked HB 1016, HB 1028 of 2023, HB 1381 of 2025 (SAs adopted, then the fourth reading failed).
- **Older years' "What it does" (2026-11-29; designed, not run):** the light history (2015-2022, LegiScan datasets) has
  only the short catch titles. The Legislature's own copies can't be read: www.oklegislature.gov and its file server
  (webserver1.lsb.state.ok.us, the same robots.txt) answer "User-agent: * / Disallow: /" and name ClaudeBot (read
  2026-11-29); okhouse.gov (no robots.txt) only links to oklegislature.gov for bills, and oksenate.gov answers with a
  script challenge. So, the owner's fallback: each bill's long title ("An Act relating to ...; creating ...; requiring
  ...") from its text through LegiScan, in December 2026 only (`read_old_texts()` in legiscan.py, states/ok/light_texts.py;
  states/LEGISCAN.md). The datasets' zips weren't kept, so each bill is getBill (its texts) + getBillText (the enrolled
  text for a law, else the introduced one), after one getMasterList per LegiScan session (8). Shell and narrow bills left
  out: 15,463 records, about 30,900 queries in all (laws and vetoes 6,566; passed a house 5,258; reported 2,376; the rest
  16,726). Within legiscan.py's paced allowance (about 260 a day in December, at its 9,000-a-month stop) that's about
  7,500: every law and veto and some bills that passed a house. Kept in data/ok/light_texts.json (the download job's
  cache); then `gh workflow run copy-data.yml -f state=legiscan`, copy data/ok/light_texts.json here, and
  `python3 states/light.py --what ok` (no queries), and commit the four light files. The title reader (`long_title()`:
  citations and stock items out) was checked 2026-12-17 on the first 1,378 bills read (copy-data.yml, state=legiscan)
  and fixed: it took the heading ("ENROLLED HOUSE BILL NO. 2939 By: ...") and a "SUBJECT:" line into the title, left
  citations half removed ("amending, 421, 422"), and found none where the kept opening stops before the enacting clause.
  Now: the last "An Act relating to" before the clause, "amending <citation>, which relates to X" as "amending the law
  on X", page headers out, a cut opening read to its last complete item; 1,374 of 1,378 have a title (the 4: a
  concurrent resolution and 3 texts with no "An Act"). The texts' openings are kept, so a change re-reads them free.
  **The House and Senate Journals (2026-12-27):** each journal's "FIRST READING" prints every bill with its long title,
  so states/ok/journals.py read them all for 2015-2022 (former.okhouse.gov's House journals, no robots.txt;
  accessible.oksenate.gov's Senate journals, robots.txt allows; one request every 3 seconds; 1,020 files, about 4 hours).
  Each bill keeps the latest title printed; LegiScan's text titles (above) still win where read. Now 2015 3,871 of 3,962
  bills have "What it does", 2017 3,754 of 4,442, 2019 4,473 of 5,188, 2021 4,410 of 5,435 (the rest: no reading found,
  mostly the second year's Senate days). The titles are kept in data/ok/journal_titles.json, **on the owner's computer
  only** (gitignored, 10 MB): `--what ok` stops without it (rerun `python3 states/ok/journals.py`, which reads only what's
  missing).

- **Older years left at the governor's desk, settled (2026-11-30):** 2019-20: HB 4160, its line-item veto overridden (the governor's list; oklegislature.gov's robots.txt bars all agents, not read). states/ok/light.py's settle(), kept in states/ok/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Senate floor agenda (2026-12-02; states/ok/floor.py, run in the LegiScan job after vetoes.py; convert.py's
  `agendas()`).** The Senate's floor agenda is on its plain-HTML site, accessible.oksenate.gov/floor-agenda (robots.txt:
  Drupal's stock file, barring only /core/, /admin/, /search/, /user/ ... and no crawl delay; checked 2026-12-02).
  www.oksenate.gov serves the same page behind a Sucuri script challenge, which isn't worked around. The page shows the
  next (or current) session day's agenda with its revisions ("2nd Revised Senate Floor Agenda / Thursday, May 14th,
  2026"), by section (GENERAL ORDER, CONFERENCE COMMITTEE REPORTS, ACCEPTANCE OF HOUSE AMENDMENTS, RESOLUTIONS ...), each
  measure as "SB1572 By Rosino et al of the Senate and ...". February to May, at most every 2 hours, one request, into
  data/ok/floor.json ({day: [[section, [bills]]]}; a reading replaces that day's, so a revision can drop a bill); bills
  and joint resolutions only. Every measure on it is a vote set for that day, for the biennium whose years include the
  day. Measured on the page as it stood on 2026-12-02 (May 14, 2026's agenda; one request), against LegiScan's Senate
  history lines: 42 of 47 had a Senate step that day (89%); the other five have no record here (joint resolutions on
  agency rules and one bill not in the saved data). The House's agenda (former.okhouse.gov/FloorAgenda/) isn't read: a
  long list (10% taken up the day listed, from LegiScan's 2023 calendar). How far ahead the next day's agenda is posted
  is unverified: check in February 2027. A courtesy note to the Senate that the accessible copy is read is still worth
  sending (notes/data-requests.md).

- **Identical House and Senate bills (measured 2026-12-02; too few, not paired):** an Oklahoma bill carries a principal
  author in each house, so the same bill is seldom filed twice. LegiScan's `sasts` on the saved bills holds only "Carry
  Over" links (a 2025 bill to its 2026 self: 3,253 of 2025-26's, 3,275 of 2023-24's), never a "Same As" or "Similar To";
  no history line names a companion. A House and a Senate bill with the same official title, the only two, within 60 days:
  7 in 2023-24 and 5 in 2025-26 (HB 1425 / SB 474 of 2023, school policies; HB 2257 / SB 32 of 2025, the National Guard
  education fees). Too few to pair, and titles alone aren't a test of the same text: left apart.

## Amendments shown as going to the voters (2026-12-02 audit)

- HJR 1017 of 2023, "Oklahoma Constitution; Article V Constitutional Conventions; procedures; filing." (procedures for
  delegates to a convention under Article V of the U.S. Constitution), was kept as an amendment and shown going to the voters.
  `NOT_AMENDMENT` now leaves out "Article V Constitutional Convention". Going to the governor isn't a sign: SJR 23 of 2024,
  State Question 834, was "Sent to Governor" and "Returned by Governor (for correction)" on its way to the ballot.
- **The 61st Legislature's members (2026-12-02):** sworn in November 17-18, 2026 (balance.py's TAKE_OFFICE_EARLY), while
  Open States and LegiScan still listed the 60th's (and contacts_2027.json, built from them, named the outgoing members).
  contacts.py's `sitting()` now writes contacts_2027.json with the House from okhouse.gov (no robots.txt): its
  Representatives page's data (a Next.js page: slug, name, district, party, title "Representative-Elect", leadership) and
  each member's page for email, Capitol phone and room (data/ok/house_pages.json; a new member's weekly, the others'
  monthly since 2026-12-30, when only new members' had been read: of 77 returning members, 70 had the same address from
  Open States or LegiScan, Arturo Alonso-Sandoval's was arturo.alonso@ (the page: arturo.alonso-sandoval@okhouse.gov),
  and 6 pages print the office's constituent-mail service instead, ok-house-of-representatives-republicans-d-025-johns@
  app.indigov.com, kept as the House prints it; 3 pages print none, and those members get their page, which has a form): 75 R and 26 D, 25 new, as
  the House's own November 17 release and states/elected_2026.json. Returning members keep their LegiScan ids and names
  (states/seated.py). The Senate stays build()'s (Open States and LegiScan): oksenate.gov answers a Sucuri firewall
  page (accessible.oksenate.gov did too on 2026-12-02, but answered its /senators page on 2026-12-18: reading the
  Senate's roster there is on notes/todo.md, to be checked from GitHub's runners first), and the State Election Board's results site (results.okelections.us) answers 403;
  oklahoma.gov's results page only links to it, and its officer roster for 2026 isn't posted (2024's is). Half the Senate
  held over and no seat changed party, but a senator new in 2026 isn't shown until Open States lists them (check weekly).
  The leaders: the House's Speaker from okhouse.gov (Kyle Hilbert), the Senate's from P.LEADERS.
  **The Senate seated from the results (2026-12-02, later):** `states/ok/elected.py` (run once by hand, not on GitHub)
  reads Wikipedia's "2026 Oklahoma Senate election" (its Summary table of the 24 even-numbered seats and its Special
  elections table: District 17's unexpired term, Shane Jett's) and NonDoc's stories (nondoc.com, robots.txt allows):
  November 4's results (a "SD n: <winner>" heading for each contested seat), June 17's primary (SD 20 and SD 38 settled
  there; the seven senators "effectively reelected by default", no one filed against them) and August 25's runoff (SD
  26, Winegeart, no general-election opponent). Every seat's winner is in both, the same person; Oklahoma Voice's
  November 11 story gives the Senate after the election as 40 R, 8 D (no change; six of the eight Democrats unopposed),
  and its November 16 story (the oath) names Forst, Erwin and Winegeart. It writes `elected_2026.json` (25 seats, 19 R,
  6 D). Seven new senators: 17 Justin Wood (Wikipedia: "Justin Freeland Wood"), 18 Tyler Herring, 24 Jon Painter (NonDoc's
  heading and Wikipedia; its text says "Dr. John Painter"), 26 Jessica Winegeart, 32 Curtis Erwin, 34 Aaron Forst, 38
  Rick Vernon (all R). `sitting()`: while Open States' senators hold fewer than 9 in 10 of the elected seats (`stale()`),
  the elected seats come from the file and the 23 holdover senators from build(), through seated.merge() (returning
  senators keep their LegiScan id, email, phone, page); the new senators have a name, seat and party only until Open
  States lists them, when its own list takes over again by itself. Result: Senate 40 R, 8 D; House 75 R, 26 D.

**The law's date (2026-12-06).** LegiScan's governor lines are dated by entry and write the governor's day: "Approved by Governor 05/07/2026" on 2026-05-11 (HB 2035); after the session, "Approved by Governor 06/14/2024" on the last day, 2024-05-30. Since 2026-12-06 states/legiscan_convert.py dates sent, signed, without-signature and veto lines by the day their words name (states/named_day.py), and a law over a veto by the last override vote (the 51 of 2025-26 had no date): 245 records of 2023-24 and 470 of 2025-26 changed (docs/data-traps.md).
- **Open States' lines (2026-12-14, states/LEGISCAN.md "Open States as a second source"):** history lines LegiScan's copy
  lacks or has late come from Open States' bulk file (data/ok/openstates/; Open States' "2026" file holds the whole
  2025-26 Legislature, keyed 2025 here). On the copy of 2026-06-28: 15 lines on 7 bills, e.g. HB 4126 of 2026, whose
  LegiScan record stops at the committee report of 2026-02-26 though it passed the House 91-5 on 03-25, and four
  conference bills' "Died in conference" (2026-05-14). Laws over a veto now keep the governor's reasons (`veto_memo()`).

- **Chapters and the governor's actions from the Secretary of State (2026-12-18, the owner's).** states/ok/sos.py reads
  the office's file of enrolled measures, execleg.sos.ok.gov/json/dataLegislation.json (one JSON list, about 4.9 MB,
  14,271 entries since 2001: chamber, type, number, chapter, date signed, date filed, Legislature, year, session "1R"/
  "2R"/"1S"..., and a note: "" signed, "LWOS", "VETO" or "VETO 04-23-24", "VETO-Override", "Pocket Veto", "LIV",
  "SQ847"), in the LegiScan job after floor.py, at most once a day and only when it changed (ETag and Last-Modified:
  a 304 otherwise), into data/ok/sos/legislation.json (the ETag and last try in file_times.json there, a name
  state_hash.py leaves out of the build's key); a failure or a file that doesn't look like the list keeps the
  last copy. Its robots.txt is Cloudflare's managed file: "User-agent: * / Content-Signal: search=yes,ai-train=no,
  use=reference / Allow: /", AI crawlers barred by name, then the site's own closing "User-agent: * / Disallow: /"
  (the two "*" groups merge under RFC 9309 and the Allow wins; the owner approved reading it; the daily download was
  then held back until the owner decided; on 2026-12-30 the closing Disallow was gone, and sos.py is back in the run,
  the owner's "ok, go ahead"). convert.py's
  `settle_lines()` (a shared hook run after Open States' lines, states/legiscan_convert.py) adds to each law "Filed with
  the Secretary of State as Chapter 160, O.S.L. 2025" on the day the office got it (the record's `chapter`), and, where
  neither LegiScan's nor Open States' copy has the governor's action, the file's: signed (its date), without signature,
  vetoed, pocket veto, line-item veto, and override lines a veto it shows overridden lacks, each marked "(the Secretary
  of State's record)". Checked 2026-12-18 on the file as it stood: laws and vetoes standing agree exactly in every
  Legislature, 2023-24 830 and 63 (25 laws over a veto, 5 pocket vetoes, 2 line-item), 2025-26 941 and 63 (51 over a
  veto, 8 pocket, 1 line-item), and in the light years (2015 794 and 21, 2017 715 and 35, 2019 683 and 24, 2021 1,000 and
  30; the file lacks one veto, HB 1608 of 2018); every law has a chapter (1,771 in 2023-26; the light years' through
  states/ok/light.py's settle(), `python3 states/light.py --settle ok`, no download). No record's stage or dates changed;
  762 records' latest step is now the filing. Where the two disagree nothing changes, and the data check lists them:
  the file calls five laws "LWOS" that LegiScan shows approved (SB 418, SB 480, SB 657 of 2025; HB 3372, HB 4321 of
  2026), and SB 480's signed copy (execleg.sos.ok.gov/documents/legislation/60th/2025/1R/SB/0480.pdf, a scan) carries
  the governor's signature of May 14; and the file's "date signed" is often the day the office got the bill (HB 1122 of
  2025: the copy says approved May 3, the file "05/05/2025"; and "05/06/205" for SB 991), so the governor's day stays
  LegiScan's. The check: test/data_check.py's `official_counts()` hook (convert.py) LOOKs at the counts and the disputes
  and FAILs when a finished Legislature's laws or vetoes differ from the file's by more than 2 (docs/data-traps.md).
- **The House's own roll calls (2026-12-18, the owner's).** states/ok/house_votes.py reads former.okhouse.gov's plain-text
  roll calls (no robots.txt: /robots.txt is a 404): floor, /<NN>LEG/OKH#####.TXT, numbered through the Legislature (the
  60th's ran to 1971; the floor index, Legislation/ShowVotes.aspx, gives the newest number), and committee,
  /<NN>LEG/COMMVOTES/<folder>/OKH#####.TXT, numbered within each committee's folder (folders aren't listed: 403; the
  committee index, Committees/ShowVotes.aspx, an ASP.NET grid 20 rows a page, newest first, one year at a time, gives
  each vote's folder and file; the year and the next page are form posts). Each file is read once, 1.5 s apart, at most
  8 minutes a run when the LegiScan job has 15 minutes left, into data/ok/house_votes/<NN>.json.gz (the raw texts, so
  the parser can change without reading them again; written only when they change; the index times in file_times.json
  there, out of the build's key); newest Legislature first. The first fill, about 4,000 floor and
  3,000 committee files for 2023-26 plus a few hundred index pages, takes about 35 runs (three days). Then: the
  current year's index pages until one holds only files already read, every run from February to May and daily
  otherwise; a finished year's index once. The "former" site may be retired (www.okhouse.gov has no roll calls yet): a
  failure keeps what was read and never holds the run back, and the converter uses what's saved. convert.py's
  `house_roll_calls()` (run on each regular session's records) matches each House file to its bill and to LegiScan's
  vote: floor, the same day and a tally within 3, for third and fourth readings and veto overrides only (the emergency
  clause, amendments, motions to reconsider are left out, as LegiScan's floor_vote() leaves them); committee, within
  `comm_vote_days` (4) of the file's day, the nearest. The House's names and tally then replace LegiScan's; a passage
  vote LegiScan lacks is added when the record has a step that day (a tally-only vote, `tally_votes`, gets its names);
  a committee vote LegiScan lacks is added; a LegiScan House vote with no House file stays, counted (the data check's
  LOOK; once a Legislature's committee index is read through, those are the ones to read over). Measured on samples
  read 2026-12-18 (70 floor files at random through 2023-26, 115 committee files from the indexes' newest pages,
  2023-24's Joint Committee on Appropriations and Budget and 2025-26's): every floor vote both have agreed, 66 of 66 on
  the tally and 63 of 63 on the names (the other three were the history's tally alone, and got the names: HB 2827 of
  2023, whose LegiScan roll call is described "House: , THIRD READING" and wasn't taken; HB 1910 of 2025's failed
  third reading, 44-40, which LegiScan lacks; and HB 1576 of 2025's override, 76-12, whose LegiScan line is a day late); every
  committee vote both have agreed, 81 of 81, tally and names; one committee vote was missing from the record (SB 1172 of
  2023's in the Joint Committee on Appropriations and Budget, 27-5, May 27, 2024, which LegiScan has but whose history
  has no committee step), added. So the "about one in ten" of LegiScan's committee votes off wasn't seen in these
  samples; nothing LegiScan has is dropped. Names: "West (J)", "Caldwell (C)", "Crosswhite Hader"
  match LegiScan's people by last name and the first name's or nickname's letters; a bare name two members shared
  ("Lowe" after Jason Lowe left in 2025) is the one in LegiScan's ten newest House roll calls; "Mr. Speaker" is the
  member no floor roll call names. Unmatched names stay as written ("H?Name"); the data check FAILs above 3.
- **The Senate's roll calls and committee votes from the Senate Journal (2026-12-30, the owner's ok of the build order
  that day).** (2026-12-31, the first daily check of 2023-24: two senators of one last name are written "Thompson
  (Roger)", "Thompson (R)", "Thompson (Kristen)", read as the House's are; "Halls" once for Hall; committee reports
  printed without a roll call are skipped, not added as votes of 0-0. docs/data-traps.md.) states/ok/senate_journal.py, in the LegiScan job after floor.py (when 15 minutes are left), reads
  accessible.oksenate.gov's journal lists (calendar/journals?field_journals_files_date_value=MM/01/YYYY; robots.txt
  Drupal's stock file; www.oksenate.gov's Sucuri challenge isn't involved) and each journal PDF once, 3 s apart, at most 5
  minutes a run: this year's and last year's, listed every 4 hours February to May, weekly otherwise, and the window's
  older years (2023-24) read whole once (about 120 files: two or three runs; the server's own lists of 2024's months
  answered 504 after a minute on 2026-12-30, so a month whose list fails is left for the next week's try). Kept in
  data/ok/senate_journal/<year>.json.gz (each day's floor votes and committee reports) and <year>_texts.json.gz (the
  texts, so a new parser reads them again without a download: VERSION). What the Journal prints: each committee report
  under its motion ("DO PASS:", "DO PASS, As Amended:"), "HB 3239 − Agriculture and Wildlife", "Ayes: ...", "Nays: ...";
  each floor vote under its section (THIRD READING; PENDING CONSIDERATION OF HAs, the fourth reading; ... OF JCR, the
  joint committee's report; PENDING SENATE ACTION – VETO OVERRIDE OF HB 3004), "On the question of passage of the bill
  and emergency, the vote resulted as follows:" or "Senator X moved that HB 3004 become law notwithstanding the veto ...,
  which motion was declared adopted upon roll call as follows:", "Aye: ... and Woods.--34.", "Nay:", "Excused:",
  "Constitutional Privilege:", then the result. Traps: a senator present but not voting is moved to Nay afterwards ("The
  Chair advised that Senator Hall ... would be shown voting Nay in compliance with Rule 8-31B. The vote thereby resulted
  as follows: Aye: 41; Nay: 1; Excused: 6."; LegiScan's copy misses these, about 30 votes in 2026); lists, results and
  the next report often run on with no blank line (split at each label); file names have typos (April 6, 2026's is
  sj20250406_0.pdf, February 23's sj20060223.pdf, joint sessions' sjJ20260303.pdf: a file named for the list page's
  month is that year's); a corrected journal is uploaded again under a new name, sometimes months later, and replaces
  the day's earlier one; votes under "JOURNAL CORRECTION" restate an earlier day's and are left out. Checked on the
  60th Legislature's 119 journals (2025's 65, 2026's 54; 2026-12-30): every count matching its names and every name a
  senator; against LegiScan's: 1,360 floor votes and 1,894 committee votes matched (1,345 and 1,884 with the same tally;
  1,272 and 1,867 with the same names, the rest mostly the Rule 8-31B moves), names added to 67 votes LegiScan has only
  as a tally, 4 committee reports LegiScan lacks added. LegiScan's own mistakes it corrects: HB 1807's Energy vote of
  2025-04-17 (LegiScan 9-1; the Journal's six ayes and five nays by name), HB 2516's Veterans and Military Affairs vote
  (19-4 in the build, its later Appropriations tally; the Journal's 5-3). convert.py's senate_roll_calls()
  (house_roll_calls()'s merge, chamber_roll_calls(), for the Senate): a Senate vote both have takes the Journal's names
  and tally; a committee vote matches a report of the same committee (or the same tally) within comm_vote_days; a
  passage vote or committee report LegiScan lacks is added; LegiScan's with no Journal file stay (69 committee votes and
  56 floor votes in 2025-26: days the Journal doesn't print them). Report lines can carry a coauthor ("HB 1234 −
  Education, Coauthored by Senator Hicks"), cut off. data_check prints SENATE_CHECK, and FAILs when more than 3 names match no member. Not read yet: first readings
  (titles and authors, journals.py reads them for the light history) and the House Journal.
- **The official history from the two journals (2026-12-30, being built).** The aim is a copy of every bill's history
  from the House and Senate Journals in the words LegiScan's copy uses (it copies the Legislature's own history), so the
  site can leave LegiScan. states/ok/house_journal.py keeps the House Journal's texts (former.okhouse.gov/Journals/
  HJ<year>/<year> HLeg Day<n>.pdf, numbered from 1 each year; no robots.txt; data/ok/house_journal/<year>_texts.json.gz;
  in the LegiScan job after senate_journal.py, 5 minutes a run); states/ok/journal_history.py reads both journals into
  steps and `--compare 2025` measures them against LegiScan's lines by kind, on the days whose journal is kept. A trap
  found on the way: **a Senate Journal file can carry another day's journal** (sj20250204.pdf, uploaded September 2025,
  is February 5's; February 4's own, the session's referrals, was still at its first address, files/2025-02/), so
  senate_journal.py (VERSION 3) keys each file by the day its heading prints and looks for the named day's own copy in
  that day's month folder. February 18, 2025 isn't posted at all.
  Measured 2026-12-30 on 2025-26 (House 121 journal days, Senate 118), each kind of LegiScan line found in the journals
  on the same day or the next: first readings 99%, second readings and referrals 100%, committee reports 99-100%,
  General Order 99-100%, floor votes 99%, engrossment and enrollment 96-100%, sent to the Governor 98-100%, the
  Governor's actions 96-97% (the rest come after the session ends, in no journal: the Secretary of State's file),
  conference reports 93-98%, the other house's amendments 98-99%, author changes 95-99%. Not printed in any journal:
  the House's referrals to an Appropriations and Budget subcommittee and the subcommittees' recommendations (78-83%; the
  House's committee vote files, house_votes.py, have the recommendations), and "To Senate" after a veto override. Some
  steps the House Journal leaves unsaid are derived: "Referred for enrollment" when a bill's own house passes it again
  after the other house did; the Senate's "Referred to <next committee>" when the first of "X then to Y" reports.
  **The official copy (states/ok/official_source.py, 2026-12-30):** the journals' steps, each bill's authors and long
  title from its first reading, made into Open States' table shape and built by openstates_source.build() into
  data/ok/official/<odd year>/ (LegiScan's folder shape); the roll calls come from convert.py's house_roll_calls() and
  senate_roll_calls(), the Governor's actions after the session from the Secretary of State's file (settle_lines()).
  Built every LegiScan job from the kept texts; the site still reads LegiScan's (SOURCE "legiscan"; finished
  Legislatures stay on LegiScan's copy anyway, LEGISCAN_KEPT, so this matters from the 61st, February 2027).
  `--compare 2025`: 5,758 of the 5,805 bills both copies hold have the same stage (99.2%); 36 of the 47 others are
  Governor's actions after the session, which the Secretary of State's file (only on GitHub) supplies. Fixed on the way:
  constitutional amendments are recognized by the long title too ("refer to the people for their approval or rejection
  a proposed amendment ... of the Oklahoma Constitution", convert.py's AMENDMENT; it also catches HJR 1067 of 2025,
  whose short title doesn't say so); veto overrides in both journals; the Senate's "Withdrawn from X and Appropriations
  and referred to X" after X reported, which sends the bill to the floor. Gaps left: a bill rewritten in committee keeps
  its first-reading title until the other house reads it (HJR 1076 of 2025, a placeholder turned amendment); the
  Appropriations subcommittees' steps; texts' links; staff summaries; prefiled bills before the first day; sponsors
  matched by family name only.
- **House committee meetings from the House's data service (2026-12-30).** states/ok/house_agendas.py, every run of
  the LegiScan job after floor.py, asks cms.okhouse.gov/graphql (the Strapi service www.okhouse.gov's calendar draws;
  robots.txt the stock file, every line commented out; introspection off, so the query is the site's own: events with
  title, startDatetime in UTC, location, isCancelled and the agenda's items as HTML, each bill a link) for yesterday to
  45 days ahead, one or two requests, into data/ok/house_agendas.json (written only when it changes). convert.py's
  house_meetings() puts it on LegiScan's calendar entries (whose House entries are "House <title> Hearing", the same
  names): a cancelled meeting's entries are taken off (LegiScan's calendar never says cancelled), a listed bill gets the
  House's time, a bill LegiScan lacks is added. Checked on February to May 2026 (288 meetings, 96 cancelled): every bill
  on a House agenda was on LegiScan's calendar that day; 15 of LegiScan's entries were for cancelled meetings (9 still
  ahead on February 2, 4 on March 2); February's first 49 meetings had no items in the service; and the agendas aren't
  complete: 23 of LegiScan's entries were for a meeting whose agenda didn't list the bill, and 8 of those had the
  committee's report within 3 days (HB 1782, HB 4141 and others on March 3's Appropriations and Budget agenda of 40
  bills), so a bill isn't taken off for being unlisted. The Senate's agendas: not found yet (in December the accessible site's
  committee pages list no meetings, only the weekly schedule; www.oksenate.gov is behind Sucuri's challenge): look again
  in February, when meetings are posted (notes/todo.md).

## Open States as the source (built 2026-12-27; the switch cancelled 2026-12-30)

**Cancelled 2026-12-30 (the owner):** LegiScan stays the source. Plural (Open States) wrote 2026-12-29 that commercial use means a paid subscription and that its bulk files will change for cost, so the switch gained nothing for Pro. The side-by-side build left the LegiScan job's run; the code below and its last build are kept, ready if LegiScan's copy ever fails. What follows is the plan as built.

The owner's plan of 2026-12-27 to leave LegiScan (its terms bar reselling its data; notes/todo.md, "Before Pro"):
Oklahoma from Open States' public-domain CSV bulk files (`states/ok/openstates_source.py`, in the LegiScan job, as
Tennessee's and Rhode Island's; shared parts in states/openstates_tables.py), switched when the 61st Legislature opens
in February 2027 (profile.py's `SOURCE`; `OK_SOURCE=openstates` for a test build). Finished Legislatures stay on
LegiScan's copy (`LEGISCAN_KEPT` = 2023, 2025: already downloaded, CC BY, with the staff summaries, and Open States' lines
merged in).

- **Compared with LegiScan's build of the 60th (2026-12-27):** 5,810 records to 5,809 (HB 9008 only in Open States'),
  every stage the same; 8,108 of 8,138 roll calls the same (committee, day and tally), the rest votes one copy lacks.
- **Open States' traps, worked around:** its Senate committee votes name only the result ("Do Pass Amended Cs", 666 of
  2025-26's) or only the committee ("Judiciary"), and some a piece of the bill's title ("Daniels Public Finance; ...")
  instead: the rest from the bill's "Reported Do Pass, amended by committee substitute Business and Insurance
  committee; CR filed" line within a week, else (a failed vote) the committee it was last sent to (`desc_of()`). Its
  sponsors are the authors only: coauthors from the history's "Coauthored by Representative(s) Archer, Moore" lines,
  as LegiScan has them (4,517 of LegiScan's 6,016 co-sponsors of 2025-26; the rest LegiScan has from the Legislature's
  pages, which ask automated readers not to read them). Title-cased small words ("Judiciary And Public Safety") lowered.
  Open States leaves its sessions' classification blank (read as not regular until 2026-12-27: Oklahoma's lines were
  never downloaded) and files each year apart, the even year's holding the whole Legislature.
- **Ids:** an Open States session's seats carry Open States' person ids, from its people file (contacts.py), so the
  roll calls' voters find them; phones and offices still from LegiScan's people while its copy is here.
- **Lost at the switch:** the House and Senate staff's bill summaries ("What it does": LegiScan's supplements; the
  Legislature's own copies are on oklegislature.gov, which asks automated readers not to: ask the owner whether to ask
  the Legislature); a quarter of co-sponsors;
  LegiScan's hearing calendar (the House's own agendas are unchanged). The House roll calls from the House's own files
  (house_votes.py) and the laws' chapters from the Secretary of State (sos.py) are unchanged.
- **Special sessions (2026-12-27):** Open States files each as its own session ("2024S4"): saved and built into
  data/ok/openstates/special/<identifier>/ for Legislatures not kept on LegiScan's copy (convert.py's
  `special_folders()`). Checked on the 59th's three (2023S1, 2024S3, 2024S4; built as a test, then removed): all 114
  records the same as LegiScan's (stage, title, committee, dates, chapter, roll calls).
