# Colorado

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Colorado (built 2026-11-07):** `python3 states/co/fetch.py` reads leg.colorado.gov's pages (no API; three seconds
  apart, since it answers "too many requests" faster; robots.txt bars the file downloads, which aren't read): each bill's
  page (history, sponsors by slug, committees, subjects, the bill summary (by the General Assembly's nonpartisan staff; the page doesn't name the office: the 2026-12-20 fact check said the Office of Legislative Legal Services, not Legislative Council Staff), session laws), every
  committee and floor vote member by member, members and committees; `states/co/contacts.py` runs after it. Members'
  votes don't hold the state off the site: they fill in run by run. `states/co/convert.py`: history lines name their
  house ("House Committee on Finance Refer Amended to Appropriations": approved and sent on; "Postpone Indefinitely":
  killed; "Lay Over": held; "Third Reading Passed": the passage); the page lists them newest first but not always in
  order (sorted by day). The bill's status ("Became Law", "Did Not Become Law") decides laws and vetoes, which match it
  exactly; an override needs both houses (SB 25-086: only the Senate overrode). Floor votes count only the bill's own
  motions (third reading "Bill", Concur, Repass, Adopt, Override), not amendments. Concurrent resolutions (constitutional
  amendments) aren't downloaded. Leaders are named only for the current year: past years' member pages show today's
  positions and houses.

- **Committee agendas (2026-11-22):** `agendas()` in states/co/fetch.py runs first in each full run (before the bills,
  so the time limit never cuts it off) and writes data/co/<year>/agendas.json; `agendas()` in convert.py reads it and
  keeps meetings from today on. Source: leg.colorado.gov's own pages (robots.txt allows them; it bars only /house/calendar,
  /senate/calendar, journals and file downloads, none read here), three seconds apart like the rest: /schedule (today's
  meetings), /committees?sess=<year>a and each committee's page, whose "Upcoming Schedule" links its next meetings'
  agendas (/agenda/committee/<id>); each agenda page gives the committee ("Senate Local Government & Housing Agenda"),
  the day ("Thu Mar 12th, 2026"), the time ("1:30 PM | SCR 357"; "Upon Adjournment" is T00:00:00) and the bills
  (`<span class='bill-num-tag'>SB26-105</span>`, read as SB105). Meetings from yesterday to three weeks ahead; agendas
  naming "canceled" or "postponed" in their heading are left out; year-round committees are named "Joint ...". About
  40-60 requests a run in session (2-3 minutes). Only January to June 20 (`finished()`); otherwise it writes {}. A 403,
  406, 429 or bot challenge stops only the agendas (`page_quietly()`, never `refused()`), keeping the last file.
  Tested 2026-11-22 against archived session pages (web.archive.org copies of the 2026 schedule, the House Agriculture
  committee page of 2026-03-12 and the Senate Local Government agenda of 2026-03-12: SB105, SB98 matched the records)
  and live against the interim pages (16 meetings, no bills). Untested against a live session: whether committee pages
  list every upcoming meeting (the March copy listed two per committee, about a week), and the canceled wording. The
  schedule's week view is a POST with a CSRF token (it answered 500 between sessions) and isn't used.
- **Floor votes missing from the site (fixed 2026-11-22):** the live 2026 page had 1,226 committee votes and no floor vote.
  fetch.py read votes in id order, committee votes ("c...") before floor votes ("f..."), and saved a vote only when its page
  had tallies or members' votes it could read. About 900 committee voice votes ("Pass without objection", every member
  "(Voice Vote)", no tallies; `vote_members()` didn't read the hyphenated "voice-vote" tag) were never saved, so every run
  read the same ones again for its whole 45 minutes and never reached a floor vote: GitHub's copy had 1,733 votes of 2026,
  all committee votes, and none of 2023-2025 (a copy made on the owner's computer had them all, so local builds looked
  right). Now floor votes come first, every year's, newest year first, and a voice vote is saved marked `voice` (left out
  by convert.py: no tallies, no member's vote). At about 850 votes a run, the floor votes (about 1,600-1,800 a year) take
  about two runs a year. data_check.py fails on a session where under a fifth of the bills that passed a house have a
  floor vote.
- This year's session (or a later one) is shown from its first bill (`sessions()` in convert.py, 2026-11-22; older ones
  need more than 300), so 2027 shows from the day bills are introduced; the bill search had no "2027 Regular Session" on
  2026-11-22.
