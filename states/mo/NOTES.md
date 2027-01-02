# Missouri

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Missouri (built 2026-11-13):** `python3 states/mo/fetch.py` reads the
  House's XML exports (documents.house.mo.gov, Crawl-delay 20; house.mo.gov bars "?" addresses and isn't read) and the
  Senate's website (see its docstring) into data/mo/<year>/; `python3 states/mo/contacts.py` (add it to states.json's run
  after fetch.py) builds the contacts; `states/mo/towns.py` was run once. A page a year (`YEARS = 1`): the session opens the
  first Wednesday after the first Monday of January, no bill passes after 6 p.m. on the first Friday after the second
  Monday in May (`lastBillDay()`, `sessionEnds()`), it ends May 30; the veto session is the first Wednesday after the second
  Monday in September (`vetoSession()`). Concurrent and simple resolutions are left out. House bills
  (HB, HJR) come from the House's export, which carries every action in both houses with committee and floor tallies;
  Senate bills (SB, SJR) from the Senate's bill page and "All Actions" list (newest first, no tallies; the House's tallies on
  Senate bills only when the bill is in its SenateActList.xml, about half). Trap: each year's House folder also holds the
  previous year's appropriation bills under their old numbers (2024's HB 1-20 are 2023's budget bills) with nothing but
  "Message Received from the Governor, pursuant to Article IV, Section 27" (spending restrictions, not vetoes): `stub()`
  skips them, and the line is kept as written elsewhere. `states/mo/convert.py` (`walk_house_xml()`, `walk_senate_page()`
  into one `Walk`): House bills go from a standing committee to one of the House's Rules committees ("Rules -
  Administrative", "- Legislative", "- Regulatory Oversight"), which votes again; bills that cost money to Fiscal Review
  (House) / Fiscal Oversight (Senate): all shown as committees, the first standing committee is `firstComms`. "Voted Do
  Pass" is the committee's vote, a step of its own (since 2026-12-02, below); "Reported Do Pass" the report that may
  follow, with the House committee's tally; "Perfected" is the
  first floor vote (voice), "Third Read and Passed" the passage; "House Adopts" / "S concurs" agree to the other house's
  changes (the House's tally then is its repassage), conference reports need both houses; "Truly Agreed To and Finally
  Passed" is passed both houses (it happens only after the last vote; 0 bills passed both and weren't sent). A bill combined
  into another (a House file's SubstitutedBy, the Senate's "Bill Combined w/SCS SBs 3 & 5": lead is the first number) gets
  "Combined into HB 594" and stops. Governor: "Approved by Governor" / "Signed by Governor" (law), "Vetoed in Part by
  Governor" (a law with items vetoed: the 12 budget bills each year), "Governor took no action, sent to Secretary of
  State/Article III, Sec. 31" (law without signature: SB 751 of 2024), "Letter of approval" (kept as written), "Failed to
  Pass over Veto" (an item-veto override that failed). No bill was vetoed outright in 2024-2026 ("Vetoed" lines are read
  but none exist). Laws match the Senate's "Truly Agreed To and Finally Passed" lists (BillStatus/TATFP?year=) bill for bill
  (checked 2026-11-13): 2024 44 (29 HB, 15 SB), 2025 64 (37, 27; the governor's 2025 action list agrees), 2026 96 (58, 38).
  Constitutional amendments are joint resolutions: a majority of each house's members, then the voters at the next general
  election or a special election the governor calls (`amendmentOnce`, `ballotEvenYears`, `ballotLine()`); never the
  governor ("Delivered to Secretary of State"): 2024 SJR 71, SJR 78; 2025 HJR 23, HJR 73; 2026 HJR 173, SJR 87, SJR 95.
  Votes: senators member by member from the Senate Journal's text (`senate_rolls()`: "was read the 3rd time and passed by
  the following vote", the bill from the last abbreviated reference before it, "HBs 737 and 486"; conference reports and
  concurrences found too), matched to the passage by day and bill: 313 of 317 Senate passages (2024 61 of 64, 2025 106 of
  107, 2026 all 146; the rest are on journal days not downloaded, 2024-04-17 and 2025-04-22); every list adds up to the
  journal's printed totals. Names are "Brown (16)" (district) or a surname matched to the year's roster (Senate bill list
  sponsors with districts, the House's conferee entries with district 200+n, today's senators); 2024's journals write "Brown
  (16th Dist.)" and sometimes run two names together with one space ("Bernskoetter Brattin", `senate_seats()`). House
  journals: representatives member by member since 2026-11-22 (`house_rolls()`; fetch.py had downloaded the House
  Journal PDFs all along, from documents.house.mo.gov, whose robots.txt sets only a 20-second crawl delay, but the
  converter never read them, so House floor votes showed tallies without names). Each roll call ("AYES: 102" then names in
  columns, "Jones 12" where two share a surname, "Mr. Speaker"; NOES, PRESENT, ABSENT WITH LEAVE, VACANCIES) is used only
  when its names add up to the printed totals, and is matched to the passage by day, bill and the export's ayes and noes:
  2023 182 of 189 House passages, 2024 124 of 144, 2025 176 of 192, 2026 205 of 213; no name failed to match a seat
  (`house_seat()`: the year's member files, else the bills' sponsors and co-sponsors with districts). Committee
  tallies are the House's; committee votes by member since 2026-11-22 (below). "What it does" is the Senate's bill summary of a Senate bill's current version ("From the Missouri
  Senate's summary of the bill's current version (SS SCS SB 3)."): cross-references ("These provisions are identical to
  ...") and the analyst's name dropped, capitals headings in sentence case, "Current law ..." openings led by the "This act"
  sentence; House bills have none (the House's summaries, house/summaries/, weren't downloaded yet: about a third of laws
  have a summary). Titles: the official one-line description ("Modifies provisions relating to county officials"); the short
  title ("COUNTY OFFICIALS", House bills) as the summary line. Topics from committees (`COMMITTEE_TOPICS`), the House's subject
  index (`SUBJECT_TOPICS`) and title words. Earlier years linked by the same description and sponsor (one bill each),
  never laws or appropriations. Contacts: representatives from each year's member files (emails, Capitol phones, leadership;
  past years' files have no phones or emails), senators from members/senate.json (today's: the "Email the Senator" contact
  form, no emails; past senators who left are names only, without party); House committees from CommitteeList.xml, Senate's
  from committees.json. Leaders: Speaker Jonathan Patterson, President Pro Tem Cindy O'Laughlin (the General Assembly
  elected in November 2026 organizes in January 2027). Governor Mike Kehoe (R, since January 13, 2025; before him Mike
  Parson): 15 days, or 45 days from May 30 for bills delivered at the end (`govDeadline()`), else law without signature;
  item vetoes on appropriations; override two-thirds of each house's members (23, 109). The governor's phone and contact
  page are from governor.mo.gov/contact-us (checked by program 2026-11-13, not by the owner). Places (`towns.py`): cities,
  towns, villages, Census-designated places and counties, separate Senate (34) and House (163) lists; St. Louis city once.

