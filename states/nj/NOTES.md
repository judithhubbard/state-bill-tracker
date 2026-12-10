# New Jersey

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **New Jersey, milestone 1 (bills, stages, votes; built 2026-10-27):** `python3 states/nj/fetch.py`
  downloads each session's database and vote files into data/nj/ (not in git yet), and
  `python3 build_data.py --state nj` builds site/nj/<session>.html. `states/nj/convert.py` turns NJ's
  action codes into NY's wording, so the page's plain-language rules work unchanged. A state's How tab
  text is `states/<code>/how.html` (else New York's, in tracker.html); its committee pairings, calendar
  and "passed both houses" line are in its profile.js. Committee agendas come from `C.agendas()`. A
  conditional veto the Legislature hasn't acted on counts as passed both houses while the session runs.
  Legislators (milestone 2, 2026-10-28): `states/nj/contacts.py` (run by fetch.py) writes
  data/nj/contacts_<session>.json from the roster, biography and committee files in NY's shape. Seat ids
  are "S:12", and "A:12a"/"A:12b" for a district's two Assembly members (`seat_ids()` in convert.py, which
  also ties the current session's votes to them). "Where you live" picks a town (`renderTownReps()`, from
  data/nj/district_towns.json, made once by `states/nj/towns.py` from the Apportionment Commission's table);
  a town's district gives its senator and both Assembly members. ROSTER.TXT's Email column is empty, so
  contacts.py reads each legislator's email (`SenX@njleg.org`) and contact form from the Legislature's website
  (`/api/legislatorData/legislatorBio/<Roster Key>`), keeping the last copy's when a request fails; the page shows
  the form as "Contact form" (`formHtml()`). 2022–23's text download lacks MAINBILL, ROSTER, COMMITTEE and SUBJHEADINGS;
  `states/nj/fill2022.py` filled them in once (2026-10-29) and the result, data/nj/DB2022_TEXT.zip, is in git. Earlier
  versions come from LastSessionFullBillNumber (one session back) and OldBillNumber (two back). The governor's veto messages (absolute, conditional, line-item) come from pub.njleg.gov
  (`states/nj/vetoes.py`, run by fetch.py, into data/nj/vetoes_<session>.json); `vetoMemo()` words each kind. What each bill does (the sponsor's statement, the latest committee statement, the fiscal
  estimate's summary) comes from `states/nj/texts.py` (current session; documents already read are kept in
  data/nj/docs_<session>.json); build_data.py's `bill_texts()` writes it to data/<session>-text/<A10>.json in pieces
  of 500 bill numbers (packed into Claude copies), and `whatItDoes()` shows it when a bill is opened. Not done yet: published lists and the "public site" tip; the daily workflow for NJ.
- **Floor calendars (2026-11-22):** the voting sessions' board lists are BAGENDA.TXT's "Session" rows (CommHouse "A" or
  "S"), skipped by the committee reader until now: `agendas()` gives each bill listed ["Senate floor", time, "floor"]
  (states/floorcal.py), a vote set for that day, so the page says "Senate floor vote Thu, Oct 22" and the card asks your
  own legislators to vote; a session AGENDAS.TXT marks canceled drops its whole day. Simple resolutions (AR, SR) left out.
  2026: 13 sessions, 492 bills (posted 1-6 days ahead); 24 are joint or concurrent resolutions that aren't records (the
  same kind the committee agendas already had: the data check's "aren't records' numbers" FAIL was there before). Since
  2026-11-22 `agendas()` keeps only the session's records (`_main_bills()`, the rule load_session() uses: A and S bills,
  ACR and SCR constitutional amendments), so those resolutions (37 of 1,077 in 2026: AJR103, ACR144 ...) are left out.
- **Past sessions' "What it does" (2026-11-25):** texts.py had run only for the current session, so the 2024-25 page (and
  2022, 2020, 2018) had no "What it does" for any bill, the laws signed in January 2026 among them. fetch.py now also runs
  `texts.backfill()` on the past sessions shown, newest first, for at most 15 minutes a run (the job takes about 30 seconds
  otherwise); a session whose documents are all read gets data/nj/texts_<session>.done and isn't read again. The
  DB<year>_TEXT.zip files list each document (BILLWP.TXT) but don't hold their text, so they're read from pub.njleg.gov
  (robots.txt allows all), about 0.27 seconds each: about 45,000 documents for 2018-24 (2024: 12,000), some 15 runs. The
  build reads texts_<session>.json for every session (bill_texts(), outside the finished-session cache), and a new file
  changes the state's build fingerprint.