- (2026-11-22) Emails: a member page's first "mailto:" was sometimes its "share by email" link ("mailto:?body=https..."), saved as the email in 2024's and 2025's members.json; fetch.py now takes only an address, and contacts.py skips the old ones (data_check's "emails that aren't addresses" FAIL).
- **Photos (2026-11-22):** leg.colorado.gov's member photos are served from /rails/active_storage/, which its robots.txt
  disallows, so photos.py no longer asks for or copies them (it did before, from Open States' links). Light ones (13)
  stay linked from earlier answers; the heavy originals (1.5-5.7 MB, 32) are left out, and Ballotpedia's (17) remain. Asking
  the Legislature (or an allowed address for the photos) would bring the rest back. **2026-12-03:** the member pages
  themselves (allowed) still take the photo from /rails/active_storage/blobs/redirect/... (barred), so nothing changes
  there. Commons's own search by name (photos.py's `portrait_titled()`) adds three senators whose Wikidata items have no
  photo but whose Commons files say who they are ("Colorado State Senator Marc Catlin 2025 (cropped).jpg"; Janice
  Marchman, John Carson): 70 of 100 before, 73 after. The other 27 have Wikidata items with no photo and no plainly
  titled file on Commons ("Representative Jarvis Caldwell (cropped).jpg" names no state, nor does its description: left
  out). **2026-12-10:** all 100, none from that folder: photos.py reads the House Republicans', House
  Democrats' and Senate Democrats' own sites (robots.txt allows; the Senate Republicans' asks 20 seconds and wasn't needed).
- **Committee votes (2026-11-23):** "Lay Over" motions decide nothing and aren't kept; a "Postpone Indefinitely" vote is
  against the bill, so its tally and names are turned round (it read "Approved by").
- **"What it does" leads with the bill (2026-11-23):** about a sixth of the bill summaries open with
  current law ("Under current law, ... The act ..."); `what_it_does()` now puts the first sentence about the bill first
  (states/lead_first.py, shared with WI; the background follows word for word, "(Note: This summary applies to this bill as
  enacted.)" stays last), except where that sentence leans on the background ("The act removes the existing permission").
  Reordered on the local copy: 44 of 702 (2024), 46 of 656 (2025), 38 of 626 (2026); a list whose lines aren't
  numbered stays where it is. Issue matches that moved with the new opening: 2024 +1/-1 "assault", 2025 +1 "incometax",
  2026 -1 "proptax" (SB 116), -1 "assault". Under 5% now open with current law (17% before). The long title
  ("Concerning county commissioner redistricting.") is no longer the summary line when it only repeats the short title's words in order
  (`repeats()`): 37, 50 and 47 bills; long titles that say more ("Concerning ..., and, in connection therewith, ...") stay.
  A rebuild picks both up, no download.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** after both passages the first house took up the other's changes ("House Considered Senate Amendments - Result was to Laid Over Daily" / "to Not Concur - Request Conference Committee" / "to Adhere"), with no "Concur", "Repass" or "Recede" since; `conf` from conference lines. 1 in 2024, 1 in 2025, 2 in 2026 (1 in conference: HB 1206). Checked: HB 1057 of 2024, SB 124 of 2025, SB 87 of 2026.