- **Committee hearings (2026-11-22):** `agendas()` in states/mo/fetch.py, run after both houses' work, writes
  data/mo/<year>/agendas.json ({"SB1617": [["Senate Education", "2026-02-24T08:00:00"]], "HB1607": [["House Emerging
  Issues", "2026-01-20T16:30:00"]]}), which convert.py's `agendas()` returns as it is. Two sources, both official:
  the Senate's hearing schedule, www.senate.mo.gov/hearingsschedule/hrings.htm (one request a run; robots.txt bars only
  /Trade/ and /DistrictWebApps/), HTML blocks between <hr /> lines: "Committee: <a>Education, Senator Rick Brattin,
  Chairman</a>" (-> "Senate Education"; "Joint Committee on X" -> "Joint X"), "Date: Tuesday, February 24" (no year:
  the nearest to today), "Time: 8:00am" ("10:30 a.m. or Upon Adjournment of ..." reads as 10:30), the bills heard as
  links ("SB 1617", "HCS HBs 1826, 2560, 2349 & 2194": every number; `bills_named()`) and the "Executive Session:" list
  ("SB 1653, 1194<br>SB 1404", up to the first note line); a block headed "Hearing Canceled: ..." is left out. The House:
  no request, since its exports already carry each bill's hearings (<Hearings> in house/bills/<HB>.xml and, for
  Senate bills in House committees, in SenateActList.xml: CommitteeName, NoticeDate, NoticeTime, or AltTime "4:30 PM or
  upon adjournment" when NoticeTime is midnight), read again when the bill's LastTimeRun changes (house.mo.gov's own
  hearing pages are barred: Crawl-delay 120, and "?" addresses). Today to three weeks ahead. When the Senate page can't
  be read, the last file's Senate hearings are kept. Tested on Wayback Machine copies of hrings.htm (2026-02-24: 17
  hearings, 2026-04-16: 10, 3 of them canceled) with the copied 2026 House exports, today set to each day: 450 and 204
  bills, all matching records but one concurrent resolution (SCR 21, now left out); live on 2026-11-22: "no hearings
  scheduled". Untested live: a session-time hrings.htm read by this code, and whether a House XML's LastTimeRun changes
  as soon as a hearing is added (if not, House hearings show up late).
