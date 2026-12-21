# South Dakota

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **South Dakota (started 2026-11-01):** `python3 states/sd/fetch.py` reads the Legislature's JSON API
  (https://sdlegislature.gov/api/, the one its own pages use; no key): each regular session's bill list and action logs,
  each bill's detail (sponsors in order, subject keywords), every vote member by member (votes/<id>.json, by
  SessionMemberId), members, committees, and the Legislature's lists of bills signed and vetoed (logs.json, to check
  totals: 2026's 240 and 2 match). `states/sd/contacts.py` runs after it. `states/sd/convert.py` reads each action's
  kind (ActionId) and who acted: "Do Pass" is a committee's report when a committee acts and the house's passage when
  the whole house does (ActionCommittee.FullBody); "Deferred to the 41st legislative day" (there are 40) and tabling kill
  a bill in committee (`heldLabel`); "Reconsidered" undoes the house's earlier vote, and a new vote follows. A floor
  "Do Pass Amended" in the second house doesn't mean it changed the bill: passed both houses needs the presiding
  officers' signatures, a concurrence or a conference report adopted in both (steps with no house are the conference
  committee's own votes, "Concurred in amendments 4-2", and don't count; HB 1140 of 2024 died in conference). Topics from the subject keywords
  (`KEYWORD_TOPICS`). The title is the act's one-line description ("Provide for ..."); laws have a "What it does" from the LRC's Title Summaries (below). Bill pages are
  addressed by the Legislature's bill id (a version's `link`). Each district elects a senator and two representatives
  (26 and 28 from subdistricts 26A/26B): seats "S:12", "H:12a"/"H:12b" (New Jersey's scheme), one district list for both
  houses. Members' phones are the House's and Senate's switchboards. One session a year from the second Tuesday of
  January (at most 40 legislative days each year, Art. III, sec. 6 as amended in 2008), plus a veto day near the end of March (`vetoDay()`); each year's last
  regular day is in `STATE.dated` (add each year's). Governor 5 days, not counting Saturdays, Sundays or holidays (Art. IV, sec. 4 as amended in 2002; until 2026-11-21 the
  profile excepted only Sundays), in session; 15 calendar days after the last regular day (counted from it, not from delivery).
- **Veto letters (2026-11-22):** each "Vetoed by the Governor" action names the day's House or Senate Journal
  (DocumentId), which prints the governor's letter; fetch.py's `veto_journals()` reads that journal once
  (Documents/<id>.html) into data/sd/<year>/journals/, and convert.py's `veto_message()` takes the letter whose first
  paragraphs name the bill and the veto ("I respectfully return to you House Bill 1132 with my VETO"), from "Dear ..." to
  "Sincerely,". All four vetoes of 2025-26 (HB 1132, HB 1169, HB 1077, HB 1138) read on 2026-11-22 (2024 had none: the
  Legislature's VetoedByGovernor list is empty too). Shows after the next download.
- **Committee agendas (2026-11-22):** `agendas()` in states/sd/fetch.py, run for this year's session after the bills: for
  each committee in committees.json other than the whole House and Senate (about 32), the API's
  `SessionCommittees/Documents/<SessionCommitteeId>?Type=3&Type=5` (what the committee page's Agendas tab reads: each
  meeting's agenda DocumentId, DocumentDate with its offset, "2026-01-28T10:00:00-06:00", and NoMeeting for a canceled
  one); for each agenda from yesterday to three weeks ahead, its text, `Documents/<id>.html`, whose bills read "HB 1115"
  (sometimes with a line break between). Written to data/sd/<year>/agendas.json; `agendas()` in convert.py keeps today's
  and later. Committee names drop "Committee on " ("House Appropriations"). Any failure keeps the last copy and never marks
  the state incomplete. Tested against the 2026 House Judiciary agendas (1/16 and 1/28: HB 1055; HB 1115, 1126, 1132,
  1107) with the date set back; the live run's timing in session is untested (agendas are posted a few days ahead). Not
  used: `Documents/Schedule` (the site's upcoming-meetings list: agendas' DocumentIds with SessionCommitteeId; in
  November only interim meetings), which could replace the 32 committee requests once its session shape is seen.
- **Contacts after the election (2026-11-22):** the API's 2026 member list (`SessionMembers/Session/71`) lost every
  member's CapitolPhone and EmailState after the November 2026 election (the 2027 session's list, 174, has them for the
  members elected), and the next download's contacts had no email or phone. Now fetch.py keeps a refreshed list's emptied
  fields from the last copy, and saves the next session's members (data/sd/members_next.json); contacts.py fills a
  missing email from states/sd/emails_2026.json (the API's emails as downloaded on 2026-11-01, all 105 members: those not
  re-elected sit until January), else the next session's list (same PersonId), and a missing phone with the member's
  house's switchboard (`SWITCHBOARD`: every member's Capitol phone was one of the two). For 2027, check that list keeps
  its emails through the session.
