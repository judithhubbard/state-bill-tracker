# Nevada

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Nevada (built 2026-11-09):** `python3 states/nv/fetch.py` reads
  NELIS (www.leg.state.nv.us/App/NELIS/REL/<session>/: server-built HTML fragments, no API; robots.txt bars only
  */Reports/* (the veto messages), exhibits, opinions and fiscal-note folders; see its docstring) into data/nv/<year>/;
  `python3 states/nv/contacts.py` (every session; add it to states.json's run after fetch.py) builds the contacts. The
  Legislature meets in regular session only in odd years, 120 days from the first Monday of February (`opens()`,
  `adjourns()` = day 120 in profile.js; the 83rd was 2025, the 84th opens February 1, 2027): a page per session labelled
  "2025–26" (`YEARS = 2`), the next session's prefiled bills (from late October) as the upcoming page. Special sessions'
  bills are shown with them (below). The lower house is the Assembly (`LOWER = "A"`, seats "A:30", "Asm."; 42 Assembly and 21 Senate
  districts, drawn separately). `states/nv/convert.py` reads each bill's Overview page: the one-line summary is the title
  (without its "(BDR 52-503)"), the official "AN ACT relating to ..." title the summary, and the history, several steps to
  a line, matched by one tokenizer (`TOKENS`; `python3 -m states.nv.convert` prints any text it didn't read, and the laws
  and vetoes compared with the lists). The lines don't name the house: the bill is followed ("To Senate." / "In
  Senate."; a veto message goes to the house of origin). "From committee: Do pass" / "Amend, and do pass as amended" /
  "Without recommendation" are committee reports (no tallies; committees don't vote bills down: a bill not reported by the
  deadline dies, "(Pursuant to Joint Standing Rule No. 14.3.1, no further action allowed.)", the 14.3.1-.4 deadlines on
  days 68, 79, 103 and 110 (102 and 109 until 2026-11-30: the 2025 calendar's May 16 and May 23, counting February 3 as day 1): `originDeadline()` is day 79, and `STATE.endedNote()` words the deadline deaths and floor
  defeats); "From committee: Concur in ... and further amend" is a conference committee's report, not a standing
  committee's. "Read third time. Passed[, as amended]. (Yeas: 24, Nays: 18.)" is the passage, "Lost." a defeat, "Action
  (of passage) reconsidered." undoes the house's last vote. "To enrollment." is passed both houses (after "Senate
  Amendment No. 667 concurred in." or both houses adopting a conference report), "Enrolled and delivered to Governor."
  sent, "Approved by the Governor. Chapter 60." a law (`STATE.lawWord` "Chapter", of the Statutes of Nevada), "Vetoed by
  the Governor." Laws and vetoes also come from the session's lists and agree with the histories bill for bill; chapters
  run 1-N with none missing: 2023 535 laws (AB 269, SB 266), 75 vetoes (the record reported at the time); 2025 519 laws
  (AB 288, SB 231), 87 vetoes (NELIS's list of 86 and SB 99, below). No veto was overridden. SB 99 of 2025 was vetoed June 2, 2025 and returned to the Senate with a veto
  message, but NELIS's history (read again 2026-11-09) shows only "Enrolled and delivered to Governor" and "(No further
  action taken.)", and it's on neither the laws nor the vetoed list: `VETO_FIX` in convert.py (a documented correction
  table) makes it a veto with a line saying the record misses it, for 87 vetoes in 2025, the press's and the governor's count (his letter on SB 99 is on his 2025 veto messages page: Veto messages, below). Any other
  bill delivered and neither signed nor vetoed once the governor's time is up (`gov_due()`) gets "The records show no
  decision by the governor" and stays stage 4 without a deadline (`govDeadline()` returns none once past); under Art. 4,
  sec. 35 it would be law without signature, but SB 99 shows the record can just miss a veto, so no outcome is guessed. A veto
  during the session goes back to the bill's house at once ("Bill read with Governor's veto message", then "No further
  action taken"); a veto after the session (2023: 43; 2025: 54) goes to the next regular session, which can override it
  by two-thirds of each house (28 Assembly members, 14 senators): convert.py adds the line "Vetoed after the session
  ended: the veto goes back to the Legislature's 2027 session", which `STATE.vetoReturns()` reads (shared hook, added
  2026-11-09: tracker.html's status line, "what's next" and the ask to vote to override or sustain, until that session
  adjourns). An override would be "Passed, notwithstanding the veto of the Governor." (a guess at the wording: none in the
  data yet; check when the 2027 session acts). Joint resolutions whose bill draft is a "C-" request propose
  constitutional amendments: tagged "const", a majority of each house's members in two sessions in a row, then the voters
  at the next general election; they go to the Secretary of State ("File No. 24"), never the governor (2023 AJR 5, AJR 6,
  SJR 7; 2025 AJR 8: first passages). A first passage comes back in the next session under its first session's number
  ("AJR6* of the 82nd (2023) Session"), listed in that session's "All Previous Session Bills" (SelectedBillTypes=PSB,
  beside the vetoed bills returned): fetch.py's `second_rounds()` saves the list (prior.json) and each one's history
  (prior/AJR6.html; daily while the session is live, then once), and convert.py's `second_round()` adds those steps to the
  first passage's record: "Back in the 2025 session for its second passage", the referral, and either passed again
  (`passedAgain`: profile.js's `amendmentFinal`, then the voters) or died ("Missed a deadline (Joint Standing Rule
  14.3.1): no further action allowed", else the session's end: `lapsed`, shown "Died: not passed again in 2025"). 2023's
  AJR 5 (lotteries), AJR 6 (National Popular Vote Compact) and SJR 7 (reproductive rights) were all referred to committee
  on Feb 3, 2025 and died there on April 12, 2025 (checked 2026-11-26; Ballotpedia: AJR 6 not on the 2026 ballot). Other joint resolutions (memorials) are left out; the laws list includes
  resolutions, which aren't counted. Floor votes: each final passage member by member (votes/), matched to its history
  line by house, day and tally; NELIS calls every one "Passed", lost ones too (AB 500 of 2025: 25-17, short of
  two-thirds; then 20-22), so the history decides. SB 1 of 2023 carries two May roll calls that match none of its history
  lines (left out). Roll-call names "Anderson, Natha" match the session's member list by house, last name and first name;
  Sen. Heidi Seevers Gansert is "Seevers O'Gara, Heidi" in 2023's roll calls (`seat_of()` matches the first word of the
  last name). Committee-sponsored bills (prefiled for agencies, local governments and officials: 416 of 1,049 in 2023,
  453 of 1,119 in 2025) show the committee as sponsor ("Assembly Committee on Judiciary"), as Idaho's do, so
  legislators' sponsorship numbers count only their own bills; How's "About this data" says so. The next session's
  prefiled committee bills name no committee yet ("A Senate committee (not yet named)"). "What it does" is the
  Legislative Counsel's Digest ("From the Legislative Counsel's Digest."), each paragraph led by its "This bill ..." /
  "Section 3 of this bill ..." sentences, background-only paragraphs last, statute citations removed (`digest_text()`);
  appropriation bills have none. Topics: the NRS title in the bill draft number (`NRS_TOPICS`: "(BDR 52-503)" is Title
  52, Trade Regulations), committees (`COMMITTEE_TOPICS`) and title words. Earlier sessions linked by the same official
  title (one bill each), or the same member with 60% of the title's words and 40% of the summary's (`earlier()`; 26 from
  2025 to 2023, read over by hand), never laws or appropriations. Bill links: NELIS's overview by bill key. Hearings:
  `agendas()` reads each bill's Upcoming Hearings. Contacts: the member list (party, district, Carson City room and
  phone, Las Vegas office room, post), committees with chairs and vice chairs; emails the Legislature's own (decoded,
  below), else Open States' public-domain file (data/nv/openstates_people.csv), matched by seat and last name. Toby Yurek (Assembly 19) resigned in October 2025: left out of 2025's
  contacts. The 2027 list (members-elect, from November 2026) still shows 2025's leadership posts, so no posts are taken
  from it; Assembly members and senators take office the day after the election. Leaders: Speaker Steve Yeager, Senate
  Majority Leader Nicole Cannizzaro (the Lieutenant Governor presides over the Senate); the 84th session chooses its own:
  update `LEADERS`. Governor Joe Lombardo (R) ran again in November 2026; if a new governor takes office January 4, 2027,
  add them to `GOVERNORS` and legislatures.json. Governor 5 days (Sundays excepted) in session, 10 days
  (Sundays excepted; calendar days in the profile until 2026-11-21) after adjournment; a bill not acted on becomes law.
  The governor's phones and contact page are from gov.nv.gov (checked by
  program 2026-11-09, not by the owner). Places (`towns.py`, run once): cities, Census-designated places (most of the
  Las Vegas valley) and counties, separate Senate and Assembly lists.
- **Emails after the election (2026-11-22):** Open States' current people file lists the members-elect since the November
  2026 election, so 16 members of the 2025 Legislature who sit until February lost their emails (46 of 62). contacts.py's
  `keep_emails()` keeps a seat's email from the last contacts file, else from states/nv/emails_2025.json (60 members'
  emails as Open States gave them on 2026-11-09), when the seat's member has the same name. 2 members had none even then.
- **Official emails, decoded (the owner, 2026-12-07):** leg.state.nv.us shows members' addresses behind Cloudflare's
  email-address obfuscation (`data-cfemail="<hex>"` or `/cdn-cgi/l/email-protection#<hex>`; the first byte is the key,
  each byte after it XOR the key is one character). The owner approved decoding them, as an exception to the
  blocked-sites rule for this obfuscation only: nothing else is gotten around (a challenge page or a 403 still stops
  the run). fetch.py's `cf_email()` decodes them on the member lists (the members-elect list's second line, "Email:")
  and member pages only, pages it already read with its own User-Agent and 1-second spacing (robots.txt allows
  /App/Legislator/), and keeps an address only when it is at asm.state.nv.us or sen.state.nv.us (members.json "email"
  from the list, "page_email" from the page; the saved pages carry the decoded address, everything else obfuscated is
  left out). contacts.py prefers them to Open States'. `emails_from_saved()` fills a members.json written before this
  from the saved lists, with no request. Checked 2026-12-07 against the live 84th (2027) lists: 60 of the 61 members
  listed have an address (Senator-elect Danielle Gallant, Senate 20, has none listed), 13 of the 14 members-elect
  without one in the last local contacts file, e.g. Alexis Esparza (alexis.esparza@asm.state.nv.us), Ryan Hampton
  (ryan.hampton@asm.state.nv.us), Shelly Cruz-Crawford (shelly.cruzcrawford@sen.state.nv.us).
- **Committee votes from the minutes (2026-11-22):** NELIS has no committee roll calls, but the committees' minutes do
  record each work-session vote. fetch.py reads each standing committee's Meetings tab (meetings.json: every meeting's
  date, its final minutes' link and each bill's result, "SB20: Amend, and do pass as amended") and downloads, once each,
  the minutes of meetings that reported a kept bill (about 270 a session; 300 a run at most, after everything else;
  pdftotext, saved as minutes/<Assembly-JUD-1117>.txt.gz; one failing three times is left, never holding Nevada back).
  robots.txt (www.leg.state.nv.us and archive.leg.state.nv.us, where the minutes' links redirect, the same file, read
  2026-11-22) bars, for all agents, `/*.axd`, `*/Reports/*`, `*/ExhibitDocument/*`, `/App/Opinions/*`,
  `/App/Lobbyist/Paytest` and two fiscal-note folders, with no crawl delay; /Session/<session>/Minutes/ and the
  Meetings tabs are allowed. convert.py's `committee_votes()` ties each history report ("From committee: Do pass.") to
  the latest passed motion naming the bill ("ASSEMBLYMEMBER MARZOLA MOVED TO AMEND AND DO PASS SENATE BILL 347 (1ST
  REPRINT)", "SENATOR DALY MOVED TO DO PASS A.B. 147", "TO DO PASS S.B. 1, S.B. 2 AND S.B. 3") in that committee's
  minutes on or before the report's day, at a meeting whose result for the bill is a report. The minutes name only the
  noes and those away ("THE MOTION PASSED. (ASSEMBLYMEMBERS COLE, GRAY, HANSEN, HARDY, AND YUREK VOTED NO.
  ASSEMBLYMEMBER GOULDING WAS ABSENT FOR THE VOTE.)"; "WAS EXCUSED FOR THE VOTE", "ABSTAINED"): the ayes are the
  minutes' own "COMMITTEE MEMBERS PRESENT" less those named, and members listed absent are excused or absent; names are
  matched to that list, then to the session's member list by house and last name. A vote is left out when anything
  doesn't read: a result in other words, a name not on the committee, a motion with no result. Motions that killed a
  bill (indefinite postponement, failed do-pass motions) have no history line to tie to and are left out, as are
  reconsiderations, BDR introductions and joint meetings filed under the other house's committee. On 74 minutes read
  locally (of 528 wanted), 477 of 490 reports in them got a vote (97%); every vote's ayes plus those named equal the
  committee's size; SB 347 of 2025 in Assembly Judiciary 9-5, as the minutes say. The rest comes in GitHub Actions'
  runs (two). Traps: results with typos ("UANIMOUSLY", "UNAMIMOUSLY", "UNANIMOUSY", "THE MOTION CARRED"; `unanimous()`),
  "THE MOTIONS CARRIED" for several bills; names with suffixes ("Max E. Carter II" in the head, "CARTER" in the result;
  `_fold()` drops them); a motion rescinded or rewritten before its result (left out). data_check LOOKs at committee votes
  that count more members than the committee usually has (a members list read wrongly).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house amended it after the first passed it ("Amended in the Senate (amendment 627)", then its passage) with no concurrence ("... concurred in. To enrollment.") or conference report adopted by both; `conf` from a refusal to recede, "A conference committee was requested", a report. 4 in 2023 (1 in conference), 14 in 2025 (1). Checked: AB 198 of 2023, AB 487 and AB 386 of 2025.
- **Veto messages (2026-12-02):** `states/nv/vetoes.py` reads the governor's yearly page
  (gov.nv.gov/executive-actions/<year>-veto-messages/; robots.txt allows /), weekly until the year's end, and each letter
  it links once ("2025 - AB597.pdf", "AB600 Veto Message.pdf", "2025/SB121.pdf", "2023-06-16_Veto_AB74.pdf"; cover letters
  returning several bills left out) into data/nv/vetoes/<year>/ (states/letters.py's scanned(): scans with the office's
  own OCR text layer; the page links each original). The bill is the one the letter's "Re: Senate Bill 99 of the 83rd
  Legislative Session" names. Only the reasons: from after the act's quoted title ("... which is titled as follows: AN ACT
  ...") to "For these reasons, I veto this bill and return it ...". The pages link 74 of 2023's 75 vetoes (not SB 429) and
  77 of 2025's 87 (not AB 105, 328, 392, 434, 589; SB 71, 100, 156, 305, 428, though the day's cover letters name them).
  Some unlinked letters are in the same folder under the day's own kind of name ("AB328 Veto Message.pdf" answers;
  "SB305 Veto Message.pdf" doesn't): fetch() tries the page's file-name patterns with each unlinked veto's number, once a
  month (about ten names a bill). SB 99's letter (June 2, 2025, to the Senate's Majority Leader) is on the 2025 page: the
  official source for `VETO_FIX`, whose line now cites it. The governor's counts, 75 and 87, are the site's (the veto
  survey's 73 and 84 were a miscount: the live status files have 75 and 87).
- **Floor calendars (2026-12-02; fetch.py's `daily_files()`, convert.py's `agendas()`).** Each house's Daily History
  (/Session/83rd2025/History/Assembly/Final/HistoryDaily_20250521.pdf, redirecting to archive.leg.state.nv.us; robots.txt
  allows /Session/) ends with the next day's Daily File ("ASSEMBLY DAILY FILE / For Thursday, May 22, 2025"): RESOLUTION
  FILE, SECOND READING, GENERAL FILE ("A.B. 559—Do pass, as amended (1st reprint) (WM)"), UNFINISHED BUSINESS (concur /
  not concur), CHIEF CLERK'S DESK, then the summaries (not read). While the session runs (`in_session()`, February to
  mid-June), each run looks for each house's newest Daily History of the last four days, the newest first, under two
  spellings (".../Final/HistoryDaily_<ymd>.pdf" and ".../HistoryDaily_<ymd>.pdf": during a session the posted path is
  unverified, since the "Final" copies were regenerated later), one try each, and reads each found one once, into
  data/nv/<year>/floor.json. The Senate's General File is a vote set for that day; the Assembly's General File and both
  houses' Second Reading, Resolution File and Unfinished Business are "listed"; the Chief Clerk's desk (bills held) is
  left out. Measured on three Daily Files of 2025 (Assembly April 16 and May 22, Senate April 16; read 2026-12-02, 5
  requests), against the bills' other steps: Assembly General File 99 of 162 (61%) that day, 91% within 2 days; Senate
  General File 35 of 44 (80%), 84%; Second Reading 29 of 29; resolutions and concurrences few. Odd years only. Check in
  February 2027 which path the Daily Histories are posted at and when.
- **Identical Assembly and Senate bills (measured 2026-12-02; few, left apart):** every bill is its own bill draft request
  (no BDR number is shared by an AB and an SB), and NELIS names no companion. Only 7 AB/SB pairs of 2023 and 4 of 2025
  share their whole title ("AN ACT relating to elections; revising certain deadlines relating to the return of mail ballots
  by mail ...": AB 230 / SB 135 of 2023; AB 81 / SB 94 of 2025, daylight saving time), each pair two drafts (two BDRs), and
  in two of 2023's one became law and the other didn't (AB 466 / SB 237, AB 520 / SB 511, the state financial
  administration bills). Too few to pair, and not shown to be the same text, so Nevada's bills stay one record each.

- **Voters' results (2026-12-03):** none to enter. The 2024 ballot's legislative amendments (Questions 1, 2 and 4) were
  first passed before 2023, in sessions the site doesn't show (their records would hold the result); Question 5 of
  2024 (diapers exempt from sales tax, approved) was SB 428 of 2023, a law of 2023 not marked as sent to the voters,
  so no result is shown for it. 2023's three first passages died in 2025 (above) and 2025's AJR 8 can go to the voters
  only in 2028, so the Legislature sent nothing to the November 2026 ballot (Questions 6 and 7 were initiatives' second
  votes; the Secretary of State's 2026 list and the Nevada Independent's tracker agree).
**Hearing video (2026-12-03; notes/hearing-video-survey.md):** NELIS bill pages' hearings table: each row's "View" button (Harmony), past hearings that took the bill up; an upcoming row's button as its "Livestream".

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** SB 428 of 2023 (2024 Question 5, diapers exempt from the sales tax) is marked; its result isn't entered, as the Secretary of State's canvass sits behind a bot block (an entry "scheduled" for November 2024, so it reads "Went to the voters" and data_check LOOKs at it until someone enters the certified result by hand: reported 942,828 yes, 433,583 no).

**Fiscal notes (2026-12-03).** `states/nv/fiscal.py` links each bill's Fiscal Notes tab on NELIS
(`/App/NELIS/REL/<83rd2025>/Bill/<key>/FiscalNotes`: the state agencies' and local governments' notes), "State
agencies and local governments · Fiscal notes ›", for every bill whose Overview shows a fiscal note line (2023: 1,049 of
1,049 bills; 2025: 1,119 of 1,119; 2027's prefiled: 75 of 75). Nothing new is downloaded: the headline is the line
printed on the bill itself (NRS 218D.415), read from the Overview already kept (convert.py's `page()["fiscal"]`):
"Effect on the State: No." -> "No effect on the state budget" (2023: 337; 2025: 347; 2027: 37). "Yes" (from 2027 "May
have Fiscal Impact", AB 249 of 2025) and "Contains Appropriation ..." get the link alone. Hand-check: 20 bills of 2025
with "No" (12 amended and reprinted, 2 enrolled without a reprint, 6 as introduced) against their newest printed texts
(/Session/83rd2025/Bills/AB/AB434_R2.pdf, which redirects to archive.leg.state.nv.us): 20 of 20 print "Effect on the
State: No." robots.txt (both hosts) bars only /AppCF/FiscalNote/29th2015Special and /79th2017, not these pages.
- **Votes that failed with more yeas than nays (2026-12-06).** A bill needing two-thirds ("Failed in the Senate, 12-9", AB
  386 of 2023) read as carried; states/vote_result.py marks it "F" from the record's line.
- **Special sessions (2026-12-10):** fetch.py's `special_sessions()` finds them in NELIS's session menu (one request a
  run) and reads each one's bills and votes, as a regular session's, into data/nv/2025S1/; an even year's go on the odd
  year's page. Read daily until 45 days after the last step, vetoed bills weekly until the next session's August 1. Since
  2023: the 34th (AB 1, law) and 35th (SB 1, law) in June 2023 and the 36th in November 2025 (13 laws of 16 bills, no
  vetoes, and SJR 1, an amendment that must pass again in 2027): the laws are NELIS's "became law" lists, bill for bill.
  Committee votes (minutes) aren't read for them.
