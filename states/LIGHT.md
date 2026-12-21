# Light history

Older sessions kept as each bill's outcome, not as pages: for Statistics, Trends, the state comparison and the issue
pages' earlier years (the owner's decision, 2026-11-24: back to 2015, light rather than full). Nothing here makes a page
or a search entry.

**Issue pages (2026-11-29):** build_data.py's `write_light_issues()` writes each light session's data/issues_<session>.json
(marked `"light"`, and `"titles"` when the file has titles only), matched by issues.py on the title and the file's summary (or its `what`)
(cut at 600 characters; no "What it does", so an issue's `body`/`lead` rules and `part_issues()` have nothing to read),
with the same exclusions (local "place" bills, shells, issues.EXCLUDE). Sponsors' parties come from the file's `parties`,
else from the full sessions where a name has one party. Status words are billfacts.js's from the stage and key dates
(no actions: "Died in committee", "Became law"). Each bill links to the legislature's own page from the profile's
`STATE.billUrl(number, session)` (lists_pages/billurls.js), or to nothing where that gives no page for an old session
(Arizona, Delaware, Georgia, Michigan, Montana, Nevada, South Dakota and Missouri's Senate: a search page). A
profile whose `billUrl` is an aggregator's can name the legislature's own document as `STATE.oldBillUrl()`: Rhode Island's
bill text as introduced on webserver.rilegislature.gov (2026-11-29). issues_site.py counts these years with the rest, from 2015 as one range ("All years",
the default, or one year from the year menu), their bills striped in the chart. Unlike
Statistics, the issue pages take light sessions past a gap (`load_light(skip=...)`): each year there stands alone, while
Statistics and Trends would pool far-apart sessions as if they followed each other.

## Files

`data/<st>/light_<session>.json.gz`, one per state and session, written once by `states/light.py` (through
`.github/workflows/light-history.yml`) and kept in git (`.gitignore`'s `!data/*/light_*.json.gz`). A session is the
state's own session number as its converter uses it (Wyoming 2015, North Dakota's 64th Assembly 2015, Oregon 2015 for
"2015R1").

```
{"format": 1, "state": "mt", "session": 2015, "source": "...", "fetched": "2026-11-24T...Z",
 "has": ["chapter", "firstComms", "keyDates", "sponsor", "topics"], "lacks": ["summary"],
 "counts": {"bills", "passedOne", "passedBoth", "laws", "vetoed", "withChapter"},
 "noTopic": 33, "unmappedCommittees": ["..."],
 "parties": [["H", "Llew Jones", "R"], ...],
 "bills": [record, ...]}
```

Each record is the state converter's own record (`load_session()`) for that bill, with these fields only (the same
names and meanings as the current sessions' records, so the build can treat them alike):

| field | |
|---|---|
| nums, title | the bill's numbers as the converter writes them; its title |
| summary | the converter's summary, cut at 600 characters (Trends reads the first 600) |
| what | "What it does", cut at 600 characters, only where the record has no summary (2026-11-29, below) |
| stage, passedS, passedA, passedIn | stages.py's stage, decided by the converter exactly as for current sessions |
| first, last, keyDates | introduced, last action; [floor, passS, passA, reset, delivered, signed, vetoed] (`;` between repeats) |
| firstComms, commFate, comms | first committee per house and whether the bill left it; the committees it went to |
| topics, mainTopic | the state's own topic mapping (committees, subjects or words, as now) |
| narrow, shell, budget, ballot, local, places | the converter's flags, where it has them |
| chapter, cosp | the law's chapter; co-sponsor count |
| vers | each version's number, sponsor, district, primes, cosp, statusDesc (no actions); in a joined record, its own passages (`passes`: "S", "A", "SA") |
| stalledPair | a joined record each house passed only its own copy of: passed one house, the lead's own (2026-12-05; docs/data-traps.md, where the files written before were repaired) |

Left out: actions, votes, texts, veto messages, similar-bill text. `parties` holds the converter's own party map
(`C.parties()`) for the sponsors named in the file. `noTopic` counts bills with no topic, and `unmappedCommittees` lists
first committees a state maps by name (`COMMITTEE_TOPICS`) that its table doesn't name (renamed since 2015, or never
mapped): their bills keep only the topics their words give.

**Parties from the Open States people archive (2026-12-21, the owner's approval).** Where a converter gave few or no
parties (all of IL, GA, KY, LA, AL, NC; three quarters missing in MN, MD, FL, HI, PA, MA, SC, CO, UT), `tools/light_parties.py`
adds the missing names to each file's `parties` header from https://github.com/openstates/people (one shallow clone kept
outside the repo: `python3 tools/light_parties.py <clone> [states]`; entries already there are kept). A sponsor is matched
among the members whose role in that chamber overlaps the session (January 15 of its first year to its last bill's
introduction), by full name (also the archive's other names: "R. Alvarado", "O'Neill"), else by last name narrowed by a
first name or initial ("Williams (J)", "J. Carney", "Smith, R"; nicknames allowed) and the district; then in the other
house (Colorado's and Texas's bills name the other house's sponsor), then anyone in the state's archive by that name in any
year (the archive's role dates are sometimes short). Two members left with different parties, a party changed during the
session, or a party other than D or R: no party. Two left of one party: that party. The archive gives some who changed
parties only their latest, undated (Ryan Guillen, Robin Webb, Stephanie Clayton): checked against the ~25,000 parties the
converters gave (35 disagreements, all such members), those and other known changers are listed in its `SWITCHED` and left
out, as is a name another year's file gives the other party. Committees, "—", independents and the ambiguous are left
without one. Run it again whenever a light file is written anew (`write()` keeps only the converter's parties).

## Adding a state

Write `states/<st>/light.py` with `SOURCE` (a line naming the source), `SESSIONS` (2015 up to the earliest full
session) and `fetch(session, data)`: download what the converter's `load_session()` reads for that session into `data`
(a scratch copy of `data/<st>/`), with the state's fetch.py's own functions where the old format matches, and return
True. Leave out what only pages need (texts, letters, agendas, member pages). Then
`gh workflow run light-history.yml -f state=<st>` and compare `python3 states/light.py --counts <st>` with the
official totals. `test/data_check.py` LOOKs at each file's counts and FAILs on future dates, law numbers on non-laws,
bills past both houses without both passage flags, and laws with neither a chapter nor a signing date.

## Pilots (2026-11-24)

| state | source | sessions | requests a session | lacks |
|---|---|---|---|---|
| Montana | api.legmt.gov archive/v1 (as 2023; steps_archive()) | 2015, 2017, 2019, 2021 | about 20-40, ten seconds apart | summaries (the archive has short titles only), member votes |
| Wyoming | lsoservice.wyoleg.gov BillInformation (list, then each bill) | 2015-2022 | about 450-550, a second apart | nothing the converter reads |
| North Dakota | ndlegis.gov API files + Session Laws index | 2015, 2017, 2019, 2021 | 6 | committee votes by member (minutes not read) |
| Oregon | api.oregonlegislature.gov OData (seven tables) | 2015-2021 | about 15-30 (paged) | nothing the converter reads |

Checked 2026-11-24 with one or two requests each: every source serves 2015 in the format the converter reads now. The
whole pipeline (download stand-in, converter, file, checks) was run on each state's current session.

## Second batch (written 2026-11-24, not yet run)

| state | source | sessions | requests a session (pace) | about | lacks |
|---|---|---|---|---|---|
| California | pubinfo_<year>.zip, tables and digests by HTTP range (as fetch.py) | 2015, 2017, 2019 | a few hundred ranges of a 0.8-1.2 GB zip | 10-20 min | nothing the converter reads |
| Connecticut | FTP archive flat files (flat_year(), as 2023) + statements of purpose | 2015-2021 | 5 | 1 min | comm_ref, committee and actions files (as 2023); journals |
| Indiana | api.iga.in.gov (bills(), people()); INDIANA_API_KEY | 2015-2022 | 1,000-1,800 (0.6 s) | 20-25 min | agendas |
| Missouri | House past-exports zip + senate.mo.gov bill pages (house_zip(), senate_year()) | 2015-2022 | House 2 (20 s); Senate 1,000-1,400 (1 s) | 30-45 min | House summaries (PDFs), journals (member votes), Senate committee votes |
| Mississippi | billstatus.ls.state.ms.us lists and history XML (session()), current members | 2015-2022 | 3,500-4,000 (1 s) | about 80 min | roll-call PDFs, veto messages; parties from today's members |
| New Mexico | nmlegis.gov list, bill pages, database, members file, fiscal impact reports | 2015-2022 | 2,000-3,000 (1 s) | about an hour | floor-vote PDFs, committee reports, messages |
| South Dakota | sdlegislature.gov/api (session(), votes skipped), Title Summaries | 2015-2022 | 1,000-1,200 (1 s) | about 20 min | member votes |
| Congress | GovInfo BILLSTATUS zips (bills()) + congress-legislators (members()) | 114th-116th (2015, 2017, 2019) | 8 | a few min | roll calls, veto messages |
| Tennessee | LegiScan dataset (states/legiscan_light.py); LEGISCAN_API_KEY | 2015, 2017, 2019, 2021 | 1 query (+1 list a day) | 1 min | contacts |
| Oklahoma | LegiScan datasets, both years of each Legislature | 2015, 2017, 2019, 2021 | 2 queries | 1 min | staff summaries (supplements), veto pages |
| Rhode Island | LegiScan dataset | 2015-2022 | 1 query | 1 min | chapters (as now) |
| Vermont | LegiScan dataset | 2015, 2017, 2019, 2021 | 1 query | 1 min | Legislative Counsel summaries |
| District of Columbia | LegiScan dataset + the Council's law library (laws.py's refresh(), table()) | 2015, 2017, 2019, 2021 (Periods 21-24) | 1 query + 600-1,000 GitHub files (0.25 s) | 5 min | contacts |

Each state is one run (`gh workflow run light-history.yml -f state=<st>`); the 340-minute limit covers every state but
Mississippi (about 11 hours: run it again, and it goes on from the first session not yet committed) and perhaps Missouri
and New Mexico. LegiScan's queries (about 35 for all five states) are counted in the runner's own data/legiscan/usage.json,
not the download job's: legiscan.py's 300-query margin covers them.

Tried locally (2026-11-24): Connecticut 2015 end to end (3,247 bills, 269 laws, 9 vetoes); Rhode Island 2015 end to end
(1,537 bills, 320 laws, 0 vetoes; the 2015 committee names "H.E.W", "Municipal Government" and "Government Oversight" are now
in states/ri/profile.py's COMMITTEE_TOPICS); Congress's 114th joint resolutions (41, 4 vetoed, as the record shows). The
others with one or two requests: Indiana's 2015 list and bill detail, Missouri's 2015 zip listing and Senate pages, Mississippi's 2015 list and history
file, New Mexico's 2015 session id, bill page and firs folder, California's 2015-2019 zips (same tables).

Fixed after the first GitHub runs (2026-11-24):
- Congress's 115th: its BILLSTATUS records have no "Became Public Law No:" line (only "Signed by President." and the law in
  `<laws>`), so 113 laws read as only presented (330 laws). convert.py now takes the law from `<laws>` when the bill itself
  was signed, presented or overridden (a bill whose text another enacted names that law too: HR 766 of the 119th, never
  out of committee, "119-120"). The 115th: 443 laws (442 public, 1 private), 0 vetoes; the 114th's 9 vetoes plus JASTA
  (overridden) are Obama's 10 that Congress, the 116th's 9 plus the FY2021 NDAA (overridden) Trump's 10. The 117th-119th
  convert exactly as before (stages, laws, key dates and actions compared).
- Connecticut: the FTP server times out from GitHub's runners (the archive listing failed for 2016-2018; 2015 and
  2019-2021 each lost a file or two), and nothing was written. light.py no longer needs the listing (the files are named
  by year) and asks again for what's missing, five rounds a minute apart; a session missing only the legislator
  spreadsheet is written without sponsors' parties. All seven sessions were written from clean scratch folders locally:
  2015 3,247 bills, 269 laws, 9 vetoes; 2016 1,126/236/8; 2017 3,431/265/6; 2018 1,138/206/7; 2019 3,641/236/3; 2020
  (the session cut short in March) 1,035/14/0; 2021 2,838/237/4. About a quarter of bills have no topic (old years have no
  committee referral file; topics come from subjects).

The build reads light sessions only back from the first full one without a gap (`load_light()`): a state whose 2023 is still
downloading (marked incomplete_2023) shows none until it's in.

A hook that writes through the state's profile (CA's save(), CT's flat_year() and texts(): `P.DATA`) sets `P.DATA` to the
scratch folder itself: states/light.py points it there only after `fetch()`, and puts the real one back.

## Third batch, first half (written 2026-11-24, not yet run on GitHub)

Each state's own fetch.py functions read the old sessions in today's formats (each checked with a few requests); two
needed a converter change for older wording, two a fetch.py fix, noted below. robots.txt read for each host first.

| state | source | sessions | requests a session (pace) | about | lacks |
|---|---|---|---|---|---|
| Alaska | akleg.gov/publicservice/basis (legislature_run(); /publicservice/ allowed) | 2015-2021 (29th-32nd) | list + 900-1,200 bills (1 s) | 30-45 min | sponsor statements, texts, fiscal notes |
| Alabama | ALISON GraphQL (read_bills(), read_history()) | 2015-2022 | 2-8 (1 s) | 1 min | roll calls, texts, summaries |
| Idaho | legislature.idaho.gov /sessioninfo/<year>/ (session()) | 2015-2022 | list + 550-700 bills + 25 committees (1 s) | 12-15 min | statements of purpose |
| Iowa | Open States bulk JSON (as 2023-24; never legis.iowa.gov) | 2015-2021 (86th-89th GA) | 1 | 1 min | needs each file's name in states/ia/light_bulk.json |
| Kentucky | apps.legislature.ky.gov/record/<yy>rs/ (session(); no robots.txt) | 2015-2022 | 15 lists + 800-1,300 bills (1 s) | 15-25 min | members of the time (today's only), vote and veto PDFs |
| Louisiana | legis.la.gov lists and BillInfo pages (session(); no robots.txt) | 2015-2022 | 15-30 lists + 1,000-2,300 bills (1 s) | 20-40 min | floor-vote, digest and veto PDFs |
| North Carolina | ncleg.gov feed and bill pages (session(); Crawl-delay 2) | 2015-2021 | feed + 2,000-2,300 bills (2 s) | 70-80 min | roll calls, so sponsors' parties; summaries |

- **Alabama**: 2015-2022's history is in a third wording (neither 2023's nor today's): `older_wording()` and `older_dates()` in
  convert.py ("Read for the first time and referred to the House of Representatives committee on ...", "Motion to Read a
  Third Time and Pass adopted Roll Call 123", "Delivered to Governor at 3:15 p.m. on March 21, 2018." undated but for its
  text, "Assigned Act No." undated, "Pending third reading on day 11 Favorable from X" the undated report, an override's
  "Veto to the Contrary Not Withstanding"). Told apart by the House's referral wording, case and all; 2025 converts as
  before. Written locally from full downloads: 2015 1,210 bills, 346 laws, 3 vetoes; 2018 922 / 298 / 5 (the press: 922
  introduced, 324 passed both houses, ours 323); 2022 873 / 291 / 0.
- **Kentucky**: 2015's record says "(Acts, ch. 127)" where today's says "(Acts Ch. 4)": convert.py's `CHAPTER` reads both.
  The record's vetoed and enrolled status lists don't open for 15rs (the bill pages decide stages anyway).
- **North Carolina**: 2015's bill pages' headings name no session law ("Senate Bill 2"; today "House Bill 3 / SL 2025-13"),
  so parse_bill() takes it from the history's "Ch. SL 2015-75" line when the heading has none (S2 of 2015 then reads as
  a law over the veto, as it was).
- **Louisiana**: a list range holding one bill answers with that bill's page (18RS's HB 901, 2018's last House bill):
  read_lists() reads it as the range's one row.
- **Iowa**: the 2015-21 files' names are listed only on open.pluralpolicy.com (the owner's login); the path was tested end to
  end with 2023-24's file (2,055 records, 352 laws, 2 vetoes, as the live site).

## Third batch, part b (written 2026-11-24, not yet run on GitHub)

Readers for states whose old sessions are in their current sources: each hook calls the state's own fetch.py functions
for an old session (members' votes, roll-call PDFs, committee records, texts and veto messages skipped), so the
converter reads them as it reads the window's years.

| state | source | sessions | requests a session (pace) | about | lacks |
|---|---|---|---|---|---|
| Ohio | LSC API v2 (session(): list, each bill's versions and actions) | 2015, 2017, 2019 (131st-133rd) | about 2,800 (three at a time) | 20-40 min | signing dates (the 131st-133rd versions carry none: a law is dated by its last action, HB 64 of 2015 by its 2016 line-item veto receipt); analyses |
| Georgia | SOAP services (session(): list, each bill's detail, members, committees; GetVote skipped) | 2015, 2017, 2019, 2021 | 1,900-2,700 (three at a time) | 30-45 min | members' votes, summaries (as now), veto messages |
| New Hampshire | public SQL Server (sql_year() for both years of the General Court, members_of()) + gc.nh.gov code tables | 2015-2022 | about 20 queries (1 s) + 5 pages (11 s crawl delay) | 2 min | analyses ("What it does"); old committee names read from the Docket keep journal page notes ("Commerce and Consumer Affairs Hj P. 18", "... (In Recess of"): their bills lose that committee's topic |
| Delaware | legis.delaware.gov (assembly_lists(), people(), assembly(); roll-call lists skipped) | 2015, 2017, 2019, 2021 (148th-151st) | 2,300-3,100 (1 s) | 40-55 min | roll calls by member, chapters on some bills (the 148th's pages say "N/A") |
| Nevada | NELIS (lists(), overviews(), members(), committees()) | 2015, 2017, 2019, 2021 (78th-81st) | 1,100-1,400 (1 s; Overviews take about 1.7 s) | 35-60 min | votes by member, committee minutes, veto messages (barred) |
| Wisconsin | docs.legis.wisconsin.gov (session(): lists, histories, LRB analyses, members, committees; roll calls, committee records, veto messages skipped) | 2015, 2017, 2019, 2021 | about 3,500-4,000 (1 s) | about an hour | votes by member, committee votes |
| West Virginia | wvlegislature.gov Bill_Status (members(), session(): lists and histories) | 2015-2022 | 2,000-2,500 (1 s) | 35-45 min | roll calls, drafters' notes; old sponsors' parties only where today's members have the name |
| Arizona | Open States bulk files (states/openstates_light.py), named in states/az/light_bulk.json | 2015-2022 | 1 download | 1 min | chapters; sponsors' parties (people.json's roles start in 2023) |
| Hawaii | Open States bulk files (both years of each Legislature), named in states/hi/light_bulk.json | 2015, 2017, 2019, 2021 | 2 downloads | 1 min | sponsors' parties (openstates_people.csv isn't in git) |

Tried locally (2026-11-24): New Hampshire 2015 and 2016 end to end (written: 869 bills, 274 laws, 11 vetoes; 1,057 bills,
330 laws, 13 vetoes; NHPR counted 330 laws and 13 vetoes in 2016, and 12 vetoes in 2015 counting the budget's HB 1 and
HB 2). One or a few bills each, converted: Ohio's 131st (HB 64), Georgia 2015 (HB 170, Act 46; SB 1), Delaware's 148th
(HB 450, HB 446: their passage lines are worded the old way, "Passed in House" and "Passed by Senate. Votes: Passed 21
YES ...", which convert.py's old_wording() now reads as today's; it changes none of 2023-26's lines), Nevada 2015 (AB 1,
AB 326 vetoed, SB 1 chapter 1; the official vetoed list has 7), Wisconsin 2015 (AB 1, AB 21, SB 21: 2015 Act 55). The
Open States path with the 2023 files on the owner's computer: Arizona 2023 205 laws and 143 vetoes, Hawaii 2023-24 516
laws and 18 vetoes. West Virginia wasn't tried: www.wvlegislature.gov didn't answer the owner's computer (GitHub's
runners read it daily), so its first run is the check. The Open States file names (each has an id) must come from the
owner: Arizona's 2015-2022 regular sessions ("AZ_52nd-1st-regular" ... "AZ_55th-2nd-regular") and Hawaii's 2015-2022
years, from open.pluralpolicy.com/data/session-json/ (login), into light_bulk.json (not bulk.json, whose names every
download imports into the site's own data).

## After the third batch's first runs (2026-11-25)

- **Resuming a session across runs:** states/light.py downloads into `$LIGHT_KEEP/<st>-<session>` when that's set (the
  workflow sets ~/light-keep, restored from and saved to an Actions cache per state, `light-keep-<st>-<run id>`; the
  reading step stops at 320 minutes so the save runs). A session that isn't finished keeps what it got, and the next run's
  fetch reads only what's missing; a written session's folder is deleted. Before this, a session longer than one run
  (Wisconsin's) could never finish.
- **West Virginia:** www.wvlegislature.gov answers nothing (connections time out) from GitHub's runners since at least
  2026-11-23 20:57 UTC, and from the owner's computer: the daily download fails the same way (every list "failed three
  times"; the site keeps the last copy). Not a reader problem; run `wv` again once the site answers.
- **Ohio:** the 131st-133rd's API answers some records with an empty body (HTTP 200, no JSON: about 15% of the 131st's
  versions, some actions too), counted as failures until 2026-11-25, so no session was ever whole; fetch.py's `LIGHT` mode
  (set by states/oh/light.py) reads them as "none" (the converter then takes the title and sponsors from the list's entry).
  The 132nd's legislation list answers HTTP 500 every time: its bills are found by number (`enumerate_bills()`: HB, SB,
  HJR, SJR 1, 2, ... until 25 in a row answer "[]"). Joint resolutions found that way lack the list's "CA:" title
  prefix, so the 132nd's proposed constitutional amendments may be left out. The reader retries a session's failed bills
  up to three passes.
- **Wisconsin:** from GitHub's machines each page took about 8 seconds (URLErrors on about one bill in three, retried), so
  2015-16 needed more than a run; the LRB analysis pages (/related/proposals/) are now left out (half the requests;
  "lacks" says summary), and the session resumes across runs.
- **Missouri:** every session stopped on "representatives" (each sitting member's own page, needed only for the live
  session); left out, and a session with under 1% of its Senate bills unreadable (2015's SB 631 and SB 796: HTTP 500 every
  time) is written without them.
- **New Hampshire 2021-22:** a docket line's own date that isn't a real date ("13/..."): `_real_day()` in convert.py
  falls back on the entry's day.
- **Alaska's 31st (2019-20):** 126 bills answered "FaultException" in one seven-minute stretch on 2026-11-24 (a server
  fault; they answer now): run again.
- **Kentucky, Mississippi, New Mexico:** only ran out of time (Kentucky's LRC record at about 9 seconds a request, about
  2.5 hours a session); runs resume.

## How the build uses them (stage 2, 2026-11-24)

`load_light()` in build_data.py reads the light sessions in an unbroken run back from the state's first full session (one
every `YEARS`; a gap stops it, so Wyoming's 2015-16 wait until 2017-2023 are in). They never join `SESSIONS`: no page, nav
button, search, issue or status file. They do count in:

- `insights()`: the odds chart, committee tables, timing, the steps' odds. What needs links between versions, co-sponsors'
  parties or the profile's governors (persistence, what happened to bills that died, the party table, the governor's
  counts) counts full sessions only; `insights.fullPast` names them, and the page's notes say those years.
- The Sessions table: each light session with a "*" and the note "No page on this site for these sessions: counted from
  each bill's outcome in the Legislature's records." (`DATA.lightSessions`, with each file's `lacks`).
- `trends()`: like for like, when any light session lacks summaries every session is matched on titles alone
  (`trends.titlesOnly`; the ⓘ then says "title").
- `write_compare()` / /compare/: each light session is a row of compare.json (with no "back next session" numbers); the
  page's "Sessions that began in" menu lists their years; "All finished sessions since 2023" is unchanged.
- "This bill in other sessions": `link_light()` links the first full session's bills to the light session just before
  (same sponsor surname, titles sharing at least three in four words, the best match only), shown with the light
  record's outcome and the Legislature's link (MT 30, ND 13, OR 18 bills); never to an earlier law or budget bill.
- Parties come from each file's header (`LIGHT_PARTIES`).

## Fourth batch: the hard cases (written 2026-11-25, not yet run on GitHub)

These states' own sources are slow (a request a bill), gone, or asked to be read gently, so most of their older sessions
come from **Open States' bulk session files** through a shared reader, `states/openstates_records.py`: one download a
session, turned into light records from Open States' action classifications (no state converter: `states/light.py`
calls a hook's `records()` when it has one). Stages from the record's outcome; a house's passage is a "passage" that is
also a third reading wherever the session marks third readings (Arizona's Committee of the Whole "DP" is marked
"passage" too). Checked on Arizona's 2023 file: 205 laws and 143 vetoes, exactly the official count and the site's own
converter's; Iowa 2017-18 read with first committees and amendments tagged. No parties (the files' sponsors carry none);
chapters only where an action names one; summaries only where Open States has an abstract, so Trends compares titles.

