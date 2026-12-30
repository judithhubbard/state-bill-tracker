# Wyoming

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Wyoming (started 2026-11-01):** `python3 states/wy/fetch.py` reads the Legislative Service Office's JSON API, the one
  wyoleg.gov's pages use (lsoservice.wyoleg.gov/api and api.wyoleg.gov; no robots.txt), a request a second: each year's
  bill list, each HB, SF, HJ and SJ in full (actions, sponsors, roll calls member by member in committee and on the floor,
  the LSO's bill summary), members and the joint committees; `states/wy/contacts.py` (run after it in the workflow) builds
  the contacts (93 members with emails and phones; a past year adds members who left, for seats no one else holds).
  One session a year: a general session in odd years (from the second Tuesday of January, 40 legislative days), a budget
  session in even years (from the second Monday of February, 20 days), where a bill other than the budget needs
  two-thirds to be introduced; "Failed Introduction" and "Did not Consider for Introduction" are `STATE.heldAction`
  ("Not introduced"). Each year's last day is in `STATE.dated` (add each new year's). `states/wy/convert.py`: actions
  begin with their house ("H 3rd Reading:Passed 53-4-5-0-0" is the passage; a tally is yes, no, excused, absent,
  conflict); the API lists them newest first. Each house's twelve standing committees have the same numbers and names
  ("H09 - Minerals" and "S09 - Minerals"); only single-subject ones give a topic. Both houses passing isn't passing both
  houses: a bill sent back for concurrence needs "Concur:Passed" (or a recede) or enrollment ("Assigned Number HEA
  No."); several died in conference. A law is decided by its chapter number: veto overrides appear only among the roll
  calls ("Veto Override 45-16-1-0-0", "Did Not Override Veto 35-27"), added to the history as written. Roll-call names:
  floor "Campbell, K" (the members' voteName), committee "CAMPBELL" (a shared surname resolved by committee membership);
  name lists split on commas, so initials, "Jr" and first names ("Larsen, Lloyd") rejoin the name before them; a roll
  call's chamber field is sometimes wrong (the action's house letter decides). Committee sponsors' full names ("Joint
  Judiciary Interim Committee") come from the digest's "Sponsored By:" line. "What it does" is the LSO's bill summary
  (mostly laws; background-first summaries reordered), else the official title's clauses (`purpose()`: "specifying" ->
  "Specifies"). Earlier years linked by catch title and prime sponsor, never to a bill that became law (yearly bills like
  "Omnibus water bill-construction" share titles). Governor 3 days, Sundays excepted, in session; 15 days after
  adjournment. The governor's phone and contact page (governor.wyo.gov/contact/governor) haven't been checked by the
  owner. A new governor takes office January 4, 2027 (Gordon is term-limited): add them to `GOVERNORS`.
- **Committee agendas (2026-11-22):** `agendas()` in states/wy/fetch.py, run after the bills: the meeting calendar
  wyoleg.gov's Calendar page reads, api.wyoleg.gov `/v2/Calendar/Events/<YYYYMMDD>` (found in the site's script
  chunk; about five weeks of meetings around the day), read for today and three weeks on (two requests). Each meeting has
  its committee (`committee.shortName`, "Appropriations"), its house (`meetingType` "House", "Senate", "Joint"), its start
  in local time (`startDate`; an "Upon Adjournment" meeting carries 16:00) and its bills (`sessionMeetingBills`:
  "HB0105", with notes such as "If introduced and referred"). Meetings from yesterday to three weeks ahead go to
  data/wy/<year>/agendas.json ("House Appropriations"); convert.py keeps today's and later. Tested on the 2026 budget
  session's calendar (asked for 2026-02-12: 247 meetings, 152 with bills, 190 bills, all but 6 non-amendment joint
  resolutions matching the records). The calendar has no canceled flag: a meeting whose purpose says "cancel" is left out;
  how cancellations really show is untested. A failure keeps the last copy and never stops the run.
- **Member pages (2026-11-22):** contacts link each member's page on wyoleg.gov, built from the member list's `legID`
  (the site's own route, `/Legislators/:year/:chamber/:legID`, from its Angular bundle; the page is drawn in the
  browser, so its address can't be checked by reading it). Until then no member had an official page link.
- This year's session (or next year's, numbered before it convenes) is shown from its first bill (`sessions()` in
  convert.py, 2026-11-22; older ones need more than 100); BillInformation/2027 was an empty list on 2026-11-22.
