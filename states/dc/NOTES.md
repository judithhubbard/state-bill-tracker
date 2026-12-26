# District of Columbia

Started 2026-11-22. Shared conventions, the data traps list and the site's code notes are in CLAUDE.md.

- **LIMS decided (2026-11-24, the owner's decision):** the owner registered for a LIMS developer key (~/.dc_lims_key, GitHub
  secret DC_LIMS_KEY; header "Authorization: <key>"; tested: /api/v2/PublicData/CouncilPeriods answers 200) and chose to
  use the API despite robots.txt's blanket "Disallow: /": the Council issues keys so programs can use it. Gently: one
  request every few seconds, identified as statebilltracker.org, only changed records; LegiScan stays as the fallback until
  the LIMS build matches or beats it.
- **LIMS as the source (built 2026-11-24; the only download since 2026-11-30):** `states/dc/fetch_lims.py` reads the API
  (https://lims.dccouncil.gov/api/v2/PublicData/, spec /api-docs/v2.0/swagger.json) into data/dc/lims/<period>/, one request
  every 3 seconds with the User-Agent naming statebilltracker.org:
  - `POST BulkData/1/<period>` (category 1, "Bill"): every bill of the period (permanent, emergency, temporary,
    congressional review emergency; 882 for the 26th Council on 2026-11-24) with its whole history in LIMS's wording, act
    and law numbers and status, in one ~2 MB answer: every run for a running period, once a day for a finished one.
  - `GET LegislationDetails/<B26-0164>` for each permanent bill whose list entry changed (`sig()`: history, status,
    numbers, title, referral, introducers) or is a month old (20 a run): introducers, co-introducers and co-sponsors as
    lists ("Allen, Charles"), the Secretary's abstract in `additionalInformation` ("BILL SUMMARY - As introduced, ...", often
    after a referral note), hearings and mark-ups (dates, notices, reports, videos), the Mayor's and Congress's review
    dates, and every meeting action with its vote member by member ("Roll Call" and "Voice Vote" alike: Yes, No, Present,
    Absent). The first copy is about 945 requests (~50 minutes for both periods); later runs a few.
    **Meetings arrive over days (2026-12-03):** the list gave the December 1 meeting's lines on the 1st, 2nd and 3rd
    (B26-0100's "Final Reading" on the 3rd, between 17:00 and 19:00 UTC), and a checked publish built from the run
    before them made the accuracy check call six bills stale; no read had been missed. Since then a bill whose newest
    line is under 10 days old has its details re-read once a day (at most 40 a run), the step runs even when
    legiscan.py fails (it was chained with `&&`), every bill's details were read once more (REREAD_ALL_BEFORE, three or
    four runs), and the data check's `freshness()` (lims_source.py) FAILs a list read hours before the job last
    succeeded, list changes left unread, or details newer than the list (docs/data-traps.md).
  - `GET Members/<period>` once a day: the period's Councilmembers with start and end dates ("Trayon White, Sr." ended
    2025-02-04 and votes again from his return; "Robert C. White, Jr." ended 2026-11-03).
  - `CouncilPeriods` each run: the periods in the window (states/window.py), 27 once LIMS lists it (January 2, 2027).
  `states/dc/lims_source.py` turns them into LegiScan's shape (people keyed by `name_key()`, names written "First Last" from
  the member list, as LegiScan wrote them), so convert.py serves both: LIMS for each period in data/dc/lims/ whose whole first copy is in (`whole` in its meta.json; one not yet whole is left out), unless
  `DC_SOURCE=legiscan` (`DC_SOURCE=lims` insists). LIMS names no parties: members' pages (contacts_<session>.json), and
  `FORMER_PARTIES` in convert.py for members who have left (LegiScan's, read 2026-11-24). contacts.py no longer needs
  LegiScan's files (it uses their ids and a party for a page with none, Jamal Holtz's, while they're there).
  LIMS's list words some lines differently from LegiScan's copies, and `decode()` reads both: "B26-0164 Introduced by
  Chairman Mendelson at Office of the Secretary" (LegiScan: "Introduced in Office of the Secretary"), "Public Hearing on
  B26-0164 View Public Hearing Record" or "Roundtable on B25-0012" (LegiScan: "Public Hearing Held"; listed ahead of time
  the same way, so `agendas()` reads them: 6 bills on 4 upcoming hearings on 2026-11-24, LegiScan's copies none), "...
  Published in the District of Columbia Register". LIMS's list has no "Committee Report Filed" lines (193 in LegiScan's
  2023-24): `lims_source.py` adds one on each mark-up's `reportFiledDate` from the details, within the bill's own dates
  (the budget acts' details list later years' reports). A mark-up with no committee print or report a month later
  (B25-0743, B26-0121: "Agendized; not considered" or nothing since) is not read as the committee's approval: the history
  says "Committee mark-up scheduled; no committee print or report filed" and the bill stays in committee (7 bills of
  2023-24, 6 of 2025-26 moved from "on the floor" back to committee; the LegiScan path is unchanged).
  What changed against LegiScan (both read 2026-11-24): the same 467 and 478 permanent bills. 2025-26: 9 bills LegiScan
  hadn't yet seen go to the Mayor (B26-0012 ... sent that day); 12 more with "What it does" (462 of 478; LegiScan's copies
  lag, and keep the "BILL SUMMARY-" label on some) and the fiscal notes added since. 2023-24: 401 summaries (LegiScan
  352); B25-0010's law number (L25-0260, March 2025), which LegiScan never got. Every committee of a sequential referral or
  re-referral (LegiScan kept the first: B26-0103 "Facilities, and Committee on Business and Economic Development",
  re-referred to Facilities and Human Services), now in the history and the committee filter (`decode()` splits them; it
  helps the LegiScan path too, whose B26-0164 line named three committees as one). Votes as LIMS has them now (45 bills'
  readings differ): LegiScan labels some first readings "Final" (B26-0589, B26-0708, B26-0770, B25-0126: two "final"
  readings), files a 13-0 final reading on B25-0997, which LIMS shows expired with no reading (a companion act's vote),
  and has older tallies (B26-0109's first reading: LIMS has Brooke Pinto absent; B26-0016's readings were changed after
  LegiScan copied them). Emergency and temporary acts are told apart by LIMS's own kind (`kind_of()`), not the title. A
  voters' initiative (B25-1075) names "Voters" as its introducer: left out, as LegiScan did.
  **Switched (2026-11-30, the owner's approval of 2026-11-24 and 2026-11-30).** GitHub's job has run fetch_lims.py after
  legiscan.py since 2026-11-24 (commit ed74aab; DC_LIMS_KEY in download.yml's fetch step); both periods' first copies were
  whole on 2026-11-25 (467 and 478 permanent bills, every one's details), and the site has been built from LIMS since (the
  live B26-0060 shows "in committee", LIMS's reading; LegiScan's would be "before the Council"). On 2026-11-30 `dc` left
  legiscan.py's command in .github/states.json, so the District spends no LegiScan queries; its last LegiScan copy
  (data/dc/legiscan, as of 2026-11-30) stays in the job's cache as the fallback:
  `DC_SOURCE=legiscan` builds from it (it goes stale; to bring it back, put `dc` back in legiscan.py's command). A period
  not yet whole (the 27th Council's first runs in January) is left out until it is, instead of sending every period back to
  LegiScan (`lims_source.ready()`). check_site.py's contacts check runs when either source's folder is there.
  The comparison before the switch (both copies of 2026-11-30, `python3 test/data_check.py dc` with each DC_SOURCE, and
  a per-bill diff of the records):
  - Bills: the same 467 (2023-24) and 478 (2025-26) permanent bills by number. Laws the same (173 and 129), vetoes 0 and 0,
    sent to the Mayor 9 (2025-26) in both. No FAIL in either; LIMS's LOOK lines are better: "passed but not sent" 1 -> 0
    (B25-0997's stray 13-0 final reading, a companion act's vote), 6 bills on 4 upcoming hearings (LegiScan: none),
    19 bills of 2023-24 passed as part of another law (LegiScan 8: LIMS's notes name B25-0112 -> B25-0345 and 10 more into
    B25-0345), and 107 of 2025-26's floor lines read "Approved by committee and sent to the floor" (LegiScan 0, its
    copies having no committee report lines).
  - Stages: 13 bills differ, all the mark-up rule above (2023-24: B25-0026, 0140, 0475, 0744, 0782, 0783, 0997; 2025-26:
    B26-0060, 0121, 0406, 0412, 0462, 0466: in committee in LIMS, before the Council in LegiScan).
  - Floor votes: 344 vs 346 (2023-24) and 302 vs 304 (2025-26); 22 and 23 bills' votes differ, every one LIMS's reading:
    LegiScan's extra votes are B25-0056's 13-0 "final reading" (a motion's), B25-0997's, B26-0247's duplicate final reading
    on its first reading's day and B26-0325's "first reading" at a Committee of the Whole that didn't consider it; its
    labels call first readings "final" (B26-0589, 0698, 0708, 0770, B25-0106, 0126, 0581, 0636) and the reverse (B25-0204,
    B26-0261: LIMS's history says final); its tallies are older (Brooke Pinto, Ward 2, absent from fifteen June 2025 and
    February 2026 readings that LegiScan shows unanimous, and the reverse on December 3, 2024; B25-0419 "12-1" is 12-0 with Robert White absent in LIMS).
  - Histories: LIMS has the filing and the publication of each hearing notice on their own days (LegiScan: both
    "Published", 782 and 778 lines), each hearing once (LegiScan repeated 74 in 2023-24), every committee of a referral
    (39 and 50 bills), "Re-Referral published." (131), 174 committee report lines in 2025-26 and 2023-24's law lines
    (L25-0260 for B25-0010). LegiScan alone has "Notice of Mark-up filed in the Office of Secretary" (119 lines of 2023-24;
    LIMS's list has no such line, paperwork the page hides) and a few report lines LIMS's details date differently.
  - "What it does": 401 vs 352 (2023-24), 462 vs 462 (2025-26); where both have one, LIMS's is the current abstract (no
    "BILL SUMMARY-" label, B26-0669; the Secretary's later notes, B25-0026's merger into B25-0194).
- **Source until 2026-11-30 (decided by necessity, for the owner to confirm).** The Council's own system, LIMS (lims.dccouncil.gov), has a
  documented public API (Swagger at /api/help/index.html, spec /api-docs/v2.0/swagger.json: PublicData/BulkData,
  LegislationDetails, Members, Committees, LegislationVoteDetails ...), but (1) every endpoint answers 401 "Valid Access
  Token required": a developer key comes from a sign-up form that emails it (the owner's email can't be sent from here),
  and (2) LIMS's robots.txt is `User-agent: * / Disallow: /` (checked 2026-11-22), like Washington's web services, which
  the owner chose to use anyway, and Arizona's (asked 2026-11-24 and allowed). So the bills come from **LegiScan** (legiscan.py,
  the shared LegiScan job; states/LEGISCAN.md), which copies LIMS's records (same history wording, roll calls member by
  member, the Secretary's abstracts as `description`). The first copy was 3 queries (2 datasets) plus a one-time catch-up
  (below). To move to LIMS later: the owner registers for a key (~/.dc_lims_key, secret DC_LIMS_KEY) and decides on the
  robots.txt question; then a fetch.py reading BulkData per category and period could replace legiscan.py for DC.
- **Acts and laws: the Council's law library** (`states/dc/laws.py`): github.com/DCCouncil/law-xml, the source of
  code.dccouncil.gov (GitHub isn't under LIMS's robots.txt; code.dccouncil.gov's robots allows all but AI-training bots).
  One XML file per act and per law per Council Period, with law, act and bill numbers, short and long titles, effective date,
  `<temporary/>`, enactment date. Read once a day (GitHub's contents API listing, then only new or changed files from
  raw.githubusercontent.com; about 900 files the first time, ~4 minutes). Into data/dc/laws_<first year>.json.
  **Data trap:** LegiScan stops updating a finished Council Period a few weeks after it ends (the 25th Council's dataset is
  dated 2024-12-29; its bills' records stop about January 31, 2025), before the last acts get to the Mayor and through
  Congress's review. legiscan.py now treats DC's periods as running until June 30 after they end (`AFTER_END`) and reads a
  finished period's master list once (`catch_up()`; 2026-11-22: 234 bills read for the 25th Council), and the law library
  supplies law numbers LegiScan never got: 2023-24 had 52 acts showing "under review by Congress"; with the library, 3 (B10,
  a street closing transmitted with a projected law date of March 6, 2025, and two Federal Portion Budget Request Acts,
  which aren't laws). Every permanent law in the library is a law here (159 in 2023-24, 102 so far in 2025-26).
- **Records: permanent bills only.** About half of the "B" numbers are emergency acts (one reading, in effect up to 90
  days, no Congress review) and temporary acts (225 days, after review), usually passed alongside a permanent bill: left
  out (the shared "bills only" rule, and they'd count each change three times; `SHORT_TERM` reads the title: "...
  Emergency Amendment Act of 2025", "... Temporary Act ...", not "Emergency Medical Services ..."). Each permanent bill's
  history names its emergency and temporary versions when their titles match (`companion_key()`: the title's words without
  emergency/temporary/congressional review/continuation/second...), on the day each was enacted ("Emergency version,
  B25-0339: enacted without the Mayor's signature (A25-0168), in effect until Oct 08, 2023"), and `textLinks` links them.
  Resolutions (PR, CER) are left out. 2023-24: 467 permanent bills; 2025-26: 478 (to 2026-11-22).
- **Numbers.** LIMS writes B26-0001; the site's records are "B1" on each period's page (the shared code wants letters and
  up to 5 digits, and a number's first letter is its house): the house letter is "B" (`P.LOWER`, `STATE.houses = { B:
  "Council" }`, one house like Nebraska's "L": tracker.html's `UNI`). `STATE.official()` turns "B1" back into B26-0001 for
  links and the panel's link labels. A search for "B26-0123" doesn't find it (open question: an alias in the search files).
- **Stages** (`states/dc/convert.py`, from the history): referred (0) → marked up or a committee report filed, or "Retained
  by the Council", or first reading (1, "Before the full Council") → final reading passed (3, "Passed the Council") →
  "Transmitted to Mayor, Response Due on ..." (4) → signed, enacted without signature, or a veto overridden (5) → vetoed (6).
  A reading passes when its roll call has more yes than no (LegiScan's `passed` is 0 on some unanimous readings: B25-0202's
  13-0 Final Reading); an override needs two-thirds of those voting. LIMS lists a hearing or mark-up ahead of time, dated
  the meeting's day ("Public Hearing", "Committee Mark-up of B26-0425"), and a referral that takes effect at the next
  legislative meeting (B26-0883: introduced November 16, "Referred" December 1): lines dated after today stay out of the
  history; hearings and mark-ups are `agendas()` (22 bills on 8 upcoming meetings on 2026-11-22). A mark-up held counts as
  the committee's approval unless a cancellation notice follows (LIMS records no committee votes; the committee reports
  do: below).
- **An act the Mayor returns unsigned is entered a week early (2026-12-17).** "Returned from Mayor" follows every act
  back from the Mayor, signed or not (it's paperwork, `routine`). When the Mayor returns one unsigned, LIMS at once enters
  "Enacted without Mayor's Signature with Act Number A26-0507" dated the day after the Mayor's ten days run out, and sets
  the status to "Enacted" (B26-0594: returned December 16, the enactment line dated December 23; its emergency version
  B26-0890 and B26-0886's the same). Until that day it's still on the Mayor's desk (stage 4): the converter keeps the
  line out of the history as any future line, says it on the "Returned" line ("Returned from the Mayor unsigned; becomes
  an act without the Mayor's signature on Dec 23, 2026 (Act A26-0507)", not `routine`), and an emergency or temporary
  version's outcome line waits for its day too (`outcome_line()` had no date check: B26-0602's history showed B26-0890's
  enactment dated December 23, the data check's "step after today" FAIL). tools/accuracy/dc.py reads the "Enacted" status
  as stage 4 while every enactment line is still to come.
- **Lines entered days late.** The Clerk enters a meeting's results over several days, back-dated to the meeting
  (December 16, 2026's final readings of B26-0480 and B26-0819 reached LIMS on the 17th, after the morning's download):
  the accuracy check can see one as "stale" for a few hours until the next download (every 2 hours) takes it.
- **Congress's review: the stage choice.** An enacted act is stage 5, like a signed law everywhere on the site (shared
  convention: laws are stage 5 whatever the route; /compare/ counts them), because Congress almost never blocks one (four
  times since 1973; the Revised Criminal Code Act in 2023). Its status words say where it is (`STATE.lawText()`, a new
  shared hook read in billfacts.js's `factsOf()`): "Enacted; goes to Congress for review" (signed, not yet transmitted),
  "Enacted; under review by Congress", then "Became law" once a law number is recorded (LegiScan's "Law L26-0132,
  Effective from ..." or the law library). The pipeline and charts say "Enacted". The History's enactment line is "Signed by
  the Mayor" / "Enacted without the Mayor's signature" / "Enacted over the Mayor's veto" (`STATE.lawLine`), and "Every
  action" has "Became law (L26-0132), effective ...". If Congress ever disapproves an act, the converter has no line for it
  yet (none in the window): add one (stage 6, worded "Blocked by Congress").
- **The Mayor's deadline** (`govDeadline`): 10 days excluding Saturdays, Sundays and the District's legal holidays (D.C.
  Code 1-204.04(e)); `STATE.holidays()` includes Emancipation Day (April 16) and Inauguration Day. Checked against all 1,202
  "Response Due" dates in the files: 1,147 match; most of the rest are LIMS's own (April 2024's skip no Emancipation Day,
  some a day early). Each act's own due date is in its history line.
- **Votes:** first and final readings and override votes, member by member, labelled by reading (`STATE.voteWhat`);
  amendments and motions left out; duplicate roll calls dropped (B26-0164's September 17, 2025 final reading is in the
  files twice). Seats are the current members' in the current period; former members (Kenyan McDuffie, who left in
  December 2025; Robert White, October 2026; Doni Crawford, interim February-July 2026) are names. With 13 members two
  departures are 11% of the named votes, so test/data_check.py's "votes not tied to a seat" check now FAILs only on names
  still voting in the last four months (9.6% on 2026-11-22, falling as Robert White's last votes age).
  Only members who didn't vote yes are listed (the yeas are the rest), so a unanimous vote with everyone present names
  nobody. 2025-26's floor votes name someone less often than 2023-24's (27% of 302 against 54% of 344, 2026-11-26) because
  more were unanimous with all present, not because names are lost: every permanent bill's first and final reading has its
  roll call in LIMS, and every roll call lists each seated member (12 while Ward 8 was vacant, March-August 2025, and in
  January 2026; 13 otherwise), the same as LegiScan's copy (67 of 304 named). Emergency and temporary acts have no roll
  calls in either source. data_check compares split votes (ayes and noes both) across sessions instead.
- **"What it does":** the Secretary's abstract ("As introduced, it would ..."), with referral notes dropped and the labelled
  notes kept after it ("Fiscal note: ...", "Racial equity analysis: ..."), and the enacted act's long title from the law
  library ("As enacted, it is an act to amend ..."). 450 of 478 bills in 2025-26, 352 of 467 in 2023-24.
- **Members and committees** (`states/dc/contacts.py`): dccouncil.gov (robots allows all), once a day: the 13 members'
  pages (seat, email, phone, office, affiliation, committees, photo) and each committee page (chair, members). Seats:
  wards "B:1"-"B:8", at large "B:9a"-"B:9e" (the Chairman first), district 9 named "At-large" (data/dc/district_names.json).
  LegiScan ids by name; a page with no affiliation yet (Jamal Holtz, November 2026) takes LegiScan's party. 2026-11-22: 11
  Democrats, 2 independents (Christina Henderson, Elissa Silverman). Committees: 10, the Housing Committee's page names no
  chair (Robert White chaired it), and the Business and Economic Development page answered an error.
- **Find your Councilmembers:** a neighborhood list (`states/dc/towns.py`, run once: DC GIS's "Neighborhood Labels" points
  in the "Wards from 2022" polygons; 132 neighborhoods, one ward each, kept in git), a ward picker, and the address lookup
  (the Census geocoder files DC's wards as "State Legislative Districts - Upper": "Ward 2"). The five at-large members
  represent everyone (`STATE.atLarge`, a new tracker.html hook in `myReps()`, and `STATE.atLargeLine`).
- **The Mayor:** Muriel Bowser (D) since January 2, 2015; Janeese Lewis George (D, the Ward 4 Councilmember) elected
  November 3, 2026, takes office January 2, 2027 (`GOVERNORS`, legislatures.json `governorNext`). The Mayor's page is
  /dc/mayor/ (legislatures.json `executive`).
- **January 2027 checks:** Council Period 27 begins January 2 (members elected in November 2026: Chairman, two at-large
  seats, Wards 1, 3, 5, 6); Ward 4's seat is vacant once Lewis George becomes Mayor (a special election follows); check the
  Chairman (`LEADERS`), that LIMS lists the 27th Council (CouncilPeriods; fetch_lims.py then reads it, and the build shows it once its first copy
  is whole: `lims_source.available()`), and the at-large seat letters.
- **Front page:** a tile below Maryland ([5, 8], the usual tile-map spot), named "District of Columbia"; party control
  colors it like a state (Council and Mayor both Democratic: blue, with a supermajority ring, 11 of 13).

- **Older years left at the governor's desk, settled (2026-11-30):** 2015, 2017, 2021's 25 bills from LIMS bulk data (one request a Council Period). states/dc/light.py's settle(), kept in states/dc/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Likely final readings (2026-12-02; convert.py's `first_readings()`, `next_meeting()`).** The Council's "floor" is its
  legislative meeting. A bill whose latest step is its First Reading gets a "likely" vote (states/floorcal.py) at the
  first legislative meeting at least 13 days later (Home Rule Act sec. 412), from the Council's yearly schedule copied
  into profile.py's `LEGISLATIVE_MEETINGS` (2026: "Council Period 26 Meeting Dates", dccouncil.gov/wp-content/uploads/
  2026/01/2026-LEGISLATIVE-COW-Meetings.pdf, read 2026-12-02, one request), else the first Tuesday of a month (the
  schedule's own rule "unless otherwise indicated"; none in August). Measured on LegiScan's copy (the local fallback) of
  2026's first readings: final reading on the predicted day 69 of 108 (64%), of those that had one 79% (21 never had a
  final reading yet or at all, 12 later, 6 earlier). Without the year's schedule the first-Tuesday rule alone fits far
  worse (2023-24: 47%), so **each January, add the new year's meeting dates** from its PDF (2027's wasn't looked for).
  The Committee of the Whole's agendas (chairmanmendelson.com), which name the bills headed for the next meeting about two
  weeks ahead, aren't read.
- **Committee votes from the committee reports (2026-12-02, the owner's decision; states/dc/reports.py).** LIMS keeps no
  committee roll calls, but each committee report has a "Committee Action" section naming every member's vote on the
  committee print and report. The reports are PDFs under lims.dccouncil.gov/downloads/, which robots.txt bars with the
  rest of the host ("Disallow: /"). **The owner's decision, 2026-12-02, in her words: "Yes, read DC's committee reports as
  discussed."** That is: only the reports the LIMS API itself links (each permanent bill's details,
  `committeeMarkup[].committeeReport`), nothing else under /downloads/; paced as the API (one request every 4 seconds,
  the User-Agent naming statebilltracker.org); each report read once (the API under the same Disallow was approved
  2026-11-24, above). Checked first from the owner's computer on three reports (B26-0164's first, B25-0345, B26-0012),
  then a sample of 56 across every committee and both periods (for writing the reader; the job reads them again once).
  - **Download** (GitHub only, the DC step of the LegiScan job, after fetch_lims.py: at most 6 minutes a run, only when
    the job has 20 minutes left): reports.py reads every report URL in data/dc/lims/<period>/details/ not yet read,
    newest mark-ups first, turns it to text with pdftotext and keeps only the top of its first page (the committee's
    name) and its "Committee Action" section in data/dc/lims/<period>/reports.json; the PDF isn't kept (they run 1-50 MB
    with attachments; one over 80 MB, a budget act's, is skipped). A failed download is tried on two later runs.
  - **Wordings** (`votes()`): lists ("YES: Chairperson Frumin and Councilmembers Parker, Henderson, White, and Felder /
    NO: / PRESENT: / ABSENT:", "AYE:", "Committee members voting in favor:", "NO: [None.]", "(3)" counts, "Yes: Chairman
    Mendelson; Councilmember White; ..."); the Housing Committee heads the section "Vote on the Measure and Report"; the
    Committee of the Whole writes a sentence: "the vote on the Print was twelve to one (Chairman Mendelson and
    Councilmembers ... voting aye; Councilmember Pinto voting nay)", "the voice vote on the print was unanimous (...
    voting aye; Councilmember Lewis George absent)", "the roll call vote on the print 11-2 (... vote aye; Councilmembers
    Gray and Henderson no)". Votes on amendments are left out; where the print and the report are voted on separately
    the print's vote is kept (they match in every report seen but B26-0288's: print 9-3, report 10-2, Nadeau voting no on
    the print only). A vote whose stated count ("voted 5-0") differs from the names read is left out. Pages' numbers
    and running heads inside the section are dropped first.
  - **Records** (convert.py's `committee_votes()`): `["B", "C", committee, mark-up day, yes, no, [[seat or "B?Name",
    code], ...], "P"|"F"]`, the members not voting yes listed ("N", "B" present, "A" absent), as the floor votes are.
    Names are matched by surname to LIMS's member list of the period (initials and first names where written: "R. White",
    "T. White"; a bare "White" is the one the section names otherwise, "Councilmember R. White offered four amendments",
    else the one seated on the day), then to seats like the floor votes (current members in the current period; others
    by name). Only a report of a committee the bill was referred to counts: the budget acts' details link every
    committee's budget report (B25-0203 has 16), each "with comments" on its own chapters, not the bill's vote. The
    committee is the report's own heading ("COMMITTEE ON HUMAN SERVICES"), so a sequential referral's second committee
    (B26-0164: Human Services, then Housing) gets its own vote. Works with either source (LegiScan's histories name only
    the first committee of a sequential referral, so fewer of its votes are kept there).
  - **Hand-checked 2026-12-02** against the PDFs: B26-0012 (12-1, Pinto no), B25-0345 (5-0), B26-0288 (Business and
    Economic Development 5-0, Pinto absent; Committee of the Whole 9-3), B26-0098 (3-0; Bonds, Nadeau, Pinto absent),
    B25-0068 (11-2, Gray and Henderson no), B25-0119 (4-0, Lewis George absent), B26-0164 (Human Services 5-0; Housing
    3-1, Nadeau no, Frumin present, Pinto absent), B25-0043 (5-0), B26-0331 (12-0, Lewis George absent), B26-0656 (3-1,
    Henderson no), B26-0822 (3-0, Parker present), B26-0655 (3-0, Silverman and Bonds absent), B26-0368 (3-0, Felder
    absent; one report for six bills), B26-0147 (4-0, Bonds absent), B26-0545 (3-0, Bonds and Frumin absent): all as
    read. In the sample of 56, every non-budget report gave a vote; the budget acts' committee reports (comments) mostly
    don't, and aren't counted anyway.
  - `PYTHONPATH=. python3 states/dc/convert.py` prints the counts ("committee votes", "reports' votes": reports with no vote read,
    names not matched to one member, votes of another committee or day).

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** LIMS details' committeeHearing[] and committeeMarkup[] videoLink (OCT's page or Granicus), with the committee the bill was referred to; for a bill referred to several, the one OCT's page names ("..._Housing_1.html"), else only "Council" (convert.py's video_comm(), 2026-12-26: all the referrals joined read as one committee).


## Speaking up at a hearing (2026-12-03)

For a public hearing (not a mark-up), the bill panel links the Council's Hearing Management System, lims.dccouncil.gov/hearings, where the visitor finds the hearing: the PublicData API has no hearing ids and LIMS's pages are robots-barred to us.
