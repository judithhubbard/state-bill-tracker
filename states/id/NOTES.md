# Idaho

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Idaho (built 2026-11-08):** `python3 states/id/fetch.py` reads
  legislature.idaho.gov's pages (no API; see its docstring) into data/id/<year>/; `python3 states/id/contacts.py` (every
  year) builds the contacts. A page a year (`YEARS = 1`): the two-year Legislature (the 68th is 2025-26) meets once a year,
  from the second Monday of January to late March or April, and bills die at each adjournment (the second year's numbers
  carry on: 2026's House bills from H0501); laws, deadlines and the governor's actions are yearly. Bills are "H3", "S1023",
  "HJR4" (`official()` pads them back: "H0003"). `states/id/convert.py` reads each bill page's history, whose lines don't
  name the house: the bill is followed ("Received from the House ...", "Returned from the Senate ..." move it before the
  line; "Title apvd - to Senate", "Signed by President; returned to House", "Transmitted to Senate" after it), and a roll
  call's size (70 or 35) settles it. "Introduced, read first time, referred to JRA for Printing" is the print hearing's
  formality (a committee voted to introduce it); "Reported Printed and Referred to X" is the referral; budget bills from
  JFAC go straight to the floor ("Reported Printed; Filed for Second Reading"); members' personal bills are "Filed in the
  Office of the Chief Clerk" and go nowhere. "Reported out of Committee with Do Pass Recommendation", "... to 14th Order for
  amendment" (Senate) and "... Recommend place on General Orders" (House) are approvals; "Reported out without
  recommendation, as amended" is the Committee of the Whole, not a committee. "PASSED - 56-11-3" (ayes, nays, absent) with
  AYES/NAYS/Absent lists by surname; "FAILED" ends a bill unless "Motion to reconsider - PASSED" (`endedNote()`, as North
  Dakota's). Passed both houses: enrolled ("to JRA for Enrolling", "referred to enrolling"), or the second house passed it
  unamended, or the first concurred and passed it again (Idaho re-passes the engrossed bill after concurring). Governor's
  lines carry their own date ("Reported Signed by Governor on April 4, 2025", "Delivered to Governor at 3:04 p.m. on ...").
  Laws and vetoes also come from the list page's Enacted Legislation table and vetoed list, which agree with the histories
  bill for bill: 2024 330 laws (chapters 1-330), 2 vetoes; 2025 340 laws (one with line-item vetoes, H 482), 1 veto (S 1023,
  override failed in the Senate); 2026 344 laws, 4 vetoes; no veto was overridden. Joint resolutions (HJR/SJR) propose
  constitutional amendments: two-thirds of each house's members, then the voters (`amendmentOnce`); they go to the
  Secretary of State, never the governor (2024 HJR 5; 2025 HJR 4 and HJR 6). Sponsors (2026-11-22): nearly every bill is a committee's
  ("House State Affairs Committee"); the member who asked is named only in the Statement of Purpose's "Contact:" section
  ("Representative Jordan Redman", one a line, a phone under some; sometimes several, sometimes agency staff: "Bryan
  Nickels", "Office of Administrative Hearings"; titles after a comma: "Senator Ben Toews, Majority Caucus Chair").
  `texts.contacts()` reads them from sop/<key>.txt and `member_named()` in convert.py matches each to the year's members
  (roster(): the title's house and surname, the first name too when two share a surname or there's no title; "Ted Hill"
  = 2024's "Edward H. Hill"; "Steve" = "Steven"; also "Josh Tanner (14)", the surname alone "Den Hartog", surname first
  "Bernt Treg", "Bruce D.Skaug"). Members the year's committee pages leave out, the Speaker (on no committee) and members
  who left during the year (the pages are read later), come from that year's and the year before's contacts files
  (`_served()`; 2026-11-22: Speaker Moyle on 70 statements of 2023-25, Sen. Abby Lee, Reps. Kevin Andrus, Todd Achilles,
  Sue Chew). Left unmatched: a typo ("Senator Carl Berjke", 2023) and "Representative Tanner" (two, 2025). The first in the bill's own house is its sponsor, through the committee (vers' `via`:
  "Jordan Redman, through the House Health and Welfare Committee"), others there are sponsors too (primes, counted as
  sponsors on legislators' pages and in sponsor_class()); members of the other house named (usually who carries it
  there) are shown ("with Sen. Tammy Nichols", `with`), not counted; untitled names are kept only when they're a
  member's full name. A statement naming no member leaves the committee as sponsor ("for Rep. X" when it names only one
  of the other house: S 1276 of 2024). Floor sponsors ("Floor sponsor - Ehardt", "Sponsors - Boyle & Shirts") are
  resolved to members of the house acting (`resolver()`) and shown as "Floor sponsors: Barbara Ehardt (House) and Carl
  J. Bjerke (Senate)" (`floor`); they aren't counted as sponsorships (a floor sponsor carries a bill the committee
  already sent out; counting them would credit leaders and chairs with most of the year's bills). build_data.py's
  `sponsor_extra()` writes via/with/floor after the version's link (every other state writes nothing there). In 38
  statements read on 2026-11-22 (7 a year on the owner's computer, 18 more fetched by hand) every titled name matched;
  the whole count per year is data_check.py's LOOK line ("N of M statements name a member of the bill's house"; FAIL
  when under 60% of 50 or more, or when titled names match no member). The personal bills ("by RUBEL", ~20 a year)
  keep their named member. Titles are the list's short
  titles with abbreviations spelled out (`ABBREV`: "Approp, ITS, add'l" -> "Appropriation, ITS, additional"); the summary
  is the one-line description; "What it does" is the bill's Statement of Purpose, written for its sponsor
  ("From the sponsor's statement of purpose."; sponsors' statements kept, the owner's decision 2026-11-14), from
  /wp-content/uploads/sessioninfo/<year>/legislation/H0003SOP.pdf: only the purpose, without the fiscal note, contact or
  disclaimer, cut at 2,500 characters (`states/id/texts.py`). fetch.py's `statements()` reads each once (pdftotext; sop/
  and sop.json) and, while a year is live, asks again with If-Modified-Since when the bill's status changes (sponsors
  revise them in place); a missing one is an HTML page with status 200 (checked for "%PDF"). The first copy (about
  2,100) takes about 50 minutes; statements never mark Idaho incomplete. Roll-call
  names: "Crane(12)" (district), "Mr. Speaker" (Moyle), and substitutes written with both names, in a different order in
  each house: the House puts the member first ("Hill(Brown)": Brown sits for Hill), the Senate the substitute first
  ("Coho(Lenney)"); a name on that year's lists decides (`resolver()`). Members come from each year's committee pages
  (party by column; no House seat letter: past years take the current member's seat A/B where they still hold it, else
  the one left) and, for the latest year, the current member list; members not on a year's committee pages (the Speaker
  serves on none) take a current member's seat when it's free; members who left are "H?Achilles" (2024: Chew, Lee, Dixon,
  Nash; 2025: Achilles, Andrus). Each district elects a senator and two representatives: seats "S:12", "H:12a" (seat A),
  "H:12b"; one district list for both houses (`towns.py`: cities, communities and counties, "Boise City city" as "Boise
  city"). Topics from committees (`COMMITTEE_TOPICS`) and words in the subject heading and title. Earlier years linked by
  identical short title, one bill in each year, never appropriations or laws. Governor 5 days (Sundays excepted) in
  session, 10 days (Sundays excepted) after adjournment; no pocket veto; override two-thirds of the members present (each
  year's last floor day is in `STATE.dated`: add each year's). The governor's phone and contact page are from
  gov.idaho.gov/contact/ (checked by program 2026-11-08, not by the owner). Leaders from the member list (Speaker Mike
  Moyle, President Pro Tempore Kelly Anthon); the 69th Legislature's organizational session re-elected both on 2026-12-03 (Idaho Capital Sun / East
  Idaho News, 2026-12-04), so no `LEADERS_NEXT`.
