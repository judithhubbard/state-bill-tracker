# Virginia

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Virginia, step 1 (bills, stages, votes; built 2026-10-29):** `python3 states/va/fetch.py` downloads the Legislative
  Information System's CSVs into data/va/<year>1/ (see the va-data-sources memory); `states/va/convert.py` reads them.
  Sessions run one year (`YEARS = 1`) and the lower house is the House of Delegates (`LOWER = "H"`, members "Del.");
  tracker.html reads these as `YEARS`/`lastYear()` and `LOW`/`BOTH`/`TITLE`, so no code assumes "A" or two-year
  sessions. History lines are plain English and kept as written, except the steps the site's rules use. The
  file's Approved/Vetoed flags are unreliable (both set, or in 2025 neither): the history decides. A bill the
  governor sent back with amendments is "Passed both houses" until the reconvened session. Bills continued to
  the next year appear in the next year's folder under the same number. Legislators (step 2, 2026-10-29): `states/va/contacts.py` (run daily by fetch.py) reads the House member list and
  committee pages and the Senate's spreadsheet, email list and senator pages (committees marked "(Chair)"); seat ids
  are "S:34"/"H:71", and the data files' member ids ("S0100") match the Senate site's ("S100") once zero-padded.
  `states/va/towns.py` turns the districts' locality descriptions into data/va/district_towns.json, with separate
  Senate and House districts per locality; `renderTownRepsByHouse()` shows it (a split locality picks each district).
  "What it does" (step 3): `states/va/texts.py` takes each bill's latest Legislative Services summary into
  data/va/texts_<year>.json, with a label saying which version it describes. Step 4 (2026-10-29): states/va/how.html and
  weighin.html, a one-year calendar (`STATE.calendar`, `opens()`, `reconvenes()`), the notice between sessions
  (`STATE.sessionNotice`), "passed by indefinitely" (`heldLabel`/`heldTip`/`heldNote`), bills continued to next year
  (`STATE.continuedTo`, no "reintroduce" ask), and one number through both houses (`STATE.oneNumber`: no "it has no
  Senate version"). Statistics hide what a state's data can't support: repeat tries and "came back" without links
  across sessions (`linkedSessions()`), past party rows without past parties. The 2024 files write dates as
  "2024-03-02T00:00:00"; a bill that died in conference is still flagged "Passed" (it's one house's bill).
  Earlier years (2026-10-29): `earlier()` in states/va/convert.py links a bill to the same bill up to two years back
  (continued bills by number; otherwise the same subject heading and either a summary sharing 60% of its words, or a
  rarity-weighted similarity of 0.66; 40% and 0.55 with the same chief patron; never "Relief" claims or the yearly
  drug-schedule bill). Checked by hand 2026-10-29: of 30 random links, 27 were plainly the same bill and 3 closely
  related; some heavily reworked repeats are missed), so "this bill in other sessions", repeat tries and watchlist carry-over work. One-year
  sessions use `YEARS` for "the next session" (build_data.py's comeback counts, carryCandidates()). 2023 (added
  2026-11-17): the LIS files start with 2024, so fetch.py reads a finished session they lack once from the legacy LIS
  (legacylis.virginia.gov/SiteInformation/csv/231/<name>, robots.txt allows all; saved under the usual names). Its
  formats differ: dates "02/15/23", padded numbers ("HB0029"), Patron_id "H309", "Last, First" names (`member_name()`),
  governor's lines marked "G ", 2022's committee votes "H01C0038", summary kinds "Introduced"/"Passed House of
  Origin"/"Passed Both Chambers"/"Enacted", and Summaries.csv in UTF-8 (`rows()` tries UTF-8 first). Bills continued
  from 2022 (162 died in committee in November 2022) are in it. Totals: 811 laws (chapters 1-812, 739 being SJ 231, a
  constitutional amendment), 8 vetoes (3 in March, 5 in May; 819 bills sent, as the governor's office counted). It
  reconvened April 12 (`dated`; the rule gives April 5).

- **Fewer yearly chores (2026-10-29):** Virginia's session dates are computed (`opens()`, `sessionEnds()`, `crossover()` in
  states/va/profile.js: 60 or 46 days from the second Wednesday of January; crossover the 35th or 28th day), with
  `dated` for a year that differs. Crossover is each bill's deadline until it passes its own house
  (`STATE.originDeadline`), and after it the bill can't pass that year. Virginia's floor leaders and members' first
  years come from the houses' sites (contacts.py).
