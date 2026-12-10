# Connecticut

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Connecticut (started 2026-10-31):** `python3 states/ct/fetch.py` reads the General Assembly's CSV files from its FTP
  server (ftp://ftp.cga.ct.gov/pub/data/, read over HTTPS since 2026-12-02: below; see the ct-data-sources memory): bill_info (titles, statements of purpose, act
  numbers), bill_history, introducer, comm_ref, committee, subject and the legislator database, for the current year (top
  folder) and archive/<year>; small, so read in full each run. 2023 and before are only flat files at the archive's top
  level ("2023bill_info.csv", bill_history, introducer, subject, "2023LegislatorData.xlsx": no comm_ref, committee or
  actions); fetch.py reads those years once, under the usual names, the spreadsheet as LegislatorData.csv (read without
  dependencies), and keeps four years back (2022-26: two finished sessions of each kind for the statistics). There, dates
  are "1/23/2023" (`rows()` makes them ISO), introducer codes are unpadded ("1", "115A" for a mid-session replacement:
  the spreadsheet's dist_code), and committees come from the nearest later year's list (referral lines carry the code).
  2022: 169 laws, 2 vetoed (PA 22-1..146, SA 22-1..24); 2023: 235 and 5 (PA 23-1..208, SA 23-1..31). One session a year (`years: 1`; long in odd years, short
  in even: `opens()`/`sessionEnds()` in profile.js are the Wednesday after the first Monday of January or February, June
  or May). Committees are joint (both houses' members); `commIntro` says so. Sponsors are codes: "006" a House
  district, "S06" a Senate district, letters a committee (committee bills). A Public Act number comes when both houses
  pass the same text, before the governor acts (HB 7004 of 2025 got one and was vetoed): it decides "passed both
  houses", and only "SIGNED BY GOVERNOR" is a law. History lines kept as written are in sentence case so "REFERRED TO
  OLR, OFA" (research and fiscal offices) can't pass for a committee referral. The files are UTF-8 with a few
  Windows-1252 bytes (decoded as one or the other). No votes in the files (floor votes now come from the journals: below); the site's list of vote sheets is under
  /asp/, which robots.txt disallows (and the site omits GoDaddy's G2 intermediate certificate). "What it does" is the
  statement of purpose. Legislators (phones, emails, committees, leadership) from the database; Capitol phones are the
  caucus offices' shared lines. Towns from the Census county-subdivision files (169). Earlier years linked by title and
  purpose words.
- **Committee agendas (2026-11-22):** the FTP server has no meeting data, so `agendas()` in states/ct/fetch.py reads
  www.cga.ct.gov (robots.txt disallows /asp/cgabillstatus/, /asp/menu/ and a few others, not these): the Schedule of
  Events' own feed, `/basin/api/v1/calendar-events/` (what calendarofevents.asp's script reads: about a year of events, each
  with its committee code `office_code`, kind `mtg_type` (COM a committee meeting, PHR a public hearing, PHC a hearing
  followed by a meeting), start in Eastern time written with a false "Z", and `url`, its agenda PDF once posted:
  /2026/JUDdata/ca/pdf/2026ca-00323-R001000JUD-ca.pdf, .../pha/pdf/...-pha.pdf for hearings), then each agenda from
  yesterday to three weeks ahead through pdftotext: bills read "S.B. No. 89", "H.B. No. 5308", "H.J. No. 1". Events whose
  title begins "CANCELLED" are left out. Committee names from committee.csv, as "Joint Judiciary". The site omits GoDaddy's
  G2 intermediate certificate, so fetch.py adds it to a copy of the system's certificates (data/ct/ca.pem, as Illinois
  does). One request for the feed plus one per posted agenda (31 in the three weeks from 2026-03-20). Tested with the date
  set to 2026-03-20 against the saved feed and the Judiciary agendas of 3/23 (18 bills, all matching records) and 3/4
  (hearing: SB 89, 262, 294, 296, 297); a hearing of nominations only lists no bills. Needs pdftotext on the runner (the
  workflow's run line installs poppler-utils). Untested: how early agendas are posted in session, and revised agendas.
- **The files over HTTPS (2026-12-02):** the FTP server's tree is also served by the General Assembly's web server, at
  https://www.cga.ct.gov/ftp/pub/data/ (the same machine, 159.247.160.63; robots.txt allows /ftp/; folder listings answer
  403, a missing file 404). fetch.py's `curl()` reads every file there first (6 quick tries: the web server drops a TLS
  handshake now and then, "unexpected eof" after 5 s, about half the tries from the owner's computer, none from GitHub's
  in a test), then FTP (2 tries); whether an archive year has a folder or flat files is asked with a HEAD (`archived()`;
  the FTP listing only as a fallback). Why: FTP failed GitHub's runners most of the time: in the 46 download runs of
  2026-11-28 to 12-02, 583 of 1,080 files (54%) came in after 3 tries each, all 24 in only 8 runs (each failed file cost
  up to a minute, so the job took 11-29 minutes instead of 1), with no pattern by hour; a test run (46883928671) got 2 of
  6 FTP listings, the others timing out connecting to port 21 or to the passive-mode data port (active mode: reset),
  while over HTTPS all 16 files of 2025-26 came at the first try (0.2 s each; the 6 FTP also gave that run were the same
  sizes and rows) and 20 of 20 HEADs answered. From the owner's computer port 21 never answered (0 of 5). The HTTPS files
  differ only in form from copies saved in November: a byte-order mark, every field quoted, "1"/"0" for "True"/"False"
  and type codes without padding, none of which convert.py reads.
  A file that fails is tried again after the others, then once more three minutes on, while the run's file reading is
  under 10 minutes (`retry()`; past that, nothing more is asked, so CT stays in the quick lane), and the last copy is kept.
  Each file read every run notes its last good read in data/ct/file_times.json (`{"2026/bill_history.csv": {"ok", "tried",
  "failing_since"}}`); check_site.py's freshness() warns when one is over 12 hours old and fails over 24 (any state with
  such a file; state_hash.py ignores it). tools/accuracy/ct.py reads the same way (HTTPS, then FTP), and when neither
  answers compares with the download's copy while it's under 6 hours old, saying so in a "LOOK ct: ... compared with our
  download's copy of 10:50 UTC ..., the server unreachable now" line (it then catches misreadings, not a stale download).
