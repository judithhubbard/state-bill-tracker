# Wisconsin

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Wisconsin (started 2026-10-31):** `python3 states/wi/fetch.py` reads docs.legis.wisconsin.gov (see the wi-data-sources
  memory; robots.txt blocks the feeds, so changes are found from the bill lists and the journals, plus a weekly re-read):
  each bill's history, authors and the Legislative Reference Bureau's analysis ("What it does"), the roll calls member by
  member, the committee records, members and committees. The first copy takes about 6-7 hours at a request a second.
  `states/wi/convert.py` reads the history lines ("Read a third time and passed, Ayes 53, Noes 45"; the second house
  "concurred in"; "Report correctly enrolled"; "Report approved by the Governor ... 2023 Wisconsin Act 123", with partial
  vetoes; bills pending at the last floor period "Failed to pass pursuant to Senate Joint Resolution 1"). The lower house
  is the Assembly (`LOWER = "A"`, seats "A:82"). Senate roll calls give names in capitals cut to 14 characters
  (`members_index()`). The last general-business floor period's date is `STATE.dated` (add each session's). The Assembly
  Committee on Rules and the Committee on Senate Organization schedule floor votes. Cities and villages crossing county
  lines are one entry (`towns.py`); towns that share a name carry their county.
- **Committee votes and veto messages (2026-11-22):** committee votes member by member come from the Records of
  Committee Proceedings fetch.py already saved (rocp/<id>.json): `committee_votes()` in convert.py reads each record's
  paragraphs again (`motions()`), keeping the motions on the bill itself ("... that Assembly Bill 1 be recommended for
  passage", "... for concurrence", "... for adoption"; amendments and Joint Finance's budget papers left out), passed or
  failed ("WITHOUT RECOMMENDATION, Ayes 4, Noes 12"). The Senate's executive sessions are mostly "Held by Paper Ballot",
  whose motions read "Moved that Senate Bill 124 be recommended ..." with no mover: fetch.py's `parse_rocp()` read only
  "Moved by ..." before this, so the converter doesn't trust its saved motions. A joint committee (Finance, Tax
  Exemptions) gives one vote per house. The committee's name is today's (from the record's address, "utilities_
  technology_and_tourism"), matched to contacts' committees as the page matches names. Checked on the local copy (Nov 1):
  684 votes on 550 bills of 2025-26, every name tied to a seat, and 1,093 of 1,106 "Report passage recommended ... Ayes
  n, Noes m" history lines matched a vote with that tally (the rest had records the local copy lacked).
  Veto messages: `veto_messages()` in fetch.py reads the "Veto Message" PDF each vetoed bill's page links
  (/document/vetomessages/<year>/AB1.pdf) once into vetoes/<AB1>.txt (pdftotext -layout; an empty file for a scan: 2023-24's
  SB 145 and a few others are scans, read by OCR since 2026-11-22: see below). `veto_message()` in convert.py puts the two columns in order
  (states/letters.py) and keeps the letter from "To the Honorable Members of the ..." to "Respectfully submitted", cut at
  3,500 characters; a partly vetoed law gets it as `kind: "line-item"`. Both show after the next download run (the PDFs
  aren't in the cache yet; the committee votes need only a rebuild).
  Scanned veto messages (2026-11-22, OCR approved by the owner): after the text pass, `veto_messages()` reads each
  message whose .txt is empty once more through states/letters.py's `scanned()` (pdftoppm at 300 dpi, tesseract), into
  vetoes/<SB145>.json ({url, ocr, raw}), at most 6 minutes a run; never read twice. `scanned_message()` in convert.py
  keeps "To the Honorable Members ..." to "Respectfully submitted" (OCR runs both into the paragraph next to them, so
  they're split off first) and marks it `ocr` with the PDF's `url` (the page says it was read from a scan and links the
  original). Which of the 167 messages (72 for 2023-24, 95 for 2025-26 on 2026-11-22) are scans shows only after the
  next run; locally only SB 145 of 2023 (APRN licensure, a one-page Ricoh scan) was checked: word for word against the
  page image (one "I]" for "I", fixed).
- **Committee agendas (2026-11-22):** `agendas()` in states/wi/fetch.py (first in each full run) reads the Legislature's
  committee schedule, https://committeeschedule.legis.wisconsin.gov/ (no robots.txt; the docs site's robots.txt, which
  bars /feed/, doesn't cover it), one page: the address its stub page's script loads,
  `/?StartDate=<today>&CommitteeID=-1&CommItemVisibleName=-1&TopicID=-1&ViewType=listWeek&ReloadCache=True` (about 2 MB),
  which carries every meeting of the biennium as calendar events in its script (`parse_schedule()`: title "Judiciary and
  Public Safety (Senate)", start, classNames with "canceledMtg" when canceled, eItems "SB6; SB25"). Public hearings and
  executive sessions from yesterday to three weeks ahead go into data/wi/<session>/agendas.json ("Senate Judiciary and
  Public Safety", "Assembly Rules", "Joint Finance"; Legislative Council study committees "Joint ..."); `agendas()` in
  convert.py keeps meetings from today on. A failure keeps the last file. Tested 2026-11-22 on the page as served that
  day (840 meetings of 2025-26 listed, 22 canceled left out): 2026-02-02 to 02-23 gave 93 meetings and 283 bills, every
  one matched a record; live, no meetings ahead. Untested: the page in January 2027 (whether StartDate in the new
  biennium lists 2027-28's meetings), and an "eItems" naming a substitute amendment rather than the bill.
- **Next session (2026-11-22):** docs.legis answers 404 for /2027/ (bills, legislators, committees) on 2026-11-22; the
  session is read from January (it convenes January 4, 2027). Its missing list, members and committees don't hold
  Wisconsin back until April 1 (bill pages never read still do), and convert.py's `sessions()` shows it from its first
  bill (past sessions still need over 1,000).
- **Floor calendars (2026-11-22, states/floorcal.py):** no new download. `floor_days()` in convert.py reads each bill's own
  history: "Placed on calendar 2-11-2026 by Committee on Rules" (or "pursuant to Senate Rule 18(1)", "Joint Rule 82") names
  the day the house takes it up, filed a day to a week ahead in the house the line is under. Shown as "On the Senate
  calendar <day>" (`"listed"`): in 2025-26, 94% of Senate and 76% of Assembly placements had a floor vote that day or the
  next; the rest were laid on the table or sent back to Rules. Days from today on. Tested with FLOOR_TODAY=2026-01-01: 357
  bills on 12 calendar days, all records' numbers. (`agendas()` no longer returns nothing when agendas.json is missing.)
- **"What it does" leads with the bill (2026-11-23):** a third of the LRB analyses open with current law ("Under current
  law, ..."), and in most of those "This bill ..." comes third or later. `lead_first()` (states/lead_first.py, shared with
  CO) now moves the first sentence that says what the bill does ("This bill ...", "Under the bill, ...", "Beginning ..., this
  bill requires ...") to the top with the rest of its paragraph and any numbered list it introduces; the background follows
  in its own order, word for word (only the order and, where a paragraph is split, a line break change). It stays put when
  that sentence leans on the background ("This bill eliminates that prohibition.", "expands this definition", "the same",
  "instead", "these", "the program" with nothing saying which), so 14-15% still open with current law (32% and 35%
  before; data_check LOOKs over 5%). On the local copy: 400 of 2,295 analyses of 2023-24 and 481 of 2,424 of 2025-26 reordered; no word added
  or lost. A few issue matches move with the new opening (issues.py reads the first 250 characters like the summary):
  2023-24 +4/-2 "assault"; 2025-26 +8/-2 "assault", -4 "homeless" (e.g. AB 596, AB 597).
  Done in convert.py when texts_<session>.json is written: a rebuild picks it up, no download.
- **Older years' "What it does" (2026-11-29):** states/wi/light.py's `what()` reads each light session's LRB analyses
  (/<year>/related/proposals/ab1, the page fetch.py reads; one request a bill, a second apart, saved one by one in the
  run's LIGHT_KEEP folder, so a session resumes across runs; None, nothing written, while over 1% fail) and words them as
  convert.py does (`lead_first()`), kept as the light records' `what` (600 characters). fetch() still skips them (the
  histories first). 2017's pages have today's shape (13 of 13 sampled parsed, all with an analysis). Measured on 2023-26
  (test/issues/light_recall.py): issue recall with titles only 67%, with the analysis 91%. About 1,850-2,000 requests a
  session: about 45 minutes at this computer's pace, 4-4.5 hours at the 8 seconds a page GitHub's runners saw in
  November. 2015 and 2017 (written): `gh workflow run light-history.yml -f state=wi -f sessions="2015 2017" -f what=true`
  (one run a session, resuming). 2019 and 2021 (not yet written): the plain run reads histories, then analyses.
  On 2026-11-29 the site answered this computer's first dozen requests in 0.4 s, then dropped every TLS connection after
  5 seconds (SSL "unexpected EOF"), still 30 minutes later; GitHub's daily download succeeded that evening. If the
  workflow sees the same, stop and ask the owner (it may be a block).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the first house's "Received from Assembly amended and concurred in as amended, Assembly Amendment 1 adopted" (or the second house's own "Read a third time and concurred in as amended" when that line is missing, SB 134 of 2023-24) with no concurrence in those amendments since; `conf` from a committee of conference (none). 2 in 2023-24, 2 in 2025-26. And "Assembly Substitute Amendment 1 nonconcurred in" no longer reads as concurred (SB 179 of 2025-26). Checked: SB 134 and SB 402 of 2023, SB 179 of 2025.
- **Contacts (2026-11-30):** email, Madison phone and website from the member lists. A member with no website (Kirsch,
  Rivera-Wagner, Taylor in 2025-26) links to their page on docs.legis.wisconsin.gov (/<year>/legislators/<house>/<id>).
- **Identical Assembly and Senate bills as one record (2026-12-01, the owner):** nearly every Wisconsin bill is filed in
  both houses, drafted together by the LRB, and each bill's page names its companion under "See also" (fetch.py's
  `seeAlso`; one link on 93-95% of bills, the companion only: of four bills "relating to: payday loans" in 2023-24, AB 261
  names SB 259 and AB 883 names SB 832). `twins()` in convert.py: states/twins.py's `same_words()` on the relating clause
  ("(FE)" aside; `lower="A"`, as the Assembly's numbers start with A): one Assembly and one Senate bill of one kind, the
  only two with that clause, introduced within 60 days, and (`check`) their pages name each other, their whole official
  titles (the statutes they change) are the same, and their LRB analyses as introduced are the same word for word (quotes,
  spacing, the bill's own number and the fiscal estimate note aside; Legislative Council and JCRAR bills have none, so the
  titles decide). Then the "See also" pairs of a clause three or four bills share, by the same test. Then `choose()`'s rules.
  Counts (local copy, 2026-12-01): 2023-24 1,092 pairs (1,084 + 8 of a shared clause; 12 introduced over 60 days apart;
  8 named pairs refused; 1 left apart by choose()), 2025-26 1,152 (1,124 + 28; 9 apart in time; 12 refused); no pair both
  became law or both vetoed (Wisconsin passes one of the two); none "unlike". Refused because the drafts differ: AB 452 /
  SB 437 of 2023 (different paragraphs of 118.019, a different child sexual abuse prevention requirement), AB 567 / SB 685
  (the Senate's adds juror notices), SB 268 / AB 273 (one also raises cigarette penalties), AB 176 / SB 211, SB 1027 /
  AB 1049 of 2025 (60 days and 90), SB 522 / AB 519 ("permits" and "requires" a guardian ad litem), AB 457 / SB 455, and
  others differing in a word or a quote mark. Measured before the analysis test: every same-clause pair within 60 days
  named each other (1,073 and 1,121), and 22 of 2,263 had analyses that differed. Read: 50 random pairs (25 a session,
  seed 777) against their analyses, titles and sponsors: 50 the same proposal (49 with identical analyses, AJR 112 /
  SJR 109 of 2023 with none and the same title; sponsors of one party, or the same bipartisan group). A
  pair each passing only its own house (AB 621 / SB 589 of 2023-24) stays at "Passed one house" with no "differ" mark
  (data_check's "at stage 2 with both houses' passage and no mark" LOOK lists it).
  Histories are now sorted by day, the page's order kept within a day: about 1% of pages list a line before an earlier
  one ("Public hearing held" 5-2-2023 after a coauthor added 6-8-2023, AB 11 of 2023-24); with half as many records the
  out-of-order check would have failed. No count changed.
- **The money step (2026-12-03, the owner's order of 2026-12-01: budget calendars for Wisconsin and Ohio by early
  February; states/wi/money.py, tracker.html's moneyAhead() and fundStep()):** the rules, read on docs.legis.wisconsin.gov
  (its robots.txt allows /statutes/ and /misc/lfb/): the governor's budget message is due "on or before the last Tuesday
  in January of the odd-numbered year" unless a joint resolution allows a later day (s. 16.45); the budget bill is
  introduced by the Joint Committee on Finance right after it and referred there (s. 16.47(1m)); bills that appropriate
  money, provide revenue or relate to taxation "shall be referred to the joint committee on finance before being passed"
  (s. 13.093(1)); and no bill costing the state more than $10,000 a year "shall be passed by either house until the budget
  bill has passed both houses", unless the governor or Joint Finance recommends it as an emergency bill (s. 16.47(2); 3
  bills in 2023 carried "with emergency statement attached"). The Legislative Fiscal Bureau's Informational Paper 80,
  "State Budget Process" (January 2025): 19 of the last 20 budgets came late by joint resolution (Appendix V: 2019, a new
  governor's first, February 28; 2023 February 15); Joint Finance's agency briefings (March 28-30, 2023) and four public
  hearings around the state (April 5-26), then eleven executive sessions (May 2 to June 22); its first motion in 2023
  deleted 545 items of the governor's budget, among them all 143 "non-fiscal policy items" (191 in 2021-23's budget). What
  the records show, measured by money.py on the finished sessions: bills sent to Joint Finance (at introduction, by a
  committee or by Senate Organization; the budget bills left out): 2023-24 76 sent, 55 became law, 51 of them after the
  budget had passed both houses (June 29, 2023), most in February and March 2024; 2025-26 (counted once it's a finished
  session, January 2027) 81, 54, 49. The line, for a bill in Joint Finance: "Of bills sent to the Joint Committee on
  Finance in 2023–24, 7 in 10 became law, nearly all after the budget passed", with s. 13.093(1) and s. 16.47(2) in its
  tip. The budget's days from the budget bill's history (`budget()`: introduced, each house's passage, both: 2023 Feb 15,
  June 28, June 29; 2025 Feb 18, July 2). Asks (`STATE.fundCal`, odd years, this session's budget only: `sameSession`):
  the governor until the budget bill is introduced (the note cites the last two years' days), then your legislators and
  each house's co-chair of Joint Finance (contacts.py now takes a joint committee's "Co-Chair" as each house's chair: Rep.
  Born, Sen. Marklein; also Audit, Employment Relations, Administrative Rules' Assembly co-chairs), then, once one house
  has passed it, the same people; after it passes, "Now bills that cost money can pass on their own." Not measured: the
  policy ideas of standalone bills put into the budget (the budget names no bills; LFB's budget papers itemize it).

**The law's date (2026-12-06).** Governor's lines are dated by the journal entry, a day or more after the governor acted: "Report approved by the Governor on 12-9-2025. 2025 Wisconsin Act 51" is a line of 12-10-2025 (AB 271). Since 2026-12-06 the presented, approved and vetoed lines take the day their words name (states/named_day.py): 189 records of 2023-24 and 148 of 2025-26 changed (docs/data-traps.md).
- **A committee's failed motion to recommend (2026-12-06).** "Report concurrence by Committee on Universities and Technical
  Colleges, Ayes 2, Noes 3" then "Available for scheduling": the bill goes on, so the vote reads "The Senate Universities
  and Technical Colleges Committee voted not to recommend it · 2–3" (vote[7] "F" and its words), not "Voted down in"
  beside a road showing it through committee (AB 486 of 2025). A joint committee's motion carries or fails as a whole:
  each house's part carries the whole's result.
- **Special sessions (2026-12-10; docs/features.md):** /2025/proposals lists the biennium's parts ("May 2026 Special
  Session", /2025/proposals/my6/; the Senate's text pages /2025/related/proposals/my6_sb1), and `specials()` in fetch.py
  reads each into data/wi/2025-my6/ (one request a run; a session is done 120 days after its bills' last step).
  convert.py's `specials()` shows them, numbered "ABXA1". September 2023: SB 1 (vetoed); AB 1 was never introduced. May
  2026: AB 1 and SB 1, one record (passed the Assembly, refused by the Senate). Sessions with no bill introduced (and
  those called while the houses only convened and adjourned) aren't listed. Extraordinary sessions' bills are numbered with
  the regular ones and not marked.