- **Light history's "What it does" (2026-11-29):** states/nj/light.py's what() reads the sponsor's statement of each
  2014-15 and 2016-17 bill as introduced (texts.py's main() with kinds=("I",): 8,059 and 8,775 "I" documents, identical
  bills read once), into the light files' `what`. Sample (2014, the first 470 bills): issue matches 68 -> 86. Run:
  `gh workflow run light-history.yml -f state=nj -f what=true` (about 45-70 minutes a session locally; allow 2-3 hours a
  session from GitHub; resumes across runs).

- **Older years left at the governor's desk, settled (2026-11-30):** 2014-15: A3981, A3984, A3985 pocket vetoed ("CV PBH NO ACTION" in DB2014, by hand). states/nj/light.py's settle(), kept in states/nj/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Vetoes' days (2026-12-01):** every veto carries the governor's day (keyDates[6]). Absolute and pocket vetoes always
  had it; a conditional veto that ended the bill (the Legislature never accepted the changes, stage 6 once the session is
  over) had none: 19 of 2018-19, 13 of 2020-21, 8 of 2022-23, 7 of 2024-25. load_session() now takes the CV line's day for
  those (a CV still open in a running session, or one followed by the governor's approval, keeps none). Checked: the
  history's AV/PV/CV days and MAINBILL's GovernorDateOfAction agree on every veto (four absolute vetoes on a session's last
  day, S4139 and S4289 of 2018, S914 and A5218 of 2020, have no GovernorAction field; their history dates them). Some
  conditionally vetoed bills were re-passed by one house and died in the other (A557 of 2018, S2961 of 2024): their last
  action is that later line, their veto day the CV's. Counts against the press: Politico New Jersey's first eight months
  (Jan-Aug 2018), 3 absolute and 34 conditional vetoes; the records give 3 and 34. Veto actions by year (absolute /
  conditional, laws later included / pocket): 2018 5/38/0, 2019 6/28/0, 2020 21/22/33, 2021 12/41/0, 2022 5/22/16, 2023
  3/23/0, 2024 2/18/12, 2025 3/24/0, 2026 4/27/14. Veto messages (2026-12-01): vetoes.py now takes each message's folder from the document list (BILLWP.TXT's Document: high
  numbers sit in a catch-all folder, A9999/5218_V1), which found 19 of 37 missing. The other 18 have no "V" document,
  so pub.njleg.gov has none: copied by hand into states/nj/veto_messages_extra.json (each with its source), which
  vetoes.py adds to vetoes_<session>.json without replacing a message the Legislature's file gave. Source: the New
  Jersey State Library's repository (dspace.njstatelib.org, no robots.txt, DSpace 7 REST API; date filter
  `f.dateIssued=[2021-11-08 TO 2021-11-08],equals`): its copies of the governor's "Takes Action on Legislation" releases
  carry the veto statements as PDFs (S415AV.pdf ...; 2021-11-08, 10929/109614, has 9 of them); else the General
  Assembly's Minutes, which print each message returned to the Assembly (A4525 of 2020, Minutes 2020 pp. 1119-1122;
  A4035 of 2022, Minutes 2023 pp. 257-258, a scan that prints no periods: put back by hand). S2019 of 2018 (the FY2019
  budget's line-item veto) has no narrative: its message is the statement of items, page 3 of LIVS2019.pdf (the reasons,
  one per item; pages 1-2, rotated scans, quote the struck language). The repository has the Senate Journal only to
  2020 and the Minutes for 2020, 2021 and 2023; nj.gov's governor pages answer 404 to scripts. 2018 1 (line-item), 2020
  12 absolute, 2022 1 absolute and 3 conditional, 2024 1 conditional: no absolute, conditional or line-item veto of 2018-25 is
  left without its message (pocket vetoes have none).
