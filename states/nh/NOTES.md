# New Hampshire

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **New Hampshire (built 2026-11-08):** `python3 states/nh/fetch.py`
  downloads the General Court's daily data files (the current year), and past years (2023-25) from its public SQL Server in
  the same shapes (see its docstring), into data/nh/<first year of the General Court>/; `states/nh/contacts.py` runs after
  it. A page is one session year (`YEARS = 1`; decided 2026-11-08): each year has its own deadlines, laws ("Chapter 74,
  Laws of 2025") and governor's actions, and the files are split by session year. A bill dies with its year unless a
  committee keeps it over to the second year of the General Court ("Retained in Committee" in the House, "Rereferred to
  Committee, MA" in the Senate): such bills are only in the second year's files, so `bill_rows()` gives the first year's
  page those with its LSR prefix ("25-"), their history cut at the line that kept them, and both pages show them under the
  same number (`STATE.continuedTo`, "Carried over to 2026 in the Finance Committee"). CACRs (constitutional amendments)
  are numbered "CACR 1" in both houses; the site reads a bill's house from its number, so they're "HCACR1"/"SCACR1"
  (`official()` drops the letter for links). `states/nh/convert.py` reads the Docket's lines as written ("Ought to Pass
  with Amendment 2025-0695h: MA RC 212-161 03/20/2025 HJ 9 P. 28"; MA/MF motion adopted/failed): a house passes a bill
  with the last "Ought to Pass" it adopts that isn't followed by a second referral ("Referred to Finance", the Senate's
  "...; Refer to Finance Rule 4-5"), unless that committee waives it ("Referral Waived by Committee Chair per House Rule
  47(f)"); the Senate's passage needs "OT3rdg" ("Ought to Pass: MA" alone leaves the motion pending, and the bill can be
  tabled on it: HB 246 of 2026). Adopting "Inexpedient to Legislate", interim study or indefinite postponement kills it:
  stage 0, shown as "Killed" (`STATE.heldAction` is a pattern here); its first committee's report decides `commFate`
  (no "held"). Passed both houses: both passed, and enrolled, or the first concurred, or both adopted a conference
  report, or the second passed it with no amendment. Line dates are the event's; entry times are the clerks' and out of
  order across houses, so lines sort by day, then house of origin / other house / between the houses / enrollment /
  governor, then step. Members' votes are the roll calls on the bill's own question (OTP, OTPA, Concur, conference
  report, veto override; not ITL, whose "yea" is against the bill); most votes are voice votes. Seats: "S:12", and a
  House district's members "H:612a", "H:612b" ... (Hillsborough 12 = county code times 100 plus the number; up to 10 a
  district), named by data/nh/district_names.json. "Where you live" (`states/nh/towns.py`, run once) reads the districts
  from the law, RSA 662:3 and 662:5, by town and city ward; a place votes in all its House districts (its own and a
  "floterial" one over it and its neighbors: `STATE.townInAllDistricts`, read by `myReps()`/`setTown()`). The public site
  also looks up an address: the Census geocoder gives the Senate district and the base House district ("Merrimack 18";
  its 164 House districts leave out the 39 floterials), and `floterials()` in tracker.html adds the floterials of the towns
  in that base district (each base district's towns all share them, checked 2026-11-22). "What it
  does" is the analysis at the top of each bill's latest text (by the Office of Legislative Services; `analyses()` in
  fetch.py: billText.aspx?id=...&sy=...; the id from LsrsOnly, from the LSR number and year for 2023-24, else from the
  bill's status page), labelled by version ("... of the final version", "... as amended by the House", "... as introduced"
  when the analysis wasn't rewritten). A bill is read again only when the Docket shows a new adopted amendment or a
  chapter (data/nh/<first year>/analyses_<year>.json); summaries never mark the state incomplete, and the first copy (about
  5,100 requests at the 11-second delay, about 12 minutes a run) fills in over about a week. The budget bills say "No
  analysis needed." and have none. 142 representatives list no phone; none is invented. The governor's phone and contact page haven't been
  checked by the owner. Laws and vetoes match the LSRs file's chapters and status codes exactly (2023: 243 and 9; 2024:
  381 and 13; 2025: 305 and 12; 2026: 344 and 25). Add each year's first and last floor days to `opened`/`dated`.
