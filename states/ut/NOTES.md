# Utah

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Utah (started 2026-11-07):** `python3 states/ut/fetch.py` reads the Legislature's developer API (glen.le.utah.gov; the
  token is the UTAH_API_TOKEN secret or ~/.utah_api_token, never printed) and members' votes from le.utah.gov's vote pages
  (robots.txt allows /DynaBill/svotes.jsp and /mtgvotes.jsp; Crawl-delay 10), 40 minutes a run until all ~12,000 are read,
  each once; `states/ut/contacts.py` runs after it (the API has current members only). Since 2025 each action has a code
  ("HPASS3"), a time, its owner (who has the bill next: "House Transportation Committee") and its vote; 2024's records are
  older (wording and a date), so `states/ut/convert.py` gives them codes from the same wording in 2025-26 and takes their
  votes and times from each bill's status page (data/ut/2024/status/). Dates come as "2026-01-19 11:07:38" or "2/18/2025
  3:38 PM" (`stamp()`). Each house's Rules Committee is a gate (`STATE.gates`): new bills start there, it sends them to
  standing committees and later decides which reach the floor. A recall after the presiding officers sign undoes it (SB
  254 of 2025), and a reconsideration voted by voice shows 0-0. The vote pages' own lists beat the API's tallies (SB 141 of
  2026: 6-0 vs 5-1). A committee's substitute, amendment and final votes on one day show as one. "What it does" is the
  General Description and Highlighted Provisions. Laws and vetoes match the Legislature's passed list bill for bill (2025:
  544 and 6; 2026: 493 and 2). One 45-day session a year from the third Tuesday of January; governor 10 days (Sundays
  excepted) in session, 20 after. Separate Senate (29) and House (75) districts by city, town or county.
- **Committee agendas (2026-11-22):** two official sources, merged by `agendas()` in states/ut/convert.py. (1) Each bill's
  own `agendaList` in the API record fetch.py already reads (every agenda it was put on: committee name, "2026-01-28
  14:00:00.0", the agenda's address, an "upcomming" flag); 2026's records give 820 bills on 248 meetings, all HB/SB keys
  matching the records (the rest are resolutions left out). (2) `agendas()` in states/ut/fetch.py, run after `roster()`:
  for each meeting in legcal.json from yesterday to three weeks ahead (not canceled: committees.json's status "C"), the
  API's `agencal/<mtgID>` route (listed on le.utah.gov/data/developer.htm; one request a meeting, a second apart), every
  bill number in its answer, into data/ut/<year>/agendas.json; the answers as read go to agencal.json. Committee names
  drop " Standing Committee"/" Committee"; one without a house becomes "Joint ...". Times are Utah's own clock (legcal
  writes them with a "Z" and unpadded hours, "2026-11-10T9:00:00.000Z"). Untested: the agencal route's answer format
  (the local token answered "Invalid request" for every route on 2026-11-22, so the parser looks for bill numbers in any
  string of the answer: "SB0112", "H.B. 47", "HJR 3"), and whether a bill's updatetime changes when it's put on an agenda
  (if not, source 2 is the timely one). Check agencal.json in January.
- **Next year's bills (2026-11-22):** from November fetch.py also reads next year's general session (bills/<2027GS>/
  billlist; bills are numbered from early December: 2026's first on 2025-12-02; le.utah.gov's 2027 list was empty on
  2026-11-22); its folder is made only once the list has a bill, it shows from its first bill as an upcoming session
  (convert.py's `sessions()` asks 500 bills only of past years), and it never marks Utah incomplete before it convenes.
- **Floor calendars (2026-11-22): none.** Utah's reading calendars (House 3rd Reading, Senate 2nd/3rd Reading,
  Concurrence) are standing lists, not dated: the records say when a bill was placed on one ("Senate/ placed on 2nd Reading
  Calendar", 630 in 2026) but not the day it will come up, and le.utah.gov's calendar page is a live JavaScript list. The
  floor-calendar feature needs a day, so Utah has none; "Awaiting a floor vote" already says where the bill is.
- **Veto letters (2026-11-22):** states/ut/vetoes.py, no table: for each bill with "Governor Vetoed" or "Governor Line
  Item Veto", le.utah.gov/~<year>/veto/<HB0003>.veto.pdf (the Legislature's copy; 2024's HB 2 and HB 3 scanned, read by
  OCR); else the governor's last letter of the session on several bills, le.utah.gov/~<year>/veto/VetoLetter.pdf (2024's
  scanned, 2025's typed: "I have selected these bills for veto: 1. HB 152 ...") or the governor's own copies found by
  governor.utah.gov's WordPress media search (/wp-json/wp/v2/media?search=veto: all of 2026's). `section()` picks a
  bill's paragraphs from such a letter (from the first naming it, by number or by its number and short title, since OCR
  read "HB 239" as "Jub 239", to the next bill, list item or turn). Checked 2026-11-22: all 7, 6 and 2 vetoes of 2024-26
  and the line-item vetoes (HB 2, HB 3 of 2024; HB 3, SB 3 of 2025; HB 3 of 2026). Both sites' Crawl-delay is 10.
