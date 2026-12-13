# Louisiana

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Louisiana (built 2026-11-14):** `python3 states/la/fetch.py` reads
  legis.la.gov (no API; see its docstring) into data/la/<year>/; `python3 states/la/contacts.py` (every run; add it to
  states.json's run after fetch.py) builds the contacts; `states/la/towns.py` was run once (Census files; parishes). A page a
  year (`YEARS = 1`): a general session in even years (second Monday of March, 60 legislative days in 85 calendar days) and a
  fiscal session in odd years (second Monday of April, 45 in 60; five non-money bills per member), `session_kind()`
  "general"/"fiscal", labels "2026 general"; `opens()`/`sessionEnds()`/`vetoSession()` (40 days after) in profile.js compute
  them (no `dated`). HB and SB only; constitutional amendments are bills too (the site's ConstAmendments list, which also
  names three whose titles don't say so, HB 666/667 and SB 157 of 2024, or "Constitutional amendment" in the title): two-thirds
  of each house's members, then the voters at the election the bill names (`ballotLine()`), never the governor; they get Act
  numbers ("Becomes Act No. 406." after "presented to the Secretary of State"), kept as a step, no `chapter`, stage 3. Bills
  withdrawn before introduction are left out. `states/la/convert.py` reads each history line (newest first on the page; sorted
  by day, the page's order kept within a day): prefiling with a provisional referral (the introduction is the first-day
  referral), "Read by title, under the rules, referred to the Committee on X" / "Read second time by title and referred to";
  reports "Reported favorably (11-0)" (the House's carry tallies, kept as tally-only committee votes; the Senate's don't),
  "with amendments", "by substitute" (the old bill "Becomes HB 694": `endedNote()` "Replaced by HB 694"), "To be recommitted
  to" + "recommitted to the Committee on Appropriations" (a second committee); "Involuntarily deferred" (voted down, `commFate`
  "defeated"); the Legislative Bureau's review isn't a committee vote; "Recalled from Committee"/"Discharged" go to the floor.
  Passage: the House's "roll called on final passage, yeas 99, nays 0. Finally passed", the Senate's "passed by a vote of 39
  yeas and 0 nays"; "Failed to pass" (51-50 can lose: a majority of the members, 53/20, or two-thirds); "Reconsidered." undoes
  the house's last vote. "Received from the Senate with amendments" means the first house must concur ("Senate amendments
  concurred in" / "Amendments proposed by the House read and concurred in"), or both houses adopt a conference report;
  "Enrolled ..." is passed both houses. Governor: "Sent to the Governor", "Signed by the Governor [with one or more line-item
  vetoes]. Becomes Act No. 1.", "Becomes Act No. 300 without the Governor's signature.", "Vetoed by the Governor." or only
  "Veto message received and read" (trap: SB 89, SB 111, SB 181 of 2025 have no "Vetoed" line, and SB 89's status says
  "Reconsideration - Senate final passage"; the vetoed list decides). Totals match the bill statuses and the vetoed list
  (VetoBills.aspx) bill for bill (`python3 -m states.la.convert`): 2024 787 laws (37 without signature), 27 vetoes, line items
  HB 1, 2, 781, 782, 5 amendments; 2025 510 (56), 15 vetoes, line items HB 2, 460, 463, 6 amendments; 2026 962 (100), 6 vetoes,
  line items HB 1, 2, 312, 10 amendments. Act numbers run 1-792, 1-516, 1-972 with none missing or repeated (laws plus
  amendments). No override is recorded in 2024-26. Votes: floor votes member by member from votes/<doc>.json (YEAS, NAYS,
  ABSENT; matched by house, bill, day and tally; no co-author, amendment or motion votes), else the history's tally (on
  2026-11-14 only 2026's 360 vote PDFs were read: 300 of 2,625 floor votes name anyone). Committee votes member by member from
  2026's cvotes ("Favorably"/"Report with Amendments" with a recorded tally; "Without Objection" has none); "Defer Voluntary"
  adds "Deferred by the X Committee at the author's request" (`heldAction`, `commFate` "held", `heldLabel` "Deferred").
  Names: surnames, "Carter, R." where shared (matched to any given name's initial: "Johnson, T." is C. Travis Johnson),
  accents and suffixes aside ("Galle" is Gallé, Jr.; "Barthelemy" is Barthelemy II), "Mr. Speaker"/"Mr. President"
  (`SPEAKERS`, `PRESIDENTS`), within the house, never a member first elected after the session (members.json "elected");
  members who left are names (2026: Selders S14, Stagni H92, Wright H77, whose seats are vacant). Seats "S:12", "H:71"
  (separate maps, 39 and 105). Authors are tied to seats by their page link's district when the surname matches (Jason
  Hughes's and Julie Emerson's districts have new members), shown by their author name ("Tehmi Chassion"). "What it does" is
  the digest (docs/<doc>.txt): the résumé digest of the bill as passed, else the newest "Digest of HB1 ..." (House
  Legislative Services' for House bills), header and amendment summaries dropped, "Proposed law"/"New law" before "Present
  law"/"Prior law" background, page breaks mid-sentence rejoined, cut after 3,000 characters; on 2026-11-14 only 267 House
  digests of 2026 were downloaded (none for the Senate yet: check the label's "by ..." when they arrive). Titles: the part
  after the subject keyword ("COURTS: ..."), trailing notes (votes needed, fiscal notes, effective dates) dropped; the keyword
  is the summary line and gives topics (`KEYWORD_TOPICS`), with committees (`COMMITTEE_TOPICS`). Local and special bills (a
  "Public Notice" document, not retirement bills) are narrow "place"; APPROPRIATIONS/JUDGMENT bills "person". Earlier years
  linked by the same short title and primary author, never laws or budget bills. Contacts: members' pages (district office
  and phones, email, parishes, party), committees with chairs and vice chairs (ex officio members left out). The House and Senate redesigned the member and House
  committee pages about 2026-12-11 (labels on their own line, the value on the next); fetch.py reads both layouts, and a
  run that reads no phone at all keeps the last copy (2026-12-13: one run had saved 0 phones and no House chairs). Leaders: Senate
  President Cameron Henry (members' pages); the House's pages name no posts, so the Speaker, Phillip DeVillier, is the member
  ex officio on all 16 House committees (Mike Johnson, on 14, is presumably the Speaker Pro Tempore; not shown). Governor
  Jeff Landry (R, since January 8, 2024; John Bel Edwards before): 10 days in session, else 20 after delivery; item vetoes
  on appropriations; override two-thirds of each house's members (26, 70). The governor's contact page, Constituent Services
  phone and mail address are from gov.louisiana.gov/contact-the-governors-office (read by program 2026-11-14, not checked by
  the owner). Places (`towns.py`): cities, towns, villages, Census-designated places and parishes, separate Senate and House
  lists ("Albany town" is a real Louisiana town, not New York leaking in).

- **Veto messages (2026-11-22):** the "HB1194 Veto Message" documents fetch.py already reads (`wanted_docs()`, into
  docs/<id>.txt: scans with an OCR layer) are shown: convert.py's `veto_message()` keeps the letter from "Dear Speaker
  ...:" to "For Louisiana," without the "RECEIVED" stamp's fragments (lines with under three letters), the second page's
  header (its date, "House Bill 1194 Veto Message") and a line-item veto's list of lines struck ("Veto No. 1: Delete
  Lines 1 through 3 on Page 95 of 268"); a line-item veto is `kind: "line-item"` on the law. Checked on HB 1194 and HB 1
  of 2026 (the two the local copy has; the cache has the rest: 31 in 2024, 18 in 2025, 9 in 2026). Needs only a rebuild.
- **Committee agendas (2026-11-22):** `agendas()` in states/la/fetch.py, run after the bills, documents and committees,
  writes data/la/<year>/agendas.json ({"HB165": [["House Committee on Appropriations", "2026-04-27T09:00:00"]]}; next
  year's file too for prefiled bills); convert.py's `agendas()` words the names as the histories do ("House
  Appropriations"). It reads legis.la.gov/legis/ByCmte.aspx (the Committees page's "Upcoming meetings", House, Senate and
  joint, a plain GET; the home page's list needs a postback and isn't used), then each listed meeting's
  Agenda.aspx?m=<id> (HTML: linkTitle "House Committee on Appropriations", lDate "April 27, 2026", lTime "9:00 a.m.",
  lStatus, and the instruments, each linked BillInfo.aspx?i=<instrument id>). Only HB and SB, only when the instrument id
  is that bill's in the year's list.json (so an extraordinary session's HB 1 isn't taken for the regular session's), only
  meetings today to three weeks ahead, not canceled or postponed. legis.la.gov has no robots.txt (404). Tested on saved
  2026 agendas (House Appropriations 4/27/2026 and Transportation 5/11/2026, today set to 2026-04-20: 23 bills, all
  matching records; HR 243 left out) and live on 2026-11-22 (6 interim meetings listed, no bills). Untested live: the
  Senate's agenda pages during a session (same Agenda.aspx template, not seen with bills), and how far ahead meetings are
  listed (House notices are posted about a week ahead under the rules).
- **Summary line (2026-11-23):** the subject keyword ("Capital outlay", "Schools/charter") is the summary line only when it
  says something the title doesn't: when its words appear in order in the title (`repeats()` in states/lead_first.py:
  "Capital outlay" for "Provides for the comprehensive Capital Outlay budget") it's left out, so the panel's "What it
  does" isn't a label repeating the title. 348 of 1,484 bills (2024), 194 of 930 (2025), 349 of 1,776 (2026); no issue or
  trend match changed. Keywords that add a subject ("Property/expropriation" for "Enacts the Louisiana Landowners
  Protection Act") stay, above the digest: putting them after it would need a page change (the summary line always comes
  first). The keyword still gives topics.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** "Received from the Senate with amendments" with no concurrence or conference report adopted by both since (`amended_by`; the house that sent it back last); `conf` from "refused to concur ... conference", conferees and reports. 5 in 2024 (3 in conference), 4 in 2025 (4), 4 in 2026 (4); checked HB 833, SB 47, SB 274 of 2024.
- **Documents that never read (2026-11-30):** 27 of 2026's documents (likely scanned PDFs with no text) were asked for on
  every run and never read; fetch.py's `documents()` now leaves a document alone after three failed reads (its count in
  state.json's "failed"; delete it to retry). Digests, floor votes and committee votes were otherwise complete.

- **Bills about one place (2026-12-01, states/places.py):** 9 more local bills placed, all read: bodies "of"/"in" New Orleans, "Caddo- Bossier Port", the Capital Area Transit System (East Baton Rouge Parish, R.S. 48:1454), "New Roads Public Housing Authority". Left 49: regions with no parishes fixed in law (Acadiana; the Northeast Louisiana Multimodal District, whose parishes are those that join), bodies whose names carry no place, and titles saying "statewide".
- **House floor calendar (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** The House writes the day it takes a bill up into the history, mostly the day before (4-7 days over
  weekends): "Scheduled for floor debate on 03/26/2026.", "Scheduled for concurrence on ...". The bill's latest such day is
  a vote set for that day unless a later line takes it off (recommitted, withdrawn, "returned to the calendar"). No new
  download. Measured on every line, a vote (passed, failed, read a third time, concurred, rejected) in the House that day
  (within 2 days): floor debate 77.9% (82.2%) in 2026, 77.6% (85.0%) in 2025; concurrence 98.4% (99.2%), 92.6% (98.9%); any
  House step that day 95-97%. Replayed with FLOOR_TODAY=2026-03-25: 35 bills. The Senate's Order of the Day PDF
  (legis.la.gov/legisdocs/<session>/sorders/) isn't read.
- **Committee votes by member, finished and widened (2026-12-02; notes/committee-votes-survey.md):** 2026's committee vote
  pages are all read (GitHub's copy: 2,770 of the 2,797 the bill pages link; the other 27 say "considered but no motions
  made", a hearing with no vote, now kept as read instead of counted as failures). 2024's and 2025's bill pages link none.
  `committee_votes()` in convert.py now also keeps, with their result (vote[7] "F"), a committee's roll calls on the bill
  that aren't a report: a motion to report that lost ("Favorably" 8-10, "With Amendments" 5-7, the Senate's "Report
  Favorably" 2-4; one that carried but wasn't the final action was reconsidered and is left out), and a final involuntary
  deferral ("Defer Involuntary", the Senate's "Defer indefinitely" with a roll call), a motion against the bill, turned
  round; and "Without Amendments" reports. Votes on amendments ("Adopt"), substitutes, rules and special orders, and
  voluntary deferrals (the author's request) aren't votes on the bill. A vote page lists only the members recorded (the
  yeas of a unanimous vote), so a unanimous committee vote reads "all members present voted yes". 2026, split committee
  votes naming members: House 168 of 181 (93%; 72 of them failed motions), Senate 45 of 45 (the Senate's few roll calls:
  most of its reports are "Without Objection", with no names: not published). `python3 test/data_check.py la`: 0 FAIL;
  first committees 67% approved, 20 voted down (2026).
- **Senate floor calendar (2026-12-02; fetch.py's `senate_orders()`, convert.py's `agendas()`).** The Senate's Order of
  the Day is a text PDF per session day, made the evening before, named by the day:
  legis.la.gov/legisdocs/26RS/sorders/order%200512.pdf (no robots.txt; no index read). Sections ("House Bills 3rd
  Reading and Final Passage", "... Subject to Call", "Senate Bills Returned from House with Amendments", "House Bills
  Reported by Committee" ...), each a kind and its numbers over one or more lines (`senate_order()`). March to June, each
  run asks for today's and the next three days' not read yet (today's again after 3 hours), into data/la/<year>/
  senate_orders.json. Bills under "... 3rd Reading and Final Passage" are "listed" for that day; "Subject to Call" (held
  by the author), concurrences, second readings and committee reports are left out. Measured on two Orders of 2026 (April
  28 and May 12; read 2026-12-02, 2 requests), against the bills' Senate lines: 3rd reading and final passage 63 of 227
  (28%) that day, 50% by the next day (bills stay on it for days); concurrences 3 of 32 (9%); "Subject to Call" 4 of 66.
- **Identical House and Senate bills (measured 2026-12-02; few, left apart):** the record names no companion (bill pages,
  digests and history lines say nothing of one; "Becomes HB 694" is a committee's substitute in the same house). The
  one-liners are each house's own wording and mostly too general to match on ("Provides relative to hospital service
  districts" is HB 560, HB 865 and SB 144 of 2026): no HB and SB of 2024-26 share a whole title, and only 17, 3 and 14 pairs
  share the one-liner without its keyword and notes, the only two. The 34 pairs' original texts were read (68 PDFs, a
  second apart): with each house's running heads dropped, only 2 are the same text (HB 830 / SB 17 of 2024, tianeptine;
  HB 72 / SB 52 of 2024, financial disclosures); the rest differ in each house's drafting (House Legislative Services'
  "effectiveness" vs. the Senate's "an effective date"), many in substance (HB 444 / SB 343 of 2026, HB 945 / SB 511). Two
  pairs in three years don't pay for reading every candidate's original text, so Louisiana's bills stay one record each.

## Amendments shown as going to the voters (2026-12-02 audit)

- SB 68 of 2026 (Act 38) goes to the April 17, 2027 statewide election (the Act's text); the profile's ballotLine() said
  it had gone once the session ended. ballot_results.json's "scheduled" entry gives the day until the Act texts are read.

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** fetch.py keeps each history row's video links (a fifth cell): a committee's hearing ("APP 4/13 Video", on the referral row) and the day's floor session (only for a roll call on the bill, one-part videos). Bills read before 2026-12-03 have none until read again.

**The law's date (2026-12-06).** "Sent to the Governor by the Secretary of the Senate on 6/5/2025." is printed in a later Journal (June 8, SB 82 of 2025): since 2026-12-06 the line takes the day it names (states/named_day.py): 87, 49 and 17 Senate bills of 2024-26.

## Special sessions (2026-12-10, the owner; docs/features.md, "Special sessions")

- legis.la.gov's session menu (BillSearch.aspx, read once a day into data/la/specials.json) names them "241ES" (2024's
  first extraordinary session): 2023 one (231ES), 2024 three (241ES-243ES), 2025 one (251ES), 2026 none. "23VS" (a veto
  session) isn't one. fetch.py's `specials()` reads each like a regular session into data/la/<241ES>/ (a page's dates are
  all in the session's own year), after the regular sessions, until 60 days after its last step ("finished" in the folder).
  Nothing in it marks Louisiana incomplete.
- convert.py's `specials()` and `load_session()` (states/special.py): shown as "HBXA1", each with its own page's link;
  digests under that number in texts_<year>.json; no links to earlier years. `govDeadline()` gives no date for one.
  `python3 -m states.la.convert` checks them too ("241ES").
- Counts (2026-12-10), Act numbers with none missing and the same laws as the bill statuses, no vetoes: 231ES 2 bills, 2
  laws; 241ES 29, 3; 242ES 38, 22; 243ES 34, 15 laws and 4 amendments to the voters (Acts 1-4: HB 7, SB 1, SB 2, SB 5,
  voted on March 29, 2025: their results aren't in ballot_results.json yet); 251ES 7, 2.

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

Eleven in the light files, each one the site's session menu lists for 2015-22 (none in 2015, 2019 or 2021). Bills / laws:
161ES 151/30, 162ES 83/17, 171ES 9/2, 172ES 13/5, 181ES 38/2, 182ES 57/12, 183ES 14/2 (HB 10, the sales tax, Act 1), 201ES
100/37, 202ES 178/59, 221ES 47/5, 222ES 7/0. The Act numbers run with none missing, but 202ES's Act 10, which is SB 44, a
constitutional amendment. 221ES's HB 1 (the congressional map) is a law over the veto of March 2022, Act 5.
