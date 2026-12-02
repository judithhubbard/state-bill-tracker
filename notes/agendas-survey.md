# Committee agendas: survey and readers (2026-11-22)

Upcoming committee meetings with the bills on their agendas ("On an upcoming committee agenda"), from each state's
`agendas(session)` in states/<st>/convert.py: {bill: [["House Judiciary", "2027-02-03T10:00:00"], ...]}, meetings from today
on. Before this, 32 states had none: an empty `agendas()` or none at all. All of them were surveyed. All 32 now have a reader (Georgia: the House only, from the Daily Report; added later the same day).
Each state's NOTES.md has a paragraph on its reader.

**Nothing has been tested against a live session's agendas.** It's between sessions: no state had bills on upcoming
agendas on 2026-11-22, except Massachusetts (4 bills on hearings Nov 30-Dec 15). Each reader was tested on past meetings in the same
format: live past pages, saved pages, or Internet Archive copies, which were used for development only. In those tests the
date was set back and the output's keys were matched against the records' numbers. `test/data_check.py` now checks
agendas: it fails when a bill named isn't a record's number or when an entry is malformed, and LOOKs at the count.

The states that already had readers (AK AR CA FL HI IA MT ND NE NH NJ NV OH OR TX VA WA, and New York's own) are unchanged.
Congress is handled separately.

## Table

| State | Agenda source | Format | Bills listed? | Posted how far ahead | Automated access | Result |
|---|---|---|---|---|---|---|
| AL | ALISON GraphQL, alison.legislature.state.al.us/graphql, `meetings{agendaItems{instrumentNbr}}` (the query its "Today's Schedule" page sends) | JSON (UTC times) | yes | days to weeks | no robots.txt | done (as of 2026-03-03 on the live server's past data: 344 bills, all matched) |
| AZ | www.azleg.gov/standing-committee (the session's standing committee meetings) + each agenda PDF /agendas/MMDDnnCCCCSSS.pdf | HTML + PDF (pdftotext) | yes (PDFs) | about a week (estimate) | robots.txt allows both paths; 120 s crawl delay kept (about 7 PDFs a run); apps.azleg.gov never read | done (tested on the 2026-02-17 House Education agenda: 21 bills) |
| CO | leg.colorado.gov /committees?sess=YYYYa, each committee's "Upcoming Schedule", /agenda/committee/<id> | HTML | yes | next 1-2 meetings per committee | robots bars only floor calendars, journals, downloads; 3 s apart | done (tested on archived 2026 pages; runs January to June 20 only) |
| CT | www.cga.ct.gov/basin/api/v1/calendar-events/ + each event's agenda PDF | JSON + PDF (pdftotext) | yes | feed ~1 year; PDFs when posted | robots bars /asp/cgabillstatus/, /html/ etc., not /basin/ or /<year>/ | done (tested on March 2026 agendas) |
| DE | POST legis.delaware.gov/json/CommitteeMeetings/GetUpcomingCommitteeMeetings, then /json/MeetingNotice/GetCommitteeMeetingItems?committeeMeetingId=N | JSON | yes | about a week | no robots.txt | done (tested on the past-meetings grid, May-June 2026: 16 bills, all matched; the upcoming grid's date format is assumed to match the past grid's) |
| GA | House: the House Budget & Research Office's Daily Report, www.legis.ga.gov/api/document/docs/default-source/house-budget-and-research-office-document-library/2026-daily-report/ld<NN>_<dow>_<mon>_<dd>_<yyyy>.pdf (public, no token), and the agenda PDFs it links (/api/document/agendas/...). Senate: none | PDF (pdftohtml -xml for the links, pdftotext) | yes (2026: 284 of 321 meetings linked an agenda) | the next day only, posted the afternoon before | no robots.txt; the schedule API (/api/meetings) is gated and never used; file names tried (no listing), at most 8 a run; legis.ga.gov timed out from a GitHub runner on 2026-11-22 | done for the House (2026-03-04 report as of March 5: 16 meetings, 47 bills, all matched; all 40 reports of 2026 found with 51 requests); unverified from GitHub's runners |
| ID | legislature.idaho.gov/sessioninfo/agenda/hagenda/ and sagenda/ (fallback: each standing committee's page) | PDF (pdftotext) | yes | days | robots bars only /committee-calendar/action~* | done (tested on 4 live March 2026 PDFs: 16 bills, all matched) |
| IL | `<committeehearing>` lines in each bill's status XML, ftp.ilga.gov (already downloaded) | XML | per bill | as posted; nightly sync | the file repository is allowed; www.ilga.gov blocks bots (not touched) | done (Senate wording untested) |
| IN | api.iga.in.gov /<year>/meetings?minDate=&maxDate=, /<year>/meetings/<id> | JSON API (key in hand) | yes | from early December for the next session | API, 0.6 s apart | done (date set to 2026-02-02: 189 bills, all matched) |
| KS | kslegislature.gov/api/v1/hearings/?biennium=b2025_26&from=..&to=.. (built from the journals' "Hearing:" lines) | JSON | yes | 1-9 days (mostly 5-7) | no robots.txt; 30 requests/min without a key | done (date set to 2026-02-10: 233 of 234 bills matched; hearings only, meetings that only vote aren't listed) |
| KY | apps.legislature.ky.gov/LegislativeCalendar/ (agendas inline) + apps.legislature.ky.gov/CommitteeDocuments/<id>/ agenda PDFs | HTML + PDF (pdftotext) | yes ("26RS HB 414") | rest of the week; PDFs when uploaded | no robots.txt; 1 request/s | done (archived 2026-02-17 calendar plus live past PDFs: 43 bills) |
| LA | legis.la.gov/legis/ByCmte.aspx + Agenda.aspx?m=<id> | HTML | yes | ~1-3 weeks | no robots.txt; 1 request/s | done (saved April-May 2026 agendas: 23 bills, all matched) |
| MA | malegislature.gov/api/Hearings + /api/Hearings/<id> | JSON (HearingAgendas with BillNumber) | yes | weeks | robots allows all | done (2025 hearings: 111 bills, all matched; a live run found 4 upcoming bills) |
| MD | mgaleg.maryland.gov/mgawebsite/Meetings/Day/<from><to>?...&ys=<year>rs (one page for three weeks) | HTML | yes (hearings and voting sessions) | weeks | no robots.txt | done (2026-02-16 to 02-20: 423 bills, all matched; struck-through bills dropped) |
| ME | each bill's LegiScan `calendar` (already downloaded); committee from the bill's referral | JSON | per bill | as LegiScan has them | legislature.maine.gov: only bill pages are read (robots bars search pages) | done (2026's saved calendars: 128 bills, all matched) |
| MI | www.legislature.mi.gov/Committees/Meetings + /Committees/Meeting?meetingID=N | HTML (canceled meetings struck through) | yes | ~1-3 weeks | no robots.txt; the Legislature's 1 request/s kept | done (archived Feb 2025 list, past meeting pages; joint resolutions left out) |
| MN | House www.house.mn.gov/Schedules/All; Senate www.mnsenate.gov/api/schedule/range/<from>/<to> | HTML / JSON | yes | a few days | house.mn.gov bars only /Fiscal2/; mnsenate.gov has no robots.txt | done (March 2026 pages: 233 bills, all matched) |
| MO | Senate www.senate.mo.gov/hearingsschedule/hrings.htm; House: the `<Hearings>` blocks in the House XML exports already downloaded | HTML; XML | yes | about a week | Senate robots bars only /Trade/, /DistrictWebApps/; house.mo.gov itself not read | done (archived Feb and Apr 2026 Senate pages: 450 and 204 bills, all matched) |
| MS | Senate: legislature.ms.gov/calendars-and-schedules/senate-committee-agenda/, which links one PDF the Senate rewrites; House: billstatus.ls.state.ms.us/htms/h_sched.htm (times and rooms only) | PDF (pdftotext) | Senate yes; House no | 1-2 days | no robots.txt | Senate done (two archived 2025 copies: 73 bills); **House: no agendas with bills published**, so its meetings are shown as "the committee meets" on every bill in that committee (h_sched.htm, HTML, every run; tested on 2025 archived copies) |
| NC | www.ncleg.gov/LegislativeCalendar/<m>/<yyyy> | HTML (chamber, committee, CANCELLED/UPDATED, bill links) | yes | weeks | robots bars only /WHPTest/, /Ethics/; Crawl-delay 2 kept | done (June 2025: 135 of 141 matched; the rest are confirmation resolutions the converter doesn't keep) |
| NM | www.nmlegis.gov/Calendar/Session (fallback: /Calendar/Session_Archive?Year=YYYY): committee agenda PDFs and daily schedules | PDF (pdftotext) | yes | 1-3 days | robots bars only /*.axd | done (as of 2026-02-04: 88 bills, all matched; tested by the archive path) |
| OK | each bill's LegiScan `calendar` (already downloaded) | JSON | per bill | as LegiScan has them | (the LegiScan route, states/LEGISCAN.md) | done (2026's saved calendars: 886 bills, all matched; only the latest "REVISED" agenda is kept) |
| PA | www.palegis.us/house/rss/committee/schedule and /senate/rss/committee/schedule | RSS (parss: MeetingDate, Time, Committee, Bills) | yes | ~1-3 weeks | robots limits only an accessibility scanner | done (archived March 2026 House feed: 27 bills, all matched; Senate feed untested) |
| RI | each bill's LegiScan `calendar` (already downloaded) | JSON | per bill | as LegiScan has them | (LegiScan; rilegislature.gov's robots.txt bars its committee PDFs) | done (2026's saved calendars: 2,144 bills, all matched); hearings the history says were postponed ("Meeting postponed (04/22/2025)") are dropped (the histories' "Scheduled for hearing" lines add none) |
| SC | www.scstatehouse.gov/meetings?chamber=H\|S&selecteddate=<Monday> + each meeting's agenda PDF | HTML + PDF | yes | about a week | robots bars only images, /dashboard/, /sys/ | done (live Feb 2026 weeks: 59 bills, all matched) |
| SD | sdlegislature.gov/api/SessionCommittees/Documents/<id>?Type=3&Type=5, then /api/Documents/<docId>.html | JSON + HTML | yes | a few days | robots bars only /pdfviewer, logos | done (2026 House Judiciary agendas) |
| TN | each bill's LegiScan `calendar` (already downloaded), and the bill histories' placements ("Placed on s/c cal Cities & Counties Subcommittee for 3/18/2026", also downloaded) | JSON | per bill | calendar: as LegiScan has them; histories: mostly 5-7 days, about a fifth the day before or the same day | capitol.tn.gov: robots.txt "Disallow: /" for all but named search engines | done (2026's saved calendars: 976 bills, all matched); **LegiScan has no House hearings after January 2026**, so the House's come from the histories (as of 2026-03-10: 901 entries added, 894 acted on that day or the next), without times; the histories also drop calendar entries taken off notice or naming the wrong committee (states/tn/NOTES.md) |
| UT | each bill's `agendaList` in the glen.le.utah.gov API record (already downloaded) + `agencal/<mtgID>` for meetings in `legcal` | JSON | yes | ~1 week | API with key; le.utah.gov Crawl-delay 10 | done (date set to 2026-01-26: 820 bills; the agencal half is untested because the local token answered "Invalid request") |
| VT | each bill's LegiScan `calendar` (already downloaded) | JSON | per bill | as LegiScan has them | (LegiScan; legislature.vermont.gov Crawl-delay 30) | done (2026's saved calendars: 203 bills, all matched) |
| WI | committeeschedule.legis.wisconsin.gov/?StartDate=<today>&... | events in the page's script (~2 MB, the whole session) | yes | the whole session's posted meetings | no robots.txt on that host | done (Feb 2026: 283 bills, all matched) |
| WV | www.wvlegislature.gov/committees/House/house_com_agendas.cfm?Chart=<code>&input=<day>, Senate the same | HTML | yes | days | /committees/ allowed (fetch.py's robots check of 2026-11-09) | written, **not run live**: the site timed out from this computer all day on 2026-11-22; tested only on archived pages (runs January-April) |
| WY | api.wyoleg.gov/v2/Calendar/Events/<YYYYMMDD> | JSON (`sessionMeetingBills`) | yes | ~5 weeks around the day | no robots.txt | done (saved 2026-02-12 calendar: 184 of 190 matched; the rest are joint resolutions the converter doesn't keep) |

## Download changes

- pdftotext is now installed in the download jobs for AZ, CT, KY, MS and SC; the others that read PDFs already had it.
  The install comes before the fetch with `;`, so a failed install doesn't stop the download.
- Arizona's time limit went from 100 to 110 minutes, for up to 14 minutes of agenda PDFs at its 120-second crawl delay.
- No new cache paths: every file sits in the state's existing data folder.

## January test plan

For every state, after the first in-session runs:
- Check the fetch log's "agendas: N bills on M meetings" line.
- Open data/<st>/<session>/agendas.json (MD: data/md/agendas_<year>.json). It should be non-empty once committees meet, with keys like "HB12" (not "HB0012") and names starting House/Senate/Joint.
- Run `python3 test/data_check.py <st>`. Its agendas line should show a count, and no FAIL for stray numbers.
- Compare two or three bills with the committee's own page, and check that the "On an upcoming committee agenda" filter shows them.
- Check that times aren't all T00:00:00, except RI's and Maine's "after session" meetings.

By state:
- **AL**: compare with alison.legislature.state.al.us/todays-schedule. Watch for new wording of cancellations.
- **AZ**: www.azleg.gov/standing-committee should list 2027 meetings by default. The log's "R PDFs read now, L left" count: if L keeps growing, raise `AGENDA_LIMIT` or the job's minutes. Check the Senate's agenda layout.
- **CO**: from about January 14, compare leg.colorado.gov/committees/2027A/house/Judiciary's "Upcoming Schedule" with the file. Watch for "no committee list" (2027A not set up yet) and for 429s. Check how a canceled agenda is worded.
- **CT**: check pdftotext ran ("0 agendas unreadable"), and compare one committee's agenda PDF. Watch for revised PDFs.
- **DE**: compare with legis.delaware.gov/CommitteeMeetings. A "meeting times not understood" warning means the upcoming grid writes dates differently from the past grid.
- **GA**: tested on 2026's reports and agendas (states/ga/NOTES.md). The Senate needs the web staff's permission or a feed.
- **ID**: check whether /sessioninfo/agenda/hagenda/ links "...-Agenda.pdf" files. If it doesn't, the log shows about 25 committee-page requests (the fallback).
- **IL**: once a Senate committee posts hearings, check for "Senate ..." entries with the right times.
- **IN**: data/in/2027/agendas.json should appear in December, and shows on the site from January. Check a canceled meeting in the window.
- **KS**: kslegislature.gov/api/v1/hearings/?biennium=b2027_28&upcoming=true. Check that /api/v1/biennia/ names b2027_28 active.
- **KY**: apps.legislature.ky.gov/LegislativeCalendar/. Bills should be "27RS". During session the calendar may show only today, so later days depend on materials PDFs.
- **LA** (session opens April 2027): legis.la.gov/legis/ByCmte.aspx. Check that Senate Agenda.aspx pages are laid out like the House's. "bills of another session left out" should be about 0.
- **LegiScan states (ME OK RI TN VT)**: check that hearings appear in data/<st>/legiscan/<id>/bill/*.json `calendar` before their day: freshness depends on the getBill allowance, and on whether a new hearing changes the bill's change_hash (not yet seen). **TN**: are there any House entries in the calendar? Do House "Placed on s/c cal ... for" lines reach the site before the meeting (the log's agenda count, and a bill or two against the committee's notice)? **OK**: are House and Senate both there? **ME**: work sessions as well as public hearings?
- **MA** (195th General Court): data/ma/hearings.json fills with GeneralCourtNumber 195; data/ma/2027/agendas.json appears once the 2027 folder exists.
- **MD**: compare mgaleg.maryland.gov/mgawebsite/Meetings/Week. Check that ys=2027rs works.
- **MI**: compare www.legislature.mi.gov/Committees/Meetings and a few meeting pages. Bill ranges ("HBs 4001-4003") read only the first number.
- **MN**: compare www.house.mn.gov/Schedules/All and www.mnsenate.gov/schedule/senate/upcoming-all. Check the House page's size in session, and that canceled meetings drop out.
- **MS**: the riskiest reader. The Archive's 2026 copies of the Senate PDF held only a heading. Check that the PDF lists "S. B. No." bills under committee headings, and that the file isn't always empty while meetings are posted. House: the log's "house schedule: N House committee meetings" should be over 0 once committees meet; open a House bill in committee and check it says "The House ... Committee meets ...; this bill could come up" and is under "Committee meets soon", not "On an upcoming committee agenda".
- **NC**: compare www.ncleg.gov/LegislativeCalendar/1/2027 with the file. Check how the "UPDATED" and "Joint ..." names read.
- **NM**: check whether /Calendar/Session links /Agendas/Standing/*.pdf during session. The tested path is the archive fallback.
- **PA**: check that `<parss:Bills>` is filled on both feeds, and how a canceled meeting appears.
- **SC**: compare /meetings?chamber=S, and check for "House House ..." names and the number of PDFs the first run reads.
- **SD**: compare a committee's Agendas tab on sdlegislature.gov.
- **UT**: check that the GitHub secret token answers `agencal` (the local token got "Invalid request" for every route on 2026-11-22, billlist included: check Utah's normal download too).
- **WI**: the log's "(N meetings listed)" count should be over 0, with 2027 meetings.
- **WV** (most important): confirm the site answers from GitHub's runners. Open house_com_agendas.cfm?Chart=jud&input=<today> and check that bills come through. If 0 bills come back while meetings exist, look at the `AGENDA_*` regexes.
- **WY**: compare with wyoleg.gov/Calendar. Watch how canceled meetings appear.

## Known gaps

- Georgia: the gated schedule API is still not used. Rechecked 2026-11-22 from a GitHub runner: house.ga.gov, senate.ga.gov and www.legis.ga.gov all time out there, so the Daily Report reader (which reads www.legis.ga.gov's public documents) is unverified on the runners; if they can't reach it, ask the owner rather than route around it (states/ga/NOTES.md).
- Mississippi House: it publishes no bills with its meeting times; the page says only that a bill's committee meets (kind "meets", states/ms/NOTES.md).
- Tennessee House: missing from LegiScan's calendar since February 2026, and the official site bars robots; filled in from the bill histories' placement lines (2026-11-22), which give the day but not the time.
- History lines as a source (looked into 2026-11-22 in every LegiScan state, Georgia and Mississippi): only Tennessee's histories name upcoming committee meetings that the calendar lacks. Rhode Island's "Scheduled for hearing and/or consideration (date)" lines are all in the calendar already. Oklahoma's and Vermont's name floor calendars only, Maine's only past work sessions. Georgia's status history is coded steps ("House Second Readers", "Senate Committee Favorably Reported"), with no meeting dates. Mississippi's history (both houses) has no meeting dates either: referrals, "Title Suff Do Pass", "Died In Committee". No reader was added for Georgia or the Mississippi House.
- Open States (2026-11-22, research only, the owner's decision): its /events had 6 Georgia and 11 Tennessee meetings, all November-December 2026 interim ones with no bills, read from the same gated (GA) or robots-barred (TN, wapp.capitol.tn.gov) pages. The API returns only recent and upcoming events and no creation time, so lead time and bill match rates can only be measured by polling it during the 2027 sessions.
- Kansas: hearings only.
- Michigan and Kentucky: joint resolutions are left out. Michigan's are lettered ("HJRA"), and build_data.py drops a final capital when looking up agendas, so all of them would hit the same key; that needs a build_data.py change.
- Massachusetts: a past hearing later moved to a future date would be missed.
- Missouri: the Senate page gives dates with no year, and the reader takes the year nearest today.

## Floor calendars (2026-11-22)

Which bills are set for a floor vote soon, shown like committee agendas. A floor calendar's day is an agenda entry of kind
"floor" with the house as its committee, from the same `agendas(session)`: `["Senate floor", "2027-03-02T10:00:00", "floor"]`
for a vote set for that day, with a fourth item `"listed"` where the calendar lists bills that can come up that day but
often wait there for days (states/floorcal.py: `since()`, `entry()`, `add()`). Readers keep only days from today on
(`FLOOR_TODAY=YYYY-MM-DD` sets today back, for testing on past calendars).

On the page (tracker.html): the bill row's tag "Senate floor vote Thu, Oct 22" (or "On the Senate calendar Tue, Aug 25",
outlined, for "listed"); the panel's line "Scheduled for a Senate floor vote Thu, Oct 22, 2:00 PM. Every member votes, so
contact your own legislators before then."; the card makes your own legislators in that house the ones who decide
(`book.reps(..., star)`), and drops the leader's "bring it to a floor vote" ask when the vote is set (kept for "listed");
"On an upcoming floor calendar" under "Awaiting a floor vote", with its filter (`#v&agenda=floor`); the watchlist's
"Floor vote Oct 22" deadline (lists_pages/watchrows.js; "On the Senate calendar Oct 22" for "listed") in Due soon; the
watched bill's "Coming up:" tag. Committee agendas behave as before (`nextAgenda()` leaves floor days out; a row shows
the soonest of the two, or the one the list is filtered by). The status rows (/your-bills/) carry a floor day's kind and
note. `test/data_check.py` checks the entries' shape and house names, that their bills are records, and LOOKs at the
count and at bills on a floor calendar that are still in committee.

| State | Source | Sure or listed | Tested |
|---|---|---|---|
| NJ | BAGENDA.TXT "Session" rows (the voting sessions' board lists), already downloaded | sure | 2026: 13 sessions, 492 bills |
| CA | DAILY_FILE table (third reading, concurrence, unfinished business, consent second day), already downloaded | listed | FLOOR_TODAY=2026-08-17: 1,041 bills |
| AR | FloorCalendars.txt, already downloaded; drafting ids through LegislativeMeasures.txt; third reading and concurrence sections only | listed | 2025: 1,176 bills; 2026: 175 |
| OR | OData FloorSessionAgendaItems (one new table in fetch.py): third reading sure, "Possible Consideration of ... Amendments" listed | both | 2026R1: 323 entries, all with a floor action that day or the next |
| WI | the bills' own history lines, "Placed on calendar 2-11-2026" | listed (94% Senate, 76% Assembly voted that day or next) | 2026: 357 bills on 12 days |
| SD | the House's and Senate's own (FullBody) committee documents, the day's calendar (fetch.py: 2 more list requests a run plus one per calendar); "SECOND READING" sections (the passage vote) | sure (91-93%) | 9 calendars of Feb 23-Mar 2, 2026: 127 bills |
| MO | House only: the HOUSE CALENDAR at the end of each House Journal already downloaded; third reading, Senate amendments, conference reports | listed (55%) | 2 journals of 2026: 22 bills |
| OH | SOLAR API calendar indexes (2 requests a run) and each new House/Senate calendar PDF (pdftotext); Senate Rules calendar left out | listed (32% House, 58% Senate) | from 2026-05-15: 12 calendars, 162 bills |
| KS | /api/v1/daily-calendars/ and each new calendar PDF: consent, final action, concurrence, unfinished business, general orders above the line | listed (83-87%) | Mar 2-Apr 10, 2026: 44 calendars, 205 bills |
| NE | /calendar/agenda.php?day=...&print=csv, today and the next 3 days in session (3 s crawl delay): General File, Select File, Final Reading as "Legislature floor" | listed (73%) | Mar 23-Apr 9, 2026: 114 bills |
| WA | Workroom Reports folders "House Floor Calendar" and "Senate Flash Calendar" (2 listing requests a run, new PDFs only) | listed (41-43%) | Feb 24-Mar 12, 2026: 23 PDFs, 324 bills |
| WV | the Clerks' Bulletin Board: the House's Special Calendar and daily House Calendar, the Senate's calendar (3 index pages a run plus each calendar dated today on; states/wv/calendars.py) | Special and Senate third reading sure (90% voted that day); House Calendar third reading and other sections listed | archived 2024-25 calendars: 225, 1,232 set votes; 2026's format on 3 archived copies; **not run live** (the site timed out 2026-11-22) |
| VA | none allowed: the daily floor calendars are only in the new LIS (an app calling the LIS API, whose key's terms say personal and non-commercial use; its PDFs are lis.blob.core.windows.net/files/<number>.PDF, found only through the API); the Senate Clerk's public calendar (apps.senate.virginia.gov/calendar/cal.php, read in 2023-25) now asks for a Senate login; house.vga.virginia.gov has meetings and minutes, no calendars; the LIS CSV files have no calendar (the legacy list's "Agenda.csv" was never made) | - | - |
| UT | not read: its reading calendars are standing lists with no day | - | - |
| NY | Senate only: the Open Legislation API's calendars (fetch_agendas.py's `senate_floor()`: one request for the year's list plus one per calendar to come), each active list (released the evening before); the third-reading section left out. No NOTES.md: this row is New York's note. The Assembly's: the "NY Asm" row | sure (99% voted that day) | June 1-4, 2026: 360 bills |
| FL | the bills' own history lines, Senate "Placed on Special Order Calendar, 04/09/25" (and Local Calendar), House "Bill added to Special Order Calendar (4/29/2025)", already downloaded (convert.py's `floor_lines()`, floorcal.py's `named()`: the latest day per house unless a later line takes the bill off) | sure (2025-26: House 88-90%, Senate 85-90% read or voted that day) | FLOOR_TODAY=2026-02-24: 109 bills |
| NY Asm | the Rules Committee's agendas fetch_agendas.py's `assembly()` already reads (nyassembly.gov): each bill on one is on the Assembly's third reading calendar that day | listed (a Rules report, then passage or substitution: 2025 74% that day, 83% within 2 days; 2023 68%, 84%) | stubbed page only; check January 2027 |
| GA | House only: the Daily Report's "Next on the Floor" (the next legislative day's Rules Calendar), read by daily.py's `next_floor()` from the reports it already fetches | sure (not measured: no report saved here) | a made-up text only; check in January 2027 |
| NC | the bills' own history lines, "Placed On Cal For 04/02/2025" (House; the Senate rarely), already downloaded (convert.py's `floor_lines()`) | sure (2025-26: House 78%, Senate 90% that day; 2023-24: 81%, 79%) | FLOOR_TODAY=2025-04-01: 21 bills |
| IN | the API's daily calendars (fetch.py's `calendars()`: one list request a run plus each new edition), 2nd/3rd reading, concurrences, CCRs, vetoes | sure (3rd reading etc.: House 91%, Senate 83% that day, 97% by the next); 2nd reading listed (76-88%) | 25 calendars of 2026, 139 bills from Feb 24 |
| TN | the LegiScan histories' "Placed on Senate Regular/Consent/Message/Local Calendar for 4/23/2026", "H. Placed on Regular/Consent/Message Calendar for ...", "Senate Reset on calendar for ..." (convert.py's `floor_read()`, legiscan_convert's `floor_lines()`) | sure, but the House regular calendar and Senate resets listed (2025-26: 84% that day, 92% within 2 days; consent 92-97%) | FLOOR_TODAY=2026-03-30: 153 bills |
| MN | House only: the revisor's "House rule 1.21, placed on Calendar for the Day" lines, the day in ACTION_DESCRIPTION, already downloaded (convert.py's `floor_lines()`) | sure (third reading or passage that day: 84% 2025-26, 86% 2023-24) | FLOOR_TODAY=2025-03-12: 22 bills |
| LA | House only: the histories' "Scheduled for floor debate on 03/26/2026." and "Scheduled for concurrence on ...", already downloaded (convert.py's `floor_lines()`) | sure (a vote that day: floor debate 78%, concurrence 93-98%, 2025-26) | FLOOR_TODAY=2026-03-25: 35 bills |
| KY | the bill pages' "posted for passage in the Regular/Consent Orders of the Day for Thursday, March 26 2026", already downloaded (convert.py's `floor_lines()`) | Senate sure (a vote that day 91-100%, 2024-26), House listed (48-54% that day, 72-77% within 2 days) | FLOOR_TODAY=2026-03-26: 12 bills |
| RI | the LegiScan histories' "Placed on House Calendar (03/17/2026)", "Placed on the Senate Consent Calendar (...)" (convert.py's `floor_read()`) | sure (2025: 94.5% that day, 2026: 100%) | FLOOR_TODAY=2026-06-10: 197 bills |
| HI | the Open States histories' floor notices, House "Forty-eight (48) hours notice Tuesday, 04-08-25.", Senate "48 Hrs. Notice 04-08-25." / "One Day Notice ..." (convert.py's `floor_lines()`); third and final readings only | sure (a reading or passage that day: House 91-94%, Senate 96-98%, 2023-26) | FLOOR_TODAY=2026-03-03: 11 bills |
| NH | Senate only: the Docket's Senate committee report lines, "Committee Report: Ought to Pass, 04/17/2025; Vote 5-0; CC; SC 17", dated the floor day and entered about a week ahead (convert.py's `floor_lines()`) | sure (another Senate step that day: 98% 2025 and 2026, 85% 2024, 96% 2023) | FLOOR_TODAY=2026-03-19: 54 bills |
| AK | BASIS action lines "ADVANCED TO THIRD READING 4/20 CALENDAR" (sure), "HELD TO 4/22 CALENDAR" / "NOT TAKEN UP ... - ON 4/22 CALENDAR" (listed), already downloaded (convert.py's `floor_lines()`) | advanced sure (a vote that day: 82-92%, 2023-26); held listed (42-75%) | FLOOR_TODAY=2026-05-15: 10 bills |
| CO | /agenda/floor/<YYYYMMDD><1|2> (the owner's decision 2026-12-02; /house/calendar and /senate/calendar stay unread), today and the next two weekdays, each once a day, 3 s apart (fetch.py's `floor_calendars()`, read with the committee agendas' `parse_agenda()`) | listed (not measured: past calendars aren't served) | a made-up page only; check January 2027 |
| TX | TLO's House and Senate calendars, /tlodocs/<code>/calendars/html/H1YYYYMMDD.htm, found through the upcoming-calendar RSS feeds (the owner's decision 2026-12-02; states/tx/calendars.py) | listed (3 House calendars of May 2025: 30% read or voted that day, 54% within 2 days) | FLOOR_TODAY=2025-05-09 on those 3: 128 bills; the feeds' links and the Senate's format unverified |
| MD | each house's floor agenda (/mgawebsite/FloorActions/Agenda/senate-56-?ys=2026RS), found through /FloorActions/Agenda/agendas and the next number after each house's index (fetch.py's `floor_agendas()`, convert.py's `floor_days()`) | sure for committee reports (second reading), special orders, third reading calendars (House 95%, Senate 92% that day; 96% within 2 days); laid over and concurrence listed | 6 agendas of Feb-Apr 2026: 339 bills; the agendas page's links in session unverified |
| PA | House only: the House Calendar and Uncontested Calendar fetch.py's `calendars()` already reads, kept by section (`calendar_floor()`, floor.json); the Tabled Bill Calendar left out | listed (not measured: no archive of past calendars, and palegis.us refused most connections from here) | the November 19, 2026 calendar: 6 bills |
| MT | the current system's "(H) Scheduled for 2nd/3rd Reading" statuses, whose time is the floor session's, already downloaded (convert.py's `agendas()`) | sure (2025: another step that day 99.9%; 84% entered a day or more ahead, by status id) | FLOOR_TODAY=2025-03-20: 40 bills |
| VT | House only: the history lines "Action Calendar: Third Reading" (that day) and "Action Calendar: Action postponed until March 12, 2026" (that day), already downloaded (convert.py's `floor_read()`) | Action Calendar listed (93% acted that day, 2023-26); postponed-until sure (95-100%) | FLOOR_TODAY=2026-03-10: 2 bills (most lines are dated their own day) |
| GA Senate | the Senate's Rules Calendar PDF for the next legislative day the Daily Report names and today's (/api/document/docs/default-source/senate-calendars/20252026/rules-calendar-2025-ld27.pdf; daily.py's `senate_calendars()`, through the relay) | sure (the survey: 18 of 18 voted that day, LD27 of 2025) | a made-up daily.json only; the 2027 file name and layout unverified |
| IA | each house's Daily Debate Calendar PDF, from the lists on /legislation/eligibleDebate/ (fetch.py's `debate_calendars()`: two lists a run in session, each new calendar once) | Senate sure (90% that day, 3 calendars of 2026); House listed (29% that day, 62% within 2 days) | 6 calendars of 2026: 60 bills |
| NC Senate | the Senate's current calendar PDF (calendars.ncleg.gov/CurrentCalendarDoc/S, one request a run in session; fetch.py's `senate_calendar()`), the bills of its order of business | sure (not measured: no past calendars listed; the Senate's own dated lines 90%) | a made-up calendar only; check January 2027 |
| NV | the Daily File at the end of each house's Daily History PDF (fetch.py's `daily_files()`: the newest of the last four days, two spellings, in session) | Senate General File sure (80% that day); Assembly General File listed (61%, 91% within 2 days); second reading, resolutions, concurrence listed | 3 Daily Files of 2025: 248 entries; the in-session path unverified |
| OK | Senate only: the floor agenda on accessible.oksenate.gov/floor-agenda (states/ok/floor.py, at most every 2 hours, February to May); www.oksenate.gov's script challenge not worked around | sure (May 14, 2026: 42 of 47 had a Senate step that day; the rest not records) | that agenda: 47 measures |
| MO Senate | the SENATE CALENDAR at the end of each Senate Journal already downloaded (convert.py's `senate_calendar()`): the formal calendar's third reading of Senate bills and Senate bills with House amendments | listed (2026: 38% and 45% that day, 57% and 63% by the next; House bills on third reading 7%, left out) | FLOOR_TODAY=2026-04-01 |
| AL | House only: the proposed Special Order Calendar, alaleg.gov/files/pdf/house/ALHouse_SOC.pdf (fetch.py's `special_order()`, one request a run, January to May) | sure (April 9, 2026: 14 of 15 that day) | that calendar: 15 bills |
| LA Senate | the Senate's Order of the Day PDF by day (legis.la.gov/legisdocs/26RS/sorders/order%20MMDD.pdf; fetch.py's `senate_orders()`, today and the next three days, March to June) | listed: 3rd reading and final passage (2026: 28% that day, 50% by the next); Subject to Call and concurrences left out | 2 Orders of 2026: 216 bills with the House's lines |
| SC | House only: the daily House Calendar page (/sess126_2025-2026/hcal26/YYYYMMDD; fetch.py's `house_calendars()`, today and the next two weekdays, in session) | listed (2 calendars of 2026: 15 of 30 that day); debate adjourned to a later day left out | those 2: 28 bills |
| NM | each house's daily floor calendar PDF (/Agendas/Floor/hFloor021226.pdf, sFloor...), linked from the Session Calendar page `agendas()` already reads (fetch.py's `floor_calendars()`) | Senate sure (9 of 12 that day, 12 of 12 by the next); House listed (16 of 35, 63% by the next) | 4 calendars of 2026: 46 bills |
| MN Senate | the Senate's Calendar and General Orders pages (www.mnsenate.gov/orders/calendar.html, go.html; fetch.py's `senate_orders()`, at most every 2 hours, January to May) | listed (not measured: empty out of session; generic parser) | a made-up file only; check January 2027 |
| PA Senate | the Senate's current calendar from /senate/session/calendars, read by the same `calendars()` | listed: third consideration, final passage, concurrence (the survey: 6 of 19 that day); second consideration left out | the November 17, 2026 calendar: 17 bills |
| NH House | the Docket's House report lines' "HC 14", whose session day is read from that House Calendar's PDF (states/nh/calendars.py: the Calendars & Journals page at most every 6 hours, each new calendar once, 11 s apart) | sure (2025's No14: 112 of 112 that day; the survey: 92% 2025, 85% 2026) | a made-up 2026 mapping: 399 bills |
| ND | each house's "Today's Calendar" report PDF from the calendar-reports list (fetch.py's `calendar_reports()`, odd years, January to May) | listed: amendments (all that day), second reading (55% that day, 97% by the next session day), consent (the next session day) | 3 reports of 2025: 156 bills |
| US Senate | the Calendar of Business cover's unanimous-consent orders naming a day for a vote (govinfo CCAL-<congress>scal-<day>-pt0.htm; fetch.py's `senate_orders()`, at most every 3 hours) | sure (not measured: the one cover read had no dated vote) | a made-up order only |
| DE | the Agenda Report for each day (/Agenda/ReportDetail?date=YYYYMMDD; fetch.py's `floor_agendas()`, today and the next two weekdays, January to June) | consent agendas sure (13 of 13 that day, 2026); other agendas listed | 3 reports of 2026: 13 bills |
| ID | House only: the Third Reading Calendar, one fixed PDF (hcal3PrinterFriendly.pdf; fetch.py's `third_reading()`, one request a run, January to April) | listed (the survey: about 7 of 23 that day; April 2, 2026: 2 of 2) | that calendar: 2 bills |
| US | the House's weekly floor schedule XML (docs.house.gov/floor/Download.aspx?file=/billsthisweek/<Monday>/<Monday>.xml, this week and next: 2 requests a run; never the RSS index) into data/us/floor.json; bills only by week, so each weekday still to come of its week | listed (30% of bill-days) | weeks of May 11, May 18, June 1, 2026: 64 bills |

A floor day in a house that passed the bill in the six days before it is dropped by build_data.py's `agenda_of()` (a
calendar printed before the vote, or Congress's week-long listing), and the page shows floor days only for bills at
"passed one house" or earlier. test/data_check.py now also checks New York's agendas file.

## Likely floor votes (2026-11-22)

Where no floor calendar is read, a bill's own history can still say when its vote is likely: in Virginia and West
Virginia a bill is read three times on separate days, and the passage vote follows the second reading on the next day
the house meets. An entry `["House floor", "2026-02-10T00:00:00", "floor", "likely"]` (states/floorcal.py's `likely()`,
or `likely_from_records()` on the records' own wording) is the next weekday after the bill's last second reading, or
after a line putting the vote off a day ("Passed by for the day", "Laid over"), while nothing but the steps between
(amendments, engrossment) follows it; a third reading or any other step drops it. The page: the tag "Likely floor vote
Tue, Feb 10" (outlined, with a tip saying it's a guess from the history), the card's "vote yes at its expected floor vote
Tue, Feb 10", the watchlist's "Likely floor vote Feb 10" (Due soon), "Coming up: likely floor vote ...", and in a state
whose floor days are all likely ones the pipeline's "Likely floor vote soon" lines. `FLOOR_TODAY` also leaves out history
lines from that day on (`replay()`), so a past day can be replayed. test/data_check.py fails on a likely vote on a weekend
or (outside a replay) for a bill past the floor, and LOOKs at the count.

Measured by replaying each session evening by evening (each evening's predictions, scored by the history's next lines;
the denominators are predictions, so a bill put off twice counts twice). "Generic" is a first pass on the records with
any house's passage dates (scratch scripts, not kept); "replay" is the predictor itself.

| State | Reading before the vote | Next weekday (the vote that day) | Put off that day | Later | Done? |
|---|---|---|---|---|---|
| VA | "Read second time (and engrossed)", Senate "Constitutional reading dispensed (on 2nd reading)" | 2024-26 from HISTORY.CSV: 92.2% of 6,234 (session days after the second reading, to the third: 1 day 91.6%, 2 days 7.3%, 3 days 0.8%, 4+ 0.3%); same on the records: 90.2% of 6,260 | 6.5% (8.4%) | 0.8% (0.9%) | implemented (convert.py `likely_votes()`) |
| WV | "Read the second time" | 89.2% of 2,436 (2024-26) | 2.7% "Laid over" | 4.7% (2.3% earlier: Saturday sessions) | implemented (`likely_votes()`) |
| WY | "H 2nd Reading:Passed" (the raw billActions) | replay: 2024 99% of 289, 2025 94% of 470, 2026 97% of 232 (House 94%, Senate 99%) | - | the rest | implemented 2026-12-02 (convert.py `second_readings()`) |
| DC | "First Reading" (a legislative meeting) | the next meeting 13+ days later from the yearly schedule (profile.py LEGISLATIVE_MEETINGS): 2026 64% of 108, 79% of those with a final reading; first-Tuesday rule alone 47% (2023-24) | - | the rest | implemented 2026-12-02 (convert.py `first_readings()`); add each year's schedule |
| FL | "Placed on 3rd reading" | 91.6% of 332, nearly all 2024 (the wording is rare from 2025) | 4.2% | 0.3% | not done: too few; FL histories carry dated Special Order Calendars ("Placed on Special Order Calendar, 3/5/2025"), a real calendar to read instead |
| SC | "Read a second time in the House (its main vote)" | 80.4% of 726 (2025-26) | - | 17.8% | not done: the vote after it is the third reading after SC's main vote, near-automatic |
| MT | "Approved on second reading" | 77.8% of 1,630 (2025) | - | 19.4% | not done: under 80%; would need "may come up for a vote from <day>" |
| VT | "Third reading ordered" | 77.2% of 416 (2025-26) | - | 22.6% | not done: same |
| UT | "passed 2nd reading" | 72.3% of 1,018 (2024-26) | - | 24.3% | not done |
| MI | "read a second time" | 69.1% of 414 (2025-26) | - | 20.5% (10.4% never) | not done |
| NV | "Read the second time" | 54.6% of 1,143 (2025) | - | 42.8% | not done |
| IN | "Second reading: ordered engrossed" | 49.5% of 1,399 | - | 49.3% | not done |
| AK | "Read the second time" | 50.0% of 80 (2025-26) | - | 46.2% | not done |
| MD | "Second reading" | 31.6% of 6,367 | - | 59.4% | not done |
| MA | "Read second" / "Ordered to the third reading" | 2.8% of 106 (2025-26; most bills then sit in the third reading committee) | - | 5.7% | not done |
| PA | "Second consideration" | 22.1% of 113 | - | 60.2% | not done |
| ID, LA, HI, AL, MN, IL | second reading / "passed to 3rd reading" / "Placed on Calendar Order of 3rd Reading" (generic pass) | 34%, 23%, 16%, 11%, 12%, 9% | | | not done |

Others: TX's records date the second reading and the passage the same day nearly always (69 cases otherwise, 87% next
day); KY "Read the second time and sent to the Rules Committee" (Rules decides); AK "Advanced to third reading" comes the
day of the vote; AZ's and GA's second readings come before committee. TN ("Placed on Senate Regular Calendar for
3/5/2025"), RI ("Placed on House Calendar (3/5/2025)") and FL write the floor calendar's day in the history itself, like
Wisconsin: candidates for "listed" entries, not likely ones. No reading lines in the records of CT, DE, GA (after
committee), IA, ME (engrossment wording), MS, NC, ND, NH, NM, OK, WY (only "Laid Back" lines kept).