| State | Sessions | Route | Why not the official source |
|---|---|---|---|
| IL | 2015, 2017, 2019 (99th-101st GA) | Open States | ftp.ilga.gov: once a day, 10 s a request, 6,000-10,000 files an Assembly (the General Assembly's request) |
| MA | 2017, 2019, 2021 | Open States (no 189th) | per-bill histories for "passed one house" |
| MI | 2017, 2019, 2021 | Open States (no 2015-16) | one status file a bill, about 4,500 a session |
| MN | 2017, 2019, 2021 | Open States | Revisor API, one request a bill, about 8,000 a Legislature |
| NE | 2017, 2019, 2021 | Open States | a page a bill at a 3 s crawl delay |
| SC | 2017, 2019, 2021 | Open States | search behind Cloudflare's bot check |
| TX | 2019 | Open States (no 85th regular) | FTP, one file a bill, 10,000-12,000 a session |
| WA | 2017, 2019 | Open States (no 2015-16) | one request a bill |
| UT | 2017-2022 | Open States | API keys only recent sessions; roll calls barred |
| KS | 2017, 2019, 2021 | Open States | API only 2023-24 on; older years HTML a bill |
| MD | 2017-2022 | Open States | legislation.json only from 2019, governor's actions a page a bill |
| VA | 2017-2021; 2022 | Open States; **2022 official** (legacy LIS CSVs, as 2023) | the legacy LIS has only 2022 (2015-2021: 404) |
| AR | 2019-2022 | Open States (no 2017 regular) | BLR files' reach unverified |
| NJ | 2014, 2016 | **official**: DB<year>_TEXT.zip, the site's own converter | (cheap: 1.5 MB a session) — written locally: 2014-15 396 laws, 158 vetoes; 2016-17 490 laws, 104 vetoes |

**For the owner: the Open States files to name** (open.pluralpolicy.com/data/session-json/; paste each file's link, and
it goes in states/<st>/light_bulk.json under the year shown):
IL: "Illinois 99th Regular Session" (2015), "Illinois 100th Regular Session" (2017), "Illinois 101st Regular Session" (2019).
MA: "Massachusetts 190th Legislature (2017-2018)" (2017), "191st Legislature (2019-2020)" (2019), "192nd Legislature (2021-2022)" (2021).
MI, MN, SC, KS, WA: "<State> 2017-2018 Regular Session" (2017), "2019-2020 Regular Session" (2019), "2021-2022 Regular Session" (2021; not WA).
NE: "Nebraska 105th Legislature (2017-2018)" (2017), "106th Legislature (2019-2020)" (2019), "107th Legislature (2021-2022)" (2021).
TX: "Texas 86th Legislature (2019)" (2019).
UT: "Utah 2017 General Session" ... "Utah 2022 General Session" (each its year).
MD: "Maryland 2017 Regular Session" ... "Maryland 2022 Regular Session" (each its year).
VA: "Virginia 2017 Regular Session" ... "Virginia 2021 Regular Session" (each its year).
AR: "Arkansas 2019 Regular Session" (2019), "Arkansas 2020 Fiscal Session" (2020), "Arkansas 2021 Regular Session" (2021), "Arkansas 2022 Fiscal Session" (2022).
Special and extraordinary sessions are left out of these files (added from the legislatures' own records: "Special sessions" below). Each state's light history starts at the earliest year it has without a gap.

## What it does in the older years (2026-11-29)

Measured with test/issues/light_recall.py (on the 2023-26 full records: what a light record would keep of the issue
matches the site makes), the light years found about 3 in 4 of an issue's bills (76%), and the title-only states' about
2 in 3. Several states' light runs already read their "What it does" and dropped it, because the converters keep it in
texts_<session>.json, not in the record's summary. Now states/light.py keeps it as each record's `what` (cut at 600
characters, only where there's no summary; `add_what()`): from the hook's `what(session, scratch)` when it has one, else
from the scratch folder's texts_<session>.json (after `H.texts(session, scratch)`, where a state writes that file apart).
It's kept apart from `summary` on purpose: those states' full sessions have it in "What it does" too, so Trends (which
compares summaries across sessions) still matches titles alone; the issue pages match `what` as a summary (build_data.py's
`iwhat`), as the measurement did. `python3 states/light.py --what ST [SESSION ...]` adds it to files already written,
through the hook's `what()`, without reading the session again (outcomes unchanged; the header gains "whatAdded").
A `what()` that downloads a lot (Rhode Island's, one PDF a bill) runs on GitHub: `gh workflow run light-history.yml -f
state=ri -f what=true` runs `--what` session by session, skips files that already have "whatAdded" (unless redo), keeps
what it read in the LIGHT_KEEP cache and commits each session as it's done.

| state | source of `what` | done | estimated recall of the light years (before -> after) |
|---|---|---|---|
| Connecticut 2015-21 | statements of purpose (bill_info's stmt_purp; `what()` reads that one file) | locally, `--what ct`: 97-99% of bills | 79% -> 99% |
| Maryland 2017-22 | DLS synopses, legislation.json (one request a session; there for 2017RS-2022RS) | locally, `--what md`: 99-100% | 75% -> 99% |
| California 2015-19 | Legislative Counsel's Digests (texts.update, already read by the run) | needs a GitHub rerun | 48% -> about 76% |
| Georgia 2015-21 | the long title's "so as to" clauses (the converter's texts file) | needs a GitHub rerun | 78% -> about 99% |
| Ohio 2015-19 | the long titles' purpose (states/oh/light.py's texts(): texts.py's write(), no requests) | needs a GitHub rerun (2015 never written) | 73% -> about 99% |
| New Mexico 2015-22 | fiscal impact reports (already read by the run) | done on GitHub 2026-12-01 (rerun of 2015-22): 63-93% of records (2022 344 of 532, 2015 1,297 of 1,391) | 55% -> about 88% |
| Wisconsin 2015-21 | LRB analyses, one request a bill (states/wi/light.py's what(); 2017's pages parse as today's) | 2015 done 2026-11-30 (1,818 of 1,854); 2017 queued 2026-12-01 (run 46647865207); 2019 and 2021 not written yet (their plain runs time out on docs.legis URLErrors from GitHub) | 67% -> about 91% |
| Michigan 2017-21 | fiscal agency analyses: two listings, then each bill's newest document (states/mi/light.py's what()) | 2017 done 2026-11-30 (1,687 of 3,782; its first run hit 3% failed downloads, over the 1% allowed, and the second finished it); 2021 running 2026-12-01 (run 46647851676); 2015 and 2019 (LegiScan files, whose description only restates the title) need the 2026-12-01 code on main, then `-f sessions="2015 2019" -f what=true` | 75% -> about 90% |
| West Virginia | drafters' notes | 2015-17 (LegiScan) have LegiScan's descriptions, the drafters' "The purpose of this bill is ..." (47-88%). 2018-22: `what()` (2026-12-02) takes the same descriptions from LegiScan's datasets (states/legiscan_records.py's `whats()`, one getDataset a year, GitHub only); its first run was refused (dataset access suspended until 2026-12-03 09:28 UTC): run `-f state=wv -f what=true -f sessions="2018 2019 2020 2021 2022"` after that. www.wvlegislature.gov still doesn't answer GitHub's runners | 70% (93% with them) |
| Florida 2018-22 | LegiScan's descriptions, the Senate's one-line summaries 2015-17's records carry (`whats()`, as West Virginia's) | hook written 2026-12-02; first run refused (the suspension): run `-f state=fl -f what=true -f sessions="2018 2019 2020 2021 2022"` after 2026-12-03 10:00 UTC (5 getDataset) | 53% -> about 90% |
| Virginia 2017 | LegiScan's description, the LIS summary, for the 937 of 1,951 records Open States left without an abstract (`whats()`) | hook written 2026-12-02; first run refused (the suspension): run `-f state=va -f what=true -f sessions=2017` after 2026-12-03 10:00 UTC (1 getDataset) | 52% -> about 75% of records with a summary |
| Kentucky, Indiana, Delaware, Nevada (all light years) | the converter's own "What it does" (KY's LRC summary of the enacted, else original version; IN's LSA digest; DE's synopsis; NV's Legislative Counsel's Digest), which the light runs had read but not kept (written before `add_what()`): `what()` = states/light.py's `rerun_texts()`, the session downloaded again with the hook's fetch() at its own pace, only texts_<session>.json taken; kept beside the long title the records keep as their summary (`WHAT_BESIDE`, below) | done on GitHub 2026-12-02 (runs 46942380606, 46942386774, 46942394209): IN 2015-22 1,034 of 1,245 then 100% (828-1,349); DE 717 of 736, then 100% (746, 598, 835); NV 1,001, 1,025, 1,007, 911 (91-97%). KY 2015 727 of 727, 2016 905 of 905; 2017-22 ran out of time (the LRC at about 9 s a request on GitHub, 2.5 hours a session): run 47003559252 goes on, about three more runs. 10 of 10 read in each state are the bill's own digest | KY 44% -> about 91%, IN 57% -> 91%, DE 51% -> 88%, NV 72% -> 81% (the survey's D) |
| Idaho 2015-22 | the sponsor's Statement of Purpose (fetch.py's statements(), one PDF a bill, texts.py), beside the one-line description (`WHAT_BESIDE`) | done on GitHub 2026-12-02 (run 46942656047): 523-666 a session, all but 2 records (2016 562 of 563, 2017 546 of 547); 10 of 10 read are the bill's own statement. As a summary it adds 45 issue matches to 2015-16, about 21 of 30 read right; as a long text (WHAT_LONG) 35, no better, so it stays a summary | 59% -> about 94% |
| Louisiana 2015-22 | the digest (résumé digest of the act, else the newest), one PDF a bill (fetch.py's documents(), digests only; convert.py's what_it_does()), beside the subject label (`WHAT_BESIDE`), matched as a long "What it does" (`WHAT_LONG`: as a summary 2015's added 47 matches, 16 of 30 right; as a long text 28, 17 of 28) | 2026-12-02 (run 46943013722): 2015-20 done, 99-100% (1,105 of 1,118; 1,633; 939; 1,458; 843; 1,369); 2021-22 ran out of time, run 47003563327 goes on. 10 of 10 read are the bill's own digest (the converter puts a digest's "Present law" after its lead, so some open with a list item) | 62% -> about 85% |
| Missouri 2015-22 | the Senate's bill summary, on the Senate bill pages the light run reads (`rerun_texts()`), beside the short description (`WHAT_BESIDE`) | done on GitHub 2026-12-02 (run 46942771913): 2019-22 541, 600, 657, 642 (nearly every Senate bill); 2015-18 only 53, 56, 41, 78, because **those four light files hold only 41-78 Senate bills each** (2019-22 hold 548-658): the Senate lists 585 (2015) to 611 (2016), and today's run read every one of their pages, so the files were written on 2026-11-25 without most of the Senate's bills. `-f state=mo -f sessions="2015 2016 2017 2018" -f redo=true` would rewrite them (about 40 minutes a session; counts, laws and twins change: compare --counts). 10 of 10 read are the bill's own summary | 69% -> 73% (2015-18), more for 2019-22 |
| Rhode Island 2015-22 | the Legislative Council's explanation at the end of each bill's text, webserver.rilegislature.gov (states/ri/light.py's `what()`: one PDF a record, 1 s apart, no LegiScan; about 1,500 a session, 25-30 min) | done 2026-11-30: 2015-22, 95-97% of records | sample (400 records of 2019, 250 of 2021): 96% get one; issue matches +16% (97 -> 113), 13 of 16 new right |
| Oklahoma 2015-21 | each bill's long title from its text, through LegiScan (getBill + getBillText; oklegislature.gov bars all robots): legiscan.py's `read_old_texts()`, December 2026 only, laws first (states/ok/light_texts.py) | designed, not run: fills in during December's download runs, then `--what ok` locally | laws and vetoes, perhaps a little more, in December's ~7,500 queries (of ~30,900 for all) |
| North Carolina 2015-21 | Legislative Analysis Division summaries, each heard public bill's list + PDF at the 2 s delay (states/nc/light.py's `texts()`, fetch.py's `summaries()`); no session-wide list, so no `--what` | done 2026-11-30 (redo 2015-21): 25-30% of records (507-604 a session; the heard public bills) | 2023-26: 67% -> 83%; sample 2019 (110 bills): 104 summarized; new matches 5 of 8 right (17 of 22 on 2023-26) |
| Texas 2015-19 | bill analyses from the FTP's folder listings (states/tx/light.py's `what()`) | done on GitHub 2026-12-02 (run 46938095757; the FTP answers GitHub's runners again): 2015 2,927 of 6,488, 2017 3,051 of 6,806, 2019 3,327 of 7,547 (44-45%: the bills with an analysis); 10 of 10 read are the bill's own HRO or SRC analysis | 2023-26: 91% -> 98%; sample (400 bills): matches 35 -> 53, 15 of 18 new right |
| Minnesota 2017-21 | House Research summaries: two lists a Legislature, then each PDF (states/mn/light.py's `what()`) | 2017-21 done 2026-11-30 (911, 1,670, 1,589 records); 2015 (LegiScan; House Research lists 1,352 House files for the 89th) needs the 2026-12-01 code on main, then `-f sessions=2015 -f what=true` | 2023-26: 74% -> 90%; sample 2019 (832 bills, 240 summarized): 23 -> 46, 16 of 23 right |
| Washington 2017-19 | bill reports through texts.py (states/wa/light.py's `what()`; texts.py's `lines_of()` fixed for pre-2021 headings) | 2017, 2019 done 2026-11-30 (2,715, 2,783); 2015 (LegiScan) needs the 2026-12-01 code on main, then `-f sessions=2015 -f what=true` | 2023-26: 62% -> 83%; sample 2019 (450 reports): 80 -> 128, only 15 of 24 right (long reports, passing mentions). Since 2026-11-30 matched as a long "What it does" (WHAT_LONG, below): on 2023-26's bills with no summary, the matches a report's first 600 characters add over titles went from 305 (79% ones the site makes from the whole report) to 225 (90%), keeping 48% of the site's text-only matches (57% before): about 62% -> 80% |
| Utah 2017-22 | General Description and Highlighted Provisions from the developer API (states/ut/light.py's `what()`, UTAH_API_TOKEN) | 2017-20 done 2026-11-30 (98-100%); 2021 and 2022 marked done with none (their numbers are written "HB36", the hook matched only "H.B.36": fixed 2026-12-01) and 2016 (LegiScan; the API has 2016GS, not 2015GS) need the fix on main, then `-f sessions="2016 2021 2022" -f what=true -f redo=true` | 2023-26: 44% -> 94%; sample 2019 (350 bills): 34 -> 67, 21 of 24 right |
| Alabama 2015-22 | each bill's newest text from ALISON, 20 a request (fetch.py's read_texts(), about 60 requests a session): the converter's summary (the act's "Relating to ..." title, as the site's sessions) and, where none, the act summary or synopsis; 2015-22's glued line numbers taken off (fetch.py's `glued()`) | done 2026-11-30 (redo 2015-22): as the record's summary, 63-98% (2022 469 of 750) | 78% -> about 85%; 2015 tried locally: issue matches 87 -> 99; of the matches the summary adds on 2023-26, 94% are ones the site makes (64 of 68); 2015 spot check about 10 of 13 right (misses: a hunting-dog bill as firearms, bail bond forfeitures as bail) |
| New Jersey 2014, 2016 | the sponsor's statement as introduced (texts.py's main(), "I" documents only; 8,059 and 8,775 a session) | done 2026-11-30: 2014 5,895 of 5,903, 2016 6,289 of 6,298 | 77% -> about 89%; sample of 470 bills of 2014: matches 68 -> 86; on 2018-26, 83% of the added matches are ones the site makes (432 of 518), but the 2014 spot check found only 10 of 21 right (passing mentions: vaccine exemptions as child care, a license plate as homelessness), since `what` was matched as a summary while the site matches the statement as "What it does" (two mentions). Since 2026-11-30 matched as a long "What it does" (WHAT_LONG, below): added matches over titles on 2023-26, 518 (83% the site's) -> 306 (95%), keeping 36% of the site's text-only matches (54% before): about 77% -> 85% |
| New Hampshire 2015-22 | the OLS analysis at the top of each bill's latest text (fetch.py's fetch_text(), one page a bill at the 11-second delay) | running: none committed yet. The first run (2026-11-30) ran out of time with 2015 7 left and 2016 198 left (kept in LIGHT_KEEP); the second started 2026-12-01 (run 46647838225); run `-f state=nh -f what=true` again after each until every year has "whatAdded" (about 1,700 a run at the 11-second delay: 6-7 runs) | 87% -> about 98%; on 2023-26, 91% of the added matches are ones the site makes (107 of 117); no 2015-22 sample (the LSR numbers come from the SQL server, which needs pymssql) |
| Not done (2026-11-29) | Kansas: kslegislature.org's old archive (li_2018/...) now answers 404 after the site's redesign (kslegislature.gov), and its API starts with 2023-24, so no source for supplemental notes; Missouri: the House's summary PDFs at its 20-second delay (about 6 hours a session) for 69% -> 73%; Pennsylvania: no source (calendar descriptions only from now on), and its light titles are already the official long titles (267 characters on average), so its light years keep about what B measures (98%), not C; Nebraska: B = C (68%): the first 600 characters of its statements add nothing; Arkansas, Iowa, Montana: titles alone already find every match the site makes (A = C = 100%), so more text would only add matches the full sessions don't make (and Iowa's site ends bots' runs) | | |
| Nothing to gain (2026-12-02, notes/older-summaries-survey.md's items checked) | Hawaii 2017-21: the Open States records' titles already are the Legislature's descriptions ("Requires the department of education to ..."), and 91% have a longer abstract as summary (the survey's 55-59% counted abstracts that open with the title as restating it); the 9% with none have the description as title, which LegiScan's would only repeat. South Carolina 2017: its titles already are the official long titles ("A BILL TO AMEND ..."), LegiScan's description. Pennsylvania 2017-21: the bill-history file (2017's read once) holds only `shortTitle`, the same official long title the records carry as title | | |


**Status 2026-12-01.** A `what` that only restates the title (`restates()` in states/light.py: Michigan's LegiScan
descriptions, the title less its "TIE BAR WITH" tail; 740 of 740 in 2015, 764 of 764 in 2019; none in any other state)
is now replaced by a staff text, and test/issues/light_recall.py no longer counts it as a summary. The hooks of
Michigan, Minnesota, Washington, Texas and Utah no longer skip their LegiScan sessions (2015-16, MI 2019, TX 2017), whose
descriptions are their titles (0 `what` in MN, WA, TX, UT 2015-16). Left, with the code on main: MI 2015 and 2019, MN
2015, WA 2015, UT 2016, 2021, 2022 (redo: those two were marked done with nothing added); NH (6-7 more runs); WI 2017
(queued), 2019, 2021; MI 2021 (running); TX (its FTP refuses connections); WV (no hook; its site doesn't answer
GitHub); OK (December, through LegiScan).

The last five (2026-11-30) keep each document as it's read (states/light_cache.py, in LIGHT_KEEP), return None (nothing
written) while over 2% are unread or after 25 failures in a row, and resume on the next run. Estimated with GitHub's
slower pace (Michigan's analyses took about 14 s each there): NC a run per one or two sessions (bill pages about 70
minutes a session, as its first runs, plus about 2,000-2,600 summary requests); TX 1-3 hours; MN up to 7 hours a
Legislature; WA 1-4 hours a biennium; UT 15 minutes to 3 hours a session. Run each again until every session is committed.
"2023-26" is the full sessions' recall with the staff text cut at 600 (test/issues/light_recall.py's B, staff texts only,
not the leads quoted from bill texts); the samples are of the older session itself.

Overall: 76% before, 80% with CT and MD, about 82% once the four reruns are in. Not done: Montana's full titles (one PDF a
bill at a 10-second delay, about 5 hours a session); Georgia's, Montana's and Ohio's light records held only short titles.
The reruns (the workflow skips sessions already in git, so delete them first, in one commit, then run):
- `git rm data/ca/light_2015.json.gz data/ca/light_2017.json.gz data/ca/light_2019.json.gz`, then
  `gh workflow run light-history.yml -f state=ca -f sessions="2015 2017 2019"` (10-20 minutes a session)
- `git rm data/ga/light_2015.json.gz data/ga/light_2017.json.gz data/ga/light_2019.json.gz data/ga/light_2021.json.gz`, then
  `gh workflow run light-history.yml -f state=ga -f sessions="2015 2017 2019 2021"` (30-45 minutes a session)
- `git rm data/oh/light_2017.json.gz data/oh/light_2019.json.gz`, then
  `gh workflow run light-history.yml -f state=oh -f sessions="2015 2017 2019"` (20-40 minutes a session)
- New Mexico: its rerun below (notes/todo.md).
- Wisconsin and Michigan (2026-11-29): the workflow's `what` input runs `states/light.py --what` on sessions already
  written (outcomes unchanged; a hook that returns None, not finished, keeps its downloads in LIGHT_KEEP for the next
  run, and states/light.py's full runs write nothing for that session until it's done):
  `gh workflow run light-history.yml -f state=wi -f sessions="2015 2017" -f what=true` (about 1,850-2,000 requests a
  session; 4-4.5 hours at GitHub's November pace, so about a run a session: run again until both are committed), and
  `gh workflow run light-history.yml -f state=mi -f sessions="2017 2019 2021" -f what=true` (1,700-2,000 a session,
  50-60 minutes each; one run). Wisconsin 2019 and 2021, not yet written, get theirs in their plain runs.
Compare each rewritten session's counts with the old file's (`python3 states/light.py --counts ST`), then
`python3 test/issues/light_recall.py <.issues-cache> --write` and commit issues_recall.json.

**The issue pages' notes** (issues_site.py, home.html's panel) say how many bills those years miss, from
issues_recall.json (written by `light_recall.py --write`; refreshed by hand): each issue's estimated recall ("est": each
state's B or C recall weighed by its light records' share with a summary or `what`) and its title-only recall in the
states whose light files have titles only ("titles"), worded by `miss_words()`: 1/(share missed) rounded, "about half",
"about 1 in 3" ... "a few" (from 1 in 10). "For 2015–2022 we have only each bill's title and a short summary, so some bills
on this issue are missing: about 1 in 4." The chart's key, the All years note (on the issue page and the front page's
panel) and an early year's note use "est"; a title-only state's asterisk uses "titles".

## Filling the gaps (2026-11-28)

- **Maine** (states/me/light.py): the 127th-130th Legislatures from LegiScan datasets, read by Maine's own converter
  (no laws.json for these: a law's date is its final enactment, no chapter). 2015 and 2017 written locally (2015: 1,703
  bills, 576 laws, 75 vetoes; 2017: 1,924 / 547 / 116); 2019 and 2021 wait for LegiScan's dataset access (below). All four written by 2026-11-29, then corrected from each bill's page on legislature.maine.gov
  (states/me/light_fix.py; states/me/NOTES.md has the counts against the Laws of Maine's statistics). A hook may define
  `correct(session, recs)`: states/light.py calls it before writing.
- **LegiScan suspended this key's dataset downloads** until 2026-11-29 04:05 UTC (plus a 24-hour grace period) after Maine
  2015's unchanged dataset was downloaded a second time (the file was deleted and written again). legiscan_light.py now
  keeps each downloaded zip ($LIGHT_KEEP/legiscan/, else ~/.cache/statebilltracker/legiscan/) with a taken.json of
  session_id -> dataset_hash, reads a kept zip instead of asking again, and refuses to ask again for a dataset it took
  whose zip is gone. Never delete a LegiScan light file to rewrite it: keep the zip, or wait for a new dataset_hash.
- **states/light.py** now reloads the converter (and states/legiscan_convert.py) for each session, so several sessions in
  one run each find their own scratch folder (Maine's 2015 then 2017 failed with KeyError 2017).
- **Colorado, Florida, Pennsylvania** (states/co, fl, pa/light.py): Open States' bulk files, once the owner names them in
  light_bulk.json. Open States has files only from CO 2017A, FL 2018, PA 2017-18 (none earlier).
- **No source found yet:** 2015-16 in CO, KS, MA, MI, MN, NE, SC, PA, MD, UT, AZ; 2015-17 in FL, TX (84th, 85th), AR,
  WV; 2015 in HI; Maine's and Iowa's other gaps. Open States lists those sessions but has no bulk file for them.
  (Filled from LegiScan's datasets on 2026-11-30: below.)
- **Pennsylvania (2026-11-29):** 2017-18 and 2019-20 exist at Open States only as CSV exports; a "_csv_" name in
  light_bulk.json is downloaded from data.openstates.org/csv/latest/ and its tables (bills, bill_actions,
  bill_sponsorships, organizations, abstracts where present) built into the JSON files' bills (openstates_bulk.py's
  `bills_of()`, `csv_bills()`), so records() reads either. All three sessions written; laws, vetoes and joint resolutions
  match palegis.us's lists exactly (states/pa/NOTES.md). records() now also reads bill-numbered joint resolutions proposing
  amendments as "const", "Approved by the Acting Governor" as a signature, and an amendment the first house never
  concurred in as not passed both; other states' files written before this aren't rewritten.
- **Kentucky 2020-2022, New Mexico 2019-2020, Wisconsin 2019 and 2021:** their own readers ran out of time; runs started
  2026-11-28 (they resume across runs).
- **New Mexico 2015-2017 (2026-11-29):** the files written 2026-11-24 show no bill that passed only one house and no first
  committees (2015: 1,391 bills, 0 passed one house, 190 passed both, 158 laws, 32 vetoes; 2016: 749/0/102/92/9; 2017:
  1,143/0/264/135/127): every bill not decided by the governor read as "Introduced", every one dated the opening day, so
  the converter read none of their steps but the governor's lines (which carry no calendar day on any page). These years'
  pages evidently give the other steps no calendar day, or only in the coded ActionText; convert.py now reads a page line
  with a legislative day and an empty calendar day (left undated, in its place), and a page with no legislative-day lines
  from its ActionText (`coded_actions()`: "[5] HHHC/HJC-HHHC [8] DP-HJC ... PASSED/H (64-0)" written out as the lines the
  pages use since 2018). Forced on 2024-26, the ActionText alone gives every bill the same stage, passage flags, first
  committee and its fate as the pages (2,606 bills; 2 differ only in a "c · committee" referral the spelled-out reader
  adds); 2024-26's records are unchanged. Not yet run on 2015-2017: www.nmlegis.gov was unreachable on 2026-11-29 (its
  name's CNAME points to a Check Point address that doesn't resolve; nmlegis.gov answers CloudFront 403), from GitHub's
  runners too. Also: the runner has no committees.json, so 2015-2022's committees were written as codes ("HAFC") and
  their committee topics lost (2018's unmappedCommittees); convert.py's OLD_COMMITTEES now names every committee the
  abbreviations key lists, and profile.py maps the older ones (Business and Employment, Public Affairs, Corporations and
  Transportation ...). To do once the site is back: delete data/nm/light_2015-2018, 2021, 2022 in git (the workflow skips
  sessions already there), run `gh workflow run light-history.yml -f state=nm -f sessions="2015 2016 2017 2018 2021 2022"`,
  and compare with the press's 2017 count (Gov. Martinez vetoed 141 of 277 bills passed, Courthouse News; 140,
  nmpolitics.net; 56 pocket vetoes, Albuquerque Journal; ten vetoes later voided by the courts): the 2017 file's 127 vetoes
  and 264 passed both are short of those.

## Long `what` texts in the issue matching (2026-11-30)

A hook whose `what` is the opening of a long document sets `WHAT_LONG = True` (New Jersey's sponsor statements, Washington's
bill reports). build_data.py then gives the issue matching that text as "What it does", not as a summary
(issues.issues_of(long=True)): its opening (issues.lead(), about 250 characters) counts like a summary for every issue, the
rest needs two mentions or the issue's own "body", as a long "What it does" does on the full sessions. Measured on 2023-26's
bills with no summary against the site's own matching from the whole text (precision proxy: the share of added matches
the site also makes): NJ 518 added at 83% -> 306 at 95%; WA 305 at 79% -> 225 at 90%. Counting only two mentions (no
opening) was too strict (NJ 221 at 100%, keeping 27%). States whose `what` is a short official summary (CT, MD, GA, OH,
CA, UT, AL, NH ...) are unchanged: matched as their summary (on CT and MD the long rule would have cut recall from 99% to
85-87%).

## "What it does" beside a summary (2026-12-02)

`add_what()` used to give `what` only to records with no summary. Where a state's light records keep the official long title
or a label as their summary, as its full sessions do on their summary line, and the full sessions also show a digest as
"What it does" (Kentucky, Indiana, Delaware, Nevada, Idaho, Louisiana, Missouri), the hook sets `WHAT_BESIDE = True` and
`what` is added next to the summary. build_data.py matches the two together as the summary (or, with `WHAT_LONG`, the
`what` as a long text: Louisiana). test/issues/light_recall.py measures it as D (title, summary and "What it does", each cut
at 600 characters) and weighs each state's share of records with both. The light runs of these states had read those
digests but not kept them, so their `what()` is states/light.py's `rerun_texts()`: the session downloaded again with the
hook's own fetch() and its converter run, only texts_<session>.json taken (Idaho and Louisiana also read one PDF a bill).

**Status 2026-12-02.** Done on GitHub (branch worktree-agent-a9db9acc6c902c5eb, merged by the coordinator): TX 2015-19,
NV, IN, DE, ID 2015-22, LA 2015-20, MO 2015-22, KY 2015-16. Running: KY 2017-22 (run 47003559252, about three more runs:
`-f state=ky -f what=true` again until every year has "whatAdded"), LA 2021-22 (run 47003563327). Waiting for LegiScan's
dataset suspension to end: FL 2018-22, WV 2018-22, VA 2017 (notes/todo.md). Nothing to gain: HI, SC 2017, PA 2017-21 (the
table's last row). Found: Missouri's 2015-18 light files lack most Senate bills (the Missouri row).

**The per-bill `what` runs, checked 2026-12-02 evening** (each file's "whatAdded" header in git, and the runs' logs): done
CT 2015-21, IN, LA 2015-21, MO, TX, UT 2016-22, MN, WA, MI 2015-19, NH 2015 and 2017, WI 2015. Not finished: WI 2017 (run
46647865207 timed out at 320 minutes; 46761949011 "not all downloaded; nothing added", downloads kept), MI 2021 (run
46647851676: 1,150 analyses read, 40 failed, "not all downloaded; nothing added"), NH 2016 and 2018-22 (about a year a
run), WI 2019 (written 2026-12-01 by its plain run, no "whatAdded"), WI 2021 (its plain run 46699174742 timed out at
1,700 of 2,329 bills, mostly URLErrors; the issue pages' `nodata` still lists wi for 2021-22). Each resumes from its
cache: run again. The `--partof` runs (2026-12-01): Connecticut 0 in every session (run 46747482656), D.C. 2017's B317
(6 bills; run 46747487734), none in D.C.'s other sessions.

**Why those two ended "nothing added" (read 2026-12-02 night).** MI 2021: no reader bug and no source change; the
Legislature's server timed out on 40 of 1,150 document requests (as it does in the daily runs: "analysis URLError" 30
or so a run), over the 1% `what()` allows. That 1% counted failed requests, though a bill's older version often stood
in; it now counts bills left without a summary by a failed document (states/mi/light.py). Run again 2026-12-03 and finished (run
47022892254: 37 documents read, 2 failed; 1,523 of 3,841 bills now have "What it does"). WI 2017: also not a bug; the run resumed at 1,078
of 1,975 analyses and its first new page, AB 1072, timed out three times, and `analyses()` stops at the first page that
can't be read (the owner's rule after the site stopped answering, 2026-11-30); AB 1072 answered at once from the owner's
computer the same night. **A workflow bug found then:** two light runs started at 01:36 on 2026-12-03 (WI, NH) were
cancelled within seconds, and the "Save partial downloads" step (if: always()) saved their empty folders as the
states' newest copies (light-keep-wi-47012967025, light-keep-nh-47012971042, about 200 bytes); the WI and NH runs that
started next restored those and began again from nothing (the earlier copies, light-keep-wi-46761949011 and
light-keep-nh-46647838225, are still in the cache). light-history.yml now saves only when the restore step ran. The two
empty caches should be deleted (`gh cache delete <key>`) so a later run restores the real copy.

## 2015-16 from LegiScan (2026-11-30, the owner's decision)

The years no other source had (Open States' bulk files start in 2017 for most states) come from LegiScan's datasets (CC BY
4.0) through a generic reader, `states/legiscan_records.py`: `fetch()` is states/legiscan_light.py's (one getDataset a
LegiScan session, each zip kept and never asked for twice), `records()` turns the dataset's bills into light records with
no state converter, as openstates_records.py does for Open States' files. Stages from LegiScan's progress events and
status, checked against the history: a law is status 4 or an event 4, 7 or 8; a veto needs a bill that passed a house
(LegiScan gives Florida's HB 455 of 2016, tabled, its companion SB 668's veto); a bill "enrolled" with no outcome is
settled by the history's governor's lines, else stage 4 when a line sends it to the governor, else (where the session's
histories have such lines) it died between the houses: Hawaii's "enrolled" includes the second house's amended passage
before a failed conference (209 bills of 2015-16). Nebraska: passed on its "Passed on Final Reading" line (LegiScan's
"enrolled" comes at Enrollment and Review), vetoes "Returned by Governor without approval", overrides "Passed
notwithstanding objections of Governor" (LB 268 of 2015). Hawaii's second-year dataset repeats every carried-over bill with
its whole history: the later copy is kept. Bills (Florida's claim bills too) and constitutional amendments only; the
description is the summary in Virginia and Hawaii (the Legislature's own, as their other light files'), else `what` where
it says more than the title; sponsors' parties from LegiScan's people; chapters from history lines ("Chapter 52 of the
Acts of 2015", "Chapter No. 2015-12", Arkansas's "is now Act 4", Hawaii's "Act 165,", Michigan's "Assigned PA 123'15").
Numbers as each state's other light files write them (`number()`: Colorado "HB15-1001", Utah "H.B.76", Virginia "HJ12",
Florida "HB793"). Florida's hook leaves out 2017's appropriations project bills and pairs companions by its converter's
companion_links()/twins(). A hook with several sources names each session's with `source(session)`; a hook whose
`records()` returns None leaves that session to the converter (Arizona, Hawaii, Iowa, West Virginia's other years).

Written locally from the datasets (53 queries: 19 getDatasetList, 34 getDataset, counted with legiscan.py's own counter
in the worktree's data/legiscan/usage.json; the zips are in ~/.cache/statebilltracker/legiscan with taken.json). Against
the official counts (laws / whole-bill vetoes):

| state | session | bills | laws / vetoes | official |
|---|---|---|---|---|
| Arizona | 2015, 2016 | 1,164, 1,247 | 324 / 20, 374 / 14 | 324 / 20, 374 / 14 (azleg.gov summaries) |
| Arkansas | 2015, 2016F, 2017, 2018F | 2,104, 278, 2,104, 263 | 1,289 / 1, 276 / 0, 1,127 / 3, 260 / 0 | Acts 1,289, 276, 1,127, 260; vetoes 1, 0, 3-4, 0 |
| Colorado | 2015, 2016 | 682, 685 | 362 / 3 (+2 sent, no outcome), 385 / 2 | 364 / 3, 385 / 2 (Digest of Bills) |
| Florida | 2015, 2016, 2017 | 1,355, 1,381, 1,469 | 220 / 7, 269 / 3, 230 / 11 | the same (citator stats) |
| Hawaii | 2015-16 | 5,290 | 506 / 16 | Acts 243 + 263; 8 + 8 vetoes (SB 2077 then overridden in a special session) |
| Iowa | 2015-16 | 2,012 | 246 / 1 (+34 sent 2016-05-04, no outcome in LegiScan) | 280 bill chapters (142 + 140, less two SJRs) / 1 |
| Kansas | 2015-16 | 1,276 | 215 / 4 | 219 (two over a veto) / 4 |
| Massachusetts | 2015-16 | 7,302 | 613 / 2 (+21 laid before the governor, no outcome) | 641 Acts and Resolves |
| Maryland | 2015, 2016 | 2,236, 2,823 | 495 / 197, 735 / 99 | 495 / 197, 740 / 102 (vetoes mostly duplicative crossfiles, as 2017-22's) |
| Michigan | 2015-16 | 3,369 | 827 / 9 (+4 no outcome) | 832 Public Acts / 9 |
| Minnesota | 2015-16 | 7,671 | 179 / 4 (+HF 848, a pocket veto, no outcome) | 184 / 5 |
| Nebraska | 2015-16 | 1,214 | 461 / 7 | 7 vetoes stood, 5 overridden (Journal); no law total found |
| Pennsylvania | 2015-16 | 3,759 | 302 / 17 | no total found (Act 175 by Nov 21, 2016) |
| South Carolina | 2015-16 | 1,811 | 269 / 3 | 306 Acts, joint resolutions included; 12 vetoes, 10 overridden |
| Texas | 2015, 2017 | 6,488, 6,806 | 1,282 / 41, 1,161 / 50 | 1,282 / 41, 1,161 / 50 (LRL, HRO) |
| Utah | 2015, 2016 | 766, 751 | 472 / 5, 423 / 3 | the same (le.utah.gov) |
| Virginia | 2015, 2016, 2022 | 2,194, 2,213, 2,163 | 774 / 26, 776 / 35, 807 / 33 | the same (LIS statistics; joint resolutions apart) |
| Washington | 2015-16 | 3,716 | 639 / 5 | 644 chapters with the special sessions; 5 vetoes stood (27 overridden) |
| West Virginia | 2015, 2016, 2017 | 1,629, 1,913, 1,820 | 244 / 18, 255 / 21, 246 / 16 | 243-244 / 18, 254-255 / 21, 246 / 16 |

Bills LegiScan shows sent to the governor with no outcome (Iowa's 34, Massachusetts's 21, a few elsewhere) were settled
from the states' own records on 2026-11-30 (below, "Bills left at the governor's desk, settled"), never as laws by default. Topics come from LegiScan's committee names, which
some states' tables don't name (Minnesota 2015-16: 31% of the file with no topic; 8% once the build's `light_topics()`
reads them: "Topics for bills the files leave without one", below). "What it does" from the states' own sources
(Maryland's synopses, Utah's API, ...) isn't read for these years (the hooks' what() returns nothing for them).

## Bills left at the governor's desk, settled (2026-11-30)

The owner's rule: a finished session should have no bill "on the governor's desk" unless the state's own records don't
say. `states/light_settle.py`: a hook's `settle(session, recs, data)` (run by states/light.py after `records()`, and on
files already written by `python3 states/light.py --settle ST [SESSION ...]`, with no new download) reads the state's
official record for each such bill and keeps what it found in `states/<st>/light_outcomes_<session>.json` ({"source",
"bills": {num: {stage, day, chapter, why}}}), so rewrites ask nothing. Outcomes read once by hand go in the same file
(`light_settle.kept(st)`). Never a law by the constitution's default. Counts (stage 4, amendments aside) before -> after:

| state | sessions | before | source | after (laws / vetoes) |
|---|---|---|---|---|
| Texas | 2019 | 132 | the FTP's bill histories, convert.py's reader: all local bills whose "Transmitted to the Governor" is the local-bill notice sent before referral; none reached the governor | 1,373 / 56 |
| Massachusetts | 2017, 2019, 2021 | 36, 10, 62 | the API's session laws and bill histories (as 2015) | 481 / 10, 260 / 2, 460 / 22 |
| Virginia | 2017, 2021, 2022 | 63, 8, 1 | the legacy LIS's bill pages (legp604.exe?211+sum+HB1927 still answers): "Enacted, Chapter N", approvals | 831 / 49, 560 / 0, 807 / 33 |
| Michigan | 2015-2021 | 4, 8, 23, 3 | each bill's status file (Public Act numbers; 2019-20's pocket vetoes) | 831 / 9, 617 / 8, 580 / 56, 445 / 75 |
| Nebraska | 2017-2021 | 6, 14, 7 | the Clerk's final worksheets, every law and veto (13 laws Open States lacked in 2021-22) | 325 / 6, 389 / 12, 351 / 1: as the worksheets |
| District of Columbia | 2015, 2017, 2021 | 9, 12, 4 | LIMS bulk data (enacted acts) | 196, 254, 174 laws |
| Arkansas | 2015-2021 | 1, 3, 2, 9 | each bill's page, the Acts list, the veto book | 1,289 / 1, 1,127 / 4, 1,092 / 0, 1,117 / 1 |
| Minnesota | 2015, 2017 | 6, 3 | the Revisor's status records | 184 / 5 (2015-16) |
| South Dakota | 2016-2021 | 5 | the API's Session Laws and style-and-form veto lines (by hand) | |
| Hawaii | 2015 | 2 | LegiScan's "(ConAm)" bills are constitutional amendments: 69 tagged "const" | |
| others, by hand | | 1-4 each | CO 2015 (Digest of Bills), KY 2016 (2016 Acts ch. 134), NJ 2014 ("CV PBH NO ACTION": pocket vetoes), MO 2015-19 (House exports), CT 2018 (governor's Bill Notifications), GA 2019 (governor's veto statements), CA 2015 (bill histories: recalled), OK 2019 (governor's list of overridden vetoes), NM 2015/2022 (bill pages), AZ 2018-22 (apps.azleg.gov), AL 2016-22 (ALISON, the governor's messages) | |

Alabama (2026-12-01): HB 227 of 2016 and SB 392 of 2018 settled (states/al/light_outcomes_2016/2018.json): the governor
returned each with an executive amendment, one house adopted it and the other never voted, so it died (as convert.py's
"Died: the Legislature didn't act on the governor's amendment"); HB 227's appropriation passed as HB 123 (Act 2016-248),
Baker Hill's Sunday sales as Act 2019-213. Left at the desk: SB 377 of 2018 and SB 323 of 2022, delivered on the last
days with no Act number in ALISON. The Secretary of State's act records (arc-sos.state.al.us, which ALISON links each
act to) refuse connections from here; Act 2022-374 is on no instrument in ALISON and falls among Senate bills delivered
April 6-7, 2022, so SB 323 may be that act (states/al/NOTES.md). Found on the way then, fixed 2026-12-01 (below): Open States' Massachusetts and Michigan files undercounted laws.

## Laws against the official counts (2026-12-01)

The owner: "if something isn't easy but it is important we need to keep trying." Each state's light laws and vetoes
against its own official list, and the fix where short (each state's NOTES.md has the details):

| state | session | before (laws / vetoes) | official | after | source and fix |
|---|---|---|---|---|---|
| Massachusetts | 2015-16 | 627 / 8 | 641 chapters | 641 / 8 | API session laws by OriginBill (states/ma/light.py `join_laws()`); ch. 334 of 2016 (an initiative) has no bill |
| Massachusetts | 2017-18 | 481 / 10 (8,190 records) | 629 chapters | 629 / 12 (7,261 records) | the same, plus every non-law bill's history read for vetoes (`vetoes()`); docket filings, orders and study orders dropped (`kept()`, as convert.py) |
| Massachusetts | 2019-20 | 260 / 2 (15,625 records) | 541 chapters | 541 / 5 (7,530 records) | the same; S2995 (the climate roadmap, pocket vetoed 2021-01-14) and S2990 added as records |
| Massachusetts | 2021-22 | 460 / 22 (17,108 records) | 564 chapters | 564 / 5 (7,883 records), done 2026-12-03 | the same; the sweep read 7,405 histories (36 with a governor's line). Of the 22 "vetoes", 17 were overridden or re-enacted as chapters (H4005-H4018 and others: now laws); the 5 left (H4792, H5052, H5123, S3091 returned with veto in August 2022; S3124 pocket vetoed 2023-01-05) are the bills whose last governor's line is a veto; 27 returned with amendments never taken up are stage 3 |
| Michigan | 2015-16 | 831 / 9 | 832 Public Acts on bills | 832 / 9 | the Public Acts Tables (`_pat_rows()`); LegiScan's HB 4001, not a law, settled from its status file |
| Michigan | 2017-18 | 617 / 8 | 957 acts, 954 on bills | 954 / 64 | the tables; vetoes from status files of bills that got far (`_sweep()`); 30 records added |
| Michigan | 2019-20 | 580 / 56 | 580 (178 + 402) | 580 / 56 | chapters filled |
| Michigan | 2021-22 | 445 / 75 | 445 on bills (167 + 278; 2021 PA 77 an initiative) | 445 / 75 | chapters filled; no new vetoes |
| Minnesota | 2015-16, 2017-18, 2019-20, 2021-22 | 184 / 5, 182 / 32, 118 / 0, 99 / 0 | the Revisor's session-law lists (vetoed bills get chapters too): regular sessions exactly these | 190 / 5, 189 / 33, 131 / 0, 113 / 0 | first-year special sessions' chapters added as "HFS1" records (`specials()`); 2020's seven special sessions (20 laws) left out (their numbers repeat 2019's); 2017-18 chapters filled |
| New Mexico | 2017 | 147 / 130 | the Legislature's database (LegInfo17.accdb, Legislation.ActionText): 74 "VETO." + 56 "POCKET VETO." = 130 bills; 147 laws (3 with line-item vetoes: HB 1, HB 2, SB 113); 277 sent to the governor (LegStats' HtoGov + StoGov); the ExecMessages folder has a message for each of the 74 vetoes | 147 / 130, unchanged | every bill's outcome agrees with the database; the press's 140-141 isn't a count of this session's vetoed bills (with line items and the May special session's 1 veto + 3 line-item it is 137) |
| Texas | 2019 | 1,373 / 56 | passed both houses = the FTP's enrolled texts: our 1,429 laws and vetoes are exactly those (1,398 enrolled files; the other 31 are HB 1500-1599, a folder without them) | 1,373 / 56, unchanged (2026-12-03) | every law and veto checked against its FTP history (convert.py's codes): all 1,429 agree. The vetoes against every House (76 days) and Senate (87 days) journal day (states/tx/light.py's `journal_check()`, kept in light_outcomes_2019.json's "journals"): the 16 vetoes the journals print (HB 1476 and SB 746 during the session, the 14 Senate bills' proclamations on the Senate Journal's last day) are exactly the records' 16 that aren't House bills vetoed after the session; the other 40 (House bills, June 15, 2019) are in no 86R journal (no list like 2023's DAY75 appendix) and rest on their FTP histories' E035. Run on GitHub (`-f state=tx -f sessions=2019 -f settle=true`): the Texas hosts don't resolve from the owner's computer. lrl.texas.gov not used (its robots.txt bars ClaudeBot) |

## Topics for bills the files leave without one (2026-12-01)

A file's `noTopic` (and data_check's "with no topic" LOOK line) counts the bills its writer gave no topic. The build then
tries again (`light_topics()` in build_data.py, in `load_light()`): the state's own `COMMITTEE_TOPICS` matched inside each
committee name (as Michigan's converter does; legiscan_records.py matches whole names only), then `COMMITTEE_WORDS`
(subject words in committee names), then the state's title words. What's left after that, per LegiScan-read session
(before -> after this round; precision first, each new rule read on a sample of the bills it newly gave a topic):

| state | session | no topic after the build, before -> after | what did it | sample read |
|---|---|---|---|---|
| Arizona | 2015, 2016 | 395 -> 217, 420 -> 240 | LegiScan's Arizona datasets list no referrals, but each history names the committees by code ("Assigned to House WM Committee"): states/az/light.py's `history_topics()` gives a bill with no topic its first committee's after Rules, for the codes whose bills read as one subject (`HISTORY_TOPICS`, by Legislature; Government, Government and Higher Education, Appropriations, Finance, Ways and Means, Commerce and Workforce Development, Water and Energy, Health and Human Services and the rest left out after reading them). Written into the files with `python3 states/light.py --topics az` from the kept zips (`legiscan_light.unpack_saved()`: no query) | 28 of 30 (a pipeline-safety bill in Transportation, a property-rights bill in Judiciary) |
| Arizona | 2017, 2018 (53rd) | 358 -> 237, 378 -> 251 | the same, from LegiScan's datasets for 2017-22, downloaded for this (7 queries: 1 getDatasetList, 6 getDataset; the owner's approval, 2026-12-01; zips kept with the others); the records stay Open States'. Codes: House Judiciary and Public Safety, Health, Education, Transportation (both houses), Banking and Insurance, Energy, Environment and Natural Resources. Senate Judiciary (election bills), Commerce (labor, vital records), Commerce and Public Safety, Natural Resources, Energy and Water (ag and env) read and left out | 28 of 30 (a drug-overdose review team, cash assistance) |
| Arizona | 2019, 2020 (54th) | 400 -> 361, 511 -> 471 | Education, Transportation, House Elections; Judiciary (election bills), Health and Human Services, Commerce, Transportation and Public Safety, Natural Resources, Public Safety (76%), Technology, Regulatory Affairs read and left out | 29 of 30 (sex offender registration in Education) |
| Arizona | 2021, 2022 (55th) | 535 -> 478, 508 -> 464 | Education, Transportation, House Criminal Justice Reform; Judiciary (12 of 16), Military Affairs and Public Safety (12 of 16), Government and Elections, Transportation and Technology read and left out | 27 of 30 (catalytic converter theft, regional councils, mobile home inspections in Transportation) |
| Minnesota | 2015-16 | 670 -> 635 | the House's Mining and Outdoor Recreation Policy -> "ag" (profile, old name) | 27 of 30 (ski liability, a steel resolution, the Iron Range office) |
| Pennsylvania | 2015-16 (and Open States' 2017-21) | 45 -> 31 (81 -> 71, 102 -> 91, 59 -> 44) | "liquor" in `COMMITTEE_WORDS` (the House's Liquor Control) -> "biz" | 30 of 30 |
| Texas | 2015, 2017 | 62 -> 52, 65 -> 55 | "government transparency" (the House's Government Transparency & Operation) -> "gov" | 20 of 20 |
| Arkansas | Open States' 2019, 2021 | 243 -> 165, 250 -> 140 | the profile's "State Agencies & Govt'l Affairs" (Open States' spelling) -> "gov" | 26 of 30 (lottery, emergency services, a public-safety grant, the athletic commission) |
| Illinois | Open States' 2017 | 1,471 -> 1,467 | the same "government transparency" | 4 of 4 |

Read and left out (under about 90% right): Iowa's Human Resources (renamed Health and Human Services in 2023) as
"health": 15 of 30 (child welfare, guardianship, child support are "human"); its Economic Growth; Arkansas's "CITY,
COUNTY & LOCAL AFFAIRS" as "local": 16 of 30 (alcohol, tobacco and firearms bills go there); reading "&" as "and" in
every state's names (it brought those in, Georgia's and Vermont's Ways & Means, and Pennsylvania's Senate Law and Justice,
whose liquor bills read as "safety": 17 of 22); Maryland's Judicial Proceedings and Michigan's Law and Justice (civil law,
corporations, open meetings: about half "safety"); West Virginia's Government Organization (about 60% "gov");
Minnesota's Legacy Funding Finance (arts and history as well as trails) and Civil Law and Data Practices Policy;
Hawaii's Open States committee codes (JUD takes anything; EDB reads as business but is small).

What's left, and why:
- Committees that take bills on any subject: Rules, Ways and Means, Appropriations, Finance, Budget, Capital Investment,
  Massachusetts's Steering, Policy and Scheduling and Bills in the Third Reading, Illinois's Assignments (Massachusetts
  2015-16: 461 left, nearly all these or no committee at all; Minnesota 2015-16: Capital Investment 266, Finance 256;
  Arkansas's Budget, Nebraska's and Oklahoma's Appropriations). No precise rule found: their titles already failed the
  state's title words.
- Arizona 2017-22 (237-478 a session after the above): mostly bills whose first committee takes any subject or more
  than one (Government, Judiciary, Commerce, Health and Human Services, the natural resources committees), and
  8-65 a session with no committee at all. A rewrite of one of those files (Open States' records) needs
  `--topics az` again.
- Vermont 2015-21 (about 250 a session): nearly all of them have no committee in the files (LegiScan's referrals), and
  Vermont's dataset zips aren't kept here (the workflow's cache has them); titles only.

## New York 2015-16 (2026-12-01)

| state | session | source | bills | laws / vetoes | official |
|---|---|---|---|---|---|
| New York | 2015 (2015-16) | **official**: the Senate's OpenLegislation API, /api/3/bills/2015?full=true (states/ny/light.py: 267 requests of 100, a second apart, about 9 minutes; fetch_bills.slim(), then the site's own converter) | 12,458 (same-as pairs one record; 100 constitutional amendments) | 1,108 / 225 | chapters 1-589 of 2015 and 1-519 of 2016, none missing (NYPIRG 589; Legislative Gazette 519); vetoes 129 in 2015 (veto numbers 185-313 after the budget's 184 line items) + 96 in 2016 + one pocket veto 2017-02-01 = 226, one of them in a record with its signed 2016 reintroduction (S1555 with S6630/A9289) |

New York's light file is data/light_2015.json.gz (New York's files are in data/ itself; download.yml's and publish.yml's
"Use git's light history files" step names data/light_*.json.gz too). Every record has the API's summary; the Senate
sponsors' memos are read but give no `what` (only records without a summary get one). Sponsors' parties from
data/seat_parties.json, the seat each sponsor held. A local build of New York shows 2015-16 in the odds and /compare/ and
writes issues_2015.json (1,496 bills on issues, each linking to the Senate's page for the 2015 bill). Details in
states/ny/NOTES.md.

## Identical House and Senate bills in the older years (2026-12-01)

The states whose newer sessions make identical House and Senate bills one record (states/twins.py) pair their light
history too where it carries what their rule reads: Virginia, Iowa at build time (`light_twins()`), Maryland and Texas by
title, Florida and Alabama when written (their converters' links). Mississippi, Kentucky, Indiana and West Virginia's
light files were written (2026-11-24 to 11-30) before their converters paired bills, and keep only part of what the rule
needs:

- **Mississippi 2015-22: paired.** The rule reads the long titles, which the light records keep as their summary, cut at
  600 characters. `python3 states/light.py --twins ST [SESSION ...]` (the hook's `twins()`, no download; the counts redone,
  "twinsAdded" in the header) pairs the records whose summary is whole: under 600 characters and ending in a period (a few
  of these years' long titles stop mid-sentence in the source). On 2024-26, against the converter's full rule, the whole
  ones found 138 of its 207 pairs and nothing else; the cut text would have made 33 wrong pairs (long titles that differ
  after the cut). Pairs: 2015 73, 2016 75, 2017 97, 2018 65, 2019 97, 2020 72, 2021 50, 2022 56 (585; one both law, HB 516
  and SB 2816 of 2021, chapters 343 and 435). Two samples of 20 read: 40 of 40 the same proposal.
- **Kentucky and Indiana 2015-22: not paired.** The light files keep KY's official title ("AN ACT relating to adoption.")
  but not the LRC's summary of the original version, and IN's short title and the generic "A BILL FOR AN ACT to amend the
  Indiana Code concerning ..." but not the digest. Tried on 2024-26 against the full rule: KY's title alone agrees on 64 of
  157 pairs it makes (different bills on one subject: HB 164 and SB 210 of 2025, "Adoption"), IN's short title on 20 of 68.
  Both hooks read the full record through the converter, which now pairs, so a redo (light-history.yml with `redo`) would
  pair them by the full rule; tried locally on 2015, both servers answered too slowly from here (KY about 5 pages a
  minute; IN 42 of the first 100 bills unreadable), so it's for GitHub's runners.
- **Washington 2015-20: paired (2026-12-05)** from the Legislature's own Companions field, read again per bill by the
  hook's `twins(session, recs, scratch)` on GitHub (`gh workflow run light-history.yml -f state=wa -f twins=true`; the
  workflow's `twins` input runs `states/light.py --twins` and commits each file; a hook whose twins() takes `scratch`
  keeps what it read under LIGHT_KEEP, so a stopped run resumes). 690, 694 and 749 pairs (states/wa/NOTES.md).
- **West Virginia 2015-22: not paired.** The rule needs the pages' "SIMILAR TO" and the introduced versions' official
  titles; 2018-22's light records (the Legislature's pages, through the converter) keep neither (the hook skips the text
  versions, so even a redo couldn't), and 2015-17's are LegiScan's (its "Similar To" links exist, but not the official
  titles). On 2024-26 the short titles alone find 26-43 "pairs" a year, of which 7-10 are the converter's.
- `same_words()` reads a record's history length only for choosing the lead, so it takes light records (no lines) as they
  are; test/data_check.py's check_light() runs check_twins() on light files that hold pairs.
## Bills that became law inside a larger bill (2026-12-01)

The odds chart's "Became law inside a larger bill" counts the older years too. states/part_of.py reads history lines,
which a light file doesn't keep, so `states/light.py`'s `mark_part_of()` runs part_of.py's own `find()` while the file is
written (after `correct()` and `settle()`, so the stages are final) and keeps the answer on each record as `partOf`
([the law's number, its chapter, the law's day YYYYMMDD, the day the bill's own history says so], as build_data.py's
part_of() gives the full sessions). The readers keep each record's history as its version's `actions` until then
(states/openstates_records.py, states/legiscan_records.py; converters' records have them already); `VERS_KEEP` leaves them
out of the file. Only laws (find()), not into(): in a finished session a bill that went into one that never became law is a
bill that stopped. build_data.py's compute() reads `partOf` for light sessions (`light_inside`): outcomes()' ninth count and
the steps' committee counts (`OMNI_REC`), as part_of() does for full ones. data_check's check_light LOOKs at each file's
count and FAILs on a `partOf` naming no law of the file or on a bill that reached the governor itself.

**Files already written:** `python3 states/light.py --partof ST [SESSION ...]` (light-history.yml's `partof=true`) reads
the source's history lines again (`histories()`): LegiScan's datasets from their kept zips (`legiscan_light.unpack_saved()`,
no query), else the hook's fetch() (an Open States bulk file is one download a session; a converter's source as the
first time), puts them on the file's own records by number, and writes only `partOf` (and "partOfAdded").

part_of.py changed for these sources (the full sessions checked against HEAD's rules: NE, VA, CT, WV, MI, DC, MN, NM, KS
2023-26 unchanged but for 4 Virginia bills): numbers are matched without the version letter only after every number as
written (Open States lists Nebraska's LB1034A, the appropriation bill, before LB1034, which then took LB1034's bills),
and without zeros padding the number (Michigan's "SEE Sb 0133"); Virginia's law side, "Incorporates HB230 (Freitas)"
(`INCORPORATES`), counts where the bill's own lines don't say it, because LegiScan's Virginia datasets cut the bill's side
to "Incorporated by Finance " and Open States' 2017 and 2021 files keep few of either (in 2023-26 it adds HB1868 and
HB1883 of 2023, HB384 and SB190 of 2024: each one's law took in its subject); and Michigan's profile reads "S  848" as SB848
(`part_of_number()`).

| state | sessions | source and wording | bills marked (full sessions: 2023-24 / 2025-26) | read |
|---|---|---|---|---|
| Nebraska | 2015, 2017, 2019, 2021 | LegiScan 2015-16, Open States 2017-22: "Provisions/portions of LB197 amended into LB324 by AM662" | 163, 137, 216, 223 of 1,184-1,372 (423 of 1,553 / 284 of 1,366: the 2023 filibuster session packaged more) | 20 of 20 against nebraskalegislature.gov's bill pages |
| Virginia | 2015-2022 | LegiScan 2015-16, 2018-19, 2022: the law's "Incorporates SB857"; Open States 2017, 2020-21: "Incorporated by Labor and Commerce (HB789-Bagby)" and "Incorporates" | 69, 58, 23, 65, 63, 236, 20, 33 (about 3% a year; 2017 and 2021 low: Open States' histories there are partial; 2020 8%) (13 / 58 / 37 / 58 in 2023-26) | 24 of 24 against the source's lines and both titles (legacylis.virginia.gov didn't answer the owner's computer) |
| Michigan | 2015, 2017 | LegiScan 2015-16, Open States 2017-18: "For Final Disposition Of Budget, See Hb 5294" (department budgets into the omnibus) | 17, 16; 2019, 2021: 0 (their records have no such line) (0 / 0) | 31 of 31 (every one) |
| Congress | 2015, 2017, 2019 | GovInfo BILLSTATUS: "incorporated this measure in" | 0 (1 in 2025-26) | |
| Minnesota | 2015, 2017, 2019, 2021 | House Research's summaries of the omnibus laws ("[H.F. 764]", "[HF 1509, Nash.]"), read by states/mn/folded.py's own rules (states/mn/light.py's `cited()`, kept in light_outcomes_<session>.json's "cited"; below) | 28, 39, 36, 4 (105 / 21) | the 22 sampled, against the summaries' own text: all right; a scan of every citation matched by one shared word found 2 staff slips, left out (`NOT_CITED`) |

**Minnesota (2026-12-01)**: its histories never say it; House Research's (and, for 2022, the Senate's) summaries of each
omnibus law name the bill each provision came from, as the full sessions read them (states/mn/folded.py).
`python3 -m states.mn.light 2015 2017 2019 2021` (states/mn/light.py's `cited()`) lists each session's omnibus laws
(states/omnibus.py's Minnesota rule on the file's titles: 20, 16, 13, 20, special sessions included), reads House Research's
lists for the Legislature and its first special session (billsum.aspx?ls=91 and ls=91-2019-1; robots.txt bars only
/Fiscal2/), the Senate's summary API (before 2023 it lists PDFs only for 2022 and a few special sessions), and the PDFs of
the laws and their companions (20, 11, 11, 20; about 90 requests a run with the lists, a second apart, 3 minutes), lays
them out as fetch.py does (the light record's title as the description, its law day as the action date) and runs
folded.part_of_cited() unchanged. The answer is kept in states/mn/light_outcomes_<session>.json ("cited", "citedRead"),
which the profile's part_of_cited() reads for a session with no data folder, so a rewrite (or `--partof mn`) asks nothing
again. Companions came from the sources' own links, the Revisor's status records not answering the owner's computer
(TLS "bad signature", 2026-12-01): LegiScan's "Similar To" (2015's kept dataset; getBill for 2017-19, 22 queries) and Open
States' related bills (2021), for the omnibus laws only (`MATES`). folded.py now also reads the older summaries' dates
(`dated_old()`: "FILE NUMBER:" headers until 2018, the date apart from its "DATE:" label); the full sessions' answers are
unchanged. Most older summaries cite nothing: the bills come from the public safety omnibus laws (SF 878 of 2015, 24; HF
470 of 2017, 39; the 2019 First Special Session's SF 8, 32), the 2015 liquor bill (SF 1238, 4), the 2019 special session's
state government bill (SF 10, 4) and 2021's veterans article (HF 1952, 4). Left: 2017's elections summary lists its bills
in a sentence ("It contains all, or portions of, the following bills:"), which folded.py doesn't read; a regular-session
omnibus bill whose contents passed in a special session (2017, 2019, 2021: most budget areas) is neither the law nor its
companion, so its summary's citations don't count; the 2015 and 2017 special sessions' Senate laws have no companion in
LegiScan; 2015's public safety summary is the House's April engrossment (a conference can drop a provision); the enacted
texts weren't read (the Revisor didn't answer).

Not done, and why:
- **Connecticut** (2015-21, the FTP archive's bill_history: "INCORPORATED IN"): ftp.cga.ct.gov didn't answer the owner's
  computer on 2026-12-01. Run `gh workflow run light-history.yml -f state=ct -f partof=true` (five files a session). The
  full sessions find 0-2 a year.
- **District of Columbia** (2015-21, LegiScan's descriptions, "Provisions of this bill have been incorporated into Bill
  ..."): its LegiScan zips are only in the workflow's light-keep cache, and LIMS's bulk data has no notes. Run
  `-f state=dc -f partof=true` (one dataset-list query; the law library read again). Whether LegiScan's descriptions carry
  the notes isn't checked. The full sessions find 5-8.
- **West Virginia**: Open States' 2018-22 files have no such lines; LegiScan's 2015-17 have three, "Amended to include the
  provisions of H. B. 2816", worded unlike part_of.py's (`INCLUDES` needs "amendment ... adopted"): left out. The full
  sessions' come from the Legislature's own status list.
- Kansas's and the other states' supplemental-note wording: not in the light sources (titles and short descriptions only).

## Vetoes overridden later (2026-12-03)

Massachusetts 2021-22's sweep found 17 "vetoes" that were laws (overridden or re-enacted). Every light file's vetoes were
then read against their source's histories: `python3 states/light.py --overrides ST [SESSION ...]` (LegiScan's kept zips,
no query; Open States' files downloaded again; the converter's own path for Hawaii, Arizona and Iowa), which notes each
session checked in states/<st>/light_overrides.json; legiscan_records.py and openstates_records.py now read override
lines themselves (states/overrides.py), so a rewrite gets them right. Found (laws / vetoes, before -> after):

| state | session | before | after | the bills |
|---|---|---|---|---|
| Kansas | 2015-16 (LegiScan) | 215 / 4 | 217 / 2 | SB 117 (May 5, 2015) and SB 280 (June 1, 2016): "Motion to override veto prevailed" in each house, no override event in LegiScan's progress; the official 219 laws "two over a veto" and 4 vetoes count these two twice, so 2 laws are still short |
| Kansas | 2017-18 (Open States) | 221 / 4 | 222 / 3 | SB 30 (the 2017 income tax bill, overridden June 6, 2017) |
| Kansas | 2021-22 (Open States) | 207 / 21 | 216 / 12 | SB 50, HB 2183, HB 2332, HB 2166, HB 2058 (May 3, 2021), SB 355 (February 2022, after reconsideration), HB 2448, HB 2252, HB 2387 (2022) |
| Hawaii | 2015-16 (LegiScan) | 506 / 16 | 507 / 15 | SB 2077, overridden July 20, 2016 |
| Hawaii | 2019-20 (Open States, converter) | 359 / 26 | 360 / 25 | SB 126, Act 9 of 2020 (signed the day after its item vetoes) |
| Hawaii | 2021-22 (Open States, converter) | 562 / 46 | 565 / 43 | HB 54, HB 1299, SB 589: vetoed July 6, 2021, passed again in the special session, Acts 6, 9 and 8 of the 2021 Special Session (states/hi/convert.py let a veto stand over any Act without two override votes) |
| Maryland | 2017 (Open States) | 848 / 86 | 849 / 85 | HB 978, overridden April 6, 2017 (chapter 29) |
| Utah | 2018 (Open States) | 472 / 3 | 474 / 1 | HB 198 and SB 171, overridden in the veto override session of April 18, 2018 (Open States' "override Governor's veto" lines name no house) |
| Utah | 2022 (Open States) | 477 / 1 | 478 / 0 | HB 11, overridden March 25, 2022 |

Checked, no change: Arkansas, Arizona, Colorado, Florida, Iowa, Illinois, Massachusetts, Michigan, Minnesota, Nebraska,
Pennsylvania, South Carolina, Texas, Virginia, Washington and West Virginia's LegiScan and Open States sessions (vetoes
with a later override line in one house only: Virginia 2015-19's House overrides the Senate didn't join, Kansas 2021's
SB 58, SB 160, SB 199, SB 493, Arkansas 2021's SB 301). Not checked from here: the converter's LegiScan states (Maine,
Tennessee, Rhode Island, Oklahoma, Vermont, the District with vetoes), whose zips GitHub keeps: `gh workflow run
light-history.yml -f state=<st> -f overrides=true` for each (their converter reads override lines, and Maine's were
corrected from the bill pages). The official converters' light years (Idaho's 34 vetoes read from each bill's page:
all stood) read the same way as their full sessions, which test/data_check.py now checks.

## Special sessions (2026-12-10)

`python3 states/light.py --specials ST [SESSION ...]` (default the hook's `SPECIALS`) adds the special sessions' bills to
light files already written: read with the state's own fetch and converter code into a scratch folder, numbered "HBXA1",
marked `xs`, each version with its own `link` (build_data.py's issue pages use it before `billUrl`), out of `counts` (its
"special" and "specialLaws" give theirs) and of the statistics (`apart()`). The regular session's records aren't touched;
a second run replaces what the first added; a redo of the file (`states/light.py ST`) carries them over. A two-year
session's file takes both years'. The file's "specials" says when, which and from where. Nothing is written unless every
bill of a session was read; with `LIGHT_KEEP` set, the next run goes on.

A state's hook gives `specials(session, scratch)` (a list of `SP.Special`, or None when not finished), optionally
`correct_special(sp, recs)`; or `special_records()` where the light reader isn't the converter (Mississippi, Minnesota).
On GitHub: `gh workflow run light-history.yml -f state=ca -f specials=true`. Utah's hook reads
`states/ut/light_codes.json` (wordings' action codes, learned from 2025-26's bills).
Which states are done: notes/special-sessions-2015-22.md.
