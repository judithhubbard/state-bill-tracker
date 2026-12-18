# Arizona

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Arizona (started 2026-10-31, from Open States: see the az-open-states memory):** `python3 states/az/fetch.py` reads
  v3.openstates.org with the owner's free API key (~/.openstates_api_key; GitHub secret OPENSTATES_API_KEY). The free tier
  allows 250 requests a day (20 bills each): the first copy of three sessions takes two days, resuming from the saved page,
  and stops cleanly at the daily limit; then a day's changes (updated_since) are a few requests. Local runs and GitHub's
  share the quota. Years older than the API's three (2023) come only from an Open States bulk file
  (`states/openstates_bulk.py az`, run before fetch.py; the owner names it in states/az/bulk.json:
  "AZ_56th-1st-regular_json_<id>.zip"), never from the API. The bulk file names sponsors and voters without person ids:
  `roster()` in convert.py ties each name to who held a seat in that house that session, from states/az/people.json
  (Open States' public-domain people data, current and retired, roles since 2023; made once by `states/az/people.py`
  from raw.githubusercontent.com, committed, since 2023's members won't change), by full name or another of the person's
  names, else first and last name, else last name and initial, else a last name only one candidate has (each looser test
  only when no stricter one matched in either house, the bill's house first: Sen. Anna Hernandez co-sponsoring a House
  bill isn't Rep. Alma Hernández); members seated that day first, then anyone seated that session (roll calls list members days after they leave: Liz Harris, expelled
  April 12, 2023). `ROLE_FIX` adds Flavio Bravo's House role (District 26 until his Senate appointment on May 8, 2023),
  missing from his file. Every 2023 sponsor name (6,384 on 1,562 bills) gets a party, and the
  prime sponsor's 2023 district goes on the bill; every roll-call name resolves to a 2023 member, but, as in the API's
  years, a vote is tied to a seat only when the voter holds one now (their current seat) (62% of 2023's not-yes names; the rest are
  members who have since left, kept as names: "S?Juan Mendez"). The API's years use the same people data: a sponsorship
  without an id (239 in 2024, members who had left) is matched by name the same way, also against roles that ended in the
  three months before the session for full names (Open States ends Amish Shah's, Jennifer Longdon's and Leezah Sun's terms
  on January 1, 2024, though they're named on 2024's bills), and one with an id gets that session's district and house
  (`by_id()`), not the person's current ones. Joseph Chaplik and David Marshall, Sr. left the House mid-2026 (Open States
  ends their terms March 25 and April 22; their last votes are February 26 and April 16), so their 2026 votes are names. `states/az/azleg.py` reads www.azleg.gov at its 120-second crawl delay (member rosters for phones and
  rooms; the committee pages list meetings only, so there are no chairs yet; resolutions' official titles to tell
  constitutional amendments from laws sent to the voters). `states/az/convert.py` uses Open States' action classifications;
  some committee reports don't name their committee. Open States has no chapter numbers (read from apps.azleg.gov's bill lists since 2026-11-30, below), and about 10 bills a year stop
  after passing both houses (gaps in its records). 30 districts with a senator and two representatives each (New Jersey's
  scheme, "H:12a"/"H:12b"). Earlier years linked by short title.
