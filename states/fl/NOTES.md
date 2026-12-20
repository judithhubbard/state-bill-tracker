# Florida

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Florida (built 2026-11-15):** `python3 states/fl/fetch.py` reads flsenate.gov's bill pages (both houses' bills; Crawl-delay
  10; see its docstring) into data/fl/<year>/, after `states/openstates_bulk.py fl` puts Open States' public-domain records
  (data/fl/<year>/openstates/) down as the first copy; `python3 states/fl/contacts.py` (in states.json's run after fetch.py)
  builds the contacts; `states/fl/towns.py` was run once. A page a year (`YEARS = 1`): 60 days from the first Tuesday after
  the first Monday in March (odd years) or the second Tuesday after the first Monday in January (even years); `STATE.dated`
  and `P.SESSION_ENDS` hold each year's last day (2025's ran to June 16 for the budget: add each year's). Special
  sessions: at the end of this file; organization sessions are left out; next year's prefiled bills are the upcoming page. HB, SB, and HJR/SJR (constitutional
  amendments: three-fifths of each house's members, then the voters, never the governor: "Signed by Officers and filed with
  Secretary of State", tagged "const", stage 3); bills "Withdrawn prior to introduction" or "Filed in error" are left out.
  `states/fl/convert.py` reads a bill's official page when there is one, else its Open States record: both carry the same
  history lines with their house (Open States drops "-SJ 434" and the space before ",", ";" and ")": `journal_free()`), so
  `from_page()`/`from_openstates()` give one shape; `python3 -m states.fl.convert compare 2026` converts every bill both ways
  (1,755 of 1,755 gave the same stage, houses and committee). The Senate refers a bill to all its committees in one line
  ("Referred to Criminal Justice; Judiciary; Rules"), the House one line each; "Now in X" says where it is. Reports: the
  Senate's "CS by X; YEAS 9 NAYS 0", "Favorable by- X; ...", "Unfavorable by", "Submitted as Committee Bill and Reported
  Favorably by", "Recommendation: Favorable by" (appropriations subcommittees); the House's "Favorable [with CS] by X" (no
  tallies). A committee substitute keeps the number ("CS/CS/HB 1195"). "CS passed as amended; YEAS 76, NAYS 31" is the
  passage ("failed to pass" ends it: `endedNote()`); "Reconsidered" undoes it only when the house's last step was the vote
  (HB 6017 of 2025 reconsidered a postponement). Most bills have a companion in the other house: the one that passes is
  "Substituted for CS/SB 1346" and the other "Laid on Table, companion bill(s) passed": kept as separate records, the
  tabled one shown as "Replaced by HB 1195" (this puts many companions at "died on the floor" in the statistics). "Ordered
  enrolled" / "Ordered engrossed, then enrolled" is passed both houses; "Signed by Officers and presented to Governor"
  (weeks or months after the session), "Approved by Governor", "Allowed to become Law without Governor's Signature",
  "Vetoed by Governor", "Governor vetoed specific Line Item(s)" (a law), "Chapter No. 2025-19" (`chapter` is the string
  "2025-19"). Vetoes go to the next regular session ("Veto Message received (2026 Regular Session)", then "Veto Message
  transmitted to Secretary of State": the veto stands); the 2025 House's overrides of 2024 budget items (and two by the Senate,
  January 2025) changed no bill's outcome. Laws and vetoes match the last actions on the Senate's bill lists bill for bill
  (`python3 -m states.fl.convert`): 2024 299 laws (line items HB 5001), 14 vetoes, amendments HJR 7017 and SJR 1114; 2025
  251 laws (line items HB 7031, SB 2500), 11 vetoes (the press counted nine by July 2 "with a few remaining"), HJR 1215 and
  HJR 5019; 2026 228 laws, 8 vetoes (the 2026 budget passed in a special session). No override made a law.
  Votes: floor passages member by member from the vote PDFs (votes/, "Y Abbott-5": the district is the seat), else Open
  States' roll call (surnames, "Alvarez, D."; mangled UTF-8 "LÃ³pez" put back by `unmangle()`) matched by house, day and
  tally (exactly, or within 2 with no more noes than the tally: a local-bills calendar's one roll call and amendments'
  votes share the day), else the tally. Committee votes: the Senate's vote records (votes/, an X under Yea or Nay; names
  "Smith, VICE CHAIR"), else Open States' (Senate committees, House committees), else the Senate line's tally.
  **The House's committee votes by member from 2026 (2026-12-10; states/fl/house_votes.py):** Open States has only their
  tallies, so they're read from the House's vote pages, flhouse.gov/Sections/Committees/billvote.aspx?VoteId=<n>&IsPCB=0
  (robots.txt bars loaddoc.aspx and /Sections/Bills/bills.aspx, not these), by number: they run on across sessions (2026:
  74,901 to about 77,300, two in five a roll call; a special session's later). 20 minutes a run at 2 s, half a day or so for
  2026's; kept in data/fl/house_votes.json. A committee substitute's page can have no members: the vote is under "PCS for
  HB 243" and counts as HB 243's. Of two members with one surname only one gets an initial ("Robinson, W." and
  "Robinson"; `house_seat()`). **2023-2025 too (2026-12-19):** the same pages go back past VoteId 68000 (March
  2023), so each run also reads downwards from 74,900, 15 minutes at a time (`back()`), until a vote older than the window's
  first year; then these replace Open States' copies, which convert.py's `take()` uses only when no official vote matches
  (about 6,900 numbers, some 30 runs). A past session's House committees, for members' records, come from each committee's latest
  roll call (contacts.py's `rolls()`). Checked: 58 votes, all the tallies the same as Open States', every name a seat.
  Names are tied to the term's member list (data/fl/members/<term>.json; 2024 is the 2024-2026 term) by surname and
  initial, with suffixes ("Brannan III", "Mooney Jr.") and changed names ("Hart" for Hart-Lowman, "Busatta Cabrera") handled;
  every name in 2024-26 resolves. "What it does" is the newest staff analysis's summary (analyses/: the House's "Effect of
  the Bill:", older "SUMMARY ANALYSIS", the Senate's "I. Summary:"), labelled with the committee and date; without one there
  is none: the one-line description from the Senate's site (the page's, or Open States' copy) is the summary line, and
  repeating it showed it twice. Titles are the short titles. Committee names: "& " -> "and", " Committee"/"Subcommittee"
  dropped (no House subcommittee shares a full committee's name), "Appropriations Committee on X" -> "X Appropriations",
  "Select Committee on X" -> "X Select", "Claim Bills Special Master". Sponsors: committees come first on a committee
  substitute ("State Affairs Committee; Persons-Mulicka"): the sponsor is the first member, or the committee for a
  committee's own bill. Local bills (page type "LOCAL BILL"; without a page, House bills 4001-4999 or titles ending in a
  county or city) are narrow "place"; claim bills ("Relief of ...", "CLAIM") "person". Earlier years linked by the same short
  title and first sponsor, or the same description word for word, one bill each, never laws or budget bills. Contacts:
  each term's member lists (party, district, counties; the Senate's posts), offices and phones from members' pages once
  fetch.py reads them (none locally on 2026-11-15), committees from data/fl/committees/ for the current term (not
  downloaded yet). No emails exist: `form` is the senator's page (its email form) or the House's contactmember.aspx; a past
  session's member who still holds the seat gets today's form. The House list's counties field sometimes carries a stray
  'Part of Orange">' (fetch.py's `parse_reps()`; cleaned in contacts.py). Leaders by term (`P.OFFICERS`): Passidomo/Renner,
  Albritton/Perez, Boyd/Garrison (designates; the organization session, November 17, 2026, elects them: check). The
  2026-2028 member list (read 2026-11-14) gives the Senate R25-D13-NPA1 with one vacancy and the House R70-D50 (the 2024-2026
  lists, counting replacements: R30-D13-NPA1, R91-D36): check against the election results. Governor Ron DeSantis, term-limited: the governor elected in
  November 2026 takes office January 5, 2027 (add to `GOVERNORS` and legislatures.json). 7 days in session, 15 after
  adjournment or presentment (`govDeadline()`), else law without signature; item vetoes on appropriations; override
  two-thirds of each house. The governor's contact page (flgov.com/eog/contact) and address were read by program
  2026-11-15 (the page has no phone; (850) 717-9337 is from general knowledge, unchecked; flgov.com's robots.txt bars AI
  crawlers by name). Places (`towns.py`): cities, towns, villages, Census-designated places and counties, separate Senate
  (40) and House (120) lists.
- **Contacts of 2026 (checked 2026-11-22):** about a third of the 2026 session's members have no contact form or phone:
  Florida's terms end at the November election, and members who left then are no longer on the Senate's or the House's
  pages (the 2027 session's contacts have every member's form). data_check.py's contacts check leaves Florida's phones
  out (`CONTACT_GAPS`: they come from members' pages, read over several runs).
- **Photos (2026-11-22):** the House's own by MemberId (the contacts' "id"), www.flhouse.gov/FileStores/Web/Imaging/
  Member/<id>.jpg, as its roster page shows them; the Senate's from its list of senators (/Senators/, one request a week:
  /PublishedContent/Senators/2026-2028/Photos/S27_5342.jpg, the thumbnail's name without "_Thumbnail"). So the 2027
  members have photos before Open States lists them. flsenate.gov's Crawl-delay (10) is kept.
- **Older history, 2018-2022 (fixed 2026-11-29):** data/fl/light_<year>.json.gz from Open States' bulk files
  (states/fl/light.py, whose docstring has the details). The first copies counted 6 to 490 vetoes a year and up to 3,587
  bills: the House's appropriations project bills (HB 2001-4999 and HB 9001 on, 1,100-1,800 a year, none passed; from 2023
  they're project requests, not bills) carried "Vetoed by Governor; See HB 5001 (line item ...)" when the governor struck
  the project from the budget, and tabled companions' lines named the companion's veto. Project bills, SPBs and withdrawn
  bills are now left out, those lines dropped, unclassified "Passed; YEAS ..." lines read as passages (2018), the
  Senate's one-line referrals split by committee, local bills (title ending in a county or city) narrow "place", and the
  chapter is the bill's own "Chapter No." line. Laws and vetoes: 2018 193 and 2 (the press: 195 passed, 193 signed, 2
  vetoed), 2019 189 and 5 (189 became law; five vetoes reported), 2020 177 and 3 (Orlando Sentinel, September 2020: 177
  and 3; Orlando Weekly said 5, unresolved; 15 laws have no chapter line in Open States), 2021 267 and 5 (WFSU: five of
  275 passed), 2022 264 and 11 (Ballotpedia: 11). The Senate's VetoedBillsByGovernor.pdf gives only each governor's
  total (DeSantis 65, 2019-2026).