- (2026-11-19) A veto one house overrode and the other sustained stands (SB 434, SB 552, SB 661, HB 1766 of 2026; HB 337 of
  2023; HB 274, HB 1415, HB 1581 of 2024). "Veto Sustained" lines (the House's "Veto Sustained 08/19/2026: RC 165-140 ...",
  the Senate's "... Veto Sustained, lacking the necessary two-thirds vote") are read as "VETO SUSTAINED", the day's last
  step (`GROUP["sustain"]`, after "override"), so the last action no longer reads "VETO OVERRIDDEN".
- **Next year's bills (2026-11-22):** the daily files hold only the current session year (2026 only on 2026-11-22);
  when they switch to 2027 (around the new General Court's organization day in December), `by_year()` puts its rows in
  data/nh/2027/, and convert.py's `sessions()` shows this or next year from its first numbered bill (not 100 LSRs). In
  December, before the session, `missing()` counts the last biennium's per-term files, so the new term's never hold New
  Hampshire off the site.
- **Veto messages (2026-11-22):** from the House and Senate Journals on gc.nh.gov (crawl delay 11 s; www.governor.nh.gov
  still answers 403 and isn't read): `states/nh/vetoes.py`, called by fetch.py each run (at most 12 requests a run, after
  everything else; never holds New Hampshire back). Which journals: those a vetoed bill's Docket lines name on or after the
  veto ("Vetoed by Governor Ayotte 03/27/2026  HJ 10  P. 2", "Veto Sustained ... HJ 17  P. 12", the Senate's "... Veto
  Overridden ...; 08/19/2026;  SJ 15"): 13 for 2023-26. A journal's file name carries its date, so each body's list for a
  year comes from its Calendars & Journals page (/house/calendars_journals/, /senate/calendars_journals/): the page, a
  post choosing Journals, and a post choosing the year (one post choosing both keeps the newest year's list: the first
  try listed 2026's journals for every year), kept in data/nh/journals/lists.json and asked again at most once a day,
  only when a journal named isn't on it. PDFs: `/house/calendars_journals/viewer.aspx?fileName=journals\2026\HJ 10 April
  9, 2026.pdf`, `/senate/calendars_journals/viewer.aspx?fileName=Journals\2026\SJ 15.pdf`; their text (pdftotext, else
  pypdf) is kept as data/nh/journals/HJ-2026-10.txt, each read once. The House prints "GOVERNOR'S VETO MESSAGE ON HB
  349-FN", the Senate "VETO MESSAGE" / its date / "Governor's Veto Message Regarding Senate Bill 627"; each journal also
  prints the other house's bills it takes up (SJ 15 has HB 2026's). The message runs to "Respectfully submitted" (or "The
  question being ..."); running heads ("9 APRIL 2026 HOUSE RECORD", "SENATE JOURNAL 19 AUGUST 2026") are dropped and
  words broken at a line's end joined; paragraphs by `letters.wrapped()`. `message()` gives a record the one printed for
  its number in a journal of the veto's year or the next (numbers start over each biennium), the Senate's dated within 10
  days of the veto; stage 6 and overridden laws. Tested 2026-11-22 (7 journals read, 13 requests at 11 s, then the rest
  left for later runs): 2025 12 of 12 vetoes and 2026 32 of 32 have their message; 2023's and 2024's journals (HJ 17-18 of
  2023, HJ 16-17 of 2024, SJ 21 of 2023, SJ 18 of 2024) come over the next runs. Vetoes not yet taken up (the Docket names
  no journal) get theirs once a house prints it: weeks later in session, months for summer vetoes (the fall veto day). One
  letter can cover two bills (SB 661 and HB 1491 of 2026, "I have vetoed HB 1491 and SB 661"): data_check's "veto messages
  name other bills" check now counts abbreviated numbers as naming the bill.
- **Photos (2026-11-22):** the General Court's own, gc.nh.gov (Crawl-delay 11, kept by photos.py): senators'
  /senate/images/senators/<district>.jpg; House members' /house/images/memberpics/<n>.jpg, n the number
  CommitteeMembers.txt gives each PersonID (its third column: "H43|51|377257|902|..."; member pages show the same file, or
  nophoto.jpg). Members on no committee have none this way. photos.py checks them 11 seconds apart (200 seconds a run, so
  the first copy takes a few runs) and monthly after that. **2026-12-10:** none of it had shown: every request from
  GitHub on December 5 failed at once and wasn't asked again for a month (now the next day), and a photo that "didn't
  answer" wasn't used (now linked anyway, the address being the General Court's own; a page shows initials when a photo
  doesn't load). The senators' addresses need two digits (04.jpg) and show a district's last senator until the new one sits,
  so they come from the roster page, which names them. A 404 there is a member with no photo.
  **2026-12-11:** the photos linked unchecked on 2026-12-10 ("net") are checked again a day later, about 18 a run (the
  crawl delay), and those the General Court doesn't have answer 404 and are dropped: 32 members of contacts_2027.json by
  the day's audit (Connie Lane, Alissandra Murray, Brian Nadeau, Diane Kelley ...). Their own member pages
  (member.aspx?pid=9156, 10799, 11396, 9909) show nophoto.jpg, so the General Court has no photo of them now; Wikidata is
  asked for them as for any member without one. More such losses come over the next runs until every linked address has
  been checked once; then the audit settles (or the owner accepts with CONTACTS_ACCEPT="nh").
  (2026-12-17) The 41 photos lost since the audit of 2026-12-11 (Alissandra Murray, Billie Butler ...) are in
  tools/contacts_audit.py's `EXPLAINED` until 2026-12-31 (member page pid=9156 still shows nophoto.jpg).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** both passed and the second didn't pass it unchanged (`plain_second` false: "Ought to Pass with Amendment ...: MA", a floor amendment "AA" in the second house), with no concurrence or conference report adopted by both (stage 3 otherwise); `conf` from "Non-Concurs ... and Requests CofC", "Accedes to ... Request for Committee of Conference", conferees, "Conference Committee Report ..." after its passage ("Nonconcur" alone isn't). 15 in 2023 (12 in conference), 40 in 2024 (22), 31 in 2025 (11), 48 in 2026 (25): every such bill. Checked: HB 316 of 2025 (Senate floor amendment, House non-concurs), SB 72 of 2025 (House FLAM adopted, Senate nonconcurs), SB 210 of 2025 (CofC, report not filed).
- **Light history's "What it does" (2026-11-29):** states/nh/light.py's what() reads the OLS analysis of each 2015-2022
  bill (fetch.py's fetch_text(), id = LSR number + year, one page a bill at the 11-second delay; checked on HB 394 and
  SB 50 of 2015). About 900-1,100 bills a session year: 3 hours locally, allow 4-5 hours from GitHub, so about one year a
  run; it stops after 290 minutes and resumes. Run `gh workflow run light-history.yml -f state=nh -f what=true` again
  until every year's file has "whatAdded" (about 8 runs).
- **Senate floor calendar (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** A Senate committee's report line in the Docket already downloaded is dated the session day the Senate takes
  it up, and entered (the Docket's entry time) about a week or more ahead: "Committee Report: Ought to Pass, 04/17/2025;
  Vote 5-0; CC; SC 17". A vote set for that day (the Senate votes on every report: pass, amend, kill, interim study, re-refer),
  unless a later Senate line takes it off (tabled, re-referred, a special order). Measured on every report line, any other
  Senate step that day (within 2 days): 2025 98.1% of 840, 2026 98.5% of 923, 2024 84.6% (88.5%) of 962, 2023 95.8% of 684.
  Replayed with FLOOR_TODAY=2026-03-19: 54 bills on March 26. The House's report lines are dated the committee's vote and
  name a House Calendar ("HC 10 P. 4") whose session day is only in the calendar's PDF: not read yet.

- **Committee votes as tallies (2026-12-02; notes/committee-votes-survey.md):** the Docket's committee report lines carry
  the committee's vote on its recommendation ("Committee Report: Ought to Pass ... 01/22/2025 (Vote 13-0; CC)", the
  Senate's "Committee Report: Inexpedient to Legislate, 02/13/2025, Vote 2-1"), read since then as kind "C" votes with no
  names (members' votes are only in the Secretary of State's scanned files): an Ought to Pass report's tally carries ("P");
  an Inexpedient to Legislate report's is a vote against the bill, turned round ("F"); interim study, rereferral and
  "Without Recommendation" (a tie) aren't votes on the bill. The committee is the one the bill is in at the report; the
  day is the House line's (the executive session) or, for the Senate, whose lines give the floor day, the entry day.
  Votes (P/F): 2023 House 340/217, Senate 197/13; 2024 576/415, 541/61; 2025 524/297, 524/92; 2026 664/532, 592/98. The
  House can overturn a report (HB 546 of 2024: Finance ITL 13-12, then passed), so data_check's "opposite of its report"
  check now excuses "Inexpedient to Legislate" as it does ND's "not pass". `python3 test/data_check.py nh`: 0 FAIL.
- **House floor calendar (2026-12-02; states/nh/calendars.py, run by fetch.py after the veto messages; convert.py's
  `floor_lines()`).** A House committee's report line is dated the committee's vote and names the House Calendar it's
  printed in ("... 02/12/2025 (Vote 18-0; RC)  HC 14  P. 21"); the calendar's PDF names the floor session ("The House
  will meet Thursday, March 6th at 10:00 a.m."). The Calendars & Journals page (gc.nh.gov/house/calendars_journals/
  default.aspx; no form post needed for the newest year) lists the year's calendars by file name, whose style changes
  from year to year ("No14 February 28 2025.pdf", "No13aFebruary 21 2025.pdf", "HC 1.pdf"); each run reads the page at
  most every 6 hours and each calendar not read yet (at most 4 a run), at the 11-second crawl delay, into
  data/nh/house_calendars.json {year: {number: {"file", "day"}}}. A report line's HC number, in the year the line was
  entered, gives the day: a vote set for that day, unless a later House line takes it off (tabled, re-referred,
  recommitted, special order, postponed). Measured: 2025's No14 (read 2026-12-02; one of 4 requests, with the list and a
  year's form post to find it): all 112 bills it carried had a House step on March 6, 2025; the survey's grouping by
  calendar number gave 92% (2025) and 85% (2026) on the calendar's main day (some sessions run two days). Calendars come
  out about 6 days ahead.

- **Identical House and Senate bills (measured 2026-12-02; too few, not paired):** the files name no companion (LSRs,
  Docket: no "companion", "identical" or "same as"), and members rarely file one: a House and a Senate bill with the same
  title, the only two, within 60 days: 6 (2023), 6 (2024), 11 (2025), 13 (2026), and many of those are rival bills on one
  subject, not one bill twice (HB 10 / SB 72 of 2025, two parents' bills of rights, one a law and the other
  left in the House). Same title is no test here (titles are "Relative to ..."), and the OLS analyses, which might
  be, describe each bill's latest text. At most a handful a year: left apart.
- **The next General Court (2026-12-02):** its members take office the first Wednesday of December (December 2, 2026).
  contacts.py's `next_court()` writes contacts_2027.json once fetch.py's data/nh/2027/legislators.txt lists other
  members than the sitting court's (phones and offices from the same member's last contacts, as Members.txt covers the
  sitting court only); build_data.py's `seated()` then makes them the current members on the 2026 page. On 2026-12-02 the
  2027 file still listed the 2025-26 court's 406 members (House 212 R, 169 D), so nothing is written yet; it switches by
  itself when the General Court updates the file.
  **Seated from the results (2026-12-02, later):** the Secretary of State's results can't be read (www.sos.nh.gov answers
  403, Akamai "Access Denied", even for robots.txt), and Members.txt (read 2026-12-02) still lists the 2025-26 members.
  `states/nh/elected.py` (run once by hand, not on GitHub) reads: for the House, the General Court's own House Record
  No. 1 of the 2027 session (gc.nh.gov/house/calendars_journals/calendars/2027/HC 1.pdf, November 25: "House of
  Representatives by County, as of 11/24/2026 (unofficial)", every district's members-elect with party and town, and each
  county's D/R totals; read at robots.txt's 11-second crawl delay) beside Wikipedia's "2026 New Hampshire House of
  Representatives election" ("Summary of results by district"); for the Senate, Wikipedia's "2026 New Hampshire Senate
  election" (each district's general-election table) beside Citizens Count's district pages
  (citizenscount.org/nh/district/nh-senate-district-NN, "Elected Officials"; robots.txt allows them). It writes
  `elected_2026.json`: every House district's seat count and members (county code x 100 + district, as the site's seat
  ids) and the 24 senators. The House Record and Wikipedia agree on all 400 House members but five, each settled by
  Citizens Count's district page and kept in elected.py's AGREED: Coos 7 Corinne Cascadden (Wikipedia's table says
  Republican; the House Record, Citizens Count and Wikipedia's own 293 total say Democrat); Cheshire 18 "Rory Sherman"
  (Wikipedia) / "Rory Lovett" (the House Record) is Citizens Count's "Rory Lovett Sherman" (the House's spelling used);
  Strafford 19 "McIssac" in the House Record's roster, "McIsaac" in its seating list, Wikipedia and Citizens Count;
  Coos 3 "Michael Ouellett" (House Record) is the sitting Mike Ouellet; Merrimack 25 "Thibualt" is Wikipedia's typo.
  Wikipedia's Senate District 19 table repeats District 17's (Howard Pearl); its text and Citizens Count give Regina
  Birdsell. Totals: House 293 D, 106 R, 1 I (the House Record's county totals and Wikipedia's infobox; Hillsborough 16 and
  the other recounts were done by November 24), Senate 15 D, 9 R (NHPR, AP: 15-9). `contacts.py`'s `sitting()` (on GitHub)
  writes contacts_2027.json from it while the 2027 legislators file still lists the last court (`next_court()` returns
  None): returning members keep their letter in the district and the last contacts' PersonID, email, phone and page
  (seated.merge() and its same_member(): the same name, else the same last name with given names that agree, not the
  last name alone, since Hillsborough 1 had both Tom and Tim Mannion and Cheshire 8's Lucius Parshall is followed by
  Christine Parshall; since 2026-12-03 merge() itself checks this, so NH's own workaround was removed); 211
  new members (203 House, 8 Senate) have a name, seat and party only; the leaders are LEADERS_NEXT's (Simpson, Perkins
  Kwoka). `next_court()` takes over by itself once the General Court's file lists the new members.

**The law's date (2026-12-06).** Lines with their day written out ("Enacted in accordance with Article 44 ... without the signature of the governor June 26 2025", HB 81, entered June 27) take that day, for the governor's lines only; a law over a veto is dated by the override, not the "Enacted in accordance with Article 44 ... Chapter 338" line entered the next day (HB 1102 of 2026). Since 2026-12-06: 9 laws of 2024-26.

**Members.txt in UTF-16 (2026-12-15):** from Dec 14, 2026 the General Court's Members.txt comes as UTF-16 with a byte
order mark (408 members, the 2027-28 court). fetch.py read it as not the member file and kept the last copy every run, so
the site check's Freshness FAILed ("its download failed in every recent run"). fetch.py now decodes UTF-16 when the file
starts with the mark.
