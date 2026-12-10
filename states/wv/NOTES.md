# West Virginia

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **West Virginia (built 2026-11-13):** `python3 states/wv/fetch.py` reads the Legislature's bill status pages on
  www.wvlegislature.gov (no API; see its docstring) into data/wv/<year>/; `python3 states/wv/contacts.py` (every year; add
  it to states.json's run after fetch.py) builds the contacts; `states/wv/towns.py` was run once. A page a year
  (`YEARS = 1`): one 60-day regular session from the second Wednesday of January, or of February in a year a governor is
  inaugurated (2025, 2029; `opens()`, `sessionEnds()` = day 60 in profile.js, `STATE.dated` for each year's last day).
  Special sessions: the last section below. The lower house is the House of Delegates (`LOWER = "H"`, "Del."). Bills (HB, SB) and
  the joint resolutions (HJR, SJR), which are the constitutional amendments: tagged "const", two-thirds of each house's
  members, then the voters (`amendmentOnce`, `ballotEvenYears`), never the governor (2024 HJR 28 and 2026 SJR 9 passed;
  "Completed legislative action" decides). `states/wv/convert.py` reads each bill's history page (newest first: sorted by
  day, the page's order kept within a day): "To Health and Human Resources then Judiciary" (the plan) plus "To House Health
  and Human Resources" (the referral: the same committee twice); since 2025 the House's committees send bills to their
  subcommittees ("To House Courts", then back "To House Judiciary": `SUBCOMMITTEES`, shown as a step, not a referral);
  reports "Do pass" / "By substitute, do pass" / "Reported do pass" / "Committee substitute reported", "..., but first to
  Finance" (a second committee), "2nd reference dispensed"; "Reported in Com. Sub. for S. B. 50" folds the bill into
  another's substitute (`STATE.endedNote()`, with floor defeats "House rejected" and withdrawals); "Passed House (Roll No.
  93)", "Adopted by Senate"; "Senate requests House to concur" (it changed the bill, or the effective date), "House
  concurred in Senate amendment and passed bill", "... with amendment, passed bill" (changed again), conference reports.
  "Effective from passage (Roll No. 94)" is a separate two-thirds vote on the effective date, not the passage.
  "Completed legislative action" is passed both houses (the completed list agrees bill for bill). A bill both houses
  passed whose last step is one house asking the other to concur reads "In the House, to agree to the Senate's changes"
  (`passedIn` is the house that changed it). The governor's lines appear once per house, the journal copies ("... - House
  Journal") dated days off: the date written in the line decides and the copies are dropped. Laws and vetoes match the
  governor's lists (signed, became law without signature, vetoed) and the completed list bill for bill (`python3 -m
  states.wv.convert`): 2024 271 laws (2 without signature), 8 vetoes, line-item vetoes on SB 200 (the budget); 2025 243
  laws (10 without signature), 6 vetoes standing, line items on HB 2026; 2026 294 laws (10 without signature), 12 vetoes,
  line items on SB 250. Chapters run 1-N with none missing or repeated. SB 369 of 2025 was vetoed during the session,
  amended "to meet the objections of the Governor", passed again by both houses and signed (a law; no veto key date, so
  statistics don't count it as overridden). No veto was overridden in 2024-26; most vetoes come after the session ends,
  and stand. Crossover: the 50th day is the last for a bill to pass its own house, except budget, supplementary
  appropriation and expiring-funds bills (`budget`; `STATE.originDeadline`, checked against 2024-26's votes). Members'
  votes: every passage and repassage roll call member by member from the PDFs' text (House: names under YEAS/NAYS/NOT
  VOTING/EXCUSED; Senate: a Y/N/A/E letter before each surname in capitals, "MR PRESIDENT" as `P.PRESIDENTS[year]`),
  found by house and roll number (votes/house/00093.txt, votes/senate/MM-DD-0019.txt); 2,929 of 2,930 found, every name list
  adding up to its tally. Names are tied to today's members within the house for the current Legislature (2025-26: 87% and
  95% of noes, absences and excusals tied; the rest are members who left, Kump, Pritt, Linville and Flanigan among them,
  who voted through the 2026 session and are off the roster); for 2024 only names that also vote in 2025 (66%), so a
  new member sharing a departed one's surname isn't credited with the old votes. Two current members sharing a surname
  that the rolls once wrote bare: `BARE` (Sen. M. Maynard, Del. B. Ward). A name's initial must match the member's (2024-25's
  "Clark, T" isn't today's only Clark, W.), and a seat two names in one roll call claim is left as names. Seats: "H:62"; "S:5a"/"S:5b" (17 Senate districts
  of two senators, lettered by surname). Sponsors are surnames ("Smith, D.", "Hanshaw (Mr. Speaker)"), tied to today's
  members the same way; others stay as surnames. "What it does" is the drafter's note in the bill's text ("The purpose of
  this bill is ..."), from the newest version that has one ("From the drafter's note in the committee substitute." / "in
  the bill." / "in the bill as introduced." when a later substitute dropped it), cut at a sentence after 3,000 characters
  (HB 4273 of 2024's runs to 45,000); 95-99% of bills have one. Titles are the short titles; the summary is the official
  title's "relating to" clause. Topics from committees (`COMMITTEE_TOPICS`) and the Legislature's subjects
  (`SUBJECT_TOPICS`). About a third of each year's bills authorize agencies' rules ("DEP rule relating to ...",
  "Authorizing ... to promulgate legislative rules"), many folded into one bill per department: kept, but never linked
  across years. Earlier years linked by the same short title and lead sponsor, or the same drafter's note word for word,
  one bill each year, never laws, budget or rule bills (checked 25 by hand: 23 the same bill, 2 the same proposal by
  another sponsor). Contacts: the rosters and member pages (party, district, Capitol office and phone, email, post,
  committees), committees with chairs and vice chairs (the Senate's Confirmations, Enrolled Bills and Interstate
  Cooperation left out); six delegates share three office phones in pairs. Leaders: Speaker Roger Hanshaw, Senate President
  Randy Smith (2024: Craig Blair); the House and half the Senate elected in November 2026 organize in January 2027.
  Governor Patrick Morrisey (R) since January 2025 (Jim Justice before): 5 days (Sundays excepted) in session, 15 days
  (Sundays excepted) after adjournment (the vetoes' dates fit); line-item vetoes and reductions on appropriations; override
  by a majority of each house's members (two-thirds for budget and supplementary appropriation bills). The governor's phone
  ((304) 558-2000, toll-free (888) 438-2731), address and contact form (wv.accessgov.com) are from governor.wv.gov's footer
  (checked by program 2026-11-13, not by the owner). Places (`towns.py`): cities, towns, villages, Census-designated places
  and counties, separate Senate (17) and House (100) lists.
- **Committee agendas (2026-11-22; not yet run against the live site):** `agendas()` in states/wv/fetch.py (every full
  run, after the committees, January to April only; otherwise it writes {}) asks each standing committee's and House
  subcommittee's agenda page for today (/committees/House/house_com_agendas.cfm?Chart=jud&input=November 22, 2026;
  /committees/senate/Senate_com_agendas.cfm?Chart=agr&input=...; the codes are the committee pages committees() saves,
  members/committees/H_jud.html). The page shows the agenda of the day asked for, if there is one (an <h1> "February 18,
  2025, 2:00 P.M.", the location, and a blockquote with the agenda text; the Senate's can repeat the same block), above a
  table of all the committee's other meetings, this year's and past years' ("03/26/2025", "Wednesday, February 11, 2026",
  "Monday February 27, 2023": the link's input is written several ways). Each meeting from yesterday to three weeks ahead
  is read; bills are "HB2043 - Relating to ...", "SB 561 -Relating to ...", "Com. Sub. for H. B. 4001", "HJR 8".
  Committee names from the <h3> ("Senate Agriculture Committee - Agenda" -> "Senate Agriculture"; "House Agriculture,
  Commerce, and Tourism Subcommittee"). About 46 requests a run plus one a meeting. Into data/wv/<this year>/agendas.json;
  `agendas()` in convert.py keeps meetings from today on. www.wvlegislature.gov didn't answer from the owner's computer on
  2026-11-22 (connections timed out for an hour; it was down or unreachable, not refusing), so the parser was written and
  tested on the Internet Archive's copies of two agenda pages (House ACT subcommittee, February 18, 2025: HB2043 and
  HB2060; Senate Agriculture, February 8, 2023: SB561), whose keys match the records; robots.txt allows /committees/
  (fetch.py's docstring, checked 2026-11-09). Check it in the first January run (see the January plan in the report).
- **Floor calendars (2026-11-22; not yet run against the live site):** each house's daily calendar from the Clerks'
  Bulletin Board (states/wv/calendars.py, fetch.py's `floor_calendars()`, convert.py's `floor_days()`): the House's daily
  calendar ("HOUSE CALENDAR", house_calendar_daily.cfm, files /Bulletin_Board/<year>/RS/h_calendar_daily/hdc2025-03-11-28.htm),
  the House's Special Calendar (the Rules Committee's list the House works from; house_calendar_special.cfm, hsc...htm) and
  the Senate's ("SENATE CALENDAR", senate_calendar.cfm, "sdc 03-11.htm"). Each index page lists its house's calendars newest
  first and shows the newest; the next day's is up the afternoon before (archived index pages: Monday's Senate calendar
  listed Friday 2:50 PM, Monday's three by Friday 6 PM). Every full run from January to April reads the three index pages
  and each calendar dated today or later (about 5-8 requests) into data/wv/<year>/floor.json; past days' stay as last read.
  Sections: THIRD READING (the passage vote), SECOND READING (amendments; the vote is the next day), FIRST READING,
  UNFINISHED BUSINESS, SPECIAL ORDER; items "Eng. Com. Sub. for S. B. 196 - Lauren's Law". Calendars after the regular
  session's 60th day are left out: special sessions' are filed in the same folder (hsc2024-05-20-02.htm with HB 102-114,
  "sdc 10-07.htm" with SB 2011-2028), with their own bills. Measured on the Internet Archive's copies of 2024's and 2025's
  calendars (225: 73 Special, 72 House, 80 Senate) against the bills' histories, per bill and day: third reading on the
  Special Calendar was voted that day 543 of 601 times (90.3%; 26 laid over or postponed, 11 sent to the House Calendar or
  Rules, 21 no line that day), on the Senate's 568 of 631 (90.0%; 47 laid over, 15 to Rules); on the House Calendar only
  45 of 127 (35%: bills set aside there wait, and many die). Of the bills that passed on a day whose calendar was read,
  537 of 563 (House) and 565 of 606 (Senate) were on its third reading (the rest mostly moved the same day by suspending
  the rules, near the session's end). The archived copies are mostly the final version of each calendar (saved months
  later), so how often the afternoon-before copy is revised isn't measured; each run reads today's again. So Senate and Special Calendar third readings are a vote set for that day; the House
  Calendar's third readings and every other section are "listed". 2026's format checked on the archived copies there are
  (Senate February 3, House February 16: 12 of 12 third readings voted that day). www.wvlegislature.gov didn't answer from
  the owner's computer on 2026-11-22, so the live index pages are untested: check the January run's "floor calendars: N
  read" line.

- **Likely floor votes (2026-11-22):** no floor calendar is read, so `likely_votes()` in convert.py (states/floorcal.py's
  `likely_from_records()`) gives a bill whose last step is "Read the second time" (then only amendments, "Reported by the
  Clerk" or "On 3rd reading") the next weekday as a "likely" floor day, in the House of Delegates or the Senate (the
  other house once it passed one); "Laid over on ... reading" moves it to the weekday after that line. Replayed over
  2024-26 (2,436 predictions): the vote came that day 89.2%, laid over that day 2.7%, later 4.7%, earlier 2.3% (Saturday
  sessions near the end), never 1.0%. `agendas()` now returns these even when agendas.json is missing.

- **Floor calendars and likely votes together (2026-11-22):** `agendas()` adds the posted calendars first (`floor_days()`); the likely vote from a second reading (`likely_votes()`) is added only for a house's day no posted calendar covers.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the last change one house made after the other passed it (the second house's passage with an amendment adopted there, even when the history has no "requests House to concur" line, as SB 740 of 2024; "Senate requests House to concur"; "concurred with amendment"; amendments adopted before a house "passed it again", HB 5537 of 2026) with no concurrence since (stage 3 waits for "Completed legislative action"); `conf` from "refused to recede ... conference", conferees, reports. 24 in 2024 (8 in conference), 10 in 2025 (1), 23 in 2026 (2); checked HB 4010, HB 5537 of 2026, SB 219 of 2024.
- **Older years' "What it does" (2026-11-29): not done.** The drafters' notes would come from www.wvlegislature.gov's bill
  texts (one request a text version); the site still dropped every connection from the owner's computer on 2026-11-29
  (TLS "unexpected EOF" after 5 seconds; http "empty reply"), so nothing was written or measured there. Measured on
  2023-26 (test/issues/light_recall.py): titles only 70%, with the drafter's note 90%. 2018-2022's light records come from
  Open States (light_bulk.json), whose files have no notes; 2015-2017 aren't written.
- **Identical bills as one record (2026-11-30, the owner: state by state, 49 of 50 read right):** `twins()` in convert.py
  (states/twins.py's same_words() with a check) pairs one House and one Senate bill of the year whose pages name each other
  under "SIMILAR TO" and whose introduced versions' official titles (texts/<bill>.json; "A BILL to amend and reenact
  §19-1-4 ... relating to ...", with the sections, and for appropriations the funds and amounts) are the same word for word,
  the only two, introduced within 60 days of each other. "SIMILAR TO" alone isn't the test (about 270-390 mutual links a
  year; it also links an omnibus rules bill to one rule, and different bills on one subject). A committee substitute can
  make a rule bill its agency's bundle under a new title (SB 31 of 2024, filed as the overdose data rule, became the
  Department of Human Services' rules), so a pair is left apart when either bill's latest version is titled differently
  from its introduced one, unless both latest titles agree. The lead takes the other's list status ("Incorporated into Com.
  Sub. for SB 325") when it has none, for states/part_of.py. On GitHub's copy of 2026-11-30: 2023 174 pairs, 2024 211, 2025
  174, 2026 210 (refused, not mutually linked or retitled: 80, 56, 48, 51); bills 2,355 -> 2,181, 2,615 -> 2,404, 2,515 ->
  2,341, 2,841 -> 2,631; laws and vetoes unchanged; part_of's counts unchanged. Read 2026-11-30: a sample of 50 of 2024-26
  before the retitle test, 49 right (the miss SB 31 / HB 4056 above; HB 5304 / SB 868 of 2026, whose titles say only "the
  appropriations for the fiscal year ending June 30, 2026", checked in the texts: both Section 8's claims, the same
  amounts); with it, a fresh 50 of 2024-26 (seed 12): 50 (agencies' rules, HB 4115 / SB 71 of 2024; supplementary
  appropriations, HB 5293 / SB 831 of 2026; members' bills, HB 5406 / SB 861, DUI lab certification), and 15 of 2023: 15.
  **The older years (2015-22, light history; 2026-12-01): not paired.** Their records keep neither "SIMILAR TO" nor the
  introduced official titles (2018-22: the hook skips the text versions, so a redo wouldn't either; 2015-17: LegiScan's
  records), and the short titles alone find mostly other pairs (7-10 of 26-43 a year are the converter's, 2024-26).
- **Veto messages (2026-12-02):** `states/wv/vetoes.py` reads the letters the Legislature's vetoed list
  (ActionsbyGov.cfm?actype=VETOED, fetch.py's lists/gov_vetoed.html) links in its Message column:
  /Bill_Text_HTML/<year>_SESSIONS/RS/veto_messages/SB158_veto.pdf, once each, into data/wv/vetoes/<year>/ (states/letters.py's
  scanned(): 2024-25's are scans with the office's own text layer, 2026's bare copier scans read by OCR, so the run installs
  tesseract-ocr; the page links each original). Only the reasons: the opening "Pursuant to Section Fourteen, Article VII ...
  I hereby disapprove and return ... with the following objections:" (Section Fifty-One for a budget bill) and the closing
  "As a result of these issues, I hereby disapprove and return ..." are dropped, as is the letterhead's footer. Shown on a
  veto that stands (and on a law passed "notwithstanding the objections", none yet), not on SB 369 of 2025 (vetoed, passed
  again to meet the objections, signed: the letter was about the earlier text). Linked: 2024 8 of 8 vetoes, 2025 6 of 6
  (and SB 369's), 2026 12 of 12; 2023's one veto has none. Budget line-item vetoes have no letter on the list.
- **The members elected in 2026 (2026-12-02):** they took office December 1 (W. Va. Const. art. VI, sec. 3), but the
  House and Senate rosters still listed the 2025-26 members on 2026-12-02 (House 91 R, 9 D). Every year's contacts are
  today's members (above), so the site switches when the rosters do; fetch.py reads them daily from November of an
  election year through January (MEMBER_DAYS), weekly otherwise.
  **Seated from the results meanwhile (2026-12-02, later):** the Secretary of State's 2026 general results aren't
  linked from sos.wv.gov yet ("#"), and its results host, results.enr.clarityelections.com, answers every request (even
  robots.txt) with an AWS WAF challenge (202, x-amzn-waf-action: challenge): not worked around. `states/wv/elected.py`
  (run once by hand, not on GitHub) reads Wikipedia's 2026 House of Delegates and Senate election pages (their results
  tables: incumbent and ticked winner) and WV MetroNews's returns (elections.wvmetronews.com, "Powered by Citynet",
  every precinct in; no robots.txt): each district's candidates, parties and votes. They agree on all 100 House seats
  and 19 Senate races but House 69: Wikipedia's table ticks Jocelyn Blackwell (D) yet calls the seat a "Republican
  hold" and its own summary counts 79-21; MetroNews gives Danny Hamrick (R) 3,254 to 1,875, so Hamrick (`AGREED`).
  Totals: House 79 R, 21 D (MetroNews's and Mountain State Spotlight's stories: Democrats 21, up from 9); Senate 30 R,
  4 D (the 19 races and the 15 holdovers; Wikipedia, MetroNews, Spotlight: four Democrats). The Senate had 17 regular
  races and two for unexpired terms (Districts 3 and 17, to 2028). New members: House 2 Tony Viola, 4 Derek Ennis, 5
  Karen Shuler Stakem (D), 6 Don Dewitt, 8 Steven L. Smith, 9 Kerry G. Murphy, 10 Justin Beanard, 11 Jeff S. Sandy, 12
  Dennis V. Rempel (D), 13 Melissa McCrady, 21 C. D. Caldwell, 24 Steve Williams (D), 27 Ric Griffith (D), 33 Chris
  Tipton, 34 Barry C. Marcum, 35 John Morgan, 39 Samuel Lusk, 48 Mackenzie Holdren, 49 Newt McCutcheon, 50 Matthew
  Anderson (D), 51 Cy Persinger, 58 Marisa Jackson (D), 67 Les Mallow, 69 Danny Hamrick, 70 Shannon Welsh (D), 71 Tim
  McNeely, 73 Frank Sturm, 75 Linda Longstreth (D), 78 Michael Wendell (D), 80 Olivia Miller (D), 82 Eddie Wagoner (D),
  85 Alex D. Bosley, 86 Steven Schetrom, 91 Chris Clagett, 96 Katie Rose, 97 Lucia Valentine (D), 99 Regina Dyer (D),
  100 Jenny Thacker (D) (38); Senate 2 Toby Heaney, 5 DuRon Jackson (D), 8 Lance Wheeler, 13 John Williams (D, from the
  House), 17 Richie Robb (D; Anne Charnock's unexpired term) (5). contacts.py's `seat_elected()` (after the yearly
  files, on GitHub): while fewer than 9 in 10 of the elected House seats are on the roster (`stale()`), `sitting()`
  writes contacts_2027.json from elected_2026.json and each Senate district's other senator from the roster, the two
  lettered by surname (Senate 8: Jeffries is now 8a, Wheeler 8b), through states/seated.py's merge(): returning members
  keep the roster's email, phone, office, page and counties; new members (and John Williams, whose House contacts no
  longer apply) have a name, seat and party only. build_data.py's seated() makes that file today's members from
  December 1. Once the rosters list the new members, the file written from the results is removed (`RESULTS_SOURCE`)
  and every year's contacts are the roster's again, by themselves.
  **The new members' emails, looked for 2026-12-09:** none official yet. The House and Senate rosters still list the
  2025-26 members; the Legislature's directory (legisdocs/publications/info/DIRECTORY_2026.pdf) has no 2027 edition
  (DIRECTORY_2027.pdf and MEMBERSHIP_2027.pdf answer 404); /Contact/capmail.cfm only forwards to the Senate roster;
  home.wvlegislature.gov and house.wvlegislature.gov didn't answer (timeouts). The members' addresses look like
  first.last@wvhouse.gov, but the Legislature doesn't publish that as a rule and uses nicknames (jb.akers@), so none are
  guessed: the 43 new members have no email or form until the rosters switch (expected by the January 13 session).
- **A mistyped year in a history (2026-12-03).** SB 746 of 2023's page has "S To Finance 03/01/03" between rows dated
  03/01/23, so its whole history sat in 2003 (the data check's "bills whose whole history comes before the session").
  `parse()` gives a row dated more than a year from its session the session's year (the governor's lines have their
  own rule, `gov_date()`).

## Special sessions (2026-12-10)

The site files an extraordinary session as the year's "1X", "2X" (`sessiontype=2X` in every address; roll calls under
/legisdocs/2024/2X/votes/). fetch.py's `specials()` reads each like a regular session into data/wv/20242X/: the next one
is asked for each run (one request a year asked; a past year's once, data/wv/specials.json), and one with no step for 60 days
isn't read again. convert.py's adds their bills to the year's (docs/features.md, "Special sessions"). Their laws are the
site's completed lists': 2023 1X (August), 88 bills, 35 laws; 2024 1X (May), 31 bills, 15 laws; 2024 2X (September 30 to
October 8), 89 bills, 37 laws. None in 2025 or 2026 by December. A first download is about 970 requests (16 minutes).
