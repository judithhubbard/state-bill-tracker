# Tennessee

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.
This state's data comes from LegiScan: the shared design (legiscan.py, the budget, states/legiscan_convert.py) is in states/LEGISCAN.md.

- **Tennessee (built 2026-11-08 from LegiScan):** `states/tn/convert.py`
  (the `Tennessee` rules), `contacts.py` (run after legiscan.py), `towns.py` (run once). Two-year General Assemblies (2025 is
  the 114th, 2025-26), sessions each year from the second Tuesday of January to late April (`STATE.dated`: add each year's
  last day). HB/SB (extraordinary sessions' bills, 6001+, 7001+ in the same files, shown since 2026-12-14 as special sessions:
  `inline_from`, states/LEGISCAN.md) and the joint
  resolutions proposing amendments to the Tennessee Constitution (majority in one General Assembly, two-thirds in the next,
  then the voters at the next governor's election: `ballotYear()`); other resolutions left out. Every bill is filed in both
  houses with the same text; LegiScan's sasts "Crossfiled" (and, for joint resolutions, the same title) put the two numbers in
  one record, as NJ's and NY's identical bills are; when one passes, the other house substitutes it for its own ("Comp. SB
  subst." marks the number that gave way: `replaced`). House bills go through subcommittees ("Assigned to s/c ..."): the
  bill stays in the parent committee; subcommittee votes keep their names. Calendar and Rules (House) and Calendar (Senate)
  schedule floor votes (`gates`). Set aside (`heldAction`): "Taken off notice", "Assigned to General Subcommittee", "Deferred
  to Summer Study", "Lay on the Table" ("Placed behind the budget" is a wait, not counted). Laws: "Signed by Governor.",
  "Returned by Governor without signature." (law), "Pub. Ch. 78" and "Pr. Ch." (private acts, narrow "place"); a governor
  recalled by the Senate ("Governor returned.", SB 1758 of 2026) is `unsent`. Public chapters are numbered through the
  General Assembly with no gaps, so laws here match them exactly: 2023-24 1,069 public + 68 private = 1,137; 2025-26 1,142 +
  74 = 1,216; vetoes 0 and 2 (SB 455 of 2025, HB 1882 of 2026). "What it does" is the General Assembly's bill summary
  ("As introduced, ..." / "As enacted, ...", LegiScan's description); the title is its first clause. Governor 10 days,
  Sundays excepted, no pocket veto; override a majority of the members. Leaders: Speaker Cameron Sexton; Lt. Gov. and Senate
  Speaker Randy McNally, who didn't run in 2026 (change `LEADERS` when the 115th General Assembly elects a new one in January
  2027). Governor Bill Lee is term-limited: add the new governor (January 2027) to `GOVERNORS` and states/legislatures.json.
  The governor's contact page and phone haven't been checked by the owner. sos.tn.gov turns automated requests away.
- **Committee agendas (2026-11-22):** from each bill's LegiScan `calendar` (its hearings: date, time, room, description), read with the bill (no queries of their own): `agendas()` calls legiscan_convert.agendas() (states/LEGISCAN.md). Today's and later meetings only. LegiScan's calendar has no cancellations; an entry dropped from a notice goes when the bill is next read, which within the daily getBill allowance can be hours after the change. Tested against 2026's saved calendars (with an earlier "today": 976 bills, all matched to records). LegiScan has Tennessee's House hearings until January 2026 only; February-April 2026 are Senate only (391, 1,434, 369 entries), so House committee agendas may be missing in 2027 too. capitol.tn.gov's robots.txt is "Disallow: /" for everyone but named search engines: no other source. January check: are there House entries in the calendars?
  **From the histories too (2026-11-22):** the bill histories name each committee meeting a bill is set for, House
  and Senate: "Placed on s/c cal Cities & Counties Subcommittee for 3/18/2026", "Placed on cal. Judiciary Committee for
  3/25/2026", "Action Def. in s/c Health Subcommittee to 3/24/2026", "Placed on Senate Finance, Ways, and Means Committee
  calendar for 4/21/2026", "Action deferred in Senate Judiciary Committee to 3/24/2026", "Rule #83(8) Suspended, to be
  heard in Senate ... Committee for 4/15/2024" (`set_for()` in convert.py; floor calendars, "Placed on Senate Consent
  Calendar for ...", "H. Placed on Regular Calendar for ...", aren't committee meetings and are left out).
  `history_meetings()` keeps a setting until a later line moves the bill or takes it off: another setting (settings
  written the same day all stand: Senate Finance, Ways and Means places bills on two days' calendars at once), "Taken off
  notice for cal in s/c ...", "Meeting Canceled", the committee's report or vote, a referral or subcommittee assignment
  elsewhere, a floor calendar; sponsor and amendment lines don't. legiscan_convert.agendas() adds the standing ones
  (today's and later) where the calendar has none, with the time another bill's calendar gives that meeting, else none
  (House meetings show the day alone). It also uses the history against the calendar: an entry for a meeting the history
  says the bill was taken off (LegiScan's calendar keeps them: 218 off-notice or canceled hearings of 2025-26 were still
  listed), or one naming another committee than the history's setting that day, is left out (LegiScan labels about one
  in seven of 2025-26's hearings with the wrong committee: 1,021 of 6,985, mostly "Senate Revenue Subcommittee of
  Finance, Ways & Means" for bills the history sets before State and Local Government or Commerce and Labor; 450 of
  9,473 in 2023-24). Both sources' committee names now read as the site's (`meeting_name()`, comm()'s spelling): "House
  Judiciary", "House Cities and Counties Subcommittee", "Senate State and Local Government".
  Tested by cutting the saved histories at an earlier morning (the calendars as saved): as of 2026-03-10, 2,125 entries
  (1,224 from the calendar, 901 added from the histories, almost all House); of the 901, 894 had the committee's action
  (a report, deferral, vote, off notice) on the meeting day or the next, 6 were undone before the day by lines not yet
  written that morning, 1 had nothing. As of 2026-04-13: 297 added, 285 acted on that day or the next, 12 undone before.
  How far ahead the settings are written (each meeting's first setting line against its day): 2025, House 3,815: 3% the
  same day, 18% the day before, 28% 5-6 days, 50% 7 days, 1% more; Senate 1,731: 16% the day before, 32% 4-6 days, 50%
  7 days. 2026, House 4,926: 7% the same day, 14% the day before, 30% 5-6 days, 47% 7 days; Senate 2,459: 9% the day before,
  36% 4-6 days, 52% 7 days. (Same-day and day-before settings are mostly the House Calendar and Rules Committee, about half;
  then Senate Judiciary and the House and Senate Finance, Ways and Means committees; half to two thirds of them in April.) A setting reaches the site when the bill is next read: its change_hash changes, and
  until its full record is read the master list's last action is added as a history line (bills() above), so a placement
  that is the bill's latest action shows within a run or two.
  Open States (looked into 2026-11-22, not used: the owner's decision): its v3 /events had 11 Tennessee meetings (November
  18 to December 17, 2026: Government Operations, Fiscal Review, the State Building Commission and other joint or interim
  committees), none with agenda items or bills. Their source is wapp.capitol.tn.gov/apps/schedule/WeeklyView.aspx, whose
  robots.txt is "Disallow: /" for everyone but named search engines, like capitol.tn.gov's. The API returns only recent and
  upcoming events, so 2025-26's House meetings can't be counted or matched from it; it would have to be polled in session.
- **Phones for a new General Assembly (2026-11-22).** LegiScan's people for the 115th (2027) came with its first prefiled
  bills, when only 22 of 131 members had a record there, so contacts_2027.json had a phone for 22 (the data check's FAIL).
  contacts.py now keeps, for a member in the same seat as in the last contacts file (same name), that file's LegiScan id,
  phone and office until LegiScan lists them: 131 of 131. A member first elected in November 2026 has none until LegiScan
  or Open States lists them.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** states/legiscan_convert.py's `work_out()` (states/LEGISCAN.md). 3 in 2023-24 (1 in conference), 7 in 2025-26 (3); checked SB 836 of 2025 (the House's HA0631), HB 2676 of 2023 ("H. nonconcurred in S. am. no. 1").


## Data access request (2026-11-30)
The owner emailed Vinay Dattu (Director, Office of Legislative Information Systems) asking to read bill status pages and
the weekly committee schedule (wapp.capitol.tn.gov, barred by robots.txt) directly; sent by 2026-11-30, no answer recorded
yet. Record any answer's terms here and in notes/data-requests.md before changing the download.

- **Bills about one place (2026-12-01, states/places.py):** a private act's formal title (the summary) is read before its short title: "... relative to the Henry County Hospital District.", "... in Tipton County.", "AN ACT to amend the private acts of Weakley County", "... the Bolivar Energy Authority.": 16 more of 2023-26, all read; 7 left.
- **Veto messages (2026-12-02): no allowed source.** SB 455 of 2025 and HB 1882 of 2026. capitol.tn.gov and
  wapp.capitol.tn.gov (journals): "User-agent: * / Disallow: /"; sos.tn.gov (Public Acts, the State Library and Archives),
  publications.tnsosfiles.com and tnsos.net answer a CloudFront 403, even for robots.txt; www.tn.gov 403. Two letters: the
  owner can copy them by hand, or add the journals to the pending request to the Office of Legislative Information Services
  (notes/data-requests.md).
- **Floor calendars (2026-12-02; convert.py's `floor_read()` through legiscan_convert's `floor_lines()` and
  states/floorcal.py's `named()`).** The LegiScan histories already saved name the floor calendar and its day, 1-4 days
  ahead (up to 7): "Placed on Senate Regular/Consent/Message/Local Calendar (N) for 4/23/2026", "Senate Reset on calendar
  for ...", "H. Placed on Regular/Consent/Message Calendar for ...". Each bill's latest day in each house counts, unless a
  later line takes it off (a referral, "Taken off notice", withdrawn, returned). Votes set for the day, but the House's
  regular calendar and the Senate's resets are "listed". Measured on every line (a hit: a step in that house other than
  calendar lines and "Objected to on Consent Calendar"), 2025-26 that day (within 2 days): House consent 92% (95%), message
  87% (95%), regular 70% (88%); Senate consent 97% (97%), local 99% (100%), message 93% (95%), regular 89% (92%), resets
  71% (80%); all 84% (92%). 2023-24: all 82% (86%). Replayed with FLOOR_TODAY=2026-03-30: 153 bills. Lag: the lines
  arrive when LegiScan's copy of the bill is refreshed (legiscan.py's daily allowance), a run or two late.
- **The members elected in 2026 (checked 2026-12-02): no allowed source.** They took office on election day (Tenn. Const.
  art. II, sec. 3), but contacts_2025.json (Open States and LegiScan) still names the 114th General Assembly's members, and
  LegiScan has no 2027 session yet. Tried: capitol.tn.gov and wapp.capitol.tn.gov (robots.txt: `Disallow: /` for all but
  named search engines); sos.tn.gov, www.sos.tn.gov, elections.tn.gov and www.elections.tn.gov (the Secretary of State's
  results: CloudFront "Request blocked", 403, even for robots.txt); sos-prod.tnsosgovfiles.com (403); www.tn.gov (403).
  County election commissions publish their own results (Shelby's PDFs), but no statewide list. Left for the owner:
  ask the Division of Elections or the General Assembly for access, or wait for Open States or LegiScan's 2027 session.
  **Seated from the results (2026-12-02, later):** `states/tn/elected.py` (run once by hand, not on GitHub) reads
  Wikipedia's "2026 Tennessee House of Representatives election" (its Overview table ticks each district's winner;
  en.wikipedia.org's robots.txt allows /wiki/, bars /w/api.php, so the plain pages) and Tennessee Firefly's race pages
  (tnfirefly.com/elections/general-assembly/house/N and senate/N, a Nashville newsroom's pages built from the Secretary
  of State's returns; robots.txt allows them), one request a second, and writes `elected_2026.json`. The two agree on
  all 99 House winners (names and parties). Wikipedia's Senate page had no general-election results yet (its summary
  says TBD), so the 17 odd-numbered Senate seats are Firefly's alone; all 16 incumbents who ran won, the one open seat
  (5, McNally's) went to Jimmy Matlock (R). Spot-check against an official count: Knox County's election-night report
  (elections.knoxcounty.org/results/cumulative.pdf) gives House 18 Goldberg 55.04% and Senate 7 Briggs 52.72%, Firefly's
  figures. House 93 had no name on the ballot (G.A. Hardaway's petition failed; he died in April; his son T.J., appointed,
  dropped a write-in bid): the Shelby County Election Commission's Write-in Names Report gives John Bradley 2,052 of 3,346
  write-ins (775 not certified, next 352); Firefly lists no winner, Wikipedia counts him a Democrat (no party on the
  ballot). Results: Senate 27 R, 6 D (no change); House 69 R, 30 D (Democrats gained 13, 18, 34, 49, 75, 97). 22 new
  members: House 1 Jessica Means, 2 Gary Stidham, 8 Jordan Henderson, 11 Kenny Cody, 13 Brett Windrow (D), 18 Bryan
  Goldberg (D), 31 Andrew Swafford, 32 Jack Stockton, 34 Owen Farnsworth (D), 36 Noah Smith, 45 Brian Stewart, 49 Connie
  Casha (D), 59 Mark Proctor (D), 75 Allie Phillips (D), 78 Perry Keenan, 80 Andrea Bond Johnson (D), 81 Brett Giannini,
  84 Matthew Szalaj (D; vacant since Joe Towns resigned), 93 John Bradley (D), 96 Telisa Franklin (D), 97 Jesse Huseth
  (D); Senate 5 Jimmy Matlock. News reports confirm Democrats' six gains and 30 seats (NewsChannel 5, Tennessee Lookout's
  November 4 story by its search snippets: Casha over Sparks, Windrow over Stevens, Farnsworth; its page answers 403 and
  wasn't read). One report's "Republicans will hold 68, down from 74" doesn't match 75 - 6 = 69 (the other sources' count).
  `contacts.py` (on GitHub, after legiscan.py): while Open States' list has fewer than 9 in 10 of the elected winners
  (`stale()`), `sitting()` writes contacts_2027.json from elected_2026.json and the holdover (even-numbered) senators of
  the last contacts file through states/seated.py's merge(): returning members keep their LegiScan id, email, Capitol
  phone and office; new members have a name, seat and party only (no allowed source has more). When Open States (or
  LegiScan's 2027 people) list the new General Assembly, `build()` takes over again by itself.
- **Emails (2026-12-30, the owner's rule: docs/features.md, "Which emails are shown"):** only where Open States' and
  LegiScan's agree (seated.agreed(); LegiScan's from this session's people or an earlier session's for the same seat and
  last name, seated.legiscan_emails(), since the 115th's LegiScan people had 22 of 132 records in December): 110 of 132.
  The 22 members new in November get their capitol.tn.gov page until LegiScan lists them.

- **Voters' results, November 2026 (2026-12-03):** three amendments passed a second time by two-thirds in 2025 (SJR 1
  / HJR 2, no state property tax; SJR 9 / HJR 48, crime victims' rights; SJR 25 / HJR 49, bail; first passed in 2023 as
  HJR 81, HJR 94 and SJR 919) went to the November 3, 2026 ballot, all reported approved (unofficial). No result
  entered yet: no certified canvass found on 2026-12-03, and sos.tn.gov and tnelectionresults.com refuse automated
  reading (CloudFront 403). Tennessee's amendments need a majority of the votes cast for governor, so the certified
  figures (the State Election Commission's certification and the Governor's count of the amendment votes, due in
  December 2026) are needed, not only yes against no; enter them under the 2025 records ("2025:SJR1", "2025:SJR9",
  "2025:SJR25") from an official copy read by hand or another official source. Looked again 2026-12-09: still none
  entered. sos.tn.gov, elections.tn.gov and tnelectionresults.com all answer 403 to programs; no news of the 2026 state
  certification found (in 2024 the Secretary of State, Governor and Attorney General certified on December 2). The owner
  can read https://sos.tn.gov/elections/results by hand (the certified totals and the votes for governor). 2025's SJR 551 (judicial election day),
  SJR 618 and SJR 624 are first passages (or first passages again): the voters decide in 2030 at the earliest. The
  2022 ballot's four amendments came from sessions the site doesn't show.

## The money step (2026-12-05, notes/todo.md item 19(a))

`states/tn/money.py`, the profile's `moneyLine` (read by tracker.html's moneyAhead() through `STATE.moneyLine`) and
`fundCal` (fundStep()). No rule could be read at its source: capitol.tn.gov and wapp.capitol.tn.gov (the rules, Fiscal
Review's notes) bar all robots but named search engines, and sos.tn.gov and www.tn.gov answer 403; so the line says only
what the histories show, and the calendar is the general appropriations bill's own history.
- **Behind the budget:** a bill that would cost money goes on to Finance, Ways and Means (in the House, first its
  subcommittee), which can set it aside: "Placed behind the budget" (House) or "Action deferred in Senate Finance, Ways,
  and Means Committee / Behind Budget". Once the appropriations bill has passed, the subcommittee's last calendar takes
  them up; those approved move on in the session's last days, the rest are taken off notice. 2023-24: 272 bills placed
  there, 130 became law, 121 of them on or after the day the budget passed both houses ("5 in 10 became law, nearly all in
  the session's last days, after the budget passed"); 2025-26: 317, 160, 152. `money.py`'s `behind()` gives each bill's
  latest placement and whether it's still waiting (no later approval, report, off-notice or failure): moneyOf(b).bb.
- **Otherwise in Finance, Ways and Means:** "Of bills sent to the House Finance, Ways and Means Committee in 2023–24, 6 in
  10 became law" (versions sent there, 2023-24: House 573, 340 laws; Senate 402, 186). Both lines ask for funding (likely).
- **The calendar:** the general appropriations bill ("Makes appropriations for the fiscal years beginning July 1, ...")
  filed for the governor after the State of the State: Feb 13, 2023; Feb 8, 2024; Feb 14, 2025; Feb 9, 2026; passed by both
  houses Apr 19-20, 2023; Apr 18, 2024; Apr 16, 2025; Apr 16, 2026 (`budget()`). Before the bill is filed: ask the governor
  (`prep`); then your legislators and each house's leader (contacts have no committee chairs for Tennessee, so fundStep()'s
  chair rows fall back to the leaders); after: `afterNote`. The governor's due day without a filed bill: February 20, or
  March 31 in a new governor's first year (2027: Bill Lee is term-limited; his first address was March 4, 2019).
- **Re-referrals (convert.py, found here):** the House's "Re-ref. Finance, Ways, and Means Committee" / "Re-ref. to Calendar &
  Rules Committee" (about 60 lines in 2023-26) weren't read as referrals, so HB 16 of 2025, re-referred to Finance, Ways and
  Means and placed behind the budget, still showed "now in Calendar and Rules". Now read as one (a re-referral to a
  subcommittee keeps the bill in its committee, as "Assigned to s/c" does): 9 records changed in 2023-24, 8 in 2025-26
  (committee shown; 7 bills back from stage 1 to 0, re-referred from the floor or Calendar and Rules to a committee).
- The shared LegiScan converter's `budget` flag marks bills whose titles mention a budget, not the appropriations bill;
  `money.py` finds the appropriations bill by its title (`APPROP`).
- **When it shows:** only while a session runs (fundStep() and the line need a live bill): nothing until January 2027.
  Check then that 2027's appropriations bill is found (a new governor may file it in March) and that the 115th's first
  bills placed behind the budget carry `bb`.

- **Veto letters by hand (2026-12-07):** convert.py's `veto_memo()` reads states/tn/vetoes_by_hand.json (states/
  letters.py's `by_hand_one()`); SB 455 of 2025 and HB 1882 of 2026 are listed in notes/vetoes-by-hand.md.
- **Open States' lines (2026-12-14, states/LEGISCAN.md "Open States as a second source"):** history lines LegiScan's copy
  lacks or has late come from Open States' bulk file (data/tn/openstates/; the 114th General Assembly is 2025, the 115th
  2027). On the copy of 2026-08-02 none were needed. Cosponsors, votes and the calendar stay LegiScan's.

## Open States as the source (built 2026-12-27; the switch cancelled 2026-12-30)

**Cancelled 2026-12-30 (the owner):** LegiScan stays the source. Plural (Open States) wrote 2026-12-29 that commercial use means a paid subscription and that its bulk files will change for cost, so the switch gained nothing for Pro. The side-by-side build left the LegiScan job's run; the code below and its last build are kept, ready if LegiScan's copy ever fails. What follows is the plan as built.

The owner's plan of 2026-12-27 to leave LegiScan (its terms bar reselling its data; notes/todo.md, "Before Pro"):
Tennessee from Open States' public-domain CSV bulk files (`states/tn/openstates_source.py`, in the LegiScan job, as
Rhode Island's and Maine's; shared parts in states/openstates_tables.py), switched when the 115th General Assembly opens
in January 2027 (profile.py's `SOURCE`; `TN_SOURCE=openstates` for a test build). Finished General Assemblies stay on
LegiScan's copy (`LEGISCAN_KEPT` = 2023, 2025: already downloaded, CC BY, with Open States' lines merged in).

- **Compared with LegiScan's build of the 114th (2026-12-27):** every regular bill's stage the same (the 11 more laws in
  LegiScan's count are the extraordinary sessions'); committees the same but for one record; 8,054 roll calls the same,
  about 250 differ by one vote, and where they do Open States' tally is the official one (HB 22's "Passed H., as am.,
  Ayes 60, Nays 30, PNV 2": Open States 60-30, LegiScan 60-29). Summaries: 8,995 of 9,092 the same.
- **Shaping:** Open States' title is "<subject> - <summary> -": the summary is LegiScan's description, the subject its one
  subject (Open States' subject list splits it at the commas). Each day's lines come in the reverse of LegiScan's order
  (7,710 of 9,092 records): reversed, as convert.py's rules expect. Companions from the file's related bills. Roll calls
  only within the General Assembly's two years and with voters or counts (the file hangs earlier General Assemblies'
  votes of the same number on some bills, and empty entries for a calendar placement).
- **Open States' traps:** its 113th file has SB 1 and HB 1 overwritten by the 115th's prefiled bills of the same number
  (the 2023 law on minors' medical care shown as just filed): one reason finished sessions stay on LegiScan's copy.
- **Lost at the switch:** co-sponsors (Open States has the prime sponsor only; capitol.tn.gov bars all robots but named
  search engines); captions ("AN ACT to amend ... relative to ...", kept from LegiScan's copy where it has the bill:
  convert.py's title comes from the summary, the constitutional amendments are found from it, `AMENDMENT_SUMMARY`);
  LegiScan's hearing times (the history's "Placed on s/c cal ... for 3/18/2026" lines still give the days).
- **Extraordinary sessions (2026-12-27):** Open States files each as its own session ("114S1"): its file is saved
  (tables_114S1.json.gz) and built into data/tn/openstates/special/114S1/ with LegiScan's special-session meta, for
  General Assemblies not kept on LegiScan's copy; convert.py's `special_folders()` takes each source's. Checked on the
  114th's two (built as a test, then removed): every record's stage and roll calls the same as LegiScan's, and one
  more record (HJR 7009's summary adds a Voting Rights Act exception the other three congressional-district
  resolutions lack; LegiScan's captions are the same). The constitutional amendments found from a summary
  (`AMENDMENT_SUMMARY`) no longer miss one naming "the United States" after Tennessee's Constitution (six of 2025-26's).
