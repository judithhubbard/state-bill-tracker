# Massachusetts

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Massachusetts (started 2026-10-31):** `python3 states/ma/fetch.py` reads the General Court's API
  (https://malegislature.gov/api/; see the ma-data-sources memory): each two-year General Court's document list (2025 is the
  194th), each bill's history (one request per bill, three at a time; a finished court's are read once, the current one's
  again when active), the Senate's roll calls, members (`contacts.py`, run by fetch.py; past courts' members for names in
  roll calls) and the session laws. Only bills and resolves are shown (not orders, study orders or constitutional
  proposals). A committee's new draft has a new number ("Accompanied a new draft, see H4321"), and a conference report is
  a new bill ("Reported, in part, by H4040"): `load_session()` follows the chain, and the record takes the newest number
  with the others as earlier numbers; the governor's amended sections that come back as bills ("see H4051 for section
  15") join the law's record. Laws come from the session laws file (`laws_<year>.json`, by OriginBill), since some
  histories stop before the signing. A study order ends a bill in committee (`STATE.heldAction`, "Sent to study").
  "Passed to be engrossed" is a house passing it; "Enacted ... laid before the Governor" sends it. Committees are almost
  all joint; House Steering, Policy and Scheduling decides which bills reach the House floor; the Committee on Bills in
  the Third Reading counts as the floor. Formal sessions end July 31 of the second year (`formalEnds()`), informal ones
  when the court ends. Governor 10 days. No summaries in the data ("What it does" is a lead quoted from the bill's text
  since 2026-11-22, below); Senate and (since
  2026-11-22, below) House votes by member. Earlier courts linked by identical title (`earlier()`). Cities and towns (351) by district.
- **Passed both houses (2026-11-19):** only when the branches agree on one text: the second branch passed it unamended,
  or the first concurred in its amendment (the last word, not "NON-concurred" or "concurred ... with a further
  amendment"), or, after "Committee of conference appointed", both accepted the report (`agreed()`); or it was enacted.
  A changed title alone isn't an amendment (about 300 bills went from "Read third (title changed) and passed" straight to
  enactment). Bills each branch passed in its own version are stage 2, "In conference: each house passed its own version"
  or "Passed each house in a different version". Found by the pre-launch check: H5576, S2619 and 11 more of 2025-26 in
  conference; H1999, H4049, S2922 of 2023-24 amended by the second branch and never concurred in.
- **Dates after the file was read (2026-11-21):** the histories of H4716, H4721, H5685 and S3097 (chapters 261-264 of
  2026) say "Signed by the Governor" on 2026-11-30; the session laws, first also "Nov 30 2026", now say October 30. A
  history line dated after its bill's file was read takes the law's date for a signing, else the read day (`read_day` in
  `load_session()`); the session laws' own future dates were already capped the same way.
- **The signing line on the session laws' day (2026-12-08):** a history's "Signed by the Governor, Chapter N" is the
  clerk's entry, sometimes a day or more off the Act's "Approved by the Governor, <day>" (H2258 of 2025-26, chapter 47:
  March 16 at 15:17 where chapters 44-46 say March 25 at 15:17; H1024's chapter 62 the 19th for the 18th; S23's chapter
  63 before its enactment; 17 laws of 2023-24, 14 of 2025-26). The law's date was already the session laws'; the signing
  step in History now is too, for the bill whose chapter it is. A committee vote filed under an earlier draft names it
  (vote[9], twins.py's `of_bill()`: H4227's "H4010: Approved by the Senate Committee on Ways and Means").
