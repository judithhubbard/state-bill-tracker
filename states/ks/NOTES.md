# Kansas

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Kansas (built 2026-11-13):** `python3 states/ks/fetch.py` reads the
  Legislature's API (kslegislature.gov/api/v1; see its docstring) into data/ks/<first year>/; `python3 states/ks/contacts.py`
  (every run; add it to states.json's run after fetch.py) builds the contacts; `states/ks/towns.py` was run once. A page per
  biennium (`YEARS = 2`; "b2025_26"): each year's session opens the second Monday of January, runs to first adjournment in
  late March or early April, and comes back for the veto session in late April; `STATE.dated` holds each year's first
  adjournment, veto session and last day (from the roll calls' journal days; add each new year's), `STATE.days()` estimates
  a year not listed. House and Senate bills, plus the concurrent resolutions proposing constitutional amendments (long title
  "A PROPOSITION to amend ...": two-thirds of each house's members, then the voters; "Enrolled and presented to Secretary of
  State", never the governor; tagged "const", stage 3: HCR 5004 and SCR 1611 of 2025-26 passed; SCR 1611 named the August 4, 2026 primary:
  `STATE.ballotDates`). Other HCRs/SCRs (Article V
  convention applications, joint rules) and HRs/SRs are left out; their STATUS says "Approved by Governor" though they never
  go to the governor (trap: the status field). `states/ks/convert.py` reads each history line's wording (the action codes
  don't always mean one thing: fa_fabc_925 is "Adopted as amended by required 2/3 Majority", efa_fabc_925 "Substitute
  passed"), sorted by day (the date in the wording when it has one: "Enrolled and presented to Governor on Monday, March 30,
  2026" is entered days later; hearings by the hearing's day once it's past; "Died in Committee" by the journal day, the
  biennium's last). Steps: referral; "Withdrawn from X; Referred to Y" (the API often names Y twice: the referral decides),
  "Withdrawn from Calendar; Referred to ..." (back to committee), "Withdrawn from and referred to Committee of the Whole"
  (to the floor); "Committee Report recommending bill be passed [as amended | and placed on Consent Calendar] by" (no
  committee named: the one it's in) = reported; the Committee of the Whole's "Be passed" on General Orders is a voice
  recommendation, not the passage; "Final Action - Passed [as amended]" (a later day) or "Emergency Final Action - ..." (the
  same day, after "Motion to advance to Emergency Final Action adopted", which the Senate's lines give only as the code
  fa_fabc_912), or "Consent Calendar Passed", is the passage; "Final Action - Not passed" fails. The second house passing it
  "as amended" or as a substitute needs "Concurred with amendments [in conference]" or both houses' "Conference Committee
  Report was adopted" ("agree to disagree" / "not adopted" start over; "Motion to not adopt ... (Bill is killed)"). Lines
  carrying only their code: ccal_rcc_820/850, ccal_faccl_850 (days on the consent calendar), ref_rbc_236/237 and
  cow_jcow_292 (left out); "#ACTION_CODES_UNKNOWN#" (SB 28 of 2024, HB 2106, SB 125, SB 367 of 2025-26, House resolutions)
  has no wording at all and sits among the Committee of the Whole's or a line-item override's steps: left out. Empty lines
  (misc_bs_100) are motions, worded from their roll call's motion when one has one. Governor: "Approved by Governor",
  "... except line item veto of 35a, ..." (a law, `itemVeto`), "Will become law without Governor's signature", "Vetoed by
  Governor", "Motion to override veto prevailed" in each house (both needed), line items overridden one group at a time.
  Laws and vetoes match the API's governor's-actions list bill for bill (`python3 -m states.ks.convert`): 2023 98 laws, 17
  vetoes (8 overridden, 9 stand); 2024 111 laws, 21 vetoes (7 overridden, 14 stand); 2025 129 laws, 19 vetoes, 14 overridden, 5 stand (KHI's and Foulston's
  count); 2026 157 laws, 34 vetoes, 20 overridden, 14 stand. No chapter numbers in the data (laws show no chapter). Votes:
  every roll call on the bill itself (final action, consent calendar, concurrence, conference reports, overrides; not
  amendments, motions or appointments) from votes.json, tied to the bill whose history line has the same action code, house
  and second (several bills' final actions share a minute; trap: a roll call's own bill_no can be wrong or missing: two 2026 Senate line-item override votes on HB 2513
  say HB 2315, a bill never out of committee; HB 2551's House vote of March 14, 2024 has none), dated by that line's journal
  day (after-midnight votes belong to the day before). Members' votes by kpid from votes/<file>.json where downloaded (2025-26:
  317 of 1,342 on 2026-11-13, all by 2026-11-30; 2023-24's detail requests answered 404 until fetch.py named the
  biennium, `?biennium=b2023_24`, 2026-11-30: all 1,110 read by 2026-12-02, every one's members matching its tally and every kpid among the biennium's legislators; the other 111 of the 1,221 listed are on no bill), else tallies alone (shown as everyone voting yes, as in IL and MO). 2 of
  1,518 passages have no roll call in the list (SB 157 and SB 315 of 2025-26). Seats "S:12", "H:71" (separate maps, 40 and 125):
  the biennium's "Active" members, plus a member who left and voted whose seat stayed empty (Dan Goddard, H:7). Sponsors are
  "Senator Titus" / "Representative Carpenter" or committees (most bills): a surname two members share is resolved by the
  member's page's sponsored bills (current biennium only), else left as the surname (Ruiz, Miller, Smith, Williams in
  2023-24). "What it does" is the Legislative Research Department's supplemental note on the latest version
  (notes/<bill>.json): the Brief, then "Background: ...", headings joined to their paragraph, keywords and footnote dropped
  (2025-26: 552 bills; 2023-24: 598, read by 2026-12-02). A bill with no supplemental note (2026-11-22) gets the Division of the Budget's fiscal note instead ("From the Division of the Budget's fiscal note."): fetch.py's `fiscal_notes()` reads the note on the bill's latest version that has one (listed in bill_status.json's associated_documents; the same document viewer), once, after the roll calls, into fnotes/<bill>.json, only once the biennium's list of supplemental notes is there; convert.py's `fiscal_what()` keeps the letter's first paragraph after "... respectfully submitted to your committee." and the next one unless it's about cost. 593 bills of 2025-26 to read (about 20 minutes, over a few runs; checked on HB 2001, 2003, 2008, 2009). Shows after the next download runs. Trap: a conference report often replaces a bill's contents with other
  bills' (HB 2043 of 2025-26: an insurance bill as passed, a property tax law after conference), and the note describes the
  bill before it: after a conference report, a note sharing under a fifth of the final titles' words is dropped (41), the
  rest are labelled as describing the bill before the conference report (109). Titles are the short titles ("Senate Substitute for HB 2004 by Committee
  on ... - ." stripped); the summary is the long title without "AN ACT" and the "amending ... repealing" list. Topics from the
  committees that reported it and each house's last committee (`COMMITTEE_TOPICS`), and title, summary and the note's
  keywords (agency names like "Department of Health and Environment" taken out first). Earlier biennium linked by the same
  short title (six words or more) and first sponsor, never laws. Contacts: members' pages (Topeka office room and phone, home
  phone, email; Amyx and Woodard share the minority leaders' line), committees with chairs, vice chairs and meeting times;
  a past biennium's have emails only. Leaders: Speaker Daniel Hawkins, President Ty Masterson (`LEADERS`; the House elected
  in November 2026 organizes in January 2027). Next Speaker (`LEADERS_NEXT`, from 2027-01-11): Blake Carpenter (R-Derby),
  House Republicans' nominee, 37-29 over Troy Waymaster on 2026-12-07 (Kansas Hospital Association; KSNT). Governor Laura Kelly (D, since January 14, 2019), term-limited: a new governor
  takes office January 11, 2027: add them to `GOVERNORS` and legislatures.json. 10 calendar days, else law without signature
  (no pocket veto); line items on appropriations; override two-thirds of the members (27, 84). governor.ks.gov answers
  automated requests with 403: the phone (785) 296-3232 and address are from general knowledge, unchecked. Places
  (`towns.py`): cities, Census-designated places and counties, separate Senate and House lists.

- **Committee agendas (2026-11-22):** `agendas()` in states/ks/fetch.py reads the API's hearings list
  (`/api/v1/hearings/?biennium=b2027_28&from=<yesterday>&to=<3 weeks ahead>`, JSON, one or two requests a run; built from
  the journal's "Hearing: Tuesday, February 11, 2025, 9:30 AM — Room 548-S" lines, misc_he_200) into
  data/ks/<first year>/agendas.json, `{"HB2001": [["House Education", "2027-01-20T13:30:00"], ...]}` (canceled hearings
  left out; "Senate Select Committee on Veterans Affairs" keeps its own name); `agendas()` in convert.py keeps today's and
  later. Hearings are posted 1 to 9 days ahead (mostly 5-7; 2025-26's history lines). Only bills scheduled for a hearing
  are listed: committees' "final action" (working) meetings aren't in the journal as hearings. Tested 2026-11-22 against
  February 2026's hearings (234 bills on 161 hearings, 233 matching records; HCR 5022, a resolution, isn't kept); between
  sessions the list is empty. A failed read keeps the last file.
- **The next biennium (2026-11-22):** from November 1 (and through January, while the API's /biennia/ doesn't list it), fetch.py asks /api/v1/bill_status/?biennium=b2027_28 for one bill each run (`waiting()`: 0 on 2026-11-22) and reads the biennium like the active one once it lists a bill (prefiled bills, if the API lists them before the session opens January 11, 2027); a biennium with no bills on file is never saved and never holds Kansas back, nor do a new Legislature's member details in its first January. contacts.py writes no contacts for a biennium with fewer than 150 members and no contacts file yet (the page builds without legislators until the API lists them).
- **Working meetings (weekly agendas, 2026-11-22):** the hearings list misses committees' "final action" meetings, which
  only the committees' weekly agendas show. `weekly_agendas()` in states/ks/fetch.py (called by `agendas()` from January to
  May, or whenever the hearings list has any) reads, for each standing committee in the active biennium's committees.json
  (46 in 2025-26, plus active House or Senate special/select ones), its list of weekly agendas, the plain-HTML fragment
  `https://kslegislature.gov/<biennium>/committees/<code>/documents/fragment/?type=weekly` (no robots.txt on the site; no
  key needed), and each agenda PDF from a week before to three weeks ahead,
  `/<biennium>/bills/download/?apn=<biennium>/year2/house/committees/ctte_h_ed_1/agendas/published/ctte_h_ed_1_20260208_wkagenda.pdf`.
  The date in the name is the Sunday after the week (that file holds February 2-6, 2026; the fragment calls it "Feb. 8,
  2026"), so the days are placed by month and day within two weeks of it. The PDFs carry no version header the server
  exposes (no Last-Modified or ETag; a revised agenda, "Revision 4", keeps its name), so a week not yet over is read again
  when its copy is 6 hours old, a past week never (text kept in data/ks/<first year>/wkagendas/). About 46 fragment
  requests plus 10-30 PDFs a run in session, a second apart with the key. Each day reads "Monday, February 2", items at the
  left margin ("Discussion & action on:", "Final action on:", "Hearing on:", "Possible action on bills previously heard",
  "Final action on legislation previously heard"), bills indented ("HB2530 — Enacting ..."), the meeting time at the top
  ("1:30 PM   218-N"); the page footer (the committee assistant, accommodations) is skipped and an item runs on across it.
  Bills under an action item become plain agenda entries, `["House Education", "2026-02-02T13:30:00"]`, in
  weekly_agendas.json beside the hearings' agendas.json (hearings stay from the API); "... previously heard" names no
  bills, so its meeting goes in "meets" and convert.py's `agendas()` gives it, as kind "meets" (the committee meets and the
  bill could come up, as Mississippi's House), to every bill now in that committee that it has heard since the bill's last
  referral (`_HEARD`, from load_session()), unless the bill is on that committee's agenda that day. Tested 2026-11-22 with
  the date set to 2026-02-10 on five committees (House Education, Health and Human Services, Taxation; Senate Judiciary,
  Assessment and Taxation: 30 requests, 25 PDFs): 31 bills for action, 35 "previously heard" meetings (233 bills heard and
  still in committee at the session's end), every bill a record's number. January check: the log's "weekly agendas: N
  bills for action", and that the next biennium's committee codes (b2027_28) are in its committees.json.
- **Floor calendars (2026-11-22):** `floor_calendars()` in states/ks/fetch.py reads `/api/v1/daily-calendars/?biennium=`
  (one or two requests a run; no robots.txt) and downloads each house's daily calendar PDF dated today or later that
  hasn't been read (posted the evening before; a reissue for the same day replaces the older), into
  data/ks/<first year>/floor.json (`{apn: {"house", "when", "bills"}}`, the "CONVENES at" time; a month kept). It keeps
  the bills under Consent Calendar, Final Action, motions to concur or nonconcur, Unfinished Business and General Orders
  above the line (House "(The Line)", Senate "ANTICIPATED END OF DEBATE CALENDAR"); the long list below the line waits,
  often all session, and is left out (counting it, 1-2% of late-March bills had a vote that day). Concurrent resolutions
  only when they're records (the amendments). Shown as "listed": of the 2026 calendars from March 2 to April 10 (44 calendars,
  205 bills, all records), 83% (House) and 87% (Senate) had a floor action that day or the next.
- **Chapters (2026-11-28):** the Secretary of State's session-laws page (sos.ks.gov/publications/session-laws.html, this
  year) and its archive (session-laws-archive.html, 2023 on) list every chapter; fetch.py keeps both in data/ks/ (daily,
  weekly). Each row names its bill four ways with typos in each (2026's chapter 51's file name says HB 2520, its words HB
  2524), so convert.py's chapters() takes the bill most of them name. 2023-24 and 2025-26: every law has one, no chapter
  given to two bills.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** "Passed as amended" or "Passed as substitute" by the second house with no "Concurred with amendments" or conference report adopted by both (`amended_by`); `conf` from "Nonconcurred with amendments; Conference Committee requested", "Motion to accede adopted" and reports. 19 in 2023-24 (17 in conference), 38 in 2025-26 (35); checked HB 2070, HB 2263 of 2023, HB 2312 of 2025.
- **Identical bills as one record (2026-11-30, the owner: state by state, 49 of 50 read right):** `twins()` in convert.py
  (states/twins.py's same_words(), then choose() and merged()) pairs one House and one Senate bill of the biennium (HB with
  SB, HCR with SCR) whose official titles (LONGTITLE, with the statutes amended and repealed; spacing, case and punctuation
  aside) are the same word for word, the only two, introduced within 60 days of each other. A title follows the bill, and
  Kansas makes vehicles: a substitute ("Senate Substitute for Substitute for HB 2060") or a conference committee report can
  carry another bill's contents and title (HB 2060 of 2025 carries SB 285; HB 2335 of 2025, an insurance bill, became SB 18's
  license plate; SB 237's report carried HB 2349's scrap metal bill; SB 318 of 2023 HB 2385's). So a bill with a "Sub"
  version, the substitute prefix, or a conference report (made or adopted) pairs only when both bills' earliest supplemental
  notes share 0.8 of their keywords (HB 2714 / SB 423 of 2023, HB 2057 / SB 105 of 2025); without a note it stays apart.
  2023-24: 99 pairs (8 introduced more than 60 days apart, 9 refused as possible vehicles, 1 left apart by choose()); 2025-26:
  71 (8, 8, 0); bills 1,427 -> 1,328 and 1,367 -> 1,296; laws (209, 286) and vetoes (23, 19) unchanged: no pair both became
  law or both vetoed; the odds of becoming law 14.7% -> 15.8% and 21.3% -> 22.4%. A fresh sample of 50 read 2026-11-30 (25 a
  biennium: the 2 note-rescued pairs, the widest gaps, the least alike short titles, then random; scratchpad sample.py, seed
  11): 50 the same proposal (agency bills filed by both committees, HB 2048 / SB 27 of 2025, whose note says "A companion
  bill, SB 27"; members' bills, HB 2690 / SB 444 of 2026; the supplemental appropriations HB 2082 / SB 68; amendments
  HCR 5004 / SCR 1608). The notes' own "[Note: A companion bill, ...]" lines (24 in the notes on disk) name 6 of these pairs;
  the others they name have titles amended apart and stay two records.
  **The notes' companion lines (2026-11-30, the owner: each read):** `companions()` in convert.py, after same_words(), also
  joins a pair a supplemental note names ("[Note: A companion bill, SB 120, ...]", either bill's note) when the smaller of
  the two records' words (title and summary) is at least 0.8 in the other's, then choose()'s rules. The test matters: most
  named pairs are an agency's bills filed in both houses one of which later became a vehicle for something else (SB 22 of
  2025, filed as HB 2042's hazardous waste fees, became a title insurance bill; SB 21, SB 23, SB 24, SB 82, SB 126 the same),
  sharing under 0.3 of their words. On GitHub's copy of 2026-11-30 (with 2023-24's notes, 44 naming a companion, and
  2025-26's, 24): 7 more pairs, all read right: HB 2103 / SB 23 (KPERS alternative investments), HB 2485 / SB 386 (school
  enrollment), HB 2533 / SB 356 (insurance examinations; SB 356 grew by amendment), SB 462 / HB 2679 (commercial driver's
  license test waiver) of 2023-24; HB 2160 / SB 120 (municipal whistleblower act), HB 2223 / SB 291 (optometry, 31 days apart
  and a conference report with no note on SB 291), SB 42 / HB 2047 (online insurance verification) of 2025-26. Three named
  pairs are left apart by choose(), one signed and one vetoed (HB 2094 / SB 26, HB 2285 / SB 119, HB 2304 / SB 116 of 2023).
  With them: 2023-24 107 pairs (103 by title on this copy, which has 2023's notes for the vehicle test), bills 1,324 -> 1,320;
  2025-26 73 (70), 1,297 -> 1,294; laws and vetoes unchanged. data_check's twins line shows "named by notes".
- **Veto messages (2026-12-02):** `states/ks/vetoes.py` reads the governor's messages from the Secretary of State's Session
  Laws pages (sos.ks.gov; robots.txt bars only /api/, /ent/ and old Register volumes): the two index pages fetch.py already
  keeps (session-laws.html daily, session-laws-archive.html weekly) list "Governor's Message Regarding" rows, each one clean
  HTML page (sessionlaws/2025/Message-15-HB-2291.html; 2026's "Messages-"), read once into data/ks/vetoes/<year>/, a request
  every 2 seconds. 112 messages (2023 21, 2024 27, 2025 27, 2026 37): whole vetoes, line-item vetoes of the budget and
  bills let become law without the signature ("I am letting ... become law without my signature": 13, not shown: the panel
  has no place for them). The bill is the one the closing sentence names ("I hereby veto Senate Bill 24"): 2025's
  Message-27-SB-27 is SB 24's veto though its file name, link and heading all say SB 27. Only the reasons are kept (the
  act's title, "Message to the Legislature", the closing "Therefore, under Article 2, Section 14(a) ... I hereby veto ...",
  the signature and date dropped). convert.py's `veto_messages()` puts a message on every veto (shown on a veto that stands
  and, "Became law over Governor Kelly's veto", on an override) and on each law with a line-item veto. Coverage, from the
  index against the records: vetoes 2023 17 of 17, 2024 21 of 21, 2025 19 of 19, 2026 34 of 34; line-item vetoes 3, 3, 1, 1
  of the same. (Checked locally with 8 of the pages; GitHub's run reads the rest.)

## Amendments shown as going to the voters (2026-12-02 audit)

- HCR 5004 of 2025, approved by the voters in November 2026, showed "Died in committee": its companion SCR 1608's
  end-of-session line was the paired record's latest step. states/twins.py's `left_behind()` drops it (and a companion's
  steps after the lead's last day) once the lead has passed both houses.

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** the hearings API's `streaming` (the room's live Sliq page): "Livestream" only, no archive; the room from its location.

**Bills that became law inside a larger bill (2026-12-03; docs/features.md "Bills that passed inside a larger bill").**
The Legislative Research Department's supplemental note on a law names the bills a committee put into it ("The Senate
Committee on Federal and State Affairs inserted the contents of SB 234 into HB 2313 while retaining the contents of HB
2313", "recommended a substitute bill incorporating the provisions of SB 285", "amended the bill to add the provisions of
SB 106 ... and SB 200 ...", "(amended provisions of SB 177)"): states/ks/folded.py, the profile's `part_of_cited()`. Only
the note on the version just before "Enrolled", and only a law with no conference committee report adopted
(`ccac_om_832`): a conference often rewrites the bill, and its brief isn't among the notes. Sentences about what a bill
"would have" done, testimony, companions, similar bills, removed contents or "subsequently" (HB 2274's own provisions
"subsequently inserted into the conference committee report for HB 2280") aren't read. 2025-26: 13 named, 12 marked
(HB 2651 was itself vetoed: not a bill that stopped), each read against the law's enacted title (SB 520 -> HB 2018, SB
285 -> HB 2060, SB 527 -> HB 2099, SB 106 and SB 200 -> HB 2274, SB 302 -> HB 2299, SB 234 -> HB 2313, SB 436 -> HB 2571,
HB 2614 -> HB 2613, HB 2426 -> SB 244, HB 2243 -> SB 408, HB 2270 -> SB 51: all right). 2023-24's notes: 8 marked.
**Laws that went to conference (2026-12-10):** the Research Department's conference committee report brief says which
bills the conference put in ("agreed to add the contents of HB 2018 ... and to add the contents of SB 231"), in its
"Conference Committee Action" section. bill_status.json links each report's brief (conference_committee_reports' `brief`);
the PDF answers plainly at /<biennium>/bills/download/?apn=... (no robots.txt; klrd.gov, whose robots.txt allows it, lists
the same files; kslegresearch.org's bars every program: not read). fetch.py's `briefs()` reads the last report's brief of
each law once (126 for 2025-26), keeping that section only; folded.py's `added()` reads it.
A bill whose title no longer matches the law's is left out (`still_about()`: five were gutted and replaced after the
conference took their contents, such as HB 2412, SB 231 and HB 2515). 2025-26: 12 -> 78 bills marked. 18 sampled
against the law's enrolled text: 17 right (SB 431 -> HB 2068, HB 2605 -> SB 321, SB 454 -> HB 2413 ...); the 18th, HB 2587
(its contents did go into HB 2250, then it became a driver's license bill the governor vetoed), isn't marked, since it
reached the governor. 2023-24's records list no briefs (only the reports' own text, which names no bills), and the Summary
of Legislation names none either: those laws' bills can't be found this way.

- **Vetoes overridden later (2026-12-03, states/LIGHT.md "Vetoes overridden later").** The light files showed overridden
  bills as vetoes: 2015-16 SB 117 and SB 280 (LegiScan: no override event), 2017-18 SB 30, 2021-22 SB 50, HB 2183,
  HB 2332, HB 2166, HB 2058, SB 355, HB 2448, HB 2252 and HB 2387 (Open States). Laws / vetoes now 2015-16 217 / 2,
  2017-18 222 / 3, 2021-22 216 / 12. The full sessions (2023-26) read override votes in each house already.
- **Special sessions (2026-12-10; docs/features.md):** the API has none of them (its 2023-24 bills are the regular sessions');
  each has its own copy of the site, plain HTML (www.kslegislature.gov/li_2024s/b2023_24/measures/...). `specials()` in
  fetch.py asks for it weekly (once for a past year) and saves its bills, roll calls and supplemental notes in
  data/ks/2023-s1/ in the API's shape; convert.py's `specials()` shows them, with no Session Laws chapter. 2024's (June 18):
  12 bills, two laws (SB 1, taxes; HB 2001, STAR bonds).

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

2016's (June, school funding) is in the light file, from the site's own copy (/li_2016s/): 9 bills and amendments, one law
(HB 2001). 2020's and 2021's pages are gone from the site (404): Open States has them.