- **Next session (2026-11-22):** the API lists next year's session from about November (2027's, SessionId 174, with its
  members and committees; no bills on 2026-11-22); fetch.py reads it every run and saves it once it has a bill, and an
  empty list before the session convenes never holds the state back. convert.py's `sessions()` shows this year's and
  next year's session from its first bill (past years still need over 100).
- **What it does (2026-11-22):** the Legislative Research Council's Title Summaries, one memorandum per SDCL title on the
  session's laws codified in it ("HB 1054 repeals provisions creating the Digital Dakota Network, ..."). The session list
  (api/Sessions) names the document (SummaryDocumentId: 2025 285313, 2026 306526; 0 for 2023, 2024 and special
  sessions, which have none); it's read as HTML from mylrc.sdlegislature.gov/api/Documents/<id>.html (about 6 MB, mostly
  images; robots.txt there bars nothing). states/sd/summaries.py, called by fetch.py: once per document, again when the id
  changes or after 30 days; kept in <year>/title_summaries.json, written to texts_<year>.json. Label: "From the
  Legislative Research Council's summary of the law." Coverage: 194 of 2025's 211 laws, 205 of 2026's 240 (appropriations
  and other uncodified acts aren't in it); no bill that didn't become law. A law codified in several titles is summarized
  under each, with the same words or each part's own: each different one is a paragraph, near-repeats ("five percent" /
  "5 percent") once. Traps: LibreOffice splits words across tags ("transfer s", "th at"), so tags are removed without
  adding spaces; page headers ("2026 Title Summaries") and the 2025 file's title headings are paragraphs to skip. Bill
  explanations or digests of bills as introduced: none (fiscal notes exist for about 17 bills a year, as numbers).
- **Floor calendars (2026-11-22, states/floorcal.py):** `agendas()` in fetch.py no longer skips the two FullBody
  "committees" (House of Representatives, SessionCommitteeId 1266 in 2026; Senate 1288): their documents are each floor
  day's calendar, posted before the day (two more list requests a run, plus one per calendar in the window).
  `floor_bills()` keeps the bills under "SECOND READING OF HOUSE/SENATE BILLS AND JOINT RESOLUTIONS" and "SECOND READING
  AND CONSIDERATION OF CONSENT CALENDAR ITEMS" (South Dakota's passage vote is on second reading), not committee reports,
  motions, commemorations or conferences; they go in agendas.json as ["House floor", when, "floor"], a vote set for that
  day (91% of Senate and 93% of House listings had a vote that day or the next; the rest were tabled or deferred).
  Tested on nine saved calendars of Feb 23-Mar 2, 2026 (127 bills, all records' numbers but SJR 508, a joint resolution
  the converter leaves out).
