# North Carolina

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **North Carolina (started 2026-10-31):** `python3 states/nc/fetch.py` reads ncleg.gov (see the nc-data-sources memory;
  robots.txt Crawl-delay 2): each session's bill list (RSS), each bill's page (sponsors, keywords, Public/Local, session
  law, roll-call table, history), each roll call member by member, members, committees with chairs. The first copy takes
  about 6 hours. `states/nc/convert.py` reads the history ("Ref to the Com on X, if favorable, Y": X first; "Passed 3rd
  Reading" is the passage; "Ordered Enrolled"/"Ratified" passed both houses; "Ch. SL 2025-13" a law, `STATE.lawWord`
  "Session Law"). Every Senate bill starts in the Senate Rules Committee (`STATE.gates`); both houses' Rules committees are
  called "Rules". Local bills become law when ratified, without the governor (narrow kind "place": an attribute "Local",
  not "Public; Contains Local Appropriations", which marked about 700 public bills a session local until 2026-11-29; their
  places are the page's "Counties" line, `bill_places()`; public bills' places come from their titles, states/places.py,
  since that line also names counties a public bill's sections mention, e.g. the NC Farm Act of 2025); constitutional
  amendments are bills too ("Constitutional Amendment ..."), three-fifths, then the voters. Roll-call pages print "None"
  for an empty vote group. Emails: since 2026-12-30 (the owner's "ok, go ahead", as for Nevada and Milwaukee) the member's own @ncleg.gov
  address decoded from Cloudflare's email protection on the biography page fetch.py already reads weekly (`own_email()`:
  only what comes before "Legislative Assistant:", kept when its local part carries the last name; filled as each
  biography is re-read, within a week: each carries the day it was read, `"read"`, since 2026-12-31, when it turned out
  no page had been read again since its first read, the age having been members.json's, a file written every run, so
  the page showed no emails at all once Open States' alone wasn't shown). Until the owner's email rule of 2026-12-30
  (an address the legislature gives, or two copies agree on), else from Open States, matched by seat and last name, a degree
  after the name left out ("Grant L. Campbell, MD": three representatives had none until 2026-11-30); members who resigned
  stay on the member list with a note (contacts.py drops them; the profile's `VACANT`/`VACANT_WHO` mark the seat: Buck
  Newton, Senate District 4, resigned 2026-12-16, after losing in November; Jess Rivera takes it January 1). "What it does" is the Legislative Analysis Division's bill summary (neutral staff summaries,
  PDFs): fetch.py's `summaries()` runs last, in the time left, and never marks the state incomplete; it reads each heard
  bill's list (/Legislation/Bills/Summaries/<year>/<H4>; unheard bills have none) and each chosen PDF once
  (dashboard.ncleg.gov/api/Services/BillSummary/<year>/<id>; "(e3)", "(CS...)", "(CCS...)", "(sl)" in the id name the
  version), saved as text in summaries/. `states/nc/texts.py` takes the session law's summary (the conference version's
  when a law is summarized part by part, else up to 8 parts), else the newest bill summary, never an amendment's alone,
  and none when its title shares no words with the bill's current one (rewritten bills); it keeps the overview, the
  analysis when the overview is short and the effective date, without current law, tables or staff credits; the label
  names the version. From 2026-11-14 to 2026-11-22 the reader failed on every run (`part_key()` compared a number with a word when a law's parts mixed "Sec. 1D.10" with "Sec. A" or a plain title: TypeError) and read no summaries; its tokens are now tagged, and "Subpart II-B" sorts after "Part II". Checked on six bills of 2025 (H562, H1003, H1012, H1035, H1040, H1089). Counties and places by district (`towns.py`).
- **Committee agendas (2026-11-22):** `agendas()` in fetch.py reads the Legislative Calendar's month pages
  (https://www.ncleg.gov/LegislativeCalendar/<m>/<yyyy>: this month's, and the next one's when three weeks ahead falls in
  it; Crawl-delay 2, its own fetch `calendar_page()` that never stops the run) after the bills and contacts, before the
  summaries, into data/nc/<session>/agendas.json: meetings from yesterday to three weeks ahead. Each committee event has
  its chamber label ("House: "), its committee link (/Committees/CommitteeInfo/House/21; "-- UPDATED", "-- CANCELLED"
  after the name), its time and the bills it lists (/BillLookUp/2025/H126). Canceled and postponed meetings are left out;
  non-standing committees (no chamber label) are named "Joint ..." unless their name says the house. convert.py's
  `agendas()` keeps meetings from today on and calls each house's Rules Committee "Rules", as the histories do. Tested
  against June 2025's page (141 bills on 71 meetings; 135 matched records, the other 6 confirmation and honorary
  resolutions, which aren't kept); the live page has no committee meetings now (November 2026). The current calendar
  page (/LegislativeCalendar/) only lists what's ahead; month pages were used so a meeting from yesterday still shows.
- **Next session (2026-11-22):** the 2027 All Bills feed already answers, with no items (no prefiling: bills are filed
  after the session convenes, January 13, 2027). An empty feed for the current session doesn't hold the state back,
  convert.py's `sessions()` shows it from its first bill (past sessions still need over 1,000), and the session just
  ended has the bills whose feed entry changes read again until February 1.
- **Veto messages (2026-11-22, read by OCR, the owner's decision):** each vetoed bill's history links a "Veto Document" on its
  "Vetoed" line (webservices.ncleg.gov/ViewBillDocument/2025/7283/0/H96-BD-NBC-16795; that host has no robots.txt, the
  crawl delay of ncleg.gov's is kept): the governor's signed "Objections and Veto Message", then the ratified bill with the
  clerk's stamps, scanned. Some carry Acrobat's own OCR as a text layer ("State of :Nortfi Carol1na"), so `veto_letters()`
  in fetch.py reads each with tesseract itself (states/letters.py's `ocr_pdf()`, first 3 pages), once, into
  <session>/vetoes/<H96>.json, at most 8 minutes a run after the agendas; vetoes both houses overrode are skipped (43 of 47
  in 2023-26). `veto_message()` in convert.py keeps the reasons, from after the title ("House Bill 96: AN ACT ...") to
  "Therefore, I veto the bill.", for vetoes that stand, when the document names its own bill. 2023-24 has no standing veto
  (every one overridden); 2025-26 has 6 (H 96, H 171, H 377, H 437, H 958, S 50). Quality (H 96, H 171, H 377, S 50 checked
  against the scans, some faint photocopies): the message text read almost perfectly ("origmally" in H 96); the stamps and
  handwriting after it are junk and are cut off.

- **"What it does" from the bill's own text (2026-11-26):** bills with no staff summary get a lead quoted from the bill as
  filed (`states/nc/billtext.py`, states/billtext_lead.py): the "Filed" edition's HTML twin (.../HTML/H10v0.html, Windows
  text), at the 2-second crawl delay (fetch.py's clock), at most 8 minutes a run (about 240), after the summaries,
  laws first; section captions ("SECTION 1. Establishment. –") left out, "reads as rewritten:" read as an amendment (its
  underlined whole sentences count). Sections in data/nc/<session>/leads.json; texts.py adds the leads to
  texts_<session>.json for bills with no summary.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house adopted its committee substitute or an amendment ("Com Substitute Adopted", "Amend Adopted A1") between the first house's passage and its own, or the first house got the message "Special/Regular Message Received For Concurrence in S Com Sub" (or "... in H Amend"), and hasn't "Concurred In" since nor both houses adopted a conference report; `conf` from "Conf Com Appointed", conferees, reports. 18 in 2023-24 (5 in conference), 34 in 2025-26 (14). S 378 and S 405 of 2025 (2026-11-30): the House passed its committee substitute, sent straight to the calendar ("Reptd Fav Com Substitute", "Cal Pursuant Rule 36(b)", no "Com Substitute Adopted" line), and the Senate refused the message under Res. 2025-11; "Reptd Fav Com Substitute" in the second house now counts, so both are marked as the House's version (they had read as passed by the Senate alone). Checked on ncleg.gov: H 34 of 2025 ("Regular Message Received For Concurrence in S Com Sub"); from the record H 5 and H 38 of 2023.

- **Older years' "What it does" (2026-11-30):** states/nc/light.py's `texts()` reads the Legislative Analysis Division's
  summaries for the light sessions (2015-2021) as fetch.py's `summaries()` does for the full ones (each heard public bill's
  list, /Legislation/Bills/Summaries/2015/H97, and the chosen PDF; 2015's are there), into the scratch folder's
  texts_<session>.json, kept as each light record's `what`. There's no session-wide list, so it needs the bill pages: the
  sessions are rewritten (`light-history.yml -f state=nc -f redo=true`), which also fixes the files written 2026-11-25
  with the old local-bill rule (2019: 839 of 2,033 bills "local", most of them public bills "Containing Local
  Appropriations", left out of the issue pages). Sample (110 heard public bills of 2019): 104 had a summary, 232 requests.
  Precision of the new issue matches: 5 of 8 in that sample; 17 of 22 on 2023-26's summaries (the same documents).

- **Identical House and Senate bills as one record (2026-12-02):** members sometimes file the same bill in both houses,
  each drafted separately (DRH10002-MT-7 and DRS45133-MT-7A for H 7 / S 300 of 2025), and the bill pages name no
  companion (no field, no history line). `twins()` in convert.py: states/twins.py's `same_words()` on the bill's whole
  text as filed: billtext.py now keeps beside each bill's sections `full`, a hash (twins.py's `page_hash()`) of the filed
  edition's HTML from "A BILL TO BE ENTITLED" to the end (past the heading with its number, draft number, short title
  and sponsors), letters and digits only, other bills it names counted as one word. A pair is one House and one Senate
  bill with the same hash, the only two of the session, introduced within 60 days, naming the same counties (the page's
  "Counties" line: two towns' local bills never), their short titles the same now or neither changed since filed (no
  edition after "Edition 1", which prints the filed text, and no "Text has changed" attribute), and never two that both
  passed both houses when either changed on the way (H 228 and S 174 of 2023, the revenue laws' technical changes, each
  its own session law); budget bills never; then choose()'s rules. Text the same with different titles counts too (H 109
  "Strangulation/Increase Punishment" / S 717 "Enhanced Penalty/Dom. Violence Strangulation" of 2025, both unchanged).
  - The hashes come from GitHub's runs: billtext.py read only bills with no staff summary, without a hash; once those are
    read it reads the possible twins (short title shared by exactly one bill of the other house, summarized or not: 274
    of 2025-26, 314 of 2023-24), then every other bill read before the hash was kept (about 1,700), at the 2-second crawl
    delay in its 8 minutes a run; fetch.py then reads 2023-24's possible twins (`pairs=True`). No pairs join until then
    (`STATS`' "hashed").
  - Expected counts: with every possible twin given the same hash (an upper bound) 139 pairs of 2023-24 and 121 of
    2025-26 (16 each where one became law; 9 and 5 refused, other counties or a changed bill); 55 of 70 sampled pairs had
    the same text, so about 110 and 95, a few more from same-text pairs with different titles.
  - Read 2026-12-02: 70 random candidate pairs of both sessions (seed 11; their 140 filed texts read here, 2 seconds
    apart): 55 had the same hash and all 55 are the same proposal (S 295 / H 406 of 2025, motor vehicle
    dealer laws, the Senate's a law; H 312 / S 252 of 2023, Siler City's mayor, both local bills for Chatham; H 44 / S 137
    of 2023, a constitutional amendment repealing the literacy test; H 281 / S 215 of 2023, extreme risk protection
    orders). The 15 whose texts differ stay apart, each a real difference: H 792 / S 536 of 2023 (60% and 40%), S 311 /
    H 434 of 2023 ("in Durham"), H 178 / S 294 of 2025 (one word), S 730 / H 1002 of 2025 (another bill under the title).
  - Known effect (as elsewhere): a pair where each passed only its own house is one record at stage 2 with both houses'
    passage flags (data_check's "at stage 2 with both houses' passage and no mark" LOOK lists them). The light history
    (2015-22) isn't paired: its files keep no bill texts.
- **Floor calendars (2026-12-02; convert.py's `floor_lines()`, read by `agendas()` through states/floorcal.py's
  `named()`).** The House writes the calendar's day into the history ahead, "Placed On Cal For 04/02/2025" (2025-26: 358 of
  617 lines the day before, most of the rest 2-6 days); the Senate rarely (78 lines). Each bill's latest such day in a
  house is a vote set for that day, unless a later line takes it off ("Withdrawn From Cal", a referral). No new download.
  Measured on every line (a hit: a step in that house on the day other than calendar lines and withdrawals): 2025-26 House
  77.9% that day (79.6% within 2 days), Senate 89.7% (97.4%); 2023-24 House 80.7% (85.4%), Senate 78.5% (84.1%). Replayed
  with FLOOR_TODAY=2025-04-01: 21 bills on the House's April 1 and 2 calendars. The Senate's calendar PDF
  (calendars.ncleg.gov/CurrentCalendarDoc/S) isn't read yet. agendas() no longer returns nothing when agendas.json is
  missing (the floor lines come from the bills).
- **Senate floor calendar (2026-12-02; fetch.py's `senate_calendar()`, convert.py's `agendas()`).** The Senate rarely
  writes "Placed On Cal For" lines (79 in 2025-26), so its calendar itself: calendars.ncleg.gov/CurrentCalendarDoc/S (no
  robots.txt on that host; a 302 to the day's text PDF, /CalendarDoc/2025/10030/Senate Calendar), read every run once the
  session has begun (one request and its redirect, at the 2-second pace), into data/nc/<year>/senate_calendar.json {day:
  [bills]}; a later reading of the same day replaces it. `senate_bills()` takes the day from "SENATE CALENDAR / Monday,
  June 22, 2026" and the bills ("  HB 1104   Title") of the order of business, stopping at an "ANNOUNCEMENT" or "COMMITTEE
  MEETING" part (its bills are a committee's). Each is a vote set for that day. Not measured: past calendars aren't listed
  anywhere (the Legislative Calendar's month pages link only the current ones; /CalendarDoc/<year>/<id>/ ids are sparse:
  9700 was December 15, 2025, 9950 June 22, 2026, 9300 and 9954 don't exist), and the two in-session calendars read on
  2026-12-02 (June 22, 2026, and today's) had no bills in their order of business. The Senate's own history lines that
  name a day: 90% that day (2025-26). How a filled calendar lists its bills (the "HB 96" spelling at a line's start) and
  when the next day's is posted are unverified: check in January 2027 (the run log's "Senate calendar: <day>: N bills").

- **Bills rewritten onto another subject (2026-12-09; states/rewrites.py, docs/features.md):** each roll call's file keeps
  the bill's title at the vote (`billTitle`, cut at 75 characters); the first house's last passing second or third reading
  before the other house's first committee substitute ("Reptd Fav Com Substitute", "Com Substitute Adopted"), against the
  title now, with no content word in common (initials and shortened words count: "GSC", "Emerg. Comm."), is a rewrite, by
  the committee the bill was in. 52 in 2023-24 and 72 in 2025-26 (36 and 43 laws), e.g. H565 ("Check Yes, Save Lives" ->
  "Limit Use of AI Medicaid/Commercial Insurance", Senate Health Care, 2026-06-03), H125 ("Adopt Official State Star" ->
  "Continuing Budget Operations", SL 2025-89), S55 ("Student Use of Wireless Communication Devices" -> "Expedited Removal of
  Unauthorized Persons", House Rules, SL 2025-88), H34, S378. Marked though the subject is about the same (read over,
  2026-12-09): H402 (the REINS Act -> "Limit Rules With Substantial Financial Costs"), S229 ("Authorize NIL Agency
  Contracts" -> "College Sports Updates"), H67 and H434 (widened). Their topics come from the committees from the rewrite on
  and the title, none when those name none (S55; the budget bills): the keyword list keeps every edition's. Votes of one day
  are in the order of their times (the page lists the newest first: S55's House passage and the Senate's concurrence of Jul
  29, 2025 read the wrong way round).

## Amendments shown as going to the voters (2026-12-02 audit)

- H 259 of 2023, the 2023 Appropriations Act (SL 2023-134), showed as a constitutional amendment going to the voters: its
  keywords list every subject in the index, "CONSTITUTIONAL AMENDMENTS" among them. `is_amendment()` now takes the keyword only
  for a bill that was never presented to the governor (amendments never are); the title rule is unchanged. Only H 259 changed.

- **The money step (2026-12-03, notes/todo.md item 19(a); states/nc/money.py, tracker.html's moneyAhead() and
  fundStep(), profile.js's `fundCal`):** the rules, read on ncleg.gov: House Rule 38(a) (H.R. 563 of 2025: a bill that
  "Carries an appropriation from the State" or "Requires or will require in the future substantial additional State
  monies" is "referred to the Standing Committees on Appropriations for a further report before being acted upon by the
  House"), 38(b) (bills that raise or cut revenue, levy or allow a tax, assessment or fee, or issue bonds: Finance); Senate
  Rule 42(a)-(b) (S.R. 1 of 2025: Appropriations/Base Budget and Finance); House Rule 32(a) (the Speaker's serial referral,
  "Ref to the Com on Health, if favorable, Appropriations, if favorable, Rules ..."); such bills are exempt from the
  crossover deadline (House Rule 31(e), Senate Rule 41(b); May 8, 2025). The governor presents the budget "at a mutually
  agreeable time to be fixed by joint resolution" (G.S. 143C-3-5(a)): March 15, 2023; April 24, 2024 (adjustments); March
  19, 2025; April 21, 2026 (adjustments) (the governor's releases; the "Governor's Budget" bills are filed a few days
  later, so they aren't used). Due June 15 in odd years and June 30 in even years; without one spending continues at the
  prior year's recurring level (G.S. 143C-5-4). The 2023 Appropriations Act (H259): House April 6, Senate May 18,
  conference report September 22, law without signature October 3; the 2025-27 budget (S257, "2026 Appropriations Act"):
  Senate April 17, 2025, House May 22, conference report July 2, 2026 (FY 2025-26 ran on continuing authority and SL
  2025-89). Fiscal notes come only on a money or Rules chair's request (House Rule 36.1, Senate Rule 42.1), so they aren't
  a signal. Measured (2023-24, each house's first referral to a committee other than Rules, read from each bill's own
  history in data/nc/<session>/bills, since the converter's actions keep only the first committee of a chain; budget bills
  aside): House straight to Appropriations 240 bills, none became law (nearly all ask for money for one place or program);
  Appropriations named behind the policy committee 67, 4 laws; Finance straight 23, 4; Finance named 93, 15. Senate:
  straight to Appropriations/Base Budget 118, 1; named 8, 0; Finance straight 53, 19; named 30, 12. The line: "It was sent
  straight to the House Appropriations Committee, where bills that would spend state money are weighed. Of bills sent there
  first in 2023-24, almost none became law on their own." / "It's also referred to the House Appropriations Committee ...
  Of bills referred this way in 2023-24, 1 in 10 became law." with the rule in the tip; Finance gets its line ("which weighs
  bills about taxes, fees and bonds") but no funding asks (not a sign of cost). Asks (`fundCal.withinSession`: none in
  December of the even year, when the next budget belongs to a new General Assembly): the governor until the release,
  then your legislators and each house's Appropriations chair, then the conference.

## Floor audio (2026-12-03; notes/hearing-video-survey.md)

The House keeps its floor sessions as sound files in its document site (www.ncleg.gov/Documents/9: "2025-2026 Session" >
"Audio Archives" > "2026" > "07-02-2026.mp3", links to webservices.ncleg.gov/ViewDocSiteFile/<id>). `states/nc/audio.py`
reads those folder pages once a day (about ten requests, fetch.py's get() at the 2-second crawl delay; a year's folder
once more after it ends) into data/nc/audio.json; convert.py's `videos()` links a bill's House floor day (a roll call,
second or third reading, concurrence, conference report or override in its House history) to that day's file as
"Audio", only when the House has one file that day (one 2026 day is in two parts: left out). 2023-24: 635 for 444 bills;
2025-26: 579 for 400 (local copy, 2026-12-03). The Senate keeps no archive; committee rooms' audio (www.ncleg.gov/Audio)
is live only, by room, so no "Livestream" link either.

## Extra sessions (2026-12-10)

ncleg.gov files an extra session as a session of its own, "2025E1" (the 2025-26 General Assembly's first), with its own
bill feed (/Legislation/Bills/LastActionByYear/2025E1/All/RSS), bill pages and roll calls; a session that doesn't exist
redirects to another page. fetch.py's `special()` reads each into data/nc/2025E1/ (one request a run to ask for the
next; one over for 60 days isn't asked for again), and convert.py's `specials()` adds its bills to the two-year session's
(docs/features.md, "Special sessions"). Since 2023, one: the 2026 First Extra Session, October 7, 2026 (HB 3, the gas tax
suspension, S.L. 2026-62, with SB 2, its twin: the page's heading names it, "Senate Bill 2 ( =H3 )"; three resolutions).
Asked for and not there: 2023E1, 2023E2, 2024E1, 2025E2, 2026E1.

**Roll call pages changed in 2026:** their labels' class is "fw-bold" since the summer, "font-weight-bold" before, so from August
to December 2026 no new roll call was read (12 left, H806 on: every run printed them as still to read); parse_vote()
reads both.

## What changed since it was introduced (2026-12-10; states/nc/version_diff.py, version_diffs.py)

- The sources: the editions a bill's page lists, each Word HTML at ncleg.gov (.../Bills/House/HTML/H805v4.html).
  Edition 1 is the filed text; each committee substitute and each engrossed set of floor amendments makes a new one; a
  conference report's text appears only in the ratified bill; the session law repeats it. Paragraph classes say what each
  is ("aBillSection" a bill section; "aSPTitle", "aSPHeading", "aHeading" part headings, left out). The heading's last
  line says how the edition came to be and when, which gives its code ("3SC", "4SF", "5R", "5RC") and its day.
- 2025-26: 464 bills with a second edition (148 laws), 1,505 editions to read: about 50 minutes at 2 seconds, so seven
  runs of 8 minutes; then one or two a bill as it moves. 2023-24 isn't read. Ten more bills were ratified with no second
  edition (nothing changed).
- The budgets (S257 of 2025: 200,000 to 300,000 words) are over MAX_WORDS and aren't compared. A bill with an edition
  that can't be read, or whose heading gives no day, has no record.
- The new title line compares short titles (the long ones are in capitals, and grow with each section).
- Size: median 4 KB a bill gzipped, the largest 78 KB (H125, 137 sections replaced twice); about 4 MB for the session,
  about 50 pieces of 80 KB. The saved texts are about 40 MB in the Actions cache.
- Read here against ncleg.gov (28 bills, 110 editions, 2 seconds apart): wholly rewritten: H125 (a state star, then the
  budget operations act), S310, S311, S403, S472, S599, H34, H67; trivial: H336 (two parcels), S155, H489, H50; the rest
  between (H2, H14, H106, H193, H332, H477, H636, H648, H775, H805, H926, H1114, S101, S706, S978, S1006). Fixed on the way: the
  ratified bill's missing short title read as a change; a quotation mark that opens in one paragraph and closes in
  another read as one; "July 1, 2025" to "October 1, 2026" said as two changes (states/ny/version_diff.py's
  one_number(), for every state on the shared code); a change to the effective-date section left unsaid when its main
  date stayed the same (the list said "Punctuation and spacing only.").
