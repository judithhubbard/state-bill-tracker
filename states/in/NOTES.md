# Indiana

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Indiana (built 2026-11-08; in build_site.sh, publish.yml and states.json since):** `python3 states/in/fetch.py` reads the
  General Assembly's API (api.iga.in.gov, with the owner's key: INDIANA_API_KEY or ~/.indiana_api_key, a header, never
  printed): each regular session's bill list, every action and roll-call tally in one answer each, each HB, SB, HJ and SJ in
  full (authors, sponsors, versions with the Legislative Services Agency's digest, subjects), legislators and committees;
  `states/in/contacts.py` runs after it. The package is named "in", a Python keyword: its files load each other with
  importlib (like Oregon's). `states/in/convert.py` reads the plain-English actions, each with its chamber: "First reading:
  referred to Committee on X"; "Committee report: amend do pass, adopted" (the house adopting the report; "...; reassigned to
  Committee on Y" sends it on); "Recommitted to Committee on Ways and Means pursuant to House Rule 126.3" (bills that cost
  money); "Third reading: passed; Roll Call 143: yeas 40, nays 9" (the passage); a motion to refer that failed ("...; Failed,
  Roll Call ...") isn't a referral. Passed both houses: "Returned to the X without amendments", the first house concurring,
  the same conference report adopted by both houses, or the presiding officers' signatures; all three signatures (Speaker,
  President Pro Tempore, President of the Senate) mean presented to the governor (the presentment day isn't recorded, so the
  governor's 7-day deadline, `govDeadline()`, counts from the last signature: an estimate). Laws: "Signed by the Governor",
  "Bill Became Law on 8th Day Without Signature", a "Public Law 126" number (`STATE.lawWord` "Public Law"); "Vetoed by the
  Governor". Signatures and the governor's lines carry only a date: within a day, timed lines sort first. The authorship
  lines ("Authored by", "... added as coauthor") are dropped from the history (the sponsor lists hold them). Committees
  don't vote bills down on the record: a bill the chair never hears just stays ("no action"). Votes are tallies only from the
  API (the roll calls' member lists are PDFs: the API's ?format=pdf redirects to iga.in.gov, which answers automated
  requests with its script page, and the journals' PDFs the same; checked again 2026-11-28, not worked around). Members'
  names come from Open States' bulk files instead (`states/in/os_votes.py`, 2026-11-28): each Open States vote's source
  is the same roll-call PDF ("HB1001.402_S.pdf"), so it joins our "Roll Call 402" exactly; convert.py fills a floor
  vote's names only when the tallies agree, and finds members who left mid-session in the earlier years' lists (Rep. Pat
  Boy, House 9, 2025). The files' names need the owner's login at open.pluralpolicy.com/data/session-json/ and go in
  `states/in/bulk.json` ({"2025": "IN_2025_json_<id>.zip"}, one per session year; a live session's file gets a new name
  when Open States rebuilds it). Tested on HB 1001 of 2025 through the API: 4 floor votes, every name tied to a seat. Joint resolutions proposing amendments (not the "Vehicle joint
  resolution" placeholders, nor calls for a federal convention) are tagged "const": two General Assemblies in a row, then
  the voters, never the governor, though they get Public Law numbers; the digest says "has been agreed to by one general
  assembly" on the second passage (`STATE.amendmentFinal` reads it from the summary). "Vehicle Bill." placeholders (about
  60 a year) are `shell`. "What it does" is the latest version's digest, split into paragraphs of a few sentences. Topics
  from committees (`COMMITTEE_TOPICS`) and the subject index's headings (`SUBJECT_TOPICS`). Earlier years linked by short
  description and first author, never to a law. Legislators: the API's members and committees (chair, vice chair, ranking
  minority member); emails and caucus pages from Open States' public-domain file (as for Ohio and Pennsylvania; the API has
  none); phones are the caucuses' shared lines (House R 800-382-9841, House D 800-382-9842, Senate 317-232-9400 /
  800-382-9467). Leaders (`LEADERS`, `POSITIONS` in profile.py) checked 2026-11-08: Senate Republicans chose Chris Garten to
  follow Rodric Bray as President Pro Tempore once the Senate votes after the November 2026 election: change `LEADERS` then.
  A veto is overridden by a majority of each house's members (legislatures.json `"override": "majority"`), until the end of
  the next regular session. One session a year, long in odd years (by April 29), short in even (by March 14); each year's
  first and last days are in `STATE.opened`/`STATE.dated` (add each year's). Totals: 2024 171 laws and 1 veto (HEA 1002),
  matching the news; 2025 243 bills became Public Laws (P.L. 1-246, with two amendments and an Article V resolution; the
  Bankers Association counted 244); 2026 163 and no vetoes. Bill pages: iga.in.gov/legislative/<year>/bills/<house|senate>/
  <n>/details (the joint resolutions' address is a guess). Separate Senate (50) and House (100) districts by city, town or
  county (`states/in/towns.py`).

- **Committee agendas (2026-11-22):** `agendas()` in states/in/fetch.py, run for this year's session and next year's
  (when the API lists it) before the bills, writes data/in/<year>/agendas.json; `agendas()` in convert.py reads it and
  keeps meetings from today on. Source: the API's meetings, `/<year>/meetings?minDate=<yesterday>&maxDate=<+21 days>`
  (committee with its chamber, day, start time, "cancelled": "False"/"True"), then each meeting's detail
  (`/<year>/meetings/<id>`: `agenda[].bill.billName`, "HB1038"). No meetings answers `{"meetings": {"itemCount": 0,
  "items": [a blank item]}}`. Names: "House Public Policy", "Senate Appropriations"; conference committees and interim
  committees "Joint ...". A session's committees start meeting in December (2026's first was 2025-12-02, on prefiled
  bills), but build_data.py reads agendas only for the current session, so December's meetings show from January. One
  list plus one request per meeting (about 80 in a busy three weeks, 0.6 s apart). A failure keeps the last file.
  Tested 2026-11-22 with the date set to 2026-02-02: 189 bills on 79 meetings, every key matched a record; live today
  (no meetings). Not yet seen: a cancelled meeting in the window, and next session's first December meetings.
- This year's session (or next year's) is shown from its first bill (`sessions()` in convert.py, 2026-11-22; older ones
  need more than 100); the API lists 2027 with its legislators and committees but no bills yet (2026-11-22).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house sent it back amended ("Returned to the House with amendments") with no concurrence or one conference report adopted by both; `conf` from "dissented from ... amendments", conferees, "CCR ... filed"/reports. 3 in 2024 (3 in conference), 9 in 2025 (5), 4 in 2026 (4). Checked: HB 1304 and SB 30 of 2024, HB 1025 of 2026.
