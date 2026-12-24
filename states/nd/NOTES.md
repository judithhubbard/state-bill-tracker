# North Dakota

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **North Dakota (built 2026-11-08):** `python3
  states/nd/fetch.py` reads the Legislative Council's static JSON API (see its docstring) into data/nd/<first year>/, a
  two-year Legislative Assembly a page (the 69th is 2025-26; `YEARS = 2`), though the regular session meets only in the odd
  year (early January, 80 legislative days, to about May: `STATE.dated` holds each session's last floor day, add each new
  one); `python3 states/nd/contacts.py` (every assembly; add it to states.json's run) builds the contacts. Special sessions
  (October 2023; January and September 2026) are in the assembly's own files, numbered after the regular session's (HB 1621
  on), their place in `session_id` ("202502"); since 2026-12-10 they're numbered "HBXA1621" and left out of the statistics
  (`special()`, docs/features.md): 16 measures (15 bills shown, 14 laws) in 2023; 11 bills (9 laws) and 5 (2) in 2026. `states/nd/convert.py` reads the categorized actions: "Introduced, first
  reading, referred X Committee"; "Rereferred to Appropriations"; "Request return from committee" (the house takes it back:
  to the floor, another committee, or to withdraw it); committee reports "Reported back (amended), do pass / do not pass /
  without recommendation ... 13 0 1" (a tally: yes, no, absent; no names). Every report goes to the floor, "do not pass" too:
  committees can't hold bills, so the only stage-0 bills in a finished session are withdrawn ones (`heldAction`
  "Withdrawn", commFate "held"); "do pass" is "REPORTED" (approved), "do not pass" commFate "defeated". About nine in ten
  bills recommended against fail on the floor, and nine in ten recommended pass. "Second reading, passed/adopted ..., yeas N
  nays N" is the passage (resolutions "adopted"); "failed to pass" ends the bill unless "Reconsidered" (stage 1, "Failed on
  the floor"); a bill voted on in parts fails when every part lost on final passage (SB 2384 of 2025). Passed both houses:
  the second house passed it unchanged ("Returned to House" with no "(12)"), the first concurred and passed it again, or both
  adopted a conference report and passed it again; the presiding officers' signatures or "Sent to Governor" otherwise. Laws:
  "Signed by Governor 04/28" (the line's own date), "Signed by Governor, but item veto", "Passed over veto" in both houses,
  or filed with the Secretary of State without a veto; "Veto sustained". Chapter numbers come from chapters.json (the
  Session Laws' bill index); vetoed measures get chapter numbers too ("Measure Vetoed"), so the history decides. SB 2015 of
  2023 (signed) was later declared void by the Supreme Court (2023 ND 185): kept as a law with that line. Floor roll calls
  member by member ("Final Passage"; a passage line without a roll-call id is matched to one by bill, day and tally); seats
  "S:12", "H:12a"/"H:12b" by name within the district (`seats()`, shared with contacts.py; subdistricts 4A/4B are "H:4a"/
  "H:4b"); members who left are "H?O'Brien". Titles: there are no short titles, so `titled()` takes the official title's
  first "relating to" subject, "Budget: <agency>" for an agency's appropriation, "Appropriation to ..." or "Study: ..."; the
  summary is the official title. "What it does" is the Legislative Council's Title Summaries (a PDF per session, "Summary
  of Bills Enacted by the 2023 Legislative Assembly", listed on /research-and-archives/title-summaries months after the
  session; fetch.py reads it with pdftotext, weekly, and never marks the state incomplete): a paragraph on each bill
  passed (laws and vetoed bills, "would have ..."), labelled "From the Legislative Council's summary of the bill as
  passed."; 2023: 515 bills (510 of 599 laws; budget bills only for the parts that change other laws); 2025's edition
  wasn't listed yet in November 2026 and is picked up when it is. Other bills get their fiscal note's
  summary, where there is one (below, 2026-11-22). Topics from
  committees (`COMMITTEE_TOPICS`) and words in the title and subjects. Concurrent resolutions amending the Constitution of
  North Dakota are tagged "const" (one passage by a majority of each house's members, then the voters at the election the
  resolution names: `amendmentOnce`, `ballotLine()`); other resolutions are left out. Earlier assembly linked by title,
  or same prime sponsor with half the title words shared, never to a law (`earlier()`). Hearings come from each bill's
  Hearings (named committee); `agendas()` lists upcoming ones, and a hearing still to come stays out of the history. The
  API names some hearings' committee "None" (the Senate's 56 January 2027 budget hearings, before its Appropriations
  divisions were entered): `hearing_committee()` takes the committee that alone used that room the session before
  (Harvest, Red River, Sakakawea: Senate Appropriations). Governor 3 legislative days in session (taken as weekdays), 15
  days, Saturdays and Sundays excepted, from delivery after adjournment (Art. V, sec. 9; until 2026-11-21 the profile
  excepted only Sundays and gave 15 calendar days from adjournment); item vetoes on appropriations; override two-thirds of each house's members. Between sessions the current
  page reads like a finished one (`STATE.between()`, a getter for `stageText.live`). Shared hooks added for North Dakota:
  `STATE.oddsExits` (the Statistics chart's first two exits, without the committee breakdown), `STATE.fateLabels`, and
  `STATE.endedNote(b)` (a bill voted down or withdrawn mid-session: its status and "what's next" say so). Contacts: members
  file (party, district), biography pages (phones Cell/Home/Work, each once; email; 22 of 141 members list no phone there, checked 2026-11-30,
  and ndlegis.gov names no message line for members), standing and joint committees with
  chairs, current leadership positions (expired "Effective ... - ..." ones dropped). The governor's phone and contact page
  are from governor.nd.gov's contact page (checked by program 2026-11-08, not by the owner). The 70th assembly (December
  2026) chooses new leaders: update `LEADERS`. **Terms end November 30 of an election year** (new terms begin December
  1): on 2026-12-01 the biography pages of the 27 members leaving ("House 2020-26", Zachary Ista, Mike Lefor ...) lost
  their email and phones, which the contacts audit read as lost contacts. contacts.py marks such a member `left`
  ("2026-11-30": a member of the assembly whose page, read after its term ended, has no email or phone), and
  tools/contacts_audit.py counts them as turnover. **Who sits now (2026-12-02):** the 70th Assembly's members, sitting
  since December 1 and not yet in the API (assemblies.json lists the 69th last; its members.json comes with the bills
  file), are read from the site's "Members by District" page (/assembly/70-2027/regular/members/members-by-district: all
  141 on one page, with slug, chamber, district "4A", party, list photo and the "NEW" mark; the /house and /senate pages
  show 16 a page): fetch.py's `next_assembly()` and `roster()` (from November 1 of the election year, daily, into
  data/nd/2027/roster.json, with the 70th's leadership page as leaders.json; at least 100 members or the last copy
  stays), and `bios()` reads the new members' biography pages. contacts.py's `build_roster()` writes contacts_2027.json
  from them (seats as convert.seats(); no committees until the API brings them). build_data.py's `seated()` makes it the
  current members on the 2025-26 page from December 1 (balance.py's TAKE_OFFICE_EARLY "dec1"): "Find your legislators",
  legislators' pages, contact rows and the party line (Senate 41-6, House 80-14); the 2025-26 bills keep their sponsors
  and votes tied to the 69th's members (contacts_2025.json). The 29 members who left (27 marked `left`, plus Mike
  Motschenbacher and Matthew Ruby, whose pages kept their contact fields) get a page at their old address saying their
  term ended November 30, 2026, with their 2025-26 bills and who holds the seat now (build_data.py's `former_page()`); the
  29 new members' pages say "Took office Dec 1, 2026, after the 2025–26 session's bills." Read 2026-12-02: 141 members
  (Senate 41 R, 6 D; House 80 R, 14 D), all with email, 121 with a phone (the 20 without list none on their pages
  or in the Legislative Council's 2027 member lists either, /contact-my-legislators' 2027-house-members.pdf and
  2027-senate-members.pdf, checked 2026-12-02; the Council names no line for reaching members, so none is added); 29 new, 6 who changed seats (Jayme Davis, Jay
  Fisher and Mary Schneider to the Senate). (2026-12-17) Nine senators' pages (Schaible, Lee, Grueneich, Nelson, Kempenich,
  Davison, Schatz, Louser, Steiner) and the Council's 2027-senate-members.pdf no longer give a phone: the source's change
  (tools/contacts_audit.py's `EXPLAINED`); the numbers aren't kept, as the members took them down. Once the API lists the 70th with its bills (January), contacts.py builds
  2027 from its members.json as before and the roster is no longer read. Totals, matching the Session Laws' bill index bill for bill: 2023 599 laws
  (585 regular-session bills with chapters, 14 special-session), 7 vetoes (5 sustained, HB 1416 and HB 1463 overridden),
  item vetoes on SB 2015 and HB 1544; 2025-26 608 laws (597 with chapters, 11 special-session), 4 vetoes (HB 1540, SB 2160,
  SB 2261, SB 2307; all sustained), item vetoes on 6 budgets. Places (`towns.py`, run once): cities, Census-designated
  places and counties, one district list for both houses.
- **The next session's bills (checked 2026-11-22):** `fetch.py` reads every assembly assemblies.json lists, and an assembly listed with no bills file yet (a 404) is noted absent, without a folder; the 70th (2027) wasn't listed on 2026-11-22. Its prefiled bills appear from the organizational session in December; before it convenes (`begun()`) nothing of it holds North Dakota off the site.
- **What it does, more (2026-11-22).** The Title Summaries page (/research-and-archives/title-summaries) still listed only
  2023's edition on 2026-11-22, and /sites/default/files/resource/title-summaries/2025-title-summaries.pdf answered 404;
  `title_summaries()` picks up any new "<year>-title-summaries.pdf" (or a special session's) for an assembly by its year,
  so 2025's needs no change. The bill text's "A BILL for an Act to ..." is the records' `title` already (adds nothing).
  Fiscal notes: each version that has one is linked from the bill's versions page
  (/assembly/69-2025/regular/bill-index/bi1145.html -> ../fiscal-notes/25-0359-05000-fn.pdf; special sessions under
  /special/ and /special-2/; the folder itself answers 403, a directory listing turned off, not a block). Their section
  "3 - Bill and Fiscal Impact Summary" ("a brief summary of the measure ... limited to 300 characters", written by the
  agency that prepares the note) says what the bill does in a sentence or two, neutrally: "HB1145 version 25.0359.05000
  requires the State Board of Higher Education to post the ten commandments ..."; 2023's have the same form (HB 1158).
  `fiscal_notes()` in fetch.py reads each HB, SB, HCR and SCR's versions page and its last fiscal note (2 seconds apart;
  robots.txt is Drupal's stock one, no crawl delay; 8 minutes a run, `FISCAL_MINUTES`, bills with the longest histories
  first) into <year>/fiscal/<HB1145>.json ({"versions", "note", "summary", "read"}; read again when bills.json lists a
  new version). `texts()` uses it for bills the Title Summaries don't cover, the bill's name and version becoming "The
  bill", labelled "From the summary in the bill's latest fiscal note." (not the "What it would cost" slot: that names the
  legislature's budget office, and these come from agencies). Coverage: about one bill in five has a fiscal note (2 of 9
  versions pages sampled, one chosen for having one); a first copy is about 2,100 pages plus 400 notes, about 11 runs.
  Before this, only 2023's 515 passed bills had "What it does" (0 of 1,051 in 2025-26). Never holds North Dakota back.