- **Committee hearings (2026-11-22):** `hearings()` in states/ma/fetch.py, run last, writes data/ma/<session>/agendas.json
  ({"H892": [["Joint Environment and Natural Resources", "2025-10-21T13:00:00"]]}), which convert.py's `agendas()`
  returns as it is. The API's /api/Hearings lists every hearing's id only (about 4,300, no dates); /api/Hearings/<id>
  gives the host committee ("Joint Committee on Housing" -> "Joint Housing"; HearingHost's GeneralCourtNumber picks the
  session), Status ("Confirmed", "Completed", "Canceled"; a moved hearing keeps its id, with the old date under
  RescheduledHearing), StartTime and the bills on its agenda (HearingAgendas' DocumentsInAgenda, BillNumber "H892").
  Each hearing read is kept in data/ma/hearings.json ({"floor", "hearings"}); a run reads the ids not yet kept from the
  floor up (the first run's newest 150, since ids rise as hearings are posted; at most 300 a run) and again every kept
  hearing dated from yesterday on, three at a time. Only today to three weeks ahead, not canceled, rescheduled or
  postponed. robots.txt allows everything. Tested live on 2026-11-22 (the newest 10 hearings: 4 upcoming with bills,
  H5668, H5296, H4963, S3301; the last two not yet in the copied documents.json) and on saved 2025 hearings with today
  set to 2025-10-01 (111 bills, all matching records). Joint committees hold nearly every bill's hearing; the House and
  Senate Ways and Means and the like appear as "House ..."/"Senate ...". Untested: the 195th General Court's first
  hearings (January-March 2027: the floor stays, so new ids are read as they appear).
- **The next General Court (2026-11-22):** the API answers 400 "Could not locate any public Documents in General Court "195"" until the 195th's first documents are public; bills are filed by mid-January and numbered mostly in February (6,357 of the 194th's bills have their first action in February 2025). fetch.py treats that answer as not there (no retries), makes no folder and never marks Massachusetts incomplete for the new court while the last court is on file, and reads the 194th's histories as a live court until March 1, 2027 (its informal sessions run to January 6 and the governor acts in the ten days after). The site shows 2027-28 once its first numbered bill's history is read. Docket filings (HD/SD numbers, before a bill number) aren't kept.
- **House roll calls by member (2026-11-22).** The API has none; the House Journal publishes one PDF a year of every
  "Yea and Nay" by member, https://malegislature.gov/Journal/House/<court>/<year>/RollCalls (194 for 2025 and 2026, 193
  for 2023 and 2024; numbered through the court: 2023 No. 1-70, 2024 No. 71-203, 2025 No. 1-116, 2026 No. 117-236 on
  2026-11-22, with No. 233 missing). `states/ma/house_votes.py` (run by fetch.py, after the Senate's roll calls; needs
  pdftotext) reads a year's file when it has none, a past year's once more after February 1 of the next year, and this
  year's when the histories cite a number it doesn't have yet (at most every 6 hours) or weekly; it keeps them, read, in
  data/ma/<session>/house_rollcalls.json. Each page: the bill and motion ("H. 4993 On passing to be engrossed"), day,
  "No. 121  154 YEAS  1 NAYS  3 N/V", then four columns of "Y|N|X|P <surname>" ("Moran F.", "Ramos, A.", "Mr. Speaker",
  "--Jones--" for a floor leader, "Tyler *" for a vote after the roll closed; P "present" is in none of the tallies). All
  438 roll calls of 2023-26 parse with names adding up to their tallies, and every name matches one member of that court
  (member_details.json: surname, with the initial where two share it). convert.py ties a House vote to the roll call its
  line cites ("(See YEA and NAY No. 117)", "(See YEA and NAY, No. 127)", "(See YEA and NAY in Supplement, No. 25)") when
  the day is the line's and the tally is too or the roll call is on one of the record's bills; then the roll call's own
  totals win (H5151 of 2025-26 "121 YEAS" for 129, S3106 "139" for 149, H4993 "0 NAYS" for 1). Names: N no, X "A" (not
  voting), P "B". The file lags the histories: on 2026-11-22 the 2026 file ended at No. 236 while histories cite up to 274.
  Coverage (histories of 2026-10-31): bills' House floor votes naming members, 2023-24 0 -> 89 of 97 (names as written,
  "H?Name", as the Senate's: there's no contacts file for a past court), 2025-26 0 -> 121 of 164, every name tied to a
  seat (the rest cite roll calls not yet in the 2026 file, or none). GitHub's download had none at first: its
  .github/states.json command didn't install poppler-utils, so every run printed "pdftotext isn't installed" (the data
  check's "split floor votes naming members: S 100%, H 0%" FAIL, 2026-11-22); the command installs it now.