- **Wording fixes (2026-11-23):** "Became Law w/o Governor Signature" (GNOSIGN) was read as SIGNED, so six laws of 2024-26
  said "Signed into law"; it's now its own line. A committee's "Substitute Recommendation" or "Amendment Recommendation"
  followed that day by "Motion to Recommend Failed", "Held" or "Tabled" is the committee changing the bill, not reporting it
  ("Committee amended it": HB 86 of 2025, HB 109 of 2024; 15-22 a session read "Approved by committee and sent to the
  floor"). A vote to hold or table is against the bill: its tally and names are turned round.
- **Floor roll calls stopped (2026-11-24).** le.utah.gov's robots.txt, rewritten 2026-11-23 ("Curated ... for Google organic
  indexing"; "Expensive scrape hot-paths ..."), now disallows `/DynaBill/svotes.jsp`, the page fetch.py read floor roll calls
  from (by name). fetch.py no longer requests it; floor votes saved before stay. Committee votes (mtgvotes.jsp) are still
  allowed. Since 2026-12-06 floor roll calls come from the Journals (next paragraph). (The data check's "under a fifth of
  bills that passed a house have a floor vote" counts the API's tallies, which every recorded vote has, so it holds for 2027
  either way; whether the floor votes name members is journals.py's `checks()`.)
- **Floor roll calls from the House and Senate Journals (2026-12-06, the owner's approval).** states/ut/journals.py, run in
  Utah's job after contacts.py in the time left (at most 20 minutes), 2025 on (FIRST): the list of a session's Journals
  (/asp/schedule/journal.asp?session=2026GS, daily for this year and next, weekly before) and each day's PDF
  (/~2026/journal/h0037.pdf, s0037.pdf; robots.txt allows both, Crawl-delay 10, every request 10 s apart; posted the same
  night). Each file is asked again with If-None-Match/If-Modified-Since daily while its day is under 60 days old, monthly
  after (corrections; a 304 costs nothing): in session a run is the list, the night's two new PDFs and its share of the
  daily rechecks (about 10 requests, 2 minutes); between sessions a few; the first copy of 2025 and 2026 (132 PDFs) about
  22 minutes. pdftotext -layout; page headers taken out ("Day 37  Thursday, February 26, 2026  771", "1926  HOUSE JOURNAL
  Day 37", "86  Wednesday, February 21, 2026  Day 2", 2025's "Day 35  February 25, 2025  1551"); U+2212 hyphens made plain.
  A roll call is a block of lists ("Voting in the affirmative were:", "Voting in the negative was:", "Absent were:",
  "Absent:", "Absent or not voting were:"; the House puts "Representatives" on its own line, the Senate "Senators" on the
  label line; a short list can follow its label, "Absent was: Representative Mauga V.") with the last tally line before it
  ("Yeas, 63; Nays, 1; Absent, 11."); its bill is the last one named before it. Names: "Miller G." (2026), "Hayes, S.",
  "Acton, C.K." (some lists), last names alone in early 2025 ("Adams", initials only to tell two apart); columns are
  sometimes one space apart ("Brammer B. Buss E."). Each roll call is matched to the API's floor vote on the same bill, house
  and day (±1) with the same tally, in order, and takes its key ("H875"), so what the vote was (passage, concurrence, a
  motion) comes from the API's action code, as with the vote pages. A lone leftover pair on a bill and day whose tallies
  differ ("tallyDiffers"), and a roll call whose names don't add up to the Journal's own tally or that lists a member twice,
  are kept in journal.json but their names aren't used (the vote keeps the API's tally). Names go to seats by the year's
  roster: the saved vote pages' names with districts (each initial: "Acton, C.K."; "Walter, N." is the Journal's "Walter
  R.", R. Neil Walter), the first day's certification of membership in each house's Journal (members who left before the
  vote pages were read have seats only from it: Burton, Clancy, Gwynn and Lee in 2026, Thatcher in 2025),
  journalroster.json (the API's members, kept as they were each run of the year), the contacts, then the nearest year that
  has the name. Out: journal.json (every roll call read), journalvotes.json (votes.json's shape; convert.py reads it under
  votes.json, so a saved vote page wins), journalroster.json. Not matched: the Senate's consent to the governor's
  appointments (no bill: the 65th Senate roll call of 2026-02-26 against the API's 64) and roll calls on resolutions the
  site leaves out. Special sessions: the site keeps none, so their Journals aren't read. The House Journal of the last day
  of 2025 (h0045) isn't posted (not on the list; 404), so that day's House votes have names only from the vote pages.
  The Journals' own slips, found by the comparison: a tally line printed after the lists before (House, 2026-01-20: H.B.
  12's after H.B. 11's), a roll call with no "on the following roll call" (S.B. 233, Senate, 2026-02-24), a member listed
  twice (Brooks, H.B. 279, House, 2026-02-20), in two lists (Kwan, 3rd Sub. H.B. 412, Senate, 2025-03-07; Riebe, H.B. 1,
  Senate, 2025-01-30), an initial without its surname ("D.": McCay, Senate, 2026-02-13, placed by elimination), the nays
  labeled "Absent" (S.J.R. 6, Senate, 2025-02-19), headers with the wrong month (House, 2026-01-21: the date is the
  opening's when it falls on the headers' weekday). Posting gaps: 2025's s0007 is a copy of s0014 and h0012 a copy of
  h0011 (the Senate's day 7 and the House's day 12 aren't posted), 2026's s0007 (2026-01-26) is an image with no text.
  **Checked against every saved vote page (2026-12-06), by seat:** 2026, 1,923 roll calls read, 1,899 matched to the API's
  votes; 1,818 on kept bills used, 1,817 the same as the vote page (99.9%), 1 not (1st Sub. S.B. 192, Senate, 2026-03-06:
  the Journal has Harper yea and Weiler absent, the page the reverse), plus 13 whose Journal tally isn't the API's or the
  page's (2nd Sub H.B. 273, House, 2026-03-05: 68-1-6 against 62-6-7; names not used). 2025, 1,841 read, 1,798 matched;
  1,719 used, 1,705 the same (99.2%), 14 not, all in the Senate, two senators swapped between lists with the tally right
  (4th Sub. H.B. 202, 3rd Sub. H.B. 412: the Journal's slips), plus 8 tallies not the API's and 34 whose names don't add up
  to the Journal's own tally (the Senate's 2025 Journals have many slips). Read as if no vote page had been saved (2027 on),
  the seats came out the same. Floor votes on kept bills with names from neither: 0 (the pages cover them); from the
  Journals alone, 2026 would have names for 1,818 of 1,839 and 2025 for 1,719 of 1,916 (the missing House day 45 is 126).
- **Chapters (2026-11-28):** the API's passedlist has a "chapter" field, always empty; le.utah.gov's passed-bills page
  (/asp/passedbills/passedbills.asp?session=2025GS, allowed by robots.txt, one page a session) lists each law's "Laws of
  Utah Chapter". fetch.py keeps it as <year>/passedbills.html; convert.py's chapters(). 2024-26: every law has one.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** after both passages a house has the other's changes on its concurrence calendar ("House/ placed on Concurrence Calendar" after "Senate/ to House with amendments") with no "CONCURRED"; a conference report adopted by one house alone (SB 213 of 2026: that house's); or, when the session ended first, the second house substituted or amended it before passing it ("House/ substituted", "House/ floor amendment", SB 186 of 2025). `conf` from refusals to concur or recede, conference committees, reports. 4 in 2025, 2 in 2026 (1 in conference). Checked: HB 98 of 2026, SB 213 of 2026, SB 186 of 2025.

- **Older years' "What it does" (2026-11-30):** the developer API also serves the 2017-2022 General Sessions (older layout:
  "generalprovisions", "hilightedprovisions"; 2015 and 2016 answer "Invalid request"). states/ut/light.py's `what()` reads
  each bill (one request, a second apart) through convert.py's `what_it_does()`; `--what ut` adds it to the light files.
  Sample (350 bills of 2019): 318 texts; issue matches 34 -> 67; 21 of 24 new matches right. The light-history workflow
  passes UTAH_API_TOKEN.
- **Contacts (2026-11-30):** email for every member and phones (work, cell, home) from the API; 6 representatives list no
  phone there (Barlow, Fiefia, MacPherson, Roberts, Schultz, Ward) and their House pages show none either; since
  2026-12-02 (the contacts audit) they get the House's own line from the foot of house.utleg.gov's pages, "Capitol
  (House main line)" 801-538-1408 (contacts.py's `MAIN_LINE`; the audit counts it as shared). No phone: 6 -> 0. Page links:
  le.utah.gov/legislator/<id> answers 404 since le.utah.gov's change in November 2026 (every member's link was broken);
  the roster's leglookup.asp now sends members to house.utleg.gov/rep/<id>/ and senate.utah.gov/sen/<id>/, which
  contacts.py's `page_url()` uses.
- **Identical House and Senate bills: none to pair (measured 2026-12-02).** The API names no companion (a bill's floor
  sponsor in the other house carries it there), and no House and Senate bill shared a short title in 2024, 2025 or
  2026. Bills whose general provisions open alike ("Paid Leave Modifications", HB 75 and SB 174 of 2024; the base budget
  bills) are different bills, most of them both laws. Left unpaired.

## Amendments shown as going to the voters (2026-12-02 audit)

- SJR 10 of 2023 (Amendment D, 2024) was voided by the courts in September 2024 and its votes weren't counted (League of
  Women Voters of Utah v. Utah State Legislature): ballot_results.json's "removed" entry with its own words.
- **The money step (2026-12-02, the owner's order for the January-March sessions; states/ut/money.py, tracker.html's
  moneyAhead() and fundStep()):** a "fiscal note bill" (a fiscal note showing $20,000 or more to the General Fund, Income
  Tax Fund or Uniform School Fund) is held by the other house: the House refers the Senate's to its Rules Committee before
  third reading ("House/ return to Rules due to fiscal impact", HRETRULFIS), the Senate tables the House's on third reading
  ("Senate/ placed on 3rd Reading Calendar table", SON3TBL); legislators rank them before the 43rd day ends and each must be
  passed or defeated by noon on the 44th (Joint Rule JR4-4-101, 2nd Sub. H.J.R. 6 of 2025); Executive Appropriations
  completes the final budget decisions by the last Friday before the 45th day (JR3-2-402), and an "Appropriations
  Adjustments" bill funds the bills passed (H.B. 3 of 2026). convert.py's rec["fiscalHold"]. Measured: held 2024 89 (77
  laws, 52 passed in the last 3 days), 2025 87 (76, 48), 2026 106 (91, 77). The line, once a bill is held: "It's held as a
  fiscal note bill, waiting for the final budget decisions. Of bills held this way in 2024–25, 9 in 10 became law, most in
  the session's last three days." The fiscal notes' amounts aren't downloaded, so nothing is said before a bill is held
  (fiscal notes: le.utah.gov's robots.txt allows /lfa/; a later step). Funding asks: your legislators (rank it) and the
  leaders (the site has no contacts for Executive Appropriations: Sen. Jerry Stevenson and Rep. Val Peterson chair it).

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** the API's agendaList[].markerID (committee, from the meeting's start) and floorDebateList[].markerID (floor, at the bill), the links le.utah.gov's bill page builds; rooms from mtgPlace.
**Fixed 2026-12-06:** floorDebateList's sessionDate is month first in some bills' files and day first in others of the
same year (2025: "2/27/2025" and "27/2/2025", both day 37; 2026: month first only; 2024's files have no floor list).
Read month first, 819 of 2025's 2,171 floor-video lines (day over 12) became days like 2025-27-02, shown as "Mar 2, 2027"
(HB 513, HB 478), and 844 more (day 12 or under) landed on a wrong past day ("Jul 3, 2025" for Mar 7): 1,663 lines in
585 bills. `floor_days()` in convert.py dates each by its dayOfSession (each number's date from the entries only one
reading fits, else the reading nearest the nearest numbered day's date): 2,163 of the 2,171 now fall on a day with one of
the bill's actions (507 before); 2026 unchanged (2,205 of 2,208).
- **Fiscal notes (2026-12-03, a mock behind ?fiscal=b):** states/ut/fiscal.py links each bill's newest fiscal note
  (billDocs "PubFN" on pf.utleg.gov) and reads its first table (General, Income Tax and Uniform School Funds) on GitHub
  (fetch.py, 5 minutes a year, 2 s apart; data/ut/<year>/fiscalnotes.json). A cost of $20,000 or more gives the money
  step its line before the bill is held. notes/fiscal-notes-survey.md.

- **Vetoes overridden, shown vetoed (2026-12-03, states/LIGHT.md "Vetoes overridden later").** Open States' Utah lines
  "override Governor's veto" name no house, so its reader never counted two houses: HB 198 and SB 171 of 2018 (the veto
  override session of April 18, 2018) and HB 11 of 2022 (March 25, 2022) showed vetoed. 2018: 474 laws, 1 veto; 2022:
  478, 0.
- **Held, tabled and voice votes (2026-12-06).** A committee's "Held" or "Tabled" vote keeps the record's tally and says
  so, "Held by the House Judiciary Committee · 11–0" (vote[7] "H"; it was turned round to "Voted down · 0–11"). A floor
  vote recorded 0-0-n is a voice vote ("House/ refuse to concur with Senate amendment 0-0-75", HB 123 of 2026: "House
  floor: 0–0"): result "VP", "House floor: refused to agree to the Senate's changes · by voice vote". Concurrence and
  conference votes name themselves ("passed the conference committee's version · 27–0"): convert.py's `vote_did()`.
- **Special sessions (2026-12-10):** the API has them as it has the general sessions ("2025S1": `special_sessions()` in
  fetch.py, data/ut/2025S1/), and their bills are shown with the year's, labeled (docs/features.md). A two-year Legislature
  numbers them together, and the bills after the number (HB 3001 is the third's), so 2024's are the third and fourth:
  2023S1 (May; 3 bills, 3 laws), 2023S2 (June; 1, 1), 2024S3 (June; 5, 5), 2024S4 (August; 3 laws and SJR 401, an
  amendment for the voters), 2025S1 (October; 17, 17), 2025S2 (December; 3, 3); none in 2026 (by December 10). The API's
  newer layout with no action codes (2024S3) is read by its wording, as 2024's. No members' floor votes (tallies only: the
  Journals aren't on the site, and the vote pages are barred), and no chapter numbers.
