# Oregon

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Oregon (started 2026-10-31):** `python3 states/or/fetch.py` reads the Legislature's OData API
  (https://api.oregonlegislature.gov/odata/odataservice.svc/; see the state-survey-2026-10-31 memory): whole tables per
  regular session ("2025R1") into data/or/<key>/<Table>.json, in a few minutes, every run. The package is named "or", a
  Python keyword: its files load each other with importlib. One session a year (`years: 1`; long in odd years from the
  second Monday of January, short in even years from the first Monday of February). History lines carry their house;
  "Do pass and be referred to Ways and Means" is a referral; "by prior reference" and "X, then Ways and Means" are
  stripped from committee names; "Passed." alone (after a motion) and consent-calendar lines are passages. Floor votes
  belong to a history action (MeasureHistoryId); committee votes are by member (CommitteeVotes). Laws and vetoes match
  the API's ChapterNumber and Vetoed flags. Title: the official "Relating to ..." short title without the stock ";
  declaring an emergency"; the catch line is the one-line summary; "What it does" is the staff digest (tags stripped).
  Bills filed before the session "by order of the President" have no member sponsor: the "at the request of" field names
  who asked. Joint committees (Ways and Means) are listed for both houses. Governor 5 weekdays, or 30 business days after
  adjournment. Separate Senate (30) and House (60) districts by city or county.
- **The next session's bills (2026-11-22):** from November `main()` asks the API once a run for one measure of next year's session (Measures, `$top=1`) and reads its tables, into data/or/<year>R1/, only once one is there (2025's pre-session filed measures were created 2024-12-31; 2027R1 wasn't in LegislativeSessions on 2026-11-22). The fetcher writes no incomplete marker.
- **Veto letters (2026-11-22, read by OCR, the owner's decision):** the Governor's letters are scans on oregon.gov/gov/Documents
  (robots.txt allows it). `veto_letters()` in fetch.py, after the tables: for 2025 on, each vetoed measure's (the
  Measures `Vetoed` flag, or "Governor vetoed" / "Governor signed with line-item veto" in its history) letter under
  SB302_Veto_Letter.pdf or SB-976_Veto_Letter.pdf (both names are used); for 2023, Kotek's letters to the Secretary of
  State are one 21-page scan, 2023_Bill_Letters.pdf (from her 2023-08-04 newsroom post; `COMPILATIONS`), read whole into
  2023R1/vetoes/_letters.json, and `veto_message()` in convert.py picks the letter whose head (down to "Dear ...") names
  the bill (the compilation's signing letters are never shown). Each letter is read once (states/letters.py's
  `scanned()`), two seconds apart, at most 8 minutes a run; a measure found under neither name is asked again weekly
  (vetoes/asked.json). Not found on 2026-11-22: SB 736, SB 875, SB 1047 (2025) and HB 4177 (2026) are under other names
  (the newsroom posts for SB 976 and SB 1047 link "SB-1047_Veto_Letter.pdf", so SB 1047 should be found on its run; the
  data check LOOKs at HB 4177). 2024 had no vetoes; 2022 is Brown's (none). Shown: vetoed bills, and SB 1095 and SB 5506
  of 2023 as line-item vetoes. Quality (SB 302, SB 976, HB 3795 of 2025 and the 2023 compilation, checked against the
  page images): typed letters, word-perfect apart from bullets read as "e" (put back as "•") and specks in the margin
  read as marks (dropped before paragraphs are joined).
- **Floor calendars (2026-11-22):** the OData FloorSessionAgendaItems table (fetch.py now downloads it with the others:
  one more paged request per session a run), each house's order of business for a day: bills on "Third Reading Of ..."
  (and special orders) are set for a vote that day ("Senate floor vote Mon, Feb 16"); "Possible Consideration Of House
  Amendments" (concurrence) may not come up: "listed". First and second readings left out. Day only, no time. 2026R1 had
  1,185 rows (posted a median 2.6 days ahead, the survey says); with FLOOR_TODAY=2026-01-01, 300 third-reading entries and
  23 concurrence entries, every one with a floor action that day or the next.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house amended it after the first passed it (its committee's "Do pass with amendments to the A-Eng. bill. (Printed B-Eng.)", or amendments adopted on its floor) and passed it, with no "concurred in ... amendments and repassed bill" since; `conf` from "refused to concur", conferees, a conference committee's report. 3 in 2023 (3 in conference: HB 2870, SB 473, HB 3242 whose report the Senate failed to adopt), 1 in 2024 (HB 4023), 1 in 2025 (HB 2670, tabled in the House). Checked from MeasureHistoryActions: HB 2870 of 2023, HB 4023 of 2024, HB 2670 of 2025. 0 in 2026 is right (checked 2026-12-03 against MeasureHistoryActions): all 143 bills both houses passed in the short session reached the governor; the 23 the second house amended were each "concurred in ... amendments and repassed" (HB 4021, HB 4035, HB 4041, HB 4082, SB 1515, SB 1556, SB 1570 checked, all laws), and HB 4088, HB 4111, HB 4114 and HB 4148's "Minority Recommendation: Do pass with amendments" were minority reports, not adopted.
- **Identical House and Senate bills as one record (2026-12-02):** committees and members file the same Legislative
  Counsel draft in both houses before the session, and the API names no companion (LCNumber is one per draft; the few
  shared are a bill and its resolution). Summaries alone fall short (the Hawaii work's measure: identical placeholder
  "study" bills, and two appropriations both laws): `twins()` in convert.py is states/twins.py's `same_words()` on each
  measure's whole text as introduced, states/or/twintext.py (run by fetch.py after the veto letters, at most 4 minutes a
  run, two seconds apart): for each possible twin (`possible()`: one House and one Senate measure of one kind whose
  relating clause, catch line and summary as they stand now only the two share; the interim committees' "Requires the X
  to study Y" placeholders left out) the "Introduced" PDF that MeasureDocuments names (olis.oregonlegislature.gov) is read
  once and its words from "Relating to" on hashed (page heads "HB 2164", the draft number "LC 1553" and the boldface note
  left out) into data/or/<session>/twins.json. A pair: the same hash, the only two, introduced within 60 days, and the
  possible-twin key still the same (a bill amended since no longer pairs).
  - Measured 2026-12-02: 50 random possible-twin pairs of 2022-26 (135 in all: 2023 75, 2025 54, 2024 3, 2022 2, 2026 1),
    their introduced PDFs read here: 44 the same text, 5 different (summaries leave out amounts and details: HB 2728 / SB
    555 of 2023, $8,000,000 and $10,000,000; HB 2525 / SB 662 of 2025, a $500 and a $2,000 credit; HB 2739 / SB 284, HJR 6 /
    SJR 30 of 2023; HB 4087 / SB 1554 of 2026, sections 2 to 8 and 2 to 7), one unread. Only the same-text ones pair.
  - Pairs (the texts read here, 99 of 270 possible twins; GitHub's runs read the rest): 2022 2, 2023 22, 2024 1, 2025 18,
    2026 0; about 65 and 45 expected for 2023 and 2025. All read by title: the same proposal (HB 2404 / SB 844 of 2023,
    camping by persons experiencing homelessness; HB 3248 / SB 666 of 2025, abortion restrictions). Every pair so far died
    in committee (a bill that moves is amended, and its summary then differs); HB 3632 / SB 986 of 2023 (the same text,
    one a law) were introduced more than 60 days apart and stay apart.
- **The money step (2026-12-02, the owner's order for the January-March sessions; states/or/money.py, tracker.html's
  moneyAhead() and fundStep()):** the presiding officer may name the Joint Committee on Ways and Means behind a bill's
  policy committee when it's first referred ("Referred to Education with subsequent referral to Ways and Means.", "...,
  then Ways and Means."; House Rule 9.01(3), Senate Rule 8.40(1)) and may rescind it at the committee's request (House
  Rule 9.01(4), Senate Rule 8.40(2); "Subsequent referral to Ways and Means rescinded by order of the Speaker."):
  convert.py's rec["moneyRef"], as Florida's and Hawaii's, and rec["wmSub"], the Ways and Means subcommittee a bill was
  assigned to ("Assigned to Subcommittee On Education."; seven: Capital Construction, Education, General Government, Human
  Services, Natural Resources, Public Safety, Transportation and Economic Development; LFO's Budget Overview, January 2025:
  subcommittees recommend, the full committee votes). Ways and Means is exempt from the committee deadlines (HCR 15 of
  2025, (2)(f)-(i)). Measured by money.py on finished sessions of the same kind (policy bills, the 5000s budget bills left
  out): 2023 420 bills sent to Ways and Means, 103 laws, 94 of the 106 it sent on left it in June; 2025 498 sent, 108 laws
  (the LFO's 2025-27 Budget Highlights: "494 policy bills were referred to the Committee. Of these policy bills, 108 were
  passed out"), 105 of 112 in June; of bills whose referral named it and that got out of their first committee, 208 of 234
  (2023) and 297 of 359 (2025) reached it; assigned to a subcommittee: 99 of 106 and 107 of 113 became law. Short sessions
  (2022, 2024): 183 sent, 87 laws. The page's line: "It's also referred to the Joint Committee on Ways and Means, where
  bills that cost money are weighed. Of bills sent there in 2023–25, 2 in 10 became law, most in the session's last month."
  (the referral share in its tip); in Ways and Means and assigned to a subcommittee: "It was assigned to the Ways and Means
  Subcommittee on Education on Jun 2. Of bills assigned to one in 2023–25, nearly all became law." Funding asks
  (`STATE.fundCal`): the governor's budget by December 1 of the even year (ORS 291.218(2); February 1 under a new governor,
  291.222(4)), then the Ways and Means co-chair of each house and your legislators; the budget bills pass in the last days
  (HB 5006, the omnibus reconciliation bill: June 25, 2023, June 27, 2025). contacts.py now lists a joint committee's own
  co-chair in each house's listing (Ways and Means: Sen. Kate Lieber, Rep. Tawna Sanchez), so the chair row is one person
  (before, "Kate Lieber and Tawna Sanchez" matched no one); the change shows after the next download run.

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** HB 2004 of 2023 (ranked choice voting, Chapter 220, "Referred to the people", never the governor's) was shown as a law: now marked, 2024 Measure 117, rejected 42.3% (the Blue Book's totals from the Secretary of State's abstracts). Its grey line says "Enacted ...; sent to the voters" (no signature in the record).

- **Hearing video (2026-12-03; states/or/videos.py, run by fetch.py; convert.py's `videos()`):** the OData tables have no
  video, but each committee meeting's OLIS page (olis.oregonlegislature.gov/liz/2025R1/Committees/HCCP/2025-03-25-13-00;
  olis has no robots.txt) links its recording, liz/mediaplayer/?clientID=4879615486&eventID=2025031340. videos.py reads
  the page of each past meeting at which CommitteeAgendaItems says a bill was "Heard" ("Heard and Reported Out ...", not
  "Not Heard"): about 1,200 meetings a long session, 200 in a short one; once each (a meeting with no recording yet is
  asked again for two weeks), at most 200 pages or 12 minutes a run (the pages take about 4 seconds; one connection in
  six drops and is tried again), newest session first, into <session>/videos.json. A bill gets the meetings it was heard
  at. Every one of the 330 pages read here (2026-12-03) had a recording: 2026, 714 videos for 235 bills (all but 3
  meetings); 2025, 434 for 238 so far. The whole window (about 3,100 pages) fills over
  about two weeks of runs. Floor sessions aren't linked.

**The law's date (2026-12-06).** "Chapter 65, (2026 Laws): Effective date ..." is the chapter's own line, days after "Governor signed."; it was read as a second signing and its day shown as the law's (every law). Since 2026-12-06 it is kept as written and the law's day is the signing, or "Filed without Governor's signature." (SB 5535 of 2023; the chapter line only when there's neither).
- **Special sessions (2026-12-10):** the OData API names them in LegislativeSessions ("2025S1") and has the same tables
  for each (`special_sessions()` in fetch.py: one request a run for the list; each read every run until five months after
  it began). Their bills are shown with the year's, labeled (docs/features.md): 2024S1 (December 12, 2024: SB 5801, wildfire
  costs, a law) and 2025S1 (August 29 to September 29, 2025: HB 3991 and HB 3992, both laws). None in 2023 or, by
  December 10, 2026.