- **Committee votes by member (2026-11-22).** Since the 194th General Court's joint rules (2025), committees post their
  votes in the API (robots.txt: "User-agent: * / Disallow:" with nothing barred). GET
  /api/GeneralCourts/<court>/Documents/<bill> carries CommitteeRecommendations[].Votes[]: the question ("Ought to pass",
  "Should H.600 be reported favorably to the House?", "Study", ...), the day, the bill it was taken on (a new draft's vote
  can be under the old number) and one group per branch of members' codes: Favorable, Adverse, ReserveRight,
  NoVoteRecorded. /api/GeneralCourts/194/Committees/CommitteeVotes lists the 37 committees that post them (joint
  committees, House Ways and Means, Senate Ways and Means, Senate Ethics and Rules ...); the 193rd's records have none.
  `committee_votes()` in fetch.py reads the document for each bill of the 194th on whose history has a committee report
  (about 8,100 of 9,000; 10 minutes a run, the bills never read first, so the first copy takes a few runs), again when its
  history grows; it keeps them in data/ma/<session>/committee_votes.json, with each committee code's name in
  committee_names.json (contacts.py writes them; fetch.py reads any missing). convert.py's `committee_votes()` makes one
  kind "C" vote for each branch's members of a joint committee (the joint rules count each branch's members apart), named
  in full ("Joint Committee on Housing", "House Committee on Ways and Means"; profile.js `voteWhat`: "Joint Committee on
  Housing (House members)"), turned so that "Yes" is for the bill going forward: a question for a study order or an
  adverse report ("Study", "Put bill into Study", "Ought Not to pass") counts its Favorable members as No. A question that
  names only the bill or the committee is read by the recommendation, and left out when that is Adverse, Study or
  Accompanied. ReserveRight ("reserved the right" to dissent) is "B", NoVoteRecorded "A". A vote with a member twice is
  left out; the same vote under an earlier draft's number and the new one's is kept once. Tested on 107 bills' documents
  (2026-11-22): 86 votes on 58 records, every member tied to a seat but one. Contacts now list each committee's members
  per branch from the members' own records (the committee record lists only chairs), so a legislator's committee votes
  show on their pages.
- **A member code with a space (2026-11-22):** Sen. Liz Miranda's code is "L M0"; contacts.py asked for her record
  unquoted, it failed, and she was missing from member_details.json and the contacts (39 senators). The address is
  quoted now. data_check's "named votes aren't tied to a seat" LOOK shows such a name ("S?L M0").
- **"What it does" from the bill's text (2026-11-22):** `states/ma/billtext.py` reads each bill's document record
  (/api/GeneralCourts/194/Documents/H100: its DocumentText, the bill as filed or as a committee redrafted it, plain text
  whose lines are sometimes wrapped) one at a time, eight minutes a run (fetch.py, last; the current court first, the
  bills acted on latest first; about 9,000 a court, so a few days of runs). "SECTION 1." begins a section; "... by
  inserting after section 116G the following section:-" is new law, "... striking out ... and inserting in place thereof
  ...:-" counts its new wording as added, a short instruction quoting its words ("by striking out “Thanksgiving day” in line
  22.") is itself the change, and a section with no instruction is uncodified new law. "Amends M.G.L. c. 90, § 32C." only
  when the section says "General Laws" (not special acts or town charters). Label "From the bill's text: ...". Hand check
  of 20 of 2025-26 (before the last fixes): 14 informative, 6 weak (two only "Amends", a heading, definitions, a charter
  instruction).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** agreed() said no: the second branch's amended passage, or the last concurrence "with a further amendment", before any "Committee of conference" names the branch; `conf` when a committee of conference was named. 5 in 2023-24, 24 in 2025-26 (12 in conference); checked H 1999, H 4049 of 2023, H 4361 of 2025.

- **Older years left at the governor's desk, settled (2026-11-30):** 2017-21's 108 bills from the API's session laws and bill histories (as 2015's); the governor's returned amendments in more wordings. states/ma/light.py's settle(), kept in states/ma/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

