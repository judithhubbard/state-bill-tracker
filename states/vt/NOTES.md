# Vermont

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.
This state's data comes from LegiScan: the shared design (legiscan.py, the budget, states/legiscan_convert.py) is in states/LEGISCAN.md.

- **Vermont (built 2026-11-08 from LegiScan):** `states/vt/convert.py` (the `Vermont` rules), `contacts.py` (run after
  legiscan.py), `towns.py` (run once). A page is a biennium (`YEARS = 2`; 2025-26 is one): bills are numbered once for it,
  live through both years' sessions (January to May or June) and die at its end, and Acts are numbered through it. Only H.
  and S. bills; resolutions left out. Constitutional amendments are Senate "Proposals", which LegiScan doesn't carry: none
  shown. The history is the two journals' wording, each line with its house; the other house's echoes ("Senate Message:
  ...", "House message: ...") change nothing. "Notice Calendar: Favorable ..." (House) and "Favorable report ... by
  Committee on X" (Senate) are a committee's report; "Pending entry on Notice Calendar, referred to Committee on X" a report
  and a second referral (House Rule 35(a), Senate Rule 31: Appropriations, Ways and Means, Finance). Committees never vote
  bills down. "Third Reading ordered" is the second-reading vote (step "second", added to the shared vocabulary: it changes
  nothing, but a roll call can be tied to it, `vote_kinds`); "Read third time and passed" the passage; the second house
  "passed in concurrence" (unchanged) or "... with proposal of amendment" (changed), then the first house "concurred in"
  it (not "with further amendment", which sends it back), or both adopt a Committee of Conference report. Roll calls: the
  Senate writes the tally on the question's line; the House on its own line, "Roll Call Results ..." before the line that
  says what passed or "Which was agreed to on a Roll Call ..." after it, so `classify()` reads a bill's lines together
  (the shared module's `decode_line()` hook, with the line's index) and puts each tally on its question; LegiScan's roll
  call's description is sometimes the other of the two lines (H.141 of 2025-26), so votes are matched by result and tally
  (`vote_key()`). Most votes are voice votes: about 60 roll calls a biennium are the bill's own. The governor's lines are
  filed under the journal day the house heard of them, often weeks off: their own wording dates them ("Signed by
  Governor on June 13, 2024"; the shared module's `extra["date"]`), with year slips fixed ("Vetoed ... May 23, 2023" filed
  in 2024, H.289). The Act number isn't in the history: it's the "As Enacted" text's name ("ACT044", municipal acts
  "ACTM003", shown "Act M-3", narrow "place"), added as the last step, and decides: H.890 of 2023-24 (Act 185) has a
  history ending with the Senate sustaining a veto, while the Legislature's status page says the governor approved it June
  28, 2024. Acts 1-N with no gaps; laws match them exactly: 2023-24 185 + 28 municipal = 213 (97 signed in 2023, 116 in
  2024); 2025-26 179 + 12 = 191 (78 and 113). Vetoes, matching the news: 2023 8 (6 overridden: S.5, H.217, H.494, H.509,
  H.386, H.305), 2024 10 (6 overridden June 17, plus H.890), 2025 5 (H.91, H.141, H.219, H.489, S.125), 2026 8 (H.674,
  H.710, H.727, H.817, S.183, S.190, S.218, S.230); none overridden since Democrats lost their supermajority in 2024. LegiScan has no summaries (its description is the official title): "What it does" comes from the
  Legislature's PDFs (below). Seats: districts have names,
  numbered alphabetically in data/vt/district_names.json (towns.py, from the Census relationship files): Senate 1-16
  ("Chittenden Central" is 4), House 1-109; members "S:4a", "S:4b", "S:4c", "H:37a", "H:37b" in the order of their last names
  (New Jersey's scheme, both houses). "Where you live" lists the 255 towns and cities (Census county subdivisions; Essex
  Junction, a city since 2022, is still inside Essex there), split towns by land share. The public site looks up an address
  (the Census geocoder gives district names, "Washington-4", "Chittenden South East", matched to these by `censusDistrict()`). Open States gives Progressives' party as "Democratic/Progressive"
  (counted with the Democrats) and three independents. Two House members named Hooper (Open States' Jay Hooper is LegiScan's Philip Hooper, HD-ORA; Robert Hooper, HD-CHI18):
  with no first name in common, contacts.py's `same_district()` picks the LegiScan record (2026-12-16 a run gave Jay
  Hooper the other's phone). Most members' phone is the State House's message line (shown as
  such). Governor 5 days, Sundays excepted; a pocket veto only if the General Assembly adjourns within three days of
  delivery; override two-thirds of members present. Each year's opening and last day are in `STATE.opened`/`dated` (add
  each year's). Leaders: Speaker Jill Krowinski, President pro tempore Philip Baruth (the new General Assembly chooses in
  January 2027). Next (`LEADERS_NEXT`, from 2027-01-06): Andrew Perchlik (Senate Democrats, Nov 2026) and Lori Houghton
  (House Democrats' nominee, 81-19 on 2026-12-05; Vermont Public); the floor votes are on January 6. If the governor elected in November 2026 isn't Phil Scott, add them to `GOVERNORS` and legislatures.json.
  The governor's phone and contact page haven't been checked by the owner.
- **Committee agendas (2026-11-22):** from each bill's LegiScan `calendar` (its hearings: date, time, room, description), read with the bill (no queries of their own): `agendas()` calls legiscan_convert.agendas() (states/LEGISCAN.md). Today's and later meetings only. LegiScan's calendar has no cancellations; an entry dropped from a notice goes when the bill is next read, which within the daily getBill allowance can be hours after the change. Vermont's committees take bills up many times (testimony, walk-throughs); each is a meeting. Tested against 2026's saved calendars (203 bills, all matched).
- **"What it does" (2026-11-22):** the Office of Legislative Counsel's own words, read by `states/vt/texts.py` (run in the
  LegiScan job after Maine's laws) into data/vt/texts_raw.json; convert.py's `what()` picks the best one a bill has.
  Every bill as introduced opens with "Statement of purpose of bill as introduced: This bill proposes to ..." ("H-0091 As
  Introduced.pdf", the Introduced text LegiScan links; committee bills too); each Act, municipal acts included, has an "Act
  Summary" ("ACT044 Act Summary.pdf" beside "ACT044 As Enacted.pdf"), and a veto that stands a "Vetoed Bill Summary"
  ("H-0091 Vetoed Bill Summary.pdf" in the bill's folder). Labels: "From the Office of Legislative Counsel's summary of
  the act." / "... summary of the vetoed bill." / "... statement of purpose of the bill as introduced." The summaries'
  disclaimer, title, subjects and effective date are left out; paragraphs are found by short last lines.
  robots.txt (read 2026-11-22): "Crawl-delay: 30", and only four status-page loaders barred; /Documents/ is allowed. So one
  PDF every 30 seconds, 8 minutes a run (about 16), each read once; a missing summary (404: they come weeks after the act)
  is asked again weekly for a year. Order: act summaries, veto summaries, then statements of laws, of bills that passed a
  house, then the rest, newest session first. About 2,500 PDFs for 2023-26 (404 act summaries, 18 veto summaries, 2,488
  bills as introduced, less the laws' statements once their summary is in): about two weeks of runs for the first copy.
  Locally only a dozen documents were read (2026-11-22): 8 bills had text, from 0.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** states/legiscan_convert.py's `work_out()` (states/LEGISCAN.md); "House concurred in Senate proposal of amendment with proposal of amendment" makes the House the one that changed it (H 81 of 2023-24; "House message:" lines are filed under the other house). 5 in 2023-24, 3 in 2025-26 (2 in conference: H 740's report adopted by the Senate only).
- **The Legislature's API (key received 2026-11-30; used since the same day):** https://legislature.vermont.gov/api/v1/, header
  "Authorization: Bearer <key>" (~/.vt_api_key; GitHub secret VT_API_KEY once a download uses it). Spec:
  /swagger/api/v1/swagger.json (docs /docs/api/v1/index.html); no rate limit or terms stated beyond keeping the key secret.
  Two endpoints: `bill/list?Biennium=2026` (every bill of the biennium in one response, 924 KB for 2025-26's 1,288 H, S
  and PR: number, title, introduced, ActNo, Passed "House"/"Senate"/"Both", Vetoed, the last action with its date) and
  `bill/id?Biennium=2026&billId=H.141` (one bill, about 0.3 s: StatusHistory, the same lines LegiScan copies, with names
  and committees in [brackets] and governor's lines dated by their own day; RollCallVotes as tallies only, no names;
  Sponsors with lead/co; Documents, every PDF the bill has, with "enacted" and "summary" (the Act Summary) for laws and
  the Vetoed Bill Summary). Bienniums 2010-2026 (and 2010.1, 2018.1, 2021.1 special sessions). It has no committee
  hearings, members or member-by-member roll calls (LegiScan's roll calls have them).
  **How it's used:** states/vt/fetch_api.py (first in the LegiScan job, at most 10 minutes a run, one request a second)
  reads each biennium's list every run (a finished one daily) and then only the bills whose list entry changed, plus
  laws and vetoed bills without their summary weekly for a year; into data/vt/api/<biennium>/ (list.json, last_checked,
  bills/H.141.json, each with the list entry it was read for, so a cut-off run resumes). convert.py's `bills()` gives each
  LegiScan record the API's history (brackets dropped: the same words as LegiScan's copy) unless LegiScan's has a later
  day, the Act number from the API's "enacted" document or ActNo (`act_of()`), and adds bills only the API has yet
  (sponsors matched to LegiScan's people by name and house). texts.py asks only for the PDFs the API lists (`documents()`),
  so a summary not yet written costs no request. Still from LegiScan: roll calls with names, hearings (`calendar`), people.
  **The first copy, finished 2026-12-01** (GitHub's LegiScan job, about 6 runs, 0 failed): every bill the API lists, 2023-24's 1,207 and 2025-26's 1,288, saved with its record; since then each run reads 0. The next biennium's list ("2028", asked from November of an even year) answers HTTP 500 until its bills are numbered (prefiling): expected, and skipped.
  **Compared 2026-11-30** (every bill, with and without the API): the same records, laws (213 and 191) and vetoes; it
  corrects H.890 of 2023-24, whose LegiScan history is another bill's (a commerce bill whose veto was sustained): the API's
  is the health insurance claims bill introduced, passed and delivered on June 17, 2024 in the veto session and signed June
  28 (Act 185), so the "history stops before the governor's final action" patch in classify() no longer applies to it;
  S.89's House passage of May 9, 2023 (LegiScan's "Read Third time" in capitals wasn't read); and two House roll calls of
  2025-26 (S.218, S.64) whose result line LegiScan put before its question. The API's order within a day differs from
  LegiScan's here and there (H.955: the roll call before "Third Reading ordered"), which classify() now allows for.
  LegiScan's getBill for Vermont (2026-11-30): legiscan.py's `own_copy()` puts a Vermont bill the API already has, and
  every resolution, in the last tier (read from the day's leftover allowance, for its hearings, else with Sunday's
  dataset), unless the API lists more roll calls than LegiScan's saved copy has: those still go first, for members'
  votes. Simulated on 2025-26 (every bill changed, all with major actions): 1 read first instead of 1,717.

- **Bills about one place (2026-12-01, states/places.py):** Vermont is in `LOOSE_STATES` ("Colchester Fire District No. 3", Essex Junction a city since 2022, `NEW_PLACES`): 4 more of 2023, all read.
- **Constitutional amendments, the Proposals (2026-12-02).** LegiScan doesn't carry them, but the Legislature's API does
  (states/vt/fetch_api.py already saved them: api/<biennium>/bills/PR.<n>.json, BillType "PR"). convert.py now keeps
  them as records of kind "amendment" (tagged "const"), numbered "SPR3" (a record's number has to start with its house;
  Proposals start in the Senate; shown "PR 3" by billfacts.js's numText() and issues_site.py's shown(); the links say
  "PR.3"). Passages: the Senate's "Proposed Constitutional Amendment agreed to on roll call, Passed -- Needed 20 of 29 ...
  Yeas = 28, Nays = 0" and the House's "Adopted in concurrence" (its roll call on the line before or after); stage 3 when
  both houses adopted it, never the governor's stages. "Delivered to Secretary of State ... pursuant to Vermont
  Constitution, Chapter II, section 72" stays a plain line. 2023-24: PR.1-5, PR.3 (collective bargaining) and PR.4
  (equality of rights) adopted by both houses; 2025-26: PR.3 and PR.4 adopted again (linked to 2023-24's by title), and
  went to the voters on November 3, 2026. Rules (profile.js): the Senate by two-thirds and the House by a majority in a
  biennium of the four-year time lock, then a majority of each house in the next, then the voters (Ch. II, Sec. 72);
  `amendmentNext` is the next biennium. Results in states/vt/ballot_results.json from the canvassing committee's official
  report: Prop 3 approved, 73.94% of yes and no votes (69.25% of all ballots counted); Prop 4 approved, 78.60% (73.96%).
  No member-by-member roll calls (LegiScan has none for Proposals; the tallies are in the history lines).
- **Veto letters (2026-12-02):** states/vt/vetoes.py reads the House and Senate Calendars, which print the governor's
  letter ("Text of Veto Message" / "Text of Communication from Governor") when a veto comes back:
  /Documents/<biennium>/Docs/CALENDAR/hc250613.pdf (House) or sc250613.pdf (Senate), the day the API's history names
  ("On Notice Calendar", else the Action Calendar). One PDF every 30 s (robots.txt's crawl delay), each read once and kept
  as text in data/vt/vetoes/<biennium>/; at most 4 minutes a run, in the LegiScan job after Maine's. Kept: the reasons,
  without "Pursuant to Chapter II, Section 11 ..., I'm returning H.91, ..., without my signature." and the closing "For these
  reasons, I'm returning this legislation without my signature ...". Read locally 2026-12-02: 2025-26 9 of 13 (the four
  vetoed after the 2026 adjournment, H.710, H.817, S.190, S.230, are on no calendar yet; the governor's 2026 page doesn't
  exist); 2023-24 five read from two calendars, the rest come with GitHub's runs. The House Calendar of 2023-06-20 printed
  H.509's letter under H.305 too: a letter that names another bill in its opening isn't used, so H.305 has none.
  Overridden vetoes keep the letter (the converter asks for them; the shared LegiScan code asks only for vetoes that
  stand). The governor's year pages (governor.vermont.gov, 2023-25) link the same letters and weren't needed.

- **Identical House and Senate bills as one record (2026-12-02):** members sometimes introduce the same bill in both
  houses (H.7 and S.13 of 2025, termination of parental rights in an adoption, each drafted by Legislative Counsel), and
  neither LegiScan nor the API names a companion; titles alone won't do ("miscellaneous agricultural subjects" is many
  bills). `twins()` in convert.py: states/twins.py's `same_words()` on each bill's whole text as introduced: texts.py now
  keeps with each "As Introduced" PDF it reads `full` (`full_hash()`: the words from "An act relating to" on, without the
  line numbers, running heads, "H.7", "2025", "Page 2 of 2" and the drafting number "VT LEG #378723 v.1", which differ
  between a House and a Senate copy; the sponsor and statement of purpose come before the title), and its queue reads the
  possible twins for it (`possible_twins()`: an H and an S bill whose official title only the two share, introduced
  within 60 days: 170 bills of 2023-24, 178 of 2025-26), even when a summary makes the statement unneeded or it was read
  before the hash was kept, ranked with the laws' statements, after the act and veto summaries: about 350 PDFs at one
  every 30 seconds, some 22 runs. A pair: the same hash, the only two, within 60 days, the titles the same now, never two
  that both passed both houses when either was amended (a proposal or recommendation of amendment, an amendment agreed
  to); no appropriation bills; then `choose()`.
  - Measured 2026-12-02: 30 random possible-twin pairs, their 60 PDFs read here at the crawl delay: 15 the same in full,
    all the same proposal (S.27 / H.112 of 2025, medical debt relief, Act; S.160 / H.541 of 2023, education property
    taxes after the floods, Act; H.399 / S.91 of 2025, tenant rights; S.35 / H.107 of 2023, Hartford's TIF district). 15
    differ and stay apart, many in small drafting differences only (H.416 / S.121 of 2025, kratom: "Department for
    Health" / "of Health", "web page" / "webpage", a doubled "that"): the rule is strict on purpose. So expect about half
    the same-title pairs, some 40 a biennium, as GitHub's runs read them. data_check vt with the 15: 0 problems.
- **Floor calendars (2026-12-02; convert.py's `agendas()`, `floor_read()`).** No new download: the House's history
  lines (the Legislature's API, and LegiScan's where it's older) "Action Calendar: Third Reading" (or "Favorable with
  Amendment", "Senate Proposal of Amendment", "Unfinished Business" ...) put the bill on that day's Action Calendar, and
  "Action Calendar: Action postponed until March 12, 2026" (or "3/12/2026") names the day it comes back. The latest per
  house counts (states/floorcal.py's `named()`), unless a later House step comes before it. Measured against the House's
  other steps (lines without "Calendar"): Action Calendar day, acted that day 93% (2023-24: 712 lines; 2025-26: 626),
  within 2 days 97-99%; postponed-until days 100% (22) and 95% (130). Postponed days are set votes; Action Calendar days
  "listed", since whether the line reaches the API before its day is unverified (the PDFs,
  legislature.vermont.gov/Documents/<year>/Docs/CALENDAR/hc<yymmdd>.pdf, posted the evening before at crawl delay 30,
  would give the lead time: not read). Notice Calendar lines aren't used (the action comes on a later day they don't
  name; notice to action the next House day about 68%), nor the Senate's ("Entered on Notice Calendar", no day). Check in
  January 2027 when "Action Calendar:" lines appear.

- **Committee tallies from the calendars (2026-12-02; states/vt/calendars.py; notes/committee-votes-survey.md):** each
  committee report a House or Senate Calendar prints ends with the committee's tally, "(Committee Vote: 5-3-1)" (yeas,
  nays, absent); names aren't published. calendars.py reads only the calendars of the days the Legislature's API puts a
  bill on a Notice Calendar (where a report first appears; about 250 a biennium), one PDF every 30.5 seconds (robots.txt's
  30), each once, at most 4 minutes a run and only when the LegiScan job has 12 minutes left (.github/states.json), into
  data/vt/calendars/<biennium>/. A report's committee is the "for the Committee on X" just before its tally (a bill can
  carry several: S. 206 of 2026, Health and Welfare 5-0, Finance 4-3, Appropriations 7-0); the first calendar printing it
  gives the day. convert.py adds them as kind "C" votes with no names; an "ought not to pass" report is turned round ("F").
  Tested 2026-12-02 on two calendars (hc260212, sc260317; two requests): 27 of 28 tallies read (the other is a joint
  resolution's, not a record), committees checked against the text. Bills only (joint resolutions and Proposals left
  out). The rest come with GitHub's runs. `python3 test/data_check.py vt`: 0 FAIL.

## Speaking up at a hearing (2026-12-03)

The owner's "yes" (2026-12-03): each committee's address from its own official page. states/committee_emails.py reads
legislature.vermont.gov's committee menu (House and Senate standing committees; the ethics and harassment panels left
out) and each /committee/detail/<year>/<id> page once a week from GitHub at robots.txt's 30-second crawl delay (at most 5
minutes a run, so the first full read takes three runs), taking the mailto: of the person named "Committee Assistant",
and only a @vtleg.gov or @leg.state.vt.us address, into data/vt/committee_emails.json; convert.py's `agendas()` puts
`{"email"}` on each committee meeting. House Appropriations's page names a Fiscal Analyst and a Senior Staff Associate,
no Committee Assistant: no row for it. The bill panel's "Or email the committee" row (profile.js's `testify`) drafts
"Testimony on <bill>" to that address and closes 24 hours before the meeting. Source for the tip: the Legislature's
"Information for Witnesses" sheet (House Judiciary's, September 2026): witnesses are invited; written comments go to the
Committee Assistant as a PDF at least 24 hours ahead and "will be posted to the Committee's website".

- **The governor's copies of veto letters (2026-12-07).** states/vt/vetoes.py's `_governor()`: for a vetoed bill no
  calendar has printed, the press release of the veto's day (/press-release/action-taken-governor-phil-scott-legislation-
  june-17-2026; the day from the API's "Vetoed by Governor on [June 17, 2026]" or the Senate's "Governor vetoed bill on
  [...]") and the year's list (/governor-scotts-blog/action-taken-governor-scott-bills-during-2026legislative-session:
  2026's has no hyphen before "legislative", 2025's has) on governor.vermont.gov (robots.txt: "User-agent: *" allows all
  but Drupal's paths; it names AI crawlers like ClaudeBot, not our User-Agent), 3 s apart. The letter's PDF ("/sites/scott/
  files/documents/H.710 Veto Letter.pdf", sometimes inside an Outlook safelink) is kept as text, data/vt/vetoes/2026/gov-
  H710.txt (its address on the first line); "Dear ...:" to "Sincerely," less the letterhead's foot and page two's head. A
  calendar's copy, once there, comes first. Read locally 2026-12-07: H.710, H.817, S.190, S.230, the four vetoed after the
  2026 adjournment: 2025-26 now 13 of 13. A bill found on neither page is asked again a week later.
- **Decision (the owner, 2026-12-07):** use the governor's site, governor.vermont.gov, for veto letters as wired above.

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

Two in the light files, from the Legislature's API ("Biennium" 2018.1 and 2021.1): 2018's (24 bills, 11 laws, Acts 1-11;
the budget H.13 vetoed, H.16 law without a signature) and November 2021's (S.1, Act 1). The API's lines for 2018 write "Read
Third time and Passed" and "Allowed to go into effect without the signature", which convert.py now reads.
