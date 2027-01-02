# Congress

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Congress (/us/, built 2026-11-16; on the front page's list, not its map):** `python3 states/us/fetch.py` reads the
  Government Publishing Office's bulk bill status files (www.govinfo.gov/bulkdata/BILLSTATUS/, no key; robots.txt bars only
  the site's machinery): one zip per Congress and kind (hr, s, hjres, sjres; about 150 MB for three Congresses) into
  data/us/<congress>/, downloaded again when the server's copy is a week newer (a finished Congress's, a month), plus each
  file the sitemap (sitemap/bulkdata/BILLSTATUS/119hr/sitemap.xml, per-file lastmod) shows changed since, into updates/;
  then each bill's own roll calls from the House Clerk (clerk.house.gov/evs/<year>/roll<NNN>.xml) and the Senate
  (senate.gov/legislative/LIS/roll_call_votes/...; neither site has a robots.txt), a second apart, each once (about 1,600
  for three Congresses; `--votes-minutes`); and the public-domain congress-legislators data (unitedstates.github.io/
  congress-legislators: members with their terms, offices, phones, contact forms; committees and their members) into
  data/us/members/. `python3 states/us/contacts.py` (in states.json's run after fetch.py) builds each Congress's contacts;
  `states/us/towns.py` was run once. A page per two-year Congress named by its first year (`YEARS = 2`; 2025 is the 119th,
  `P.congress_of()`); `C.CONGRESSES` runs from the 117th (2021-22, older than the shared window's 2023 but kept from the
  start, as California's 2021 is) to the current one, so the 120th is added on January 3, 2027 (its zips appear days
  later: a new Congress's missing zips don't mark it incomplete for 45 days). HR, S, HJRES and SJRES only (simple and
  concurrent resolutions don't make law); joint resolutions "Proposing an amendment to the Constitution of the United
  States" are tagged "const": two-thirds of each house, then three-fourths of the states, never the President
  (`amendmentOnce`, `amendmentDone` "Sent to the states"); none passed both houses in 2021-26. Companion bills (the
  CRS's "Identical bill", either side) are one record with both numbers (convert.py's `pair_identical()`; a group where
  more than one bill reached the President stays apart: none in 2021-26). `states/us/convert.py`: each action comes up to three times, the House's own line
  (codes like H11100, times), the Senate's (no code) and the Library of Congress's summary line with a numeric code and a
  prefix ("Passed/agreed to in House: On motion to suspend the rules and pass the bill ..."); they're one event when
  their wording matches (one a prefix of the other: the Library's copy can leave off "(text of amendment ...)") or they
  carry the same roll call, and the Library's codes decide the milestones: 1000/10000 introduced, 5000/14000 reported,
  5500/14500 discharged, 8000/17000 passed the House/Senate, 9000/18000 failed, 19500/20500 resolving differences,
  21000/23000 conference report agreed to, 28000 presented, 31000 vetoed, 33000/35000 failed over a veto, 36000 became
  law. Steps the shared code reads are written "PASSED HOUSE: <the line>", "FAILED IN THE SENATE: ...", "SIGNED BY THE
  PRESIDENT", "VETOED by the President", which profile.js's `actionWords()` words plainly. Debate, "motion to reconsider
  laid on the table", "Message on Senate action sent to the House" and the like are left out (`NOISE`, `NOISE_CODES`);
  the Speaker's conferee appointments are one line a day; "(text: CR H1126)" references are dropped. Committees: from the
  bill's committee list (referred, reported, discharged, markup; not one named only in a motion to commit); the House
  refers many bills to several committees, and a bill is on the floor when each has reported, ordered it reported (the
  markup's vote; the written report can come months later or never: since 2026-12-04, 309 bills of the 119th moved from
  stage 0 to 1) or been discharged, or it's placed on a calendar. Committee votes are tallies from the House's markup lines ("Ordered to be Reported (Amended) by
  the Yeas and Nays: 29 - 20."), no names; the Senate's, member by member, from its committees' written reports (below). Passed both houses: presented, a law or a veto, or the second house passed it
  unchanged, the first agreed to the second's amendment (not "with an amendment", which sends it back), or both adopted a
  conference report. Trap: the House's passage line doesn't always say it amended a Senate bill (S. 1383 of the 119th:
  "On passage Passed", with the House's substitute); a later "House amendment to Senate bill" or "motion to concur in the
  House amendment" (`AMEND_MSG`) says so, and it's still with the Senate (`passedIn` is then the house that changed it,
  as West Virginia's). Since 2026-11-29 such a bill also carries `differ` (that house's letter) and `conf` (a conference
  committee asked for since): the page says "Passed both houses, in different versions", draws a "Final version" step in
  the road, and asks the first house's leader and members about a vote on the other's changes, not the second house about
  a passage it already took (H.R. 2347 of the 119th: the House passed a tax bill in April 2026; the Senate passed it 62-33
  on November 19 with its permitting-reform text; it showed as "Passed one house (Senate)" with senators asked for a floor
  vote). Its companion S. 5395 is the CRS's "Identical bill" to H.R. 2347 as introduced (the tax text), so they stay one
  record, as the record says. **Vehicle bills (2026-11-29, the owner):** a bill whose text the second house replaced
  carries `rewrite`, [that house, the day it passed it, the earlier version in a few words] (`rewrite_of()`, `earlier_words()`):
  the second house passed it with changes after the first had passed it, its version has its own short or official title
  ("Short Title(s) from Engrossed Amendment Senate bill text", "as Passed Senate", "as Amended by Senate"; not the "for
  portions" kinds) sharing under 40% of its words (and initials: "FAA" meets "Federal Aviation Administration", so H.R. 3935
  of the 118th, the same FAA bill renamed, isn't one) with every title of the first house's own versions (not the
  "Short Titles as Passed House" kind without "(s)", which can be the final bill's), and, when the CRS has summarized the
  second house's version, under 45% of that summary's words are in the first house's summary. With no short title before,
  the summaries must say so (H.R. 1192 of the 117th, PRRADA, is the same bill named). The earlier version's words: its short
  title and its CRS summary's first sentence ("the Survivor Justice Tax Prevention Act, which excludes from gross income
  certain damages ..."), else its official title. Kept once the houses agree (stages 3-6). On 2026-11-29: 8 in the 117th
  (H.R. 3684, 4346 CHIPS, 4373, 4521, 6833, S. 1605, 3373 PACT Act, 610), 2 in the 118th (H.R. 2872, 815), 6 in the 119th
  (H.R. 2347, 5334, 6500, S. 1071 NDAA, 1318, 1383 SAVE America). Missed on purpose: substitutes on the same subject under the
  same title (H.R. 8404, the Respect for Marriage Act; H.R. 1, the One Big Beautiful Bill Act) and records with no title
  for the second house's version (H.R. 5376, the Inflation Reduction Act). **How different (2026-12-05, the owner):** each differ bill's two
  versions (the waiting house's engrossed text, "Engrossed in House" or its own engrossed amendment, and the other house's
  "Engrossed Amendment Senate"/"House", at BILLSTATUS's textVersions addresses on GovInfo) are read once by fetch.py's
  `differ_texts()` (a second apart, at most 3 minutes a run; only bills with an engrossed amendment and no enrolled bill:
  4 in the 117th, 3 in the 118th, 11 in the 119th, the same as the differ records) into data/us/<congress>/differ/, and
  compared on every build (states/us/differ.py, convert.py's `differ_how()`; GovInfo posts an engrossed amendment days
  to weeks after the vote, so data_check only LOOKs at a bill with no level for 30 days after its last passage: H.R. 4931,
  passed by the Senate with an amendment on 2026-12-07, had no text the next day): an amendment striking all after the enacting
  clause section by section (4-word runs, those many sections share left out; a section with the same heading in a title
  of the same name is the same provision revised), an amendment of a few lines by its size. Rewrote: under 40% of the
  first text's runs kept, or a `rewrite`; small: 85% or more both ways and nothing named. On 2026-12-05: rewrote 4
  (H.R. 4521 of the 117th, H.R. 1520, S. 1318, S. 1383), small 4, substantial 10 (H.R. 2317: 63% of the House's text
  kept). The page: "Rewritten by the Senate · House votes
  next", the House's steps dashed as "earlier text", "House vote on new text" as the join step, a line under the road ("The
  Senate replaced most of this bill's text on Nov 19, 2026. The House had passed it in April as ..."), the House asked to
  vote on "the Senate's new text", and "The Senate replaced its text" as the top news for anyone watching it. Trap:
  "disagree to the Senate amendment" contains
  "agree to the Senate amendment" (H.R. 4521 of the 117th showed as passed both houses until the match needed a word
  boundary). "Senate incorporated this measure in H.R. 2670 as an amendment" (S. 2226 of the 118th, the NDAA) is shown as
  "Passed as part of HR2670" (`endedNote()`), and the host gets a line; nothing else in the data says a bill went into
  another. Floor votes are the roll calls on the bill's own question (`own_vote()`: passage, suspension, agreeing to the
  other house's amendment, conference reports, overrides, the Senate's cloture votes and motions to proceed; not motions to
  recommit or table, amendments, "(SA 1623)" alternatives, budget waivers or cloture on suspending a Senate rule; the
  history keeps the record's words, which profile.js's actionWords() says plainly: "Senate vote to take it up failed,
  53–47 (60 needed)", docs/data-traps.md, 2026-12-08), member
  by member from the downloaded roll calls (House by bioguide id, Senate by LIS id, both tied to seats through the
  member data), else the tally in the wording. A Senate tie the Vice President broke (H.R. 1 of the 119th, 51-50) is the
  senators' 50-50 with "(the Vice President broke a tie)": the data check fails on tallies above a house's seats. Seats:
  the Senate's "S:6a"/"S:6b" (California's two senators by FIPS code, a for the lower Senate class), the House's "H:612"
  (100 times the FIPS code plus the district; at large "H:200"), the delegates' and Resident Commissioner's "H:1100" (DC),
  "H:7200" (Puerto Rico) and so on: listed with the House, marked `nonvoting` in the contacts, and left out of the House's
  party count (balance.py). data/us/district_names.json names them ("California's 12th", "Alaska at large"); `STATE.
  distPhrase`/`seatText` word them. Titles: congress.gov's display title, or, when that's an official title ("An act to
  provide for reconciliation ..."), the bill's own short title ("One Big Beautiful Bill Act"), never one for a portion;
  the summary is the official title, unless the CRS summary shown is of a later version than that title (`version_rank()`,
  2026-11-29: H.R. 2347's title was still the House's tax title after the Senate replaced its text): then only the title;
  and only when the title itself changed between versions (`title_changed()`: two versions' short titles with none in
  common, a year aside, or official titles that differ) or the second house replaced the text (`rewrite`). Before that
  narrowing (the same day) a later summary alone dropped the title: 1,204 bills of the 117th, 781 of the 118th, 314 of the
  119th; now 92, 40 and 17 (local data of 2026-11-16 plus H.R. 2347's current record).
  "What it does" is the latest Congressional Research Service summary in the file,
  labelled by version ("From the Congressional Research Service's summary of the law as enacted."), cut near 4,000
  characters with a note. A Congressional Review Act resolution ("providing for congressional disapproval under chapter
  8 of title 5") the CRS hasn't summarized yet gets the site's own line (`CRA_LINE`), labelled as the site's (2026-12-05,
  the owner: S.J.Res. 204 of the 119th; 168 such resolutions in the 119th). A committee discharged by petition (the
  Review Act's 5 U.S.C. 802(c)) is shown as skipped, not approved, and a rejected motion to proceed with nothing after it
  stops the bill ("The Senate voted not to take it up": profile.js's endedNote(); docs/data-traps.md). Topics: the CRS policy area (`POLICY_TOPICS`) and words in the titles and subject terms (an
  omnibus bill's dozens of terms count only three to a topic); Congress has two topics the states don't, "defense" and
  "foreign" (with trade and immigration), and calls "gov" "Elections & government" (`EXTRA_TOPICS`, `TOPIC_NAMES`, which
  test/data_check.py accepts). Narrow: "naming" for post offices, buildings and landmarks, commemorative coins and
  Congressional Gold Medals; "person" for private bills ("For the relief of ..."). Budget: appropriations and
  reconciliation bills. Earlier Congress linked by the same title (four words or more, "of 2023" aside) and sponsor, or a
  title one bill has in each; never laws, budget or naming bills. The President, not a governor: tracker.html's `EXEC`
  (from `STATE.executive`: "the President", "The White House", "Dear Mr. President,") replaces every "governor" a state's
  page shows; `BODY` ("Congress") the Legislature. 10 days, Sundays excepted (`govDeadline()`); pocket veto when Congress
  has adjourned; overrides two-thirds of each house. Laws are "Public Law 119-21" (`lawWord`; private laws have no
  `chapter`, their status says "Became Private Law 118-1"). Totals, matching GovInfo's published laws (bulkdata/PLAW) and
  the Senate's veto lists: 117th 362 public and 3 private laws, no vetoes; 118th 274 public laws, 13 vetoes (Biden's: H.J.Res.
  27, 30, 39, 42, 45, 98, 109, S. 4199, S.J.Res. 9, 11, 24, 32, 38), none overridden; 119th to 2026-11-16 142 public and 2
  private laws (GovInfo had published 138 public) and 2 vetoes (H.R. 131, H.R. 504), 4 bills on the President's desk.
  Veto messages (2026-11-22): a House bill's BILLSTATUS names the House document its message was printed as ("the veto
  message would be printed as a House document (118-26)"); fetch.py's `vetoes()` reads each from GovInfo once
  (content/pkg/CDOC-118hdoc26/html/CDOC-118hdoc26.htm) into data/us/<congress>/vetoes/hdoc26.htm, and convert.py's
  `veto_message()` keeps the letter between "To the House of Representatives:" and the signature. All 9 House bills'
  messages (118th: 7, 119th: 2) read on 2026-11-22. The six Senate bills' messages (S. 4199, S.J.Res. 9, 11, 24, 32, 38)
  are printed only in the Congressional Record ("text: CR S2089-2090", on 2 of the 6): not read. tracker.html's
  `vetoMemo()` now says "the President" (EXEC) where it said "the governor".
  "Where you live": the state first, then the place (`STATE.townRegions`, `regionWord`; tracker.html's `setRegion()`),
  about 35,000 cities, towns, Census-designated places and counties from the Census Bureau's 119th Congress relationship
  files (1.9 MB, on the current page only); the address lookup reads the geocoder's congressional district
  (`STATE.lookupDistricts`). The 119th's districts are those elected in 2024: several states drew new maps for 2026, so run
  towns.py again with the 120th Congress's files when the Census Bureau publishes them. Contacts: no member publishes an
  email; senators' contact forms are in the data, representatives' aren't, so their website (whose contact page is the
  form) is the `form`, as it is for a senator the data has no form for yet (14 of 100 on 2026-11-30, mostly newer senators). A member sworn in before the data lists their website (Mark Tedford, OK-1, sworn in 2026-11-28 after Kevin Hern resigned: no page or form on 2026-12-02) takes it from contacts.py's `WEBSITES` (checked by hand, used only while the data has none), else a sitting representative's page is the House Clerk's page for them (clerk.house.gov/members/<bioguide>; a former member's is blank there, so not for past Congresses). An appointed senator's term ends on the special election's day (Husted, Moody: 2026-11-03); they
  keep the seat until a successor's term starts. Committees: the current Congress's only (the data has no past
  committees); chairs from the "Chairman"/"Chair" title. Leaders: Speaker Mike Johnson; the Senate's Majority Leader, John
  Thune, stands for the Senate (the Vice President presides); the 120th Congress chooses its own on January 3, 2027
  (`LEADERS`). The White House's contact form is the only contact shown (the comments line, (202) 456-1111, was dropped 2026-11-17: whitehouse.gov lists only the form, and the line closed during the 2025 shutdown). Party balance: states/legislatures.json's "us" (`executive` "President", seats S 100, H 435). Not done: no CBO cost estimates, House
  committees' member votes. issues_site.py reads every two-letter folder, so it counts Congress among the states (a "Congress"
  row in each issue's table, and in the "N states" and bill counts; not on the tile maps, which only have states): to be
  kept out for now (an owner's decision; not changed here).
- **Recent actions from the Congress.gov API (2026-12-02, the owner):** GovInfo's BILLSTATUS files show a day's actions
  the next day, usually by about 12:00 UTC, and a Thursday's or Friday's up to four days later (measured 2026-12-02: of
  449 bills with an action since November 1, all through November 30 were in the files, none of December 1's 21). H.R.
  2347's final House vote (Dec 1, 249-176, roll 332) was still "House votes next" on the site the next morning, and the
  accuracy check, reading the same files, agreed. fetch.py's `recent()` lists the bills the API changed since the last
  run (`apiSince` in state.json, 15 minutes of overlap; the first run 21 days back), and for each whose latest action is
  new (`apiLatest`) and under 21 days old reads its actions (bill/<congress>/<type>/<n>/actions, 250 a page) into
  data/us/<congress>/api/<BILLSTATUS file>.json; convert.py's `newer_actions()` puts them in place of the file's
  `<actions>` (same fields, recorded votes included, so votes() fetches the new roll calls) only while they reach a later
  day, so the file's own actions return once GovInfo catches up. Files over 60 days old are removed. Current Congress
  only. Also each changed bill's cosponsors and CRS summaries (any bill the API lists as updated, old or new; used while the
  API's updateDate is later than the file's: on 2026-12-02, 99 of 250 changed bills had newer cosponsor counts, 16 newer
  summaries); titles and laws stay GovInfo's. A run spends at most 15 minutes on it (`API_MINUTES`) and resumes from the
  last bill read; about 70 bills change every two hours (300 a day). About 170 bills over two quiet days, a request each. The
  key is CONGRESS_API_KEY (as meetings.py); without it the step is skipped. tools/accuracy/us.py reads the API's
  actions too, so a site a day behind shows as "stale".
- **Committee meetings (2026-11-22):** `states/us/meetings.py` (run after contacts.py in states.json, never failing the
  download) reads the Congress.gov API's committee meetings (api.congress.gov/v3/committee-meeting/<congress>/<house|senate>)
  with a free api.data.gov key: the environment's CONGRESS_API_KEY (the GitHub secret of that name, to be added by the owner)
  or ~/.congress_api_key; without one it does nothing and keeps the last copy. Each run lists both houses' meetings updated in
  the last 21 days (the list filters by update time, not the meeting's day) and reads the details of the new or changed ones,
  a second apart, newest first, for at most 4 minutes; data/us/meetings.json keeps each meeting's day (UTC), kind, status,
  committees and bills (relatedItems, else the "H.R. 123" numbers its bill documents and title name), and drops meetings
  over a month past. It's rewritten only when a meeting changed, or twice a day for its "listed" time, which check_site.py
  fails on when more than 3 days old. `convert.agendas()` turns it into the shared agenda shape, with a third item, the
  kind: "markup" (the House's Markup, the Senate's Business Meeting or Executive Session) or "hearing"; canceled and
  postponed meetings are left out, times are Eastern (`STATE.meetZone` "ET"). The page says "Markup (committee vote): ..."
  or "Hearing: ..." where a state's says "On the agenda: ...". The DEMO_KEY allows only 10 requests an hour (enough to
  test, not to run). On 2026-11-22 (the Thanksgiving recess) no meeting still to come named a bill: the
  House's committee calendar (docs.house.gov) had no meetings posted from November 23 to December 4, and the Senate's five
  (senate.gov's hearings.xml) were nominations, closed briefings and a hearing on caregivers and AI.
- **The Senate's own schedule, a second source (2026-11-22):** senate.gov's hearings.xml
  (www.senate.gov/general/committee_schedules/hearings.xml, one request a run, about 5 KB; no robots.txt rule against it)
  lists every Senate committee meeting posted, about one to two weeks ahead (a December 1 hearing was posted November 20),
  with an identifier, committee, type ("Open Hearing", "Closed Business Meeting"), Eastern day and time, the matter, and
  <AssociatedDocument document_prefix="S" document_num="..."> for the measures it takes up (PN for nominations, not bills).
  `senate_schedule()` in meetings.py runs first in every run, key or no key, into data/us/senate_hearings.json (the same
  record shape as meetings.json, times in UTC, past meetings kept for 30 days, since the schedule drops a meeting once it's
  held; bills from the documents, else "S. 123" numbers in the matter; "canceled"/"postponed" in the matter marks it).
  `convert.agendas()` adds its meetings to the API's when the API has neither the same identifier (Congress.gov uses the
  Senate's) nor the same committee at the same minute (`_comm_key()`: "Senate Aging (Special)" = "Senate Aging"), so a
  meeting is never listed twice; kinds as before ("markup" for a business meeting or executive session, else "hearing").
  On 2026-11-22: 5 meetings posted (nominations, closed intelligence meetings, an Aging hearing), none naming a bill, so
  nothing shows yet; tested with a copy of the file given bill documents. The House has no such file (its Committee
  Repository, docs.house.gov, is week and event pages: not read).
- **House floor schedule (2026-11-22; floor calendars, states/floorcal.py):** fetch.py's `floor()` reads the Majority
  Leader's weekly "bills this week" XML, docs.house.gov/floor/Download.aspx?file=/billsthisweek/<Monday>/<Monday>.xml,
  for this week and next (two small requests a run; the 39 MB RSS index is never read; docs.house.gov has no robots.txt),
  into data/us/floor.json; weeks over are dropped, and a week not posted (the server answers 200 with a "File Not Found"
  page) keeps its last copy. It's posted about five days ahead and revised through the week (the week of 2026-11-16: 8
  versions). Items are listed by category ("may be considered under suspension of the rules", "pursuant to a rule"), not
  by day, so `convert.house_floor()` lists each bill on every weekday of its week still to come, as "listed" ("On the
  House calendar ..."); H. Res. (rules) and items taken off (remove-date) are left out. Tested on the weeks of May 11,
  May 18 and June 1, 2026 (FLOOR_TODAY=2026-05-11): 64 bills, all records' numbers; a floor vote that day or the next on
  30% of the bill-days, as a week-long listing should give. The Senate publishes no comparable schedule. Known gap: a bill
  the House passes on Tuesday still shows on the calendar Wednesday-Friday (the schedule doesn't drop items taken up).
- **A new Congress (2026-11-22):** the 120th becomes current on January 1, 2027 (its bills start January 3; govinfo
  answers 404 for /BILLSTATUS/120 until then). fetch.py reads its bills from the sitemaps before its first zips are built
  (updates/), its missing zips don't count for 45 days, and the 119th is read like the current Congress (sitemap updates,
  weekly zips) until March 1, for the President's last actions. convert.py's `sessions()` shows a Congress from its first
  House or Senate bill file. contacts.py skips the new Congress's contacts until March 1 while congress-legislators lists
  too few of its members (none of its terms on 2026-11-22).
- **Senate floor: unanimous-consent orders (2026-12-02; fetch.py's `senate_orders()`, convert.py's `house_floor()`).**
  The Senate's Calendar of Business opens with "Cover and Special Orders" (govinfo:
  www.govinfo.gov/content/pkg/CCAL-119scal-2026-05-12/html/CCAL-119scal-2026-05-12-pt0.htm, printed early each session
  day; robots.txt bars only govinfo's search and app paths), whose UNANIMOUS CONSENT AGREEMENTS stand each under its
  measure ("S. 4344 (ORDER NO. 373)" / "1.--Ordered, That on Wednesday, May 13, 2026, ... the Senate vote on passage
  ..."). At most every 3 hours, fetch.py reads the newest cover of the last four days (one request most runs), into
  data/us/senate_floor.json; an order naming a vote and a weekday-dated day from today on is a vote set for that day
  (bills and joint resolutions only: nominations and Senate resolutions aren't records). Not measured: the one cover
  read on 2026-12-02 (May 12, 2026) held four standing orders, none naming a day ahead ("at a time to be determined by
  the Majority Leader"; quorum calls waived); most Senate bills pass by unanimous consent with no notice, so few bills
  will get a day this way.
- **Senate committee roll calls from the committees' reports (2026-12-02).** Senate Rule XXVI(7)(b)-(c) has a written
  report give the vote on ordering the measure reported, member by member when it was a roll call. fetch.py's
  `committee_reports()` reads each Senate report BILLSTATUS names on a bill ("S. Rept. 119-109"; the 118th and later)
  from GovInfo once (www.govinfo.gov/content/pkg/CRPT-119srpt109/html/CRPT-119srpt109.htm; robots.txt bars only /core/,
  /profiles/ ...), a second apart, into data/us/<congress>/committee_votes/srpt<n>.htm; a report not posted yet (GovInfo
  redirects) is tried again after a week (`absentReports` in state.json). On 2026-12-02: 118th 306 of 308, 119th 141 of
  143 (about 8 minutes the first time; a few new ones a week after). `states/us/committee_reports.py` reads the vote on
  reporting the bill, never an amendment's, a House committee's or an earlier Congress's (the reports' histories tell
  those too: "that Committee met in open Executive Session and, by a recorded vote of 50-0, ordered H.R. 813 reported").
  Each committee writes it its own way: Homeland Security and Governmental Affairs in prose ("by roll call vote of 12
  yeas to 1 nay, with Senators Peters, ... voting in the affirmative, and Senator Scott voting in the negative. Senators
  Carper and Johnson voted yea by proxy, for the record only": those proxies don't count toward reporting, Rule
  XXVI(7)(a)(3), and are listed "A"; "Paul recorded as Present" is "B"); Energy and Natural Resources and Appropriations
  in two columns under "YEAS  NAYS" ("Mr. Risch*", "*Indicates vote by proxy", counted); Finance "Ayes: ..., and Welch.
  Nay: Warren."; Armed Services' numbered motions ("28. MOTION: To favorably report ... VOTE: Passed by roll call vote
  22-3 / In favor: Senators ... / Opposed: ..."); Intelligence "Chairman Warner--aye; Senator Wyden--aye; ..."; EPW
  "(yeas: Boozman, ...)" and "Voting in favor were Senators ...". Names are kept only when they add up to the report's
  tally (with or without the proxies), else the tally alone; slips are mended (S. Rept. 119-39's "King, Peters Duckworth,
  Rosen"; 118-289's "Marshal"). Most reports say "by voice vote" (Energy and Natural Resources' and Indian Affairs' land
  bills, Commerce, EPW): nothing recorded. Judiciary, HELP, Banking and Foreign Relations seldom file written reports on
  bills, so their roll calls aren't reached. convert.py's `report_votes()` puts each as the record's committee vote
  `["S", "C", committee, day, yeas, nays, listed, "P"]` (in place of a tally the actions gave for the same committee and
  day): the day and committee are the bill's own "Ordered to be reported" line in the Senate (the report's day when it
  names one; a tally whose day has no such line is left out), or, for an original measure (Appropriations, Armed Services,
  Finance and Intelligence's own bills), its "Original measure reported" line, with the vote's day when the report gives
  it (the NDAA's "On June 13, 2024, the Senate Armed Services Committee voted 22-3"; S. 2296 of 2025 says "On July 9,"
  without a year: the report's day). Names are matched by surname among the senators serving that day (accents and case
  aside, a state hint "Scott of Florida" or a first name when two share one; `SAME_NAME` for the two Scotts by committee
  in the 118th, whose committees congress-legislators doesn't keep); each one not voting yes is listed by seat, and, in
  the current Congress, when every named senator is on the committee's current list (ex officio members left out), its
  members the report doesn't name are "A" (the page would otherwise read an unnamed member as a yes). On 2026-12-02: 210
  roll calls in the 118th (208 named: S. Rept. 118-122 prints only the tally, 118-283 names 13 for a tally of 11) and 14
  in the 119th (all named); 169 of the 118th's are Homeland Security's. Of all Congress's committee votes, those named
  are 208 of 958 in the 118th and 14 of 811 in the 119th: the rest are the House's markup tallies. Ten read against the
  report text (S. 1111, 1254, 3139, 4681, 4797, 5093 of the 118th; S. 239, 4615, 4784, 5441 of the 119th): all right. The
  load prints "Senate committee roll calls from reports: N (N named; ...)". The House's "Committee Recorded Vote" documents (Congress.gov's
  meeting details, some "To Report H.R. 4335 as amended") are all PDFs (24 of 24 in a sample of 40 meetings, 2026-12-02;
  Judiciary's scans): not read.
- **House committee roll calls from the committees' reports (2026-12-02).** House Rule XIII clause 3(b) has a committee's
  report (H. Rept.) give each record vote on reporting the measure and on amendments, with the names for and against.
  fetch.py's `committee_reports()` now also saves each House report BILLSTATUS names on a bill ("H. Rept. 119-7"; a part,
  "H. Rept. 119-108,Part 1", is GovInfo's CRPT-119hrpt108-pt1) into committee_votes/hrpt<key>.htm, the same way (a
  second apart, each once, one that isn't posted or answers 502 tried again after a week): about 860 in the 118th and
  800 in the 119th, at 8 minutes a run shared with the Senate's, about six runs for the first copy.
  `committee_reports.house_votes()` reads the tables printed as text between dashed rules, two halves to a line: Ways and
  Means ("Representative  Yea  Nay  Present", an "X" under the column), Transportation and Infrastructure ("Member
  Vote", "Y"/"N"), Rules ("Majority Members  Vote", "Yea"/"Nay"); a member with no mark didn't vote ("A"). Only a table
  after a sentence about reporting the bill counts ("was ordered favorably reported ... by a roll call vote of 41 yeas to
  0 nays", "Final passage: H.R. 1720, as amended. Yea 57; Nay 7."), never one after an amendment's ("The vote on the
  amendment offered by Mr. Beyer ... was not agreed to"), and only when its marks add up to the tally the text gives (two
  Ways and Means reports of 2025, H. Rept. 119-44 and 119-45, print 45 and 42 marks for tallies of 42 and 41: left
  out). convert.py's `house_report_votes()` puts the names on the markup's own tally (the actions' "Ordered to be
  Reported ... by the Yeas and Nays: 41 - 0.") of the same committee and count; the report's committee is its "from the
  Committee on ..., submitted the following" line. Names ("Mr. Smith (MO)", "Mr. Graves of MO", "Ms. Foxx,
  Chairwoman") are matched by surname among the Representatives and Delegates serving that day, then by the state hint,
  the committee's current members (the current Congress) and "Mr." or "Ms."/"Mrs." (congress-legislators' gender); one
  name not matched leaves the tally alone. Many committees print the vote table as a picture ("[GRAPHIC(S) NOT AVAILABLE
  IN TIFF FORMAT]": Energy and Commerce, Financial Services, Veterans' Affairs, Small Business, Education and Workforce):
  not read (the PDFs' scans OCR too poorly to add up: Financial Services' H. Rept. 119-792 tried). Natural Resources and
  Veterans' Affairs mostly report by unanimous consent or voice. Two of one surname in a table: the half it's printed in
  (the left is the majority's) settles Mr. Thompson, Mr. Davis and Mr. Higgins of Ways and Means; the current
  committee list is used for the 118th too, only to break a tie of surname, party and sex (Mike and Trent Kelly).
  Measured 2026-12-02 on all 1,568 reports GovInfo served (61 answered 502; files read into a scratch folder on the
  owner's computer, the same requests the job makes): 721 print their vote tables as pictures; 117 text tables on
  reporting a bill (Ways and Means 89 reports, Transportation and Infrastructure 21, Homeland Security 1); named: 118th
  53 of 64 (3 match no tally, 5 marks not adding up, 3 with a name not matched), 119th 47 of 53. House committee votes
  named: 118th 52 of 748 (38 of 414 split ones), 119th 47 of 797 (17 of 479). Ten checked by hand against the reports'
  tables, seat by seat: H.R. 1720, 187, 1516, 1843 of the 118th (Thompson of MS, Jackson Lee, D'Esposito not voting ...),
  H.R. 6431, 1156, 3427, 7084, 6500, 5284 of the 119th: all right. `python3 test/data_check.py us`: 0 problems. The
  load prints "House committee roll calls in reports' tables: N (N named; ...)".

**Hearing video (2026-12-03; notes/hearing-video-survey.md):** meetings.py keeps Congress.gov's `videos` for each meeting (YouTube for the House, senate.gov's player for the Senate); meetings with bills and a video are kept for the Congress, not dropped after 30 days. An upcoming meeting's listed video is its "Livestream".
- **Failed override votes (2026-12-06).** An override's 227-196 (H.J.Res. 27 of the 118th) is short of two-thirds and failed;
  states/vote_result.py marks such a vote "F" from the record's own line that day ("(failed)").
- **Companions' votes (2026-12-06).** A paired record's votes of the bill that isn't the lead carry its number (vote[9],
  states/twins.py's `of_bill()`), committee votes too: "S 1872: Approved by the Senate Commerce ...". The floor votes said
  it in their motion before ("on passage of S 1872").
- **The White House's statements (2026-12-17; batches 2027-01-02):** `states/us/whitehouse.py` reads signings and vetoes from
  whitehouse.gov's statements, used until Congress's record has its own line. A title with only a count is read from its
  page (docs/data-traps.md, "Signed bills left on the President's desk"). Until March 1 of a new Congress's first year the
  statements are kept for the Congress just ended too; bill numbers start over, so convert.py takes one only for a bill sent
  to the President by the statement's day. Raise `READER` there when it learns a new title: the whole feed is read again.
