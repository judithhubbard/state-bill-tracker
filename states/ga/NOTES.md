# Georgia

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Georgia (started 2026-10-31):** `python3 states/ga/fetch.py` reads the General Assembly's SOAP web services (plain
  HTTP; see the ga-data-sources memory): each regular session's legislation list (session ids in P.SESSION_IDS), each
  bill's detail (sponsors in order, committees, coded status history, floor votes) into data/ga/<year>/bills/, each
  floor vote member by member (votes/), members and committees. The first copy takes about an hour; the current
  session's bills are read again every run (no change feed). `states/ga/convert.py` decodes the status codes (the first
  letter is the house where the step happened; referrals don't name the committee: it's the bill's committee in that
  house). Agreeing to the other house's changes "As Amended" changes the bill again, disagreeing leads to conference, and
  a conference report needs both houses (`agreed()`; HB 196 of 2023-24). Laws are "Act 696" (`STATE.lawWord`). "What it
  does" is the House Daily Report's staff summary where there is one (below), else a lead quoted from the bill's text
  (billtext.py, below; the title's clauses then the summary), else the long title's "so as to ..." clauses (`purpose()`); no committee votes.
  Local legislation (one city or county) is narrow kind "place" ("For one city or county"), kept out of similar-bill
  matching. Bill pages are addressed by legislation id: a version's `link` (shared: build_data.py passes it, the page
  reads `v.link`). Two-year General Assemblies, 40-day sessions each year; each year's last day is in `STATE.dated`
  (add the new year's after its session). Governor 6 days in session, 40 after it. The Lieutenant Governor presides over
  the Senate (not a senator).
- **Veto messages (2026-11-22):** the governor posts one PDF a year on gov.georgia.gov, "Veto Messages and Signing
  Statement(s)" (robots.txt bars only /core/, /profiles/ and the like), linked from
  /executive-action/legislation/vetoed-legislation/<year> (2019-2022 pages end "-vetoed-legislation"; special sessions
  have their own pages, not read). fetch.py's `veto_messages()` reads the index, a year's page until the PDF is posted
  (after the governor's last day, in May), then the PDF once, into data/ga/vetoes/<year>.txt; convert.py's
  `veto_messages()` splits it at "VETO n" (each ends "I VETO HOUSE BILL 308.") and leaves the signing statements out.
  All 45 vetoes of 2023-26 matched on 2026-11-22 (2023: 14, 2024: 12, 2025: 7, 2026: 12). Shows after the next download.
- **Committee agendas (looked into 2026-11-22; none read):** the meeting schedule is only on www.legis.ga.gov, whose
- **House committee agendas, from the Daily Report (built 2026-11-22; `states/ga/daily.py`, run by fetch.py):** the House
  Budget & Research Office's Daily Report is a public PDF under www.legis.ga.gov/api/document/docs/default-source/
  house-budget-and-research-office-document-library/2026-daily-report/ld24_wed_feb_25_2026.pdf (no token: the document
  path answers anyone, as bill texts and floor calendars do), one per legislative day, posted that afternoon (the Internet
  Archive caught 2022's LD1 at 4 p.m.). Its last page, "Committee Meeting Schedule", lists the House's meetings of the next
  day (the days to the next legislative day after a long break: LD5 of 2026 listed Jan 20-23), each with time, room and,
  in 2026's reports, a link to its agenda PDF (284 of 321 meetings in 2026; 2025's reports had no links). Its first page
  says when the House meets next ("reconvene for its 25th Legislative Day on Thursday, February 26"), so the next report's
  name is known but for its spelling (2025: "thurs", "thur", "march", "feb_03" or "mar_3", and LD1-2 as
  "2025-daily-report-ld-1.pdf"; 2026: "thu", always two-digit days; 2025's folder was "daily-report-2025"). There's no
  listing: the office's page is drawn from the gated API, so names are tried, the last spelling first, at most 8 a run
  (4 once the folder is known), and a day's report not before noon. In a test walk from LD1 of 2026, all 40 reports were
  found with 51 requests. Agenda PDFs are read from the report's own links (their names are staff folders and free text:
  "Retirement/Higher Education Meeting Notice 03.05.26.pdf", "Juvenile Justice/Committee Agenda 3.5.2026.pdf" for Public
  and Community Health, so they can't be guessed), with pdftohtml -xml (which keeps each row's links and place on the
  page) and pdftotext; again every 6 hours until the meeting (agendas change). Each run: 0-4 report requests and one per
  upcoming agenda (about 5-20 in session), 2 seconds apart; nothing between mid-April and the second Monday of January.
  `agendas()` in convert.py: a bill named on an agenda gets ["House Ways & Means", "2026-03-05T13:00:00"]; a full
  committee's meeting whose agenda names no bills ("TBD", the Rules Committee's notices) or that has none is given to every
  bill now in that House committee with kind "meets" (as Mississippi's House); subcommittee meetings only name bills.
  Schedule names are matched to the bills' committees ignoring case, "&"/"and" and the report's typos ("PUBLIC SAFTEY",
  "JUDCIARY": difflib at 0.88); "CANCELED:" rows are dropped. Tested on 2026-03-04's report as of March 5: 16 meetings, 16
  agendas, 47 bills named, all records. Gaps: the Senate (no schedule outside the gated API; its press office announces
  only interim meetings), meetings on the first legislative day after a committee day (no report lists them: LD27's report
  lists March 5, a committee day, not LD28's March 6), and meetings or agendas added after the report.
  **From GitHub's runners, through a relay (2026-11-22, the owner's decision):** the check below found www.legis.ga.gov
  timing out from a runner on 2026-11-22, but a test from a Cloudflare Worker the same day fetched a Daily Report normally
  (200, 752 KB, 0.7 s, with the project's User-Agent): the block is GitHub's network, not Georgia refusing programs, and
  the documents are public. So this isn't a workaround of any Georgia restriction. `get()` in daily.py tries the server
  directly (10 seconds); when that fails and `GA_RELAY_URL` and `GA_RELAY_KEY` are set (GitHub secrets, passed by
  download.yml), it and the run's later requests go through the `state-ga-relay` Worker (ga_relay_worker/:
  GET /fetch?path=/api/document/... with the header X-Relay-Key), which fetches only paths under /api/document/ on
  www.legis.ga.gov (never /api/meetings, /api/schedule or the token endpoint; no other host; "." or ".." steps refused,
  encoded slashes allowed, since agenda links have them: "Ways%20and%20Means%2F2.26.26 ... Notice.pdf"), with the same
  User-Agent, one upstream request per call, still 2 seconds apart. Its own refusals carry X-Relay-Error and stop the run
  (`Unreachable`), as an unreachable server does; a run that can't connect either way keeps the last copy. Tested with
  `wrangler dev` on 2026-11-22: LD24's report (7 meetings, 52 summaries) and its Ways and Means agenda (7 bills) through
  the relay. The gated schedule is still never used.
  The Digital Library of Georgia (dlg.usg.edu, the University System's) archives the Daily Report too, months later (March
  2024's were there by June 2024; 2026-02-25's first seen in October): no use for upcoming meetings.
- **House floor calendar, from the Daily Report (2026-12-02):** the same report's "Next on the Floor" section is the
  House Rules Calendar for the next legislative day (the day its "reconvene" line names). daily.py's `next_floor()` keeps
  its bills ("HB 657" entries, from the heading to the next section's: "Today on the Floor", "Committee Actions",
  "Committee Meeting Schedule") as each report's "floor"; `agendas()` in convert.py gives them ["House floor", that day,
  "floor"], a vote set for that day, from today on. No new request. **Not measured or tested on a real report yet:** no
  report PDF is saved here, www.legis.ga.gov didn't answer from the owner's computer on 2026-12-02, and an Internet Archive
  copy wasn't fetched; the reader was tested on a made-up text in pdftotext -layout's shape (the entries' indent as
  `ENTRY`, which summaries() already reads in every section). To do in January 2027 (or with the backfill folder):
  `python3 states/ga/daily.py <report.pdf>` prints "next on the floor"; check it against the next day's House votes (the
  survey's Senate Rules Calendar check found 18 of 18 voted that day; the House's Rules Calendar is the same kind of list).
  Reports read before this change have no "floor" (only new ones do).