- **Companions are one record (2026-11-29, as Virginia's; states/twins.py).** `twins()` in convert.py pairs a House and
  a Senate bill of the same kind when the histories say one took the other's place ("Substituted for CS/SB 1346" on one,
  "Substituted CS/HB 1195" on the other: 189, 135, 115 pairs in 2024-26), or when a bill ended "Laid on Table, companion
  bill(s) passed, see CS/SB 158" / "Died in Rules, companion bill(s) passed, see ..." naming one bill that no other bill
  names and that names no other (72, 91, 67; the bill that passed doesn't name it back, so these are one-way). Not "refer
  to combined HB 403" (folded into a committee's bill), nor a bill named by several (66, 33, 49 left apart). Pairs: 261,
  225, 182; bills 1,747 / 1,809 / 1,755 -> 1,486 / 1,584 / 1,573. Only one bill of a pair ever becomes law, so laws and
  vetoes don't change (299 and 14, 251 and 11, 228 and 8). The record leads with the bill that got further, so the tabled
  companion's "Replaced by" line is in its second version's history; `STATE.endedNote()` reads only the lead's own lines.
  Companions that both died aren't named in any history line (the bill pages' "Related Bills" table names them, but only
  591 of 1,809 pages are downloaded), so they stay two records; titles can't stand in ("Vessels", "Data Centers" are
  shared by bills that aren't companions: about 70% of the House and Senate pairs alone with their title aren't paired by the histories),
  and the light history (2018-22) stays unpaired: its sessions count bills about a fifth higher than 2024-26's (2022: 1,788).