- **The next session (2026-11-22):** the FTP server has no prefiled bills; its top folder moves on to the new year around the session's first bills (2024's archive folder appeared 2025-01-06, 2025's 2026-02-25). fetch.py reads a year only once the top folder holds it (`newest()`; also before January 1 if it moves early), makes no folder for a year the server doesn't have, and reads every year from the archive while the top folder's bill_info has no bills, so an empty new session never overwrites the last one; the site shows 2027 from the run after its first bills appear (the session opens January 6, 2027).
- **Floor votes (2026-11-22):** from the House and Senate Journals (www.cga.ct.gov/<year>/jnl/, which robots.txt allows):
  `states/ct/journals.py`. One PDF a session day, its address built from the day, `/2025/jnl/h/pdf/2025HJL00501-R00-JNL.PDF`
  (Senate `/s/pdf/...SJL...`); the folder has no listing (403), so the days asked for are those the history names for a
  floor vote in that house (`floor_steps()`: "HOUSE PASSED", "SEN. PASSED, HO. AMEND. SCH.", "ADOPTED, HOUSE", "HOUSE
  REJECTED BILL" ...). PDFs are 1-8 MB; only their text is kept (data/ct/<year>/journals/H0501.txt), each read once; a
  404 is asked again at most once a day for 60 days (`missing.json`). fetch.py gives it ten minutes a run, newest days
  first: about 50 journals a long session, 36 a short one (2026: 36 in 2.3 minutes), so a first copy of 2022-26 takes two
  runs (until then data_check FAILs "floor votes missing?" for the older years). Each roll call prints its totals ("Those
  voting Yea .... 144"), the sentence ("On a roll call vote House Bill No. 7083 as amended by ... was passed.") and a grid:
  House surnames ("Y ALLIE-BRENNAN", "X JACOBSON", "JOHNSON, D."; matched to the year's legislator list, then the year
  before's for members who left mid-session, Kevin Ryan and Robert Sanchez in 2025), Senate districts and names ("N 21
  JASON PERILLO"); X or A is absent. The names must add up to the printed totals, else only the tally is kept (one in 2025:
  SB 1234, whose grid the Senate Journal of 2025-05-08 left out). Layout quirks handled: "VACANT" and a bare district number
  for an empty seat, a letter alone on its line with the name on the next, a page break between the sentence and the grid.
  The Senate's consent calendar is one roll call ("On the roll call vote the Consent Calendar No. 1 was adopted.") for every
  bill placed on it since the day's last one, placed one at a time ("the bill was placed on the Consent Calendar", after the
  bill's heading) or as a list ("The following bills ... placed on the Consent Calendar"). Amendments' roll calls are left
  out. A roll call is kept only when the bill's history has a floor vote in that house that day or the next; the journals'
  slips: a sentence naming another number than its heading ("Senate Bill No. 247" under "S.B. No. 274", 2026-04-14: given
  to the heading's bill when the sentence's has no floor vote then), numbers wrong in both (HB 5542 for HB 5442, SB 465 for
  SB 425 in a consent list, 2026: left out, 4 a year), a passage printed over another vote's grid (SB 148 of 2026, "was
  passed" over an amendment's 11-21: a "passed" whose tally lost is left out), and bills whose roll call the journal never
  prints (SB 3 of 2025, its sentence right after an amendment's grid). 2025: 309 of 317 bills that passed a house have a
  floor vote (517 roll calls); 2026: 257 of 258 (444). Timeliness: the House's journals are posted the day after (2026's
  Last-Modified: 03:00-08:00 the next morning; the last day's, May 6, on May 12); the Senate's are revised months later
  (several re-posted in September 2026), and a journal once read isn't read again. Not found under these addresses: the
  November 2025 special session (H1112, S1112, S1113 answer 404). The vote sheets (/2025/VOTE/H/PDF/2025HV-00059-R00HB06434-HV.PDF)
  aren't used: their numbers can't be derived.
- **Committee votes by member (2026-12-10; states/ct/tally.py):** every vote a joint committee takes to report a bill has a
  "Vote Tally Sheet" PDF, www.cga.ct.gov/2026/TS/H/PDF/2026HB-05220-R00GAE-CV...-TS.PDF (robots.txt allows /<year>/). The
  committee's own vote number is in the name, but the General Assembly's public FTP site lists the same files
  (ftp.cga.ct.gov/<year>/TS/<h|s>/pdf/): that listing is the index, about 6,200 sheets for 2022-26. Read newest first, 1 s
  apart, 6 minutes a run (2-3 days for the first copy), kept parsed in data/ct/<year>/tally.json. Counted: "Joint
  Favorable..." (approved) and "Motion Failed"; left out: amendments' sheets. A sheet gives each member's district, so
  shared surnames are told apart. Committees are joint, so one vote holds senators and representatives: profile.js's
  `jointVotes` makes tracker.html match members of both houses and name no house ("Approved by the Judiciary Committee");
  the record's house is that of the referral. Where the files date the report a few days off the vote, the history takes
  the vote's day (`floor_day`). Checked: 69 sheets' members read a second way (by position on the page), all the same, all
  adding up to the printed totals.
- (2026-11-22) The legislator database's email column holds the Senate Democrats' contact-form addresses
  ("https://www.senatedems.ct.gov/senator/john-fonfara/email-contact"), 25 of them: contacts.py shows them as the form.
- **Veto messages (2026-11-22):** from the governor's numbered Bill Notifications on portal.ct.gov
  (/governor/-/media/office-of-the-governor/bill-notifications/<year>/bill-notification-<year>-<n>.pdf; robots.txt allows
  it; a missing number answers a "404 Error Page" in HTML), found by number, no table: states/ct/vetoes.py. Each
  notification lists the bills signed, "signed and line-item vetoed" and vetoed; a veto's entry says on which page its
  letter is ("The veto message can be found on page 4", 2025; "The veto message for this bill can be found on page", 2023),
  or (2024, 2026) the letter follows with no page given and is found by its "Senate Bill 226". Letters are typed (2025's
  HB 5002, SB 8; 2026's SB 298) or scanned (read by OCR: 2022-24 and 2025's HB 7004 and line-item vetoes). Checked
  2026-11-22: every veto of 2022-25 (2, 5, 2, 3) has its message, plus the line-item vetoes of HB 7066 and HB 7067 of 2025
  and SB 298 of 2026 (shown on the law). Notifications per year: 17, 13, 13, 19, 13. OLR's yearly "Veto Package" has only
  excerpts. The FTP files have no line-item veto step, so a line-item veto shows only as the governor's letter.
- **Older years' "What it does" (2026-11-29):** the statements of purpose (bill_info's stmt_purp) are kept in the light
  files as `what` (states/LIGHT.md): 2015-2021 patched locally with `python3 states/light.py --what ct` (one bill_info file a
  session; outcomes unchanged): 97-99% of bills.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the house that passed it last, after the other, adopted an amendment schedule of its own ("HOUSE ADOPTED HOUSE AMEND. SCH. A", "HOUSE PASSED, HOUSE AMEND. SCH. A" on a Senate bill; "SEN. ADOPTED HO. AMEND. SCH. A" is agreeing to the other's), with no Public Act number yet; `conf` from a conference line (none). 1 in 2022, 2 in 2023, 2 in 2024, 3 in 2025, 0 in 2026; HB 5125 of 2026 (the Senate adopted only the House's schedule, passed it, then "SENATE RECONSIDERED" and "MATTER PASS RETAINED") showed as passed by both houses: since 2026-11-30 "SENATE/HOUSE RECONSIDERED" undoes that house's passage until it passes again (the only bill it changes in 2022-26; HB 7066 and SB 1336 of 2025, SB 459 of 2024 passed again), so it shows as passed by the House. Checked from bill_history: SB 432 and HB 5172 of 2024, SB 7 of 2025 ("DISAGREEING ACTION, TABLED FOR CAL., SEN."). **2026's 0 is real (checked 2026-12-03):** the five 2026 bills with a disagreeing action in bill_history.csv (SB 444, SB 220, HB 5354, HB 5521, HB 5563, all within the session's last three days) were each passed again "in concurrence" and became Public Acts; no 2026 bill sits at stage 2 with both houses' passage. Also checked from bill_history: SB 1427 and SB 1523 of 2025 and HB 5172 and SB 432 of 2024 (marked; no passage in concurrence follows).

- **Older years left at the governor's desk, settled (2026-11-30):** 2018: SB 105 (Special Act 18-1) and SB 206 (Public Act 18-43, unsigned), from the governor's Bill Notifications (by hand). states/ct/light.py's settle(), kept in states/ct/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Constitutional amendments: the second adoption (2026-12-02).** A first adoption's title is "RESOLUTION PROPOSING ..."
  or "AMENDING ..."; the next Legislature's, after a first adoption by a majority but less than three-fourths, is
  "RESOLUTION APPROVING A STATE CONSTITUTIONAL AMENDMENT TO ..." (HJ 1 of 2023, no-excuse absentee voting: adopted by the
  House 2023-05-10 and the Senate 2023-05-30, "Resolution Act" 1 in bill_info, "TRANSMITTED TO SECRETARY OF THE STATE"),
  which `is_amendment()` missed, so 2022-26 showed no amendment sent to the voters. Now read: HJ 1 of 2023 at stage 3,
  `amendmentFinal` true (its history has no "3/4" line), "Goes to the voters" in 2024; its Senate twin SJ 29 (the same
  title, never on the floor) is a record of its own. 2023: 33 amendments (31 before). No other amendment passed both
  houses in 2022-26 (the files' histories; 2022's HJ 114, the first adoption of the same question, stops at its House
  calendar in our copy). Voters' result: Question 1 of November 5, 2024 passed, 843,153 yes to 610,694 no (57.99%), the
  Secretary of the State's election history database (electionhistory.ct.gov, which draws its numbers with scripts:
  the figures as a search engine quotes that page, matching Ballotpedia's), in states/ct/ballot_results.json
  ("2023:HJ1"), the owner's decision 2026-12-02.

- **Identical House and Senate bills (measured 2026-12-02; not paired):** the files name no companion (bill_info.csv has
  no such column; no history line says "companion" or "identical"), and Connecticut doesn't file them as other states do:
  most bills start as one member's "proposed bill" (a title and one-sentence statement of purpose), and the joint
  committee folds the ones it takes up into its own committee bill. Members of each house often propose the same idea
  ("Eliminating the highway use tax", 12 proposed bills of 2025, 9 House and 3 Senate), but those are separate members'
  proposals, not one bill filed twice. Bills whose title and statement of purpose only one House and one Senate bill share:
  2 (2022), 13 (2023), 2 (2024), 19 (2025), 3 (2026), nearly all proposed bills that died at referral (HB 5132 / SB 719 of
  2023, leaving the popular vote compact; HB 5159 / SB 131 of 2025, the spring peeper). Too few, and not companions:
  left apart. Proposals that became part of a committee bill are states/part_of.py's ("INCORPORATED IN").
- **Photos (2026-12-03):** the General Assembly's own photos are by seat, www.cga.ct.gov/legpics/044.png for House
  district 44 and S21.png for Senate district 21 (Open States links 113.png, House district 113's, for Jason Perillo, a
  senator since 2025: his old seat's photo, now Amy Romano's). photos.py's `ct_photo()` asks for each member's seat's
  photo (preferred when it answers; most are 1-3 MB PNGs, made into small copies), and `seat_photo_ok()` leaves out an
  Open States legpics link for another seat. cga.ct.gov doesn't answer from the owner's computer (the connection is
  reset), so this is tried only on GitHub, where about half the legpics answered before (the rest "net": kept as they
  were). 148 of 187 before; 147 here (Perillo's wrong photo dropped) until GitHub's runs check the seats' photos, which
  should bring nearly all 187. The House Republicans' site was redesigned (its old photo links now answer a web page:
  16 "bad"); its new pages (www.cthousegop.com/candelora) show each member's headshot, a fallback if legpics don't answer.


## Speaking up at a hearing (2026-12-03)

Public hearings (the events feed's PHR and PHC) are marked "hearing" in agendas.json, and the bill panel links the committee's Written Testimony Submission form, ?comm_code=<code> (convert.py's testimony_codes(), from committee.csv). The form was read from a GitHub run (2026-12-03, a one-time probe branch, since deleted): this computer fails the TLS handshake with cga.ct.gov. PDF uploads; public record; staff review before posting; "Submit Anonymously".

## Special sessions (2026-12-10)

A special session's bills are in the year's own files under another session number (bill_info's `sess_num`: 2025's
regular session is 185, November 2025's special session 189); convert.py's `specials()` reads them so (the numbers above
the regular session's, in order) and marks their records (docs/features.md, "Special sessions"). Until 2026-12-10 they
showed as regular bills. Since 2022, all laws: November 2022, HB 6001; September 26, 2023, HB 7001 (the year's 2nd: the
one of September 19 confirmed a Supreme Court justice, no bills); June 2024, SB 501; November 2025, HB 8001-8004. 2026 had none
by December. The files carry them only once the archive folder does; nothing more is asked for.

## Special sessions of 2015-22 (2026-12-10; states/LIGHT.md, "Special sessions")

The light files already held 2015-21's special-session bills; states/special.py marks them by the day they came in,
against bill_info's session numbers for every year (2026-12-10: May and September 2016's, SB 501-505 and SB 601, had been
missed, and the places of 2017, 2019 and 2020's put right). Found on the way: convert.py didn't read "VETO OVERRULED, HOUSE"
and "VETO OVERRULED, SENATE", so five laws of 2016-17 showed as vetoed (HB 5420, HB 5437 and SB 302 of 2016; HB 6880 and
the special session's HB 7601 of 2017-18). It takes both houses' lines to make a law.