- **Older years' laws against the session laws, and every veto (2026-12-01):** Open States' files undercounted laws (2019-20:
  260 in the file, 541 chapters in the session laws) because its histories stop short (H140 of 2019, the conversion
  therapy ban, chapter 15, ended at the House's passage) and its files lack late bills (2017-18's ends at H4969, S2674).
  They also held every docket filing (HD/SD numbers: 7,693 of 2019-20's 15,625 records, mostly the bills again) and the
  orders, reports and study orders numbered as bills: states/ma/light.py's `kept()` keeps what convert.py keeps (H/S bills
  and resolves, and the constitutional proposals). `join_laws()` puts each chapter of the API's session laws
  (/api/SessionLaws/<year>, by OriginBill: in the 193rd's full copy all 461 OriginBills are the enacted bill, never a draft
  that led elsewhere) on its record; a bill the file lacks is found through its own history's "New draft of", "Recommended
  new draft (...) for", "Substituted for" or "Reported on a part of" lines back to a draft the file has (that record takes
  the law's number first and its title), else gets a record of its own from the session laws' title and sponsor.
  `vetoes()` reads, three at a time, the history of every bill and resolve in the court's document list that isn't a
  chapter (about 5,000-7,000 a court, once; kept in light_outcomes_<session>.json: "swept", "governor"): a last governor's
  line "returned ... with veto", "Vetoed by the Governor" or "Pocket vetoed" is a veto (new records for vetoed bills the
  file lacks: S2995 of 2019-20, the climate roadmap, pocket vetoed January 14, 2021), "returned with recommendation of
  amendment" never taken up again is stage 3. 2015-16 (LegiScan, whole histories) only joins the laws. Counts: see
  states/LIGHT.md ("Laws against the official counts"). 2021-22's sweep finished 2026-12-03 from the owner's computer
  (7,405 histories; the API dropped some TLS connections, retried, and a second `--settle ma 2021` read the last 2):
  564 laws (the session laws' 564 chapters), 5 vetoes, 27 returned with amendments never taken up.

- **Identical House and Senate bills as one record (2026-12-02):** members often file the same bill in both branches (a
  representative and a senator), and the API names no companion (no field; the docket's "similar matters" aren't in it).
  When a joint committee reports one, the other usually "Accompanied" it and is already in its record (those 733-odd
  joined records are committee redrafts and stay as they are). `twins()` in convert.py: states/twins.py's `same_words()` on
  the title: one House and one Senate bill, the only two documents of the court with that title (spacing, case and
  punctuation aside), introduced within 60 days, and (`same_text()`) whose texts as filed are the same in full (letters and
  digits only). Never on a shortened text (the coordinator's rule, 2026-12-02): billtext.py now keeps beside each bill's
  sections in leads.json `full`, a hash of its whole DocumentText, read in the same request; two bills join when both
  hashes are equal, or, for bills read before then, when their kept sections are the same and show the whole text
  (`whole()`: fewer than 40 sections, fewer paragraphs than compact() keeps, each under 1,000 characters, and no section
  with an instruction, since compact() keeps none of an amending or inserting section's instruction, "Section 20 of
  chapter 90 ... is hereby amended by striking out ..."; that's most bills). The rest wait: once every bill is read,
  billtext.py reads again, at the same pace and in the same eight minutes, the bills whose title exactly one bill of the
  other branch shares (1,822 in 2025-26, a few runs; the 2023-24 court's texts start after them), and those pairs join by
  themselves. No near matches: of 2025-26's same-title pairs whose kept texts differ, 76 differ in 3 words or fewer,
  mostly typos or numbering (H2664 / S1736), but some in substance (H527 / S431 "shall" for "may", H3038 / S173
  "economically disadvantaged" for "low income", H3504 / S2256 an age 21 for 18). 26 more are the same text filed months
  later in the other branch (late files through the Rules committees: H3725 / S2905, H5430 / S3089), left apart as South
  Carolina's. Counts (GitHub's copy of 2026-12-02): 2025-26 joins 30 pairs now (21 in committee, 3 on a floor, 4 passed
  one house, 2 laws whose twin stayed in committee); 391 had the same kept text, so about 360 more should join once their
  hashes are read (fewer if some differ past the kept part); 2023-24 0 until its texts are read. Laws and every stage
  from 2 up unchanged, every number still answers. Tested with a synthetic leads.json (every bill hashed): 390 of the 391
  join, the one given a different hash (H2342 / S1459) stays apart; and billtext.main() with a fake API reads a possible
  twin cached without a hash again and keeps its hash, and no other bill. Read (on the kept texts, before the hash rule):
  50 random pairs of the 391 (seed 202) against their titles, sponsors and texts: 50 the same proposal, each filed by a
  representative and a senator (H2648 / S1776 Jones and Tarr, ICE custody transfers; S1447 / H2328 Jehlen and Rogers,
  local rent stabilization; S2110 / H3358 Building Trades Recovery Week, the Senate's passed). The light history
  (2015-22) isn't paired: its files keep no bill texts. And earlier() no longer lists every bill file for each bill
  (`_ON_DISK`): a local load_session() took over 6 minutes a court on the synced folder, now 6-8 seconds.
- **Floor calendars: measured, not used (2026-12-02).** malegislature.gov answered from the owner's computer on
  2026-12-02 (it reset connections earlier that day). The House Calendar (/ClerksOffice/House/Calendar, also a PDF at
  /Download/House/House%20Calendar) is a standing list: the copy still posted, "Wednesday, July 29, 2026", carries 324
  bills under ORDERS OF THE DAY, many there since July 2025 ("3d. [07/07/25.]"); 1 had a step that day and 8 within two
  days. Most floor action comes by suspending the rules the day a bill is reported (774 of 838 "placed in the Orders of
  the Day for the next sitting" lines, the survey). Not worth showing as a calendar; nothing built. The Senate's calendar
  and agenda weren't read.

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** fetch.py's hearing_videos() reads each completed hearing's page (malegislature.gov/Events/Hearings/Detail/<id>) until it plays a recording; 1 of 4 sampled had one. Linked to the hearing's page.


## Speaking up at a hearing (2026-12-03)

The bill panel links the hearing's page, malegislature.gov/Events/Hearings/Detail/<EventId> (fetch.py's hearings() keeps the id as `{"hid"}`), which says how that committee takes testimony (MyLegislature sign-up, a form, or email). A joint committee's meeting ("Joint Public Service") now counts as the bill's committee ("Public Service") for the panel's hearing row (before, the row didn't show). Still open: the chair row (from the plan's book: taGroups() found no committee in the contacts for it) asks the chair to "put it on the committee agenda" even while the bill is on one.

- **The money step (2026-12-03, notes/todo.md item 19(a); states/ma/money.py, tracker.html's moneyAhead() and
  fundStep(), profile.js's `fundCal`):** the rules (the 194th General Court's, malegislature.gov): House Rule 33 ("Bills
  involving an expenditure of public money or grant of public property, or otherwise affecting the state finances ...
  shall, after their first reading, be referred to the committee on Ways and Means"), Senate Rule 27 (the same for Senate
  Ways and Means). The governor files the budget within three weeks after the General Court convenes, eight in a new
  governor's first year (Amendment art. 107, which replaced art. 63 sec. 2; G.L. c. 29, sec. 7H): March 1, 2023; January 24,
  2024; January 22, 2025; January 28, 2026 (House 1 or 2; its first day here is the referral, a day later). House Ways and
  Means reports by the second Wednesday of May (House Rule 27); the House passed its budget April 26, 2023, April 26, 2024,
  April 30, 2025, April 29, 2026; the Senate May 25, 2023, May 23, 2024, May 22, 2025, May 21, 2026; enacted July 31, 2023,
  July 19, 2024, June 30, 2025, July 1, 2026 (all from the records; the Legislature's histories agree). Until then no other
  appropriation bill unless the governor recommends it (Amendment art. 63, secs. 3-4). Budgets carry many "outside
  sections" (135 in the FY2027 act, per Senate Ways and Means, State House News Service), so a bill's idea may pass inside
  the budget: not measured here. Measured (2023-24, budget bills aside): bills sent to House Ways and Means 811, 20 laws;
  Senate 727, 32: "Of bills sent to House Ways and Means in 2023-24, almost none became law", the rule and the calendar in
  the tip, with the asks. Asks to each branch's Ways and Means chair (`fundCal.budgetComms`: the contacts' "waysmeans";
  STATE.moneyCommittees keeps the records' "House Ways and Means"). Found on the way: contacts.py let the Joint Committee on
  Ways and Means (both branches' chairs) replace the Senate's own Ways and Means; fixed 2026-12-03 (a branch's own committee
  wins), filled at the next contacts download.

- **Vetoes and laws against the session laws, every year (2026-12-03, docs/data-traps.md "A veto overridden later").**
  After 2021-22's sweep found 17 overridden "vetoes", every session was checked the same way. Light: 2015-16 641 laws
  (640 chapters on bills, plus H3930, the cage-free initiative "Approved by the people ... Chapter 333", on its own
  petition's record) / 8 vetoes; 2017-18 629 / 12; 2019-20 541 / 5; 2021-22 564 / 5: every chapter on a law, no veto with
  a chapter, and each veto's last governor's line in the API's history is a veto ("returned with veto", "Pocket vetoed";
  H2319, H3876 and S1951 of 2015-16 read again: vetoes that stood). Full: 2023-24 and 2025-26 have no whole-bill veto (only
  item vetoes on the budgets, "Item 7035-0035 passed over veto"). The session laws found three laws missing from the full
  site: `load_session()` kept only documents titled "An Act" or "Resolve", and the document list titles H4649 "An
  authorizing the city of Somerville to continue the employment of Charles J. Femino ..." (chapter 106 of 2024), H5077
  "making appropriations for the fiscal year 2024 ..." (chapter 248 of 2024) and H5601 "relative to the department of
  public works in the town of Barre" (chapter 271 of 2026). A chapter's bill is now kept whatever its title: 2023-24 488
  laws (494 chapters, 6 of them the governor's returned sections joined to H4040, H4800 and H5100, as before), 2025-26
  372 with H5601 (GitHub's copy; this computer's is older).

## Special sessions (2026-12-10)

None with bills of its own. Massachusetts numbers bills through the two-year General Court, its informal sessions included; none in the API since
2023 is filed under another session.