- **Older years left at the governor's desk, settled (2026-11-30):** 2015: SB15-067 and SB15-290, law without signature (the Digest of Bills 2015, by hand). states/co/light.py's settle(), kept in states/co/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Veto messages (wired 2026-12-02, approved by the owner).** The governor's letters on colorado.gov/governor and
  governorsoffice.colorado.gov answer 403 to our User-Agent, and leg.colorado.gov's robots.txt bars /house/journal and
  /senate/journal (never used). The Legislature's cumulative House and Senate Journals are also files on
  content.leg.colorado.gov, whose robots.txt (User-agent: *) bars only Drupal paths, not /sites/default/files/; each prints
  the veto letters read in during the session and, in its addendum, those after adjournment ("Veto Messages - HB25-1004 -
  2062" in its index). states/co/vetoes.py: for each year from 2023, each house's journal is checked weekly (a HEAD request
  for "<year>-<house>-cumulative-journal-accessible.pdf", else "<year>a-..." (2024's House: "a" is the regular session, "b"
  a special one), 5 s apart), downloaded only when new or its Last-Modified changed (10-60 MB; Last-Modified dates show they
  are reissued now and then), read with pdftotext -layout and deleted; the letters go in data/co/vetoes_<year>.json. Called
  by fetch.py (before the bills, 8 minutes at most; never fails the run); the run line installs poppler-utils. A letter runs
  from "Dear ... Members ..." to "Sincerely,"; it's a veto when its opening says "I vetoed House Bill 25-1065" (or "...
  is disapproved and vetoed"), the bill the first one it names of the journal's year ("HB 25-l 088" read as HB25-1088).
  House pages number lines at the left, Senate pages at the right: one number a line is stripped on the side most lines
  carry one; a sentence running over a page break stays one paragraph. Kept: the reasons, without "Today, I vetoed House
  Bill 25-1065, "..." at 2:03 p.m." and "For the above reasons, ... is disapproved and vetoed." (cut at 3,500 characters,
  states/letters.py). Signing statements (also printed) are left out; a letter vetoing items of an appropriation would
  be kept as kind "line-item" on the law (none in 2024-25: the journals' "PV" mark is on no bill). convert.py's
  `veto_messages()` puts it on the record (`vetoMemo`; a bill's own house's copy first: SB25-086's is in both).
  Checked 2026-12-02 on 2024 and 2025: 6 of 6 and 10 of 11 vetoes. SB25-005 (vetoed May 16, 2025, after the session) has
  no letter in either 2025 journal: the Senate Journal of 2025 has no addendum (2024's has, with SB24-150), and the 2025
  special session's Senate Journal (2025b-senate-...) doesn't print it either. 2023 comes with GitHub's next run; 2026's
  journals weren't out on 2026-12-02 (both names 404; 2025's were published September 2025).
- **Constitutional amendments (2026-12-02):** the concurrent resolutions (HCR, SCR) now come with the bills: fetch.py
  reads the resolutions' list (measures[]=Resolution) and keeps HCR/SCR, and reads a finished year's list once more for
  them ("resolutions": true in list.json). convert.py keeps those whose long title is "Submitting to the registered
  electors of the state of Colorado an amendment to the Colorado constitution ..." (every one of 2024-26), tagged
  "const", titled "Constitutional amendment: <short title>"; stage 3 once both presiding officers sign it (status
  "Adopted"), never the governor's stages and not `ballot`. Floor votes: motion "Concurrent resolution" / "Cncrnt res"
  on third reading. Counts (read 2026-12-02; checked on GitHub's copy the same night: 9, 5 and 7 files, each status the Legislature's, "Adopted" or "Lost"; SCR24-001 and SCR25-002 passed the Senate 23-12, short of the two-thirds, 24, and are Lost): 2024 9 (3 adopted: HCR24-1002 Amendment I, SCR24-002 Amendment K,
  SCR24-003 Amendment J), 2025 5 (none adopted), 2026 7 (none adopted). 2024's Amendments G and H came from the 2023
  session (on GitHub's copy and the live 2023 page: HCR23-1001 to 1005, two adopted; E and F were 2022's ballot, not
  2024's). Rules (profile.js): two-thirds of each house's members, the next even-year general
  election, 55% to pass except a repeal (Art. XIX, Sec. 2; Amendment 71). Voters' results of 2024 in
  states/co/ballot_results.json from the Secretary of State's 2023-2024 Abstract of Votes Cast: I approved 68.34%, J
  approved 64.33%, K rejected 44.85%; and (2026-12-02) 2023's HCR23-1001, Amendment H (judicial discipline), approved
  73.05% (2,150,820 to 793,642), and HCR23-1002, Amendment G (veterans' property tax exemption), approved 73.13% (2,212,022
  to 812,638). That is every legislatively referred amendment of the 2024 ballot (G-K; 79 and 80 were initiatives). Also fixed then: Senate bills' links (`billUrl`) wrote "SB24-1", a 404; the site's
  numbers have three digits ("SB24-001").
- **Floor calendars (2026-12-02; fetch.py's `floor_calendars()`, convert.py's `agendas()`).** The owner's decision
  2026-12-02: the calendars at /agenda/floor/ may be read, though robots.txt bars /house/calendar and /senate/calendar
  (those stay unread); slowly (the agenda reader's 3 seconds apart, stopping at a refusal or 429), identified as
  statebilltracker.org, only upcoming calendars, each at most once a day. Each run while a session can meet (from the
  committee agenda reader, January to mid-June): /agenda/floor/<YYYYMMDD><1|2> for today and the next two weekdays (6
  pages, each once a day) plus any the schedule page links, into data/co/<year>/floor.json; read with `parse_agenda()`, the
  committee agendas' reader (heading, day, the bills' "bill-num-tag"s). Each house's calendar day is "listed" (bills are
  often laid over). **Not tested on a real calendar:** on 2026-12-02 two pages of the last session (/agenda/floor/202604141
  and ...2) answered "No Schedule Available." (past calendars aren't served), so the page layout, which number is which
  house, and the share of listed bills voted on that day are unverified; tested on a made-up page in the committee
  agendas' layout. Check in January 2027: floor.json's first calendars (bills found, house names), and adjust the reader.
  The histories' "Laid Over to 4/14/2026" lines (45-90% that day or next, the survey) aren't read.
- **Identical House and Senate bills: none to pair (measured 2026-12-02).** A Colorado bill is introduced in one house
  with prime sponsors from both, and the records name no companion. House and Senate bills sharing a short title: 3 in
  2024, 1 in 2025, 0 in 2026, all different bills by their official titles (HB24-1399 and SB24-116, "Discounted Care for
  Indigent Patients", are two laws; HB24-1152 and SB24-154 ADUs and converted ADUs; HB24-1303 and SB24-157; HB25-1274 the
  ballot question, SB25-214 the reimbursements). No two share an official title ("Concerning ..."). Left unpaired.


## Speaking up at a hearing (2026-12-03)

The bill panel links leg.colorado.gov/testimony (sites.coleg.gov/public-testimony): one form for every hearing; the app keeps the chosen bill in the browser, so it can't be linked to a bill. Its API (api.coleg.gov/witness, with a key embedded in the app) isn't used.
- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** the TABOR questions the governor signed before they went to the voters are now marked from ballot_results.json's "referred" entries (stage 3, `ballot`, not laws): SB23-303 (Proposition HH, rejected), HB23-1290 (II), HB24-1436 (JJ), HB24-1349 (KK), HB25-1274 (LL and MM, one entry with both results in its words); SB26-135 (NN) is the converter's own ("Adopted", never the governor's). Results from the Secretary of State's abstracts. The "Referred to the voters" step no longer reads "Referred to the The Voters Committee" (billfacts.js's plainAction()).

## The money step (2026-12-05)

- **What the panel says (states/co/money.py; profile.js `moneyLine` and `fundCal`; tracker.html's moneyAhead() hook
  STATE.moneyLine).** A bill in a house's Appropriations Committee (the version's status says which house: "Passed the
  Senate" with the committee Appropriations is the House's) gets one line: "Of bills sent to the House Appropriations
  Committee in 2024–25, 8 in 10 became law, about half of them after the budget passed." The tip: a bill that costs money
  carries its own appropriation, so once approved on its merits it goes to Appropriations, which weighs its cost (House Rule
  25(e)(1)(E.3)); the Joint Budget Committee writes the Long Bill in February and March, it passes in April, and many of
  these bills are taken up after that, from the money the budget leaves for new laws. Nothing is said of a bill still in its
  policy committee (no fiscal-note flag is downloaded) or of the Long Bill itself.
- **Rules and calendar (read 2026-12-05 on leg.colorado.gov):** House Rule 25 (Appropriations "as calendared"; (E.3): after
  another committee has considered a measure on its merits, Appropriations considers its fiscal impact, "the necessity of
  appropriations to implement the measure and the amount and source of such appropriations"). Legislative Council Staff,
  "Understanding the State Budget" (R24-1030): the governor's request goes to the JBC in early November (October 31 in
  2025); briefings and hearings November-January; figure setting February-March; the Long Bill is introduced after the
  mid-March forecasts and "must be based on current state law"; each house's Appropriations Committee hears it; the JBC is
  usually its conference committee. LCS publishes "Bills Pending in Appropriations Committees" with each bill's cost during
  the session (April 22, 2025: 42 in House Appropriations).
- **Long Bill days (from its history):** 2024 HB 1430: introduced Mar 25, House Apr 1, Senate Apr 5, conference report
  Apr 12/14; 2025 SB 206: Mar 31, Senate Apr 3, House Apr 10, Apr 21; 2026 HB 1410: Apr 6, House Apr 11, Senate Apr 16,
  Apr 28. money.py gives fundStep() only `gov` (November 1 of the year before), `intro` and `final`, not each house's day:
  with them fundStep() would ask for money "in the final budget", which isn't where a Colorado bill's money is.
- **Measured (bills sent to each house's Appropriations Committee; the Long Bill aside; [sent, laws, laws it reported after
  the Long Bill passed both houses, never reported]):** 2024 House 373, 312, 173, 47; Senate 336, 306, 188, 16. 2025 House
  286, 244, 85, 24; Senate 266, 245, 93, 7. 2026 House 241, 209, 66, 17; Senate 227, 203, 69, 8. So in 2024–25: House 8 in
  10 became law, Senate 9 in 10; about half of those laws were reported by Appropriations after the Long Bill passed.
  Colorado passes about three in four of all its bills, so the line says less than in a state where money committees hold
  most bills.
- **The asks (fundCal):** from the governor's request until the Long Bill passes, your legislators ("urge the Appropriations
  Committee to fund it") and each Appropriations chair ("fund it from the money the budget leaves for new laws"); after it
  passes, `afterNote` only ("Now the Appropriations Committees take up most bills that cost money ..."); the bill's own
  committee row already asks the chair. No JBC row: contacts.py doesn't list the Joint Budget Committee.

- **SB25-005's letter by hand (2026-12-07):** convert.py applies states/co/vetoes_by_hand.json after the journals'
  letters; governor.colorado.gov didn't answer from here (2026-12-07), so its copy is listed in notes/vetoes-by-hand.md.
- **Special sessions (2026-12-10):** fetch.py's `special_sessions()` asks the bill search for each year's "Extraordinary
  Session" (this year's every run, an earlier year's until read) and reads the bills ("HB25B-1001") and votes into
  data/co/2025B/. The governor's letters (vetoes.py) aren't read for them.