- **Committee agendas (2026-11-22):** `agendas()` in states/id/fetch.py (every full run, after the members) reads the
  House and Senate Committee Agendas pages (/sessioninfo/agenda/hagenda/ and sagenda/; robots.txt allows them: it bars
  only the committee calendar's action~ views) for links to the agenda PDFs, named by day, committee and time
  ("/wp-content/uploads/sessioninfo/2026/standingcommittees/260309_hjud_0130PM-Agenda.pdf",
  "260311_hjud_other_meet_time-Agenda.pdf"; "no_meeting" files skipped). When those pages link none during January to
  April it reads each standing committee's page instead (about 25 requests), whose meeting lists link the same files.
  Each PDF dated yesterday to three weeks ahead is read every run (amended agendas keep the file name: "AMENDED AGENDA
  #2") with pdftotext: the heading gives the committee ("HOUSE JUDICIARY, RULES & ADMINISTRATION COMMITTEE" -> "House
  Judiciary, Rules and Administration", the converter's wording), the time ("1:30 P.M. or Upon Adjournment") and the day;
  the SUBJECT column's "H 681", "S 1296", "HJR 4" are the bills ("RS 33000", a draft at its print hearing, isn't one
  yet). Into data/id/<this year>/agendas.json; `agendas()` in convert.py keeps meetings from today on. Tested on the
  2026 committee pages saved here (HJUD, SSTA) with their agenda PDFs for March 9-11, 2026: 4 agendas, 16 bills, all
  matching 2026 records. Untested: what the two agendas pages look like during a session (on 2026-11-22 they say "No
  agendas currently available"); if they don't link the PDFs the committee pages are read instead. A failed request
  keeps the last file; without pdftotext it's skipped.
- **The next session (2026-11-22):** Idaho lists no bills before the session (/sessioninfo/2027/legislation/ answered 404 on 2026-11-22); 2027 is read from January 1 (the window's new year) and appears once its list has a bill, from about January 12, 2027. The current year's missing bill pages never hold Idaho back (`never_downloaded()`: one a run missed is read the next run).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** "Returned from the Senate Amended" (`second_amended`) with no concurrence and repassage (H 263 of 2025 concurred but wasn't passed again: counted). 1 in 2024, 2 in 2025, 2 in 2026 (no conference committees); checked H 263, S 1076 of 2025, S 1247 of 2026.
- **Veto letters (2026-12-02):** states/id/vetoes.py reads each year's Vetoes page (legislature.idaho.gov/sessioninfo/<Y>/vetoes/;
  allowed) for its letters (/wp-content/uploads/sessioninfo/2026/legislation/H0674-VetoLtr.pdf, S1359E1-...), scans read
  once by OCR (states/letters.py's scanned(); tesseract is installed by the download job) into data/id/vetoes/<Y>/<H674>.json.
  Kept: the reasons, after the formula "within the time prescribed by law, the same having arrived in the Office of the
  Governor ..." and before "Sincerely"; the letterhead's footer dropped, bullets kept as "• " lines. The current year's page
  is read daily to June, then weekly; earlier years monthly. 2023 3 letters (H 133, H 314, S 1194), 2024 2 of 2, 2025 1 of 1
  (H 482's line-item veto has no letter on the page), 2026 4 of 4.

- **Committee votes by member, from the minutes (2026-12-02; notes/committee-votes-survey.md):** Idaho's committees vote by
  voice unless a member asks for a roll call; the minutes then name each vote. fetch.py's `minutes()` saves each standing
  committee's cumulative minutes PDF (/wp-content/uploads/sessioninfo/<year>/standingcommittees/<CODE>min.pdf, linked from
  the committee page; robots.txt allows /wp-content/uploads/; the file names are the committee's own, "SJ&Rmin.pdf" for the
  page SJR) as text in data/id/<year>/minutes/<CODE>.txt, after the statements of purpose, at most once a day each while
  the year's session runs (If-Modified-Since), once after it. states/id/minutes.py reads them (the rules are in its
  docstring): the House's "Motion carried by a vote of 10 AYE, 4 NAY ... Voting in favor of the motion: Reps ..." and the
  Senate's "Senators ... voted aye. Senators ... voted nay. The motion failed."; only motions on a bill's own question
  (to the floor with a do-pass recommendation, General Orders / the 14th Order, without recommendation; against: hold,
  table, file, do not pass, turned round and kept only when they carried); a substitute that failed is left out (the vote
  after it decides); RS printing, HCR/SCR/memorials, rules dockets and appointments aren't bills here. The result is the
  minutes' carried/failed. Names are surnames, matched to the committee's members on the year's committee page ("Crane
  (13)" by district; a one-letter misspelling, "Binham", to the one member it fits), then the house, then the converter's
  resolver (members since gone: "H?Stone"); a House vote keeps names only when they add up to its tally, a Senate vote
  (no tally) only when every name is a seated member. convert.py's `committee_rolls()` adds them as kind "C" votes.
  Tested 2026-12-02 on the files read from this computer (8 requests): 2025 House Judiciary and Senate State Affairs, 22
  votes, all named (34 recorded votes; the rest were failed substitutes, concurrent resolutions or RS printings), checked
  by hand against the text (H 7: hold failed 6-8, then do pass 10-4; H 88 8-7; S 1075 held 5-4, shown 4-5 against); 2026
  six committees (Judiciary both houses, House State Affairs and Education, Senate Education and Health and Welfare), 42
  votes, all named. Two 2026 votes whose motion the minutes word otherwise (HJR 7 of 2026 in House State Affairs) are
  missed. The other committees' files come with the next GitHub run. `python3 test/data_check.py id`: 0 FAIL.
- **House third reading calendar (2026-12-02; fetch.py's `third_reading()`, convert.py's `agendas()`).** The House's
  Third Reading Calendar is one fixed PDF rewritten each legislative day,
  legislature.idaho.gov/wp-content/uploads/sessioninfo/agenda/hcal3PrinterFriendly.pdf (robots.txt bars only
  /committee-calendar/action~* and /wp-admin/): "HOUSE THIRD READING CALENDAR / 81st LEGISLATIVE DAY   April 02, 2026",
  then each measure opening a line ("S 1254   Redman(3)   by HEALTH AND WELFARE COMMITTEE -"). January to April, one
  request a run, into data/id/<year>/floor.json {day: [bills]}; every bill on it is "listed" for its day (bills are often
  held a day by unanimous consent: the survey's one archived day, March 19, 2025, had about 7 of 23 voted that day). The
  copy still posted on 2026-12-02 (April 2, 2026, the session's last calendar) had 2 bills, both voted that day. The
  Senate's calendar answered 404 at the analogous address (scal3PrinterFriendly.pdf): not read.
- **Identical House and Senate bills: measured, none to pair (2026-12-02).** The record names no companion (no field, no
  history line), and Idaho's bills are printed by committees from routing slips (RS numbers), one bill per slip: members
  don't file the same bill in both houses. Measured on the converter's records: one House and one Senate bill whose short
  titles are the only two alike, 6 in 2024, 4 in 2025, 4 in 2026, and whose statements of purpose ("summary") are the only
  two alike, 13, 7 and 4. Read: different bills on one subject (H 731 / S 1372 of 2024, the Department of Agriculture's
  original appropriation and its trailer, both laws; H 206 / S 1159 of 2025, S 1159 amending H 206), so nothing is paired.
- **The members elected in 2026 (2026-12-02):** they took office December 1 (Idaho Const. art. III, sec. 3), but
  /house/membership/ and /senate/membership/ answer 404 on GitHub's runs since mid-November ("H members: unreadable; kept
  the last copy"; the copy is of 2026-11-16, the 2025-26 members) and 518 from the owner's computer. **Found 2026-12-02:**
  the site was redesigned (the Internet Archive's copies): the lists are now /house/house-membership/ and
  /senate/senate-membership/, a card per member (name, district, seat, leadership title, a page "legislators/2026-joe-
  alfieri/"; no party or contacts), and on December 1 they still listed the 2025-26 members (61-9 in the House).
  fetch.py's `roster_pages()` reads them weekly into members/roster.json with the year their pages name;
  `election_results()` reads the Secretary of State's official results (results.voteidaho.gov's own data address,
  /results/public/api/elections/id/nov2026/data; no robots.txt; "isOfficialResults": true, published 2026-11-23) into
  members/elected_2026.json: all 105 seats' winners and parties, 28-7 and 56-14 (as states/elected_2026.json). contacts.py's
  `sitting()` writes contacts_2027.json from them (build_data.py's seated() makes it the members in office): the roster's
  names once it lists 2027, returning members' name, id, phones, email and address from contacts_2026 (states/seated.py's
  `merge()`; 88 of 105), the 17 new members a name, seat and party only. members() still reads the old addresses (the
  2026 contacts and committees); point it at the new pages once a member page's format is seen (they couldn't be read
  from here).
  **The new members' contact forms (2026-12-09):** the lists now hold the 2027 Legislature (105 cards, photos under
  sessioninfo/2027/directory/), but each card's page is now a short code ("legislators/3cosi6/", no year), so
  roster_pages() read 0 members and never saved roster.json on GitHub. It now takes the year from the card's photo
  when the address has none (105 members, year 2027, checked on the saved lists). A member's page ("2027 Anita Janis")
  shows the district, phones (home, "Statehouse (208) 332-1174 (Session Only)") and a "Contact Representative Janis"
  form that sends to the member's Legislature address (in the form's hidden fields only, not shown on the page). In
  `sitting()` every seat's page is now its roster page (the old /legislators/membership/2026/id<n> addresses answer
  404), and a member with no email in the last contacts (the 18 members elected in 2026) gets that page as the
  contact form: 18 with no email or form before, 0 after (checked on GitHub's data with the saved lists). Their
  phones are still missing (18); the member pages have them, if wanted.
- **Photos (2026-12-03):** the House and Senate membership pages already list the members elected in November, each card
  with its photo (/wp-content/uploads/sessioninfo/2027/directory/Moyle43.jpg), name, district and seat: photos.py's
  `id_membership()` (weekly), used only for the member of that name ("Debra Geyer" and "Nathan Roberts" on the cards: the
  nickname list now knows Debbie and Nate). 84 of 105 before, 105 of 105 after.


## Speaking up at a hearing (2026-12-03)

The bill panel links the committee page's Testimony Registration tab (#hcode-tab-style2testimony-registration-remote-in-person), by code from the saved committee pages (convert.py's testimony_codes(): only pages with that tab; in 2026 none on HAGR, HAPP, HREV, HTRA, HWAY, JFAC, SFIN). Idaho residents; for or against without speaking, or in person, phone, Zoom or written.

**No budget or omnibus bill (2026-12-03, notes/todo.md item 16):** Idaho has no general appropriations bill: the Joint
Finance-Appropriations Committee writes one bill per agency ("Appropriation, Health and Welfare, medicaid, additional"),
its "maintenance" bill for a few large agencies and trailers ("Appropriation, OITS, trailer"), and policy bills aren't
bundled. So states/omnibus.py marks none, on purpose, and no bill is marked as having become law inside another.

- **2023's override shown as a veto (2026-12-03, docs/data-traps.md "A veto overridden later").** H 292 of 2023 (property
  tax relief) was vetoed March 27, 2023 and overridden by both houses (House 58-12, Senate 28-7; chapter 200), but showed
  vetoed: 2023's pages put the override's tally on the vote line itself ("House vote to override veto - PASSED - 58-12-0"),
  and `record()` read an override's tally only from the next line, as 2024-26's pages give it. The vote line's own tally
  now counts. 2023: 314 laws, 3 vetoes (was 313 / 4). The light years (2015-22) checked the same way from each vetoed
  bill's page (34 pages): every veto stood (S 1011 of 2015, S 1057 of 2017, H 135, H 214 and S 1136 of 2021, S 1381 of
  2022 failed in the Senate; H 501 of 2018 in the House).
- **Failed votes with more yeas than nays (2026-12-06).** A joint resolution's "46-23 (it needed two-thirds)" and a failed
  veto override carry vote[7] "F"; the override names itself, "Senate floor: failed to override the veto · 20–14" (S 1023
  of 2025 read "Senate overrode the veto · 20–14").