- **Identical bills as one record (2026-11-30, the owner: state by state, 49 of 50 read right):** `twins()` in convert.py
  (states/twins.py's same_words(), then choose() and merged()) pairs one House and one Senate bill of the year, of one kind,
  whose introduced versions' digests (the Legislative Services Agency's, `versions[0].digest`) are the same word for word,
  the only two, introduced within 60 days of each other. The API names no companions. Vehicle bills ("Vehicle bill." as a
  description) are left out, and each bill's latest digest must keep at least 0.4 of its first digest's words, against a
  conference committee rewriting one (SB 78 of 2026, the school phone policy, keeps 0.46; SB 520 of 2025 0.68). On GitHub's
  copy of 2026-11-30: 2023 25 pairs, 2024 10, 2025 18, 2026 6 (none refused, none apart); bills 1,165 -> 1,140, 745 -> 735,
  1,239 -> 1,221, 748 -> 742; laws and vetoes unchanged. Fewer than 50 exist, so all 59 were read 2026-11-30: 59 the same
  proposal (HB 1124 / SB 94 of 2024, hair discrimination; HB 1167 / SB 312 of 2025, drug-testing items, the House's law;
  HB 1145 / SB 63 of 2026, the thirteenth check, the law adding a survivor option).
  **The older years (2015-22, light history; 2026-12-01): not paired.** The light files keep the short title and the generic
  "A BILL FOR AN ACT to amend the Indiana Code concerning ...", not the digests; the short title alone agrees with the full
  rule on 20 of the 68 pairs it makes in 2024-26. A redo of the light history on GitHub (light-history.yml with redo) pairs
  them through the converter (tried locally on 2015: 42 of the first 100 bills unreadable; states/LIGHT.md).
- **Veto letter (2026-12-02):** HEA 1002 of 2024 (Holcomb, March 18, 2024; the antisemitism definition) is the only veto
  of 2023-26. No official copy of the letter was found (news reports quote it; iga.in.gov's journals are a JavaScript app,
  and Holcomb's in.gov pages have been retired). convert.py reads states/in/vetoes_by_hand.json (states/letters.py's
  by_hand()) if the owner adds the letter (text, day, url, source).