- **Committee votes by member (2026-11-22):** every committee report ("Reported back, do pass, place on calendar 11 2 1")
  is now a committee vote (kind "C", the committee named as in the referral, "Industry and Business"), from its tally;
  member by member once the bill's Legislative History is read. Sources looked at: the API (roll_call.json is floor votes
  only: its 16 "Committee Report" roll calls are floor votes on reports), the bill pages (hearings, testimony, versions,
  actions: no minutes linked), the committee pages and hearing index (none), the journals (tallies only). The minutes
  are only in the Legislative Council library's history of each bill, a PDF compiled after the session
  (/sites/default/files/resource/69-2025/library/hb1001.pdf, listed on /research-and-archives/history; special sessions'
  bills too): each meeting's minutes with every roll call ("Senators  Vote" / "Senator Jeff Barta  Y" ... / "Motion passed
  5-0-0."), then the report, testimony and versions. robots.txt (re-read 2026-11-22) is Drupal's stock one: Disallow /core/,
  /profiles/, /admin/, /search/, /user/..., /media/oembed, /survey/ and some README files; no crawl delay; nothing read
  here is barred. The files are big (median 3.5 MB; budget bills to 56 MB, mostly scanned testimony; about 7 GB an
  assembly), so `histories()` in fetch.py reads only bills with a report the tally can't name everyone in (a no, an
  absence, or a do-not-pass: about 85% of bills), each once, at most ND_HISTORY_MB (1,500) a run within the time limit,
  and keeps only the minutes' text (minutes/HB1001.txt, a few KB) and minutes.json; a 404 (not compiled yet) is asked
  again weekly while the assembly is live, monthly after; nothing here marks the state incomplete. So a live session
  shows committee votes by tally only until the library compiles its histories (2025's are dated August-October 2026).
  `committee_vote()` in convert.py takes, of the bill's roll calls in the report's house and committee (divisions of
  Appropriations are other committees) on the report's day or the three weeks before, one whose names add up to the
  report's tally exactly (yes, no, absent), the report's own motion first, then the latest; names are matched within the
  house's members of the assembly (whole name, then first and last, then a last name one member has), members who left
  as "H?Olson" as on floor votes. Measured on 26 sample bills (2023 and 2025): 30 of 49 reports matched with names listed,
  16 more matched with no one to list (unanimous, all present), 3 not (below: SB 2200's, HB 1339's, HB 1442's). Traps:
  - A do-not-pass report is a vote for a motion against the bill: "Y" on "Do Not Pass" is against it. Read as given, the
    page would say "Approved by the House Education Committee and sent to the floor · 10-4" for a bill the committee
    recommended against. The converter turns it round (yes and no are for and against the bill; the motion's yes voters
    are listed "N"). data_check LOOKs at committee votes that carried on a day the committee recommended against the bill.
  - A bill's history carrying another bill's roll call: SB 2200 of 2023's has the Senate Appropriations Committee's "Roll
    Call Vote - DO PASS SB 2211" (16-0-0, the same tally as SB 2200's report). Roll calls whose motion or result names
    another bill are left out.
  - A roll call whose codes disagree with its own result: HB 1339 of 2023, House Energy and Natural Resources, lists Kasper
    "N" under "13-0-1 Motion carried" (the report says 13 0 1). Names that don't add up to the report's tally aren't used.
  - A roll call with no codes in the text: HB 1442 of 2025's (House Industry, Business and Labor, "Motion passed 13-0-1")
    lists the members with an empty Vote column. Left as the tally.
  - Joint committees (the special sessions' Joint Policy and Joint Appropriations): "2026 JOINT STANDING COMMITTEE
    MINUTES", each house's members voting apart on each motion ("Roll Call Vote" / "Representatives" / ... then "Senators"
    / ...), the heading naming "Policy Committee"; read as each house's vote of "Joint Policy".
  - A roll call can run across a page break, with the page's header ("House Agriculture Committee / SB 2250 / 03/13/25 /
    Page 2") inside the list; and the result line's wording varies ("Motion passed 5-0-0.", "10-4-0 Motion Carries", "VOTE:
    YES - 6 NO - 0 Absent - 0 Motion PASSED"): the names decide, not the wording.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's passage "as amended" (`second_amended`) with no concurrence and repassage, nor a report both adopted; `conf` from "Conference committee appointed". Several concurred and then failed the repassage (HB 1364 of 2023, HB 1231 of 2025: "never in the same version"). 14 in 2023 (13 in conference), 13 in 2025 (9); checked HB 1086, HB 1364 of 2023.
- **Veto messages (2026-12-02):** states/nd/vetoes.py reads the Session Laws' "Vetoed Measures" (one text PDF an Assembly,
  /assembly/69-2025/session-laws/documents/VETOM.pdf; 2023's vetom.pdf), asked for weekly from the Assembly's first May
  until it's published, then monthly (If-Modified-Since) for two years; its text is data/nd/<year>/vetom.txt. Each
  chapter's letter, from "Dear ...:" to "Sincerely", less the formulas ("Pursuant to Article V, Section 9 ... I have
  vetoed ...", "For the reasons stated above, ... is vetoed."). 2023: 5 of 5 standing vetoes, plus SB 2015's item veto;
  2025: 4 of 4, plus 6 item vetoes (HB 1003, HB 1019, SB 2001, SB 2004, SB 2014, SB 2018). The two vetoes of 2023 the
  Assembly overrode (HB 1416, HB 1463) aren't in the file (their chapters are laws); their letters are in the journals
  (not read).
- **Floor calendars (2026-12-02; fetch.py's `calendar_reports()`, convert.py's `agendas()`).** The Legislative Council
  posts each house's "Today's Calendar" for every legislative day as a text PDF, listed on
  /assembly/69-2025/regular/calendar-reports/calendar-reports.html (hr-calendar-report-35.pdf, sr-...): "House Calendar
  Day 35 / Today's Calendar / March 7, 2025", then the orders of business ("6th Order • Consideration of Amendments",
  "14th Order • Second Reading of Other Chamber Bills", "10th Order • Consent Calendar", "12th Order • Consideration of
  Other Chamber Messages", "42nd Order • Conference Committees"), each a table of bills (the report prints its orders
  twice: read once). In an odd year's session (January to May), each run reads the list (one request) and the newest
  reports not read yet, into data/nd/<year>/floor.json. Bills under Consideration of Amendments, the Second Reading
  orders (the passage vote) and the Consent Calendar are "listed"; other chambers' messages and conference committees
  aren't used. Measured on three reports of 2025 (House days 35 and 50, Senate day 35; read 2026-12-02, 4 requests with
  the list), against the records' steps: amendments all acted on that day; second reading 55% that day, 97% within four
  days (the next session day); consent calendar none that day, all by the next session day; messages and conference
  committees none (the converter's wording names neither). When the first report is posted (likely the evening before)
  is unverified: check in January 2027.
- **Identical House and Senate bills: measured, none to pair (2026-12-02).** The record names no companion, and Legislative
  Council drafts each bill once; members rarely file one in both houses. One House and one Senate bill whose short titles
  are the only two alike: 5 in 2023, 9 in 2025; none with the same long title as filed. Read: different bills on one
  subject (HB 1561 / SB 2380 of 2025 both became law, chapters 464 and 465, signed two weeks apart; HB 1518 / SB 2371,
  rotary traffic islands, the House's died). Nothing is paired.

## Amendments shown as going to the voters (2026-12-02 audit)

- SCR 4008 of 2025 (legislative term limits) was kept off the November 2026 ballot by the Supreme Court (Bjerke & Larsen v.
  North Dakota Legislative Assembly, 2026 ND 118, June 25, 2026): ballot_results.json's "removed" entry. SCR 4007 went to the
  June 2026 primary, not November: its entered result carries the date; the profile's ballotLine() still says "by November".

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** fetch.py's bill_videos() reads each bill's video page when its actions changed: a clip per hearing, committee work and floor day, each starting at the bill (video.ndlegis.gov, over http). It reads every measure's page; convert.py's videos() keeps only the records' numbers (51 of 2025's 1,071 lists were concurrent resolutions that aren't records, 2026-12-04).

**Fiscal notes (2026-12-03; states/nd/fiscal.py, notes/fiscal-notes-survey.md).** "What it costs" links each bill's
newest fiscal note, the one fetch.py's `fiscal_notes()` already finds on the bill's versions page
(/assembly/69-2025/regular/fiscal-notes/25-0359-05000-fn.pdf), labelled with the agency that wrote it (the note's
"Agency:" line, as written: "ND Game and Fish", "NDPERS"; the Legislative Council for its "Fiscal Note Substitute",
"no longer has a fiscal impact", Joint Rule 501). `fiscal_notes()` now also keeps the note's section 1 table in
fiscal/<bill>.json ("money": `fiscal.read()`, pdftotext -bbox on page 1 so each figure lands in its column; layout text
misplaces them, HB 1176 of 2025's $473 million read as 2027-29 general fund is other funds 2025-27), plus the agency's
own words in sections 4-7; a note read before this has its PDF read again once (one request, 2 s apart). The headline
reads the session's biennium only (2025-27 for the 69th; named beside the line): one kind of figure, one sign:
"Costs the state's general fund about $6.3 million over two years", "Costs the state about $1.3 million over two years"
(both funds, summed), "... outside the general fund", "Raises/Lowers the state's (general fund) revenue by about ...";
an empty table "No cost to the state" only when the agency's words are empty or say there is no fiscal impact ("minimal"
-> "No significant cost to the state"; "See attached" or anything else -> the link alone). The link alone for revenues
and expenditures together, signs that differ (money moved between funds, SB 2142), figures only in another biennium
(HB 1225: 2027-29), appropriations from a fund the table shows no spending from (HB 1575: $703 million general fund
spending, appropriated mostly from other funds), or any hedge in sections 4-7 (unknown, could, up to, potential ...).
Coverage: about one bill in four has a note (2025: 246 of 1,051 linked in the branch test, 2023: 239); of 186 notes
read on GitHub, about half get a line. Hand-checked 2026-12-03 against 25 notes read here (ndlegis.gov answers; Drupal's
stock robots.txt, no crawl delay): the first rule wrote 20 headlines, 16 right; the misses (HB 1575's fund, SB 2046's
"See attached", SB 2155's unrelated remark and HB 1034's "minimal" read as "No cost") made the rules above, after which
all 22 headlines among the 25 were right and the other 3 the link alone.

**The law's date (2026-12-06).** A law over a veto is dated by the second house's override vote, not "Filed with Secretary of State" (HB 1416 of 2023: Apr 19, not Apr 20); since 2026-12-06.
- **Committee reports' votes say what they recommended (2026-12-06).** A "do not pass" report's roll call keeps the record's
  tally and says so: "The Senate Industry and Business Committee recommended it not pass · 5–0" (HB 1395 of 2025's "do not
  pass 5 0 0" read "Voted down ... 0–5", beside a road showing it through committee, which every report is); a report
  without a recommendation, "Sent on without a recommendation by the ..." (vote[7] "H", vote[8]: tracker.html's
  `voteDid()`). A floor vote whose line says "failed to pass" is marked failed (vote[7] "F": "Senate floor (failed)").

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

In the light files: 2021's (November, 20 bills, marked by the day they came in) and August 2016's one bill, SB 2379 (the
budget cut, signed August 4, 2016), which the file had as August 2015.
