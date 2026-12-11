# South Carolina

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **South Carolina (built 2026-11-13):** `python3 states/sc/fetch.py`
  reads scstatehouse.gov (server-built pages and roll-call PDFs; see its docstring) into data/sc/<first year>/; `python3
  states/sc/contacts.py` (every General Assembly; add it to states.json's run after fetch.py) builds the contacts;
  `states/sc/towns.py` was run once. A page per two-year General Assembly (`YEARS = 2`; the 126th is 2025-26): sessions from
  the second Tuesday of January to sine die, by law the second Thursday of May (`sineDie()`, `sessionEnds()`), with a sine
  die resolution bringing the houses back for vetoes, conference reports and the budget (June; August 2026). Bills carry
  over to the second year with the same numbers. General Bills and Joint Resolutions are shown (joint resolutions have the
  force of law and become Acts: most approve agencies' regulations), so laws match the Acts lists; concurrent resolutions
  and resolutions are left out, by the title (`kept()`: the bill search's kind called S 729 of 2025-26, "A CONCURRENT
  RESOLUTION ...", a General Bill). `states/sc/convert.py` reads the history (each line names its house except the
  governor's): "Referred to Committee on X" (a prefiled bill's referral repeats at introduction), "Committee report:
  Favorable [with amendment] X" (committees report favorably or not at all; no tallies, no "held"), "Polled out of
  committee X", "Recalled from Committee on X", "Introduced, read first time, placed on calendar without reference" /
  "placed on local & uncontested calendar"; local bills go to a county delegation ("Referred to Greenville Delegation",
  "Referred to delegation from Charleston"; narrow "place", topic "local", as are bills amending a local act that name their
  place: `P.narrow_kind()`). "Read second time" + "Roll call Yeas-105 Nays-0" is the main vote; "Read third time and sent to
  Senate" the passage; "Read third time and enrolled" (second house, unchanged) or "Concurred in Senate amendment and
  enrolled" / both houses' "Conference report (received and) adopted" / "Ordered enrolled for ratification" passed both
  houses; "Read third time and returned to House with amendments" needs the first house; "Second Reading Failed",
  "Rejected"; "Reconsidered vote whereby read third time" undoes a passage. "Ratified R 167" (both presiding officers
  sign) sends it to the governor: "Signed By Governor", "Vetoed by Governor", "Certain items vetoed by Governor" (the
  budget: a law, `itemVeto`), "Veto overridden [by originating body] Yeas-98 Nays-11" in each house (both needed: S 1166 of
  2023-24 only in the Senate, a veto that stands), "Veto sustained", "Veto tabled"; "Act No. 212" (`lawWord` "Act", numbered
  through the General Assembly). Totals (`python3 -m states.sc.convert`; laws match the Acts lists bill for bill, by the
  year of the law's last step): 2023 102 laws (incl. the ratifying act S 381), 4 vetoes (3 overridden; H 4413 stands),
  line items H 4300; 2024 147 laws + 1 amendment with an Act number (S 1126) = 148 Acts, 3 vetoes (H 4248 overridden; S 112
  and S 1166 stand), line items H 5100; 2025 94 laws, 3 vetoes (S 136 and S 623 overridden in 2026; H 3969 tabled, stands),
  line items H 4025; 2026 180 laws (incl. the ratifying act S 582), 6 vetoes (4 overridden; H 5164 and H 5182 stand), line
  items H 5126. No law without signature in 2023-26. Constitutional amendments are joint resolutions "PROPOSING AN
  AMENDMENT TO ... THE CONSTITUTION OF SOUTH CAROLINA" (`is_amendment()`): two-thirds of each house's members, ratified
  with "No signature required" and an Act number (never the governor; no `chapter`, stage 3), then the voters at the next
  general election (`amendmentOnce`, `ballotEvenYears`, `ballotLine()`); if they approve, the next General Assembly passes
  "AN ACT TO RATIFY AN AMENDMENT ..." (also without the governor), shown as a law ("Ratifying a constitutional amendment:
  ...", not tagged "const"). Only S 1126 of 2024 (voter qualifications) passed in 2023-26; S 582 of 2026 ratified it.
  Titles are the bill search's subject line ("Status Offenses"); the summary is the official title in sentence case
  (`sentence()`: counties, agencies and programs put back from `ALWAYS`); "What it does" is the title's "so as to ..."
  clauses as sentences (`purpose()`, "From the bill's official title."; none for budgets), unless House Research's
  Legislative Update has a summary (below). Floor votes member by member: each history roll call whose motion (from the
  session's vote list) is the bill's own (second and third readings, concurrence, conference reports, overrides; not
  amendments or motions), matched to members by "Last, First" within the house (`roll_code()`); codes N, E (excused), B (not
  voting, abstain, present). No committee votes. Seats "S:12", "H:71" (separate maps, 46 and 124); a seat goes to the member
  last named on a roll call in it (`seats()`); members who left are "H?Cox". Two traps in the member lists: a past General
  Assembly's lists have no parties (taken from another session's list or the member's page; 31 former members of the 125th
  have neither), and every list gives a member's district in the office they hold now, so `DISTRICT_FIX` corrects six members
  of the 2023-24 House (Ott 93, Leber 116, Elliott 22, Tedder 109, Jermaine Johnson 70, RJ May 88) and Wes Climer (Senate
  15, listed "5": his U.S. House district; his page says "U.S. Representative"), each checked against the member's home
  county and the districts the list leaves empty. Contacts: members' pages (Columbia office and phone, home or business
  phones, the page's contact form: the Legislature publishes no emails, so `form` and never `email`), committees with chairs
  (today's only; past sessions have none). Leaders: Speaker G. Murrell Smith, Jr.; President of the Senate Thomas C.
  Alexander (a senator; since 2019 the Lieutenant Governor doesn't preside); the House elected in November 2026 organizes in
  December. Governor Henry McMaster (R, term-limited): the governor elected in November 2026 takes office in January 2027
  (add to `GOVERNORS` and legislatures.json). 5 days (Sundays excepted) after ratification; a bill not returned becomes
  law, and after an adjournment the governor has until the second day of the next meeting; item vetoes on appropriations;
  override two-thirds of the members present. The governor's contact form and address are from governor.sc.gov (read by
  program 2026-11-13); the phone, (803) 734-2100, isn't on that page and hasn't been checked by the owner. Earlier General
  Assemblies linked by the same subject line and prime sponsor, or the same title without section numbers, or a subject
  one bill has in each (519 of 2025-26's; 15 read over, all the same bill). Places (`towns.py`): cities, towns,
  Census-designated places and counties, separate Senate and House lists.

- **Summaries from the Legislative Update (2026-11-22):** the House Research Staff's weekly Legislative Update, its
  issues on prefiled bills, bills the House passed and each year's Acts (www.scstatehouse.gov/reports/hupdate/session-126/
  <name>.htm, Word pages in Windows-1252, 1-7 MB; robots.txt bars only /images/, /jpeg/, /gif/, /dashboard/, /sys/) have a
  plain paragraph on each bill they cover. The Bill Summary Index (legislativeupdates.scstatehouse.gov/api/BillSummaryIndex/126,
  JSON, the public hupdate.php page's source; that host has no robots.txt) names each bill's issues and dates: 1,669 bills
  of 2025-26 in 35 issues on 2026-11-22. The 125th's index is empty, so 2023-24 has none. `states/sc/updates.py`, run by
  fetch.py for the two newest sessions: the index once a day, each issue once and again when the index dates it later than
  the copy (3 seconds apart), into data/sc/<year>/updates/; then each bill's summary (summaries.json): the Acts issue's
  first, else the latest issue's, passing over a short paragraph that only reports a step ("did not concur", "Conference
  Committee"). Parsing (`summaries_in()`): Word's paragraphs, inline tags dropped without a space (it splits words into
  spans), the contents and index left out; an entry is a heading ("H. 4641 No Kratom Sales To Minors ..." in Title Case,
  or the Acts issue's "Taxation of Watercraft (H. 3858, A. 109)") and its paragraphs to the next heading or section
  heading ("House Floor"); a paragraph Word split at a page break is joined; a weekly issue's opening step ("The House
  amended and adopted H. 3247.") is dropped. Two traps in the weekly issues: a heading placed before the end of the last
  bill's text (H. 4145's heading over a paragraph on H. 4755: when a later paragraph names the heading's bill, the ones
  before go back to the last entry), and a heading with a typo ("H. 5146" over "H. 5164"'s paragraph: an entry whose text
  never names its bill but opens naming another is dropped). Every summary kept opens naming its own bill or none (checked
  2026-11-22: 0 of 1,646). "From the House Research Staff's Legislative Update." 2025-26: 1,633 of 2,286 bills (71%, from
  0 plain summaries), 242 of 274 laws (the rest, mostly local bills, aren't in the index; the budget's H 5126 and H 5127
  open naming each other and are left out).
- **Committee agendas (2026-11-22):** `agendas()` in states/sc/fetch.py (the newest session, every run) reads each
  chamber's meeting schedule a week a request (/meetings?chamber=H&selecteddate=<Monday>, this week and the next three:
  8 requests), keeps the meetings from yesterday to three weeks ahead (not "CANCELED", not the floor sessions named
  "House"/"Senate"), takes the bills from each title's links ("Senate Judiciary Subcommittee on S.362 , S.631": the name
  without the "on ..." part), and for a committee meeting whose title names none reads its agenda PDF
  (/agendas/126h15874.pdf, Word-made; pdftotext: "H. 5043", "S. 655"), once per revision (agendas_read.json keeps what
  each named, by meeting id and revisions text). Only numbers in the session's bills.json count. A meeting on both
  chambers' schedules (the same id: Education Oversight, Judicial Merit Selection) keeps its own name; others are
  prefixed "House"/"Senate". Into data/sc/<first year>/agendas.json, `{"H3013": [["House Judiciary Domestic Relations,
  Business & Probate Laws Subcommittee", "2026-02-10T10:30:00"]]}`; `agendas()` in convert.py keeps today's and later.
  Meetings are posted about a week ahead ("Meeting added on ..." 4-10 days before). "Upon adjournment of the Senate" has
  no clock time (T00:00:00). robots.txt bars only /images/, /jpeg/, /gif/, /dashboard/, /sys/. Tested 2026-11-22 as if
  on February 10, 2026 (three days: 58 meetings, 28 agenda PDFs, 59 bills, all matching records). Needs pdftotext on the
  runner for the PDFs (without it, title links only). In session a first run may read 50-100 agenda PDFs (about a second
  each), later runs only changed ones.
- **The next session's bills (2026-11-22):** the bill search's session list offers the next General Assembly (127, 2027-28) once it has prefiled bills (not yet on 2026-11-22: session=127 answers "An error has occurred loading the bill results"); `sessions()` reads it daily. A session offered before it has a bill gets no folder (`read_bills()` writes no empty bills.json, and `main()` reads nothing else of it: agendas, members' pages and roll calls go to the newest session with bills), and one not convened (`begun()`) never holds South Carolina off the site.
  **Characters (2026-12-11):** the pages are UTF-8 (the header says so), but `request()` read them as cp1252, harmless while
  every title was plain ASCII; the 127th's prefiled titles hold curly quotes and non-breaking hyphens in section numbers
  ("SECTION 15‑51‑10"), so 78 texts of 2027 read "15â€‘51â€‘10" and "â€œHALO" (data_check's "wrongly decoded
  characters" FAIL). It now reads UTF-8 (cp1252 only for a page that isn't), and `text()` writes a non-breaking hyphen as
  "-", so section numbers search as elsewhere. Every bill is read again each run, so the saved titles mend themselves.
- **Veto messages (2026-11-22, read by OCR, the owner's decision):** `veto_letters()` in fetch.py reads the governor's list,
  governor.sc.gov/executive-branch/veto-messages, once a day into veto_letters.json (a link's text names the year and the bill,
  "2024- S. 112 Fraudulent Check Expungement", which puts it in a General Assembly), and each letter once, 2 s apart, at most
  8 minutes a run, into <first year>/vetoes/<S112>.json (states/letters.py's `scanned()`: the PDFs are scans, read by tesseract).
  The budget's line-item veto letters are left out (with a text layer, but their first pages are a speech about the budget,
  not the items' reasons). `veto_message()` in convert.py gives a veto that stands (stage 6) the letter from after "Dear Mr.
  Speaker ...:" to the closing, without the letterhead's footer, with a few SC slips fixed ("$.C." for "S.C.", "art. IH"),
  and only when the letter names its own bill ("R-70, H. 3969"); the page says it was read from a scan and links it. On
  2026-11-22 the list had 3 such letters for 2023-24's 3 standing vetoes (H 4413, S 112, S 1166) and 3 for 2025-26's
  (H 3969, H 5164, H 5182), plus overridden bills' letters (read, not shown). Quality (H 3969, S 112, H 5182 checked against
  the scans): clean typed letters; about one slip a letter, mostly in legal citations ("Article Til" for III).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's "Read third time and returned to House with amendments" (or "House amendment amended") with no "Concurred in ... amendment and enrolled" or conference report adopted by both since (`amended_by`); `conf` from "conference committee appointed", "Free conference powers" and one house's report. 12 in 2023-24 (5 in conference), 13 in 2025-26 (5); checked H 3728, H 4187, S 124 of 2023.
- **Identical bills as one record (2026-11-30, the owner: state by state, 49 of 50 read right):** `twins()` in convert.py
  (states/twins.py's same_words(), then choose() and merged()) pairs one House and one Senate bill of the General Assembly
  whose official titles ("A BILL TO AMEND THE SOUTH CAROLINA CODE OF LAWS ...", every section added or amended; spacing,
  case and punctuation aside) are the same word for word, the only two, introduced or prefiled within 60 days of each other.
  The other house filing the bill again months later (H 4802 of December 2025 for S 233 of January 2025; 5 of an earlier
  sample of 50 were such) is left apart: 24 in 2023-24, 21 in 2025-26. The Legislature's "Similar" links name the other bill
  in most pairs (about 9 in 10) but also link bills that only share a subject, so they aren't the test. 2023-24: 49 pairs;
  2025-26: 39 (1 left apart by choose(): both reached the governor with different results); bills 2,253 -> 2,204 and 2,286 ->
  2,247; laws (249, 274) and vetoes (3, 3) unchanged; the odds of becoming law 9.9% -> 10.1% and 11.2% -> 11.4%. A fresh
  sample of 50 read 2026-11-30 (25 a General Assembly: the widest gaps, the least alike subject lines, then random;
  scratchpad sample.py, seed 11): 50 the same proposal (H 3864 / S 263 of 2023, voir dire, 57 days apart with a prefile;
  H 4178 / S 683 the same day; S 1062 / H 5638 of 2026, both approving Regulation Document 5443; H 3501 / S 48, the ERA
  ratification). Known effect: a pair where each passed its own house is one record at stage 2 with both houses' passage
  (H 5144 / S 1160 of 2024; data_check's "both houses' passage and no mark" LOOK lists it).
- **The site dropped party labels (between 2026-11-13 and 11-30):** scstatehouse.gov's member list no longer shows "(R)"/"(D)"
  and member pages say only "Home County: LAURENS" (no "Republican - Laurens"), and re-read pages lose Columbia addresses and
  phones too. 18 members had no party on 2026-11-30 (data_check's "members with no party" failed the daily run). Party now
  falls back to states/sc/parties.json (by member code, from the pages as read on 2026-11-13: 175 members). Members seated
  after the change need another official source (the State Election Commission's results by district): notes/todo.md.
  **What it was (looked at again 2026-12-01):** not a redesign. Once the 127th General Assembly was elected (2026-11-03),
  the site's "Current" member list became the 127th's (session=127, 124 House members-elect and 46 senators), and it and
  the pages of everyone in it still show party, the Columbia office and phone ("(D)", "314C Blatt Bldg., Columbia, SC
  29201", "(803) 734-3004"; members-elect not yet given an office show the House's "P.O. Box 11867, Columbia, SC 29211" and
  no phone or message form). The 126th's list (session=126) and the pages of its 22 representatives and 2 senators not in
  the 127th (Lucas Atkinson, Wes Climer, Roger Nutt ...) are a past General Assembly's: names and districts only, "Home
  County: MARION", "House District 57". So a new General Assembly's members come with party and office from the site
  itself: fetch.py reads the list's party, office and phone (`read_member_lists()`, kept from the last copy once the list
  stops showing them) and each member's page; contacts.py takes the page's Columbia office, else the list's, else
  offices.json. Party: the list, another session's list, the page, then parties.json (`party_of()` in convert.py), then
  the Election Commission's records (below). The 127th will be a session folder once it has prefiled bills (December).
  **The State Election Commission's records (2026-12-01, states/sc/elections.py):** its Candidate Tracking
  (vrems.scvotes.sc.gov/Candidate/, linked from each election's page on scvotes.gov; no robots.txt) lists every general
  and special election's House and Senate candidates with party and status ("Elected"); read by the page's own JSON lists
  of elections and a POST of its search form, a second apart. states/sc/elections.json (in git) holds every general
  election from 2018 and special election from 2019 (23 elections, read 2026-12-01); later runs add to
  data/sc/elections.json, asking at most weekly and only when a member still has no party. A member's party is the
  winner's of the latest election for their seat whose last name is theirs (a seat alone never decides). Three traps:
  older special elections never marked the winner "Elected" (House District 97 of 2022: both general-election candidates
  "Active"; those seats keep their "Active" candidates and the name picks); a ballot party isn't a later switch (Lucas
  Atkinson won House District 57 as a Democrat in 2024; the site's page called him a Republican on 2026-11-13: the site
  comes first); and two other election sites can't be read: electionhistory.scvotes.gov's robots.txt bars ClaudeBot and
  other AI agents, and the results site (www.enr-scvotes.org, Clarity) answers every request with an AWS WAF challenge.
  It gave party to the 29 former members of the 125th that had none (Jerry Carter, Mia McLeod, Dick Harpootlian ...);
  checked against the members whose party the site gave: 140 of 2023-24's and 169 of 2025-26's agree, Atkinson in each
  doesn't.

- **Bills about one place (2026-12-01, states/places.py):** a local bill whose title names no place takes the county whose legislative delegation it was sent to (the record's `placeField`): 17 of 2023-26, all read; not when the title names another county (Florence-Darlington Technical College, sent to Darlington's).
- **Roll calls paused (2026-12-01):** robots.txt now also disallows /query, /votehistory and /pdfvotehistory.php (it barred only
  /images/, /jpeg/, /gif/, /dashboard/, /sys/ on 2026-11-22). fetch.py's `VOTES_PAUSED` skips the roll-call lists and PDFs;
  what's saved is kept and built. The request to the Legislative Services Agency (2026-12-01) is still pending.
- **Roll calls from the House and Senate Journals (2026-12-06, the owner's decision; states/sc/journals.py).** The
  Journals print every roll call with the members named, and robots.txt (re-read 2026-12-06: `User-Agent:*` bars /images/,
  /jpeg/, /gif/, /dashboard/, /sys/, /query, /votehistory, /pdfvotehistory.php; AhrefsBot and Riddler barred from
  everything; no crawl delay) allows them. A page a chamber a day, /sess126_2025-2026/hj26/20260304 (House) and /sj26/
  (Senate), ISO-8859-1 HTML, 100-500 KB, with Last-Modified (journals are corrected later: the Senate's of 2026-04-29 was
  last changed 2026-07-24). Days: every page the bills' histories link ("journal" in bills.json) and every day a history
  has a House or Senate line (the histories never linked the House's 2026-03-10, the budget's 62 roll calls, nor
  2026-05-19, 08-11, 08-25); a day with no journal answers 404 (prefiling dates: 7 in 2023-26) and is asked again daily
  for two weeks, then weekly for two months. Each page is read once and asked again with If-Modified-Since (304 costs
  nothing) when the time since the last check is a third of its age (3 to 180 days); 5 s apart, fetch.py's User-Agent,
  12 minutes a run for the newest General Assembly and 6 for the one before, on GitHub only (fetch.py's end). Raw pages
  are kept gzipped (data/sc/<year>/journals/, about 8 MB a General Assembly); `build()` parses changed pages (all of
  them when `VERSION` changes) into journal_votes.json. The first copy (2026-12-06, a branch run): 481 pages, 4,649 roll
  calls, about 45 minutes; later runs read a few pages.
  **Parsing (`parse()`).** The item is the last paragraph opening with the bill's link ("H. 3020 (Word version) --
  Reps. ..."; an Act "(R. 38, S. 367 (Word version)) --"; a veto "(R112, H.4902 (Word version)) --"), the House's
  heading over each item ("H. 4300--GENERAL APPROPRIATION BILL": the budget has no link), a Senate item without a link
  ("H. &nbsp; 3309--Reps. ..."), a Senate amendment's document name ("amendment (5100R024.JG.SS.DOCX)", "(SR-3309.
  CEM0012S)": the budget debate goes on after a concurrent resolution), or a veto taken up ("the veto of the Governor
  regarding S. 238"); a link inside other text (a proviso's "(S. 367)", "I inadvertently voted on H. 4300") isn't one.
  A roll call is "Yeas 105; Nays 0" (House) or "Ayes 42; Nays 1; Abstain 1" / "Present 1" (Senate), then each group's
  names in a `<pre>` of three columns (split at two spaces) and "Total--N". Layout traps, each fixed: a `<center>`
  holding two lines ("Ayes 44; Nays 0<br>AYES", "Total--17<br>NAYS", "NAYS<br>Total--0"), the printed page's anchors
  (`<a name="p28"><p></a>`) splitting a bill's paragraph, a `<pre>` with a `<p>` in every row (the House's 2026-08-25),
  names with no `<pre>` and no label ("Bright &nbsp; Fernandez" after the ayes' total: the nays), and the Senate's two
  Johnsons of 2023-24 as "Johnson, Kevin". A Joint Assembly's elections (both houses voting, printed in each journal)
  are marked `joint` and left out. What the vote was on (`motion()`): the question just before the names ("The question
  being the second reading of the Bill.", "Rep. X moved to table the amendment.", not one already settled "which was
  agreed to") and the sentence after them ("So, the Bill was read the second time ...", "The House refused to agree to
  the Senate Amendments"); `own` marks second and third readings, passage, concurrence, conference reports, vetoes and
  "the Bill was rejected". A sitting past midnight is the day before's journal (the House on S. 474, 2023-05-16).
  **Members.** Surnames, with initials where two share one ("G. M. Smith", "J. L. Johnson", "B. Newton"), matched to the
  session's member lists by surname and the initials of the given names or nickname (`journal_candidates()`); two who fit
  ("Mitchell" before Dianne Mitchell sat) by who was sitting that day (`spans()`: first and last day each member is named
  on a roll call, the saved PDFs' and the journals'). Every name of 2023-26 maps to one member. The Journals name only
  yeas, nays and (Senate) abstentions: the converter gives the other members sitting that day "E" when the day's journal
  grants them a leave of absence ("The SPEAKER granted Rep. B. J. COX a leave of absence for the day", "Senator
  REICHENBACH was granted a leave of absence for the balance of the day"; not the mover), else "B", as floor_votes()
  read the PDFs' NOT VOTING; a House member's letter "ABSTENTION FROM VOTING" (S.C. Code 8-13-700, signed with the
  district) makes "B" on that bill.
  **The converter.** A history roll-call line ("Roll call Yeas-105 Nays-0", "Veto overridden Ayes-36 Nays-6") with a saved
  /votehistory roll call keeps it; else `journal_match()` takes the journal's roll call of that day and house (the linked
  page, else the day's, else the day before's) on the same bill, the bill's own motion and the same tally.
  `SC_JOURNALS_ONLY=1` builds every floor vote from the journals (a test).
  **Checked against the saved /votehistory roll calls (2026-12-06, `python3 -m states.sc.journals compare 2025`):**
  2023-24: 2,193 of 2,202 found in the journals (same day, house, tally and bill); 2025-26: 2,000 of 2,005: 4,193 of
  4,207 (99.7%). The 14 not found (journals.UNMATCHED_OK) are the journal putting the vote under another bill (S. 408 of
  2024-05-01 and H. 4559 of 2024-03-27 in the House, debated after another item with no new heading; Senate roll calls on
  bills read together), another tally (S. 581 of 2023: 35-5, the PDF 36-5; H. 4624's cloture of 2024: 23-16, the PDF
  26-13), or no such roll call (H. 4247 of 2025-05-07). Of the matched, every yea and nay is the same but in 19 roll
  calls (journals.KNOWN): the House Journal of 2024-04-09, 04-10 and 04-16 prints a blank where Tiffany Spann-Wilder,
  sworn in April 9, voted (its yeas one name short of the tally), and two Senate conference reports name different
  senators as not voting (S. 399 of 2023, S. 688 of 2026). The rest differ only in who didn't vote and why (2,637 roll
  calls identical member by member, 1,537 differing that way): the Senate's PDFs left out senators present who didn't vote
  (Tom Fernandez, 86 roll calls) and marked as excused absences the journal never mentions (Larry Grooms on 2026-04-23,
  114 roll calls), and a leave "for the balance of the day" granted after some roll calls makes "E" for the earlier ones
  too. Motions: the journal's `own` and the PDF list's bill motions agree on 4,187 of 4,193. The site's floor votes built
  from the journals alone: 868 of 871 of 2023-24's and 885 of 888 of 2025-26's (99.7%), the noes the same on all but one.
- **House floor calendar (2026-12-02; fetch.py's `house_calendars()`, convert.py's `agendas()`).** The House posts a
  calendar page for each session day, /sess126_2025-2026/hcal26/20260304 (robots.txt bars only /images/, /dashboard/,
  /sys/, /query, /votehistory ...), titled "House Calendar for 3/4/2026", with sections ("SECOND READING STATEWIDE
  UNCONTESTED BILLS", "THIRD READING ...", "INTERRUPTED DEBATE", "SENATE AMENDMENTS ON", "SECOND READING STATEWIDE
  CONTESTED BILLS" ...) and each bill as "H. 5060 ( Word version)-- Rep. ...". January to June, each run asks for today's
  and the next two weekdays' (a page not posted yet answers 404; each read again after 3 hours while its day is to
  come), into data/sc/<year>/house_calendar.json. Every bill in a reading, debate, amendment, conference or veto section
  is "listed" for that day; a bill whose debate was adjourned to a later day ("(Debate adjourned until Tue., Mar. 24,
  2026--...)") is left out. Measured on two calendars of 2026 (February 10 and March 4; read 2026-12-02, 2 requests),
  against the records' House steps: 15 of 30 (50%) that day, 57% by the next; second reading uncontested 6 of 14,
  contested 5 of 7, third reading 0 of 3, interrupted debate 0 of 4 (a small sample). The Senate's calendar (/scal26/)
  isn't read: contested bills stay on it for months (4 of 37 in the survey).
- **The members sitting today (2026-12-02):** the House's terms begin the Monday after the general election (S.C. Const.
  art. III, sec. 10: November 9, 2026). fetch.py now reads a General Assembly's member lists once its members sit, before
  its first bill (`seated()`; data/sc/2027/members_H.json, members_S.json, no bills.json, so it isn't a session to
  convert), and the member pages of its members; contacts.py's `sitting_sessions()` writes contacts_2027.json, which
  build_data.py's `seated()` makes the current members on the 126th's page (its bills keep contacts_2025.json). Read
  2026-12-02: House 45 D, 79 R; Senate 12 D, 34 R (as reported); 151 of 170 with a message form and 152 with a phone (the
  new members not yet given an office have only the House's P.O. Box); 16 pages for members who left.

- **Hearing video (2026-12-03; fetch.py's `agendas()` and `video_backfill()`, convert.py's `videos()`):** the meeting
  schedules agendas() reads (/meetings?chamber=H&selecteddate=...) give each recorded meeting an "Archive Broadcast"
  (`archive_stream(15809, '1')`, which opens /video/archives.php?key=15809&part=1: the meeting's own id). agendas() now
  reads last week's page too and keeps each committee meeting's bills (title links or agenda PDF) while it's on the
  schedule, then its archive link once posted, in <year>/videos.json ({meeting id: [when, name, [bills], url]});
  `video_backfill()` reads the session's earlier weeks (January to June of both years, about 100 pages) and the agenda PDF
  of each recorded committee meeting whose title names no bill, 20 weeks and 60 PDFs a run (videos_weeks.json keeps the
  weeks done). A bill is linked to the meetings whose agenda named it (not every listed bill is taken up: the agenda,
  as New Jersey's). The video RSS feeds (rest.scstatehouse.gov/api/v1/rss/house/video) aren't used: their titles
  ("E.P.W. Higher Education Subcommittee") and keys don't match the schedule's. Tested on the first weeks of 2025
  (28 recorded meetings with bills in five House weeks). Floor sessions aren't linked (whole days).
**Fiscal impact statements (2026-12-03; states/sc/fiscal.py, notes/fiscal-notes-survey.md).** "What it costs" links the
newest statement of the Revenue and Fiscal Affairs Office (link "Fiscal impact statement ›"). Each bill's "Fiscal Impact
Statement History" page (/fiscalimpact.php?type=BILL&session=126&bill_number=3047) lists its statements newest first,
as PDFs named for the version (/sess126_2025-2026/fiscalimpactstatements/H3047 2025-01-14 introduced.pdf; "amended",
"signed", "updated" ...). There's no session list (the folder answers 403; rfa.sc.gov's own search stops at 2021-22),
and bills.json's "fiscal" flag (the bill search's "View Fiscal Impact" link) misses most: 7 of 10 unflagged bills with
long histories had one. So fetch.py's end (`fiscal.main()`, never holding the run) reads every General Bill and Joint
Resolution's list, 2 s apart (robots.txt, re-read 2026-12-03, bars neither address and sets no crawl delay), 6 minutes
a run for the newest session and 3 for the one before, flagged bills and long histories first; a list is read again
when the bill's history grows, or every two weeks in the newest session while the bill moved in the last 120 days; each
statement once. data/sc/<year>/fiscal_list.json and fiscalnotes.json. A first copy of both sessions (about 4,500 lists
and 1,500 statements) takes about 30 runs; a branch test read 262 lists, all with a statement (the flagged ones first);
random samples suggest about a third of bills have one. The headline reads the newest version's block of the
"Explanation of Fiscal Impact": "No cost to the state" when State Revenue and the local sections are all "N/A" and State
Expenditure is "N/A" or says there's no expenditure (fiscal) impact, with no hedge (undetermined, may, could, depend,
up to, however, a range ...) in a sentence about money in it or the summary; "Costs the state's general fund about $X a
year" from one recurring General Fund figure ("will result in an increase in General Fund expenditures of $1,800,000
annually") with State Revenue "N/A" and no hedge, none seen yet (H 3529 of 2025, the survey's example, is held back by
"may not begin until funding ... is appropriated"); the version beside the line from the statement's own heading ("as
amended by the Senate"). Everything else gets the link alone: 31 of 262 statements in the test (12%; 5 of 21 in a
random sample). Hand-checked 2026-12-03: 23 headlines against the statements themselves (17 read here, 6 more fetched
after the second test run), all right.

## Special sessions (2026-12-10)

None with bills of its own. South Carolina's extra sessions (June 2023's; the one Governor McMaster called on redistricting, May 2026) use
the two-year session's own files and go on with its bill numbers (H 5740 and on, June to August 2026), so their bills are
the session's and aren't marked.