- **Committee votes against the bill (2026-11-23):** "Deferred to the 41st legislative day" (28), "Tabled" (26) and "Do
  Not Pass" (29, 30) carry with their yeas, which are against the bill: they read "Approved by the ... Committee" (HB 1001
  of 2024, killed 7-2 in Senate Appropriations; 571 votes in 2024-26). Since 2026-12-06 they keep the record's tally and
  say what they did (vote[7] "H", vote[8]: "Tabled by the ...", "Deferred to the 41st day by the ...", "The ... Committee
  recommended it not pass · 7–2"; their tallies were turned round before, "Voted down · 2–7"), as does a report without
  a recommendation (35, 36: "Sent on without a recommendation by the ...", HB 1176 of 2026, once "Approved by" beside the
  failed do-pass); a smoke-out vote, "Placed on calendar pursuant to JR 6F-6" (164), names itself. One that failed decided nothing and isn't shown, nor are recalls (306, 307) and taking from the table (77). A
  "Do Pass" that failed with more yeas than nays (short of a majority of the members) and "Reconsidered" carry their result
  (vote[7]).
- **Chapters (2026-11-28):** the API's SessionLaws/<sessionId> lists each session law's chapter and bill (its BillNumber is
  sometimes just "97": keyed by BillType + BillNumberOnly). fetch.py keeps it as <year>/sessionlaws.json (live sessions
  each run, finished ones once). 2024-26: every law has one.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** both passed, they haven't agreed, and either the first house took up the second's amendments ("Failed to concur, no committee appointed", "Failed to concur, appoint Conference Committee") or the second had a "Motion to amend" before its passage; `conf` from conference appointments and reports. 5 in 2024 (2 in conference), 2 in 2025 (1), 2 in 2026 (1: HB 1209, the report adopted by one house only). Checked: HB 1323 and HB 1209 of 2026, HB 1140 of 2024.

- **Older years left at the governor's desk, settled (2026-11-30):** 2016-21's 5 style-and-form vetoes from the API's Session Laws and action logs (by hand). states/sd/light.py's settle(), kept in states/sd/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Identical House and Senate bills: few, left unpaired (measured 2026-12-02).** The API names no companion. House and
  Senate bills with the same title, the only two: 2024 9, 2025 5, 2026 7; their introduced texts (Documents/<id>.html,
  the 42 read here at a second apart) were the same word for word for 8 pairs, of which 4 are leadership's placeholder
  bills ("An Act to improve public safety in South Dakota. Section 1. This section improves public safety in this state.",
  "Address issues facing South Dakota", a $100 appropriation "to enhance the economic health of South Dakota"), each house's
  own vehicle, later amended into different bills. That leaves 4 real pairs in three years (HB 1159 / SB 158 of 2024; HB
  1067 / SB 224, HB 1151 / SB 77 and HB 1322 / SB 139 of 2026) and a few differing in a word (HB 1206 / SB 146 of 2025,
  HB 1207 / SB 176 of 2026): too few for a reader of introduced texts in fetch.py. Look again if a session has many.


## Speaking up at a hearing (2026-12-03)

The bill panel links the meeting's registration form, sdlegislature.gov/Testify/<id>, where <id> is the agenda's DocumentId (fetch.py's agendas() keeps it as the entry's `{"hid"}`; the agenda prints the same link). Registration is required to testify (LRC release, 2026-01-12), ideally 24 hours ahead; the form closes 12 hours after the start. notes/testimony-systems.md.

## Hearing audio (2026-12-03)

SDPB records every committee meeting and floor session. The committee documents lists fetch.py already reads
(`SessionCommittees/Documents/<id>?Type=3&Type=5`) give each recorded meeting's agenda or minutes an `AudioLink`
(`{"Filename": "hag16.mp3", "Url": "https://sdpb.sd.gov/sdpbpodcast/2026/hag16.mp3", "MeetingDate":
"2026-02-05T07:45:00-06:00"}`, what the committee page's Audio button plays); the House's and Senate's own lists hold each
floor day's. fetch.py's `recordings()` keeps them in <year>/audio.json ({committee's full name: [[MeetingDate, url], ...]}):
this year's from the lists agendas() reads anyway (no extra requests), a past year's once after its session (`audio()`,
about 34 requests, then "_whole"). convert.py's `videos()` links a bill to the meeting whose MeetingDate is the time of a
committee's action on it (the API dates each action at its meeting's start: 1,935 of 2,001 of 2026's committee and floor
results matched to the minute, 66 by that committee's only recording of the day, 10 unmatched) and a floor day's whole
recording only on a day the house voted on the bill. Sound only: "Audio ↗". 2025: 1,428 for 468 bills; 2026: 1,584 for
527 of 577. Not linked: upcoming meetings (SDPB's live streams are per room, not per meeting). 2024 and 2023 fill on the
first GitHub run.
- **Sponsors' party badge (2026-12-06).** A bill's detail lists its prime sponsors ("P") in both houses (HB 1052 of 2025:
  Senator Lapka, then Representative Lems), about half the time the other house's first, and the converter keyed each
  member's party by their own house (MemberType) and kept "primes" at 1: a House bill led by its Senate prime found
  no party under ("H", name), and the badge (build_data.py's sponsor_class()) was empty for 39% of the bills (2025: 192
  of 498; 2026: 228 of 577), half of them bills by members. Now the primes are listed the bill's own house first and all
  count ("primes"), and build_data.py's `party_in()` finds a member under the other house when the version's has none
  (every state). Committee bills ("Judiciary Committee", the Chair at someone's request) still have no party; "The Chair of
  the House Committee on Appropriations" is now "House Appropriations Committee", not "House Committee on Appropriations
  Committee".
- **Special sessions (2026-12-10; docs/features.md):** the API lists them beside the regular ones ("2025s", the only one
  since 2023: September 23, 2025, the prison; SB 1 killed in committee, SB 2 signed). `specials()` in fetch.py reads each
  into data/sd/2025s/ (nothing more than the session list once it's five months old); convert.py's `specials()` shows
  them with the year's. Their action logs have words and no ActionId (`BY_WORDS`).
