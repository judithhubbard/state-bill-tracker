# Floor calendars: survey of the states without one (2026-12-02)

What's coming up for a floor vote ("comes up for a vote soon"; notes/todo.md "During sessions" item 5), for every state
that didn't have it yet. Since built (2026-12-02): every row marked "built" in the table; left out: MA, MS, ME, MI
(low value), IL, VA (blocked), UT, CT (nothing usable), AZ (waiting on the credentials request). The format follows notes/agendas-survey.md, whose "Floor
calendars" and "Likely floor votes" sections describe how the 14 existing readers work (states/floorcal.py: entries are
"sure", a vote set for that day; "listed", on that day's calendar but may wait; or "likely", a guess from the history).

**How this was checked.** It's December, so most legislatures are out of session: each source was judged from the most
recent session's (2025 or 2026) documents. Every live request used the User-Agent "statebilltracker.org (a free,
nonpartisan bill tracker)", a few per state, 2 seconds or more apart (and the state's crawl delay: AZ 120 s, VT 30 s,
NH 11 s, UT 10 s). robots.txt was read first and no barred path was fetched. "Voted that day" figures compare a calendar
(or a history line naming a day) with the bill's own history in our downloaded data; "that day or the next" is said where
used. Anything not checked is marked "unverified". The Internet Archive's CDX index was offline for part of the day, so
some posting times come only from Last-Modified headers or PDF creation dates.

## Headline

- **Have floor calendars now (14):** NJ, CA, AR, OR, WI, SD, OH, KS, NE, WA, WV (not yet run live), Missouri's House, New
  York's Senate, Congress's House; Virginia and West Virginia also have "likely" votes from the history.
- **Surveyed: 38 jurisdictions with none, plus 3 missing houses (NY Assembly, MO Senate, U.S. Senate).** Of the 38,
  33 can have one (31 from a calendar or a dated history line, WY and DC from a "likely" rule); 3 are blocked (VA, CO, IL)
  and 2 publish nothing usable (UT: no dated calendar; CT: only a 400-bill standing list).
- **From data we already download, no new requests (16 jurisdictions or houses):** FL, NC (House), the NY Assembly (the Rules
  agendas fetch_agendas.py already reads), GA House (the Daily Report daily.py already reads), PA House (the calendars
  fetch.py already reads for descriptions), TN, MN House, LA House, KY, RI, HI, NH Senate, MT, AK, VT, MO Senate; plus a
  "likely" rule for WY and DC. Most are as good as a calendar: 80-100% voted on the day named.
- **With a new reader of an allowed source (M, a few S): about 22.** IN (its API, S), MD, IA, NV, OK, NM, ND, AZ, GA Senate,
  PA Senate, AL House, LA Senate, MN Senate, SC House, NH House, NC Senate, U.S. Senate, ID, MS, DE, ME, MA, MI (weak);
  and TX (its calendars' path needs the owner's reading of robots.txt).
- **Blocked or none (see "For the owner"):** VA (key-gated; request pending), CO (robots bars the calendars), IL (only on
  www.ilga.gov, which turns programs away), UT (no dated calendar published), CT (not worth reading).

**Network note:** from this computer on 2026-12-02, nyassembly.gov, palegis.us, malegislature.gov, hro.house.texas.gov and
www.legis.ga.gov (no DNS) failed at the connection most of the time; those were described from Internet Archive copies
or search results, as each paragraph says. Nothing was routed around.

## Table

"Ahead": how long before the floor day the list or line appears. "Effort": S = already downloaded, or one simple
JSON/HTML source; M = a new HTML/PDF reader; L = scans, many documents, or needs permission.

