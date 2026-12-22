# Alabama

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Alabama (built 2026-11-08):** `python3 states/al/fetch.py` reads ALISON's GraphQL endpoint (see its docstring) into
  data/al/<year>/; `python3 states/al/contacts.py` (every year) builds the contacts from members.json and committees.json
  (no web pages). A page a year (`YEARS = 1`): one regular session, 30 legislative days within 105 calendar days, from the
  first Tuesday of February (the second Tuesday of January in an election year, the first Tuesday of March the year
  after: `opens()`); each year's last day is in `STATE.dated` (add each year's). Special sessions are left out.
  `states/al/convert.py` reads the history lines, which within a day aren't in order: sorted by day, then house of origin /
  second house / between the houses and the governor, then step (`kind_of()`'s rank). "Read for the first time and referred
  to the House Committee on X" (the "Pending Committee Action" status lines are dropped); "Reported Out of Committee"
  (committees report favorably or not at all); "Third Reading in House of Origin" with a roll call is the vote on the
  bill's Budget Isolation Resolution (three-fifths, to take it up before the budgets), not the passage; "Motion to Read a
  Third Time and Pass [as Amended] - Adopted Roll Call 59" is the passage (2024's roll-call field sometimes holds the BIR's number: the
  line's own number decides); "Concur In and Adopt" by the first house, "Non-Concur and Appoint Conference Committee" and
  a conference report adopted by both; "Currently Indefinitely Postponed" ends a bill (often its companion passed instead:
  `endedNote()`); "Ready to Enroll"/"Enrolled" passed both houses; "Delivered to Governor"; "Enacted" with the Act number
  (`STATE.lawWord` "Act", chapter = 312 of "2025-312"); "Pocket Veto"; "Pending with Executive Amendment" (the governor's
  proposed amendment). SB 346 of 2026 passed the House and went back to committee with no line saying so: a status
  "Pending Committee Action in X" undoes that house's passage. Constitutional amendments are bills ("(Constitutional
  Amendment)" in the byline, the subject "Constitutional Amendments Statewide", a short title ending "Constitutional
  Amendment", or an official title "Proposing an amendment"): tagged "const", three-fifths of each house's members, then
  the voters (`amendmentOnce`, `ballotLine()`); they get Act numbers and go to the Secretary of State (a few local ones
  are also "Delivered to Governor" and "Enacted"), so they stop at stage 3. Local bills (a county as the subject, "(N &
  P)" in the byline or a local notice, or a local or county legislation committee; not "Statewide" amendments) are narrow
  kind "place": 151, 182 and 187 a year (their counties: states/places.py, which since 2026-11-30 also reads the synopsis's
  opening "Relating to Chilton County;" and "Class 1 municipalities, (Birmingham)" titles: 20 more placed, 37 left). Roll calls name every member (Y, N, A abstain, P pass: both shown as
  "Abstained"); only the bill's passage, concurrence and conference-report votes are the bill's (BIRs and amendment votes
  are history lines: "Amendment adopted (Orr's motion), 32-0"). Seats "S:12", "H:45" by full name from the member records
  (past members keep their records); Matt Woods moved from House District 13 to Senate District 5 (`P.MOVED`). 2026's House
  roll calls 273-596 count Kristin Nelson (sworn in then) without naming her: `roll_call()` puts back the year's members
  missing from the list when one group is short by exactly that many. 2024's Senate roll call 607 (a BIR) lists senators
  of decades ago; names that don't resolve are dropped when a list is longer than the house. "What it does": the act's
  summary for a law ("From the act's summary."), else the Legislative Services Agency's synopsis of the bill as introduced,
  its "This bill would ..." sentences first (`synopsis_text()`); HB 66 of 2024's summary has a replacement character for an
  apostrophe. Bills first read after they were engrossed (the endpoint gives only the newest text, which has no synopsis)
  get it from their introduced PDF (2026-11-22: fetch.py's `intro_pdfs()`, once a bill, general bills that aren't laws
  with an act summary; 76 such bills in 2026, more in finished years, read as each run's time allows). Checked on HB 1,
  HB 37, HB 97, HB 123 and SB 26 of 2026. Shows after the next download runs. **Measured 2026-12-03 (the coverage chart's 88%):** of the
  bills with no "What it does" on the published site (151 of 2023's 876, 128 of 2024's 794, 167 of 2025's 893, 154 of
  2026's 957), 557 of 600 are local bills or local amendments (a county, city or town; annexations): the Legislative
  Services Agency writes no synopsis for them (HB 284 of 2026's introduced text has none) and their official "Relating to
  X County; to ..." title is already shown as the summary. The other 43 are mostly more annexations and local
  measures (named by municipality), statewide constitutional amendments whose enrolled text has no synopsis (SB 5, HB 380,
  SB 271, HB 511 of 2026) and a handful of general bills (SB 14 and SB 347 of 2025); no other official source says more. Nothing built. Topics from the Legislature's subjects (`SUBJECT_TOPICS`; a county is "local") and committees. Titles are
  the short titles; the summary is the official "Relating to ..." title. Bill links: ALISON has no page per bill, so the
  newest text PDF, the introduced PDF and the Secretary of State's act page. Earlier years linked by identical short title
  (four words or more), never laws or appropriations. Governor (Kay Ivey, term-limited; a new governor takes office in
  January 2027: add to `GOVERNORS` and legislatures.json) 6 days (Sundays excepted) in session; 10 days after adjournment,
  then a pocket veto (sec. 125; checked 2026-12-21: the six days are calendar days without Sundays, Opinion of the
  Justices No. 104, 252 Ala. 541 (1949); the ten days count Sundays and need approval and deposit with the Secretary of
  State, State v. Eley, 423 So.2d 303 (Ala. Crim. App. 1982), Ex parte Coker, 575 So.2d 43 (Ala. 1990); no holding says
  whether the "five days before the final adjournment" are calendar or legislative days: calendar here); override a majority of each house's members ("majority"). Leaders: Speaker Nathaniel Ledbetter,
  President Pro Tempore Garlan Gudger (the members list also gives Matt Woods that title; dropped); the Legislature elected
  November 2026 organizes in January 2027. Totals (Act-numbered bills, as the data has them): 2024 302 laws and 17
  amendments (Acts on bills; Act numbers up to 453 include joint resolutions, not downloaded), 1 pocket veto (HB 446); 2025
  305 laws and 5 amendments (the governor's office announced 287 bills and 147 resolutions signed: not reconciled); 2026
  366 laws and 34 amendments; SB 240 of 2026 got an executive amendment the Legislature didn't take up before adjourning,
  and died (the news; its history shows only "Delivered to Governor"). A bill still at "Delivered to Governor" 10 days
  after sine die (`P.SESSION_ENDS`, kept with profile.js's `STATE.dated`) is stage 6: "Not signed: died after the session
  (pocket veto)", or "Died: the Legislature didn't act on the governor's amendment" when the history shows the
  amendment; SB 240 gets the first. The governor's site has no veto lists. Separate Senate (35) and House (105)
  districts by city, town or county (`states/al/towns.py`, from the Census Bureau's 2024 district files). Shared change
  made for Alabama: the "reintroduce it in January" ask (`reintroAsk()`) names the month the next session opens
  (`STATE.opens()`, March in 2027), where a state has `opens`.
- **2023 (added by the window 2026-11-16; read 2026-11-21):** ALISON's 2023 history is in its older wording ("Introduced
  and Referred" with the committee in its own field, "Reported Favorably", "Read a Third Time and Pass", "Indefinitely
  Postpone", "Sent to Governor on May 25, 2023 at 12:00 PM", "Assigned Act No. 2023-291.", "Executive Amendment"), which
  the converter had read as other lines: bills that passed one house showed as on its floor (46 failed the "refers them
  to a committee" check). `old_wording()` puts each in the newer wording for a year whose history has "Introduced and
  Referred"; within a day the older lines keep their file order (a "Reconsider" sits between a passage and "Read Again a
  Third Time and Pass"). Its passage lines say "Pass" for lost votes too (SB 181, 11-20): the tally decides. The governor's
  list names HB 58, never out of committee (dropped). Last day June 6, 2023; four local bills delivered June 1 and never
  numbered (HB 411, 449, 506, 508) are pocket vetoes. Totals: 396 laws, 4 pocket vetoes.
- **Committee agendas (2026-11-22):** `agendas()` in states/al/fetch.py (every full run, after the members) asks ALISON's
  GraphQL endpoint for `meetings` from yesterday to 22 days ahead with their `agendaItems` (the query the site's "Today's
  Schedule" page sends; one request) and writes data/al/<year>/agendas.json ({"HB61": [["House Economic Development and
  Tourism", "2026-02-04T14:30:00"]]}); `agendas()` in convert.py keeps meetings from today on. Times come in UTC and are
  saved as Montgomery's (America/Chicago). "Judiciary (Senate)" becomes "Senate Judiciary"; canceled meetings say so in
  the description or location ("CANCELED", "**MEETING CANCELED**", "Cancelled") and are left out; only HB/SB items are
  kept (Rules agendas also list resolutions; "SCF" items are calendars). A meeting's status is "Released" once posted,
  "Closed" after it. Tested by running it as of 2026-03-03 (past meetings come back the same way): 106 meetings, 344
  bills, every key a 2026 record. Not yet seen live in a session. A failed request keeps the last file.
- (2026-11-22) Emails: one member record's email is "SL Jones@ballhealth.com" (a space): contacts.py leaves out an email that isn't an address (data_check's "emails that aren't addresses" FAIL).
- **Companion bills are one record (2026-11-29, as Virginia's; states/twins.py).** ALISON's bill list names a bill's
  companion in the other house (`companionInstrumentNbr`: SB 27 and HB 101 of 2024), always both ways: 50, 75 and 89
  pairs in 2024-26 (the history's "SB199 Substituted for HB327 a Companion Bill" lines are all among them). `twins()` in
  convert.py makes each pair one record (the further bill leads; never two that reached the governor with different
  results); bills 844 / 968 / 1,046 -> 794 / 893 / 957. Laws: 301 + 1 passed twice (HB 433 and SB 316 of 2024, Acts 421
  and 411) = 302; 305; 360 + 6 = 366 (the site's counts before). The field marks only some companions: same-titled House
  and Senate bills it doesn't pair (the budgets, HB 134 and SB 67 of 2024; about 60-85 a year) stay two records, and the
  light history (2015-22) is unpaired (titles can't stand in), so its sessions count bills about a tenth higher (2022: 873).
  The light files (written 2026-11-24, before `twins()`) keep no companion field, and their source isn't on this computer.
  states/al/light.py runs the converter's own `load_session()`, which now pairs by `companionInstrumentNbr`, and
  states/light.py keeps "twinLaws"/"chapter2"/"twinVetoes" (2026-11-29), so `gh workflow run light-history.yml -f
  state=al -f redo=true` pairs them if ALISON's lists for 2015-22 fill the field (not checked: the field may be empty in
  older sessions, which leaves them unpaired, never wrongly paired). Compare laws per year before and after.
  `STATE.endedNote()` reads only the lead's own lines (a paired companion's "Indefinitely postponed" isn't the record's).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's passage "(as amended)" with no "Concur In and Adopt" or conference report adopted by both (`amended_by`); `conf` from "Non Concur and Appoint Conference Committee", "Accede", reports. 3 in 2024 (1 in conference), 1 in 2025 (1); HB 602 of 2025 is two companions each passed by its own house, left unmarked; checked HB 85, HB 152 of 2024, SB 5 of 2025. **2026 has none (checked 2026-12-03):** no
  bill sits at stage 2 with both houses' passage; every one of the 2026 bills that went back for concurrence or to a
  conference ended agreed and became law (checked against the Legislature's history lines: HB 475, SB 32, SB 57, SB 174,
  SB 199, SB 341 of 2026, all "Concur In and Adopt" by both; and again HB 85, HB 152, HB 201 of 2024 and SB 5 of 2025,
  the marked ones, none ever adopted by the other house; HB 151 of 2024, the lottery amendment whose conference report
  fell short in the Senate, is an amendment, which isn't marked). The coverage chart's "No" for 2026 is a true zero. Fixed
  then: HB 475 of 2026's tabled motion to non-concur ("Butler motion to Non-Concur and Appoint Conference Committee- Smith
  to Table Motion", 68-31) showed as "The House refused to agree"; a tabled one is now skipped (the only such line, 2023-26).
- **Light history's "What it does" (2026-11-29):** states/al/light.py now also reads each bill's newest text (fetch.py's
  read_texts(), 20 a request: about 60 requests and 3 minutes a session), so the converter gives the light records the
  summary the site's sessions have (the act's "Relating to ..." title) and, for records without one, the act's summary or
  the synopsis as `what`. 2015-22's texts glue each line number to its line ("8SYNOPSIS: ...", or at the line's end in
  some): `glued()` in fetch.py takes them off (texts with tabs, 2023 on, are untouched: 2024-26's texts.json unchanged).
  Tried locally on 2015 (file not committed): 975 of 1,021 records got a summary; the texts also mark 7 bills as
  constitutional amendments (HB 51, HB 184, SB 25, SB 35, SB 70, SB 172, SB 421), which were laws before: 329 -> 322 laws,
  as the conventions say (amendments stop at stage 3). Issue matches in 2015 87 -> 99. Needs the redo above:
  `gh workflow run light-history.yml -f state=al -f redo=true` (all eight sessions, about 5 minutes each).

- **Older years left at the governor's desk, settled (2026-11-30):** 2020 HB 366 ("Died in the Basket"), 2021 SB 94 (the governor's statement: vetoed), 2022 HB 134 (Act 2022-222); states/al/light.py's settle(), kept in states/al/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
  2026-12-01: HB 227 of 2016 (the WIRED money) and SB 392 of 2018 (Baker Hill's Sunday sales) died on the governor's
  executive amendment: the governor returned each "without the Governor's signature" with an amendment; the house of
  origin (HB 227) or the Senate (SB 392) adopted it and the other house never voted, so neither went back to the governor.
  Stage 6 with convert.py's wording for this case. Confirmations: the same appropriation passed as HB 123 (Act 2016-248);
  Baker Hill's Sunday sales came in Act 2019-213 (the Legislative Services Agency's local-law compilation for Barbour
  County, beta.alaleg.gov/files/pdf/lsa/Legal/Local_Laws/LL_<COUNTY>.pdf, no robots.txt). SB 377 of 2018
  and SB 323 of 2022 (both Colbert County's), settled 2026-12-10 as pocket vetoes: the Legislative Services Agency's Index
  to Acts of 2018 (files/pdf/lsa/Legal/publications/ActsIndex_2018.pdf; 2019's answers too, 2021-23's 404) lists every
  act, 1-579, and no SB 377; the TimesDaily reported "Colbert internet tax bill dies on Ivey's desk" (headline only).
  Act 2022-374 is on no instrument in ALISON, still unexplained.

- **Bills about one place (2026-12-01, states/places.py):** local bills whose title names no place take the county the Legislature's subject names ("Henry County"; the record's `placeField`, `field_places()`): 10 more of 2024-26, all read (HB 428 of 2024, SB 347 of 2025's Class 1 mayor's salary, subject "Jefferson County"). A city the title names wins when it reaches into another county (Birmingham: Jefferson and Shelby). Left: 25, mostly "Class 2 municipalities" with "Counties & Municipalities" as the subject.

- **ALISON moved to alaleg.gov; its GraphQL endpoint refuses programs (found 2026-12-02 by the accuracy check's reader).**
  Between GitHub's runs of 2026-12-01 22:55 UTC (the last request answered) and 2026-12-02 00:55 UTC (every request
  "HTTP 308"), the Legislature replaced ALISON with a new site, https://alaleg.gov/ (also beta.alaleg.gov; CMS at
  cms.alaleg.gov). Every alison.legislature.state.al.us address now answers "308 Permanent Redirect" to the same path on
  alaleg.gov (nginx). What answers there (checked from this computer, a handful of requests, User-Agent statebilltracker.org):
  - Pages: 200. No robots.txt (/robots.txt is the site's HTML page); each page says `<meta name="robots" content="all">`
    (the build's NEXT_PUBLIC_ROBOTS "all").
  - https://alaleg.gov/graphql (and beta.alaleg.gov/graphql): **403 with an empty body from nginx**, for GET and for a
    plain POST of `{ __typename }`, while the site's pages answer 200 from the same connection. Not a Cloudflare/WAF
    challenge (no challenge page, no cf- headers): an access rule on the endpoint. The site's own page scripts (Next.js,
    urql) still post to https://alaleg.gov/graphql (the page config's NEXT_PUBLIC_FE_GRAPHQL_URL), with
    `credentials: "include"` and a header `x-requested-with: XMLHttpRequest`; the site also has a Microsoft (Azure AD)
    login for staff. We did not send the browser's header or cookies to get past the 403 (that would be working around
    the rule; a test of it was refused here on that ground). gql.api.alison.legislature.state.al.us (the old API host)
    answers "Cannot GET /" (404) and was not tried further for the same reason.
  - The bills themselves aren't in the pages' HTML (the bill search fills in from the endpoint in the browser), so there's
    no page to read instead.
  - Effect: nothing lost yet. 2023-26 are finished and fully read (data/al/<year>/state.json "finished"), so the runs ask
    only for members, committees and agendas, which keep their last copies. The first 2027 download (session opens March 2,
    2027; prefiled bills from about January) would get nothing. Until 2026-12-02 fetch.py retried a 308 as a passing
    failure and the job stayed green; now a redirect stops the run as "refused, moved to <address>" and a refused run exits
    1, so the Download step fails, last_checked isn't renewed, and check_site.py's freshness() reports Alabama after two
    days (the page's "the daily update is behind" notice shows too, from then; since 2026-12-08 the known wait below
    replaces both).
  - Asked: websupport@al-legislature.gov (the site's Support page: "For technical support please contact ...") for
    permission and the endpoint's address for programs, or another feed: sent 2026-12-02 (notes/data-requests.md).
    When an answer allows it: change ENDPOINT in fetch.py (and tools/accuracy/al.py), and check the queries' field names
    still answer (the new site may have renamed some), then a full run of 2026 to compare with the saved copy.
  - **Members and committees from the ordinary pages? No (checked 2026-12-08, the owner's question; 9 page requests,
    2 s apart, fetch.py's User-Agent, no /graphql, no browser headers or cookies).** /house/leaders-and-members/members,
    /members-list and /leaders, and /senate/leaders-and-members/members serve only the site's frame and menus: no names,
    districts, parties, emails or phones in the HTML or in its Next.js payload (self.__next_f; no __NEXT_DATA__), which
    carries only the menus and the page config (the GraphQL address). The browser fills the lists in from the endpoint.
    /committees/house and /committees/senate do serve a table in the HTML, but only each committee's name, clerk, clerk's
    email and phone and room (the first 15 of 33 House committees; the rest page in from the endpoint), and no members,
    chairs or links to committee pages. So nothing to read instead: members and committees stay frozen at their
    2026-12-01 copies (with the 2026 winners from states/al/elected_2026.json: contacts.py's `sitting()`).
  - **Known wait (2026-12-08, the owner):** states/al/waiting.json (until 2027-01-15) makes the page say "Alabama's
    Legislature moved to a new website on Dec 2; updates resume once it gives us access." instead of "the daily update is
    behind", and check_site.py list the stopped download under "Known waits" instead of failing, but only while fetch.py's
    refusal note, data/al/refused.json (written on every refused run, removed by the first run not refused), is under 26
    hours old; test/site_check.js makes the stale page a LOOK until then. After 2027-01-15 all fail again, as a reminder.
    **Delete states/al/waiting.json when access returns** (docs/features.md, "Known waits").
- **House floor calendar (2026-12-02; fetch.py's `special_order()`, convert.py's `agendas()`).** alaleg.gov (no
  robots.txt; its pages say robots "all") links one fixed PDF, overwritten each legislative day the afternoon before:
  the House's proposed Special Order Calendar, alaleg.gov/files/pdf/house/ALHouse_SOC.pdf ("PROPOSED / SPECIAL ORDER
  CALENDAR / Thursday, April 9, 2026", the Rules Committee's resolution, then each bill under its sponsors, every line
  numbered). January to May, one request a run, made first (it doesn't use the GraphQL endpoint, so a refusal there can't
  stop it), into data/al/<year>/floor.json {day: [bills]}. Every bill on it is a vote set for that day. Measured on the
  copy still posted on 2026-12-02 (April 9, 2026; one request): 14 of 15 bills had a House step that day (10 passed, the
  rest amended or carried over to the call of the chair). The Senate's Special Order Calendar is a scanned image (OCR
  needed: not read), and past calendars are only in the GraphQL archive (access asked 2026-12-02).

## Open States as the fallback (the owner, 2026-12-16; ON)

alaleg.gov's API answers programs 403 since 2026-12-02, and the data requests (2026-12-02, follow-ups 2026-12-08 and
2026-12-16) have no answer, so years without a finished official copy (2027 on) come from Open States: profile.py's
`SOURCE = "openstates"`. states/al/openstates.py downloads them in Alabama's own job (OPENSTATES_API_KEY; at most 40
requests a day, `updated_since` from the newest bill read, so a quiet day costs one or two), then reads each bill's
introduced PDF on alaleg.gov for the synopsis ("What it does"), byline and title (fetch.intro_pdfs(): the PDFs are
served, and alaleg.gov has no robots.txt). openstates_source.py turns the records into ALISON's shape for convert.py,
through fallback.py (which also serves LegiScan's copy, the second fallback, if SOURCE is set to "legiscan").

Open States copies ALISON closely: the history lines in the Legislature's own words ("(Education Policy)" added on
committee steps, taken off into the line's committee), each roll call member by member (yes, no, abstain, not voting:
ALISON's Y, N, A, P; the member counts match), lead sponsors with party and district, companions ("companion" related
bills: 17% of bills, as ALISON's), and the text PDFs. It lacks the Act numbers (about half come from the laws' enacted fiscal notes since 2026-12-18,
below; How says so) and act summaries of laws, committee hearings, cosponsors, and a few members' full names ("Brock Colvin",
"Mary Moore", "Greg Barnes", "J.T. 'Jabo' Waggoner" for ALISON's "William Brock Colvin", "M. Moore", "Gregory Barnes",
"J. T. 'Jabo' Waggoner"; the same form in votes and sponsors, and member links go by district).

Cosponsors come from each bill's own cover instead ("By Representatives Moore (M), Tillman, Givan, Sellers, Datcher",
in the introduced PDF already read for "What it does"): last names, with an initial where two members share one,
matched within the chamber against the year's roll calls and lead sponsors (openstates_source.cosponsors()); a name
matching no member or several is left out. One unnumbered "Third Reading in House of Origin" roll call goes to the
day's "Motion to Read a Third Time and Pass" line when that line has none (SB371 of 2026).

Checked 2026-12-17 on all 1,046 bills of 2026 (`OPENSTATES_AL_DAILY=60 python3 states/al/openstates.py --year 2026`, 28
requests; then `python3 states/al/openstates_source.py --compare 2026 400`): stages identical (360 laws, 1 veto, every
stage bill for bill); member votes identical (4 bills list same-day roll calls in another order); cosponsors identical on
1,044 bills after the name forms (2 lack Cynthia Almond, who left before any roll call); the other differences are the
Act numbers (434) and the sponsor name forms (23). Left: when Open States lists "2027rs", read a few 2027 bills against
alaleg.gov's pages by hand. To switch back when access returns: `SOURCE = "alison"` and a full run of the year from the
API.

The quota: Open States' free key allows 250 requests a day, shared with Iowa, the daily cross-check (about 70) and,
only while their official downloads fail, Hawaii and Arizona (2026-12-16). If Alabama's session (from 2027-03-02) runs
short, ask Open States for a higher limit.

**Act numbers from the enacted fiscal notes (2026-12-18, owner-approved; states/al/acts.py).** Open States' records link
each bill's fiscal notes (documents "Fiscal Note: Introduced" ... "Fiscal Note: Enacted"), PDFs on alaleg.gov/files/
(no robots.txt; not the /graphql endpoint): the Fiscal Division's note on the law as enacted names the Act in its first
sentence, "Senate Bill 173 (Act 2026-532) as enacted, ...", also written "(Act2026-600)", "Act 2026-603" and "Act
(2026-611)". openstates.py, after the texts, reads each enacted note once (a second apart; a failure or a note naming no
Act asked again after a week) into data/al/<year>/acts.json; openstates_source.py gives the bill that Act number when
its history has none, so the law shows "Became law: Act 2026-532" and links the Secretary of State's act page
(arc-sos.state.al.us bars all programs in robots.txt: linked only, never read). Checked on 2026 (`python3
states/al/acts.py 2026 --fetch --check`, 197 requests from this computer): 197 of 1,046 bills have an enacted note, all
197 read, every Act number the same as the official copy's; `openstates_source.py --compare 2026` then differs on 188
laws' Act numbers (none: no enacted note) instead of 434, and on no other Act number: 172 of 360 laws (48%) get theirs.
The rest stay without one (local bills and others the Fiscal Division wasn't asked to note). Not a source of Act numbers:
the Legislature's "Executive Amendments" page (alaleg.gov/legislation-and-laws/executive-amendments, served as HTML: 2024
SB63, HB275, SB289, SB157; 2025 SB25, SB310, HJR273; 2026 SB228, HB95, HJR4) links the governor's messages
(".../2026RS/ExecutiveAMDT-HB95.pdf", "returning House Bill 95 ... without my signature and with the below executive
amendment"), which come before any Act and name none; not read by the programs. Bill-number PDFs weren't probed to
rebuild status (not decided).

## LegiScan as a fallback (prepared 2026-12-03, OFF)

Built so the owner can switch Alabama to LegiScan's copy with one setting if the access request isn't answered in time
for 2027 (prefiled bills from about January, the session from March 2). Nothing changes while it's off: the switch was
not turned on, and no LegiScan query has been made for Alabama (LegiScan runs only on GitHub, never on this computer).

- **The switch:** states/al/profile.py's `SOURCE` ("alison", the default; "legiscan" turns it on; `AL_SOURCE` in the
  environment overrides it for a test build). Read by legiscan.py (the LegiScan job adds "al" to its states by itself),
  fetch.py, convert.py, build_data.py's How text and state_hash.py's fingerprint. Off: `legiscan_on()` is false and every
  one of them does what it did before (data_check al and `PUB_STATE=al test/check.sh` unchanged, 2026-12-03).
- **Which years:** only a year with no finished official copy (data/al/<year>/state.json "finished"), so 2023-26 always
  stay the Legislature's own; 2027 on come from LegiScan while the switch is on. legiscan.py reads Alabama's sessions from
  2026 (`FROM_YEAR`): 2026's dataset once (one query), only for the check below, and 2027 as a running session.
  Switching back off when access returns: `SOURCE = "alison"`, then a full fetch.py run of 2027 (its state.json isn't
  finished, so it's read whole), and compare.
- **Where it's kept:** data/legiscan/al/<session_id>/ (bill/, vote/, people/, meta.json), inside the LegiScan job's saved
  copy (its paths unchanged, so its cache restores as before; publish.yml already restores it); state_hash.py adds
  data/legiscan/<state>/ to the state's fingerprint. The job's "incomplete" note for Alabama goes to
  data/legiscan/al/incomplete (informational: build_site.sh reads only data/al/incomplete, the Alabama job's).
- **The download (legiscan.py):** `OPENS["al"]` (the Constitution's sec. 48.01, as profile.js's `opens()`: 2027 March 2);
  a year's session counts as over 10 days after its `SESSION_ENDS` day whatever LegiScan's sine_die says (`_al_over()`:
  2026's master list isn't read 13 times a day); getBill only for HB and SB numbers (`WANT_BILL`: Alabama's resolutions,
  about as many as its bills, stay in the weekly datasets); getRollCall only for votes on the bill (`SKIP_ROLLCALL`: budget
  isolation resolutions, amendments and motions keep the tallies the bill's record gives). Checked with a dry run
  (`AL_SOURCE=legiscan python3 legiscan.py --dry-run --today=2027-03-15 tn`, on made-up saved lists): 2025 and special
  sessions left out, 2026 "over", 2027 running with its master list, a resolution left out of the queue.
- **The converter:** states/al/legiscan_source.py turns LegiScan's files into ALISON's shape (bills.json, history.json,
  votes.json, texts.json), and convert.py reads them as it reads the official files (`load()`, `sessions()`), so stages,
  budget isolation resolutions, amendments' three-fifths, local bills, pocket vetoes, executive amendments and companion
  pairs follow the same rules. Its module note says what each field becomes. convert.py reads ALISON's current wording,
  2023's and the wording before 2023, so whichever LegiScan copies is read. Each roll call is tied to a voting line of the
  same day and house (by its "Roll Call N", else by what its description says, else the first voting line left);
  members' names get their seats from LegiScan's people ("HD-013": convert.seat_of()'s `_LS_SEATS`), so new members
  elected in 2026 resolve. Sponsors and co-sponsors come by name with LegiScan's districts and parties. Committee hearings
  come from each bill's LegiScan calendar (`calendar()`), beside the House's Special Order Calendar PDF, which fetch.py
  still reads from alaleg.gov.
- **Checked on made-up copies (no Alabama LegiScan file exists here):** 2026's official files rewritten in LegiScan's
  layout, two ways. (a) History copied as written, roll calls described by their lines: `--compare 2026` matched the
  official build on every bill's stage, passage, floor votes and members' votes and sponsors; only Act numbers were
  missing (ALISON's current lines say "Enacted" without the number). (b) "Roll Call N" taken out of every line, roll calls
  described only as "Third Reading Passed" or "Motion", half of them not read member by member, Act numbers only in
  "Assigned Act No." lines: stages and Act numbers matched; the only differences were the floor votes of the roll calls
  left unread (their tallies stay in the history). This tests the mechanics, not LegiScan's real wording for Alabama.
- **Check before trusting it:** after the first run with the switch on, copy the LegiScan job's data (copy-data.yml,
  state=legiscan; into data/legiscan/) and run `python3 states/al/legiscan_source.py --compare 2026`: it builds 2026 from
  both copies and lists every bill whose stage, passage, Act number, floor votes or sponsor differ. Fix what it shows in
  legiscan_source.py (the wording of LegiScan's lines and roll call descriptions is the unknown) before 2027 is trusted.
- **What LegiScan's copy lacks, compared with ALISON's:** the Legislative Services Agency's synopsis and the act's summary
  (so "What it does" is missing for nearly every 2027 bill; the introduced PDFs on alaleg.gov/files/ do carry the
  synopsis and aren't behind the API: fetch.py's `intro_pdfs()` could read them for LegiScan's bills, not built); the
  byline ("(N & P)" local notices; "(Constitutional Amendment)": amendments are still found by their official title,
  `PROPOSE`, below); the committee named on "Reported Out of Committee" lines (the bill's last referral stands in);
  Act numbers where its lines don't give them (no Secretary of State link, laws counted without a chapter); the
  companion field, where LegiScan has no "Same As" (companions then stay two records); the "Pending Committee Action"
  status that undoes a passage (SB 346 of 2026), unless its history has the line; members' votes on roll calls not read
  (amendments', budget isolation resolutions'). Committee votes: neither source has them. The member list and committees
  (contacts) are unaffected: they come from contacts.py and the 2026 results (states/al/elected_2026.json).
- **What the page says:** How's "About this data" gets a paragraph naming LegiScan for those years, with its license
  (profile.py's `how_html()`, through build_data.py's new `P.how_html()` hook), and each of those bills links to its
  LegiScan page (profile.js's textLinks(), from the section's `data-legiscan-years`); the "updated" time is the LegiScan
  job's (`LAST_CHECKED`), and the Alabama job no longer fails on the API's refusal (fetch.py, the switch on).
- **Cost (measured from the official 2025 and 2026 sessions):** a session has about 1,000 House and Senate bills, about
  4,500 bill-days with a history line, about 1,500 with a major step (passage, concurrence, the governor) and about 1,000
  roll calls on the bill (2,100-2,500 with budget isolation resolutions and amendments, not read). Per month: about 35
  queries out of session (a dataset list a day, a dataset now and then); January-February 2027 about 300-450 (the 2027
  master list once a day once LegiScan lists it, prefiled bills as new); in session (March 2 to mid-June 2027) about
  1,500 a month for status changes, new bills, roll calls and the master list (up to 13 a day), near 2,000 in the busiest
  month, plus minor changes when the allowance has room (otherwise Sunday's dataset). Per run in session: one master list
  (every other hourly run) and typically 5-15 bills and roll calls, up to about 100 on the last floor days. It comes out of
  the shared 9,000 (states/LEGISCAN.md): the allowance shares it out, so the other states' minor changes wait more often
  for Sunday's datasets; stages stay current from the master lists either way.
- **Also fixed with it (2026-12-03):** `is_const()` finds an amendment by its official title "to propose an amendment to
  [Section 65 of] the Constitution" (`PROPOSE`; it read only "proposing"), and by a byline cut off at "(Constitutional":
  HB 370 and HB 439 of 2025 (Elmore County amendments, neither passed) were bills, now amendments; 2024's and 2026's
  unchanged.

## Amendments shown as going to the voters (2026-12-02 audit)

- HB 151 of 2024, the gaming amendment, showed as passed both houses and going to the voters. ALISON writes "Albritton to
  Concur In and Adopt Conf Rpt - Adopted Roll Call 891" on a 20-15 Senate vote, short of the three-fifths of all members an
  amendment needs in each house (Constitution of 2022, section 284: 21 senators, 63 representatives); it never reached the
  ballot. convert.py's `AMEND_NEEDS`: a passage, concurrence or conference report on an amendment counts only with that many
  yeas (the vote is marked failed). Only HB 151 changed in 2024-26.
- HB 210 of 2026 (Act 2026-32, Fayette County) showed its companion SB 212's "Carried over to the call of the chair" (March
  19, after the Act) as its latest step: not a download that missed updates, but the paired record keeping the other bill's
  steps. states/twins.py's `left_behind()` drops a companion's steps, votes and passages after the lead's last day once the lead
  has passed both houses.
- **The members elected in 2026 (2026-12-02):** in office since November 4 (Ala. Const. sec. 46; balance.py's
  TAKE_OFFICE_EARLY), while the member list (the alaleg.gov API) answers 403. states/al/elected.py, run by hand (it takes
  xlrd for the .xls files), wrote states/al/elected_2026.json from the Secretary of State's certified precinct results
  (sos.alabama.gov election-data/2026-11/2026GeneralElectionPrecinctResults.zip, certified November 23; robots.txt bars
  only admin and search paths): each Senate and House contest's votes summed over the counties, with Senate District 10's
  official recount (Cherokee and Etowah, November 25) replacing those counties' figures: Jesse Battles (independent) by 67
  votes over Andrew Jones. Result: Senate 24 R, 10 D, 1 I; House 74 R, 31 D. (Until
  2026-12-10 this gave District 16 to Spencer Stone, D: J.T. Waggoner, R, who won 29,218 to 25,172, is spelled two ways
  in Jefferson's and Shelby's files and was counted as two people. elected.py now adds up by the name's letters and stops
  if a party has two candidates in a contest.) contacts.py's `sitting()` writes contacts_2027.json from it (build_data.py's
  seated() makes it the members in office): returning members keep their contacts from contacts_2026 (117 of 140), the 23
  new members a name, district and party (ballot names: "Tim R. Wadsworth"). For the 2027 session's own contacts,
  `stale()` keeps using the results while the API's members are the last term's. The GitHub job now runs contacts.py
  even when fetch.py is refused (.github/states.json).

**The law's date (2026-12-06).** A law's day is "Signed by Governor", not "Enacted" (the Act number's line, up to two weeks later: SB 25 of 2025, signed Apr 1, enacted Apr 9); "Enacted" only when there's no signing line. Since 2026-12-06 (8 laws of 2024-26).

## alaleg.gov's REST API (the Legislature's reply, 2026-12-21)

Legislative Website Support answered the data request: "You can find the available API endpoints here:
https://alaleg.gov/api". That page is a Swagger UI (alaleg.gov/api/docs/, its spec inside swagger-ui-init.js): "ALISON
3rd Party Access", "an open API", base https://alaleg.gov/api, no key or security scheme. Checked the same day with the
User-Agent statebilltracker.org, one request a second: 200 and JSON for /sessions (2027RS, Feb 2 to May 19, 2027, and
2027OS listed), /histories?page=1, /histories/2026RS/HB1, /instruments/2026RS/HB1.
- Endpoints (GET): /sessions; /meetings; /instruments[/{session}[/{nbr}]] (page, search); /histories[/{session}[/{nbr}]];
  /fiscal-notes[/...]; /birs[/...]; /agendas, /agendas/{meetingId}; /constitution; /code-of-alabama.
- An instrument: introduced/engrossed PDF links, type, body, assigned and all committees, subject, currentStatus,
  isLocalLegislation, isConstitutionalAmendment, passedHouse/Senate, shortTitle, actNbr and enacted year, companion,
  prefiled/first-read/second-read dates, sponsorName, cosponsorNames.
- A history row: calendarDate, body, matter (the action's words), committee, voteType and rollCallNbr ("R 223"), sortOrder,
  legislativeDay. No tally and no member votes; no legislators endpoint.
- So: bills, histories, agendas and fiscal notes can come from the Legislature again (the standing rule: official
  first); member votes and members need another source (Open States' bulk files, or the journals).

**Switched (2026-12-21, the owner's yes): `SOURCE = "alison"` again, read through the REST API.** states/al/api.py
reads each unfinished year's /instruments, /histories, /birs and /fiscal-notes (500 a page, until a short page: 2026
was 41 requests, about 90 seconds) into the same files the GraphQL era wrote (bills.json, history.json, birs.json, plus
fiscal_notes.json), and /meetings with /agendas into agendas.json; fetch.py's `api_session()`. The API takes no
"changed since" filter, so a year's lists are read whole, but the histories, BIRs and fiscal notes are skipped when
the bill list (each bill's updatedAt, last action and status) is unchanged and they were read in the last 20 hours.
- **Checked against the GraphQL copy of 2026 (2026-12-21):** the same 1,046 bills, the same 11,385 history lines (ids,
  order, dates, houses, words, roll call numbers all equal; 244 committee names lose a trailing space), the same 935
  BIRs, every bill field equal (Act numbers, act summaries, companions, PDF links) except: sponsors come as names ("Weaver
  (A)") with `cosponsorNames` ("Chestnut (P); England (C)") where GraphQL had member ids (convert.py resolves both), no
  companionOid, and no enrolled or re-enrolled PDF link (made from the introduced one's name when the record has an
  enrolled date, "-enr.pdf", "-reenr.pdf": all equal to GraphQL's links). Converted, the 2026 page is the same bill for
  bill: stages (298/122/142/34/360 laws/1 veto), steps, sponsors, floor votes and every member's vote; co-sponsors the same
  sets, alphabetical instead of GraphQL's order.
- **Members' votes:** the API's lines give a roll call's number ("R 223") but no tally and no members.
  `openstates_source.official_votes()` puts each of Open States' roll calls on the official one: by the number its
  description names ("Motion to Adopt - Adopted Roll Call 224"), else (Open States' "Third Reading in House of Origin",
  a BIR) on a voting line of the same bill, day and house not yet taken, same words first, then the same kind, then the
  only one left. On 2026: 2,507 of 2,508 official roll calls joined, every tally and every member's code equal to the
  GraphQL copy; 5 of Open States' roll calls matched no official line; 1 official roll call has no Open States copy.
  (Matching an unnumbered roll call across all of a day's bills swapped BIR tallies between bills: 670 wrong; within its
  own bill, none.) Saved in votes.json with `"from": "openstates"` (a roll call already on file is never replaced);
  convert.py then takes those members' seats from Open States (`OPEN.seats()`; names in Open States' forms, "Brock
  Colvin") and gives a line its tally from the roll call where the line has none. How's "About this data" says the
  members' votes of those years are Open States' (profile.py's `how_html()`, `OPEN.vote_years()`).
- **Members elected in 2026** have no member record here (the API has no members): a sponsor or co-sponsor name that
  matches no record is looked up among the members Open States' roll calls name that year, with their district and party
  (`OPEN.people()`, convert.py's `_OS_PEOPLE`). The contacts (names, districts, offices) stay contacts.py's, from the
  last member list and states/al/elected_2026.json.
- **Finished years:** 2023-26 keep their GraphQL copies (finished, member votes from the Legislature itself); the API's
  copy of 2026 is the same. A year read from the API is finished from August 1 once its lists were read after that day
  and every roll call has its members (or from September 1 whatever Open States lacks).
- **Open States' share:** openstates.py still runs first in Alabama's job (at most 40 requests a day), now for the
  unfinished years' roll calls; its PDF texts and Act numbers are read only for a year read wholly from its copy, which
  with `SOURCE = "alison"` is a year the API has never given (no bills.json): if the API refuses before a year's first
  copy, Open States' stands in (`openstates_source.uses()`), and a refused run keeps every last copy.
- **2027:** /sessions lists 2027RS (February 2 to May 19, 2027) and 2027OS (January 12-21); /instruments/2027RS was
  empty on 2026-12-21 (no prefiled bills yet). The known wait (states/al/waiting.json) is removed: access is back.