- **Summaries, from the Daily Report (2026-11-22):** each report has a staff "Bill Summary:" paragraph (several
  sentences, plain English) for every bill a House committee reported that day ("Committee Actions", House and Senate bills
  alike), every bill on the House floor ("Today on the Floor") and every bill on the next day's Rules Calendar. `summaries()`
  in daily.py reads them from pdftotext -layout: a summary runs from "Bill Summary:" to the entry's "Authored By:" (or the
  next entry or heading), skipping the running head and page number; a line indented differently after one ending a
  sentence starts a paragraph, and a word hyphenated at a line's end is joined. A bill in several reports keeps the latest
  report's summary (a committee substitute's, or the bill as the House passed it). The reports of 2025 and 2026 (all 80,
  LD1-40 each year, 109 requests 2 seconds apart, walked from each report's "reconvene" line) were read once from the
  owner's computer with `python3 states/ga/daily.py --backfill <pdf folder> 2025 2025 2026` into
  states/ga/summaries_2025.json (committed: GitHub's runners couldn't reach www.legis.ga.gov before the relay, above), {bill: [report date, file,
  summary]}; a second run with the same folder reads the saved PDFs, not the server. daily.py's runs also keep each new
  report's summaries in daily.json, and `staff_summaries()` in convert.py takes the later of the two. "What it does" is the
  summary ("From the House Budget and Research Office's Daily Report."), else the title's clauses as before. 2025-26: 1,219
  summaries (1,128 bills and amendments, 91 other resolutions left out), so 1,128 of 2,288 bills (49%, from 0) and all 708
  laws; 1 paragraph of 2,004 ends without punctuation. 2023-24 isn't read (its folder and spellings are untried; the same
  command with 2023 2024 would do it). The Senate publishes nothing like it outside the gated API. **Each new session:** run
  the backfill again after the session (or during it) from a computer that reaches www.legis.ga.gov, and commit the file.