- **Floor calendars (2026-12-02; fetch.py's `calendars()`, convert.py's `floor_days()`).** The API we already use lists
  each house's daily calendar and its editions ("First", "Addendum 1-4"; /<year>/calendars, 68 for 2026, Dec 4 to Feb 27),
  each with sections: HB/SB/HJR/SJR on 2nd and 3rd reading, concurrences, House and Senate conference committee reports,
  vetoes (resolutions left out); bills as versions ("HB1019.02.COMH" -> HB1019). Each run: one list request
  (?minDate=today) plus each edition not yet read (an upcoming one again after 3 hours), into calendars.json. Third
  reading, concurrences, CCRs and vetoes are votes set for the day; second reading (amendments) "listed", unless the same
  bill is set for a vote that day in another edition. Measured on 25 calendars of 2026 (every third session day, read once
  from the owner's computer, 25 requests), against the bills' actions in that chamber: House 3rd reading etc. 91% that
  day, Senate 83% (97% that day or the next); 2nd reading House 88%, Senate 76% (80%); all 84% (90%). The posting time of
  the First edition isn't in the API (likely the evening before; check in January 2027).
- **The members sitting today (2026-12-02):** Indiana's legislators take office the day after the general election (Ind.
  Const. art. 4, sec. 3). The API already lists the 2027 members (data/in/2027/legislators.json: House 46 D, 54 R; Senate
  15 D, 35 R; 36 new), so states.json's run now also writes `contacts.py 2027`, which build_data.py's `seated()` makes the
  current members on the 2026 page (2026's bills keep contacts_2026.json). Emails are the seat's mailbox (h18@iga.in.gov, s26@),
  always, since 2026-12-30: every member of 2026 had their seat's, the caucuses' member pages give it, and advocacy guides
  give it as the standard. Not Open States' any more: it had h06 for district 6 and h58 (district 58's mailbox) for Wes
  Bennett of district 57, who took office 2026-11-04; phones are the caucuses' lines. No
  committees until the API names 2027's. 36 pages for members who left.
- **Photos (2026-12-03):** the General Assembly's API gives every legislator's official portrait ("jpegDownloadLink",
  /2027/legislators/nick_neal_1?format=jpeg: a 1800x2700 PNG as base64, about 2 MB), with the key: photos.py's
  `in_photo()` asks for it and keeps only a 240-pixel copy (data/in/photos/, `API_PHOTOS`: never linked, since the address
  needs the key); download.yml's photos step now has INDIANA_API_KEY. Until a member's copy is made the photo it replaced
  stays. 95 of 150 before, 139 after one local try (40-80 copies a run; the API timed out, 504, for 11, asked again in a
  week).
- **Open States' names joined only bills numbered 1000 and up (fixed 2026-12-03).** convert.py looked Open States'
  votes up by the API's padded name ("SB0001|S|..."), while os_votes.json keys them "SB1" and "HJR2", so only HB/SB
  1000+ found their names: the data check's "split floor votes naming members" read S 39-47%, H 62-65% in 2024-26.
  Now 100% of split floor votes name members in 2024, 2025 and 2026, every name tied to a seat. 2023 stays at 32% (House)
  and 43% (Senate): Open States' 2023 file holds only 334 roll calls (2025's 961). A first name that fits no member is
  no longer given the only member with the surname: 2023's list has Sen. Jon Ford with no district (the API fails on
  the five members who left mid-term: Vermilion, Frye, Perfect, Sandlin, Ford), so "Ford Jon" was J.D. Ford's seat
  (the "votes name one seat twice" LOOK); those five stay "H?"/"S?" names.

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

Two in the light files, the only two the API lists for 2015-22 ("2018ss1", "2022ss1"): May 2018 (5 bills, all laws, P.L.
211-215, on from the regular session's) and July-August 2022 (11 bills, 2 laws: SB 1, abortion, P.L. 179(ss), and SB 2).
- **Planned first readings (2026-12-17):** the API lists a prefiled bill's first reading and referral before the session,
  dated its second day (2027-01-19 on the 42 bills prefiled for 2027 by 2026-12-17). convert.py's `load_session()` drops
  steps dated after today (Indiana time), keeping the committee in the bill's committees list and topics, so a prefiled
  bill shows no history until the day comes (docs/data-traps.md).
