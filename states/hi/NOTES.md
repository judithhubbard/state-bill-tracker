# Hawaii

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Hawaii (built 2026-11-15, from Open States):** the Legislature's site (capitol.hawaii.gov) turns automated readers
  away, and data.capitol.hawaii.gov is the same site without the block, so neither is ever read (the owner's decision
  2026-11-13; links on the page point there for visitors; replaced 2026-12-01 by the Legislature's permission and
  states/hi/capitol.py, below). `states/openstates_bulk.py hi` puts Open States' bulk records
  down as the first copy and `python3 states/hi/fetch.py` asks the API for changes (see its docstring; 110 requests a day,
  sharing the free tier with Arizona) into data/hi/<year>/bills/; `python3 states/hi/contacts.py` (in states.json's run
  after fetch.py) builds the contacts; `states/hi/towns.py` was run once. A page per two-year Legislature (`YEARS = 2`,
  2025-26 is the 33rd; decided 2026-11-15): bill numbers run through both years and an unpassed bill carries over to the
  second year where it stands, which Open States repeats in the second year with its whole history ("Carried over to 2026
  Regular Session."), so a bill is read from the second year's folder when it's there (`keys()`); laws are numbered each
  year, so `chapter` is "250 of 2025" ("Act 250 of 2025"). Sessions from the third Wednesday of January to early May;
  `STATE.dated` and `P.SESSION_ENDS` hold each year's sine die and the governor's 35th and 45th working days after it
  (add each year's; `STATE.workdays()` leaves out weekends, Memorial Day, Kamehameha Day and July 4, which reproduces
  2023-26's deadlines). HB and SB only; constitutional amendments are bills ("PROPOSING AN AMENDMENT TO ARTICLE ..."):
  tagged "const", two-thirds of each house's members on final reading (or a majority in two successive sessions), then the
  voters; the governor gets notice, no veto; "Enrolled to Governor" on them isn't a sending (2024 HB 2802 and SB 2927; 2026
  SB 121 and SB 3219, matching Ballotpedia; HB 2509 of 2024 and SB 2152 of 2026 died in conference).
  `states/hi/convert.py` reads the history lines, each from one house's journal (the governor's lines appear in both:
  kept once, dated by the date the line names); sorted by date and Open States' `order` (newest first within a day, so
  reversed). Referrals "Referred to HLT, CPC, FIN" (in turn) and "AEN/TCA, JDC/WAM" (a slash: jointly; the first named is
  the bill's committee, "Heard jointly with ..." a step); committee codes named by year in `P.COMMITTEES` (from the houses'
  announced lists: the Senate reorganized in 2025 and 2026, the House in 2025). A committee's decision: "The committee(s) on
  AEN recommend(s) that the measure be PASSED, WITH AMENDMENTS. The votes in AEN were as follows: 4 Aye(s): ...; Aye(s)
  with reservations: ...; 0 No(es): none; and 1 Excused: ..." (member by member: `committee_vote()`); "deferred" / "HELD"
  is `heldAction` ("Deferred"; committees never vote bills down on the record); "deferred until <date>" is only a
  postponement. "Reported from X (Stand. Com. Rep. No. 570) ... referral to JDC" is the report; the second reading
  ("Report adopted; Passed Second Reading ... and referred to JDC", House "Passed Second Reading ...; placed on the calendar
  for Third Reading") sends it on; "Passed Third Reading" is the passage. The second house amending the bill anywhere (in
  committee, on second reading, which is where the Senate usually amends, or on third) means the first house must agree
  ("House agrees to Senate amendment(s)" then "Passed Final Reading") or both pass a conference draft (CD 1) on final
  reading; "Returned from Senate (Sen. Com. No. 828)." without "in amended form" is passed unchanged. "Transmitted to
  Governor." / "Enrolled to Governor." sent; "Notice of intent to veto" (a step; stage-4 status "On the governor's
  intent-to-veto list"); "Act 250, on 06/30/2025" signed, "Became law without the Governor's signature, Act 245", "Vetoed
  on ..." a veto, "... line-item appropriations veto" / "various appropriations throughout the bill" items vetoed (then
  signed as an Act), "Veto overridden - 2/3's vote" in each house then "Act 029, ..., veto override" (SB 921 of 2023, vetoed
  during the session). Laws and vetoes by year, matching the governor's announcements exactly (`python3 -m
  states.hi.convert`; Act numbers run 1-N with none missing): 2023 263 laws (263 of 274 enacted, 5 without signature, SB 921
  over a veto) and 11 vetoes; 2024 253 and 7; 2025 313 and 8 (321 enrolled less 8); 2026 266 and 1 (SB 3262; line items
  on SB 2600). Votes from the lines' own lists, not Open States' vote records (which split "Lee, M." into two voters and
  have no House floor votes): committee votes and every third/final reading and override member by member; the Senate's
  floor lines give the ayes ("Ayes, 24; ... Noes, 1 (Senator(s) Awa). Excused, 0 (none)." or "0 No(es): none. 1 Excused:
  ..."), the House's name only noes and excused, so its ayes are 51 less those (one too many while a seat is vacant: SB 121's
  House vote shows 43-6, the press 42-6). Names are surnames ("Lee, M.", "Keohokapu-Lee Loy" for Sue Lee Loy) tied to
  today's members (`seat_of()`; people file); for 2023-24 only surnames that also vote in the current Legislature's
  house; the rest stay names ("H?Ward", "S?Kidani": both voted in 2025-26 and are off the November 2026 people file).
  Sponsors: Open States splits "LEE, M." into "LEE" and "M." (joined back). Titles: the official titles say only
  "RELATING TO TAXATION.", so the title is the first sentence of Open States' abstract (the Legislature's description of
  the current draft, cut near 140 characters) and the summary is the official title plus the whole description; there's no
  other summary, so no "What it does" (How's "About this data" says so, and explains "Effective 7/1/3000", the defective
  date that keeps a bill in play for conference). Topics from committees (`COMMITTEE_TOPICS`) and words in the title,
  description and subject terms. Earlier Legislature linked by the same description word for word, or the same official
  title and first introducer with 60% of the description's words (454 of 2025-26's bills). Contacts: the people file (party,
  district, email; no phones exist there, none shown; photos on capitol.hawaii.gov left out); committees with the members
  who voted in them in the latest year, no chairs (the histories don't name them). Leaders: Speaker Nadine Nakamura,
  President Ron Kouchi; the 34th Legislature organizes in January 2027. Governor Josh Green (D): 10 working days during the
  session; for bills sent in its last 10 days or after (most), the intent-to-veto list by the 35th working day after sine
  die and a decision by the 45th, else law without signature; item vetoes on appropriations; override two-thirds of each
  house's members, in a special session on the 45th day for vetoes after the session (Art. III, sec. 16-17). The
  governor's contact form and phone ((808) 586-0034) are from governor.hawaii.gov's contact pages (read by program
  2026-11-15, not checked by the owner); the governor elected in November 2026 takes office December 7, 2026: add to
  `GOVERNORS` and legislatures.json if it isn't Green. Places (`towns.py`): Census-designated places (Hawaii has no
  incorporated cities) and the counties, separate Senate (25) and House (51) lists. data/hi/incomplete, written by fetch.py
  before the bulk import, stays until fetch.py's next run on GitHub removes it; until then build_site.sh skips Hawaii.
- (2026-11-19) A record's `last` is the day of the latest line the history shows, not of a "routine" line it leaves out
  (floor amendments, conferee changes, rescheduled meetings): 257 of 2025-26's and 324 of 2023-24's status rows had a date
  and no wording (HB 48: 2026-04-01, now 2025-12-08 "Carried over to the 2026 session").
- **The next Legislature (2026-11-22):** Hawaii has no prefiled bills: the 34th Legislature's (2027-28) are introduced from the opening day, January 20, 2027. fetch.py asks Open States for its session list daily while this year's is missing and reads it once listed; the current year's first copy never holds Hawaii back (`never_downloaded()`), and convert.py's `sessions()` shows a year as soon as fetch.py's first pass over it is whole and has a bill (the 500-bill rule is for a bulk import's partial copy).
- **Phones (2026-11-22):** from the Public Access Room's "Email, Room & Phone Directory" (the Legislative Reference
  Bureau's lrb.hawaii.gov, not capitol.hawaii.gov; robots.txt bars only /wp-admin/). The PDF's name changes with each
  edition (2026/11/2027-Room-Phone-Email-A.pdf, the 34th Legislature's, dated 11/10/2026), so `directory()` in
  states/hi/contacts.py reads the link from https://lrb.hawaii.gov/par/current-legislature/ once a day and the PDF only
  when the link changes (data/hi/par_directory.json). It lists names ("Awa, Brenton"), email, room and phone, no
  districts: each people-file member is matched in the same house by email, else surname and first name ("Keohokapu-
  Lee Loy, Sue L." is Sue Lee Loy). Until the 34th Legislature sits (January 20, 2027), the people file is the 33rd's:
  67 of its 76 members are in the new directory in the same house and get its phone; the 9 leaving (Belatti, Cochran,
  Gedeon, Pierick, Shimizu, Ihara, Rhoads, Fevella; Sayama, moving to the Senate) have none, as before. The directory's
  typo "sensayama@capitol.hawaii,gov" is fixed; emails stay Open States' (they agree for 66 of the 67; Sue Lee Loy's is repleeloy@ there, repkeohokapuleeloy@ in the directory). data_check's "emails
  that aren't addresses" FAIL came from it, and found three more states' (CT, AL, CO: their NOTES).
- **Summary line (2026-11-23):** the summary was the official title then the description ("Relating to building codes.
  Amends responsibilities of the State Building Code Council."), so 91% of panels opened with a heading. Now the
  description comes first; the official title follows it ("... Relating to building codes.") unless its words already
  appear in order in the description (`repeats()` in states/lead_first.py: "Relating to state funds." for a description
  defining "state funds"), and the summary is empty when the description is only the title's sentence (the page doesn't
  repeat the title). 2023-24: 2,770 titles moved to the end, 2,457 left out as repeated, 434 summaries now empty; 2025-26:
  2,419, 2,720 and 371. Issue matches (title + summary) changed for one bill (SB 2609 of 2023, "Relating to minimum wage",
  a guaranteed-compensation threshold, no longer matches the minimum wage issue); the "Homeowners and condo insurance"
  trend lost three 2025-26 bills (HB 285, HB 1201, HB 1341) that matched only across the title and summary's join.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's "Passed Third Reading as amended in SD 2" with no "House agrees to Senate amendment"; a disagreement sends it to conference, so almost all are `conf` ("disagrees with ... amendment", conferees, CD drafts) and died there. 327 in 2023-24 (all in conference), 321 in 2025-26 (all); SB 1311 and SB 2487 of 2023-24 (agreed, then no final reading or a failed one) left unmarked; checked HB 27 of 2023.
- **Companion bills as one record (2026-11-30, the owner: by text, under a strict test).** Hawaii's members file the same
  bill in both houses (the governor's, the Judiciary's and OHA's packages, caucus packages, a representative and a senator
  with one draft); capitol.hawaii.gov names them "Companion", but Open States' related bills are empty and those pages
  aren't read. `twins()` in convert.py (states/twins.py's choose() and merged()) pairs one HB and one SB introduced in the
  same calendar year whose descriptions (each bill's current draft) are the same word for word (spacing, case and
  punctuation aside) and the only two of the Legislature that are, or share their first sentence (the record's title), the
  only two, with 0.8 of their words in common (the second branch is mostly a later draft adding a sentence, a defective
  date "Effective 7/1/3000" or a position; only 7 of its 489 pairs are both as introduced). Never a short-form bill; a pair
  of different years (17 in 2023-24, 22 in 2025-26: the same idea filed again in the other house, HB 1610 of 2024 and SB 991
  of 2023) is left apart. 2023-24: 674 pairs (464 same words, 210 first sentence); 2025-26: 700 (421, 279); bills 5,810 ->
  5,136 and 5,631 -> 4,931; laws (516, 579) and vetoes (18, 9) unchanged: no pair both became law or both reached the
  governor; 92 and 110 pairs include a law (HB 145 / SB 861 of 2025, SB 228 / HB 127 of 2023, SB 1534 / HB 1110 of 2023), so
  the odds of becoming law rise from 8.9% to 10.0% (2023-24). The bill that got further leads (stage, houses passed,
  conference, then the longer history). A sample of 50 pairs read 2026-11-30 (25 a Legislature: the 5 lowest-scoring of
  each, then by score band; scratchpad hi_sample.py, seed 7): all 50 the same proposal (HB 1056 / SB 1375 of 2025, HB 145 /
  SB 192 of 2023, HB 1788 / SB 2465 of 2026, constitutional amendments). Known effect: a pair where each bill passed its own
  house and died in the other (HB 1121 / SB 884 of 2023, HB 1644 / SB 2032, HB 2490 / SB 3169 of 2026) is one record with
  both houses' passage flags at stage 2 ("Passed the Senate at some point" counts it; data_check's "both houses' passage
  and no mark" LOOK lists them). `python3 -m states.hi.convert` prints the counts ("companions as one record").

## Data access request (2026-11-24)
The owner asked for direct access to capitol.hawaii.gov's bill records through the Senate IT help desk (she was given a
login to its GLPI ticket system; the request is ticket 10584:
https://senatehelp.capitol.hawaii.gov/front/ticket.form.php?id=10584, log in at https://senatehelp.capitol.hawaii.gov/). No answer as of 2026-11-24; replies arrive in the ticket.
Record any answer in notes/data-requests.md.

- **Older years left at the governor's desk, settled (2026-11-30):** 2015-16: LegiScan's "(ConAm)" bills tagged as constitutional amendments (SB 143, SB 2554 were at the desk). states/hi/light.py's settle(), kept in states/hi/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Permission (2026-12-01, Travis Morita, the Legislature's IT, answering the owner's ticket):** "You are welcome to use
  data.capitol.hawaii.gov for automated access and web scraping; it is actually our dedicated mirror and preferred location
  for that purpose." Also a public REST API in beta, data.capitol.hawaii.gov/api. "Please let us know if you run into any
  issues or blocks." This replaces the 2026-11-13 decision not to read data.capitol.hawaii.gov.
- **The Legislature's own pages as the source (built 2026-12-01, the model Arizona's switch):** `states/hi/capitol.py` reads
  data.capitol.hawaii.gov (one request at a time, 2 seconds apart, the User-Agent naming statebilltracker.org; a 403 or 429
  stops the run): each year's bill lists (advreports/advreport.aspx?year=Y&report=deadline&active=false&measuretype=hb,
  then sb: one row per bill with its current draft, report title, official title, description, latest status line,
  introducers, current referral and companion; 4-7 MB each, read every hour while the year is live) and each bill's status
  page (session/measure_indiv.aspx, a past year redirected to session/archives/measure_indiv_Archives.aspx) when its list
  row changes or was never read, saved parsed in Open States' shape (Open States' Hawaii records are copies of these
  pages) plus what Open States leaves out (`capitol`: companion, package, current referral, Act, committee reports, hearing
  notices) in data/hi/capitol/<year>/bills/. A second year's list has every bill of the two-year Legislature (2024: 5,536,
  Open States' 2024 folder exactly) and its pages the whole history ("Carried over" lines have chamber "D", Open States'
  no-house lines), so only each Legislature's latest listed year is read. A year's copy is whole (`complete`) once every
  listed bill has been read once; convert.py then reads that year from it (`official()`), else from Open States
  (HI_SOURCE=openstates keeps Open States everywhere; HI_SOURCE=capitol uses a partial copy for testing). A listed bill
  whose page isn't found gets a record from its list row (latest line only, `from_list_only`). Years from 2027 (the 34th
  Legislature; HI_CAPITOL_FROM): 2023-24 and 2025-26 stay Open States' finished copies, which were checked against the
  governor's announcements. States.json runs it after fetch.py, `|| true`, at most 15 minutes a run (HI_CAPITOL_MINUTES),
  so Hawaii stays in the quick lane: a first year (about 3,200 pages, 2.1 seconds each) takes about two hours of runs,
  a second year about 3.3 hours; then a run reads the two lists and the changed bills. It never marks Hawaii incomplete.
  **Compared (2026-12-01):** the lists name exactly Open States' bills (2024: 5,536; 2025: 3,172). A sample of 229 bills
  read from both (114 of 2024, the whole 2023-24 Legislature, and 115 of 2025, by Open States' stage: 80 laws, 15 vetoes,
  3 passed both, 60 passed one, 1 on the floor, 70 in committee; `python3 -m states.hi.compare_sources 2024 2025`, 233
  requests, 8 minutes): all 6,187 history lines the same (date, house, text, order), and the converter's records the same
  in stage, passages, Act, veto, line-item veto, conference, committees, key dates and all 1,244 votes. The differences
  favor the pages: descriptions write "Hawaii" where Open States' older copy has "Hawaiʻi" (28 bills: the site changed
  since, not a reading loss; the rules that compare descriptions keep letters only, so it matches either way), and Open
  States lost Word's non-breaking hyphen ("section 3781, HRS" for 378-1, HB 2552 of 2024; capitol.py reads U+001E as "-");
  report-title subjects split at semicolons only ("Department of Business, Economic Development, and Tourism", which Open
  States split at its commas); and introducers in the Legislature's order (SB 116 of 2024: Wakai first, Open States had
  Inouye; HB 1427 of 2024: Ichiyama first).
  **2026 is unreadable on the mirror today (2026-12-01):** the site says it "archived 2026 session data", but 2026's
  status pages answer measurenotfound.aspx, its reports list 0 records and the archive's year menu ends at 2025 (its bill
  texts, sessions/session2026/bills/, are there). To raise with the Legislature's IT if it lasts. It doesn't matter for
  2025-26 (Open States' copy is whole), and 2027's pages will be under session/measure_indiv.aspx.
  **The REST API (data.capitol.hawaii.gov/api, beta):** needs credentials: an access request (organization, contact name
  and email, intended use, accepting its Terms of Service, api/v1/access-requests or the form at /apiaccessrequest),
  then a client_id and client_secret by email and an OAuth token (an hour). Its Terms: credentials for the stated use only,
  rate limits (120 requests a minute a client), no implying endorsement, beta (may change without notice; "do not rely on
  the API for mission-critical applications until the beta period ends"), and the API's structure not to be redistributed.
  It offers the same as the pages in JSON: /v1/sessions/{year}/measures (every measure with its latest status, paged),
  /v1/sessions/{year}/measures/{type}/{number} (status history with chamber, committee reports, testimony, hearing notices,
  versions, companions, Act), /v1/hearings/upcoming, by-date, by-measure, and the 106 "legacy reports" (the advreports).
  No "updated since" filter. Not requested: asking is the owner's decision (her name and email, accepting the Terms). The
  pages need none of it, so the build uses them; the API could replace them later with no change to convert.py.
  **The official companions:** the lists' Companion column names 1,505 House-Senate pairs in 2023-24 (200 links only one
  way); the text rule (`twins()`) pairs 674, of which 650 are official companions (24 aren't: HB 1110 / SB 1534 of 2023,
  HB 344 / SB 1109 ...). Most official companions drifted apart as they were amended, so pairing on the field alone would
  join bills that now differ; left as it is (the owner's strict test), the field kept in each record for later.
- **Veto messages (2026-12-02):** `states/hi/vetoes.py` reads the governor's message each veto line names ("Vetoed on
  07-07-23 - Returned from the Governor without approval (Gov. Msg. No. 1371)."; budgets' "Vetoed on 06/27/2025 (Gov.
  Msg. No. 1345), line-item appropriations veto."), from data.capitol.hawaii.gov/sessions/session<year of the veto>/
  bills/GM<n>_.PDF (numbers restart each year), once, 2 seconds apart, the same User-Agent and 403/429 stop as
  capitol.py; the first 15 pages as text (a budget's message carries the whole bill) into data/hi/vetoes/<year>/GM<n>.txt.
  A message not posted yet is asked again next run. states.json runs it after capitol.py (`|| true`). Kept: the
  "STATEMENT OF OBJECTIONS TO HOUSE BILL NO. 1088" from after its opening ("Pursuant to Section 16 of Article III ... I am
  returning herewith, without my approval, ...") to "Respectfully,", page headings left out; a later message on the same
  bill wins (SB 1102 of 2025: No. 1413, "Correction to Statement of Objections"). convert.py's `veto_memo()`: a whole
  veto's on the vetoed bill (and SB 921 of 2023, overridden), a line-item veto's on the law (kind "line-item"). Every
  veto line of 2023-26 names a message: 36 messages (2023 13, 2024 11, 2025 10, 2026 2), so all 18 + 9 vetoes and the 7
  line-item laws should have theirs after GitHub's next run; read locally as a test: GM 1128 and 1371 of 2023, 1358 of
  2024, 1345 and 1413 of 2025 (all parsed). **Checked on GitHub's copy (2026-12-02):** all 36 saved; each message's own
  "STATEMENT OF OBJECTIONS TO ... BILL NO." names the bill whose veto line cites it (36 of 36; GM 1406 of 2025, SB 1102,
  is replaced by its correction No. 1413). Two openings were left in (an OCR'd "Article 111" in SB 1511 of 2024, "Under
  Section 16 of Article Ill" in SB 2557 of 2024): `_OPENING` now takes both.
- **Floor calendars (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** The Open States histories already downloaded carry each house's floor notices for third and final
  readings, naming the day: the House "Forty-eight (48) hours notice Tuesday, 04-08-25.", the Senate "48 Hrs. Notice
  04-08-25." (and "(as amended CD 1)") and "One Day Notice 04-08-25.", 1-9 days ahead (mostly 4-5). A vote set for that day
  unless a later line in that house takes the bill off. Measured on every notice, a reading or passage in that house that
  day (within 2 days): 2025-26 House 93.6% (95.1%), Senate 97.9% (99.4%) of 2,742; 2023-24 House 91.1% (98.9%), Senate 96.3%
  (99.5%) of 2,515. Only third and final readings have notices (about 73-79% of Senate passages, 40-52% of House ones).
  Replayed with FLOOR_TODAY=2026-03-03: 11 bills. From 2027, capitol.py's status pages must carry the same lines (check in
  January 2027); the Order of the Day (data.capitol.hawaii.gov) isn't read.
- **The 34th Legislature's members (2026-12-02):** in office since election day (Haw. Const. art. III, sec. 4; balance.py's
  TAKE_OFFICE_EARLY), while Open States' people file still lists the 33rd's. contacts.py's `sitting()` writes
  contacts_2027.json (build_data.py's seated() makes it the members in office): each seat filled in 2026 from the Office
  of Elections' result files (elections.hawaii.gov/wp-content/results/2026 General/summary.txt and 2026 Primary/; robots.txt
  bars only calendars; data/hi/elected_2026.json, weekly): the general election's winner, and for a seat with no general
  contest the primary's (one candidate left after the primary is elected: 20 House and 9 Senate seats); the 10 Senate
  seats not up keep their holdover senators from contacts_2025. Names, emails and phones from the PAR's 2027 directory
  (all 76 matched by surname, then first name). 44 D, 6 R, 1 G in the House; 22 D, 3 R in the Senate: Brenton Awa (S:23)
  is still a Republican here (he left the party November 6, per Hawaii Public Radio; no official list read here gives
  party). House District 43's Republican primary tied (842 each); both were on the general ballot without a party and
  Kanani Souza won: his party is the primary's.
- **Photos (2026-12-03):** the Legislature's list of legislators on data.capitol.hawaii.gov (the mirror its IT asked
  programs to use; www.capitol.hawaii.gov answers them with Cloudflare's block), one page with each member's photo, name
  and district (photos.py's `hi_legislators()`, weekly). It is the 33rd Legislature's until January, so a seat's photo is
  used only for the member of that name (H:18's is Joe Gedeon's, not Jaime Wataru's). 66 of 76 before, 69 after (Miyake,
  Iwamoto, Hartsfield); the 7 left are new members with no page yet (Wataru, Turbin, Ross, Aiu, Rosenlee, Nakamatsu,
  Bass) and none on Wikidata or Commons: they come when the list shows the 34th.

- **Vetoes overridden or re-enacted (2026-12-03, states/LIGHT.md "Vetoes overridden later").** `record()` let a veto stand
  over any Act line unless both houses' override votes were read; in July 2021 HB 54, HB 1299 and SB 589 were vetoed,
  amended and passed again in the special session and signed as its Acts 6, 9 and 8, so they showed vetoed. An Act dated
  after the last veto is now the law. Light: 2015-16 507 / 15 (SB 2077, overridden July 20, 2016, from LegiScan's lines),
  2019-20 360 / 25 (SB 126, Act 9 of 2020), 2021-22 565 / 43. 2023-26 unchanged (checked: no stage changed).

- **2023-26 and the members from the Legislature's own pages (2026-12-18, the owner's decision: Hawaii fully official).**
  capitol.py's `FROM` (HI_CAPITOL_FROM) is now 2023, the shared window's first year: besides 2027 on, it reads each
  Legislature's second-year list and pages, 2026 (5,309 bills) and 2024 (5,536), the newest first after this year's,
  from the archive pages (session/archives/measure_indiv_Archives.aspx, which a past year's status page redirects to).
  2026's pages, unreadable on 2026-12-01 (above), answer again: its list named 5,309 bills on 2026-12-18, exactly Open
  States' 2026 folder. About 10,850 pages at 2.1 seconds is about 6.3 hours: some 26 runs of 15 minutes
  (HI_CAPITOL_MINUTES), resuming from read.json; a year switches to the Legislature's copy (`complete`) once every listed
  bill has been read once, and Open States' copy is read until then (fetch.py's `official_serving()` stops asking the
  API for a year whose list capitol.py read in the last day; 2023-26's Open States copies are finished and stay as they
  are). A Legislature's first year (2023, 2025) is never read: its bills are all in the second year's pages, and convert.py's
  `keys()` takes each bill from the second year's folder.
  **Compared 2026-12-18 (`python3 -m states.hi.compare_sources 2024 2026`, 93 requests 2.1 s apart):** 89 bills read from
  both (51 of 2026 by Open States' stage: 9 committee, 9 passed, 9 conference, 9 laws, 2 vetoes and others; 38 of 2024,
  with HB 2802, SB 2927, HB 2509, SB 921, SB 1311, SB 2487): all 2,213 history lines the same (date, house, text, order),
  and the converter's records the same in stage, passages, Act, veto, line-item veto, conference, committees, key dates
  and all 423 votes. Differences, as on 2026-12-01: the descriptions now write "Hawaii" where Open States' copy has
  "Hawaiʻi" and single spaces after a period (6 bills; titles and summaries follow), report-title subjects split only at
  semicolons (5), and introducers in the Legislature's order (4: HB 1343 of 2026 lists Woodson first, Open States Souza;
  HB 428 Nakamura, Open States Cochran; the first introducer is the bill's sponsor on the page).
- **Members from the Legislature's list of legislators (2026-12-18).** data.capitol.hawaii.gov/legislature/
  legislators.aspx?chamber=all (one page; photos.py already read it for photos): a card per member of the Legislature
  now sitting, "Alcos III, David (R)", the post ("Asst. Minority Leader"), "House District 41", the Capitol room, phone
  ("Phone:" for representatives, "Phone/Fax:" for senators), email and memberpage id; a member whose term ended early
  stays on the list with "Term of Office Ended: 02/13/2026" beside the successor (Daniel Holt and Cov Ratcliffe, House
  28; Michelle Kidani, Senate 18, ended 06/30/2026, and her appointed successor Danielle Bass isn't on the list yet).
  capitol.py's `read_legislators()` reads it once a day, first in its run, into data/hi/legislators.json (`ended` kept;
  fewer than 70 serving keeps the last copy). convert.py's `people()` (the names votes and sponsors are tied to) takes
  the serving members from it, family name without "III" or "Jr." and the name a member goes by (a quoted nickname,
  else the first name that isn't an initial: "M. Cov" is Cov, 'Herbert M. "Tim"' is Tim); Open States' people file only
  when the list was never read. contacts.py's `official()` builds each Legislature's contacts from it: party, district,
  post (the leaders' and whips' posts, "Asst." written out; the Speaker and President stay the profile's LEADERS),
  "Room 324", the Capitol phone, email and the member's page (www.capitol.hawaii.gov/legislature/memberpage.aspx?
  member=249); a member already in the session's contacts file keeps the name the site has used ("Sue Lee Loy", "Tim
  Richards", not "Sue L. Keohokapu-Lee Loy") and photo; a seat with no serving member keeps the last file's member (S:18,
  Bass), printed. `from_openstates()` is the old build (the people file and the PAR directory's phones), the fallback.
  The next Legislature's contacts (sitting(), from election day) are unchanged: the Office of Elections' results and the
  PAR's 2027 directory until the list shows the 34th Legislature.
  **Compared 2026-12-18 with the old build over the same day's files:** the same 76 seats, names, keys, parties and
  photos; votes and sponsors tied to the same seats in every 2023-24 and 2025-26 record (10,810 and 13,262 floor-vote
  entries); new: 75 rooms (none before), 25 posts (Vice Speaker Ichiyama, Majority Leader Quinlan, Minority Leader
  Matsumoto ...), 9 phones the PAR directory lacked (the members leaving in 2027: Cochran, Gedeon, Sayama, Belatti,
  Shimizu, Pierick, Ihara, Rhoads, Fevella), Sue Lee Loy's email as the Legislature writes it (repkeohokapuleeloy@), and 10
  members' page links that pointed at 2019 addresses.

**An ended Legislature's member list is kept (2027-01-01).** contacts.py no longer rewrites contacts_<session>.json once the
session's second year is over (`ended()`); members_2025.json is the 2025-26 list as of November 15, 2026, to repair one written since.