| ST | Source | Format | Ahead | robots.txt | Bill names | Already downloaded? | Sure / listed (measured) | Effort |
|---|---|---|---|---|---|---|---|---|
| FL | bill histories: Senate "Placed on Special Order Calendar, 04/09/25", House "Bill added to Special Order Calendar (4/29/2025)"; Senate daily calendar PDFs www.flsenate.gov/Session/Calendars/2025 | history (flsenate.gov pages, Open States JSON); PDF with text | 1-6+ days (line); Senate PDF the evening before | flsenate.gov "Allow: /Session/", "Crawl-delay: 10"; flhouse.gov "Disallow: /Sections/Documents/loaddoc.aspx" (the House's calendars) | "CS/CS/SB 168" -> SB168 | **yes** (history) | sure-ish: House 90-95%, Senate 85-88% acted on the day | S; **built 2026-12-02 (history lines, sure)** |
| TX | TLO: /Calendars/CalendarsByLegislature.aspx, RSS /MyTLO/RSS/RSS.aspx?Type=upcomingcalendarshouse, documents /tlodocs/89R/calendars/html/H120250509.htm; history H435 "Placed on General State Calendar" | HTML (also PDF); RSS | unverified | capitol.texas.gov "Disallow: /TLODOCS/" (upper case; files are at lower-case /tlodocs/: owner's call); not on the FTP | "HB 21" -> HB21 | history lines yes (whether they arrive before the day is unverified); calendars no | listed: 37% read that day | M (after the owner decides); **built 2026-12-02 after the owner's decision (/tlodocs/ calendars via the RSS feeds, listed)** |
| PA House | palegis.us/house/session/calendars (?c=22, ?c=23), view?CalendarId=...&ext=HTML | HTML | printed after each session day for the next (unverified) | archived May 2026: only an accessibility scanner group limited | "HOUSE 17" -> HB17 | **yes** (fetch.py calendars() keeps only descriptions) | listed | S; **built 2026-12-02 (calendars already read, kept by section; listed; not measured)** |
| PA Senate | palegis.us/senate/session/calendars/view?CalendarId=...&ext=HTML | HTML | unverified | same | same | no | listed: third consideration 6 of 19 passed that day (Dec 8, 2025) | M; **built 2026-12-02 (same reader as the House's; third consideration, final passage, concurrence listed; not measured)** |
| IL | www.ilga.gov only; Senate history "Placed on Calendar Order of 3rd Reading April 1, 2025" (the first day on the calendar) | - | - | ftp.ilga.gov has no calendars; www.ilga.gov turns programs away (NOTES) | HB0040 -> HB40 | history yes | 4% passed on that day | **blocked** (ask ILGA; low value) |
| GA House | the House Budget & Research Office Daily Report's "Next on the Floor" (the next day's Rules Calendar) | PDF with text | the evening before | www.legis.ga.gov: no robots.txt; reached through the state-ga-relay | "HB 657" -> HB657 | **yes** (daily.py reads it, for summaries only) | sure (Rules Calendar) | S; **built 2026-12-02 (Daily Report's Next on the Floor, sure; not yet tested on a real report)** |
| GA Senate | www.legis.ga.gov/api/document/docs/default-source/senate-calendars/20252026/rules-calendar-2025-ld27.pdf (names by legislative day) | PDF with text | the evening before | same (relay needed) | "SB 36" -> SB36 | no | sure: 18 of 18 voted that day (LD27, 2025) | M; **built 2026-12-02 (Rules Calendar PDF by legislative day, through the relay, sure; not measured beyond the survey)** |
| NC | history "Placed On Cal For 04/02/2025"; calendars.ncleg.gov/CurrentCalendarDoc/H and /S (PDF) | JSON (downloaded); PDF with text | mostly 1 day | ncleg.gov "Crawl-delay: 2"; calendars.ncleg.gov: none | "HB 96" -> H96 | **yes** (House; the Senate rarely writes the line) | House about 80% (2025-26), 87% (2023-24) voted that day; 18% withdrawn | S (+ S-M Senate PDF); **built 2026-12-02 (history lines, both houses, sure)**; **built 2026-12-02 (Senate: the current calendar PDF each run, sure; not measured)** |
| MI | www.legislature.mi.gov/documents/2025-2026/calendar/{House,Senate}/htm/ (folder listing), e.g. 2026-SC-12-02-083.htm | HTML (and PDF) | same day (posted 10 am-3 pm) | no robots.txt | "SB 19" -> SB19 | no | weak: Senate third reading 0 of 12 and 0 of 42 voted that day | M, low value; **not built (2026-12-02): bills sit on third reading for months (the survey: 0 of 12 and 0 of 42 voted the day listed)** |
| NY Asm | nyassembly.gov/leg/flooraction/ (calendar, Debate List, Rules addenda); history "RULES REPORT CAL.N" | HTML | calendar about 1:40 am that day; Debate List about 11 am | archived Oct 2026: only "User-agent: GPTBot / Disallow: /" | A1234 | **yes** (fetch_agendas.py's assembly() reads the Rules agendas) | Rules report -> passed the same day 72%, within 2 days 81% (2025) | S (Rules -> floor) / M (Debate List); **built 2026-12-02 (Rules agendas, listed)** |
| VA | none allowed: LIS calendar (key-gated API); the Senate's cal.php now redirects to a Google sign-in ("Senate HUB Login") | - | - | house.vga.virginia.gov: no rules; apps.senate.virginia.gov: 404 | - | no | likely votes already wired (92%) | blocked: LIS API key asked 2026-12-02 |
| AZ | www.azleg.gov/calendar/<h\|s><MMDD><NN><T><sess>.docx.htm, e.g. /calendar/h0223014130.docx.htm (House Third Reading, 2/23/2026) | HTML (Word export) | same day? (Last-Modified 20:57 GMT that day; unverified) | www.azleg.gov "Crawl-delay: 120", /calendar/ not barred; the index (apps.azleg.gov/BillStatus/CalendarSearch) is outside the webmaster's permission | "HB 2016" | no | sure-ish: 16 of 18 voted that day | M (file names guessed) or L (ask to add calendars to the permission) |
| MA | malegislature.gov /ClerksOffice/House/Calendar, /ClerksOffice/Senate/Calendar, /ClerksOffice/Senate/Agenda (PDFs under /Download/...) | HTML + PDF (unverified) | unverified | "User-agent: * / Disallow:" (NOTES.md; the site reset every connection from this computer on 2026-12-02) | unverified | no | listed; most floor action is by suspending the rules, same day | M; **measured 2026-12-02, not built: the House Calendar is a standing list (July 29, 2026: 324 bills, 1 acted on that day)** |
| TN | the bills' LegiScan histories: "Placed on Senate Regular/Consent/Message/Local Calendar for 4/23/2026", "H. Placed on Regular Calendar for ...", "Senate Reset on calendar for ..." | JSON (downloaded) | 1-4 days (most), up to 7 | capitol.tn.gov: "User-agent: * / Disallow: /" (not needed) | "HB0001" -> HB1 | **yes** | 85% (2025-26), 80% (2023-24) voted that day or next; consent 96% | S; **built 2026-12-02 (history lines; House regular and Senate resets listed)** |
| IN | api.iga.in.gov/<year>/calendars, /<year>/calendars/<name> (e.g. house_calendar_scheduled_day10_01): sections 2nd/3rd reading, concurrence, conference reports, vetoes; editions "First", "Addendum n" | JSON API (key in hand) | edition per day; First likely the evening before (unverified) | the API's terms (already used) | "HB1078.02.COMH" -> HB1078 | no (one list request a run + new calendars) | 3rd reading: 94% (63 of 67) that day or next | S; **built 2026-12-02 (API calendars; third reading etc. sure, second reading listed)** |
| MD | mgaleg.maryland.gov/mgawebsite/FloorActions/Agenda/senate-56-?ys=2026RS (house-...); current at /FloorActions/Agenda/agendas | HTML | unverified (evening before or morning of) | no robots.txt (404) | "SB0038" -> SB38 | no | third reading and special orders: 63 of 66 that (legislative) day | M; **built 2026-12-02 (floor agendas; committee reports, special orders and third reading sure; 93% that day)** |
| MN House | revisor histories: "House rule 1.21, placed on Calendar for the Day", the day in ACTION_DESCRIPTION ("Monday, March 17, 2025") | JSON (downloaded) | mostly 1-4 days (journal-based; posting lag unverified) | house.mn.gov "Disallow: /Fiscal2/" | "HF1034" | **yes** | 86% (368 of 426, 2023-26) that day or next | S; **built 2026-12-02 (history lines, sure)** |
| MN Senate | www.mnsenate.gov/orders/calendar.html (Calendar), /orders/go.html (General Orders) | HTML | unverified | no robots.txt | unverified (empty now) | no | unverified | M; **built 2026-12-02 (Calendar and General Orders pages, listed; not measured (empty out of session))** |
| CO | leg.colorado.gov/house/calendar, /senate/calendar (and the same content at /agenda/floor/<YYYYMMDD><1\|2>) | HTML | days (a Wayback copy suggests) | "Disallow: /house/calendar", "Disallow: /senate/calendar" | "HB26-1001" -> HB1001 | partly: "Laid Over to 4/14/2026" lines (45-90%) | - | **blocked: ask**; **built 2026-12-02 after the owner's decision (/agenda/floor/, listed); not yet tested on a real calendar** |
| MO Senate | the SENATE CALENDAR at the end of each Senate Journal (data/mo/<year>/journals/senate/DAYnn.txt.gz); also www.senate.mo.gov/26info/pdf-cal/cal.htm | journal text (downloaded); HTML | journal: about with the day; cal.htm the session day before (but stopped updating March 19, 2026) | "Disallow: /Trade/", "Disallow: /DistrictWebApps/" | "SB 878", "SS for SCS for SB 878", "SBs 1066 & 1088" | **yes** (journal) | listed: SB third reading 53%, perfection 23%, House bills on third reading 15% | S (journal) / S-M (cal.htm); **built 2026-12-02 (Senate Journals' SENATE CALENDAR; third reading of Senate bills and House amendments listed (38%, 45%))** |
| SC | www.scstatehouse.gov/sess126_2025-2026/hcal26/YYYYMMDD, /scal26/YYYYMMDD | HTML | unverified | barred only /images/, /dashboard/, /sys/, /query, /votehistory ... | "H.&nbsp;3774" -> H3774 | no | House 2nd reading 6 of 14 that day or next; Senate 4 of 37 | M (House only); **built 2026-12-02 (House calendar pages, listed; 50% that day on two of 2026)** |
| AL | alaleg.gov/files/pdf/house/ALHouse_SOC.pdf (proposed Special Order Calendar), .../senate/ALSenate_SOC.pdf, ALHouse_Consent_Calendar.pdf; one file each, overwritten | House PDF with text; Senate a scan (OCR) | House the evening before; Senate same afternoon | alaleg.gov: no robots.txt; pages say robots "all" | "SB378", "HB580 w/amend" | no | House sure: 12 of 13 voted that day | M (House), L (Senate OCR); **built 2026-12-02 (House proposed Special Order Calendar PDF, sure; 14 of 15 that day)** |
| LA House | history line "Scheduled for floor debate on 03/26/2026." (and "Scheduled for concurrence on ...") | downloaded | 1 day (4-7 over weekends) | legis.la.gov: no robots.txt | records' own | **yes** (convert.py reads it as a step) | 81-88% that day or next; concurrence 95-98% | S; **built 2026-12-02 (history lines, sure)** |
| LA Senate | legis.la.gov/legisdocs/26RS/sorders/order%20MMDD.pdf ("Order of the Day") | PDF with text | evening before (6:34 pm) | no robots.txt | "HB 238, 241, ..." under a type | no | 3rd reading and final passage: 94 of 150 that day or next; "Subject to Call" 2 of 39 (leave out) | M; **built 2026-12-02 (Order of the Day PDFs; 3rd reading and final passage listed, 28% that day)** |
| KY | history line "posted for passage in the Regular/Consent Orders of the Day for Thursday, March 26 2026" | HTML (downloaded) | mostly 1 day (3-4 over weekends) | apps.legislature.ky.gov: no robots.txt | records' own | **yes** (convert.py line 459 already matches it) | 71% (2024), 82% (2025), 77% (2026) that day or next | S; **built 2026-12-02 (history lines; Senate sure, House listed)** |
| CT | www.cga.ct.gov/2025/cln/h/pdf/2025HCL00520R00-CLN.PDF (Senate path unverified) | PDF with text, ~110 pages | evening before | /<year>/ allowed (bars /asp/cgabillstatus/, /html/ ...) | "Substitute for House Bill No. 6446" -> HB6446 | no | 3% (13 of 439) acted that day or next: a standing list | not worth it |
| UT | le.utah.gov/FloorCalendars/DisServ10?dohtml=true&calendar=0..13 (live display boards) | live HTML, empty out of session, no dated archive | live only | "Crawl-delay: 10", FloorCalendars allowed | - | no | no day is published | none (a "likely" rule measured 72%) |
| IA | www.legis.iowa.gov/legislation/eligibleDebate/senateDebateCalendar, .../houseDebateCalendar; current at /docs/current/publications/SDCAL/calendar.pdf, HDCAL/calendar.pdf | PDF with text, 1-2 pages | Senate the afternoon before; House the morning before | "Disallow: /chambers/" only | "HF 2591", "SF 629" | no | Senate sure (6 of 6); House listed (13 of 19 by the next day) | S-M; **built 2026-12-02 (daily debate calendars; Senate sure 90%, House listed 29%)** |
| NV | the Daily File at the end of each house's Daily History: www.leg.state.nv.us/Session/83rd2025/History/Assembly/Final/HistoryDaily_YYYYMMDD.pdf (Senate likewise) | PDF with text | next day by its heading (first posting time unverified) | History paths allowed (bars *.axd, Reports, Opinions, ExhibitDocument) | "A.B. 64—" -> AB64 | no | General File 85% (79 of 93) that day or next | M (odd years only); **built 2026-12-02 (Daily File; Senate General File sure 80%, the rest listed)** |
| US Senate | Calendar of Business "Cover and Special Orders": www.govinfo.gov/content/pkg/CCAL-119scal-YYYY-MM-DD/html/...-pt0.htm (unanimous-consent orders: "Ordered, That on Wednesday, May 13, 2026 ... the Senate vote on ...") | HTML/PDF | early morning of the day; the orders themselves usually a day or more before | govinfo bars only /core/, /search/, /app/search/ | "S.J. RES. 163", "H.R. 4016" | no | sure (dated orders), but few name bills | M; **built 2026-12-02 (Calendar of Business cover's dated UC orders, sure; not measured (few))** |
| MS | billstatus.ls.state.ms.us/2026/pdf/misc/h_cal.htm, s_cal.htm (rewritten each legislative day) | HTML | day of | no robots.txt | "H. B. No. 4182" -> HB4182 | no | listed: a standing calendar ("Died On Calendar" is common) | M; **not built (2026-12-02): a standing calendar on which bills often die; the copy still posted (April 15, 2026) lists 3 measures, so nothing could be measured; low value** |
| NM | www.nmlegis.gov/Agendas/Floor/hFloor021126.pdf, sFloor...pdf (+ _Supplemental, _Concurrence), listed on /Calendar/Session_Archive?Year=2026 | PDF with text | evening before | "Disallow: /*.axd" only | "HB 108/a", "SENATE BILL 18/a" | index page yes (agendas()); PDFs no | sure-ish: 12 of 14 that legislative day | M; **built 2026-12-02 (floor calendar PDFs from the session calendar page; Senate sure 75%, House listed 46%)** |
| ID | legislature.idaho.gov/wp-content/uploads/sessioninfo/agenda/hcal1-4PrinterFriendly.pdf (hcal3 = House third reading), Senate likewise; fixed names, rewritten daily | PDF with text | same day or night before (unverified) | bars only /committee-calendar/action~*, /wp-admin/ | "H 83aaS", "S 1108" | no | listed: about 7 of 23 that day (one archived day; bills held a day by consent) | M; **built 2026-12-02 (House third reading calendar PDF, listed; Senate's address unknown)** |
| HI | history lines "Forty-eight (48) hours notice Tuesday, 04-08-25" (House), "48 Hrs. Notice 04-08-25." / "One Day Notice ..." (Senate); official Order of the Day data.capitol.hawaii.gov/sessions/session2025/OrderOfTheDay/HOD_03-04-25_.HTM | JSON (Open States, downloaded); HTML/PDF | notices 1-9 days; Order of the Day the evening before | data.capitol.hawaii.gov "Allow: /" + IT's permission of 2026-12-01 | "H.B. No. 450, H.D. 3" -> HB450 | **yes** (notice lines) | sure: 98% (2025), 95% (2026) that day; covers third/final readings only | S (history) / M (Order of the Day); **built 2026-12-02 (notice lines, sure)** |
| NH Senate | the Docket's committee-report line "Ought to Pass, 04/17/2025; Vote 5-0; CC; SC 17" (the date is the floor day) | pipe text (downloaded) | 2-15 days, mostly 7-8 | gc.nh.gov "Crawl-delay: 11" | records' own | **yes** | sure: 99% (596 of 602, 2025), 98% (904 of 921, 2026) that day | S; **built 2026-12-02 (report lines, sure)** |
| NH House | the Docket names the House Calendar number ("HC 10 P. 4"); its session day is in the House Calendar PDF, gc.nh.gov/house/calendars_journals/viewer.aspx?fileName=calendars%5C2026%5CHC%2035.pdf | PDF with text, behind an ASP.NET year postback | about 6 days (Fridays for next week) | "Crawl-delay: 11" | records' own | half (the number) | 92% (2025), 85% (2026) on the calendar's session day | M; **built 2026-12-02 (House Calendar PDFs give each HC number's session day; report lines' HC -> sure)** |
| ME | Senate Advance Journal and Calendar (/132nd-senate-calendars -> /uploads/visual_edit/s-20260120.pdf); House /house/HouseActivities/HouseCalendarDetails/<id> | PDF with text; HTML | day of or evening before (unverified) | calendars allowed (bars search pages, LawMakerWeb) | "(H.P. 803) (L.D. 1228)" -> HLD1228 | Senate index already read by vetoes.py | listed ("Items not considered today will generally reappear") | M, low value; **not built (2026-12-02): low value ("Items not considered today will generally reappear"; most actions are voice votes)** |
| MT | status "(H) Scheduled for 2nd Reading" / "Scheduled for 3rd Reading" in the current system (timeStamp = the floor session's time) | JSON (downloaded) | unverified: whether the status appears before the day | api.legmt.gov "Crawl-delay: 10" | records' own | **yes** | 4,433 of 4,443 read that day (2025) | S (check in January 2027); **built 2026-12-02 (Scheduled statuses, sure; 99.9% that day, 84% entered a day or more ahead)** |
| RI | LegiScan histories: "Placed on House Calendar (03/17/2026)", "Placed on the Senate Consent Calendar (...)" | JSON (downloaded) | 1-6 days, mostly 2 or 4 | status.rilegislature.gov "Disallow: /" (not needed) | records' own | **yes** | sure: 95% (2025), 99.6% (2026) that day; consent 99-100% | S; **built 2026-12-02 (history lines, sure)** |
| DE | legis.delaware.gov/Agenda/ReportDetail?date=YYYYMMDD (each house's agenda and consent agenda); live /Events/Agenda/House, /Senate | HTML | unverified | no robots.txt (302 to /404) | "HB 334", "SB 246 w/ SA 2" | no | 4 of 4 consent-agenda bills passed that day (one day checked) | M; **built 2026-12-02 (Agenda Reports; consent agendas sure (13 of 13), other agendas listed)** |
| OK | Senate accessible.oksenate.gov/floor-agenda (www.oksenate.gov has a Sucuri script challenge); House former.okhouse.gov/FloorAgenda/ | HTML | Senate: the day's agenda + revisions; House: "Date Published" / "Available to Consider" columns | oksenate.gov: Drupal stock (bars /core/, /admin/ ...); former.okhouse.gov: none; www.oklegislature.gov "Disallow: /" (not needed) | "HB1001", "HJR1088" | no (LegiScan's calendar had floor entries only in 2023) | Senate 88% that day or next (2023, from LegiScan); House 10% | M; **built 2026-12-02 (Senate only, from accessible.oksenate.gov (robots allows); sure, 89% that day)** |
| AK | history lines "ADVANCED TO THIRD READING 4/20 CALENDAR" / "... 5/15 CAL" (BASIS, downloaded) | JSON | a day or more (journal-dated) | www.akleg.gov "Allow: /" (403 from this computer only; GitHub reads it) | "HB 140" | **yes** | sure: 83% House, 87% Senate (2023-26) | S; **built 2026-12-02 (history lines; advanced sure, held listed)** |
| ND | ndlegis.gov/assembly/69-2025/regular/calendar-reports/calendar-reports.html -> hr-calendar-report-NN.pdf, sr-... ("Today's Calendar") | PDF with text (clean table) | that morning or the evening before (unverified) | Drupal stock; no crawl delay | "SB 2057", "HCR 3033" | no | listed: about 42% that day, nearly all within one session day | M (odd years); **built 2026-12-02 (calendar reports; amendments, second reading, consent listed)** |
| VT | history lines in the Legislature's API: "Notice Calendar: ..." then "Action Calendar: ..."; PDFs legislature.vermont.gov/Documents/2026/Docs/CALENDAR/hc260212.pdf, sc260212.pdf | JSON (downloaded); PDF with text | PDFs the evening before (Last-Modified about 21:00-22:00) | "Crawl-delay: 30", /Documents/ allowed | "H. 527" -> H527 | **yes** (history); PDFs no | Action Calendar day: 76% acted (House); Notice -> Action next day about 68% | S (history) / M (PDFs); **built 2026-12-02 (House history lines; Action Calendar listed, postponed-until days sure)** |
| WY | no daily floor calendar published for 2025-26; Calendar/Events lists "House Floor Session" with no bills; bills' `scheduledActions` empty in saved copies | - | - | no robots.txt | "HB0105" | (events yes) | likely rule: "2nd Reading:Passed" -> 3rd reading next weekday 85% House, 96% Senate | S (likely); **built 2026-12-02 (likely rule: next weekday after 2nd reading, 94-99% in replay)** |
| DC | COW agendas on chairmanmendelson.com (e.g. /wp-content/uploads/2026/05/5.19.26-COW-Agenda_REGULAR.pdf: bills headed for the next Legislative Meeting); meeting schedule dccouncil.gov/wp-content/uploads/2026/01/2026-LEGISLATIVE-COW-Meetings.pdf | PDF with text | about 2 weeks before the Legislative Meeting | dccouncil.gov "Disallow:" (empty); chairmanmendelson.com bars only /calendar/action~ | "Bill 26-330" -> B26-0330 | history yes | likely rule: First Reading -> Final Reading at the next meeting 82% (2023-24), 79% (2025-26) | S (rule) / M (agendas); **built 2026-12-02 (likely rule: First Reading -> next legislative meeting from the yearly schedule; 64% (79% of decided))** |

## Per state

Numbers in headings are the state's population rank among the 50 states.

### Texas (2)
The FTP site has no calendars. TLO publishes the House's as /tlodocs/89R/calendars/html/H1YYYYMMDD.htm (H2 supplemental),
listed by /Calendars/CalendarsByLegislature.aspx and the RSS /MyTLO/RSS/RSS.aspx?Type=upcomingcalendarshouse (both 200,
allowed). robots.txt says "Disallow: /TLODOCS/" in capitals; the files are at lower-case /tlodocs/. robots.txt paths are
case-sensitive, so a strict reading allows them, but the server (IIS) treats both alike and the intent looks like a ban:
**the owner's call**; the calendar was read only from an Archive copy. On May 9, 2025's calendar (77 bills), 15 were read
that day. The history line H435 "Placed on General State Calendar" carries the calendar day: same day as the second reading
37% over the 89th (1-3 days later 796, never 438 of about 1,960); whether it reaches the FTP history before the day is
unverified (check in the 2027 session). house.texas.gov bars ClaudeBot (NOTES). Route: the H435 lines as "listed" if they
arrive ahead (S); else the RSS plus the documents (M) once the owner decides.

### Florida (3)
Both houses write the calendar's day into the bill's history ahead of time: Senate "Placed on Special Order Calendar,
04/09/25" (written 4/3), House "Bill added to Special Order Calendar (4/29/2025)" (written 4/28). Already downloaded
(flsenate.gov bill pages; Open States JSON as the first copy). Measured with Open States, 2024-26: House entries had a
floor action on the named day 90-95% of the time (the rest "Temporarily postponed" that day); Senate 85-88% (299 of 334,
271 of 320, 248 of 280). The Senate's daily calendar PDF (www.flsenate.gov/Session/Calendars/2025, allowed, crawl delay 10,
posted the evening before, text) is a backup; the House's calendars appear to go through loaddoc.aspx, which robots bars
(unverified that there's no other path). **S, near sure; the best value found.** Condition: bill pages must be re-read soon
after the line appears.

### New York Assembly (4)
nyassembly.gov couldn't be reached from this computer; from Archive copies, its robots.txt (October 2026) bars only GPTBot.
The Floor Action page (nyassembly.gov/leg/flooraction/) lists the day's Assembly calendar (posted about 1:40 am that day,
with supplements), the Debate List (about 11 am the same day) and the Rules Committee's addenda. fetch_agendas.py's
`assembly()` already reads the Rules agendas as "Assembly Rules" meetings, and in bills_2025.json a Rules report ("RULES
REPORT CAL.N", "ORDERED TO THIRD READING RULES CAL.N") was followed by Assembly passage the same day for 2,788 of 3,882
bills (72%), within 2 days 81%. **S: turn the Rules agenda entries into "Assembly floor" entries (listed), no new
download.** The Debate List would be a later M reader (format unverified). Anything new from nyassembly.gov runs on GitHub,
never in bulk from the owner's computer (CLAUDE.md).

### Pennsylvania (5)
fetch.py's `calendars()` already reads every new House calendar (/house/session/calendars, ?c=22, ?c=23, then
view?CalendarId=...&ext=HTML) every 6 hours, keeping only {bill: [day, description]}. Keeping the day and section ("BILLS ON
THIRD CONSIDERATION", "SECOND CONSIDERATION") is **S**. The Senate's calendars have the same layout at
/senate/session/calendars/view?CalendarId=...&ext=HTML (**M**). palegis.us couldn't be reached live; from the Archive copy of
the Senate's Dec 8, 2025 calendar, 6 of 19 bills on third consideration passed that day and 2 of 13 on second were read.
Histories carry no calendar days. Listed.

### Illinois (6)
ftp.ilga.gov (allowed, crawl delay 10) has no calendars; they're only on www.ilga.gov, which turns programs away
(states/il/NOTES.md), so it wasn't requested. The Senate's dated history lines ("Placed on Calendar Order of 3rd Reading
April 1, 2025") mark the first day on the calendar: 89 of 2,092 (4%) passed that day over the 104th; bills sit there for
weeks. **Blocked; low value even with permission.**

### Georgia (8)
House, no new download: the Daily Report daily.py already fetches (through the state-ga-relay) has a "Next on the Floor"
section with the next day's Rules Calendar; today only its summaries are used. Keeping bill and day is **S, sure**. Senate:
the Rules Calendar PDFs (www.legis.ga.gov/api/document/docs/default-source/senate-calendars/20252026/rules-calendar-2025-ld27.pdf;
names by year and legislative day), text, posted the evening before; on LD27 (Mar 4, 2025) all 18 bills were voted that day
(Archive copy; www.legis.ga.gov didn't resolve from here and times out from GitHub's runners, so through the relay): **M,
sure.** House calendar file names vary (day-25-combined.pdf, 03042025.pdf ...); the Daily Report is the easier route.

### North Carolina (9)
House histories already carry "Placed On Cal For 04/02/2025", mostly written the day before: about 80% voted that day
(2025-26; about 40 more were overrides or conference reports) and 87% (2023-24); 98 were "Withdrawn From Cal". The Senate
rarely writes the line (79 in 2025-26). The current calendars are text PDFs at calendars.ncleg.gov/CurrentCalendarDoc/H and
/S (302 to the day's document; no robots.txt on that host; linked from the month page fetch.py already reads). **House S;
Senate S-M (one PDF request a run).**

### Michigan (10)
legislature.mi.gov (no robots.txt) has folder listings of HTML calendars
(/documents/2025-2026/calendar/{House,Senate}/htm/, e.g. 2026-SC-12-02-083.htm, posted that morning), with "THIRD READING
OF BILLS" and "GENERAL ORDERS". Bills sit for months: on the Senate's June 17, 2025 calendar 0 of 12 bills on third reading
voted that day (7 of 29 general orders); November 5, 2026: 0 of 42. **M, low value**; the 69% next-day rule after "read a
second time" (notes/agendas-survey.md) is a better signal.


### Virginia (12)
Rechecked 2026-12-02: nothing has changed since states/va/NOTES.md. The Senate Clerk's cal.php redirects to
apps.senate.virginia.gov/docket/, a "Senate HUB Login" with Google sign-in; house.vga.virginia.gov now redirects to
vga.virginia.gov/about/house/, with no floor calendar; vga.virginia.gov/engage/meeting-calendars-schedules/ links only
the LIS schedule and session calendar. The daily calendars are in the new LIS, behind the API whose key was requested
2026-12-02 (notes/data-requests.md; the request names floor calendars). Meanwhile the "likely" votes (92%) stay.
**Blocked; waiting for DLAS.**

### Arizona (14)
The daily calendars are Word-exported HTML on www.azleg.gov/calendar/, named h|s + MMDD + a two-digit calendar number + a
type digit + the session id (130 = 2026): h0223014130.docx.htm is the House Third Reading Calendar of 2/23/2026 (200, 62
KB, Last-Modified 20:57 GMT that day, so posted or edited that day: lead time may be hours). robots.txt allows /calendar/
at the 120-second crawl delay. Each bill is "HB 2016" linking to its BillOverview id; of 18 bills with local records, 16
had a House floor action 2/23-24. There's no listing on an allowed path: the index is apps.azleg.gov/BillStatus/CalendarSearch,
outside the webmaster's permission (bill status, actions, votes, members), and Alis Today (www.azleg.gov/alis-today/,
allowed) links the day's calendars only in session (unverified). Route: Alis Today's links in session, a few requests a
day at 120 s; or ask the webmaster to add calendars to the permission (cleaner). M.

### Massachusetts (16)
malegislature.gov reset every connection from this computer on 2026-12-02 (TLS EOF, empty HTTP reply), so nothing was
verified live; robots.txt is "Disallow:" (nothing) per states/ma/NOTES.md, and GitHub's MA download should be checked.
Search shows a House Calendar (/ClerksOffice/House/Calendar; PDFs under /Download/House/House%20Calendar), a Senate
Calendar ("Orders of the Day") and the Senate's tentative Agenda. The histories don't help ahead of time: 774 of 838 House
"placed in the Orders of the Day for the next sitting" lines were followed the same day by "Rules suspended" and the
vote. Modest value: most floor action comes by suspending the rules, much in informal sessions. M, listed.

### Tennessee (15)
No new download: the LegiScan histories already saved name the calendar day: "Placed on Senate Regular/Consent/Message/
Local Calendar for 4/23/2026", "H. Placed on Regular/Consent/Message Calendar for ...", "Senate Reset on calendar for
...". Measured (one entry per bill, house and day; a hit is a floor action in that house that day or the next): 2025-26
2,767 of 3,246 (85%): House regular 82%, consent 85%, message 88%; Senate regular 86%, consent 96%, message 94%, local 100%;
resets 61-66%. 2023-24 80%. The lines are dated 1-4 days before (most), up to 7. Misses are mostly resets and "Objected
to on Consent Calendar". Leave out resolutions' "Intro., placed on H. consent cal.". Caveat: lines arrive when LegiScan
re-reads the bill, a run or two late. capitol.tn.gov's "Disallow: /" doesn't matter here. **S, listed (consent: sure).**

### Indiana (17)
The API we already use has calendars: api.iga.in.gov/2026/calendars (200, 68 calendars from 2025-12-04 to 2026-02-27;
chamber, "Daily Calendar", edition "First" or "Addendum 1-4", session day, date) and each calendar
(/2026/calendars/house_calendar_scheduled_day10_01) with sections for 2nd and 3rd reading of House and Senate bills,
joint resolutions, concurrences, conference reports and vetoes, each bill as a version ("HB1019.02.COMH" -> HB1019).
Four calendars checked against actions.json: 3rd reading 63 of 67 (94%) that day or the next; 2nd reading 12 of 14.
Posting time isn't in the API (the First edition is likely the evening before; unverified). One list request a run plus
each new calendar edition. **S; the best new source found.** Third reading, concurrence, conference reports and vetoes
sure; second reading listed.

### Maryland (19)
mgaleg.maryland.gov (no robots.txt) has each day's agenda: /mgawebsite/FloorActions/Agenda/senate-56-?ys=2026RS (200,
223 KB): "Agenda for Proceedings No. 56", calendar date April 6, 2026, items for committee reports (second reading),
Special Order Calendars and "Senate Third Reading Calendar No. 76", each marked "Completed" afterwards; bills "SB0038" ->
SB38. Of 66 bills under that day's third-reading and special-order items, 63 had their third reading that legislative
day (the bill file's dates are legislative days; the mapping is inferred). The current day's agendas are at
/FloorActions/Agenda/agendas (empty now). Posting time unverified. Maryland's "likely" rate was the lowest measured
(32%), so this fills a real gap. **M**: third reading and special orders sure, committee reports listed.

### Minnesota (22)
House, no new download: the revisor's JSON histories carry "House rule 1.21, placed on Calendar for the Day" with the day
in ACTION_DESCRIPTION ("Monday, March 17, 2025"): 368 of 426 (86%, 2023-26) had the third reading that day or the next.
The line's own date is 1-4 days before in 369 of 432 (it comes from the journal, so when it's posted is unverified).
Senate: no such lines; www.mnsenate.gov/orders/calendar.html (Calendar) and /orders/go.html (General Orders) are static
HTML, empty now (no robots.txt). **House S; Senate M** (a filled page's format unverified).

### Colorado (21)
leg.colorado.gov's robots.txt: "Disallow: /house/calendar", "Disallow: /senate/calendar" (and the journals). The same
calendars are also served at /agenda/floor/<YYYYMMDD><1|2>, which isn't literally barred, but it's the content the site
bars; it was not fetched. The Colorado Channel's copies on a third party's S3 were not fetched either. The histories
already downloaded have "Senate Second Reading Laid Over to 4/14/2026" lines: read that day or next 45% (Senate 2nd),
56% (Senate 3rd), 48% (House 2nd), 90% (House 3rd, 21 lines): weak. **Blocked: ask the owner whether /agenda/floor/ may be
read, or ask Legislative Council Staff for permission.**

### Missouri Senate (18)
No new download: the SENATE CALENDAR is printed at the end of each Senate Journal already saved
(data/mo/<year>/journals/senate/DAYnn.txt.gz), as the House's is in the House Journal (convert.py's house_calendar()).
On 64 calendars of 2026 (that day or next): THIRD READING OF SENATE BILLS 53% (55 of 104), SENATE BILLS FOR PERFECTION
23%, HOUSE BILLS ON THIRD READING 15%: bills wait for days, so listed. The journal comes about when the day's actions do,
so little lead time. www.senate.mo.gov/26info/pdf-cal/cal.htm (allowed) is the calendar posted the session day before,
but it stopped updating on March 19, 2026: check in January whether it's kept current. Names: "SB 878-Fitzwater", "SS for
SCS for SB 878", "SBs 1066 & 1088" (take the first number). **S** (journal), cal.htm for lead time if kept up.

### South Carolina (23)
Both houses publish a daily HTML calendar (www.scstatehouse.gov/sess126_2025-2026/hcal26/YYYYMMDD, /scal26/...; robots
allows them). Sections: "SECOND READING STATEWIDE UNCONTESTED BILLS", "INTERRUPTED DEBATE", the Senate's "STATEWIDE THIRD
READING BILLS"; entries "H.&nbsp;3774 ... --Reps. ...". House 2/10/2026: 6 of 14 got the second reading (SC's main vote)
that day or next; Senate 4 of 37 (contested bills stay on for months). History "Debate adjourned until Tues., 2-24-26":
30%. Posting time unverified. **M, House only, listed.**

### Alabama (24)
alaleg.gov (no robots.txt; pages say robots "all") links fixed PDFs, overwritten daily: the House's proposed Special
Order Calendar (/files/pdf/house/ALHouse_SOC.pdf; text, posted the afternoon before: 12 of its 13 bills voted on the day),
the Senate's adopted SOC (/files/pdf/senate/ALSenate_SOC.pdf; an image scan posted that afternoon, readable with
tesseract) and the House consent calendar. No archive except through the GraphQL that now answers 403 (permission asked
2026-12-02). Histories carry no calendar day. **House M, sure; Senate L (OCR).**

### Louisiana (25)
House, no new download: "Scheduled for floor debate on 03/26/2026." in the histories (written mostly the day before;
convert.py already reads it as a step): 88% (2024), 83% (2025), 81% (2026) voted that day or next; "Scheduled for
concurrence on ..." 95-98%. Senate: the daily Order of the Day PDF, legis.la.gov/legisdocs/26RS/sorders/order%20MMDD.pdf
(text; made 6:34 pm the evening before; no robots.txt), bill numbers grouped under a type ("HB 238, 241, ..."); May 12,
2026: "3rd Reading and Final Passage" 94 of 150 that day or next, "Subject to Call" 2 of 39 (leave out). File names guessed
from the date (no index fetched). **House S; Senate M.**

### Kentucky (26)
No new download: the bill pages say "posted for passage in the Regular (or Consent) Orders of the Day for Thursday,
March 26 2026", mostly a day ahead; convert.py line 459 already matches the line. That day or next: 71% (2024), 82%
(2025), 77% (2026). **S, listed.**

### Oklahoma (28)
oklegislature.gov is barred ("Disallow: /") but not needed: each house publishes its own floor agenda as HTML.
accessible.oksenate.gov/floor-agenda (200) has the day's agenda and its revisions ("2nd Revised Senate Floor Agenda
Thursday, May 14th, 2026 ... GENERAL ORDER HJR1088"); www.oksenate.gov serves the same page behind a Sucuri JavaScript
challenge, so confirming with the Senate that the accessible copy is fine to read is a courtesy worth taking.
former.okhouse.gov/FloorAgenda/ (no robots.txt) has a table with "Available to Consider" and "Date Published". From
LegiScan's 2023 copies: Senate agenda entries 88% acted that day or next, House 10% (a long list). **M**: Senate sure,
House listed.

### Connecticut (29)
The House calendar (www.cga.ct.gov/2025/cln/h/pdf/2025HCL00520R00-CLN.PDF, allowed, made the evening before) is a
110-page standing list: of 439 bills on May 20, 2025's, 13 (3%) had floor action that day or next. History gives only
"HOUSE CALENDAR NUMBER". No daily go-list is published. **Not worth reading.**

### Utah (30)
le.utah.gov's floor calendars are live display boards (/FloorCalendars/DisServ10?dohtml=true&calendar=0..13: display
board, concurrence, consent, time certain, 2nd/3rd reading, tabled), allowed at the 10-second crawl delay, refreshing every
30 seconds and empty out of session, with no dated archive. Histories have "placed on 3rd Reading Calendar" and
"circled" with no day. Confirms states/ut/NOTES.md. **None.** The "likely" rule (72%) is below the 80% bar; a live read of
the "time certain" board would give a day for only a handful of bills (unverified).

### Iowa (31)
www.legis.iowa.gov (robots bars only /chambers/) posts each day's Daily Debate Calendar as a short text PDF, indexed at
/legislation/eligibleDebate/senateDebateCalendar and houseDebateCalendar, the current one at fixed addresses
(/docs/current/publications/SDCAL/calendar.pdf, HDCAL/calendar.pdf). Entries "HF 2591 / Shipley / A bill for an act ...
(Eligible: 04/08/2026)". Senate (the majority leader's "TENTATIVE" calendar), April 14, 2026, posted 3:29 pm the day
before: 6 of 6 passed that day. House, April 15, posted that morning before: 13 of 19 voted by the next day. Two requests
a run. **S-M**: Senate sure, House listed.

### Nevada (32)
Each house's Daily History PDF ends with the next day's Daily File (www.leg.state.nv.us/Session/83rd2025/History/Assembly/
Final/HistoryDaily_YYYYMMDD.pdf, redirecting to archive.leg.state.nv.us; allowed): RESOLUTION FILE, GENERAL FILE ("A.B.
64—Do pass, as amended (1st reprint) (JUD)"), UNFINISHED BUSINESS. Assembly General File for May 21, 2025: 79 of 93
(85%) read a third time that day or next; the rest moved to the next day's file. The "Final" copies were regenerated
later, so the original posting time and path are unverified. **M, odd years only.**

### Mississippi (34)
One HTML page per house, rewritten each legislative day (billstatus.ls.state.ms.us/2026/pdf/misc/h_cal.htm, s_cal.htm;
no robots.txt): "H. B. No. 4182: ... (Judiciary B) 3/25". A standing calendar on which bills often sit or die ("Died On
Calendar"); 3 of 5 archived bills voted next day. Histories name no day. **M, listed, low value.**

### New Mexico (36)
Each house's daily calendar PDF (www.nmlegis.gov/Agendas/Floor/hFloor021126.pdf, sFloor...pdf, plus _Supplemental and
_Concurrence), listed with its day and a "Modified" time on /Calendar/Session_Archive?Year=2026, a page fetch.py's
agendas() already reads; robots bars only *.axd. Posted the evening before. House third-reading calendar for legislative
day 7: 12 of 14 passed that day. Take the day from the PDF's heading (sFloor021126.pdf is headed Tuesday, Feb 10).
Names "HB 108/a", "HJC Sub. for HB 164", "SENATE BILL 18/a". **M, sure-ish.**

### Idaho (38)
Fixed-name PDFs rewritten daily (legislature.idaho.gov/wp-content/uploads/sessioninfo/agenda/hcal1-4PrinterFriendly.pdf;
hcal3 the House third-reading calendar; the Senate's likewise, unverified), allowed by robots. On one archived day (March
19, 2025) about 7 of 23 bills on the third-reading calendar voted that day: most are held a day by unanimous consent. A
run must catch each day's version. **M, listed.**

### Hawaii (40)
No new download: the Open States histories carry the floor notices, "Forty-eight (48) hours notice Tuesday, 04-08-25"
(House), "48 Hrs. Notice 04-08-25." and "One Day Notice ..." (Senate), 1-9 days ahead: read that day 1,131 of 1,152
(2025) and 1,442 of 1,518 (2026); misses are "Deferred one day", recommittals and failed votes. They cover third and final
readings: about 73-79% of Senate passages and 40-52% of House ones. The official Order of the Day
(data.capitol.hawaii.gov/sessions/session2025/OrderOfTheDay/HOD_03-04-25_.HTM, posted the evening before; covered by IT's
permission of 2026-12-01) could add the rest later. Check that capitol.py's status pages (from 2027) carry the same lines.
**S, sure.**

### New Hampshire (41)
Senate, no new download: the Docket's committee-report line ("Ought to Pass, 04/17/2025; Vote 5-0; CC; SC 17") is dated
the floor day, entered about a week ahead: 596 of 602 (2025) and 904 of 921 (2026) acted on that day. **S, sure.** House:
its line is dated the committee vote and names the House Calendar number ("HC 10 P. 4"); the calendar's session day is
in the House Calendar PDF (gc.nh.gov, crawl delay 11, text, listed by an ASP.NET year postback; HC 35 of 2026 fetched,
a guessed URL for HC 10 answered 500). Grouping by HC number: 92% (2025), 85% (2026) acted on the calendar's main day
(some sessions run two days). Calendars come out about 6 days ahead. **House M.**

### Maine (42)
The Senate's Advance Journal and Calendar (PDF with text, linked from /132nd-senate-calendars; the index is already read by
vetoes.py) and the House's Advance Calendar (HTML, /house/HouseActivities/HouseCalendarDetails/<id>) are allowed. The
House page itself says "Items not considered today will generally reappear", so listed. Most actions are voice votes.
LegiScan lines "ASSIGNED FOR SECOND READING NEXT LEGISLATIVE DAY" (153 in 2025-26) could be a "likely" signal (not
measured). **M, low value.**

### Montana (44)
No new download: the current system's statuses "(H) Scheduled for 2nd Reading" / "Scheduled for 3rd Reading" carry the
floor session's time as their timeStamp; 4,433 of 4,443 (2025) were read that day. Unverified: whether the status appears
before the day, and whether a postponement restamps it. **S, sure if it's posted ahead: check against the live run in
January 2027.**

### Rhode Island (45)
No new download: LegiScan's histories carry "Placed on House Calendar (03/17/2026)" and "Placed on the Senate Consent
Calendar (...)", about 1,300 a year, 1-6 days ahead (mostly 2 or 4): voted that very day 95.2% (2025) and 99.6% (2026)
on the regular calendars, 99-100% on consent. The official calendars are on status.rilegislature.gov ("Disallow: /"),
not needed. Only lag: LegiScan's getBill refresh. **S, sure.**

### Delaware (46)
legis.delaware.gov/Agenda/ReportDetail?date=YYYYMMDD (no robots.txt; HTML) lists each house's agenda and consent agenda:
all 4 bills on the House consent agenda for May 12, 2026 passed that day. The live agenda and ready-list pages are empty
in recess, so how far ahead they're posted is unverified; the ready list has no day, and histories only say "Assigned to
Ready List". **M.**

### North Dakota (47)
The Legislative Council posts each house's "Today's Calendar" for every legislative day as a clean text PDF, indexed at
ndlegis.gov/assembly/69-2025/regular/calendar-reports/calendar-reports.html (hr-/sr-calendar-report-NN.pdf; Drupal robots,
no crawl delay): Bill, LC number, sponsor, carrier, committee, recommendation, under "6th Order • Consideration of
Amendments", "11th Order • Second Reading of Bills", "14th Order • Second Reading of Other Chamber Bills" and a consent
calendar. Day 35 (March 7, 2025): other-chamber second readings 11 that day, 15 the next; amendments 5 of 5 that day;
consent 9 of 9 the next. About 42% same day, nearly all within one session day. **M, listed, odd years only.**

### Alaska (48)
No new download: BASIS histories carry "ADVANCED TO THIRD READING 4/20 CALENDAR" (House) / "... 5/15 CAL" (Senate),
journal-dated a day or more before: a passage vote that day 131 of 157 (83%, House) and 202 of 232 (87%, Senate),
2023-26. "HELD TO m/d CALENDAR" 50% (listed); "RULES TO CALENDAR" gives no notice (dated the day itself). How soon BASIS
shows the journal's lines is unverified. No standalone daily calendar found (akleg.gov answers 403 to this computer;
GitHub reads it). **S, sure.**

### Vermont (49)
Two routes. The Legislature's API histories (downloaded) carry "Notice Calendar: Favorable with Amendment" (2/11), then
"Action Calendar: ..." (2/12), "Action Calendar: Third Reading" (2/13, passed): on an Action Calendar day the House acted
76% of the time (1,097 of 1,436) and postponed 13%; notice -> action the next House day about 68%. The Senate's lines
use other wording. But these lines may appear only once the day has begun (unverified). The calendar PDFs
(legislature.vermont.gov/Documents/2026/Docs/CALENDAR/hc260212.pdf, sc260212.pdf; /Documents/ allowed at crawl delay 30)
are posted the evening before (about 21:00-22:00) with ACTION CALENDAR and NOTICE CALENDAR sections. **M (two PDFs a
day), listed (third reading sure).**

### Wyoming (50)
No daily floor calendar is published for 2025-26: api.wyoleg.gov's Calendar/Events lists "House Floor Session" and
"Senate Floor Session" each session day with no bills, and bills' `scheduledActions` field is empty in every saved file
(whether it fills in session is unverified). The history makes a "likely" rule strong: "2nd Reading:Passed" -> "3rd
Reading" the next weekday 85% (330 of 387, House) and 96% (362 of 378, Senate), 2025-26. **S, likely** (floorcal.likely()).
Watch `scheduledActions` and /chamberDisplay in January.

### District of Columbia (about 700,000 people, between Alaska and Vermont)
The "floor" is the Council's Legislative Meeting, roughly monthly on a published schedule
(dccouncil.gov/wp-content/uploads/2026/01/2026-LEGISLATIVE-COW-Meetings.pdf). The Committee of the Whole's agendas
(chairmanmendelson.com, e.g. 5.19.26-COW-Agenda_REGULAR.pdf; text PDF) name the bills headed for the next Legislative
Meeting about two weeks ahead (B26-0330 and B26-0431: first reading June 2, final June 23); dccouncil.gov's "Legislative
Requests for <date> Legislative Meeting" posts list agenda requests the Friday before. The full meeting agenda is
presumably in LIMS (lims.dccouncil.gov's web pages "Disallow: /"; whether the keyed API has an agenda endpoint is
unverified: check its swagger with the key). History rule (no new download): a First Reading is followed by the Final
Reading at the next legislative meeting 82% (2023-24), 79% (2025-26). **S (likely, next meeting day from the schedule) /
M (COW agendas).**

### U.S. Senate
The Senate Calendar of Business's "Cover and Special Orders" on govinfo (CCAL-119scal-YYYY-MM-DD, part pt0; HTML or PDF;
Last-Modified early that morning) holds the unanimous-consent agreements: "Ordered, That on Wednesday, May 13, 2026 ...
the Senate vote on ...", headed by the measure ("S.J. RES. 163", "H.R. 4016 (ORDER NO. 136)"), usually made a day or more
before. These are set votes ("sure"), but many are nominations or Senate resolutions (left out), and most Senate bills
pass by unanimous consent with no notice. govinfo's robots bars only its search and admin paths. The Senate Democrats'
daily "Schedule for ..." posts are fuller, but a party caucus's: the official calendar is the neutral source. **M, one
request a day, limited value.**

## Recommended order (biggest value first)

Value weighs population, lead time and whether bills listed actually get votes that day; cheap ones (already downloaded)
move up.

1. **Florida** (3; S, history lines already downloaded; 85-95% voted on the day). Biggest state with a near-sure source.
2. **New York Assembly** (4; S, the Rules agendas already read; 72% same day, 81% within 2 days). Completes New York.
3. **Georgia House** (8; S, the Daily Report's "Next on the Floor", already downloaded; sure).
4. **North Carolina House** (9; S, history lines; about 80-87%).
5. **Indiana** (17; S, one API list request a run; third reading 94%).
6. **Tennessee** (15; S, LegiScan history lines; 85%, consent 96%).
7. **Maryland** (19; M, HTML agendas; about 95% on the legislative day; Maryland's "likely" rule was the weakest, 32%).
8. **Minnesota House** (22; S, revisor history lines; 86%).
9. **Louisiana House** and **Kentucky** (25, 26; S, history lines the converters already match; 81-88% and 71-82%).
10. **Pennsylvania House** (5; S, calendars already read; listed, weaker) and the cheap small states with sure lines:
    **Rhode Island** (99%), **Hawaii** (95-98%), **New Hampshire Senate** (98-99%), **Alaska** (83-87%) (all S, no new
    download), then **Montana** (S, after the January check) and **Vermont**'s history lines.

Then the new readers, by population and quality: Texas (after the owner's call on /TLODOCS/; else its H435 history lines),
Georgia Senate (relay), Arizona (Alis Today's links, or permission), Iowa (Senate sure), North Carolina Senate PDF, Nevada,
Oklahoma (Senate sure), Missouri Senate (journal, S but listed and late), Alabama House, Louisiana Senate, South Carolina
House, New Mexico, Minnesota Senate, Pennsylvania Senate, New Hampshire House, North Dakota, the U.S. Senate, Delaware,
Massachusetts, Idaho, Mississippi, Maine, Michigan. "Likely" rules for Wyoming (85-96%) and DC (about 80%) are S and can go
in with any batch.

## For the owner: blocked or none

- **Illinois:** the calendars are only on www.ilga.gov, which turns programs away; the file repository has none. Low value
  even with permission (bills wait on the calendar for weeks: 4% passed the first day).
- **Texas (a decision, not a block):** robots.txt says "Disallow: /TLODOCS/" (capitals) and the calendars are at
  /tlodocs/. Strictly allowed, probably meant as barred. Decide whether to read them, ask TLO, or use only the history line.
- **Virginia:** the daily calendars are only behind the LIS API key (requested 2026-12-02). Likely votes (92%) meanwhile.
- **Colorado:** robots.txt bars /house/calendar and /senate/calendar. The same content is served at /agenda/floor/,
  which isn't literally barred; reading it would be working around the block, so it wasn't fetched. Decide whether to ask
  Legislative Council Staff, or whether /agenda/floor/ may be read.
- **Arizona (partial):** the calendars themselves are on an allowed path, but their index is on apps.azleg.gov, outside
  the webmaster's permission. Asking to add calendars to it would be cleanest.
- **Utah:** no dated calendar is published (live display boards only). Nothing to ask for.
- **Connecticut:** only a standing list (3% voted the day listed). Not worth reading.
- **Wyoming:** no calendar published for 2025-26; the likely rule covers it.
- **Alabama (Senate, archive):** the Senate's calendar is a scan; the calendar archive needs the GraphQL whose access
  was asked for on 2026-12-02.
- **Courtesy checks, not blocks:** Oklahoma's Senate agenda is read on accessible.oksenate.gov because www.oksenate.gov
  sits behind a Sucuri challenge; Massachusetts reset connections from this computer on 2026-12-02 (check that GitHub's
  download still reaches it).

## January checks

- TX: does H435 "Placed on General State Calendar" reach the FTP history before the day?
- FL, NC: how soon after it's written does the calendar line reach our copy of the bill?
- MT: does "Scheduled for 2nd/3rd Reading" appear before the day, and does a postponement restamp it?
- MN House, AK, VT, TN, RI: how soon after it's written does the history line reach our data (journal-based lines may
  come late; LegiScan lines wait for getBill)?
- MO Senate: is cal.htm kept current in 2027?
- WY: does `scheduledActions` fill in, and what's on /chamberDisplay?
- HI: do capitol.py's status pages carry the notice lines?
- IN, IA, MD, NM, NV, OK, ND, DE: posting time of the first edition.