- **Light history's companions (code ready 2026-11-29, files not yet rewritten).** Open States' bulk actions carry the
  same substitution and "companion bill(s) passed, see" lines as flsenate.gov's histories, so states/fl/light.py's
  `records()` now reads them before dropping or cutting them and pairs with convert.py's own `companion_links()` and
  `twins()`. Checked on the bulk files on hand: 2024's gives exactly the converter's 261 pairs (none more, none fewer);
  2025's 223 of the converter's 225, none it lacks (HJR 1215/SJR 318 and HJR 5019/SJR 1908 missed); 2023's 295 pairs
  (1,690 bills -> 1,395); laws 341 and 299 and vetoes 7 and 14 unchanged. The 2018-22 files were written before this and
  their bulk files aren't on this computer (data.openstates.org): rewrite them with `gh workflow run light-history.yml -f
  state=fl -f redo=true` and compare the counts (bills should fall about a sixth, laws and vetoes not at all).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house's "Passed as amended" (or the first's "Concurred in ... as amended", a further change) with no plain concurrence or report adopted by both, usually ending "Died in messages between the houses"; `conf` from any conference line ("acceded to the request for a conference", "Bill placed in Conference", the budget conference). Stage 3 is enrollment. 8 in 2024 (4 in conference), 12 in 2025 (2), 15 in 2026 (4); checked HB 1101 of 2025 (the House changed the Senate's changes), HB 351 and HB 5001 of 2026.

- **Bills about one place (2026-12-01, states/places.py):** Florida is in `LOOSE_STATES` ("West Palm Beach Police Pension Fund"), "Miami Dade County" an alias: 2 more, read; the Port St. Joe Port Authority's bill naming four counties stays unplaced.
- **Veto messages (2026-12-02, survey; not wired).** Senate bills: the next session's first-day Senate Journal prints each
  letter under "MESSAGES FROM THE GOVERNOR AND OTHER EXECUTIVE COMMUNICATIONS / VETOED BILLS <year> REGULAR SESSION"
  (flsenate.gov/Session/Journals/2026/1-13-2026: SB 1574, SB 2500's items; robots "Allow: /Session/", Crawl-delay 10). It
  prints no House bill's letter. House bills (about ten a year; 2025: HB 11, 181, 295, 827, 1095, 1133, 1427, 1445, 6017,
  items in HB 5015): flsenate.gov's House bill pages link no letter; Online Sunshine's citator (leg.state.fl.us/data/session/
  2025/citator/Daily/vetos2025.pdf) has histories only; the House Journal (flhouse.gov loaddoc.aspx) is robots-barred;
  flgov.com allows "*" in robots.txt but answers its letters (/wp-content/uploads/2024/06/Veto-Letter_HB-821.pdf) with a
  bot challenge. Not worked around: ask the House Clerk (draft in notes/data-requests.md) or copy by hand.
- **Veto letters, Senate bills (2026-12-02):** states/fl/vetoes.py reads the next regular session's first-day Senate
  Journal (flsenate.gov, /Session/ allowed, crawl delay 10): the first daily journal while they're listed
  (/Session/Journals/DailyJournals/<Y+1>), else volume I of the bound journal (about 8 MB). Its "VETOED BILLS <Y> REGULAR
  SESSION" section (two-column pages, read with states/letters.py's columns()) is kept as data/fl/vetoes/<Y>.txt; asked
  weekly from January of the next year until found, then never again. Kept: the reasons, after "... and entitled: An act
  relating to ..." and without "For these reasons, I withhold my approval of ... and do hereby veto the same."; a line
  broken word is rejoined. The General Appropriations Act's letter (2025's SB 2500; 2024's budget was HB 5001) gives its
  opening remarks as a line-item message on the law. 2024: 6 of 6 Senate vetoes (14 in all); 2025: 1 of 1 (11 in all)
  plus SB 2500's; 2026's 2 wait for the 2027 session's first day (March 2027). 2023's come from the 2024 journal once
  GitHub's copy has 2023. **House bills' letters (about 30 of 2024-26's vetoes) aren't read:** the House Journal is
  under flhouse.gov's robots.txt ban and flgov.com is behind a bot challenge (a request to the House Clerk is drafted in
  notes/data-requests.md).
- **Floor calendars (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** Both houses write the special order calendar's day into the bill's history ahead of time: the Senate
  "Placed on Special Order Calendar, 04/09/25" (and "Placed on Local Calendar, ..."), the House "Bill added to Special Order
  Calendar (4/29/2025)", 1-9 days before (the Senate mostly 2, the House mostly 6-7). Each bill gets its latest day in each
  house as a set vote ("House floor vote Wed, Feb 25"), unless a later line takes it off ("Removed from Special Order
  Calendar", withdrawn, referred, died). No new download: the lines are in the bill pages and Open States records already
  read. Measured on every line (a hit: a step in that house on the day named other than calendar lines, "Temporarily
  postponed" and "Withdrawn from Rules"): 2025 House 90.4% that day (92.7% within 2 days), Senate 84.7% (88.8%); 2026 House
  88.1% (89.6%), Senate 90.0% (92.5%); counting "Temporarily postponed" as taken up, the House is 94-100%. Misses are mostly
  "Retained on Special Order Calendar" (not reached) and postponements. Replayed with FLOOR_TODAY=2026-02-24: 109 bills, 81
  on the House's Feb 25 calendar, 28 on the Senate's Feb 25-26. To check in January 2027: how soon after the line is written
  it reaches our copy of the bill page.
- **The money step (2026-12-02, the owner; tracker.html's `moneyAhead()`, `fundStep()`, states/fl/money.py):** convert.py
  keeps `moneyRef`, the money committee a bill's referral names behind a policy committee (the Senate's "Appropriations
  Committee on ..." and Fiscal Policy, the House's "... Budget Subcommittee", 2024's "... Appropriations Subcommittee":
  `is_money_comm()`); the panel says "It's also referred to the Health Care Budget Subcommittee, where bills that cost
  money are weighed" with the share that got there (2024-25: 537 of 647 bills that left their first committee), and the
  funding asks on the budget's calendar (the governor's recommended budget at least 30 days before the session, s.
  216.162(1), F.S.; each house's General Appropriations Act; the conference). The names are rebuilt from comm_name()'s
  short ones by `STATE.moneyName()`. **Chairs:** the funding asks go to the chair of the committee the referral names when
  the contacts know it: fetch.py already reads the committees and their chairs from the Senate's /Committees/ pages and the
  House's committeesdetail.aspx pages (data/fl/committees/, on GitHub's copy; the House's pages are its committee
  pages, which its robots.txt allows; only the Journal's loaddoc.aspx is barred). Where a committee's chair isn't known
  (a local copy without committees, or just after an election, when the new term's committees aren't named), the asks go
  to the Senate President and the Speaker instead, asked about their house's budget.

**The law's date (2026-12-06).** A law's day is "Approved by Governor" (or the law-without-signature line, else the override), not the "Chapter No." line a day to a week later (SB 296 of 2026: approved May 22, chapter May 26); since 2026-12-06. Nearly every law changed: 257 of 2024, 246 of 2025, 222 of 2026 (docs/data-traps.md).

- **House bills' veto letters, checked again (2026-12-07): still no allowed source.** flsenate.gov's House bill page
  (/Session/Bill/2025/11) shows only "Veto Message received (2026 Regular Session)" and "Veto Message transmitted to
  Secretary of State" (2026-06-18), no letter; its Journals pages list Senate journals only. The Department of State:
  dos.fl.gov and floridamemory.com (the State Archives) answer programs with a Cloudflare challenge; laws.flrules.org
  (allowed, crawl delay 10) has the chapter laws only. flhouse.gov's journals are behind loaddoc.aspx (barred). The 27
  House bills of 2023-26 are listed for copying by hand in notes/vetoes-by-hand.md; convert.py applies
  states/fl/vetoes_by_hand.json after the Senate Journal's letters.
- **HB 6017 of 2025 by hand (2026-12-07):** the governor's press release of May 29, 2025 prints the whole letter; copied
  from LobbyTools' copy of the release (static-s3.lobbytools.com; robots allows /docs/), shown with its credit line. No
  full copy of the other 26 House bills' letters was found on an allowed site (notes/vetoes-by-hand.md).

## Special sessions (2026-12-10, the owner; docs/features.md, "Special sessions")

- flsenate.gov's session menu (read once a day, one request, into data/fl/specials.json) names them by letters that run on
  through a two-year term: 2023B, 2023C; 2024 none; 2025A, 2025B, 2025C; 2026D, 2026E, 2026F ("2026O" is an organization
  session). The year's first is k = 1 whatever its letter. fetch.py's `specials()` reads each like a regular session into
  data/fl/<2026D>/ (its bills are "SB 4F" at /Session/Bill/2026F/4F), at the same pace, until 90 days after the last step
  on its list ("finished" in the folder). Nothing in it marks Florida incomplete.
- convert.py's `specials()` and `load_session()` (states/special.py): shown as "HBXA1", each with its own page's link;
  companions aren't joined, no links to earlier years, no veto letters. `govDeadline()` gives no date for one.
  `STATE.specialLetters` (profile.js) turns a number alone into an address: add each year's letters.
- Counts (2026-12-10), laws and vetoes the same as each session's list: 2023B 13 bills, 7 laws; 2023C 16, 4; 2025A 22, none;
  2025B 2, 1 veto (SB 2); 2025C 4, 2; 2026D 6, 1 (the congressional map); 2026E 22, 10 laws (the budget, HB 5001, with items
  vetoed) and 1 veto (HB 5403); 2026F 5, 1 law and an amendment to the voters (HJR 1; its result isn't in
  ballot_results.json yet). 276 requests for all eight.