- **Codes shown raw until 2026-12-01:** "ER" (an emergency resolution letting a bill pass the day it reaches third reading:
  "Emergency resolution adopted: voted on the same day"), "1RAG"/"1RSG" (first reading of a bill back with the governor's
  changes: dropped like other first readings), "SUTC REVIEWED" (the Sales and Use Tax Review Commission), "PUBLIC HEARING"
  (split in two). 271 lines in 2018-25; `decode()` reads them now.

- **Voters' results (2026-12-03, states/nj/ballot_results.json):** all six amendments the site shows as sent to the voters
  have the Division of Elections' official list of each public question (nj.gov/state/elections, "Official General
  Election Results: Public Question"): SCR 110 of 2018-19 (2019 Question 1, approved 76%), ACR 253 (2020 Question 2,
  76%), SCR 183 (2020 Question 1, cannabis, 67%), ACR 188 of 2020-21 (2020 Question 3, redistricting, 58%), SCR 133
  (2021 Question 1, college sports wagering, rejected 43%), SCR 91 (2021 Question 2, games of chance, 64%). No public
  question was on the 2022-2026 general election ballots (the Division's pages for those years list none). The
  Securing Our Children's Future Bond Act (2018 Question 1, approved) is a law of 2018 (S 2293, P.L.2018, c.119), not a
  record marked as sent to the voters, so no result is shown for it.
**Hearing video (2026-12-03; notes/hearing-video-survey.md):** states/nj/videos.py reads the media archive's meeting list per committee once a day (getCommitteeParams), matched to BAGENDA.TXT by committee, day and time; most meetings are sound only ("Audio").


## Speaking up at a hearing (2026-12-03)

Each committee meeting's agenda entry carries the aide's address from COMMITTEE.TXT's Phone column (`{"email": "OLSAideAJU@njleg.org"}`; 52 of 57 committees), and the bill panel shows "Or email the committee". Since 2026-12-03 (the owner: "yes") a meeting whose online Register to Testify form is open links that form instead ("Or sign up for the Dec 10 meeting", "Register ›"): fetch.py's `registrations()` reads the Legislature's Committee Registrations page's own source, www.njleg.gov/api/committeeRegisterToTestify/allRegistrations (one request a run; robots.txt allows all; it lists every open form: `[dates, meetings]`, each meeting's Committee_House, Agenda_Date_Parameter "2026-12-03-10:00:00" and AgendaTypeDescription "Meeting"), into data/nj/registrations.json; `agendas()` matches them to BAGENDA.TXT by committee, day and time and puts `{"reg": "https://www.njleg.gov/live-proceedings/<date>/<code>/Meeting/register-to-testify"}` on the meeting. The form (read in its page script): first and last name, email, phone, organization, the bill, in favor or opposed, and "Do you wish to testify?"; no account. None was open on 2026-12-03 (the list was empty), so it shows from the next meeting that opens one. The email row now drafts the message ("Draft ›", subject "Testimony on <bill>").
- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** S2293 of 2018 (the Securing Our Children's Future Bond Act, 2018 Public Question 1, approved 54.15%) is marked. No other statute or bond act went to the voters from 2018-26 (the 2020 COVID-19 Emergency Bond Act, A4175, never did).

- **The money step (2026-12-03, notes/todo.md item 19(a); states/nj/money.py, tracker.html's moneyAhead() and
  fundStep(), profile.js's `fundCal`):** the rules (2026-27, adopted January 13, 2026): Senate Rule 12:11 ("Any bill which
  appropriates or involves an actual or potential appropriation or increased expenditure of $100,000 or more of State or
  other public funds, shall upon being reported by committee be referred to the Budget and Appropriations Committee");
  General Assembly Rule 10:18a (the same, to Appropriations, a subcommittee or Budget, before second reading). The budget
  message comes on or before the fourth Tuesday in February (N.J.S.A. 52:27B-20; February 28, 2023; February 27, 2024;
  February 25, 2025; a new governor's put off by law to March 10, 2026, S3219/A4073: `fundCal.later`, next in 2030). One
  general appropriation law a year, and no law appropriating money may exceed the revenue the governor certifies (N.J.
  Const. art. VIII, sec. II, para. 2). The Senate Budget and Appropriations and Assembly Budget Committees hold public
  hearings in March and April; the Appropriations Act passed both houses June 30, 2023, June 28, 2024, June 30, 2025, June
  30, 2026 (each signed that day). Measured on each version's own history (2022-25, budget bills aside): versions sent to a
  money committee as the second reference: Assembly 919, 446 laws (189 passed in June); Senate 1,055, 388 (147); sent there
  first: Assembly 116, 86; Senate 326, 111 (many tax cuts). The line for the second reference ("It went on to the Assembly
  Appropriations Committee for a look at its cost. Of bills sent there this way in 2022-25, 5 in 10 became law.") with the
  rule in the tip, and the asks; a bill sent there first gets its line only. Asks: the governor until the budget message,
  then your legislators and the chairs of the Senate Budget and Appropriations and Assembly Budget Committees
  (`fundCal.budgetComms`), then "The 2027 budget passed ...".

- **What changed since it was introduced (2026-12-03; states/nj/version_diffs.py, version_diff.py, states/version_common.py;
  notes/version-diffs.md section 7):** BILLWP.TXT names each bill's reprints (R, RS: _R1, _R2 ...) and committee
  substitutes (ACS/SCS: _U1) with the committee or house and day in the Comment ("ATG 6/1/26 1R", "Senate 5/28/26 3R"),
  and the statement made with each (S, FS: the same first two words of the Comment). Each read once from pub.njleg.gov,
  0.15 s apart, 6 minutes a run for the current session and 4 for the last. A reprint marks each amendment between
  superscript numbers, with what it took out still printed in bold brackets: read() drops those words and keeps the
  version as it reads; the versions are then compared word by word (a substitute has no marks). The statement's
  "COMMITTEE AMENDMENTS:" leads that version's list ("From the Assembly Health Committee's statement."); statements are
  kept as text. 2024-25: 1,177 bills reprinted (1,595 reprints); 2026-27 so far 494; 20 read by hand, 14 with a
  statement's account (substitutes' statements describe the bill, not the change). The bill as introduced is dated by
  MAINBILL's IntroDate (a document's ModDate can be later than its substitute's).
- **Committee votes on bills not reported (2026-12-06).** The committee vote files' BillAction says what the committee
  did: "r/favorably", "r/Aca", "Not rep./Aca" (not reported: A 441 of 2024's 7-2 read "Approved by"), "r w/o rec.":
  the last two carry vote[7] "H" and their words, "Held (not reported) by the ..." and "Sent on without a recommendation
  by the ...".
- **The other bill's votes (2026-12-06).** On a record of identical bills, the votes of the bill that isn't the lead name it
  in History (vote[9], states/twins.py's `of_bill()`): "S 2471: Approved by ...".
- **Substitutions the file words wrong (2026-12-08).** BILLHIST's "SUB BY" (the bill replaced) and "SUB FOR" (the one that
  took its place) each name the other in the Comment, but: both sides can say "SUB BY" (A4046 of 2024, which then passed
  the Senate and became chapter 40, and S3303; A4860 / S2160), a number can be mistyped (S466 of 2018 "SUB FOR S2430" for
  A2430; A4882 "SUB FOR A3474" for S3474; S3581 of 2022 "SUB BY A5156" for A5165: the unrelated bill named was joined
  into the record), and the side that took the place can be silent (A6123 of 2018). load_session() reads a "SUB BY"
  followed by the bill's own passage in that house as "SUB FOR"; a number whose substitution doesn't name the bill back
  becomes the one bill whose substitution that day does; and the silent side gets "SUBSTITUTED FOR" before that day's
  passage, so History never says a record was "Replaced by" its own bill. The document list's Comments can mistype a
  year too (S2438 of 2024's "SJU 5/16/20 1R"): version_diffs.py's `year_fixed()` reads a day before the introduction in
  the first year from it that fits.

## Special sessions (2026-12-10)

None with bills of its own. New Jersey numbers bills through the two-year session; none in its files since 2022 is filed under another session.