- **"What it does" from the bill's text (2026-12-03; `states/ga/billtext.py`, run by fetch.py after daily.py):** for
  general bills and constitutional amendments the Daily Report never summarized (1,123 of 2025-26's, every one of
  2023-24's, 1,744; local bills left out: their official title says it all), a lead quoted from the bill's latest text,
  as Arkansas's (shared states/billtext_lead.py; no AI). The text is the PDF the Legislation service lists as the bill's
  LatestVersion (www.legis.ga.gov/api/legislation/document/20252026/245195; the server has no robots.txt: /robots.txt
  answers with the site's page), read through daily.py's `get()`: directly, else through the state-ga-relay Worker, which
  since 2026-12-03 also fetches /api/legislation/document/<8-digit library>/<version id> and nothing else under
  /api/legislation/ (until main's workers.yml uploads it, a run whose direct try fails gets the relay's 400 and stops
  reading texts for that run). 2 seconds apart, at most 10 minutes a run, the newest versions first; a bill is read again
  only when its latest version changes; kept in data/ga/<session>/leads.json ({"v": version id, "first": the bill's first
  version, "sections" or "ballot"}), so a rule change needs no download. About 2,870 texts in all: a day or so of runs.
  The text's layer has no underlining or striking (HB 1150 of 2026: "subsection (d.1) subsections (d.1) and (d.2)", the
  old and new wording run together), so a revised Code section is never quoted, only text new as a whole: "by adding a
  new Code section / article / chapter / subsection" (each Code section an article adds is its own; definitions sections
  skipped), "by revising Chapter 11, which is designated as reserved," (HB 16 of 2026), an added paragraph only when it's
  a rule of its own ("shall", "may"; not an exemption list's item, HB 1127), uncodified sections less Georgia's standing
  clauses ("All laws and parts of laws in conflict with this Act are repealed.", effective dates, short titles, "subject
  to appropriation", a homestead exemption's referendum), and an amendment's ballot question ("Shall the Constitution of
  Georgia be amended so as to ...?", or SR 56's "Shall property tax relief be provided ...?"; label "From the
  resolution's text ...: the question it puts to the voters."). convert.py shows the lead as "What it does" and the
  official title's clauses (`purpose()`) as the summary, as Alaska's long title; a lead that's boilerplate or only the
  caption's and the title's words again is left out. Measured 2026-12-03 on 151 random 2025-26 bills with only the title
  (scratchpad, seeds 5 and 11, read from the owner's computer, which reached www.legis.ga.gov that day): 78 leads (52%);
  the rest only revise existing sections. Read by hand against the text and title: 20 of 20 say what the bill does
  (HB 1017, HB 1041, HB 1044, HB 1102, HB 1376, HB 1441, HB 48, HB 757, HB 918, HB 959, HR 192, SB 296, SB 312, SB 326,
  SB 327, SB 371, SB 519, SB 573, SB 606, HB 1127 once its exemption item was dropped). Expected: about 1,690 of 2025-26's
  2,231 bills with more than the title (76%, from 50%), about 900 of 2023-24's 2,096 (from none). 2023-24's Daily
  Reports (`daily.py --backfill ... 2023 2024`) would add staff summaries for that session's bills that moved.
- **Committee agendas (looked into 2026-11-22, before the Daily Report was found):** the meeting schedule is only on www.legis.ga.gov, whose
  API (/api/meetings?startDate=...&endDate=...) answers 401 without a token that the site's script makes from a key
  hidden in its code (/api/authentication/token?key=<SHA-512 of an embedded secret>). That's a deliberate gate on
  automated access, so it isn't used (the owner's rule: don't work around a block). The SOAP web services
  (webservices.legis.ga.gov) have no meetings or agendas (Committees has only committees and members; no Meetings,
  Calendar, Schedule or Agenda service), and the old chamber sites (www.house.ga.gov, www.senate.ga.gov) don't answer.
  The gated schedule is still not used; the Daily Report (above) covers the House. Asking the web staff for API access or a feed would add the Senate. **Asked 2026-12-03** (the owner, to LegCounsel@legis.ga.gov, to forward to the website's staff; notes/data-requests.md).
  Checked again 2026-11-22 from a GitHub Actions runner (a throwaway workflow on a branch since deleted): www.house.ga.gov,
  www.senate.ga.gov (robots.txt and pages, http and https) and www.legis.ga.gov all timed out on connecting, so GitHub's
  runners can't reach any of them. The chamber sites are retired anyway: the Internet Archive shows www.house.ga.gov
  redirecting to www.legis.ga.gov/house since January 2025 and www.senate.ga.gov serving a bare IIS page in August 2026,
  then 404. No direct source is left.
  Open States (looked into 2026-11-22, not used: the owner's decision): its v3 /events had 6 Georgia meetings
  (November 17-23, 2026, interim study committees and Senate Urban Affairs), none with agenda items or bills; their
  source is www.legis.ga.gov/schedule/all, the same gated schedule. The API returns only recent and upcoming events
  (none before about November 2026 for any state tried, CA and NY included), and events carry no "created" time, so how
  far ahead meetings appear and how many name bills can only be learned by polling it during a session.
- **The next session's bills (2026-11-22):** from November of an even year `main()` also reads the next session once the Session service lists it (GetSessions; 2027-2028 not listed on 2026-11-22), one list request a run; its folder is made only when the list has an HB or SB (bills are prefiled after the general election), `sessions()` shows a session after the current one from its first bill (others need 100), and a session that hasn't convened (`begun()`: the second Monday of January) never marks Georgia incomplete.
- **Older years' "What it does" (2026-11-29):** the converter's texts_<session>.json (the long title's "so as to" clauses,
  purpose()) is now kept in the light files as `what` (states/LIGHT.md). The light records held only the short caption, so
  2015-2021 wait to be written again on GitHub (delete data/ga/light_2015/2017/2019/2021 in git, then `gh workflow run
  light-history.yml -f state=ga`).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** `differ_of()` (agreed()'s reading of the codes: a last passage "By Substitute" or "As Amended", or "Agreed ... Amend or Sub As Amended", with no plain agreement, recession, or report adopted by both); `conf` from "Conference Committee Appointed" and reports. 49 in 2023-24 (5 in conference), 51 in 2025-26 (0); checked HB 126, HB 273 ("CONCURRED" as amended by the House) of 2023, HB 182 of 2025.

- **Older years left at the governor's desk, settled (2026-11-30):** 2019: SB 7, neither signed nor vetoed (the governor's 2019 veto statements; by hand). states/ga/light.py's settle(), kept in states/ga/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

- **Bills about one place (2026-12-01, states/places.py):** 35 more local bills of 2023-26 placed, all read: judicial circuits from O.C.G.A. § 15-6-1 (`GA_CIRCUITS`: Rockdale, Gwinnett, Cobb, Flint = Henry, Alcovy, Conasauga), the official title's first clause (the record's `officialTitle`, from the bill's Summary: "Bryan County school district ad valorem taxes"), "Carrol County" and "St. Mary's" aliases, the City of Mulberry (Gwinnett, Ga. L. 2024, p. 3518; not in the Census table), bodies opening a title ("Warner Robins Convention and Visitors Bureau Authority Act", "Dalton Independent School System"). Left 14: regional authorities, "Macon Water Authority" (Macon County is another place), Chatham Area Transit.
- **Senate floor calendar (2026-12-02; daily.py's `senate_calendars()`, convert.py's `agendas()`).** The Senate's Rules
  Calendar is a text PDF on the same document path the Daily Report uses (so through the relay on GitHub), named by year
  and legislative day: /api/document/docs/default-source/senate-calendars/20252026/rules-calendar-2025-ld27.pdf, posted
  the evening before. The two houses count legislative days together, so the Daily Report's "reconvene for its 27th
  Legislative Day on ..." (st["next"]) gives both the file name and its day. Each run during the session (after the
  reports) asks for the next day's calendar and today's, one request each, again every 3 hours while the day is to come;
  every HB and SB on it is a vote set for that day (st["senate"] in daily.json). Measured only by the survey (2025's LD27,
  March 4, 2025, from an Internet Archive copy: all 18 bills voted that day); www.legis.ga.gov doesn't resolve from the
  owner's computer, so the file name's spelling for 2026-27 and the PDF's layout under pdftotext are unverified. Check in
  January 2027 that "daily report: Senate rules-calendar-..." lines appear in the run log.
- **Identical House and Senate bills as one record (2026-12-02):** members file the same bill in both houses, each drafted
  by Legislative Counsel under its own LC number, and the record names no companion (no field, no history line; LC
  numbers are never shared by an HB and an SB in 2023-26 except four reused drafts). `twins()` in convert.py: states/
  twins.py's `same_words()` on the official title (the API's Summary, "A BILL to be entitled an Act to amend Code Section
  40-2-85.1 ..., so as to ...": every Code section and what it does, as the bill now reads), the only two bills of one kind
  with it, introduced within 60 days (a year apart, HB 1416 of 2026 and SB 2 of 2025, both "exclude tips from taxation",
  stays two). Pairs: 60 of 2023-24 (two of them constitutional amendments, HR 303 / SR 189), 57 of 2025-26 (9 and 9 same
  titles a session apart left out). Every pair read (short titles side by side, outcomes): all the same proposal, in each
  house's caption style ("Donna's Law" is HB 903's do-not-sell list for firearms). Left apart by choose(): HB 78 (Act 63) /
  SB 23 (vetoed) and HB 129 (Act 251) / SB 59 (vetoed) of 2025: the governor signed one and vetoed the duplicate. Both
  laws: 2 and 3 pairs (local bills, the Crawford County court technology fees HB 781 / SB 345 and HB 785 / SB 344: two Acts
  each, "twinLaws"). A pair with a committee substitute (about half) is kept: the titles are the bill as it now reads, and
  every substituted pair's short titles read the same subject (HB 377 of 2025, substituted by the Senate, is SB 119's
  manufactured-homes bill in both).
- **The money step (2026-12-03, notes/todo.md item 19(a); states/ga/money.py, tracker.html's moneyAhead() and
  fundStep()):** the rules (O.C.G.A. in FindLaw's copy, current as of 2024): the governor's budget report within five days
  after the General Assembly organizes (§ 45-12-74), the amended and general budgets, both starting in the House; a
  retirement bill with a cost gets the state auditor's actuarial investigation, printed with the bill (§ 47-20-36), and
  takes effect only if "concurrently funded": for a system the state pays into, the first year's appropriations must
  include the amount it found, or the law is "null, void, and of no force and effect" (§ 47-20-50); a bill with a
  significant effect on revenue or spending gets a fiscal note from the state auditor and the Office of Planning and Budget
  (§ 28-5-42). The Appropriations Committees take little but the budget bills (2023-24: 21 referrals, 12 of them budget
  bills, the rest mostly constitutional amendments), so a referral says nothing; the bill's documents do (convert.py's
  `fiscal`: a version described "Actuarial Investigation", or "Fiscal Note" but not "Local Government Fiscal Note"; every
  retirement bill has an "Auditor's Certification", which isn't a cost). Measured: actuarial investigations 2023-24 10
  bills, 5 laws (2025-26: 12, 5); fiscal notes, mostly tax bills, 16, 7 (27, 11): too few for a rate. Lines: "It's a
  retirement bill with a cost: the state auditor's actuarial investigation of it is among its documents. By law it takes
  effect only if its cost is funded at the same time ⓘ." (with the funding asks), or "Its fiscal note, from the state
  auditor and the Office of Planning and Budget, estimates what it would do to the state's revenue or spending ⓘ." (the
  note linked; no asks). Asks (`STATE.fundCal`, `oneBill`): the governor until the general budget's introduction (its
  `gov` day; else the session's start plus five days), then your representative and the House Appropriations chair, then
  the Senate's once the House has passed it, then the conference (money.py's `budget()`: each house's first passage and the
  day both adopted the conference report, "CONCURRED" twice: March 29, 2023; March 28, 2024; April 4, 2025; April 2, 2026).

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** HB 808 of 2024 (2024 Statewide Referendum A, the tangible personal property exemption, approved 64.48%) is marked; 2026 had no referendum.
- **Earlier sessions' members (2026-12-06).** fetch.py writes each earlier session's contacts once
  (contacts_<year>.json, from its members.json): on the GitHub runner 2023 had none, so its roll calls named former
  members "H?Jones", two Joneses or Taylors became one, and 126 votes of 2023 named a no or two fewer than their tally.
  A surname two members share keeps the district ("H?Jones (47th)"). Roll calls count empty seats ("VACANT, 68TH") in
  "NotVoting": they're code "vacant", shown "(13 not voting, 3 seats empty)" (HB 946 of 2025: NotVoting 7 and Excused 9,
  three of them empty seats).
- **"Date Signed by Governor" on vetoes (2026-12-08).** HDSG/SDSG is the day the governor acted, on every veto too (the
  same day as "Signed Gov" "Veto Vn", all 45 vetoes of 2023-26). convert.py leaves it out on a veto's day (History read
  "Signed" then "Vetoed"); tools/accuracy/ga.py reads the veto first (HB 1192 of 2025-26 was "theirs 5, ours 6").