- **Veto messages (read by OCR, 2026-11-22; approved by the owner):** each vetoed bill's JSON links its letter (vetoes[].vetoLinkPath, "Governor's Veto Message" / "Governor's Line Item Veto Message": wyoleg.gov/2025/Veto/HB0036-Veto.pdf), a scan with no text layer. `veto_letters()` in fetch.py reads each once (states/letters.py's `scanned()`: pdftoppm at 300 dpi, tesseract) into <year>/vetoes/<HB0036>.json, at most 8 minutes a run, never holding Wyoming back; `veto_message()` in convert.py keeps the letter from after "Dear Speaker ...," to the signature (`ocr_letter()`), cut at 3,500 characters, as `vetoMemo` with `ocr` and the letter's `url` (the page says it was read from a scan and links it). A law with item vetoes (HB 4 of 2024, the budgets) gets its line-item message as `kind: "line-item"`. Quality (HB 36, HB 64 of 2025, HB 4 of 2024, HB 178, SF 119 of 2026, compared with the page images): clean typed letters, about one slip a letter ("J am", "]" for I, fixed by `ocr_letter()`; "HBO0178" left). 2024 has 14 letters, 2025 12, 2026 4 in the local copy.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the first house "Received for Concurrence" and didn't concur ("Concur:Passed" is stage 3); `conf` from JCC lines ("S Concur:Failed", "S Appointed JCC01 Members", JCC reports). 1 in 2024, 4 in 2025, all in conference. Checked: HB 154, SF 40 of 2025 ("S Recede from Non-Concurrence Failed"), SF 132 of 2024. 0 in the 2026 budget session is right (checked 2026-12-03): 52 bills both houses passed went back for concurrence or to a joint conference committee, and every one ended in agreement and reached the governor (SF 4, SF 10, SF 16, SF 41, SF 48 concurred; SF 28, SF 45 and SF 88 failed to concur, went to a JCC and were enrolled and signed, the file naming no report vote; SF 1 / HB 1, the budget, went straight to a JCC: all laws); no bill was left at stage 2 with both houses' passage.
- **Likely floor votes (2026-12-02; convert.py's `second_readings()` in `agendas()`).** No daily floor calendar is
  published for 2025-26 (api.wyoleg.gov's Calendar/Events lists "House Floor Session" with no bills; the bills'
  `scheduledActions` are empty in every saved file). But a bill read the second time ("H 2nd Reading:Passed") is read the
  third time, with its passage vote, the next day the house meets: a bill whose latest step, as written in the saved
  billActions, is its second reading's passage gets a "likely" vote the next weekday (states/floorcal.py's `likely()`),
  until a later step comes. Replayed evening by evening (each day's predictions from the lines before it), the third
  reading came on the predicted day: 2024 287 of 289 (99%), 2025 442 of 470 (94%), 2026 225 of 232 (97%; House 94%, Senate
  99%); the rest came later, none earlier or never. FLOOR_TODAY=2026-02-18: 23 bills. Watch `scheduledActions` and
  /chamberDisplay in January 2027: a real calendar would replace this.
- **Identical House and Senate bills as one record (2026-12-02):** the API names no companion, but bills are filed twice:
  an interim committee's bill introduced again, word for word, by a member in the other house (in a budget session often
  after the committee's copy failed introduction), and the Joint Appropriations Committee's budget bill in both houses
  (HB 1 and SF 1). The Legislative Service Office marks the second with "-2" on its catch title ("Behavioral health
  redesign amendments-2.", SF 115 of 2024, the Labor committee's HB 5). Titles alone won't do: "Probate code revisions"
  (HB 330 / SF 104 of 2025) and "Second Amendment Protection Act-amendments" (HB 303 / SF 196 of 2025) are different bills.
  `twins()` in convert.py: states/twins.py's `same_words()` (its new `kind` argument: a House Bill pairs with a Senate
  File) on each bill's whole text as introduced: states/wy/twintext.py (run by fetch.py, about 30 PDFs a year, a second
  apart) reads the introduced PDF of each possible twin (a House and a Senate bill whose catch titles without the "-2", or
  official titles, are the same) and keeps a hash of its words from "A BILL for" on in data/wy/<year>/twins.json: the
  heading (number, catch title, sponsors), running heads, the LSO draft number, "CORRECTED COPY" and bare one- and
  two-digit numbers (line and page numbers, which move when a quoted block wraps differently: HB 296 / SF 174 of 2025)
  left out, counted as a bag of words (pdftotext orders the budget bills' tables differently from one PDF to the next).
  The only two with that text, within 120 days (committee bills are filed from November).
  - Pairs (all possible twins read here 2026-12-02, 75 PDFs): 2024 7, 2025 7, 2026 6, every one read: the same text, the
    same proposal; none where both reached the governor with different results. Left apart for a word or two: HB 67 /
    SF 40 of 2024 ("or employee"), HB 206 / SF 125 of 2024, HB 215 / SF 184 of 2025 ("or by"), HB 289 / SF 89 of 2025
    (effective 2026 or 2025), HB 94 / SF 108 of 2026; and three ARPA bills of 2024 with one Senate file (HB 217 is SF 132's
    copy; HB 118 and HB 191 differ). 2023's possible twins are read on GitHub's runs.

- **Voters' results (2026-12-03):** none: no joint resolution passed both houses in 2024-26, and the Secretary of
  State's 2026 statewide ballot propositions list only an initiative (Proposition 1, property tax). The 2024 ballot's
  Amendment A (residential property class) came from the 2023 session, which the site doesn't show.
**Hearing video (2026-12-03; notes/hearing-video-survey.md):** the calendar API's meetingMedias "Video Stream" (YouTube live, then the recording): upcoming meetings' "Livestream", past ones kept in videos.json.
- **Failed votes and conference reports (2026-12-06).** A roll call's action states its result: "H Failed Introduction
  41-21-0-0-0" (an introduction needs two-thirds; HB 110 of 2026 read "House vote to introduce it: 41–21"), "S
  Concur:Failed 1-30", "Do Pass Failed": vote[7] "F" ("(failed)"). Conference reports adopted, "S Adopted SF0088JC001:
  29-2-0-0-0", are read as "vote on the conference report" (they weren't, so SF 88 seemed to reach the governor after
  the Senate refused the House's changes).
  Veto overrides read their result from the record's line ("House failed to override the veto, 36-21": states/vote_result.py).

- **Photos from the API (2026-12-30):** contacts.py takes each member's photo from the Legislative Service Office's own
  record (`legPhoto`, "LegislatorSummary/Photos/68th-AllemandBill.jpg" on wyoleg.gov): 93 of 93, the same files Open
  States linked, now without it.