- **Floor calendars (looked for 2026-11-22): none from an allowed source.** The daily floor calendars ("Daily Floor
  Calendars", lis.virginia.gov/session-details/<session>/calendar) are only in the new LIS, a page that reads them from
  the LIS API (lisva.azurewebsites.net/Calendar), whose key is for personal, non-commercial use (not used; the page's own
  key isn't ours to use). Their PDFs are lis.blob.core.windows.net/files/<number>.PDF, numbered with every other LIS
  document, so they can't be found without the API. The LIS CSV files (lis.blob.core.windows.net/lisfiles/<session>/, and
  the legacy list on legacylis.virginia.gov/SiteInformation/ftp.html) have no calendar: its "Agenda.csv" was "not created
  yet" and answers 404 for 2023-25; CALENDAR.CSV and the like answer 404 too. The Senate Clerk's calendar app
  (apps.senate.virginia.gov/calendar/cal.php, public in 2023-25: "SENATE CALENDAR ... THIRD READING ...") now sends
  visitors to a Senate HUB login (apps.senate.virginia.gov/docket/, seen from February 2026). The House's site
  (house.vga.virginia.gov: robots.txt allows all) has committee meetings, agendas and the minutes after the day, no floor
  calendar; vga.virginia.gov's "Meeting Calendars & Schedules" page links the LIS calendar. Asking the Clerks (House Clerk's
  Office, Senate Clerk's Office) for a public file, or a key whose terms fit, is the owner's call.
  **2026-12-29:** the LIS API's registration page now says only personal use is authorized (no commercial license), and
  that the CSV files may be used commercially, including for a public, searchable site (attribution and links to
  lis.virginia.gov requested; downloads limited to how often the files change, hourly, HISTORY.CSV nightly; the original
  files not redistributed). So no API key; floor calendars stay "likely" days. fetch.py asks with each file's ETag, so an
  unchanged file answers 304.

- **Likely floor votes (2026-11-22):** the LIS files have no floor calendar (the API that has one needs a key we don't
  use yet), so `likely_votes()` in convert.py guesses the day from HISTORY.CSV: a bill whose last line in its house is
  the second reading ("Read second time and engrossed"; the Senate's "Constitutional reading dispensed (on 2nd
  reading)"), followed only by amendments, engrossment and the like, gets the next weekday as a "likely" floor day
  (states/floorcal.py); a "Passed by for the day" moves it to the next weekday after that line. Measured on 2024-26
  (notes/agendas-survey.md, "Likely floor votes"): of 6,234 second readings that were a bill's latest step, the third
  reading came the next session day 91.6%, two days later 7.3%, three 0.8%, four or more 0.3%; replayed evening by
  evening, the vote came on the predicted day 92.2%, the bill was passed by for the day then 6.5% (the next evening
  predicts again), later 0.8%, never 0.4%. Floor days are weekdays (a Saturday or Sunday 1-3 times a session). Lines of
  bills continued from the last session (dated then) are left out. Not handled: a second reading on the session's last
  day or on crossover day (the next weekday is past the deadline; rare).
- **Chapters and parties in every session (2026-11-26):** 2025's BILLS.CSV (saved 2025-10-29) has no Approved flag and no
  Chapter_id on any bill, so its 721 laws had no chapter; convert.py now takes the chapter from the history's "Approved by
  Governor-Chapter 366" / "Enacted, Chapter N" line when the column is empty (721 of 721). Sponsors' parties were read only
  for the current session (contacts_<session>.json), so 2023-25 and the prefiled 2027 had none (0%; issue pages'
  "Sponsor's party" and the Statistics party rows were blank). LIS member ids ("H0386") are the same in every session:
  other sessions take each id's party from the newest contacts file that has it, then from states/va/parties.json
  (states/va/parties.py, run by hand: the 82 members who left, from Open States' public-domain people data by house and
  name, a member who changed houses by name, and three by hand). Now 96% (2023), 99%, 99%, 97% (2026), 100% (2027); the
  rest are committees and the Governor's bills. test/data_check.py FAILs when a recent session's sponsor parties or laws'
  chapters fall far below another session's.
- **"Enacted, Chapter N" (2026-11-23):** a bill that became law when the General Assembly accepted the governor's
  amendments (about 60 a year) is "ENACTED CHAP.N", not "SIGNED CHAP.N": the page said "Signed into law"; now "Became law".
- **Identical House and Senate bills are one record (2026-11-26, the owner's request: HB 965 and SB 322 of 2026, the
  National Popular Vote Compact, were two rows everywhere).** Members file the same bill in both houses and Virginia often
  passes and signs both, each with its own chapter. The LIS files have no companion field; `pair_up()` in convert.py
  pairs one House and one Senate bill (or joint resolution) when a summary says so ("This bill is identical to SB 388.",
  in the summaries of bills as passed: 283 pairs in 2026), or when they have the same short description (spacing and
  punctuation aside; bills incorporated into another left out) and summaries 80% alike (shared words, or shared runs of
  six letters where a file runs words together); never when both reached the governor with different results. Pairs:
  316 (2023), 314 (2024), 280 (2025), 366 (2026), 25 (2027). About 50 read by hand: no false pairs; the least alike are
  companions one house amended (HB 24 / SB 115 of 2026). As in New Jersey, the record leads with the bill that got
  further (else the House bill), keeps each bill's history, votes and sponsors as its versions, and answers to both
  numbers (links, stars, search); the chapter shown is the leading bill's.
  **Counted once, and said so (the owner's choice, 2026-11-26):** a pair that both became law is one law here and two
  chapters in Virginia's totals; its record's `twinLaws` counts the second. build_data.py's `outcomes()` carries the
  count per session and topic (sixth number) and `write_compare()` per session ("pairedLaws"), so the Sessions table's
  "Became law" ⓘ ("Virginia's 1,126 chapters include 277 laws passed twice, once from each house; each pair counts once
  here."), the odds chart's note and /compare/'s "Became law" ⓘ say how many. Laws + second chapters = Virginia's
  chapters: 580 + 231 = 811 (2023), 657 + 186 = 843 (2024), 581 + 140 = 721 (2025), 849 + 277 = 1,126 (2026);
  test/data_check.py's "compare with the official totals" line adds them up beside the highest chapter number.
  The light history is paired by the same rule (`light_twins()`, called by build_data.py's `load_light()`): 251 laws
  passed twice in 2020, 52 in 2021 (a short session), 116 in 2017. 2017's and 2019's files lack a summary for about half
  their bills (937 and 1,204), so same-title pairs with no summary stay two records there (about 90 a year); 2018 and 2019
  are held off the site anyway (records that stop short of the governor).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** from the bill's own history, never its twin's: the second house passed it "with substitute"/"with amendments" (or engrossed its own substitute or amendments first) and the first hasn't agreed; each later line in turn: "Senate substitute agreed to by House" ends it, "... rejected by House" or "Senate insisted on substitute" keeps it (HB 107 of 2024: amendments #1 and #2 agreed to, #3 rejected), a house that receded ends it; `conf` from conference lines. 13 in 2023 (12 in conference), 14 in 2024 (13), 7 in 2025 (6), 17 in 2026 (17). Unmarked: twins each passing its own house (HB 2046 and SB 1214 of 2025, HB 28 and SB 52 of 2026). Checked: HB 107 of 2024, HB 161 and HB 231 of 2026.
- **Light history 2015, 2016 and 2022 from LegiScan (2026-11-30):** states/va/light.py reads them with
  states/legiscan_records.py (states/LIGHT.md, "2015-16 from LegiScan"). 2022 was the legacy LIS's 2022 CSVs, but its
  BILLS.CSV holds only 363 rows of about 2,800 bills (49 bills in the file; build_data.py's light_plausible() held it back);
  it's now LegiScan's dataset: 2,163 bills and joint resolutions kept, 807 laws (chapters 1-807 less the joint
  resolutions) and 33 vetoes, as the LIS's 2022 statistics (26 by the reconvened session, 7 on May 27). 2015: 774 laws, 26
  vetoes; 2016: 776 and 35 (the LIS's statistics, joint resolutions apart). The summaries are LegiScan's copy of the
  LIS's. 2018 and 2019 (Open States) are still held back.

- **Older years left at the governor's desk, settled (2026-11-30):** 2017, 2021, 2022's 72 bills from the legacy LIS's bill pages (legacylis.virginia.gov/cgi-bin/legp604.exe?<yy>1+sum+<bill>). states/va/light.py's settle(), kept in states/va/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Older years' bills that became law inside a larger bill (2026-12-01):** the light files carry `partOf` (states/light.py's
  mark_part_of(), `--partof`; states/LIGHT.md). LegiScan's datasets (2015-16, 2018-19, 2022) cut the bill's line to
  "Incorporated by Finance " (no bill named), so the law's side, "Incorporates SB857", counts where the bill's own line
  doesn't say it (states/part_of.py's `INCORPORATES`; in 2023-26 it adds 4 bills to the full sessions' 160). 2015: 69,
  2016: 58, 2017: 23, 2018: 65, 2019: 63, 2020: 236, 2021: 20, 2022: 33 (2024: 58, 2025: 37, 2026: 58); Open States' 2017
  and 2021 files keep few of either line. 24 of 24 sampled read right against the lines and both titles
  (legacylis.virginia.gov didn't answer on 2026-12-01).

- **Budget amendments in the bill panel (2026-12-01, the owner: notes/budget-and-bills.md's recommendation 4).**
  *Sources (read 2026-12-01).* budget.lis.virginia.gov (the LIS State Budget site, DLAS; no robots.txt: /robots.txt answers
  its 404 page): each budget bill's amendment lists by stage, /amendments/<year>/<type>/<bill>/<version>/<stage>/ ("MR"
  members' requests, "CA" committee approved, "FR"/"FA" floor, "CR" conference report, "GR" governor's), each row the
  patron (grouped by last name), item, number ("124 #36h"), title and the two years' amounts; the texts through the
  site's own report page (webservice.aspx/MakeMiniUrl, then /amendmentreport/<short>; about 12 amendments a request,
  as the short address takes only about 195 characters). Its web service (/BudgetPortalWebService, linked from
  /developers) lists the bills but answers empty amendment lists. The House Appropriations Committee's "Budget Process"
  page (hac.virginia.gov/state-budget-overview/budget-process/): the governor's budget December 17 (2025; the 2027
  session's is on HAC's and SFAC's calendars for December 17, 2026, a joint money committees meeting); member amendments
  "usually 5pm on the first Friday of Session", set by the chairman (January 16, 2026), on paper to committee staff;
  public on the budget site once processed; the full committee approves the subcommittees' actions on "budget report
  out day ... Sunday afternoon prior to floor debate"; conference deadline midnight on the last Tuesday of session. The
  Senate Finance and Appropriations Committee's site publishes no member deadline (its "2026 Committee Procedures for
  Acting on Bills Referred": every bill it passes with a cost is reflected in its budget). Dates from the budget bills'
  histories (HISTORY.CSV): members' amendments public Jan 18, 2023 / Jan 22, 2024 / Jan 17, 2025 (Senate Jan 15) /
  Jan 22, 2026 (Senate Jan 21); both committees reported on Feb 5, 2023, Feb 18, 2024, Feb 2, 2025, Feb 22, 2026 (a
  Sunday: the 26th day of a 46-day session, the 40th of a 60-day one; 2026's caboose bill HB 29 on Feb 6); conference
  reports adopted Feb 25, 2023, Mar 9, 2024, Feb 22, 2025; 2026's HB 30 went to Special Session I (conference report
  June 2026). Budget bills: 2023 HB 1400/SB 800, 2024 HB 30/SB 30 (+ HB 29/SB 29), 2025 HB 1600/SB 800, 2026 HB 30/SB 30
  (+ HB 29/SB 29); 2027's aren't filed yet (states/va/budget.py finds them on the site's index, so nothing is named).
  2027: session opens January 13 (second Wednesday), so the House deadline is expected Friday, January 15, and report
  day Sunday, February 7 (money.py's season(); the real ones replace these once the history has them).
  *The Department of Planning and Budget's fiscal impact statements* (FiscalImpactStatements.csv, refids "...F122"; PDFs
  on lis.blob.core.windows.net) say "Budget Amendment Necessary: Yes/No" and "Items Impacted"; states/va/fis.py reads
  each bill's newest one (pdftotext). 2026: 1,579 bills, Yes 440, No 1,027, the rest "None", "Indeterminate" and the
  like. Only 107 had a statement by the January 16 deadline (331 by January 10 in 2025), so the "file one" ask reaches
  only those.
  *2026, measured:* 1,038 House and 953 Senate member requests on HB 30/SB 30 (32 and 30 on the caboose); 319 and 287 name
  a bill of the session by number, nearly all in the title ("HB 180 - Work-Based Learning ...", "Gold Star Family
  License Plates (SB 363)"), the rest in the text ("pursuant to House Bill 180"). Tied to 490 records (money.py's rules:
  the title's bills when it names any, never with another year beside the number, a member's request only when the
  member sponsors the bill or the two share two words). Of the 363 records whose newest DPB statement says an amendment
  is needed, 175 had a member's request naming them; 85 bills with a request were named in a committee's budget
  (another 69 named only there: committee amendments for bills, as "HB 885: Court Date Reminder Program"). Read by hand:
  50 random ties, 49 the bill the amendment is for; the other (Del. Carr's "HB 323: Medicaid Payment for Designated
  Staff Support", HB 323 being Sullivan's data-centers bill) is what the sponsor-or-shared-words rule now drops.
  Amendments naming several bills (the Corrections Special Reserve Fund's deposit for a year's new penalties names 23)
  say "for 23 bills together", not an amount. The final budget's (2026's conference report, 603 amendments, adopted in
  June in Special Session I, after the bills were laws) name laws by chapter ("the fiscal impact of Chapter 426, which
  directs ...", "Chapter 749, 2026 Acts of Assembly"): money.py's chapters() reads those (never "Chapter 6 of Title 4.1"
  or another year's), only for an amendment naming no bill and only with two shared words; read all 48 such ties of
  2026: right, after leaving out generic words ("effective date" tied two general-provisions amendments wrongly).
  2026's final budget names 86 records (45 with a member's request).
  *The panel* (tracker.html's budgetAmendStep(), amendAmount(); rows through moneyRows(), with "patron" rows; the bill's own
  step stays): before the deadline, a bill DPB says needs one: "The Department of Planning and Budget says this bill needs a
  budget amendment to pay for it. Legislators file budget amendments by mid-January (in the House, by 5 p.m. Jan 15)." and
  the sponsors and your legislators asked to file one; from the day members' amendments are public: "A budget amendment
  for this bill was filed: Item 282 #5h, $600,000, by Del. Bonita Anthony." with the money committee's chair, your
  legislator and the amendment's sponsor asked (until the committee reports); then each committee's budget ("The House
  Appropriations Committee's budget includes it (Item 28 #1h, $1.5 million a year)" or "... has no amendment naming it"),
  the conference (both chairs, your legislators) and the final budget. Only what names the bill is said; a bill funded
  without its number is missed.
  *Downloads:* fetch.py runs fis.py (3 minutes) and budget.py (5 minutes) each run for the current and next sessions; a
  list is read once a day while its session runs, never again after July 1; texts once (a member's request can't change
  once public). The first January run of 2027 will need two or three runs to read all texts. Local runs: this computer's
  DNS doesn't resolve *.virginia.gov; resolve through DNS over HTTPS (GitHub's runners resolve it).
- **HISTORY.CSV stopped, BILLS.CSV didn't (2026-12-02):** LIS stopped updating HISTORY.CSV in the summer of 2026 (2026's newest
  line is June 29, 2027's March 11), while BILLS.CSV stays current. So the bills of 2026 continued to 2027 that House
  committees then "Left in Committee" on 2026-11-17 (Virginia's committees dispose of continued bills in
  November and December) still showed "Continued to next session", and 2027's prefiled bills since September had no
  history. `newer_lines()` in convert.py adds each bill's BILLS.CSV last House, Senate, conference and governor's actions
  dated after its history's newest line, as lines of that house (not "Continued from last session", BILLS.CSV's marker for
  a carried-over bill, nor "Floor offered"/"Committee offered" paperwork); `source_checks()` LOOKs at the counts. On the
  GitHub copy of 2026-12-01: 2026, 207 bills "Left in Committee" (205 bills, 2 amendments); 2027, the same 207 plus 41
  prefiled bills given their referral ("Referred to Committee ...", 5 "Committee Referral Pending"). profile.js:
  `carried()` (a version's last "Continued to ..." line and any "Left in ..." after it), `continuedTo()` (null once it was
  left in committee, and on the next session's own page, whose record repeats the line: 2027's HB 428 showed "Continued to
  next session", meaning 2028), `endedNote()` ("Left in committee": "Continued to 2027, then left in the Education
  Committee on Nov 17, 2026. That ends it."); billfacts.js's `words()` now puts an ended bill's words before "Prefiled",
  so 2027's page says "Left in committee" too (status rows: 201 records of 2026 and 202 of 2027 left in committee on
  2026-11-17, identical House and Senate bills counted once). Every 2026 and 2027 record then agreed with BILLS.CSV's last actions and
  flags as tools/accuracy/va.py reads them, except SB 643 of 2026, which BILLS.CSV marks both Passed and Failed
  ("Different conference report agreed to by each chamber (failed)": it died in conference, our stage 2); the reader now
  leaves a stage with both flags to the history. Once LIS updates HISTORY.CSV again its lines win (only actions after
  its newest line are added), so nothing needs undoing.
- **Continued bills that died before the next session (2026-12-30):** LIS's file for a new year lists last year's
  continued bills too; 2027's had all 443 of 2026's, every one "Left in" committee on 2026-11-17 (`Failed` "Y"), beside
  118 bills prefiled for 2027. `_load_session()` leaves out a carried-over bill that failed with every step before the
  session's year (`DIED_BEFORE`): 2027's page went from 537 bills to 106 (HB/SB), and 2026's page keeps them with their
  outcome. A continued bill still alive when the session opens stays. docs/data-traps.md has the check.
- **Veto explanations (2026-12-02, the to-do's "Governor's veto reasons"):** `states/va/vetoes.py` (run by fetch.py after
  the texts) writes data/va/vetoes_<session>.json ({bill: {text, source}}); convert.py's `veto_memos()` puts each on the
  record with a veto (a merged twin takes the first of its numbers that has one), shown as "Why the governor vetoed it".
  Sources: (1) the Division of Legislative Services' yearly "Governor's Amendments and Vetoes"
  (dls.virginia.gov/pubs/vetoes/Vetoes<year>.pdf, listed on dls.virginia.gov/pubs_vetoes.html; no robots.txt): written
  for the reconvened session, so only the vetoes made by April; its "Governor's Vetoes" part has an entry per bill ("HB 86.
  <title>. The enrolled bill ... The Governor's veto explanation states:" and the letter in quotes; twins each their own;
  page numbers fall mid-letter). Read weekly from February through June of its year, then once if missing. (2) The legacy
  LIS's per-bill "Governor's veto explanation" (legacylis.virginia.gov/cgi-bin/legp604.exe?241+amd+HB46AG; robots.txt
  allows all), once a vetoed bill (from HISTORY.CSV's "Vetoed by Governor") the publication lacks, 2 s apart: only 2023 and
  2024 (2025's answers "Posting in progress"; 2026 isn't there). A May veto's page goes on after the letter with the
  refused "GOVERNOR'S RECOMMENDATION" (HB 173 of 2024): cut there. Kept: the letter without its formal opening paragraph
  ("Pursuant to Article V, Section 6, of the Constitution of Virginia, I veto House Bill 46, which relates to ...") and its
  closing "Accordingly, I veto this bill." (the opening, without the formula, when it's the only paragraph); paragraphs
  from the PDF's lines are guessed (a line ending a sentence short of the column). Records vetoed, with a message
  (2026-12-02, local copy): 2023 6, 6 (3 from the publication, 3 records from the LIS); 2024 154, 123 (the publication's
  152 bills plus 5 LIS pages read locally as a test; the other 44 vetoed bills of May 2024 are on the legacy LIS and
  come with the first GitHub run, about 2 minutes); 2025 163, 133; 2026 22, 7. Still missing: the vetoes after the
  reconvened session in 2025 (30 records, in May) and 2026 (15 records, May 19: HB 61, HB 111, HB 246, HB 449, ...): the
  governor's site blocks automated readers, the legacy LIS doesn't post those sessions, and the new LIS's documents are
  found only through its API, whose key is for personal use. Asking DLAS or the Clerks for the veto documents' list, or a
  key whose terms fit, is the owner's call.

## Amendments shown as going to the voters (2026-12-02 audit)

- HJ 4 of 2026 (redistricting) went to the April 21, 2026 special election, and the Supreme Court of Virginia voided the
  result on May 8, 2026 (McDougle v. Scott): ballot_results.json's "removed" entry with its own words.
- **Voters' results, November 2026 (entered 2026-12-09):** Question 1, reproductive freedom (HJ 1 / SJ 1, one record):
  62.87% yes; Question 2, marriage (SJ 3 / HJ 3, one record): 57.88%; Question 3, the right to vote (HJ 2 and SJ 2, two
  records, the same entry on each): 56.94%. From the Department of Elections' official results
  (enr.elections.virginia.gov, `isOfficialResults`, published December 7, the day the State Board of Elections certified;
  its API, /results/public/api/elections/Virginia/2026-November-General/data, has no robots.txt; historical.elections.virginia.gov
  bars ClaudeBot, so it wasn't read). Question 1 carries "the result challenged in court": a suit over its ballot wording
  in Tazewell Circuit Court goes on (December 4: no injunction against certification, no dismissal); drop it when the
  case ends.
- **Committee votes that kept the bill (2026-12-06).** "Continued to next session in Education and Health (15-Y 0-N)" and
  "Passed by indefinitely in Finance and Appropriations (10-Y 5-N)" are votes for the motion, not the bill: they read
  "Approved by the ... Committee" (506 bills in 2025-26). They carry vote[7] "H" and their words (`held_vote()`):
  "Continued to next year by the Senate Education and Health Committee · 15–0", "Set aside (passed by indefinitely) by
  the Senate Finance and Appropriations Committee · 10–5".
  A committee roll call with no one on it ("Continued to 2025 in Rules", 211 in 2024) is a voice vote: "VH"/"VP", "by voice
  vote" (it read "0–0").
- **Voice votes and the other bill's votes (2026-12-06).** A committee line decided by voice vote ("Continued to next session
  in Health and Human Services (Voice Vote)", "Reported from ... (Voice Vote)"), which has no roll call id, is a voice vote
  of that committee (`VOICE_COMM`): HB 11 of 2026's House continuance was in no History line. On a joined record the
  other bill's votes name it: "SB 534: Continued to next year by the Senate Education and Health Committee · 15–0".

- **Veto letters from the governor's releases (2026-12-07).** states/va/vetoes.py's third source: www.governor.virginia.gov
  (robots.txt bars /archive, /trash and similar only; it answered our User-Agent on 2026-12-07, though earlier notes said
  it blocked readers). Its releases' list is a JSON feed, /newsroom/news-releases/govnewsfeed.php/ (headline, datecode,
  link); a release whose headline says "Veto", or any release of a missing veto's day or the day before or after ("Acts
  on Legislation, Responds to ... Immigration Enforcement", 2026-05-20), is read once; each "The Governor's official veto
  statement for House Bill 246 and Senate Bill 335:" and the paragraphs after it to the next "—" is the letter (source
  "gov"; the DLS publication or the legacy LIS replaces it). Read locally 2026-12-07: 2026 now 29 of 31 vetoed bills
  (21 from the releases: the 19 of May 19, HB 650 and SB 351 of May 20); HB 1263 and SB 378 (May 14) are in no release.
  Gov. Youngkin's 2025 releases are gone from the site, so 2025's 40 (38 of May 2, HB 1736 and SB 1348 of March 24) stay
  without: notes/vetoes-by-hand.md lists them for states/va/vetoes_by_hand.json (convert.py applies it after
  `veto_memos()`).
- **HB 1736 and SB 1348 of 2025 (2026-12-07):** in the DLS publication all along, under "HB 1726." and "SB1348."; vetoes.py
  now files a letter under the bill it names and allows the missing space, and reads each year's publication once more
  (`DLS_READER`); data_check fails on an explanation kept for a bill that wasn't vetoed (docs/data-traps.md).

- **Special sessions (2026-12-10; docs/features.md, "Special sessions"):** shown with their year's. The LIS files number a
  special session after its year ("20262", 2026 Special Session I): fetch.py's `specials()` reads them into
  data/va/<code>/ as the regular ones; convert.py's `specials()` finds them there and in states/va/specials/<code>/, which
  holds what the files lack: 2023's whole (404 in the LIS and legacy files; HB 6001, the budget, from the legacy LIS's bill
  page: no member votes), and six of 2024's bills (its BILLS.CSV stops early though HISTORY.CSV has them: HB 6004 and SB
  6009-6012 from the legacy LIS's Bills.csv, and HJ 6007, the redistricting amendment's first passage of October 2025,
  its description after HJ 4 of 2026's). Only numbers of four digits are read: HB 30 of 2026, the budget, carried into
  Special Session I, has its whole record (law, Chapter 1) in the regular list. Since 2023: 2023 SS I (1 bill, 1 law), 2024
  SS I (May 2024 to October 2025; 16 records, Chapters 1-4: 3 laws, HB 6004 and SB 6012 one record), 2026 SS I (4 tax and
  energy bills of October, in committee); 2025 had none of its own.

- **Senate photos (2026-12-30):** contacts.py keeps each senator's photo from the member page it already reads (`<img
  src=".../Senator/images/member_photos/Aird13" class="profile_pic">`, 262x269, about 30 KB), so the Senate's no longer
  come from Open States (which had DLAS' older senatepics for some and Ballotpedia's for 3).