## Special sessions (2026-12-10, the owner; docs/features.md, "Special sessions")

- Georgia held two since 2023, both in the same web service: "2023 Special Session" (id 1032, library "2023EX", November
  29 to December 7, 2023: the maps) and "2026 Special Session" (id 1034, "2026EX", June 17 to 24, 2026). Their bills are
  "HB 1EX" there (DocumentType "HB", Number 1, Suffix "EX"). fetch.py's `specials()` reads each into data/ga/2023EX/ and
  2026EX/ (a list and its bills, then its votes), every run until 75 days after the last step (the governor has 40 days
  from adjournment), then never again ("finished" in the folder); it finds a new one from the session list read every run
  anyway. Nothing in it marks Georgia incomplete.
- convert.py's `specials()` and `load_session()` (states/special.py): shown as "HBXA1". Their texts ("What it does", the
  official title's clauses) go into texts_<session>.json under that number; Daily Report summaries, leads from bill texts,
  twins, the veto PDFs and the Daily Report's agendas are the regular session's and left off. `govDeadline()` gives no date for one
  (40 days from that session's own end, which isn't known here).
- Counts (2026-12-10): 2023: 11 bills, Acts 1EX-6EX, 1 veto (HB 4EX, Garden City). 2026: 101 bills and 4 proposed
  amendments, 1 law (SB 3EX, election equipment, Act 1EX); 83 House homestead exemptions lost on the floor (June 20-23).

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

Two in the light files, from the same web service as 2023's and 2026's: 2018's (November, hurricane relief; 5 bills, 3
laws) and 2021's (November, the maps; 17 bills, 8 laws: SB 2EX is the congressional map, Act 8EX). The Acts run 1-3 and
1-8, none missing. The service's "2020 Special Session" holds only resolutions, so nothing is shown for it.
