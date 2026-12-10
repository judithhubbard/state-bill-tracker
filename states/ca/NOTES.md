# California

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **California (built 2026-10-29):** `python3 states/ca/fetch.py` reads the Legislature's database tables out of its pubinfo
  zips (see the ca-data-sources memory) into data/ca/<session>/ (session = its odd first year); `states/ca/pubinfo.py`
  reads only the wanted files from a remote zip by HTTP range (with curl: the server turns away Python's client), so
  a day's run reads about 11 MB, not 1.2 GB. The daily zip's text files are numbered differently each day, so the
  bill texts (the Legislative Counsel's Digest, `states/ca/texts.py`, cached by version in digests.json) and veto
  messages (vetoes.json) are read from the same zip as the tables. `states/ca/convert.py` decodes the plain-English
  history (each line also says where the bill went: house, Committee/Floor/Desk, committee code) and spells out the
  committee abbreviations; "From committee chair, with author's amendments" is not a committee vote. After a veto the
  history adds "Consideration of Governor's veto pending.", then, months later, "... stricken from file." (or "Stricken
  from file." with "Veto sustained." the same day): no vote was taken (no override vote since 1979), so the row says the
  veto (billfacts.js's `vetoPaper()`, 2026-12-08; docs/data-traps.md). Only regular-session
  AB and SB bills are shown. Joint authors are all primes. Deadlines (`originBy()`, `lastDay()` in states/ca/profile.js)
  were fitted to the 2021-26 floor votes; the governor has 12 days (a 12th day on a weekend or
  holiday moves to the next working day, Art. IV, sec. 10(b)(5)), or 30 days after the first year's last day, or
  until September 30. `states/ca/contacts.py` reads the Senate's senator, committee and leadership pages and the
  Assembly's member-data API; each member carries `dataName`, the name the database uses ("Limón"), to tie votes and
  authors to seats ("S:21", "A:30"). "Where you live" picks a county (`states/ca/towns.py`, run once: the Senate's
  counties PDF and the Assembly's list) and, on the public site, looks up an address with the Census geocoder
  (`STATE.addressLookup`). Earlier sessions are linked by subject and digest (`earlier()`, like Virginia's), never
  spot bills. A new governor takes office January 4, 2027: add them to `GOVERNORS`.
- **The next session's bills (2026-11-22):** the daily zip moves to the new session when it convenes (the first Monday of December of an even year: 2027-28 on 2026-12-07, when bills are first introduced), and `fetch.py` already reads CURRENT + 2's own zip (pubinfo_2027.zip, a 404 until it's published) and saves a daily zip into the folder of the newest session its BILL table names; `load_session()` keeps only rows of its own session (BILL's session column), in case a zip around the switch holds both. 2025-26's copy then comes from pubinfo_2025.zip. No 2027 data on 2026-11-22.
- **Floor calendars (2026-11-22):** the Daily File (DAILY_FILE table, downloaded every run and unread until now: bill,
  file location, item, file date): a bill on a third reading file, concurrence (Assembly) or unfinished business (Senate),
  or the consent calendar's second day can come up that day (`FLOOR_FILES` in convert.py), but bills often wait on the
  third reading file for weeks, so each is "listed": "On the Senate calendar Tue, Aug 25". Second reading, the inactive
  file, held at the desk and governor's vetoes are left out. Only file days from today on (the table has 66,801 rows for
  2025-26). Tested with FLOOR_TODAY=2026-08-17: 1,041 bills on files Aug 17-31, all matched to records.
- **Committee votes' results (2026-11-23):** a committee needs a majority of its members, so a roll call with more ayes than
  noes can fail (AB 273 of 2021: 8-0 with 11 not voting, "(FAIL)"), and a vote to reconsider ("[First] hearing set for ...:
  Failed passage in Committee. Reconsideration granted", BILL_MOTION_TBL) isn't a vote on the bill: both read "Approved by"
  in the History. The converter now gives each such vote its result (vote[7]: "F", "P", "RP"/"RF") from
  BILL_SUMMARY_VOTE's vote_result and the motion's text: about 35-60 failed committee votes and 60-75 reconsiderations a
  session, and 10-40 floor votes that failed with more ayes than noes.
- **Older years' "What it does" (2026-11-29):** the light history's runs read each bill's latest Legislative Counsel's Digest
  (texts.update) and then dropped it; states/light.py now keeps its first 600 characters as the records' `what`
  (states/LIGHT.md). 2015, 2017 and 2019 wait to be written again on GitHub (delete data/ca/light_2015/2017/2019 in git,
  then `gh workflow run light-history.yml -f state=ca`).
- **The suspense file in the bill panel (2026-11-30, notes/budget-and-bills.md's recommendation 2, approved by the owner):**
  states/ca/money.py puts `moneyFacts` in the current session's page (build_data.py, any state with a states/<st>/money.py).
  - `suspense`: each Appropriations Committee's suspense hearing by year (the day it held the most bills "under
    submission"; Assembly bills in the Assembly and Senate bills in the Senate in May, the other house's bills in August:
    2021-05-20/08-26, 2022-05-19/08-11, 2023-05-18/09-01, 2024-05-16/08-15, 2025-05-23/08-29, 2026-05-14/08-13), and of the
    bills placed on each suspense file in the last two sessions, how many it held (2023-26: Assembly 827 of 2,760 of its
    own, 273 of 1,109 Senate bills; Senate 399 of 1,562 of its own, 557 of 1,950 Assembly bills: 25-30%).
  - A bill whose latest suspense line ("Referred to / Placed on APPR. suspense file") has no decision after it, in that
    house's Appropriations Committee: tracker.html's `suspenseStep()` says "It's on the suspense file, decided in one
    vote-only hearing with no testimony. In the last two sessions the committee held 3 in 10 of the bills on it." The
    hearing's day is in the "Next:" line when the committee's hearing list (COMMITTEE_HEARING_TBL) has it, else "It's
    usually in mid-May (May 14 in 2026)". Rows: the chair ("release it from the suspense file" / "hold it on the
    suspense file") and your legislator in that house ("urge the Appropriations Committee to release it" / "... hold it");
    the committee's members aren't asked to vote (the chair and the leaders decide the file). After the hearing the
    history's own lines apply.
  - `fiscal`: bills still before a policy committee (stage 0-2, never in Appropriations) whose latest version is marked
    for a fiscal committee (BILL_VERSION_TBL's fiscal_committee). `aheadLine()` adds one grey line: "If it passes, it goes
    to Appropriations next, which decides most bills that cost money in one hearing in mid-May." Measured: of bills whose
    latest version is marked and that left a committee, 84% went to Appropriations (3,079 of 3,671 in 2023-24; 2,818 of
    3,390 in 2025-26); unmarked, 22-28%. About three quarters of those that went were put on the suspense file, so the
    line says "Appropriations", not "the suspense file". (Example: AB1745 of 2026, in Transportation.)

- **Older years left at the governor's desk, settled (2026-11-30):** 2015-16: SB 492 and SB 1444, recalled from the governor and dropped (the complete bill histories; by hand). states/ca/light.py's settle(), kept in states/ca/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

## The new Legislature's first daily zips (2026-12-02)

pubinfo_daily_Tue.zip of 2026-12-02 (the day after the 2025-26 session ended) is 1.3 MB with only BILL_MOTION,
COMMITTEE_AGENDA and LEGISLATOR tables: no BILL_TBL, so fetch.py's save() failed with KeyError 'BILL_TBL.dat' every run
(the job stays green, the Download step being continue-on-error) and /ca/'s "updated" mark stopped at 2026-12-01. A
daily zip with no bill table now counts as the daily zip having moved on: the session's own pubinfo_2025.zip is read
instead, unless it's older than the daily copy kept (pubinfo_2025.zip of 2026-11-30 05:26 GMT is older than the kept Monday daily of 2026-12-01
05:23, so the daily copy stays). Once the new session's bills are filed (from 2026-12-07) the daily zip holds them and is read as before. The same trap came back
2026-12-07 one step later: the new session's own pubinfo_2027.zip appeared, also without a bill table, and save()
failed on it (the published site's check: CA 19.8 hours old). save() now skips any zip whose bill table has no rows
and the next run looks again.
- **Bills whose text became law inside another bill, measured (2026-12-02; states/ca/folded_text.py; wired the same day, below):** the
  tool compares each dead bill's own new language (existing law and earlier laws taken away) with every same-session law.
  2023-24: 2,569 bills that didn't reach the governor, 1,641 with enough language of their own, 79 matched: 63 budget
  mirrors (a Budget Committee bill matching the other house's trailer bill of the same name, AB 104 -> SB 104) and 16
  others. 2025-26: 2,170, 1,541, 99 matched: 79 mirrors and 20 others. Read by hand: random samples of 30 a session (22
  and 25 mirrors) all right, and every non-mirror match: 2023-24 14 of 16 right and 2 partly (AB 2167 -> SB 1090 took
  only the claim-timing part; SB 512 -> SB 1059 only the local gross-receipts part); 2025-26 20 of 21 right and one
  wrong, SB 555 -> AB 2646 (cost-of-living wording in a workers' compensation section matching a new farmworker wage
  section), now ruled out (an amended section's new words count only in the law's same section): it was the only match
  the fix changed in either session. Right ones include SB 1 -> AB 111 (the student-loan exclusion in a tax trailer),
  SB 826 -> SB 135 (FBI subsequent-arrest notices in the public safety trailer), AB 609 -> AB 130 (the CEQA infill
  exemption in the 2025 housing trailer), AB 27 -> SB 132 (Chiquita Canyon payments), AB 2325 -> AB 126 (bilingual
  teacher pathways in the education trailer), and same bills under another number (AB 612 -> AB 1937, AB 2236 -> SB 1053).
  Misses: at shares of 0.4-0.75 (below MIN_SHARE) there are about a dozen more real ones in 2023-24 (AB 412 -> AB 112,
  AB 1584 -> SB 1323, AB 2514 -> AB 2346, AB 481 and AB 2242 -> SB 1453) mixed with wrong ones (AB 2687 -> SB 1297,
  SB 1252 -> AB 2113), so the threshold stays. Wiring would need: the texts in the download (about 60 MB zipped a session
  by HTTP range, plus the previous session's whole code, about 90 MB and 13 minutes, once a session), the match after
  each new chaptered law, mirrors shown differently or left out (they're the other house's copy, not a bill folded in),
  and a day (the law's chaptering). `sample <year> 30 others` leaves the mirrors out.
- **Wired (2026-12-02, the owner: now, not in summer):** the profile's `part_of_cited()` reads data/ca/folded_<session>.json
  (MIN_SHARE stays 0.75; budget mirrors left out) into states/part_of.py as kind "text", so a dead bill shows "Passed as
  part of AB130" and the law's panel lists it under "Bills that became law inside it", on the law's day (its chaptering).
  Shown: 2023-24 15 (16 matched; SB 950's law is ABX2-1, a special session's bill, which has no page), 2025-26 20.
  data_check's "by source" LOOK counts them as {'text': N}. What runs where (states/ca/fetch.py, every download, the same
  host and its range reads only):
  - The texts: each regular-session AB/SB's latest and introduced versions until it's enrolled, and each chaptered
    version (special sessions' too), parsed into data/ca/<session>/fulltext.json.gz (about 22 MB a session; `.ids` beside
    it). A day's new versions come free with texts.py's read of the latest versions (it now returns the files), so a
    running session adds next to nothing; a first copy (about 6,000 versions, 60 MB zipped) is read in batches until 12
    minutes into the run, the rest on the next runs. When the daily zip the tables came from has been replaced (after a
    session ends), the session's own pubinfo_<session>.zip is read, its files found through its own version table.
  - Existing law, once a session: the previous session's 160,000 code sections and its chaptered bills, as plain text in
    data/ca/<session>/prior_law/ (about 60 MB gzipped; 8,000 sections a piece, so it spreads over runs within the same 12
    minutes; done.json marks it whole). Locally it took 80 s from the measurement's copy; from the server about 13 minutes.
  - The match: only when the session has a chaptered law (read) the last match didn't, or `VERSION` changed, its texts
    are in (at most 1% missing) and existing law is whole, and only in a run's first 15 minutes; about 3 minutes and 2 GB
    a session here (most of it reading existing law again: its shingles aren't kept, 20 million of them). So it runs about
    once per new batch of laws (June's trailer bills, September's signings), not every run.
  - Checked: the rewritten tool gives the same 79 (2023-24) and 99 (2025-26) matches as the measurement, share for share;
    reading 30 versions back from pubinfo_2025.zip gave the same parsed text.

- **Identical Assembly and Senate bills as one record (2026-12-02):** members sometimes introduce the same bill in both
  houses, and the database names no companion. `twins()` in convert.py: states/twins.py's `same_words()` (`lower="A"`) on
  each bill's whole text as introduced: the version's title and operative sections as states/ca/folded_text.py reads them
  out of the pubinfo zip into fulltext.json.gz (the authors, the digest and the bill's number aren't in them). Only
  possible twins are compared, folded_text.py's `possible_twins()`: an AB and an SB whose subject as introduced only the
  two share, introduced within 60 days, "Budget Act of ..." left out (about 95 bills of 2023-24, 72 of 2025-26);
  `needed()` now also reads the introduced version of such a bill when the match doesn't already (a law's or an enrolled
  bill's, role "twin-intro"; `load()` leaves those out of the match). A pair has the same introduced text, the only two
  of the session, and (`check`): neither a placeholder (its latest digest's own "This bill would" sentences, convert.py's
  `_own()`, under 80 characters), nor a Budget Committee's bill (the trailer-bill mirrors, AB 104 and SB 104: one of each
  pair is amended into the law), the same subject now, and their latest digests' own sentences sharing 0.8 of their words;
  never two that both passed both houses when either was amended; then `choose()`.
  - Why the digest test: most identical introduced texts are spot bills, each later amended into something else (2023-24:
    19 identical pairs, 18 refused; AB 35 / SB 25 became a student loan tax exclusion and a candidates' notary rule; AB
    1097 / SB 267, use tax and rent-subsidy credit history; AB 1776 / SB 1413, year-round standard time and a report on
    it, 0.2). Also refused, rightly: AB 88 / SB 67 and AB 224 / SB 62 of 2025 (both bills of each pair passed both houses
    amended: SB 62 for health care service plans, AB 224 for insurers).
  - Pairs (read here 2026-12-02 from GitHub's tables, the other measurement's fulltext copy and the 64 twin-intro versions
    read by range from pubinfo_2023.zip and pubinfo_2025.zip): 2023-24 1, AB 2166 / SB 992 (hair types and textures in
    cosmetology exams; AB 2166 law, SB 992 held in committee; digests 0.97 alike); 2025-26 2, AB 1243 / SB 684 (Polluters
    Pay Climate Superfund Act, both in committee, 0.96) and SB 84 / AB 780 (disability access claims, notice and time to
    correct; SB 84 passed the Senate, 1.0). All three read: the same proposal. GitHub's runs get the same once
    folded_text.py's first copy is in (its fulltext cache, wired today, wasn't in the 2026-12-02 cache yet).

## What changed since it was introduced (2026-12-03; docs/features.md, notes/version-diffs.md section 6)

- **The versions:** BILL_VERSION_TBL names each version (99 introduced, 98, 97 ... each amendment, then enrolled and
  chaptered) and its XML file in the zip. 2025-26: 4,243 regular-session AB/SB, 3,428 amended at least once (81%; New
  York 16%), 9,344 amended versions (Assembly 4,867, Senate 4,477); introduced plus amended versions of amended bills
  about 100 MB zipped (all their versions 136 MB). Enrolled and chaptered versions repeat the last amended text.
- **The marks (checked on 40 random amended bills, 124 amendments, 2026-12-03):** each amended version marks what the
  amendment added (`<?xm-insertion_mark_start?>` ... `_end?>`, italic in print) and struck (`<?xm-deletion_mark
  data="..."?>`, the struck markup escaped inside, whole bill sections too). The introduced, enrolled and chaptered
  versions' marks are against existing law instead. In an amended version they are against the previous version for
  text that was in it, but a code section first brought into the bill is printed with its changes to existing law (AB
  427 of 2025, March 24: section 4996 of the Business and Professions Code, new to the bill, shows "article" struck and
  "chapter" added). So: a bill section is paired with the previous version's (its `id`, else its opening line, else its
  words); the marks are used where its unmarked and struck words are exactly the previous version's text of it (459 of
  474 same-id sections; the rest: an unmarked "councilmember" -> "council member", an unmarked sunset sentence, renumbered
  code sections with unmarked opening lines), else the words are compared as New York's are; a section new to the bill
  is "added". Per amendment: marks 116 of 124, part word by word 3, whole word by word 5 (sections couldn't be paired).
  The marks and a word diff agreed exactly on 352 of 459 sections; elsewhere the marks strike and add whole phrases
  where a word diff finds stray common words (31,475 changed words against 28,235): the marks read like the printed
  bill. A flag change isn't always marked (AB 454, May 12, 2025: urgency added, Urgency flag unmarked): flags and the
  subject are compared with the previous version's own. Words a mark splits ("is" + " at") are joined back.
- **The top line:** committee analyses' "author's amendments" describe amendments proposed, not always taken: not used.
  The other house's floor analysis of the latest version describes that house's amendments in words: the Senate's
  "Unfinished Business" analysis of a Senate bill ("Assembly Amendments rename this bill ...") and the Assembly's
  concurrence analysis, CSA1/CSA2, of an Assembly bill ("Senate Amendments" with one imperative line each: "Delete
  ...", "Extend the deadline from July 1, 2027, to December 31, 2028 ..."). Word files (BILL_ANALYSIS_TBL_<n>.lob, about
  50 KB). 1,671 of the 3,428 amended bills (49%) have one written on their latest version; in 30 read, 29 had the
  paragraph with content (SB 1105's had none); those checked against the versions' marks (SB 955, AB 2015, AB 454,
  SB 1169, AB 2341, SB 1299) say what the marks show. Kept: up to about two sentences (420 characters), the bill's
  number checked in the file's first paragraphs. When the bill was amended in its own house too, the rules' lines stay
  below it.
- **Shares, 120 random amended bills (seed 11, read by range 2026-12-03):** top line from the floor analysis 64,
  every line from the rules 41, rules plus a "Section N changed" line 4, only "Section N changed" 11. Their 347
  amendments: from the marks 311 (90%), partly word by word 24, wholly 12. The download prints these counts each run
  ("top list from: ...; amendments compared by: ...").
- **Hand-checked (2026-12-03), 20 bills against their marked versions:** AB 2656 (spot bill rewritten into an AI
  notice rule, subject and fiscal flag), AB 427 (spot bill to the social work compact), SB 955 (supermarket threshold
  $5M -> $6M, handling-fee dates 2027 -> 2032: the analysis says the same), SB 1299, SB 1350 (urgency clause added),
  AB 2015 (rewritten twice, then a pilot study and a year's delay: the analysis matches), AB 1604, AB 2050, SB 20, AB
  1209 (urgency dropped), AB 454 (2017 -> 2025, then urgency, then "nongame" struck: the analysis says so), AB 1265, SB
  1169 ("eight years" -> "48 months"), SB 1392, AB 2341, SB 1081, AB 1166 (definitions changed), AB 1218, AB 1698, SB
  1116 (sections taken out and put back whole are now one changed section; its merged-with-other-bills sections one
  line). Wrong or weak and left: a bare number swap ("“10” is now “21”") is dropped to the section's line; a number
  written twice ("five million dollars ($5,000,000)") can give two lines in the whole history; a long rewrite lists
  "Section N added (adds section ...)", true but plain.
- **Cost:** a first copy reads about 14,300 files (190 MB) in the zip's order, so neighbors come in one range read;
  locally 324 files in about 100 s, 510 scattered ones in 200 s. Records about 2.2 KB of details a bill gzipped (120 random amended bills; about 7.6 MB for 2025-26): diff
  pieces of 80 KB (`DIFF_GZ`), about 95 files; the shards carry about 70 B a bill. The site had 17,796 files on
  2026-12-03.
- **Sessions:** run() for each session from 2025 whose tables are saved. 2025-26 is final (its own zip), so after its
  first copy nothing more is read; 2027-28's amendments (from March 2027) are read from the daily zip as they come. The
  build shows the records on the current session's page and the one before (2026-12-03, the coordinator: people still
  look up last session's bills when a new one opens): a past page carries each bill's line in its single `more` file and
  the details in its own diff pieces. A session before the current one isn't read or worked out again once its records
  are complete (run()'s `final`, the records' `complete`).

- **Bills rewritten onto another subject (2026-12-09; states/rewrites.py, convert.py's `rewrite_of()`, docs/features.md):**
  the version in force when the first house first passed the bill (BILL_VERSION's subject and date) against each later
  version the other house amended ("Amended Senate"), and the subject now: no content word in common is a rewrite, in the
  committee whose chair's "author's amendments" made it ("" when amended on the floor). "Budget Act of 20xx." spot bills
  filled in as trailer bills aren't marked (136 in 2021-22, 111 in 2023-24, 136 in 2025-26, counted by data_check). 129 in
  2021-22, 134 in 2023-24, 148 in 2025-26 (103 laws), e.g. AB 604 ("Voter registration: residency confirmation." passed 75-1
  -> "Redistricting: congressional districts.", Senate amendments of 2025-08-18, Chapter 96), SB 627 (housing permits ->
  "Law enforcement: masks."), AB 1527 (beer -> tribal gaming compact), AB 686 (cannabis appointees -> deceptive election
  media), SB 630 (film tax credit -> state parks property). Marked though about the same subject: AB 1199 (hospital
  employee identification -> medical staff credentialing), SB 744 (community college credit -> accrediting agencies). Topics
  from the committees it went to or that voted from the rewrite on and the subject now (not the committee it was amended
  in unless that committee then voted on the new text: author's amendments are made wherever the earlier bill sat; AB
  1470's student housing loans became a food-safety bill in the Senate Education Committee).

## Amendments shown as going to the voters (2026-12-02 audit)

- SCA 2 of 2021 (Article 34 repeal) was withdrawn by SCR 157 of 2024, ACA 13 of 2023 taken off the November 2026 ballot by
  ACA 21 of 2026 (the Secretary of State), and ACA 7 of 2025 goes to November 7, 2028, not 2026: ballot_results.json's
  "withdrawn" and "scheduled" entries (the records can't show another measure's action).
- **The Legislature elected November 3, 2026 (checked 2026-12-02):** members take office the first Monday of December,
  December 7, 2026 (Cal. Const. art. IV, sec. 2; balance.py's TAKE_OFFICE_EARLY "mon"). Until now contacts.py wrote
  contacts_<CURRENT>.json (2025, CURRENT = session_of(2026)) from the houses' sites every day, so when the sites switched
  on December 7 the 2025-26 file would have taken the new members: today's legislators right, but 2025-26's sponsors
  and votes tied by seat to whoever holds it now (dataName comes from LEGISLATOR_TBL by seat) and its departed members
  lost. No contacts_2027.json would have existed for build_data.py's seated() before January 1. On 2026-12-02 both
  lists (www.senate.ca.gov/senators, the Assembly's member-data API) still named the 2025-26 members (A:3 and S:10
  vacant), no "elect" anywhere. **Now:** while `elected_2026.json` exists, `main()` reads the two lists first
  (`listed()`, two pages); when each house lists at least 9 in 10 of its elected winners (`stale()`), it builds from the
  sites as before but writes **contacts_2027.json** (dataName from 2027's tables once pubinfo_2027 has them, else the
  2025 file's for the same person); from December 7, if the lists are still old, `sitting()` writes contacts_2027.json
  from the results and the 20 odd-numbered (holdover) senators of contacts_2025.json through states/seated.py's
  merge(): returning members keep their dataName, phones, page and post; members who moved house (Connolly A:12 to
  S:2, Soria A:27 to S:14, Valencia A:68 to S:34) keep nothing of the old office's; every seat gets its own id and
  contact form (lcmspubcontact, by district, so new members have a way to be written to); new members otherwise have a
  name, seat and party. Before December 7 with old lists, contacts_2025.json is refreshed as usual. contacts_2025.json is
  never rewritten after the switch (it keeps 2025-26's members). fetch.py's `legislators()` counts either file fetched
  today as fresh, except one written from the results (then each run reads the two lists again, and switches to the
  sites the day they update). From January 1 (CURRENT = 2027) the usual path writes contacts_2027.json.
  **A seat a list still shows vacant (2026-12-08):** the live 2027 Assembly read 68–11 with "1 vacant": the Assembly's
  member API and its /assemblymembers/32 page still had District 32 as "Vacant, Member" (party "Vacant") the day after
  the new members took office. Not a real vacancy: David Couch (R, Kern County supervisor) ran unopposed for the open
  seat (Stan Ellis didn't run; Kern's final count 84,044 votes, 100%), the December 7 swearing-in lists name him among
  the 20 new Assemblymembers, and no recount, resignation or delay was reported (ad32.asmrc.org is behind a Cloudflare
  challenge, not read). The list simply lags. Since >90% of each house matched, `stale()` passed and `build(2027)` ran
  with no one in A:32. Now `fill_unlisted()` (called after `build(nxt)` in main()) adds any seat in elected(nxt) the
  lists leave out, as `sitting()` does (seated.merge(): name, seat, party, the seat's id and contact form; a returning
  member keeps the last file's details), and the seat drops out of it once the list names a member.
  **The results:** `states/ca/elected.py` (run once by hand) reads Wikipedia's 2026 Assembly and Senate election pages
  ("Summary by district") and Brownstein Hyatt Farber Schreck's "2026 CA Election Results" client alert (a law firm's
  PDF naming the leader or winner of all 100 races), writes `elected_2026.json`. The Secretary of State's results site
  (electionresults.sos.ca.gov) and its api.sos.ca.gov service serve a bot challenge / are not read; the certified
  Statement of Vote (due December 11) wasn't posted on 2026-12-02. The two agree on 91 seats; the alert, written during
  the count, names an early leader who later lost in seven and misspells two (S:2 "Connollly", A:54 "Gonzales"); each is
  settled by a later report in the file's note: A:33 Cerros (CalMatters Nov 19: the GOP Assembly leader unseated), A:36
  Obeso-Martinez (KQED; NBC Palm Springs: Gonzalez conceded), A:66 Seo (Rafu Shimpo Nov 13: 60.2%), A:68 Lopez (Voice of
  OC Nov 13: Penaloza conceded), A:70 Swift (Rafu Shimpo: 51-49; CalMatters), A:72 Kluwe (Q Voice News Nov 25: he declared
  victory, 110,539 to 109,615 by the Orange County Registrar's count with about 2,300 ballots left; Wikipedia 110,558 to
  109,625; Van Der Mark hadn't conceded), A:74 Farias (Voice of OC: "Davies conceded on Nov. 12, congratulating Farias";
  Wikipedia 51.9%). **A:72, the closest seat, should be checked against the Statement of Vote** (due December 11).
  Totals: Assembly 68 D, 12 R (CalMatters: "the 12 Republicans in the Assembly"); Senate 16 D, 4 R of the 20 seats up,
  with the holdovers 32 D, 8 R (CalMatters: Republicans lost nine of 29 seats; LAist: Democrats "likely 100 out of 120").
  30 new members: Assembly 3 Dom Belza (R; vacant seat), 7 Amy Slavensky, 12 Jackie Elward, 27 Brian Pacheco, 31
  Annalisa Perea, 32 David Couch (R), 33 Hipolito Cerros, 34 Charles Hughes (R), 35 Andrae Gonzales, 36 Ida
  Obeso-Martinez, 42 Deborah Klein Lopez, 47 Leila Namvar, 58 Clarissa Cervantes, 65 Ayanna Davis, 66 Paul Seo, 67 Mark
  Pulido, 68 Jessie Lopez, 70 Paula Swift, 72 Chris Kluwe, 74 Sergio Farias; Senate 2 Damon Connolly, 4 Alexandra
  Duarte (R), 10 Scott Sakakihara (vacant seat), 12 Nathan Magsig (R), 14 Esmeralda Soria, 24 Brian Goldsmith, 26 Sara
  Hernandez, 34 Avelino Valencia, 36 Chris Duncan, 40 Mara Elliott (Democrats unless marked). Tested on a copy: the
  fallback file has 120 members, 93 with dataName (the 27 new members get theirs from 2027's tables), leaders Rivas and
  Limón; contacts_audit only warns (25 gone, 3 moved, a new session's file).

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** AB 531 and SB 326 of 2023 (March 2024 Proposition 1, one measure), AB 247 (2024 Proposition 2, school bond), SB 867 (Proposition 4, climate bond), results from the Statements of Vote; SB 417 (November 2026 Proposition 1, housing bond) and SB 42 (Proposition 4, public financing) entered as "scheduled" until the Statement of Vote of December 11, 2026; SB 895 of 2026 (science and health research bond) scheduled for March 7, 2028. Not marked: AB 604 and SB 280 of 2025, statutes that took effect with Proposition 50 (ACA 8, the amendment that was on the ballot), not measures of their own.

- **Hearing video (2026-12-03; states/ca/videos.py, run at the end of fetch.py; convert.py's `videos()`):** the
  Assembly's past events (www.assembly.ca.gov/events/past?page=<n>, about 12 rows a page) and the Senate's media archive
  (www.senate.ca.gov/media-archive?page=<n>, about 100 a page): each row's day, title ("Assembly Utilities and Energy
  Committee", "Senate Floor Session - Part 2") and media page (/media/assembly-utilities-and-energy-committee-20260831).
  Both robots.txt files are Drupal's stock ones (neither page barred). Once a day: pages from the newest until they reach
  what's held (two weeks' overlap), then 60 older pages a run back to December 2020 (data/ca/videos.json; "_back" keeps
  where the backfill stopped: done 2026-12-03, about 2,900 Assembly and 2,400 Senate rows). A bill's roll calls
  (BILL_SUMMARY_VOTE: location code and day) are tied to the committee's recording that day, the floor's to the house's
  "Floor Session", each only when exactly one is listed (a session in parts can't say which has the bill). 2025: of
  6,747 Assembly and 7,111 Senate committee roll calls, 6,706 and 7,031 matched one recording (75 Senate days had two);
  floor 3,880 and 3,677 (123 Assembly days in parts). 2025: 19,576 videos for 3,608 bills; 2023: 20,433; 2021: 18,446.
  Names that don't match the titles (Labor, Public Employment and Retirement; Arts, Entertainment ...; a few dozen roll
  calls) are left out.
- **Fiscal notes (2026-12-03): none shown, on purpose.** California has no separate fiscal note; a bill that costs
  money goes to the Assembly's or Senate's Appropriations Committee, whose staff analysis gives its "Fiscal Effect". Those
  analyses open only from the bill's leginfo Bill Analysis page (billAnalysisClient.xhtml?bill_id=202520260AB1331), which
  "Committee analyses" under What it does already links, so a "What it costs" link would show the same page twice (the
  owner's coordinator, 2026-12-03; a link-only fiscal.py was built and dropped). No headline either: leginfo answers
  scripts (even /robots.txt) with a Cloudflare challenge, so the analyses can't be read.
- **Suspense file votes (2026-12-06).** An Appropriations Committee's "Placed on suspense file" roll call (motion 147718,
  about 1,700 a session) holds the bill there; it read "Approved by the Senate Appropriations Committee · 7–0" (SB 1200 of
  2026, approved on May 14 after its May 4 suspense vote). It carries vote[7] "H" and "Placed on the suspense file" (with
  a short explanation). "Do pass" and "Do pass as amended" are approvals; reconsideration votes (BILL_MOTION's
  "reconsider") are "RP"/"RF"; a failed motion with more ayes than noes "F" (a majority of the committee's members).
- **Extraordinary sessions (2026-12-10; docs/features.md):** their rows are in the same tables (the bill id's ninth digit,
  202320241SBX...: "0" regular, "1", "2"); convert.py's `specials()` shows them as "SBXA2", out of the statistics (`numbered()`),
  with their hearings, Daily File and vetoes under their own numbers. 2023-24: 6 bills in the first (1 law), 9 in the second
  (1); 2025-26: 20 in the first (4). texts.py reads their digests.
