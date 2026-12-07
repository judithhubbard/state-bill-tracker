# Delaware

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Delaware (built 2026-11-08):** `python3 states/de/fetch.py` reads
  legis.delaware.gov's own JSON and pages (no robots.txt; see its docstring) into data/de/<first year>/; `python3
  states/de/contacts.py` (every General Assembly; add it to states.json's run after fetch.py) builds the contacts. A page per
  two-year General Assembly (`YEARS = 2`; the 153rd is 2025-26): sessions run from the second Tuesday of January to June 30
  each year, bill numbers run through both years and bills stay alive until the General Assembly ends; the next one's
  members take office at the November election (fetch.py lists the 154th from then). `states/de/convert.py`: one record
  per bill; a substitute ("HS 1 for HB 457", even "SS 2 for SB 100") keeps the bill's number and gives it its title,
  synopsis, sponsors and roll calls. The original's history copies its substitutes' lines ("HS 1 for HB 449 - Passed By
  House ...") under the day they were copied, so the governor's action can show twice days apart (HS 2 for HB 168 of 2023-24:
  9/30/24 and 10/2/24): the substitute's own history is used, the original's copies only for a substitute never read, and
  lines are matched by `line_key()` (an amendment's vote "Amendment SA 1 to SS 2 - Passed By Senate ..." isn't the bill's).
  History wording: "Introduced and Assigned to X Committee in House"; "(Re-)Assigned to X" (the second house, or
  Appropriations/Finance); "Reported Out of Committee (X) in House with 7 Favorable, 7 On Its Merits, 1 Unfavorable" (a
  committee releases a bill when most members sign, any of the three: since 2026-12-06 a report of kind "R", its groups
  counted, "favorable: 8 members; on its merits: 1 member", not a vote; it read "9-0, all members present voted yes"); "Tabled in Committee" (`heldAction`); "Motion to Release Failed"; "Passed By House. Votes: 39
  YES 1 NO 1 ABSENT" (every passage is a roll call, matched member by member by short name within the house); "Defeated By
  ..." (with "Reason Taken" a motion); "Reconsidered in"/"Roll Call Rescinded in" undo the house's last vote; "Stricken";
  "Signed by Governor", "Enact w/o Sign by Governor", "Vetoed by Governor", "Veto Override Passed in House", "Enacted into
  Law", "Line-Item Veto - See Governor's Advisory #46". Passed both houses: both passed and, if the second adopted an
  amendment, the first passed it again. The list's status decides laws and vetoes too, and agrees bill for bill. Chapters
  (`Volume:Chapter` "85:341") number 1-N with none missing once the constitutional amendments, which get chapters too, are
  counted: 2023-24 (Volume 84) 524 laws + 7 amendment passages = chapters 1-531, 1 veto standing (HB 140, End of Life
  Options) and 1 overridden (HB 282); 2025-26 (Volume 85, to date) 539 laws + 11 amendment passages = 1-550, 4 vetoes standing
  (HB 393, SB 231, SB 279, HS 1 for HB 329) and 2 overridden (SB 63, SB 75). The records don't show when a bill is presented
  to the governor (often months after passing), so there's no stage 4 and no deadline estimate. Constitutional amendments
  are bills ("AN ACT PROPOSING ..." first passage, "AN ACT CONCURRING IN ..." second, two-thirds of each house's members in
  two General Assemblies), tagged "const", never the governor and never the voters: `STATE.amendmentFinal` reads the title,
  and `STATE.amendmentDone` (added 2026-11-08, read by tracker.html's pipeline counts, status line and odds line) replaces
  "went to the voters". Titles: the named act from the short title when it has one ("Fairness in Girls' Sports Act"), else
  the long title's "relating to" subject, put back in sentence case with the synopsis's spelling of names (`recase()`:
  three-capital-word phrases and acronyms only); the summary is the long title. "What it does" is the synopsis (the bill's
  own explanation, printed at its end, not part of the law). Seats "S:1".."S:21", "H:1".."H:41" (single-member, separate
  maps); a seat goes to the member who voted last in it, and members who left are "H?Parker Selby" (`seats()`); the member
  list has no party for Ronald Gray and Lyndon Yearick, taken from their pages' headings (`party_of()`). Contacts: members
  file, members' pages (Legislative Hall phone, email; a number three or more members list is labelled "Caucus office";
  former members' pages lose them), committees with chairs. Leaders (`LEADERS`): Speaker Melissa Minor-Brown, President Pro
  Tempore David Sokola (the Lieutenant Governor presides); the 154th chooses its own in January 2027. Governor Matt Meyer
  (D) since January 21, 2025; 10 days (Sundays excepted) after presentment, 30 after final adjournment (pocket veto);
  line-item vetoes on appropriations; override three-fifths of each house's members. The governor's phones and contact page
  are from governor.delaware.gov/contact/ (checked by program 2026-11-08, not by the owner). Places (`towns.py`, run once):
  cities, towns, Census-designated places and counties, separate Senate and House lists.
- **Committee agendas (2026-11-22):** `agendas()` in states/de/fetch.py (every full run, before the bills) reads the
  Committee Meetings page's grid (POST /json/CommitteeMeetings/GetUpcomingCommitteeMeetings; an empty body when nothing
  is scheduled) and, for each meeting from yesterday to three weeks ahead that isn't "Cancelled" (or postponed), its
  agenda (POST /json/MeetingNotice/GetCommitteeMeetingItems?committeeMeetingId=N: one request a meeting; items with a
  LegislationId and a display code "SB 311", "HS 1 for HB 457 w/ HA 1", which gives the bill's number; minutes and other
  items are left out), into data/de/<first year>/agendas.json for the meeting's Assembly ({"SB311": [["Senate
  Agriculture", "2026-05-20T11:00:00"]]}; times are local, "5/20/26 11:00 AM"). A joint meeting of a Senate and a House
  committee (SharedCommitteeName) names the committee each bill is assigned to. `agendas()` in convert.py keeps meetings
  from today on. Tested with past meetings in the same format (each committee page's GetCommitteePastMeetings grid,
  same fields as the upcoming grid): Senate Agriculture and House Judiciary in May and June 2026, 6 meetings, 16 bills,
  all matching 2025-26 records. The upcoming grid itself was empty on 2026-11-22, so its date format is assumed to be
  the past grid's (the run prints how many meeting times it didn't understand). A failed request keeps the last files.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** an amendment the second house adopted before its passage, with no repassage by the first (`changed`); Delaware has no conference committees. 1 in 2023-24 (HB 191), 1 in 2025-26 (HB 75: the Senate's SA 3, then stricken in the House).
- **Contacts after the 2026 election (checked 2026-11-30):** the 2025-26 page's seats go to the 153rd's members, and 13
  of them are now "Former" on legis.delaware.gov (their pages dropped phone and email), while the 154th's members
  (data/de/2027/members.json) already hold the seats: 12 of the 62 had no phone or email on their pages when last read
  (2026-11-24). (The "(302) 744-4114" once read as Fletcher-Dominguez's is the page footer's Legislative Hall
  reception line, not his.) Which members the current page should list between the election and January is the owner's call.
- **Caucus sites fill the gaps (2026-12-02, the contacts audit):** on 2026-12-02 legis.delaware.gov's pages still had
  no phone for 10 of the 154th's 62 members and no email for 9 (new members, and returning ones whose pages show the new
  Assembly's empty fields; Spiegelman's email was lost on GitHub when his page emptied, after the 153rd's contacts had
  been rebuilt from it). The four caucuses' own sites (housedems, housegop, senatedems, senategop .delaware.gov;
  robots.txt bars only /wp-admin) have a page per member, /members/<house|senate>-district-N/, with the member's state
  email ("Send me a Message") and the number listed for them ("Call this representative/senator/member": the Senate
  caucuses give each senator's own Legislative Hall line, the House caucuses their shared office line, which
  contacts.py labels "Caucus office"). fetch.py's `caucus_pages()` reads them weekly into data/de/caucus.json (61 of 62
  seats: the Senate Republicans' list leaves out Bryant Richardson, S:21; a page answering "Request Rejected", as
  Frisby's did once by hand, is skipped, not retried), and contacts.py fills a
  current member's missing email and adds the listed number when the last names match. Result: 62 of 62 with email and
  phone (before: 52 phones, 53 emails); 34 have only a caucus line.

- **Bills about one place (2026-12-01, states/places.py):** local charter acts, titled by subject only ("Elections"), take the town their long title names ("An act to amend the Charter of the Town of Selbyville relating to ..."; `DE_CHARTER`): 25 of 2023-26, all read. Delaware is in `LOOSE_STATES`.
- **Veto letters (2026-12-02):** states/de/vetoes_by_hand.json (states/letters.py's by_hand()) holds HB 500 of the 153rd
  (the FY2027 bond bill; $35 million for the Legislative Hall expansion line-item vetoed 2026-07-07), from the governor's
  statement on news.delaware.gov (/files/2026/07/HB-500-line-item-veto-statement_final.pdf). **Not entered, for the owner:**
  the other letters are Google Drive files (SB 63 and SB 75 of 2025, linked from news.delaware.gov/2025/08/28/
  governor-matt-meyer-vetoes-sb-63-and-sb-75/: drive.google.com/file/d/110L_KSp0BHBPc1cIurPwwCmGsW4ovQF-/view and
  drive.google.com/file/d/1aIj67cerQXFpZ1Kfqh1jvHCWR95JNorv/view), and Drive's robots.txt bars the file downloads
  ("Disallow: /" past /file/'s viewer page); the four vetoes of 2026-09-30 (HB 329, HB 393, SB 231, SB 279) and HB 140 of
  2024 (Carney) had no official copy found (news.delaware.gov's posts are press statements, not the letters; HB 282's of
  2024 is a statement on the override). Copy each letter's text into the file by hand (text, day, url, source).
- **SB 63 and SB 75 of 2025 (2026-12-02):** the governor's letters of 2025-08-28 (both vetoes overridden) copied by the owner
  from the Google Drive files (Drive's robots.txt bars programs) into states/de/vetoes_by_hand.json, reasons only.
- **Floor agendas (2026-12-02; fetch.py's `floor_agendas()`, convert.py's `agendas()`).** The Agenda Report for a day
  (legis.delaware.gov/Agenda/ReportDetail?date=20260512; no robots.txt) lists each house's agendas for that day ("House
  Consent Agenda K - 5.12.26", "House Revised Consent Agenda O"), each a table of bills ("HB 334", "SB 246 w/ SA 2", "HS 1
  for HB 390", read as its bill's record), then the committees' meeting notices (not read here). January to June, each run
  reads today's and the next two weekdays' reports (each again after 3 hours while its day is to come), into
  data/de/<first year>/floor.json. A bill on a consent agenda is a vote set for that day; on any other agenda "listed"
  (none seen yet). Measured on three reports of 2026 (April 29, May 12, June 16; read 2026-12-02, 3 requests): 13 of 13
  consent-agenda bills passed the House that day; April 29's had no agenda. How far ahead a report lists a day's agendas,
  and how regular agendas look, are unverified: check in January 2027.

- **Identical House and Senate bills (measured 2026-12-02; none):** Delaware files a bill once, with prime sponsors from
  both houses on it; the bill list names no companion, and a substitute ("HS 1 for HB 457") keeps its bill's number. No
  House and Senate bill of 2023-24 or 2025-26 share a synopsis (texts_<session>.json). Their short and long titles are
  the subject only ("An act to amend Title 21 ... relating to special license plates": 7 bills of 2023-24, all laws), and
  every same-long-title House/Senate pair read (19 of 2023-24, 13 of 2025-26) was two different bills (HB 352 / SB 98 of
  2025-26, two years' LLC Act amendments; HB 109 / SB 86 of 2023, two rules-of-the-road laws). Nothing to pair.
- **The members sitting today (2026-12-02):** the 154th General Assembly's members took office the day after the
  November 3, 2026 election (balance.py's TAKE_OFFICE_EARLY), and fetch.py already reads its member list (data/de/2027/
  members.json, no bills yet). contacts.py's `members_only()` writes it as contacts_2027.json (seats by district: no
  roll calls yet, and new members have no short name), which build_data.py's `seated()` makes the current members on
  the 153rd's page; the 153rd's bills keep contacts_2025.json. Member pages that show the new Assembly's empty fields
  take the same member's details from the last contacts (none had any). Read 2026-12-02: House 30 D, 11 R; Senate 15 D,
  6 R (as reported); 53 of 62 with email (9 with none on their pages yet: Mara Gorman, Shay Frisby and 5 more new
  members, and John Atkins, Jeffrey Spiegelman); 14 pages for members who left. No committees until the 154th names them.
- **Photos (2026-12-03):** legis.delaware.gov's pages show a placeholder for the 154th's members, so the caucuses' member
  pages give them: fetch.py's `caucus_page()` keeps the photo whose alt is the member's name (from the site's own
  /wp-content/ uploads) in caucus.json (pages read before photos were are read again once), and photos.py's
  `de_caucuses()` uses it for the member of that name. 43 of 62 before, 61 of 62 after (Rachel Krantz, H:6, has no caucus
  page yet).


## Speaking up at a hearing (2026-12-03)

fetch.py's comment_address() reads the written-comment address from each meeting's AgendaComments (each Senate committee's own, HouseCommitteeComment@delaware.gov for the House; none for minutes-only meetings) into the agenda entry's `{"email"}`; the bill panel shows "Or email the committee". The first download after this change fills it.


**Fiscal notes (2026-12-03).** `states/de/fiscal.py` links each bill's fiscal note by the Office of the Controller
General, from the bill page fetch.py already reads ("Fiscal Note/Fee Impact": "F/N (Complete) View PDF" ->
`https://legis.delaware.gov/json/BillDetail/GetPdfDocument?fileAttachmentId=<id>`): the live substitute's note when it
has one ("on House Substitute 1"), else the original's ("on the original bill", no headline, when a substitute without a
note holds its place); a fee impact statement (F/I, 29 Del. C. § 913: "Fee impact statement ›") only when there's no
fiscal note. "Not Required" and "Incomplete" link nothing and say nothing ("Not Required" is not "no cost"). Linked:
2023-24 185 of 785 bills, 2025-26 187 of 833. The headline reads the note's "Cost:" table (three fiscal years), only
when its columns are plain costs (none named; "Ongoing"/"Recurring/Operating" with "One-Time"; or a "Total" beside them;
not revenue, losses, local or school costs, named funds, GHIP or Medicaid) and every cell is a dollar figure or blank/-/
None/N/A: the same ongoing figure each year -> "Costs the state about $400,000 a year[, plus $2 million once]"; one year
only -> "... about $3,200 in fiscal 2027"; otherwise the years summed -> "... about $5.5 million over three years
(fiscal 2025–2027)"; all $0 -> "No cost to the state". Ranges, "Indeterminable" and revenue-only notes ("General Fund
Revenue Loss:") get the link alone. fetch.py's end (`fiscal.main()`, on GitHub only, 3 minutes an Assembly a run, 2 s
apart) reads each linked note once into data/de/<year>/fiscalnotes.json ({address: {"c", "b": the Cost block's lines}});
the job installs poppler-utils. Hand-check: 61 notes of 2023-26 fetched from here 3 s apart (legis.delaware.gov has no
robots.txt: the address redirects to its "not found" page): 24 headlines (about 40%), each summed by hand against the
note's table: 24 of 24 right.
- **Defeated with more yeas than nays (2026-12-06).** "Defeated By House. Votes: 22 YES 18 NO" (a bill needing three-fifths
  or two-thirds: HB 121 of 2023) carries vote[7] "F"; it read "House floor: 22–18" as if carried. Committee reports are
  "Released by committee and sent to the floor" (`STATE.committeeSent`), not "Approved".

- **Veto letters by hand (2026-12-07):** the five vetoes still without a letter (HB 140 of 2023-24; HB 329, HB 393,
  SB 231, SB 279 of 2026-09-30) are listed in notes/vetoes-by-hand.md.
- **HB 140 of 2023-24 (2026-12-07):** Gov. Carney's letter as printed on news.delaware.gov (Sep 20, 2024), in
  states/de/vetoes_by_hand.json with its credit line.