- **House floor calendars (2026-11-22, states/floorcal.py):** no new download. Each House Journal fetch.py already saves
  (journals/house/jrnNNN.txt.gz) ends with the HOUSE CALENDAR for the next day; `house_calendar()` in convert.py keeps the
  bills under "... FOR THIRD READING" (and "- CONSENT"), "HOUSE BILLS WITH SENATE AMENDMENTS" and conference committee
  reports, not perfection, second reading, the informal calendars, concurrent resolutions or "BILLS IN CONFERENCE". A
  combined substitute ("HCS HBs 2120 & 1698") counts for its first bill. Shown as "On the House calendar <day>"
  (`"listed"`: 55% had a vote that day or the next). The journal arrives once a bill's action points to it, so about a day
  ahead or less. Tested on the journals of March 24 and April 29, 2026 (22 bills, all records' numbers). The Senate's daily
  calendar (senate.mo.gov/<yy>info/pdf-cal/cal.htm, only the current day's) isn't read yet.
- **Committee votes by member (2026-11-22).** robots.txt, re-read 2026-11-22: documents.house.mo.gov "User-agent: * /
  Crawl-delay: 20"; www.senate.mo.gov "User-agent: * / Disallow: /Trade/ / Disallow: /DistrictWebApps/"; house.mo.gov's
  answered 404 that day (earlier notes: Crawl-delay 120 and every "?" address barred; not read). **House:** the House
  Journal's "COMMITTEE REPORTS" print each report's vote member by member ("Mr. Speaker: Your Committee on Commerce, to
  which was referred HB 1664, HB 1610, HB 1645 and HB 2182, begs leave to report ... by the following vote: / Ayes (6):
  Casteel, Mansur, ... / Noes (1): Kimble / Absent (3): Butz, Gragg and Peters"; "Smith (46)" where two share a surname;
  Present, Absent with leave). fetch.py already reads every journal a bill's actions point to, and the "Reported Do Pass"
  actions point to these, so only convert.py changed: `house_committee_reports()` reads them (a report counts only when
  each group's names add up to its count), `find_committee_report()` ties one to an export tally by bill (any bill the
  report names: combined bills share it), within three days, with the same ayes, noes and present, the same committee
  first; ayes left out, present members coded "B". Tested on four journals (2025 jrn039; 2026 jrn027, jrn028, jrn037),
  through a web fetch service since the House journals aren't in the local copy: 204 of 204 reports read whole; 75 House
  committee votes of 2025 and 150 of 2026 matched; 5 reports matched none (three Consent and Procedure reports naming no
  bill; HB 953's Rules report of 2025-03-13 and HB 2776's of 2026-02-26, which the export doesn't list); every name tied
  to a seat. **Senate:** its journals print committee reports without votes, and its bill pages give no tallies, but each
  committee's minutes page (/Committees/CommitteeMinutes?year=2026&ID=160, linked from its committee page) lists "Bill
  Votes" reports, PDFs (/Committees/Reports/IndexReports?handler=BillVoteReport&year=2026&voteId=6&src=Votes&Type=): the
  committee, bill, executive session date and a grid of each member's YES, NO, ABSENT, ABSTAIN or PRESENT (then a Consent
  grid when one was taken; "Reconsidered Consent" reports are separate and not read). voteIds run through the year (1 to
  about 430 in 2026). fetch.py `committee_votes()` reads the minutes pages (daily in session, weekly otherwise for a live
  year, once for a past one) and each listed report once (senate/committee_votes/<voteId>.txt); convert.py's
  `senate_vote_report()` reads the first grid (each member's row must have exactly one X under a heading, else the report
  isn't used) and `Walk.senate_committee_vote()` adds it as a kind "C" vote tied to the bill's "Voted Do Pass S
  <committee>" line (else its report line), the same committee, from the two weeks before; a "Voted Do Not Pass" line takes
  a report with no more ayes than noes. Senate committee votes had no tallies before (none shown); on the four reports
  saved for testing (SB 1300 of 2024; SB 869, SB 1142, HB 1707 of 2026) all four became named votes. The first copy is
  about 1,300 reports for 2024-2026 at a second each, alongside the Senate's other work.
- **Summary line (2026-11-23):** the House's short description ("Gender transition procedures") is the summary line only
  when it says something the title doesn't (`repeats()` in states/lead_first.py: its words in order in the title, as in
  "Modifies provisions relating to gender transition procedures"); 907 of 2,494 (2024), 979 of 2,592 (2025) and 1,146 of
  3,055 (2026) were only the title again and are left out; no issue or trend match changed. Ones that add something
  ("Missouri national guard" for 'Establishes the "Defend the Guard Act"', "Withdrawn") stay.
- **No chapter numbers (2026-11-28):** Missouri's session laws are cited by year and bill ("L. 2025 H.B. 495"), not by
  chapter, so laws show none; data_check's chapters comparison has nothing to compare.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house adopted its own substitute or amendments and passed it (`w.changed`: "HCS, as amended, adopted", "SS adopted", "HA 1 ... adopted"; a house that "recedes" drops out) and it isn't truly agreed to and finally passed; `conf` from "refuses to concur/recede", "requests"/"grants" a conference, conferees, a report, after its passage. 8 in 2024 (none in conference), 10 in 2025 (5), 9 in 2026 (3): every such bill. Checked: SB 898 and SB 736 of 2024 (HCS adopted on the last days), SB 50 of 2025 (conferees).
- **Identical House and Senate bills as one record (2026-11-30, as Virginia's; states/twins.py's `pair_up()`).** The
  Senate's current bill summary ends with what the act matches: "This act is identical to HB 1075 (2025)." (also bills of
  earlier years, "similar to", "substantially similar to", and "These provisions are identical to ..." for parts: none of
  those pair; `summary_text()` drops these lines from "What it does"). `twins()` in convert.py pairs a Senate bill whose
  summary calls the whole act identical to one House bill of the same year, named by no other Senate bill: 55 pairs in
  2024, 52 in 2025, 77 in 2026 (one way: the House's summaries don't say). Nearly all both died: bills 2,494 -> 2,439,
  2,592 -> 2,540, 3,055 -> 2,978; laws (44, 64, 96) unchanged. The House's summaries often word it differently ("Modifies
  provisions relating to unlawful discriminatory employment practices" and "Civil remedies for unlawful discriminatory
  practices", HB 1145 / SB 717 of 2025: 8-10 a year share few words); the Senate's statement decides. The light history
  (2015-22) isn't paired: its files keep a 36-character description, not the summary.
- **Senators' page links (2026-11-30):** /Senators/Member/<district> answers 404 since the Senate's site changed, so every
  senator's link was broken; contacts.py now links /Senators/Member?id=<the Senate's member id>, the address the Senate's
  own list uses (fetch.py's `senators()` already reads it).
- **A batch rewrite of the House's files (2026-11-30):** since that morning the House's BillList gives every bill a new
  LastTimeRun at each export (all 2,037 of 2026 between 14:01 and 14:31 UTC), so every run found all of them "changed"
  and, reading in list order within its time, re-read the same first 146 every run. fetch.py's `house_files()` now treats
  nine in ten new stamps as a batch rewrite: it reads the bills read longest ago first and leaves those read in the last
  20 hours (`<kind>_read` times in the House state file), so each bill is read about once a day. A real change waits up to
  a day while the House rewrites everything; once its stamps mean something again, changed bills are read as before.

- **Older years left at the governor's desk, settled (2026-11-30):** 2015 HB 137, 2017 HB 1194 (law without signature), 2019 HB 612 (approved by the Lieutenant-Governor), from the House exports (by hand). states/mo/light.py's settle(), kept in states/mo/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

- **"Voted Do Pass" shown (2026-12-02, found by the daily accuracy check):** a committee's vote ("Voted Do Pass (H)",
  "HCS Voted Do Pass (H)", "SCS Voted Do Pass S Education Committee") was skipped on the theory that the report ("Reported
  Do Pass", "Reported from S ...") always follows. It often doesn't: about 160 Senate committee votes a year and 50-250
  House ones (246 in 2024) were never reported, so those bills showed no committee action after the hearing, and the
  accuracy check saw the source a step ahead. `Walk.vote_do_pass()` now adds "The X Committee voted do pass" on the vote's
  day and counts it as the committee's approval (commFate, firstComms); the bill stays "In committee" (stage 0) until it's
  reported, since a Missouri bill reaches the calendar only by the report. A report that follows adds "REPORTED" on its day
  and puts its tally on the vote's line; the House committee's vote is dated the vote's day (the journal report is still
  matched by the report's day). First committee approved (data_check's LOOK): 2023 29% -> 34%, 2024 16% -> 31%, 2025 24%
  -> 32%, 2026 24% -> 29%. The new LOOK "first committee's votes say the opposite of its report" lists SB 848 and SB 986 of
  2026: each failed in committee, the vote was reconsidered and then carried, and only the failed vote's Senate "Bill
  Votes" report is in the download.

- **Next year's prefiled bills and this year's contacts (2026-12-02, the daily data check's FAILs on contacts_2027.json
  and "S: 1 members with no party"):** once 2027's prefiling began, three things changed. (1) The House strips the
  Capitol phone, email and office from a year's member files once the next year's are up, so 2026's files (read again
  as this year's) had none: contacts_2026 and contacts_2027 (2027 had no member files of its own: fetch.py read members
  only for this year, and house_members() fell back to 2026's) gave 155 representatives no phone or email, and 2026's
  page lost its leaders and counties too (below). fetch.py now reads next year's member files as well, from December
  (`house_year()`: about 155 files, 20 seconds apart, once; read 2026-12-02 by hand: 271-001.xml has Jeff Farnan's
  phone, email and his 2027 office); `house_members()` in convert.py fills a member with no phone or email from the same
  district and last name in the nearest other year that has them, next year first (only in the year in office and the
  next; past years stay as published), and while next year's files are only partly downloaded takes the rest from this
  year's. (2) contacts.py treated only the newest year as "now", so 2026's list (still the legislature in office until
  January, which balance.py reads) gave Travis Fitzwater, who has left Senate District 10, as a name without a party
  ("S R23-D10-?1"), and dropped 2026's leaders, posts and counties; the year in office and next year are both "now"
  (District 10 vacant: "R23-D10 +1 vacant"). Checked on GitHub's copy of 2026-12-02: 188 legislators in each, 155 of 155
  representatives with email and phone. (3) The Senate lists 12 of 2027's prefiled bills (SB 4, SB 83, SB 162, SB 163 ...)
  with no description, on its list and on the bill's page alike (no text posted yet): the source's gap. list.json is
  read every run, so the titles come in as the Senate writes them; build_data.py gives the stand-in "(No title in the
  Legislature's records yet)" meanwhile, and data_check's "bills with no title" is a LOOK for a session not begun while
  they're a tenth of its bills or fewer.
- **Whole-bill vetoes checked (2026-12-02): the site is right.** The live site shows one whole veto in 2023-26 (SB 189 of
  2023, Parson's only 2023 veto apart from budget items, read in the Senate's veto session, senate.mo.gov/23info/pdf-jrnl/
  VDAY01.pdf) and none in 2024-26. The governor's Legislative Actions list (governor.mo.gov/actions/legislative-actions and
  /senate, filtered "Vetoed by Governor": `?field_action_target_id[1396]=1396&field_type_target_id[1386]=1386`, Senate type
  1381; robots.txt bars only Drupal paths) has no whole veto for the 2024, 2025 or 2026 regular or extraordinary sessions;
  "Vetoed in part" lists the appropriation bills. The press's "vetoes" of 2025 are line items in the budget bills (208 items,
  HB 2-13 and 17), which the site shows as laws with items vetoed. Messages: SB 189's is in that journal; the line-item
  letters are on governor.mo.gov (/media/pdf/hb-2008-veto-letter, hb-17-veto-letter-0, linked from that list), allowed, if
  line-item reasons are wanted on the budget laws.