- **Committee agendas (2026-11-22):** official, not Open States: `agendas()` in states/az/azleg.py, first in its run,
  reads www.azleg.gov at the 120-second crawl delay (robots.txt allows /standing-committee and /agendas/; apps.azleg.gov,
  "Disallow: /", isn't read). /standing-committee lists every standing committee's meetings of the session (day, committee
  and its id, Revised and Cancelled boxes, time such as "2:00 P.M. or upon recess or adjournment of Floor", and the agenda
  PDF, /agendas/0217012170130.pdf); each PDF ("ARIZONA HOUSE OF REPRESENTATIVES ... COMMITTEE ON EDUCATION", one row per
  bill starting "HB2313") is read with pdftotext and kept as text in data/az/azleg/agendas/ (read.json: when each was
  read). Meetings from yesterday to three weeks ahead, cancelled ones left out, into data/az/<year>/agendas.json ("House
  Education", "Senate Rules"); `agendas()` in convert.py keeps meetings from today on. At the crawl delay about seven PDFs
  fit in a run (`AGENDA_LIMIT`, 14 minutes, with the list's own request): unread agendas first (soonest first), then ones
  the list shows revised or retimed, then any read over twelve hours ago (revisions keep the address: "REVISED #3").
  The workflow's az run needs pdftotext (poppler-utils), as MI's and NC's do. Tested 2026-11-22 offline with the list as
  served that day (388 meetings of 2026) and the House Education agenda of 2026-02-17 (21 bills; the five whose records
  were already downloaded matched, and the rest are in the same form, HB2313) and live (no meetings ahead). Untested: the
  list in January 2027 (whether it shows the 58th Legislature's meetings by default), Senate agendas' layout, and how
  far ahead agendas are posted against seven PDFs a run.
- **Next year's prefiled bills (2026-11-22):** Open States lists 58th-1st-regular (2027-01-11) already, with no bills on
  2026-11-22 (2026's first prefiled bill was dated 2025-11-15). fetch.py asks for one bill a run and makes data/az/2027/
  only once there is one; convert.py's `sessions()` shows this or next year from its first bill (500 only for past
  years). A year not begun never marks Arizona incomplete.
- **Summaries (2026-11-22): the yearly Summary of Legislation.** Both research staffs publish one PDF a year about two and
  a half months after sine die, on www.azleg.gov (robots.txt allows /alispdfs/): /alispdfs/<57>leg/<2R>/House/
  SummaryComplete.pdf (House Majority Research Staff's "Book", Last-Modified 2026-08-27 for the session that ended June 13)
  and .../Senate/SummaryComplete.pdf (Senate Research Staff's "Spiel", 2026-09-25). Each has a paragraph on every measure
  that passed the Legislature: laws (with chapter), vetoed bills and measures sent to the voters. `books()` in azleg.py,
  after the resolutions, reads each year's two once at the crawl delay (from August for the current year; a 404 again
  after a month) into data/az/azleg/books/<year>-House.txt and -Senate.txt (pdftotext). `states/az/books.py` reads them:
  the House's entries ("HB 2502 (Chapter 201): title", the paragraph, "Effective: ...", "Click here for bill history.")
  first, the Senate's ("title (S.B. 1020) – Chapter 13", then paragraphs to the next heading; its committee boxes, page
  numbers and "SEE THE ... COMMITTEE." pointers left out) for the rest. 2024's House file at that address is the House
  Journal, not the book, so 2024 is the Senate's. "What it does" says which ("From the House Majority Research Staff's
  Summary of Legislation."). A budget bill's mirror ("HB 4155/SB 1848") isn't given the summary: it didn't pass. Before:
  no "What it does" at all. After (2026-11-22, with a local copy whose 2026 first copy wasn't finished): 2024 333 of 1,708
  bills (19.5%: all 257 laws and every veto), 2025 440 of 1,779 (24.7%: all 265 laws, 174 vetoes); 2023 and 2026 the same
  once their bills are in (373 and 440 entries in the House books). Bills that never passed: the staffs' bill summaries
  and fact sheets (next paragraph, since 2026-11-30). The eight books were read once on
  2026-11-22 from the owner's computer.
- **Bill summaries and fact sheets (2026-11-30, the owner's decision): "What it does" for bills that didn't pass.** Each
  research staff writes a short document whenever a committee or the floor takes a bill up: the House Majority Research
  Staff's bill summary (www.azleg.gov/legtext/57leg/2R/summary/H.HB2375_031826_HOUSEENGROSSED.DOCX.htm: Overview, History,
  Provisions; a strike-everything amendment's own "Summary of Strike-Everything Amendment") and Senate Research's fact
  sheet (.../summary/S.1829JUDE_ASPASSEDCOW.DOCX.htm, for House bills S.2001HHS...: Purpose, Background, Provisions,
  amendments, votes). Word's HTML, windows-1252; file names with spaces and "&" ("H.HB2121_012826_CAUCUS & COW.DOCX.htm").
  robots.txt allows /legtext/ at its 120-second delay, but the folder listing answers 403 and /DocumentsForBill.asp is
  disallowed, so the names come from Open States' "documents" ("HOUSE SUMMARY: 02/21/2024 House Engrossed", "SENATE FACT
  SHEET: 02/05/2024 GOV As Passed COW"): 2023 and 2024 from the bulk files (`BULK` in states/az/summaries.py, read once;
  830 of 1,656 and 955 of 1,772 bills have one: bills no committee heard have none), 2025 on from the API (include=documents,
  20 bills a request: about 93 and 110 requests for 2025 and 2026; at most 50 a day, `DAILY_MAX`, counted in
  data/az/openstates_docs_quota.json, after fetch.py's own requests; then the current year's session once a day with
  updated_since; since 2026-12-05 2025 on come from the Legislature's web service instead, Open States only when it
  fails: "The Legislature's web service", Documents index). Index: data/az/<year>/summary_docs.json. apps.azleg.gov isn't used (documents are outside the
  webmaster's terms). `summaries_step()`, last in azleg.py's run (after the agendas, which stay first), reads at the crawl
  delay until 24 minutes after the run began (`SUMMARY_UNTIL`, AZ_SUMMARY_MINUTES; so the job stays under the quick lane's 30
  minutes: about 11 a run with nothing else to read), per bill without a Summary of Legislation entry (and not a resolution
  that doesn't go to the voters) the latest document (`pick()`: the note's date, then the later version: sent to the governor or
  decided, engrossed or passed by the other house, Committee of the Whole, as passed by committee, a committee's), the
  newest year first, then the bills that went furthest, then the newest; saved as its paragraphs' text in
  data/az/azleg/summaries/<year>/<HB2001>.json; read again only when the picked link changes (a later version); a 404 goes
  in azleg/summaries_missing.json and the next document is picked; a 403 or 429 stops the step. `what()` keeps the Overview
  or Purpose, then each Provision as a "• " line (sub-items joined to theirs, "(Sec. 1)" references, subheadings, "Makes
  technical changes", "Defines terms" and the general effective date left out); the history/background, fiscal lines,
  amendments and votes aren't shown. Label: "From the Senate Research Staff's fact sheet, March 4, 2026." (the note's
  date); a House strike-everything summary says "... summary of the amendment that replaced the bill's text". The yearly
  book still comes first where a bill has one. Backlog on 2026-11-30: 463 documents for 2023, 594 for 2024, about 500 and
  600 for 2025 and 2026 once listed: about 2,150, some 16 days of runs at 12 runs a day. Parsed by hand 2026-11-30: 16
  documents of all four years, House and Senate, committee to transmitted.
- **"What it does" from the bill's text (2026-12-01, the owner: "can we still do this?"):** for bills with neither a
  Summary of Legislation entry nor a staff bill summary or fact sheet (mostly bills no committee heard),
  `states/az/billtext.py` quotes the bill as introduced with the shared `states/billtext_lead.py` (statement of intent,
  the opening of each new section, else the whole sentences it adds; no AI), labelled "From the bill's text as
  introduced: ...". Address: www.azleg.gov/legtext/<56>leg/<1R|2R>/bills/<HB2001>P.htm ("P", the introduced version;
  robots.txt, re-read 2026-12-01, allows /legtext/ at Crawl-delay 120 and disallows /DocumentsForBill.asp). Confirmed
  from Open States' bulk files: every bill of 2023 and 2024 lists its "Introduced Version" at exactly that address (1,675
  of 1,675 and 1,798 of 1,798); 2025-27 use the same pattern (azleg.py's resolutions() reads 2025's and 2026's from it,
  and SB 1677 of 2025 and SB 1003 of 2027 answered); a 404 goes in azleg/texts_missing.json, asked again after a month.
  The page is Word's HTML: added wording is `<span class=UP>` (capitals only by the style sheet), struck wording
  `<span class=O>`, both styled by class, so `page_html()` turns them into the inline styles billtext_lead reads and
  drops the hidden START_STATUTE markers. "Section 1." / "Sec. 2." mark the bill's sections; an uncodified section's
  heading follows its mark ("Sec. 2. Requirements for enactment; two-thirds vote"), and boilerplate headings
  (`BOILER_HEAD`) are left out; each statute a bill adds ("6-1802. Student loan ombudsman", then wording all added)
  counts as a section of its own; a statute that opens "In this article, unless the context otherwise requires:" is
  definitions and left out; "A." / "1." numbering is read as "(A)" / "(1)". Drafts sometimes type words in capitals inside
  added wording (SB 1003 of 2027: "government mass SURVEILLANCE network"): written as the bill writes them elsewhere
  (`recase()`; a word never in lower case, such as AHCCCS, stays). Cached as sections in data/az/<year>/leads.json (read
  once ever: the introduced text doesn't change). **Order and budget:** azleg.py's `texts_step()` runs after
  `summaries_step()` in the same window (SUMMARY_UNTIL, 24 minutes from azleg.py's start, so the job stays in the quick
  lane): while staff summaries are left to read, the summaries stop `TEXT_SHARE` (2) requests early for the newest
  session's texts (next year's prefiled bills, which have no summary until a committee hears them); once none is left,
  texts take the whole window (about 11 a run). Newest year first; in a year the bills that went furthest, then the
  latest acted on; a year waits until its staff documents are listed in full (2025 and 2026 weren't on 2026-12-01), and a
  bill whose staff document is listed but unread waits for it. Need it (GitHub's copy, 2026-12-01): 2023 767, 2024 758,
  2027 5 so far; 2025 and 2026 about 800 and 1,000 by 2023-24's share (about 65% of the bills the books don't cover).
  Tested 2026-12-01 on four texts (five requests, robots.txt included, 120 s apart): HB 2348 and HB 2563 of 2024, SB 1677
  of 2025, SB 1003 of 2027, e.g. HB 2348: "• The position of student loan ombudsman is established in the department.
  • A person acting as a student loan servicer must obtain a license from the deputy director. ..."; HB 2563 (amends
  A.R.S. § 15-2402): its added sentences and "Amends A.R.S. § 15-2402 and 15-2403."; data_check's lead checks pass.
  Order of "What it does": the book, else the staff document, else the text.
  **Reviewed 2026-12-02:** the pace is robots.txt's 120 seconds (the webmaster's 2026-12-01 answer offered the web
  service's credentials, not a faster www.azleg.gov; none have arrived), in the window the staff summaries already had
  (no added run time; get_bytes() keeps one 120-second clock for every azleg.gov request). 17 introduced texts of bills
  no committee heard (2024-26) read as a sample: 12 leads, every one the bill's own words (checked against the page),
  none boilerplate; no lead for a technical-correction bill and for 4 others (amendments adding only list items or
  fragments, HB 2219 of 2024, SB 1360 of 2026; new statutes that open with a list whose first item is too long or leads
  into its own list, SB 1339 and SB 1576 of 2026: billtext_lead's opening() gives nothing there, in every state). So
  about 70% of the bills read get a lead. Fixed then: a citation's abbreviation was lowered by `recase()` ("102 stat.
  2467", SB 1706 of 2024: now as written); a new statute's opening construction clause ("This chapter does not ...
  affect any rights ...", HB 2909 of 2026) is skipped (`NOT_AFFECT`); a page the reader fails on is kept with no sections
  and its error instead of being asked for again every run ahead of the queue. data_check az: 0 FAIL.
- **Veto letters (2026-11-22, OCR, the owner's decision):** the governor's own copies (linked from azgovernor.gov's
  "Legislative Action Update" releases) are on mcusercontent.com, whose robots.txt is "Disallow: /" for every program,
  and azgovernor.gov's news index answers 403: not used. The Legislature keeps the same letters on www.azleg.gov, which
  its robots.txt allows: /govlettr/<56|57>leg/<1R|2R>/<hb4115>.pdf (2023-24 is the 56th, 2025-26 the 57th; 1R odd
  years). They are scans with no text layer. `veto_letters()` in states/az/azleg.py, last in its run, asks for the letter
  of each bill Open States shows vetoed, at the 120-second crawl delay, for at most 22 minutes a run (about ten letters;
  2024-26 is about 300 vetoes, so the first pass takes a few weeks of runs), the newest year first, and reads it once by
  OCR into data/az/<year>/vetoes/<HB4115>.json (states/letters.py's `scanned()`); a 404 is noted in
  azleg/veto_letters_missing.json and asked for again after a month. `veto_message()` in convert.py keeps the reasons
  (after "RE: ..." and "Speaker Montenegro,", to "Sincerely,") on the vetoed bill, with `ocr` and the letter's address
  (the page says it was read from a scan and links it). Quality on four letters (HB 4115 of 2026, HB 2091 and SB 1001 of
  2025, HB 2063 of 2024): typed, clean scans in Hobbs's one-page format; read with no errors seen against the page image.

- **Permission for apps.azleg.gov (2026-11-24):** the owner asked the Legislature's webmaster (webmaster@azleg.gov,
  through azleg.gov's contact form, 2026-11-24 18:01 UTC) whether our program may read apps.azleg.gov's bill data directly
  despite its robots.txt ("Disallow: /"): each bill's status, actions and votes and the session's member list, only bills
  changed since the last run plus the session's bill list, one request every 10 seconds, identified as
  "statebilltracker.org", stopping at once if asked. The Webmaster answered the same day (2:11 PM Arizona time): "This
  should be fine. Thank you". Those are the terms: keep to them (rate, scope, User-Agent). Until a build from
  apps.azleg.gov is compared with the Open States one and switched, Arizona still comes from Open States.
- **apps.azleg.gov as the source (built 2026-11-24, not switched yet):** `states/az/fetch_azleg.py` reads the
  Legislature's own data service within the webmaster's terms (above): one request every 10 seconds, the User-Agent naming
  statebilltracker.org, only bill status/actions/votes (sponsors are part of a bill's status), a 403 or 429 stops the run.
  Sessions from 2025 (the 57th Legislature) on; 2023 and 2024 stay Open States' finished copies. Endpoints (JSON, gzip):
  /api/Session/ (session ids: 2023 127, 2024 128, 2025 129, 2026 130, 2027 131); /api/Bill/?sessionId=<id> (the
  session's whole bill list, about 2,000 measures, 7 MB compressed: reading dates, the governor's action and date, chapter,
  final disposition; each entry also carries the public's Request to Speak positions with people's names, dropped on
  arrival and never saved); /api/Bill/?billNumber=HB2001&sessionId=<id>&legislativeBody=H&verbose=true (every committee
  assignment and action with its tally, the floor actions' headers, the transmittals); /api/BillSponsor/?id=<BillId>;
  /api/BillStatusFloorAction/?billStatusId=<BillId>&billStatusActionId=<id>&includeVotes=true (a roll call, each member's
  vote with party). Not read: anything else there (documents, agendas, the positions), outside the terms.
  A bill is read again only when its list entry changes (`sig()`: every field of the entry); the list itself at most every
  4 hours (a finished session weekly). Order: laws and vetoes, then bills that passed a house or failed on the floor, then
  the rest, newest activity first. Concurrent resolutions that aren't constitutional amendments (azleg.py's
  resolutions.json) aren't read. Requests: 2 a bill (status, sponsors) plus one per third-reading or final roll call
  (Committee of the Whole, concurrence and other motions have none): about 10,700 for 2025-26, about 30 hours at the
  10-second pace, so the first copy takes many runs; then a run is the list and the few changed bills.
  `states/az/azleg_source.py` turns the saved records into the Open States shape convert.py reads, with the converter's
  wording decided per action ("_text"): each committee a bill was assigned to, by name, in order (the next referral dated
  when the committee before reported it), each committee's report with its tally ("DP (10-2)", Rules' "C&P"/"PFC"), the
  Committee of the Whole as its own line (never a passage: the Open States trap above can't happen), third readings and
  final votes as passages or failures with each member's vote, concurrence, transmittals, the governor's action with the
  chapter ("Signed by the Governor (Chapter 118)"). The NOW title (after a strike-everything amendment) is the title when
  there is one. convert.py uses this source for a session once its copy is whole (data/az/azleg_api/<year>/complete);
  AZ_SOURCE=openstates keeps Open States everywhere, AZ_SOURCE=azleg uses a partial copy (for testing).
  A committee's "W/D" (withdrawn) moves the bill on, to its next committee or the floor (convert.py treats "Withdrawn
  from ..." like a report for where the bill is, never as an approval). The Committee of the Whole's code is the line's
  description ("DPA"), so a floor amendment in the second house still means the first must agree again.
  **Compared (2026-11-24, local copies):** the Open States path is unchanged bill for bill (2024, 2025: every field the
  same as before). The apps.azleg.gov build of 49 sampled 2025 bills (14 laws, 8 vetoes, 3 passed both, 8 passed one,
  6 on the floor, 10 in committee) and 25 laws of 2026: every floor vote the same (tallies and the names of members who
  didn't vote yes); every law gets its chapter (Open States' have none) and every bill its committees (Open States' only
  when a committee reported it). Stage differences, all where the official record corrects Open States: SB 1734 and
  SB 1530 of 2025 (Open States has "PASSED" lines for a house that never voted on them; shown as passed both houses, they
  passed one), HB 2454 and HB 2930 (reported by Public Safety, held in Appropriations: in committee, not on the floor).
  The Committee of the Whole trap can't recur here. `python3 test/data_check.py az` (AZ_SOURCE=azleg): 0 problems.
  Request cost measured: the 49 bills took 170 requests (3.5 a bill), the 25 laws about 5 each.
  **To switch** (the owner decides): in .github/states.json's Arizona entry, run `python3 states/az/fetch_azleg.py` after
  azleg.py (it needs data/az/azleg/resolutions.json) with enough minutes (it stops 5 minutes before FETCH_MINUTES; e.g.
  100), `|| true` so a failure never holds Arizona back. data/az is already the job's cache. Each session switches by
  itself when its copy is whole; Open States keeps running until then and for 2023-24. No secret is needed.
- **Chapter numbers for the Open States sessions (2026-11-30):** Open States' records have none. apps.azleg.gov's bill
  list (/api/Bill/?sessionId=<id>, the session's list the webmaster's terms cover) carries each law's ChapterNumber, so
  `chapter_lists()` in fetch_azleg.py reads the list of each session before FIRST (2023 and 2024), once a month (a failure
  a day later), and keeps only the numbers in data/az/azleg_api/<year>/chapters.json; no bill is read. convert.py's
  `chapters()` gives a law its chapter from there (or from a 2025-26 list.json while that copy is still filling) when its
  record names none. 2024: 257 chapters, all 257 laws, none on a bill that isn't a law, no number twice (read locally
  2026-11-30: 6 requests). 2023's list answered HTTP 500 three times that day (2023 isn't shown yet); the GitHub run tries
  again daily. data_check's CHAPTER_GAPS no longer excuses Arizona.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`; redone 2026-12-01 from the
  Legislature's own record):** apps.azleg.gov's floor actions (azleg_source.py) are the model. The second house amends a
  bill in its Committee of the Whole ("COW" or "ADDCOW", an additional one, code "DPA"; in 2025-26 every bill whose first
  house then had to concur had one, and a committee's DPA never came without it) and passes it on third reading
  ("THIRD"); the first house votes to concur ("CONCUR", no roll call) and then on final passage ("FINAL", the roll call),
  or refuses, and each house names conferees ("CONF", code "None": AssignedDate, and the report's ReportDate), after which
  each house's "FINAL" adopts the report and passes the bill (HB 2129 of 2025: conferees April 15, report April 17, final
  votes May 7). Steps that undo a passage: a motion to reconsider the third reading ("RECON_3RD", passed: HB 2192 of 2026,
  "Held in Senate") or the final vote ("RECON_FNL": SB 1170 of 2026, "Held awaiting Senate Final Reading on
  Reconsideration"), and a house asking for a passed bill back ("MOTIONRETURN", the other house granting it with a
  "MISC" motion) unless it sends the bill again later (SB 1530 of 2025 and SB 1175 of 2026 "Held in House"; HB 2448 of
  2025 sent again). History lines: "Senate conferees appointed", "Conference committee reported", "House reconsidered the
  third reading", "Returned to the House at its request" / "The Senate asked the House to return the bill", "Committee of
  the Whole: do pass amended" for ADDCOW too. `differ` is the second house when it passed the bill amended and the first
  hasn't passed it since (or its final vote failed, or was reconsidered); `conf` when conferees were named and both
  houses haven't passed it since; a conference bill is "passed both houses" only once each house has (the CLAUDE.md
  trap). Each bill's FinalDisposition (on its record and the session's list) says the same in words ("Held awaiting
  Concurrence or Conference", "Held awaiting House action on Senate amendments", "Failed in Senate on Final Reading",
  "Held in House"): convert.py's `settle_differ()` compares the two for 2025-26 (data_check's LOOK lists any bill they
  disagree on: none on 2026-12-01). Counts (2026-12-01, GitHub's copy): 2025 20 marked (0 in conference; before: 19,
  missing SB 1156 and SB 1157, amended in an "ADDCOW", and wrongly SB 1530), 2026 19 (before 21: HB 2192, HB 2415, SB 1016
  undone, SB 1170 added). Stages corrected by the same steps: SB 1175 of 2026 (stage 3 to 2: the House took it back),
  and bills whose passage a return or reconsideration undid, then substituted (SB 1734 of 2025; HB 2112, HB 2444, HB 4027,
  SB 1278, SB 1333, SB 1368 of 2026: stage 2 to 1). All 7 conference bills of 2025-26 reached the governor (4 signed, 3
  vetoed), so none is marked; two of them lack one house's final vote in the record (HB 2581 and SB 1274 of 2025, signed).
  2023-24 (Open States) has no concurrence, reconsideration or conference lines, and its "PASSED" lines without a tally are
  motions filed under either house (HB 2006 of 2024's three "PASSED SENATE": the Senate asked for the bill back,
  reconsidered, and never voted again). So `settle_differ()` takes the session's final dispositions, read from
  apps.azleg.gov's bill list with the chapters (fetch_azleg.py's chapter_lists(), monthly, two requests), for each bill
  both houses' records show passed: "awaiting concurrence" kinds mark it the second house's version, "per Conference
  Report" in conference, and "Held in <second house>", "Failed in <second house> on Third Reading", "Held awaiting Third
  Reading", "Substituted" leave only the first house's passage. 2023: 9 marked before, 6 after (1 in conference: SB 1518,
  the Senate adopted the report, the House failed it and reconsidered); 2024: 25 before, 17 after. Wrong before: HB 2591,
  SB 1309, SB 1503 of 2023 and HB 2006, SB 1050, SB 1052, SB 1180, SB 1243, SB 1447, SB 1459, SB 1665 of 2024 (passed one
  house: the second's passage was reconsidered or taken back); and 11 bills shown as passed both houses, never sent
  (SB 1047, SB 1139, SB 1145, SB 1334 of 2023; HB 2030, HB 2273, HB 2509, SB 1026, SB 1047, SB 1290, SB 1731 of 2024),
  now passed one. Checked against apps.azleg.gov's own records of seven bills (2026-12-01, seven requests at the terms'
  pace, kept only in a scratch file): SB 1047, HB 2006, SB 1050, HB 2030, HB 2023 of 2024, SB 1518, HB 2591 of 2023: all as
  settled. The amendments (HCR, SCR) are never marked, as before; SCR 1023 of 2024 "Failed in Senate on Final Reading".

- **Older years left at the governor's desk, settled (2026-11-30):** 2018-22's 4 laws from apps.azleg.gov (four requests, by hand). states/az/light.py's settle(), kept in states/az/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Older years' topics (2026-12-01):** a third of the light records had none (Open States' and LegiScan's files name no
  committees). For 2015-16, LegiScan's histories name each committee by code ("Assigned to House WM Committee"):
  states/az/light.py's `history_topics()` gives a bill with no topic its first committee's after Rules, for twelve codes
  read on samples (`HISTORY_TOPICS`: Judiciary, Military Affairs and Public Safety, Public Safety, Military and Technology,
  Education, Health, Transportation (both), Elections, Banking and Financial Services, Insurance, Financial Institutions,
  Commerce, Energy, Environment and Natural Resources); 395 -> 217 and 420 -> 240 with none; 28 of 30 read right. Senate
  Government, House Government and Higher Education, the money committees and the rest take any subject and are left out.
  2017-22 the same way from LegiScan's datasets for those years (downloaded 2026-12-01 for this alone, 7 queries, the
  owner's approval; the records stay Open States'), with each Legislature's codes read again: 53rd 358 -> 237 and
  378 -> 251 (28 of 30 right), 54th 400 -> 361 and 511 -> 471 (29 of 30), 55th 535 -> 478 and 508 -> 464 (27 of 30).
  Judiciary took election bills after 2016 and is left out then (states/LIGHT.md, "Topics for bills the files leave
  without one").
- **The Legislature's web service, www.azleg.gov/xml/legservice.asmx (found 2026-12-01, from the webmaster):** 70 operations:
  agendas (AgendaBySessionIDFromDate ...), bill documents (DocumentsByBillNum, DocumentsFromDate: staff summaries, fact
  sheets, texts), BillsUpdated, floor and committee votes, calendars, members, committees, Request to Speak. robots.txt
  says "Disallow: /xml/" for all programs, so it wasn't used or found before; the webmaster offered credentials on
  2026-12-01 (the owner's reply asks about pace, terms, and fetching the listed document files faster). One request was
  made to list its operations after that offer. Nothing more until credentials and an answer arrive; then agendas,
  summaries and bill texts move to it from the 120-second crawl (states/az/azleg.py, summaries_step()).

- **Identical House and Senate bills as one record (2026-12-02):** Arizona's members often file the same bill in both
  houses, and the Legislature's own record names a pair when one house passes the other's in place of its own: a house
  may substitute the other house's identical bill for its own on third reading. apps.azleg.gov's bill list carries both
  numbers on both bills (`SubstBill`, `SubstBill2`), and the one that stops says "Substituted House Bill on Third Reading".
  `twins()` in convert.py joins those pairs with states/twins.py's `pair_up()` (both ways, one partner each, then
  `choose()`: never two that reached the governor with different results). No text is compared: www.azleg.gov's texts
  are at its 120-second crawl delay, spent on agendas and summaries, and a substitution is itself the Legislature saying
  the two are the same bill at that point. 2025-26 read it from the session's list.json; 2023-24 (Open States' copies)
  from `subst`, which fetch_azleg.py's `chapter_lists()` now keeps beside the chapters and dispositions (a copy without it
  is read again once: two list requests, made here on 2026-12-02). A substitution whose two titles share almost nothing
  (twins.py's `alike()` under 0.4) is left apart: HB 2826 of 2023 (health boards' continuation, signed) was substituted
  for SB 1075 (the optometry board's alone) after a committee amended SB 1075 to match; as filed they weren't the same
  proposal. Mirror budget bills join only where the record shows one substituted for the other (the feed bills of
  2023, 2024 and 2026: SB 1720-1735 / HB 2810-2825 of 2023, HB 4138-4169 / SB 1831-1862 of 2026).
  - Pairs (GitHub's copy, 2026-12-02): 2023 36, 2024 22, 2025 5, 2026 52 (115). Every one read: the same short title (the
    House's and Senate's drafting differs only in a period or word order, "Mandatory rounding method; cash transactions"),
    same subject; the one that went on is the lead (stage 5 or 6), the other stopped when substituted (stage 0-2). E.g. HB
    2677 / SB 1734 of 2024 (repeal of the 1864 abortion ban, signed), SB 1171 / HB 2383 of 2023 (conformity with the
    internal revenue code), HCR 2018 / SCR 1002 of 2024 (a constitutional amendment). None both became law or both vetoed.

- **Committee votes by member (2026-12-02):** every Arizona committee action that reports or holds a bill is a roll call.
  The bill's status record (already read) carries each committee action's tally; one more request per bill,
  apps.azleg.gov/api/BillStatusStandingAction/?billStatusId=<BillId>&includeVotes=true (within the webmaster's terms:
  votes, 10 seconds apart), gives each member's vote (LegislatorId, FullName, "Y", "N", "NV", "AB", "E", "V" a vacant
  seat), every committee the bill went to in one answer (`committeeId` isn't needed). fetch_azleg.py's
  `committee_votes()` asks only for bills with a committee tally (2025: 932 of 1,790; 2026: 1,079 of 2,106), saved as the
  record's "committee"; bills read before 2026-12-02 get theirs after each run's changed bills (`backfill`, the newest
  session first, laws and vetoes first): about 2,000 requests, some 6 hours at the terms' pace, over several runs.
  azleg_source.py's `_committee_votes()` makes each tallied committee action a vote on the bill ("DP", "DPA", "DPA/SE",
  Rules' "C&P"/"PFC", "... ON RECON"; a tallied "W/D" isn't one), with its result from the action, not the count ("P" a
  recommendation, "F" "FAILED": 56 in 2025-26), and the members' names when the roll call was read and its yeas and nays
  match the tally (else the tally alone, as before 2026-12-02, when the tallies were in the record but unread). Names are
  tied to seats by convert.py's `voter()`. No committee vote is on an amendment: the endpoint gives one row per referral,
  the committee's action on the bill. Committee members for "Their numbers" and the bill panel come from each committee's
  latest roll call of the session (contacts.py's `rolls()`: every member is listed, voting or not); azleg.gov's committee
  pages list meetings only, so there are still no chairs. Tested 2026-12-02 on five 2026 bills (five requests): HB 2090
  (Ways & Means 8-1, Neal Carter no; Rules 7-0, Christopher Mathis absent; Senate Finance 6-0, Jake Hoffman not voting),
  HB 2024 (Natural Resources 6-4, the four Democrats no), SB 1001, SB 1002, HB 2030: each matches the roll call. 2023-24
  stay Open States' (their records have no committee votes): next paragraph. `python3 test/data_check.py az`: 0 FAIL.
- **Committee votes by member for 2023-24 (2026-12-02):** apps.azleg.gov keeps the earlier sessions' committee roll calls
  too (SessionId 127 = 2023, 128 = 2024), so the Open States records get them from there, merged by bill number. No
  status record is read: the BillId comes from the session's bill list, which `chapter_lists()` already reads monthly
  (now keeping "ids"; a copy without them read again once), and one request a bill,
  BillStatusStandingAction/?billStatusId=<BillId>&includeVotes=true, gives every committee action with its code, tally,
  day and each member's vote; each row is both the action and its roll call. Asked only for bills the site shows whose
  Open States record has more than readings, prefiling and consent-calendar lines (`heard()`: in 2025's copies every one
  of the 932 bills with a committee tally on apps.azleg.gov passes that test, and 19 without one): 2023 about 780, 2024
  about 900, some 1,650 requests, 4.6 hours at the terms' 10 seconds. fetch_azleg.py's `older_committee_votes()` runs last
  in its run (after 2025-26's changed bills and their committee backfill), 2024 first, laws and vetoes first, at most 300
  bills a run (AZ_OLD_COMMITTEE) and within the run's minutes; each answer kept in azleg_api/<year>/committee/<HB2001>.json
  and never asked again (a failure a week later), so it resumes where it stopped: about six of the az job's runs once
  2025-26's backfill is done. azleg_source.py's `older_cvotes()` turns the rows into votes with the same rules as 2025-26
  (`_cvote()`: only a recommendation or "FAILED", never a "W/D"; names only when they add up to the tally) and
  convert.py's `records()` puts them on each Open States record as "_cvotes"; names are tied to members by convert.py's
  `voter()`, as the floor votes are (the 2023-24 roster by name, a seat only for members who hold one now). Open States'
  2023-24 records carry no committee votes (their "do pass" votes are the Committee of the Whole's, without counts), so
  nothing is counted twice. Rules' "C&P" votes have no line in Open States' history (Open States leaves them out); the
  standing committees' votes fall on the day of Open States' "DP"/"DPA" line in every bill checked. Tested 2026-12-02
  from this computer with 14 requests (both bill lists, one answering 500 once; eight 2024 laws; two status records and
  SB 1001 of 2023 to check): 25 votes from the eight laws; 10 checked by hand against the status records' tallies and
  Open States' history (HB 2003: House Natural Resources DPA 6-3, De Los Santos, Travers, Villegas no; Rules C&P 8-0,
  Kolodin absent; Senate Natural Resources DP 4-3, Fernandez, Mendez, Sundareshan no; HB 2376: Land, Agriculture & Rural
  Affairs DP 5-4, Rules C&P 5-3, Senate Natural Resources DP 3-2, Senate Rules PFC 4-3; HB 2034's House Military Affairs
  DP 14-0 and HB 2168's House Government DPA/SE 7-0 and Senate Government DPA 4-2), all matching; SB 1001 of 2023 as the
  survey recorded it (Senate Education DPA 4-3, Rules PFC 4-3, House Appropriations DP 9-6, Rules C&P 5-3; House
  Education's W/D not a vote).
- **Empty seats and lost votes in Open States' roll calls (2026-12-11, the live checks):** a vacant seat is listed under
  its last member's name as "other", outside the counts (HB 2096 of 2024, February 13: 29-28, NV 1, and Sun's and Shah's
  empty seats; apps.azleg.gov's roll call agrees: NV 1, Vacant 2, each "V"). convert.py's `empty_seats()` marks the names
  beyond the counts code "vacant" ("29-28 (1 not voting, 2 seats empty)") when exactly that many of the non-voters weren't
  seated that day by people.json; else none (6 roll calls of January 2024, when Open States' dates for Shah, Salman, Sun and
  Longdon can't tell which seat was empty: a LOOK). apps.azleg.gov's "V" is option "vacant" (azleg_source.py). Open States
  also marks lost votes "pass" with the motion "failed to pass" (38 in 2024: HCR 2038's 15-14 in the Senate, 16 needed;
  SB 1410's 39-18, short of two-thirds): `lost()` takes the motion's word. A "PASSED" without a roll call after a failed
  vote that day is the motion to reconsider (apps.azleg.gov's "RECON_3RD"/"RECON_FNL" on HB 2044, HB 2713, HB 2096,
  HCR 2038, HB 2686, SB 1290, SB 1216 of 2024), worded as the official records' are; one before a failed final vote is
  the concurrence ("CONCUR PASSED" on HB 2022, HB 2060, SCR 1023, SB 1677 of 2024). Checked against apps.azleg.gov's bill
  status for those eleven bills (one request each, 10 seconds apart).

## Amendments shown as going to the voters (2026-12-02 audit)

- HCR 2040 (Proposition 143) and HCR 2048 (Proposition 145) of 2026 were removed from the ballot by court orders (July 24,
  2026; August 18, 2026, the Supreme Court affirming): ballot_results.json's "removed" entries (HCR 2048's source is news
  until the order is found).
- SCR 1040 of 2024 showed its first short title, "permanent school fund; distribution; uses": Open States' 2023-24 records
  keep it after a strike-everything amendment (apps.azleg.gov's NOWTitle, used from 2025, follows the rewrite). Not a
  refresh bug: Open States' record was last updated in June 2024 with the same title. profile.py's `TITLE_FIX` gives it
  Proposition 138's "tipped workers; wages"; the other 2023-24 amendments that reached the voters have matching titles.

- **Laws sent to the voters (2026-12-10):** Arizona's Legislature sends statutes, not only amendments, to the voters by
  concurrent resolution. They're kept as Colorado's referred bills are: the record's `ballot` (here from the day it's
  filed, so the picture ends at "Voters"), stage 3 at most, never the governor, not counted as laws, no `const` tag.
  - *Which resolutions:* azleg.py's official titles (resolutions.json): "enacting and ordering the submission to the
    people of a measure" is kind "measure"; everything else that isn't an amendment is "other" and stays out. 113 in
    2023-26 (18, 35, 25, 35), and SCR 1021 of 2024. Checked 2026-12-10: every "measure" and "other" title read by hand
    (none wrong); 2023-24's against Open States' own copy of each text ("Under the power of the referendum ... is enacted to
    become valid as a law"): all agree but SCR 1021, filed as an amendment and rewritten on the Senate floor, no DPA/SE
    (profile.py's `RESOLUTION_FIX`). So a title is now read again once the resolution's own house passes it (azleg.py's
    `RELOOK`, 4 a run).
  - *Results:* Propositions 311-315 of 2024 (the Legislative Council's memo, from the state canvass) and 316-320 of 2026
    (the Secretary of State's results site, marked official), in ballot_results.json. azsos.gov itself answers programs
    with a Cloudflare challenge (2026-12-10): not read. Each 2026 proposition's bill is matched by the ballot's own "relating
    to ..." words, the same as the resolution's title; none needs `"referred": true` (the converter marks them).
  - 2025-26's come from apps.azleg.gov like the other bills (fetch_azleg.py's `wanted()`): 60 more to read, about 35
    minutes once. Older years' light records don't have them (nor amendments: their files have no official titles).

- **Hearing video (2026-12-03; notes/hearing-video-survey.md):** www.azleg.gov/archivedmeetings/ (robots.txt allows it)
  lists recordings newest first, 50 to a view: "02/17/2026 - House Education", its agenda and the Legislature's own
  player (/videoplayer/?eventID=2026021012; the download is Invintus's). Older ones only through the page's POSTed date
  and page form (not used). `videos()` in azleg.py, after agendas(), reads the default view once a day (one request at
  the 120-second crawl delay), keeping every row in data/az/azleg/videos.json, and keeps each past meeting whose agenda
  listed a bill (agendas.json is yesterday on, and the agenda texts are dropped after 60 days) in data/az/<year>/met.json.
  convert.py's `videos()` links a bill to its committee's recording that day when the archive has exactly one (names
  compared with "&" as "and"). From 2026-12-03 on only: nothing for 2025-26's meetings. Floor sessions ("Senate Floor
  Session") are in the archive too but not linked (no list here of what a floor day took up). Check after the first
  session days of January 2027 that 50 rows cover a day (the log says when all 50 were new).

## The Legislature's web service (credentials from the webmaster, 2026-12-05)

- **What it is.** www.azleg.gov/xml/legservice.asmx ("LegService", ASP.NET SOAP 1.1/1.2, namespace
  http://azleg.gov/webservices/; the page lists 70 operations, the description is ?WSDL). robots.txt disallows /xml/
  for every program: the webmaster's offer (2026-12-01, in answer to the request for agendas, staff summaries and texts
  at 10 s; notes/data-requests.md) is the permission. Credentials: ~/.azleg_service (line 1 user, line 2 password, mode
  600), GitHub secrets AZLEG_USER / AZLEG_PASSWORD (set 2026-12-05; download.yml's Download step passes them to every
  state's job as environment variables, and only states/az/legservice.py reads them); read in code only, never printed
  or saved.
  The earlier paragraph ("found 2026-12-01") has the owner's questions about pace and the document files: record the
  webmaster's answer here when it comes; until then 10 s a request for the service and 120 s for /legtext/ and /agendas/.
- **Authentication:** a SOAP header, `<SOAPLegServiceHeader xmlns="http://azleg.gov/webservices/"><UserName>…
  </UserName><Password>…</Password></SOAPLegServiceHeader>`, on a POST with `SOAPAction: "http://azleg.gov/webservices/<Op>"`.
  On 2026-12-05 every operation tried (Sessions, BillInfo, MembersBySessionID) answered byte for byte the same without
  it: send it anyway, as given. No answer echoed the credentials. Every answer is XML inside the SOAP body
  (`<OpResult>`, attribute-heavy, titles in CDATA); errors not yet seen. The service states no rate limit; keep the
  webmaster's 10 seconds a request (answers took 0.4 s, the session-wide ones 15-30 s).
- **Session ids are apps.azleg.gov's** (Sessions: 127 = 2023, 128 = 2024, 129 = 2025, 130 = 2026, 131 = 2027, which
  starts 2027-01-11 and already lists 35 prefiled measures on 2026-12-05: HB 2001-2013, SB 1001-1016, HR, SR, SCR, SCM).
  Committee ids are www.azleg.gov's (2139 House Appropriations, as in data/az/azleg/committee_2139.html); floor
  "committees" have their own (House 17 COW, 26 THIRD, 18 FINAL...; Senate 63 THIRD...: CommitteeByLegislature).
- **Operations, by what they give (tried 2026-12-05 for 2026 and HB 2090 / HB 2001, 26 requests 10 s apart; raw answers
  were kept in the session's scratchpad, not the repo):**
  - *Bills:* BillsBySessionID (one call, 470 KB for 2026's 2,199 measures: number, initial and current title only);
    BillsUpdated(SessionID, UpdatedDate) (same fields plus LastUpdated: the change list; 68 bills of 2026 were touched
    2026-10-21, an office edit, none since 2026-11-01); BillInfo(SessionID, BillNum) (short title, introduced date,
    each house's first and second readings, consent-calendar and caucus dates, Governor_Action ("S") and its date,
    Chapter_Number, Now_Part_Of ("See HBs 2221, ..."), sponsors with Member_ID and type P/C, every document with its
    address, and TRANSMIT_TO (each house and the governor, with dates); no actions, no final disposition seen);
    SponsoredBills(member); GetKeywordsBySessionId (900 KB of keyword phrases) and GetKeywordByPhrase (bills per
    keyword); SectionsAffectedBySessionId(+BillNumber) (A.R.S. sections each version amends, "may not be 100% accurate
    until after session").
  - *Committee actions and votes:* StandingBySessionID (one call, 3.6 MB, 6,343 rows for 2026: every referral of every
    bill, committee id/name/short name, assigned date, action ("DP", "None"...), tally (ayes, nays, excused, not voting,
    present, absent, vacant), report date); also by bill, by committee, from a date. StandingVoteForBillNum /
    ...ForCommID / ...FromDate / ...FromDateToDate: each committee roll call with every member's vote (MemID, name,
    Y/N/NV/AB/E). HB 2090's match the 2026-12-02 check above (Ways & Means 8-1, Neal Carter no; Rules, Mathis AB).
  - *Floor actions and votes:* FloorVotesFromDate(SessionID, 2026-01-01) gives the whole session's floor roll calls in
    one call (5.9 MB, 29 s: 1,720 roll calls on 937 bills: 1,493 THIRD, 168 FINAL, 41 MOTION (COW motions to amend),
    9 MISC, 5 RECON_3RD, 4 COW); also by bill, by committee, between dates. FloorActionsByBill adds the unrecorded
    actions (COW "DP" with no roll call), in order. Members' parties aren't on the votes (MembersBySessionID has them).
  - *Agendas:* AgendaBySessionIDFromDate(SessionID, date) (one call: every meeting from that date with its id, day,
    Time as written ("CANCELLED" when cancelled; "6:30 P.M. or upon recess of Floor*"), room, committee id and name,
    house (H/S/B for joint), Revised flag, the agenda's HTML (/agendas/0610012139130.docx.htm), each bill with its
    order and a strike-everything subject ("HCR2048", "military families"), executive nominees, other items);
    also by committee, by id; InterimAgenda* for interim committees. The 2027 session has none yet.
  - *Floor calendars:* CalendarsFromDate / BySessionID / ByBody / ByCommittee: each calendar (COW, third reading,
    caucus, consent) with its bills, number, time and HTML address. Nothing on the site uses floor calendars yet.
  - *Documents:* DocumentsByBillNum, DocumentsFromDate(SessionID, date), DocumentsByDocType (A adopted amendment,
    B bill version, F fiscal note, P proposed amendment, S staff summary or fact sheet): every document's description
    ("HOUSE SUMMARY: 02/04/2026 Caucus & COW", "SENATE FACT SHEET: 03/05/2026 FIN", "Chaptered Version") and full
    address under /legtext/, as a log (Transaction_Type A added, D deleted; re-posted files appear as D then A).
    The documents themselves stay on www.azleg.gov (robots.txt's 120 seconds; the credentials don't cover them).
  - *Members and committees:* MembersBySessionID (one call, 27 KB: member id, name, house, district, party, Status A/I
    with the Vacant date (Chaplik 2026-03-02, Marshall 2026-04-17), email, phone, room, majority/minority leader and
    whip flags); MemberByID; MemberCommittees; CommitteeMembers(SessionID, CommitteeID) (members in order with
    Member_Position "Chairman" / "Vice-Chairman" / "Member" and an Inactive_Date for those who left the committee);
    CommitteeBy* (committee lists by legislature, house, type S/F); CommitteeActions (the action codes).
  - *Not for this site:* RequestToSpeak* and ForAgainstNeutral* (the public's positions, with people's names: never read,
    as with apps.azleg.gov's list), ExeNom* (executive nominations), Videos*, ARS.
- **Traps seen:** the vote and document answers are transaction logs, not records: a roll call can appear several times
  (HB 2090's Ways & Means vote three times, ids 226041, 226170, 226924, Type "U", same votes), and "A"/"U"/"D" rows
  must be reduced to the latest row per (bill, committee, referral) with deletions dropped. "FromDate" filters on when
  a row was written, not the action's day (StandingVoteFromDate from 2026-06-01 returned 1,225 rows of votes taken
  January to June, rewritten in June). Joint meetings are Post_Body "B". BillInfo carries no final disposition.
- **Against what Arizona has now:** apps.azleg.gov (fetch_azleg.py) already gives sponsors, actions, floor and committee
  votes by member at about 3.5 requests a bill (some 10,700 for 2025-26) plus each committee roll call by bill. The
  service gives the same official data (the same ids and codes) in bulk: a whole session's committee actions, committee
  roll calls, floor roll calls and members in four or five requests, then a changed-bill list a run. New to the site:
  committee chairs and vice-chairs (azleg.gov's committee pages have none), members' emails/phones/rooms/leader roles in
  one request (azleg.py's roster pages at 120 s), agendas as data (the /standing-committee page and about seven PDFs a run
  at 120 s, pdftotext), the documents index for staff summaries and fact sheets (now from Open States' "documents"),
  floor calendars, COW amendment roll calls, keywords and statute sections, and 2027's prefiled bills (Open States had
  none on 2026-11-22).
- **Plan for switching (steps 1-4 done 2026-12-05, next paragraph; the owner decides each later step):**
  1. The owner sets the GitHub secrets AZLEG_USER and AZLEG_PASSWORD; the az job passes them as environment variables
     to one shared client (a `legservice.py` beside azleg.py: the header, 10 s between requests, the User-Agent naming
     statebilltracker.org, a 401/403/429 or SOAP fault stops the step, never printing the request).
  2. Agendas first (largest gain): `agendas()` asks AgendaBySessionIDFromDate(session, yesterday) once a run instead of
     /standing-committee and the PDFs, dropping "CANCELLED" meetings and keeping the same agendas.json; the 14 minutes
     of 120-second reads go to staff summaries and texts. Keep the PDF reader as the fallback when the service fails.
     Check on the first January 2027 hearings that every meeting on /standing-committee is in the service's answer.
  3. Members and chairs: MembersBySessionID for contacts.py, CommitteeMembers per standing committee (about 40
     requests, weekly) for chairs, vice-chairs and members.
  4. Documents index: DocumentsFromDate(session, last run) for summary_docs.json for 2025 on, instead of Open States'
     "documents"; the summaries and texts are still read from /legtext/ at 120 s. (Done 2026-12-05, below.)
  5. Bills and votes: fetch_azleg.py from the service: BillsUpdated for what changed, StandingBySessionID,
     StandingVoteFromDate and FloorVotesFromDate from the last run (reduced as above), BillInfo and FloorActionsByBill
     per changed bill (2 requests a bill instead of about 3.5 and one per roll call); apps.azleg.gov's bill list stays for
     final dispositions and substitutions. Build both, compare bill for bill (test/same.sh, data_check az) before
     switching, and add a data_check test for repeated or deleted log rows. 2027 from the service from its first bill.
     (Built 2026-12-05 beside apps.azleg.gov's copy, not switched: "Bills and votes from the service", below.)
  6. If the webmaster hasn't answered the pace question, tell them which calls a run makes (about ten bulk calls and the changed bills, 10 s apart) when thanking
     them, and ask whether bulk calls (up to 30 s and 6 MB) are welcome during session hours.
- **In use (2026-12-05): the client, agendas, members and committee chairs, the documents index.**
  - *The client,* states/az/legservice.py: `call(op, **params)` sends the SOAPLegServiceHeader (AZLEG_USER /
    AZLEG_PASSWORD from the environment, else ~/.azleg_service), 10 s after the last request, User-Agent
    "statebilltracker.org (a free, nonpartisan bill tracker)", gzip; returns the element inside `<OpResult>`. A 401, 403,
    429 or SOAP fault raises `Stop` and leaves the service alone for the rest of the run; any other failure raises
    `Stop` for that call. Credentials are blanked from anything printed. Parameter names are the WSDL's, and a wrong one
    is ignored, not refused: `Date=` for AgendaBySessionIDFromDate (its parameter is `StartDate`) returned the whole
    session's 388 meetings. CommitteeMembers refuses committee 0 (House Appropriations: "Invalid Committee ID value",
    a SOAP fault) and answers empty for its www.azleg.gov id 2139: House Appropriations is left out of the service's
    committees (its members still come from its roll calls, without a chair; ask the webmaster when next writing).
  - *Agendas* (azleg.py's `agendas()` -> `service_agendas()`): AgendaBySessionIDFromDate(session, yesterday) once a run
    (the next year's session too when three weeks ahead crosses New Year), kept whole in
    data/az/azleg/agendas_service.json (each meeting's id, day, time as written, cancelled, room, committee id and
    name, H/S/B, Revised, the agenda's HTML link, bills in order with any strike-everything subject) and written as
    before to data/az/<year>/agendas.json, now with the room ({"room": "House Hearing Room 1"}: "HHR"/"SHR" spelled
    out, for the calendar files). Left out: "CANCELLED" (6 in 2026) and "NOT MEETING" (91 in 2026, none with bills)
    meetings. A committee renamed during the session ("Federalism-Archived and Renamed Federalism and Family Law as of
    03/10/2026") takes its name before the note. A joint meeting ("B": 4 in 2026, e.g. Senate Finance with House Ways &
    Means on 2026-01-14, posted by Ways & Means) is named for the posting committee's house (`houses`, each committee
    id's house from the H/S agendas, kept), else "Joint". The PDF reader (`pdf_agendas()`) runs only when the service
    fails. Once a day `listing_check()` reads /standing-committee (one request at the 120-second delay) and prints a
    LOOK line for any meeting from yesterday on that the list shows and the service lacks or shows otherwise, so the
    first January 2027 hearings get checked without anyone remembering to. test/data_check.py az fails when
    agendas.json lacks a bill of a meeting still ahead in the kept answer, or keeps one from a cancelled meeting.
  - *Compared 2026-12-05 against the PDF reader's inputs for the 2026 session:* /standing-committee lists 388 meetings
    from 2026-01-12 to 06-12, the service's whole-session answer 388, the same agenda files; day, committee id, time,
    Cancelled and Revised agree on all but one (a doubled space in a time). Bills, four agendas read both ways (4 PDF
    requests at 120 s): House Government 01-21 the same 7 bills; the joint Appropriations 01-20 the same; Senate
    Judiciary and Elections 01-14 the PDF reader found none of the service's 13 and the joint Ways & Means 01-14 none of
    its 2 (HB 2153, SB 1106): those agendas mark bills with an asterisk ("* SB1003"), which `agenda_bills()`' pattern
    misses, and it called the joint meeting "Senate Ways & Means" from the PDF's first heading. As of 2026-03-02 the
    service gives 757 bills on 118 meetings ahead.
  - *Members and committees* (azleg.py's `service_members()`, weekly): MembersBySessionID (one request) into
    data/az/azleg/members_service.json; CommitteeByLegislature, then CommitteeMembers for each standing committee not
    marked archived (32 for the 57th Legislature, about six minutes) into committees_service.json; an answer with
    fewer than 80 members or 20 committees keeps the last copy (a new session before it's entered). contacts.py's
    `official()` takes the service's email (ASCII only: Elda Luna-Nájera's is written "ELuna-Nájera@azleg.gov" there,
    so Open States' "eluna-najera@azleg.gov" stays), phone, room and party over Open States' and the roster pages'
    where it has one, and the leader and whip flags as `position` (the Speaker and President stay LEADERS); and
    `committees()` gives each committee its members today (no Inactive_Date, or one ahead), chair and `viceChair`,
    named as in the contacts (by name, else the one member of that house with the same last name: "David C.
    Farnsworth" is Dave Farnsworth). Committees the service lacks come from the roll calls as before. A member the
    service shows vacant (Vacant date up to today) is printed, not dropped: an empty seat is the profile's VACANT, by
    hand. Compared 2026-12-05 (Open States' people file of that day, the roster pages of 2026-10-31): of 90 members,
    every phone and room the same, every email the same but the accented one, every party the same; new are 9 posts
    (Majority Leaders Carbone and Kavanagh, Minority Leaders De Los Santos and Sundareshan, Majority Whips
    Willoughby and Carroll, Minority Whips Travers, Crews and Gabaldón) and the chairs and vice-chairs (House Education
    Gress and Peña, House Ways & Means Olson and Kupper, Senate Appropriations Farnsworth and Kavanagh; only three
    committees read in the local test). The service shows Stephanie Stahl Hamilton's seat (House 21) vacant
    since 2026-11-28 while Open States still lists her: confirmed 2026-12-05 on azleg.gov's House member roster
    (/memberroster/?body=H, one request after robots.txt's 120 seconds: "Resigned on 11/28/26 with no reason given"),
    so the profile's VACANT has "H:21b" from that day. She had lost the 2026 Democratic primary to Miranda Lopez, who takes the
    seat on 2027-01-11; no successor appointed by then (Pima County's Board of Supervisors would pick a Democrat from
    three the district's party names; none reported in the news on 2026-12-05). The
    service lists 93 members: the 90 seated and three who left during the 57th Legislature (Eva Burch 2025-03-14,
    Joseph Chaplik 2026-03-02, David Marshall 2026-04-17), each with a Vacant date. Names differ from Open States' for
    seven (Alexander/Alex Kolodin, Christopher/Chris Mathis, "Denise “Mitzi” Epstein", Timothy "Tim" Dunn...): matched
    by house, district and last name.
  - *Documents index* (summaries.py's `service_index()`, called from fetch.py before Open States, 2026-12-05): for 2025
    on (2023-24 stay from the bulk files), a session's whole list once with DocumentsByDocType(session, "S") (one request,
    about 1.5 MB, 4-14 s), then DocumentsFromDate(session, the day before the last row seen) each run for the current
    session (and next year's once it has bills), once a day for older ones: one request a session. The log (A added, U
    updated, D deleted; a re-posted file is D then A: 282 D and 130 U rows of 5,468 for 2026) is kept in the index
    ("service": the latest row per bill and address, by Item) and "bills" rebuilt from it, deleted documents left out.
    Same fields as before: [note, url], the note as the service writes it with a one-digit month or day padded
    ("SENATE FACT SHEET: 2/24/2026 HHS As Vetoed") and an undated one ("SENATE FACT SHEET: 1082 MABS As Passed House",
    3 in 2025) given the day it was posted; addresses written https:// (the service says http://) so saved summaries,
    compared by address, aren't read again. Resolutions other than HCR/SCR (memorials, simple resolutions) left out as
    before. When the service refuses or fails, Open States' "documents" (api_index()) fill the years it didn't do that
    run. data_check fails on an address twice in a bill or under two bills, a deleted or unlogged document, an undated
    note or an address off /legtext/.
    **Compared 2026-12-05 with Open States' index (GitHub's copy that day), bill for bill:** 2025: the same 1,017 bills
    with a document, 4,457 documents in both, none only in Open States', 8 only in the service's (3 undated notes Open
    States dropped, SB 1105's "2/20/2025", HB 2298's, SB 1164's and SB 1507's, and HB 2076's fact sheet dated 11/25/2025);
    one note reads differently (SCR 1003: Open States "As Passed ADD COW", the service "As Passed COW", same file).
    2026: the same 1,154 bills, 4,689 in both, 1 only in Open States' (HB 2082's "01/23/2026 Caucus & COW": not in the
    service's log at all, its later documents are), 5 only in the service's (the Senate's three "As Vetoed" fact sheets
    of HB 2442, 2448 and 2689, dated "2/24/2026", which Open States' notes didn't match, and two strike-everything
    summaries, HB 2257 and SB 1172, listed beside the bill's own summary of the same day). No duplicate addresses and no
    document whose latest row is a deletion. Effect: 3 more summaries to read (the "As Vetoed" fact sheets), no saved one
    read again; `pick()` changes also for SB 1082 and HB 2076 of 2025, both in the Summary of Legislation, so unused.
- **Bills and votes from the service (plan step 5; built 2026-12-05 beside apps.azleg.gov's copy, not switched).**
  `states/az/fetch_service.py` builds each bill of 2025 on into data/az/legservice/<year>/bills/<HB2001>.json in
  apps.azleg.gov's saved shape ("detail", "sponsors", "votes", "committee"), so azleg_source.py reads either; convert.py
  reads this copy only with AZ_BILLS=service (and, until a session's copy is whole, AZ_SOURCE=azleg). The az job runs it
  for 15 minutes a run (AZ_SERVICE_MINUTES), before fetch_azleg.py.
  - *Bulk calls, kept whole in log.json:* StandingBySessionID once a day (a record: one row per bill, committee and
    referral, with action, tally and dates; no house, so CommitteeByLegislature gives each committee id's house, weekly;
    House Appropriations is committee 0), StandingFromDate between; committee roll calls StandingVoteFromDateToDate a
    month at a time for the first copy (the whole session in one StandingVoteFromDate answered HTTP 504 twice), then
    StandingVoteFromDate; floor roll calls FloorVotesFromDate (the whole session in one request, 6 MB, 45 s), then from the
    day before the last read. MembersBySessionID weekly for sponsors' parties.
  - *Per bill:* BillInfo (sponsors, readings, consent calendar, transmittals, governor's action as "S"/"V" and chapter)
    and, for a bill a Rules committee reported or with a floor roll call, FloorActionsByBill (every floor action, the
    unrecorded Committee of the Whole, concurrence, reconsideration and motion-to-return lines too). Read when never read,
    or when BillsUpdated (from the day before the last read), apps.azleg.gov's list entry or a new log row shows the bill
    changed. A first copy is about 5,700 requests for 2025-26 (some 16 hours at 10 s, about 60 runs of 15 minutes).
    apps.azleg.gov's bill list stays for the final disposition, substitutions, BillId and PreFileDate (BillInfo's
    Introduced_Date isn't the prefiling day: HB 2008 of 2025, 2024-12-18 against 2025-01-07); until a bill's BillInfo is
    read its readings and governor's action come from that list (the record says "partial").
  - *The logs (the trap in docs/data-traps.md):* every vote answer and FloorActionsByBill repeat rows: 2026's 13,974
    committee roll-call rows are 2,705 roll calls (11,269 "U" repeats), 1,720 floor rows 1,673 (47); 2025's 12,175 are 2,544
    and 1,786 are 1,619. 2025's roll calls were still being rewritten in November 2025. HB 2949 of 2025's Senate third
    reading is in FloorActionsByBill six times. `reduce()` keeps the newest row of each bill, committee, referral and
    action time, none whose newest row is "D". Only third readings, final votes, reconsiderations and overrides are the
    bill's roll calls (as fetch_azleg.py's ROLL); the Committee of the Whole's recorded amendment motions ("MOTION",
    "COW", "MISC", "RECON_3RD": 22 in 2026, never read from apps.azleg.gov) are kept apart as "other_votes", never shown
    as passages. data_check (az) fails on a roll call from a replaced or deleted row, or two of the same minute and votes.
  - *Not in the service:* conference committees (apps.azleg.gov's "CONF" rows, the conferees' and the report's days: 6
    bills in 2025, 8 in 2026; FloorActionsByBill and StandingByBillNum leave them out, HB 2010 of 2026); they never
    change a stage, but the three history lines go. SponsoredBills answered empty (member 27, 2026). 2027's
    MembersBySessionID lists only the 60 representatives (no senators yet, 2026-12-05): a sponsor not on it takes the
    party of the same name in the 57th Legislature's list; new senators have none until the service lists them.
  - **Compared 2026-12-05 bill for bill with apps.azleg.gov's records (GitHub's copy that day), through azleg_source.py
    and convert.py's records (stage, chapter, different versions, actions, votes by member, committee votes, sponsors):**
    all bulk data for every bill, and the per-bill calls for a sample (158 bills of 2025, 164 of 2026: laws, vetoes,
    bills with reconsiderations, conference committees or returns, floor failures, committee-only, never heard; 644
    requests) and all 31 of 2027.
    - Floor roll calls: every one the same, tallies and each member's vote, in both years (2025 1,619, 2026 1,673),
      but SB 1763 of 2026, whose two roll calls apps.azleg.gov has without names (re-posted, D then A, while it was read);
      the service has them. Names are written a little differently ("Betty J. Villegas" / "Betty J Villegas", "Steve B.
      Montenegro" / "Steve Montenegro"): convert.py ties both to the same seats.
    - Committee votes: every one the same but the Senate committee renamed in 2026, which apps.azleg.gov calls
      "Federalism-Archived and Renamed Federalism and Family Law as of 03/10/2026" on every bill since 2025 (shown so
      on the site) and the service build "Federalism" (`clean_name()`, as the agendas): 10 bills in 2025, 10 in 2026.
    - Sample, whole records: 2026 163 of 164 the same (HB 2010: the conference committee's three lines missing); 2025 151
      of 158 (5 the Federalism name; SB 1111 and SB 1223, Senate bills that never reached the House, where apps.azleg.gov
      shows a House Rules referral the service doesn't have: SB 1111's stage there is "In House committee", the service
      "On the Senate floor", as its final disposition "Held awaiting Committee of Whole" says). Before FloorActionsByBill
      was reduced, bills with a third reading taken twice (HB 2052, HB 2325, HB 2724 of 2025) showed it repeated; now the
      same as apps.azleg.gov's.
    - Bills without BillInfo yet (1,632 of 2025, 1,942 of 2026): 98% the same already; the rest lack the unrecorded
      floor lines and transmittals only the per-bill calls give (2026: 16 at another stage, e.g. HB 2048 without the
      House's concurrence), which the first copy fills.
    - 2027: the same 31 bills as apps.azleg.gov's copy; 26 identical, 5 with a new senator's party missing (above).
    Recommendation (for the owner): switch 2025 on once the service's copy is whole (`complete`) and a second comparison
    shows no new kinds of difference; keep apps.azleg.gov's bill list (final dispositions, substitutions, BillId) and,
    while the service lacks them, read conference committees for the few bills whose FinalDisposition or documents
    mention one (one apps.azleg.gov request each), or ask the webmaster where the service keeps them.

## The money step (2026-12-05; states/az/money.py, profile.js `moneyLine` and `fundCal`)

- **Rules (azleg.gov, read 2026-12-05):** the governor submits the budget "not later than five days after the regular
  session of the legislature convenes" (A.R.S. 35-111; the session opens the second Monday of January, so by about January
  16-17); the fiscal year starts July 1; the general appropriation bill holds nothing but appropriations, every other
  appropriation is a separate one-subject bill (Ariz. Const. art. IV, pt. 2, sec. 20). The Speaker and the President assign
  a bill's committees at first reading; a bill that spends money is usually assigned to Appropriations behind its policy
  committee. No rule holds such bills for the budget (as Utah's or Wisconsin's do); the House rules of the 57th Legislature
  weren't read for an Appropriations referral rule (azhouse.gov's PDF). The budget (the general appropriations act, the
  budget reconciliation bills, capital outlay) is worked out by the leaders and the governor and passed in a few days:
  the act that became law passed both houses June 15, 2024 (HB 2897/SB 1735), June 27, 2025 (SB 1735, after the governor
  vetoed HB 2947 on June 25) and June 11, 2026 (SB 1847, after HB 4138's veto May 5). Days from the records (`budget()`).
- **Only apps.azleg.gov's records name the committees:** Open States' 2023-24 copies say "Referred to committee", and
  apps.azleg.gov's azleg_source.py dates each later referral only when the committee before reports the bill, so a bill
  still in its policy committee doesn't show that Appropriations is assigned behind it (the assignment is in the raw
  BillStatusAction rows; a Florida-style "It's also referred to Appropriations" line would need convert.py to keep them:
  not done, the raw copy is only in GitHub's cache). The measured rates use sessions whose records name the committees
  (`named()`: 2025 so far).
- **What the records show** (measured on the live site's 2024-26 records, 2026-12-05; budget bills left out): bills whose
  short title says they make an appropriation ("Appropriation; Woolford Road extension", "DPS; ballistic shield fund;
  appropriation"; `is_ap()`, not constitutional amendments): 2024-25, 285 bills, 5 laws ("almost none became law on their
  own"); 2025: of the 41 that got out of a first committee other than Appropriations, 40 went on to it. Bills sent to
  Appropriations, 2025: House 186, 10 laws (about 30 vetoed); Senate 149, 24 laws. A referral's house is the version's own
  until that house passes it.
- **The line (moneyAhead() through `STATE.moneyLine`; plain words, the owner's pattern of 2026-12-05, docs/features.md):**
  an appropriation bill: "This bill would spend state money, so it also needs a spot in the budget. Since 2024, 2% of
  bills like it became law." (the routing share and the rule in the tip); else a bill in an Appropriations Committee:
  "This bill would cost money, so it also goes to the House Appropriations Committee. In 2025, 5% of bills like it
  became law." The funding asks for either, except a bill in Appropriations whose title is about taxes, exemptions,
  credits or fees ("TPT; exemption; utilities; repeal": "It's in the House Appropriations Committee, which weighs what
  bills cost.", no asks).
- **The asks (`fundCal`):** the governor ("include it in the budget") until five days after the session opens; then your
  legislators ("help get it into the budget") and each house's Appropriations chair ("include it in the budget") until
  the general appropriations act passes, with the note "Arizona's budget is worked out by legislative leaders and the
  governor, and usually passes in a few days in June."; then fundStep()'s after-note. No separate House and Senate budget
  seasons. The web service names no House Appropriations chair (its CommitteeMembers refuses the committee), so the asks
  went to the Speaker: profile.py's `HAND_CHAIRS` now names David Livingston (the committee's agenda, "Representative
  Livingston, Chairman", read 2026-12-05) until the next Legislature convenes on 2027-01-11; contacts.py fills him in
  while he's a member and the service names nobody. Add the new chair each January.
- **Checked (2026-12-05, the live 2026 page with this code injected, dates shifted):** HB 2893 and HB 2285 (appropriations
  for Navajo Nation projects, in House Appropriations): the appropriation line; asks to the governor on Jan 13, legislators
  and leaders in March, the after-note on Jun 12. HB 4054 (veterans' reinvestment fund; appropriation; still in
  Federalism, Military Affairs & Elections): the appropriation line and asks, right. HB 2683 (SNAP funding, in House
  Appropriations): the House rate and asks, right. SB 1716 (clozapine, in Senate Appropriations, Transportation and
  Technology): "Senate Appropriations Committee" rate, right (the committee's 2025 name). HB 2269 (a tax exemption's repeal
  in House Appropriations): line right, asks were wrong, now left out. HB 2001 (in its policy committee, no appropriation
  in the title): nothing, right. Weak spot: "Appropriations; named claimants" (the yearly claims bill) is an appropriation
  bill that usually passes; the line's rate is still right for the group.
- **Each January:** the Senate's money committee's name (`moneyCommittees.S`, "Appropriations, Transportation and
  Technology" in 2026, "Appropriations" in 2025); a new Legislature (2027) may rename it.

## Fully official (2026-12-18, the owner's decision)

- **Every year from the Legislature.** fetch_azleg.py's `FIRST` is 2023 (AZ_APPS_FROM; 2025 before), so apps.azleg.gov's
  bill lists and records of 2023 and 2024 (SessionId 127, 128) are read as 2025-26's were, within the webmaster's terms.
  Order in a run: the sessions kept up to date first (this year's, next year's, and any whose copy is whole: their
  changed bills), then the first copies of finished sessions, the newest first; within each, laws and vetoes, then bills
  that passed a house, then the rest. A finished session's committee roll calls already read for the Open States records
  (`older_committee_votes()`, committee/<HB2001>.json, same BillId) are reused, not asked again: about 1,650 requests
  saved. First copy of 2023-24: about 3,450 bills at 3-6 requests each, some 30 hours at 10 seconds; the az job had
  about 80 idle minutes a run (its log of 2026-12-18 09:00: "0 bills to read"), so about two days of runs.
  `chapter_lists()` and `older_committee_votes()` now have no session before FIRST to read; their saved files stay for
  the Open States fallback (convert.py's `chapters()`, `dispositions()` and `substitutions()` also read a session's
  list.json).
- **The fallback order (convert.py's `source()`):** apps.azleg.gov's copy once whole; else, or when its bill list hasn't
  been read for 2 days (9 for a finished session, read weekly) while the web service's change list has, the web
  service's copy (fetch_service.py, now also from 2023: AZ_SERVICE_FROM) once whole; else Open States' (the 2023-24 bulk
  files and the API's 2025-26 copies, kept as they are). fetch.py asks Open States' API for a year only when neither
  official copy is serving it (`official_serving()`: apps.azleg.gov's list read in the last day, or the service's copy
  whole and its change list read in the last day, or, for a past year, either copy whole). data_check prints a LOOK for
  each session not read from apps.azleg.gov, with how far each official copy is. AZ_SOURCE=openstates and AZ_BILLS=service
  still force a source for comparing.
- **The documents index from the web service for 2023-24 too** (summaries.py's `SERVICE_FROM` 2023): DocumentsByDocType
  replaces the bulk files' index once (one request a session); the bulk index stays only for a year the service never
  listed. Compared 2026-12-18 (two requests): 2023, the same 830 bills, all 3,709 of the bulk index's documents and 16
  more (HB 2016's transmitted summary, HB 2226, HB 2325, HB 2445, HB 2618 ...), 61 notes dated a day or a few apart
  ("03/16/2023" in Open States' copy, "03/15/2023" in the service's: the service's later description), and the picked
  document changes for 4 bills (HB 2016, HB 2325, SB 1032, SB 1258); 2024, the same 955 bills, all 3,809 and 7 more,
  picked document changes for 2 (HB 2022, SB 1289). Trap found: eleven 2024 fact sheets typed "01/23/20224"
  (docs/data-traps.md; `service_note()` reads it as 2024, data_check fails on a note dated outside the session).
  Two more the same day, "03/07/2032" (SB 1248 of 2023, "As Vetoed") and "06/19/2022" (SB 1740 of 2025): a note
  dated outside the session's years now takes the day the service posted it; data_check LOOKs at up to three left.
- **Contacts from the web service** (contacts.py's `from_service()`; Open States' people file only as the fallback and
  for the Open States ids and names of members the last contacts file didn't have): MembersBySessionID's members with
  Status "A", the page link from azleg.gov's member rosters. Compared 2026-12-18 with the old build over the same day's
  files: the same 90 seats, names, keys, ids, parties, emails, phones, rooms and posts; only the page links changed (all
  90: the 57th Legislature's roster pages, where Open States' file linked 2021-24 pages, "legislature=55"). The people
  file is still saved by fetch.py (photos.py reads it; the fallback). convert.py ties a roll-call or sponsor name the
  people data (states/az/people.json) doesn't know to today's member of that house with the same name (`seat_by_name()`):
  the 58th Legislature's new members from January 2027 aren't in people.json. people.json (Open States' public-domain
  people data, committed) is still how 2023-26's names are told apart by day and seat: the one Open States dependence
  left besides the fallbacks.
- **Compared 2026-12-18, apps.azleg.gov's 2023-24 records against Open States' (81 bills read locally, 360 requests at
  10 seconds: laws, vetoes, the referrals, constitutional amendments, failed floor votes, bills held in committee; 2023's
  list answered this time, 1,655 measures, where it gave HTTP 500 three times on 2026-11-30; 2024's 1,772):** of the 77
  records both copies have (43 of 2024, 34 of 2023), every chapter, passage, "differ" and conference the same, and every
  stage but 4: HB 2732 and SB 1705 of 2023, SB 1287 and SB 1695 of 2024 are "reported" (1) in Open States' copy and "in
  committee" (0) in the Legislature's, right: each passed its first committee and was then held in Rules (or
  Appropriations), a referral Open States' copy doesn't record. Substitutions: the Legislature's list merges SB 1075 of
  2023 into HB 2826 ("Substituted House Bill on Third Reading"), which Open States' copy kept apart. Floor votes: 74 of 77
  bills' tallies the same; 3 differ because apps.azleg.gov's reader asks only for third-reading and final votes, as for
  2025-26, and Open States' copy also kept procedural roll calls (HB 2677's three failed motions of April 24, 2024, HB
  2172's Senate motion of March 26, 2024, HB 2378's House motion of February 21, 2023). Names: the same seats on every
  roll call once a hyphen was read as a space (`_key()`: "Stahl-Hamilton", docs/data-traps.md); members not seated now
  stay names, as the Legislature writes them ("Charles Lucking", "David Marshall", "David Cook" where Open States had
  "Charles W Lucking", "David Marshall, Sr.", "David L Cook"), and on one roll call of 2024-01-25 the Legislature marks the seat Athena Salman had left vacant, where Open States' copy has her absent.
  Titles: 4 differ (the Legislature's later short titles: SB 1335 of 2024's strike-everything "Public notice; municipal
  land sales", HB 2096 "Cottage homes", HB 2624 "...; appropriation"; HB 2137's words in another order). New: each
  committee's roll call (200 on the 77 bills), which Open States' records lack.
