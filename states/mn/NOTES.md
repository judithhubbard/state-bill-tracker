# Minnesota

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Minnesota (built 2026-11-09):** `python3 states/mn/fetch.py` reads
  the Revisor of Statutes' bill status API and the House's, Senate's and Legislative Reference Library's pages (see its
  docstring) into data/mn/<first year>/; `python3 states/mn/contacts.py` (add it to states.json's run after fetch.py) builds
  the contacts; `states/mn/towns.py` was run once. A page per two-year Legislature (`YEARS = 2`; the 94th is 2025-26):
  sessions from January (odd years; the second Tuesday since 2025) or February (even years, set by resolution: `STATE.dated`
  holds each year's opening day, add each year's) to the Monday after the third Saturday in May (`adjourns()`). Special
  sessions are included on their Legislature's page (decided 2026-11-09, so the 2025 budget doesn't look as if it never
  passed): the 2025 First Special Session (data/mn/2025-s1, June 9, 2025) passed most of the budget, 15 laws (its chapters
  1-15, none missing), from bills numbered HF 1 and SF 1 again. They're numbered "HFXA2"/"SFXA17" (`special_num()`, the
  shared form since 2026-12-10, states/special.py: marked, out of the statistics; "HFS2" until then, and still in the light
  files of 2015-22; `STATE.numText()`, `specialOf()` read both), with no `chapter` (their laws are
  "Laws 2025, First Special Session chapter 3", in the history and the law link), House votes from the special session's
  folder and Senate votes from the regular journals. Regular-session omnibus bills whose content passed there instead get
  a history line ("Passed instead in the 2025 First Special Session as HF 2 (1st Special Session chapter 3)",
  `link_specials()`): matched by identical description, plus `SPECIAL_LINKS` for the same budget area worded differently;
  13 bills, 4 of them numbers reused for different 2026 laws (HF 2433, HF 2438/SF 2082, SF 2077, HF 2484), which stay laws.
  The notice and How's "About this data" say so (`STATE.specials`). Resolutions are left
  out (HF 197 of 2023, the ERA memorial, has a "Resolution 1" law number). `states/mn/convert.py`: House Files and their
  Senate companions (COMPANION_TYPE/NUMBER, mutual pairs only) are one record, lead = the number that got further, each
  keeping its own history. Each number's record has one list per house; each list copies the other house's messages
  ("Senate accedes", "House conferees", "Senate adopted conference committee report, bill repassed"), which are dropped,
  except "Returned from Senate (with amendment)". The governor's lines come from the bill's own house's list (the other's
  dates can differ by a day; a mistyped year, "05/27/226" on HF 4591 of 2025-26, takes the other list's date). A House
  motion's outcome is the next line ("Motion to re-refer" X, "Motion did not prevail" is not a referral). The Senate writes
  one passage several ways on a day ("Senate adopted CC report and repassed bill" 39-26 and "Third reading" 40-25: one
  vote, the "Third reading" tally); "Senate concurred" alone is agreement, not the repassage (SF 4225 of 2023-24 never got
  its repassage: the constitutional deadline). Passed both houses: the first house's "Returned from" line without
  amendments, its repassage after agreeing to the second house's amendments, the same conference report repassed by both,
  or the governor; a second house that amended the bill (in committee, by Rule 45 to match its own text, or on the floor)
  and then passed it "plainly" still needs the first house (HF 1587 of 2023, SF 1943 of 2025). Laws are chapters numbered
  through the Legislature (2024 continues 2023), from the governor's approval; vetoed bills and constitutional amendments
  get chapter numbers too. Totals (`python3 -m states.mn.convert`): 2023 73 laws + 1 veto (HF 2369, chapter 65, Walz's only
  veto of 2023-26 on the LRL list) + 1 amendment (HF 1900, chapter 67) = chapters 1-75; 2024 52 laws, chapters 76-127;
  2025 39 laws, 1-39; 2026 91 laws + 1 amendment (HF 3900, chapter 114) = 40-131: none missing, no line-item vetoes.
  Constitutional amendments are bills ("constitutional amendment proposed"), tagged "const": a majority of each house's
  members, then the next general election (`amendmentOnce`, `ballotEvenYears`). Votes: House floor votes member by member
  from house_votes/ (passages matched 264 of 268 in 2023-24, 271 of 272 in 2025-26), the Senate's from the journal text
  (`senate_rolls()`: roll calls after "The question was taken on the (re)passage of the bill"; 190 of 190 and 202 of 202, every
  name list adding up to its tally); House names ("Anderson, P. E.") are tied to members through the authors lists'
  LEGISLATOR_KEY, Senate names by last name; members voting that day but not on the bill show as not voting. Only current
  members are listed (2023-24: 81% of House and 92% of Senate names tied to a seat; 2025-26 99%). Committee votes: the
  House committees' roll calls from their minutes (2026-12-02, below); the Senate's committees publish names only rarely.
  "What it does": the newest House Research or Senate Counsel, Research and Fiscal Analysis summary of either number (PDF text:
  page furniture dropped, lines rejoined, lost "ti"/"fi" ligatures (U+FFFD) put back from the summaries' own words; House
  Research's section tables cut to each section's heading and first sentence; 4,000 characters at most), about a third of
  records; otherwise the Revisor's one-line description, the summary line, is all there is. Titles: the description's first
  clause when long. Seats: "S:12"; House districts 12A/12B are numbered 1-134 ("H:23" = 12A, `profile.house_seat()`) and
  data/mn/district_names.json gives the page their names (tracker.html's `DNAME()` treats "12A" as a number: "District 12A").
  The public site looks up an address (the Census geocoder answers "12A", matched to these names by tracker.html's `censusDistrict()`); `findReps` links the LCC's district finder on the Claude copies. Places: about 850 cities and
  the 87 counties, separate Senate and House lists. Balance: the House is tied 67-67 with a power-sharing agreement (Speaker Lisa
  Demuth, R; each committee a Republican and a DFL co-chair: the first listed is the chair on contact cards), so
  legislatures.json marks it `coalition` with a `note`; Senate DFL 34-33. DFL is counted as Democratic. Leaders: Speaker
  Demuth, Senate Majority Leader Erin Murphy (the 95th Legislature chooses its own in January 2027). Governor Tim Walz (D),
  3 days (Sundays excepted) in session, 14 days after adjournment for bills passed in the last 3 days, then a pocket veto;
  item vetoes on appropriations; override two-thirds. The governor's phone ((651) 201-3400) and address are from general
  knowledge: mn.gov's contact page doesn't answer automated readers; not checked by the owner. If a new governor takes office
  January 4, 2027, add them to `GOVERNORS` and legislatures.json.

- **Committee votes by member (2026-12-02; notes/committee-votes-survey.md): the House committees' roll calls from their
  minutes** (`states/mn/minutes.py`, run after contacts.py in the job, at most 20 minutes a run). House committees vote
  by voice unless a member asks for a roll call; the minutes (www.house.mn.gov/Committees/minutes/<committee id>/<meeting
  id>, HTML; robots.txt bars only /Fiscal2/) then print it by name: "AYES:" and "NAYS:" lists ("TORKELSON, Paul, GOP
  Chair", "ANDERSON, Paul (GOP Co-Chair)", "COULTER, Nathan (ABSENT)", a surname alone, or a whole list on one line) and
  the count ("On a vote of 14 ayes and 13 nays, THE MOTION PREVAILED.", "There being 15 ayes and 13 nays", "With seven
  ayes and seven nays, the MOTION DOES NOT PREVAIL.", "11 Nays and 12 Ayes"). Each committee's list
  (/Committees/minutes/<id>, the ids in committees_house.json) is read once a day for the current Legislature (a past
  one's once), each meeting's minutes once, saved as text in <first year>/minutes/ with minutes.json. Only a roll call on
  the bill's own motion counts: that it be placed on the General Register (or Consent Calendar), re-referred, or
  recommended to pass; never an amendment, a lay-over, or a competing motion (one sending the bill somewhere other than
  where its own motion, the one renewed at the end, sends it: "Representative Acomb moved that HF1218 ... be re-referred
  to the Environment ... Committee" while the chair's motion was the General Register). The names must number the
  count. convert.py's `committee_votes()` adds each as `["H", "C", committee, meeting day, ayes, nays, listed, "P"/"F"]`:
  nays "N", pass "B", absent or excused "A", and members listed at the meeting's start but in neither list "A"; names
  tied to seats through the committee's member list (a past Legislature's has none, so 2023-24's stay "H?Name").
  Measured 2026-12-02 on the owner's computer (the same requests the job makes): 2025-26, 775 of 815 meetings read, 331
  roll calls asked for (most on amendments), 69 on a bill's own motion, 48 of them failed (the tied House of 2025-26:
  7-7 in many committees; a motion needs a majority of the members); 2023-24, 854 of 1,075 read, 20. Ten checked by hand
  against the minutes, member by member: HF3454, HF3822, HF3547, SF856 (twice), HF3441, SF3832, HF3393, HF5, HF100: all
  right. `python3 test/data_check.py mn`: 0 problems (a LOOK: one Taxes vote counts 25 members for its usual 23).
  The Senate's minutes (www.mnsenate.gov) give only tallies; its names appear only in a few Rule 12.10 "Report of vote
  in committee" PDFs a year at the Legislative Reference Library: not read.
- **Committee agendas (2026-11-22):** `agendas()` in states/mn/fetch.py (the current Legislature, every run, two requests)
  reads the House's schedule page, www.house.mn.gov/Schedules/All (HTML, every posted meeting of House committees and
  the joint commissions; each card's "Bills Added" links name the bills, `ssn=` the special session; else the HF/SF
  numbers in the agenda text; "Hearing Canceled" cards and floor sessions left out), and the Senate's schedule API,
  www.mnsenate.gov/api/schedule/range/<yesterday>/<3 weeks ahead> (the JSON behind its Vue schedule page: each agenda
  item's bill_type "S.F."/"H.F." and bill_number "0042"; "Meeting canceled" revisions and floor sessions, cmte_id 1, left
  out), into data/mn/<first year>/agendas.json, `{"HF743": [["House Commerce Finance and Policy", "2026-03-10T08:15:00"]]}`
  (House and Senate committees prefixed; commissions keep their own names); `agendas()` in convert.py keeps today's and
  later. A house whose schedule fails keeps its entries from the last file. Agendas are posted a few days ahead (the
  Senate's `public_notice_date` about four days before). robots.txt: house.mn.gov bars only /Fiscal2/, mnsenate.gov has
  none. Tested 2026-11-22 against March 10, 2026's House day page (same cards; 17 meetings, 54 bills) and the Senate's
  API for February 17 to March 10, 2026 (97 meetings, 179 bills): all 233 numbers match records. The live pages had only
  interim commissions (14 meetings, no bills). Untested live: the House's /Schedules/All with a session's worth of
  meetings (size), and special-session numbering.
- **The next Legislature (2026-11-22):** Minnesota has no prefiled bills; the Revisor lists session 0952027 already, with no bills (2026-11-22). fetch.py asks for its first bills each run (`has_bills()`, two searches) and makes its folder only then; a new Legislature with no bills on file, or in its first January, never holds Minnesota off the site (`holds()`), and members are read daily that January (`MEMBERS_DAYS`) so the new members replace the old within a day of the swearing-in (January 12, 2027).

- **"What it does" from the bill's own text (2026-11-26):** records with no House Research or Senate summary get a lead
  quoted from the bill as introduced (`states/mn/billtext.py`, states/billtext_lead.py): the Revisor's page for version 0
  (TEXT_VERSION_LIST), each `div.bill_section` a section ("newstatute" is new law; "... is amended to read:" marks new
  wording `<ins>`, so only its new whole sentences count); headings, subdivision numbers, effective dates and the
  screen-reader words are left out. One number per companion pair. fetch.py runs it after the summaries, for the current
  Legislature's regular session, at most 8 minutes a run through `request()` (robots.txt, a second apart); convert.py
  uses a lead only for a record with no summary. Sections in data/mn/<first year>/leads.json. A lead that would only
  name the statute amended ("Amends Minn. Stat. § 268B.185.", SF 5200; 28 of 197 in the local 2025 cache) is left out
  since 2026-11-30.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** from the lead number's own steps (`work_out()`, never its companion's: a pair each passing its own house isn't one): the second house passed it amended (or amended to match its own under Rule 45), "Returned from the Senate with amendments", or a conference asked for, and no repassage of both (`need` still set); `conf` when it went to conference. 7 in 2023-24 (4 in conference; SF 4225, not repassed by the deadline), 10 in 2025-26 (8; HF 2431 and SF 1832, passed instead in the special session). Checked: SF 4225 of 2023, HF 2431 and SF 1832 of 2025.

- **The whole summary, linked under "What it does" (2026-12-01, `summaryLink()` in profile.js):** the record keeps each
  section's heading and first sentence, 4,000 characters at most, so a bill whose "What it does" is a summary links to
  it whole: House Research's PDF (www.house.mn.gov/hrd/bs/94/hf0002.pdf, the file hrd.json lists), or the Senate's at
  the address the Revisor's page gives (www.mnsenate.gov/departments/scr/billsumm/summary_display.php?ls=94&session=
  regular&body=Senate&billtype=SF&billnumber=2&ss_year=2025, which opens the PDF; the year is the bill's, as the
  Revisor's: the summary's own year, 2026 for SF 2197's second, answers 404). The number is the one the label names (a
  companion's summary links to the companion's), only when that number is among the record's versions; regular
  sessions only. Each office keeps one summary per bill (the Senate's 979 of 2025-26: one bill with two), so there is
  no "every version" page; the Revisor's page links both, one click further.
- **Older years' "What it does" (2026-11-30):** states/mn/light.py's `what()` reads House Research's summaries of the
  90th-92nd Legislatures (billsum.aspx?ls=91&filter=AllHF and AllSF, then each PDF; 1,674 House files listed for the
  91st) through convert.py's `hrd_text()`; the Senate's summary API lists almost nothing before 2023. Sample of 2019-20 (832
  bills asked, 240 with a summary): issue matches 23 -> 46; 16 of 23 new matches right (wrong: passing mentions in
  omnibus and COVID bills, a liquor bill's "political action committee", a hospital moratorium as health insurance).

- **Bills that went into an omnibus law (2026-11-30):** House Research's and the Senate's summaries of an omnibus bill name
  each provision's source bill ("[H.F. 764]", "[SF2882, Cwodzinski]", "(SF 2393)", "(HF3882, sec. 1)"). states/mn/folded.py
  reads the downloaded summaries' whole text (the record's "What it does" is cut at 4,000 characters) and the profile's
  `part_of_cited()` gives them to states/part_of.py: a cited bill that didn't reach the governor is "Passed as part of
  S.F. 2909" when the summarized bill became law. Guards (each from a case): the summary's date must be in the law's own
  year (H.F. 2433's May 2025 summary vs. its 2026 chapter 117; SF 2511's 2025 liquor summary vs. its 2026 chapter 48);
  a companion's summary counts only when the two descriptions share a word (S.F. 200 of 2023, "Judiciary Policy Provisions",
  vs. its companion H.F. 447, chapter 73, "Legislative enactments"); the cited bill's description must share a word with
  the summary's words around the citation (S.F. 2909's "[H.F. 1803]" after an expungement provision, a slip for 1083); no
  chains (H.F. 1082 of 2025 gave H.F. 2432 only its victims' money). 2023-24: 104 bills into 7 laws (S.F. 2909 61, S.F.
  4097 22, S.F. 3492 8, H.F. 5216 7); 2025-26: 21 (H.F. 2432 15, S.F. 1959 6). Checked against the Revisor's enacted text
  of Laws 2023 ch. 52, Laws 2024 ch. 114 and Laws 2025 ch. 35 (three pages read once, 2026-11-30): 19 of 20 sampled
  provisions there; earlier, H.F. 1376's reward fund and H.F. 750's license suspension weren't found (a conference can
  drop a provision the House's engrossment had).
  **More wording (2026-12-03):** the Senate's summaries also list sources in words ("This article includes provisions from
  S.F. 828 (Boldon), S.F. 1915 (Boldon), ...", "This section incorporates language from SF 1474", "Contains the language of
  HF1703", "(contents of S.F. 3407 1st Engrossment)": folded.py's `LISTED`), under the same guards: 23 more citations
  (SF 538, the National Popular Vote compact, SF 1621, the Nursing Home Workforce Standards Board, and SF 207, meat and
  poultry workers, from the 2023 elections and labor bills' summaries, all right); 2023-24's bills marked 104 -> 108 (most
  name the Senate's companion, S.F. 1362 or S.F. 4223, which isn't itself the law). Still not done: a dead bill's text
  inside a same-session law's text (the statutes' history notes, "2023 c 62 art 4 s 124", would say which sections a law
  changed, but not whose text it was: needs the bills' texts, as California's comparison); the 2025 special session's
  summaries cite no source bills; a summary dated in another year than the law (SF 2511 of 2026) stays skipped.

- **Older years' bills that went into an omnibus law (2026-12-01):** the light files of 2015-22 carry `partOf` from House
  Research's summaries of each session's omnibus laws, read by folded.py's own rules: states/mn/light.py's `cited()` (`python3
  -m states.mn.light 2015 2017 2019 2021`; about 90 requests a run, 3 minutes), kept in light_outcomes_<session>.json's
  "cited", which `part_of_cited()` reads when a session has no data folder. 2015-16: 28 bills (SF 878, public safety, 24;
  SF 1238, liquor, 4); 2017-18: 39 (HF 470, public safety); 2019-20: 36 (the First Special Session's SF 8, public safety,
  32; SF 10, state government, 4); 2021-22: 4 (HF 1952's veterans article). Most older summaries cite nothing (the 2021
  special session's none). Companions from LegiScan's "Similar To" and Open States' related bills (`MATES`): the Revisor's
  status records didn't answer the owner's computer (TLS, 2026-12-01). folded.py's `dated_old()` reads the summaries' dates
  in their layout until 2018. Two staff slips left out (`NOT_CITED`: "[H.F. 1145]" for 1148 in 2017, "[H.F. 1339]" for 1399
  in 2019, each matched only by "provided"/"provisions"). states/LIGHT.md has what's left.

- **Omnibus asks (2026-11-30):** `omnibusAsks` and `itemVeto` in profile.js. build_data.py's `omnibus_comms()` finds five
  committees whose omnibus laws took in 5 or more of their bills: House Public Safety Finance and Policy (2023-24: S.F. 2909
  and H.F. 5216, 68 bills; 2025-26: H.F. 2432, 15), Senate Judiciary and Public Safety, House Commerce Finance and Policy and
  Senate Commerce and Consumer Protection (S.F. 4097, 22), House Judiciary Finance and Civil Law (S.F. 3492, 8). While a
  session runs, a summary of an omnibus bill as a house passed it marks the bills it names "Now part of" (2025's, read as if
  running: 63 bills into SF1740, HF2442, HF2300, SF3545 ...), and their panels ask its conferees (from "House conferees:
  ..." lines) to keep or drop them. Ways and Means and Senate Finance are left out (most omnibus laws go through them).
- **Contacts (2026-11-30):** every member's phone and page from the member lists; five representatives have no email
  there (Dippel, Finke, Keeler, Lee, Rarick) and their House pages offer only the House's email form, so contacts.py
  gives them that form (`HOUSE_FORM`, /members/emailform/<id>).

- **Older years left at the governor's desk, settled (2026-11-30):** 2015 and 2017's 9 bills from the Revisor's bill status records. states/mn/light.py's settle(), kept in states/mn/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).

- **Older years' law counts against the session laws (2026-12-01):** the Revisor's session-law lists
  (www.revisor.mn.gov/laws/<year>/<0 or special session>/: chapter, bill, presentment day, "Veto" FULL or LINE) number
  vetoed bills too (HF 234 of 2017, chapter 8, vetoed March 20, 2017). The regular sessions' light records match them
  exactly: 2015-16 184 laws / 5 vetoes, 2017-18 182 / 32 (214 chapters), 2019-20 118 / 0, 2021-22 99 / 0. The special
  sessions weren't in the light files (Open States' and LegiScan's regular sessions); states/mn/light.py's `specials()`
  adds each first-year special session's chapters as records numbered as the full sessions number them ("HFS1"), titled
  "... (2017 1st Special Session)", from the list and each bill's status record: 2015 1Sp 6 laws, 2017 1Sp 7 laws + SF 3
  vetoed, 2019 1Sp 13, 2021 1Sp 14. Now 190 / 5, 189 / 33, 131 / 0, 113 / 0. 2020's seven special
  sessions (20 laws; numbers repeating 2019's) came 2026-12-10 by `--specials` (`special_records()`): "HFXB5", `xs` 2 to
  8, each linking its law, out of the statistics. `chapters()` puts the regular sessions' chapters on
  2017-18's laws (Open States' file had 3 of 182). Kept in light_outcomes_<session>.json ("chapters", "specials").

- **Bills about one place (2026-12-01, states/places.py):** 160 more local bills of 2023-26 placed (all read): a bare name is the city when the only other place of that name is a township ("Duluth; ...", not Duluth Township; `CITY_FIRST`), a city and township in one county count as one place (Rochester), bodies opening a title ("Duluth International Airport ..."), "Taylor Falls" for Taylors Falls; "Luverne to Pipestone" and "Alexandria Technical and Community College" left out. Left 114: colleges named for a city, "... Area" bodies, "Ramsey;" (a city and a county), grants with no place.
- **Veto letter (2026-12-02):** the one veto of 2023-26, HF 2369 of 2023 (chapter 65, rideshare drivers), copied by hand from
  the Legislative Reference Library's veto archive (www.leg.mn.gov/archive/vetoes/2023veto_ch65.pdf, the governor's
  letter to the Speaker) into states/mn/vetoes_by_hand.json, read by states/letters.py's by_hand(). No veto in 2024-26.
- **House floor calendar (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** The revisor's House action lists already downloaded carry "House rule 1.21, placed on Calendar for the Day"
  with the day in ACTION_DESCRIPTION ("Monday, March 17, 2025"), dated (from the journal) 1-4 days before in most cases
  (2025-26: 195 of 226; 31 the same day). The bill's latest such day is a vote set for that day unless a later line takes
  it off (re-referred, returned, laid on the table). Measured on every line: a third reading or passage in the House that
  day 83.6% in 2025-26 (226 lines), 85.5% in 2023-24 (200; 90.0% within 2 days); any House step that day 96.5-96.9%.
  Replayed with FLOOR_TODAY=2025-03-12: 22 bills (March 12 and 13). The Senate writes no such line (its Calendar and General
  Orders pages, www.mnsenate.gov/orders/, aren't read). Check in January 2027 how soon the journal's line reaches the
  revisor's data.
- **Senate floor orders (2026-12-02; fetch.py's `senate_orders()`, convert.py's `agendas()`).** The Senate's Calendar
  (www.mnsenate.gov/orders/calendar.html, the tenth order of business: bills for final passage) and General Orders
  (/orders/go.html, the twelfth: bills the Committee of the Whole may take up) are static pages rewritten for each floor
  session (no robots.txt). January to May, each is read at most every 2 hours (two requests), into
  data/mn/<year>/senate_orders.json; every bill on a page that names a day from today on is "listed" for that day. Not
  measured: on 2026-12-02 both said "(Currently, no bills.)" and no filled copy was read, so the parser is generic (a day
  "Monday, March 17, 2025" anywhere on the page; bills as "S.F. No. 1234" / "H.F. 56"); a page naming no day gives
  nothing. Check in January 2027 against a filled page. The Senate's schedule API (read for committee agendas) also lists
  floor sessions with their bills, but in a field it marks "DO NOT USE webcast_description values ... restricted to
  media department webcast-schedule usage": not read.

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** the Senate schedule API's live_video_link ("Livestream") and YouTube id (recording, kept in videos.json); the House's video is by room only.


## Speaking up at a hearing (2026-12-03)

House meetings only: fetch.py's testimony_address() reads the staff address(es) a meeting card's notice gives for testimony and handouts (not the amendments sentence; two in 2025-26's tied House) into the agenda entry's `{"email"}`, comma-joined; bills heard "invite only" (invite_only()) get none. The Senate's process wasn't determined.

## The money step (2026-12-05)

states/mn/money.py (its docstring has the rules and numbers), `moneyLine` and `fundCal` in profile.js (tracker.html's
moneyAhead() through STATE.moneyLine, and fundStep()). Sources read: Minn. Stat. 16A.11, subd. 1 (revisor.mn.gov); House
Research's "Making Laws: Making the Budget" (house.mn.gov/hrd/pubs/ML9_Budget.pdf); MMB's and the governor's dates for the
supplemental budgets (March 18, 2024; March 17, 2026).
- **Why a title, not a committee:** nearly every House committee is a "Finance and Policy" committee and the Senate's
  committees each write their area's omnibus bill, so being sent to one says little about cost, and omniComm() already
  gives a committee's own-passage and inside-an-omnibus shares. The Revisor's titles say what the bill does with money:
  "... and money appropriated" (it spends state money itself) and "bonds issued" (a building project paid for by state
  bonds, nearly always for one place). 2023-24 (the budget bills aside): 1,268 bills appropriate money, 17 became law on
  their own (10 more known to have passed inside an omnibus law, an undercount: the summaries cite few sources); 591 ask
  for bonds, 1 law on its own. 2025-26: 1,025 / 10 (+5); 445 / 1.
- **The line:** "Its title says it appropriates money. Few bills like this pass on their own (17 of 1,268 in 2023–24): the
  finance committees usually hold them for possible inclusion in their omnibus budget bills." (the calendar in the tip);
  bonds: "It asks for state bonds for a building project. Few bills like this pass on their own (1 of 591 in 2023–24):
  projects are decided together in the bonding bill." Both give the funding asks.
- **Whom to ask:** in each house, the chair of the last committee the bill was referred to there that writes an omnibus bill
  (from the version's referrals in order; not Rules, Ways and Means, Senate Finance, Taxes, or a policy-only committee such
  as House Education Policy); for a bonding bill, Capital Investment; else the House Ways and Means / Senate Finance chair.
- **Calendar (`fundCal`):** odd years, the governor's two-year budget, due the fourth Tuesday in January or, after a new
  governor's election, the third Tuesday in February (`newGov`: 2019, 2027; add 2031 by hand if a new governor is elected
  in 2030); even years, the supplemental budget, taken as March 17. Then the houses' finance committees (targets in March,
  omnibus bills in April), then the conference committees (May; June 30 in odd years). Each house's day is the middle one
  of its first passages of that year's omnibus budget bills, the final day the last one's final passage (money.py's
  `budget()`: 2023 House Apr 20, Senate Apr 19, final May 22; 2024 May 1, May 6, May 19; 2025 Apr 29, Apr 30, June 9 in the
  First Special Session; 2026 May 4, May 11, May 17). `sameSession`: the next Legislature's budget isn't asked about.
- **Not done:** MMB's fiscal notes (not looked into; house.mn.gov's robots.txt bars /Fiscal2/); which bills' money went into an
  omnibus bill beyond the summaries' citations; the 2027 session will be the first live check (January-May 2027).

- **Senate photos from the Senate's list (2026-12-30):** contacts.py takes each senator's photo from www.mnsenate.gov/api/members
  (`mem_bio_pic`, "35Abeler.jpg" under www.mnsenate.gov/graphics/, the files Open States linked; about 500 KB each, just
  under photos.py's HEAVY): 67 of 67. The House's list has no photo field; Open States' links (memberimgls94/<district>.gif)
  stay for the House.