- **Senate floor calendar (2026-12-02; convert.py's `senate_calendar()`).** No new download: each Senate Journal already
  saved (data/mo/<year>/journals/senate/DAYnn.txt.gz) ends with the SENATE CALENDAR for the next day ("FORTY-THIRD
  DAY—WEDNESDAY, APRIL 1, 2026"), printed in two columns ("SB 1658-Nurrenbern     SB 1686-McCreery"; "SS for SCS for SB
  878-Fitzwater"; "SBs 1066 & 1088-...": the first). Bills under the formal calendar's THIRD READING OF SENATE BILLS and
  SENATE BILLS WITH HOUSE AMENDMENTS are "listed" for that day; the same headings under the INFORMAL CALENDAR (bills
  laid over) aren't, nor perfection, second reading or HOUSE BILLS ON THIRD READING. Measured on 2026's 50 calendars,
  against the records' Senate steps: third reading of Senate bills 61 of 159 (38%) that day, 57% that day or the next;
  House amendments 18 of 40 (45%), 63%; House bills on third reading 7% (13% by the next day: they wait for weeks; left
  out). The journal arrives about with the day's actions, so the lead time is short; the Senate's own cal.htm (the
  calendar a session day ahead) stopped updating March 19, 2026: check in January 2027 whether it's kept current.

**Bills that became law inside a larger bill (2026-12-03; docs/features.md "Bills that passed inside a larger bill").**
Two official sources. (1) The bill's own line: a committee substitute for several bills ("Combined into SB 81 (SCS SBs
81 & 174)", "Combined into HB 974, which went on in its place") now counts in states/part_of.py's `LINE` (`combined
into`): SB 174 of 2025 "Passed as part of SB81", and while the lead is moving "Now part of HB1993". (2) The Senate's
summary of a truly agreed Senate bill names, after each provision, the bills it matches (states/mo/folded.py, the
profile's `part_of_cited()`): only a bill named whole ("This provision is identical to HB 141 (2025)"), of the law's
year; never "a provision in" / "provisions in" (and every bill after those words in the same list, "identical to HCS/HB
720 (2025) and provisions in SS#2/HB 419 (2025), SCS/HCS/HB 943 (2025), HCS/SS/SB 7 (2025)"), never one the summary also
calls a source of only part (SB 1421 of 2026 and HB 3068), never a substitute for several bills ("HCS/HBs 35, 1081 &
1016"), never "similar to"; only when the summary is of the version that passed (its version line is the page's Title,
LR number ending in T) and the bill became law; the cited bill's description must share a word with the provision.
2024: 25 cited (SB 754, the public safety bill, SB 872, SB 1359, SB 727), 2025: 85 (SB 348, the state designations bill,
42; SB 68 7; SB 150 6; SB 4 6), 2026: 19 (SB 1421 6). With the combined bills: 31, 97 and 28 bills passed as part of a
law. Read by hand, 11 of 11 right (SB 1411 -> SB 872, SB 857 -> SB 727, SB 746 -> SB 754 of 2024; HB 133 and HB 734 ->
SB 348, HB 454 -> SB 68, HB 32 -> SB 150, HB 476 -> SB 4, SB 629 -> SB 271 of 2025; SB 1008 -> SB 1421, HB 2716 -> SB
913, HB 2703 -> SB 953 of 2026), and HB 57 -> HB 974, HB 59 -> HB 145 (combined). Left out:
bills only part of which went in. **House laws and more (2026-12-10):** the House's own summaries name nothing, but the
Senate writes one of each truly agreed House bill too ("Senate Summaries on House Bills", /BillTracking/HouseBills/
SenateSummariesonHouseBills?year=2026&session=R, robots.txt allows it; fetch.py's `house_bill_summaries()`, about 30-60 a
year into senate/house_summaries/), read by the same rule. And a Senate bill that died whose own summary says the whole act
"is identical to provisions in the truly agreed to and finally passed SS#2/SCS/HB 199 (2025)" is in that law
(`whole_act()`). Stricter for both now: the version named must be the bill's current one (or a committee's substitute not
yet taken up), never a bill called whole after two provisions or "a provision in" anywhere else in the summary, never one
whose own summary is much longer than the provision's (HB 660 of 2025, a tax bill of a dozen parts, called identical to one
provision of HB 199). Passed as part of a law: 2023 96, 2024 38, 2025 159, 2026 77 (before: 2024-26 31, 97, 28).
Checked by the bills' texts (the share of the dead bill's six-word runs that are in the law's, 0.7 to 0.96 when right;
the low ones read): a first sample of 18 found 3 not in the law (HB 660 and HB 615 of 2025, SB 1543 of 2026), which the stricter
rules above now leave out; the other 15 were right, and all 10 of a fresh sample
after that (8 not in the first or laws themselves).
No asks
(`omnibusAsks`): bills are added on the floor, in the other house's substitute and in conference, not by one committee
(omnibus_comms() finds 5 or more from one committee only three times in 2024-26, a different committee each time); How's
"Omnibus bills" says how it works (`omnibusHow`). These marks have no day (the summary is dated by nothing), so no news.
- **"Excused from voting" and ex officio notes in roll calls (2026-12-03).** The Senate Journal's roll calls can end
  "Excused from voting—Senator Roberts—1" (a senator excused from one vote); `senate_rolls()` had no such group, so the
  line went into "Absent with leave" and its words became names ("None", "Excused from voting", "Senator Roberts"): HB 3,
  HB 11 and SB 542 of 2023 counted 35-36 senators of 34 (the data check's "ayes plus the members they name are more than
  the house's seats" LOOK). It's a group now, shown as not voting ("A"), like the House's PRESENT. The House's committee
  reports can end "*The following ex officio member was present: Perkins", which was read into the last name ("Pouche
  *The following ex officio ...", 22 names not tied to a seat in 2024-26); the groups now stop there. Left: 2023's
  "Thompson Rehder Washington" (one column gap too narrow) and 2025's "Perkins Laubinger", "Lewis Laubinger" (one each).
- **The House's final vote on a "Truly Agreed To and Finally Passed" line (2026-12-06).** HB 1696 of 2026: "House Adopts"
  (no tally), then "Truly Agreed To and Finally Passed" with the House's 139-3 roll call; the tally was dropped because a
  concurrence was that day. It's now that concurrence's vote ("The House passed it again, 139-3"). `source_checks()`
  FAILs a House roll call in the export on a bill's own question with no floor vote that day.
- **Extraordinary sessions (2026-12-10; docs/features.md):** `specials()` in fetch.py finds one by the Senate's bill list for it
  ("session=E1"; a request a day) and reads it into data/mo/2025-s1/, laid out as a year: the Senate's pages, and the House's
  zip (253 is 2025's first, 254 its second; the past-exports page) or live exports; convert.py's `specials()` shows them.
  2025's first (June): 9 House and 26 Senate bills and resolutions, three laws (SB 1, 3 and 4); second (September): 10 House
  ones, HB 1 (the congressional map) a law and HJR 3 (initiative petitions) sent to the voters. The House's exports list no
  other since 2022. While one is on, the Senate's hearing schedule (which doesn't say whose "SB 1") is left unread.

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

In the light files, from the House's past exports and the Senate's pages. Bills / laws: 2017 first 13/1 (HB 1) and second
26/1 (SB 5, abortion); September 2018 4/2; 2019 36/1; 2020 first 90/2 and second 7/1; 2021 13/1; 2022 42/2 (SB 3, the income
tax cut). May 2018's, which the houses called themselves, has no bills in either export, only the budget bills the House
site lists again. The House site's page codes are S1, S2; its "S1" of 2018 is that May session, so September's is "S2".
- **Old files that never come (2027-01-02):** the Senate answers some past years' committees and minutes with HTTP 500, and
  six of 2023's House summaries aren't PDFs. A year that is over asks for them again once a week (fetch.py's `waiting()`;
  the summaries after three failed runs), not every two hours; the last copies stay.
