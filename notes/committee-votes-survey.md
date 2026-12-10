# Committee votes by member: survey of the states without them (2026-12-02)

How each committee member voted on a bill (notes/todo.md "During sessions" item 6: "Committee votes by member where
published (20 states lack them)"). Research only: nothing is built. The format follows notes/floor-calendars-survey.md.

**What the site does with them today.** A record's `votes` entry `[house, "C", committee, day, yes, no, [[member, code],
...]]` (ARCHITECTURE.md, Converting) is a committee vote. It is shown in the bill panel's History, counted in committee pass
rates and step odds, and used on legislators' pages ("Their numbers", how they voted). A committee vote with no names
(Illinois, Delaware, Congress, most of Texas) shows its tally, but the page can't say how a member voted. Kind "R" is a
committee report's signatures (AK, WA, ME), shown in History and never counted as a vote.

**How this was checked.** Coverage comes from the live site's data, as measured for the coverage page on 2026-12-01
(artifact 2zaBRMjgXLDch13k6ghsWR, "Committee votes by member": committee votes this session, and the share of split ones,
those not unanimous, that name members). Sources were checked against each state's NOTES.md and our downloaded data. Live
requests used the User-Agent "statebilltracker.org (a free, nonpartisan bill tracker)" (Indiana's API: "iga-api-client-..."),
a few per state, 2 s or more apart, plus the state's crawl delay (gc.nh.gov 11 s, legislature.vermont.gov 30 s,
apps.azleg.gov 10 s). robots.txt was read first, and no barred path was fetched. www.cga.ct.gov (TLS) and www.legis.ga.gov
(no DNS) couldn't be reached from this computer. Anything not checked is marked "unverified".

## Headline

- **Have them now (26 jurisdictions, 90% or more of split committee votes named):** NY, CA, CO, HI, IA, MD, MA, MI, MO, MT,
  NE, NV, NJ, NM, ND, OH, OK, OR, PA, RI, SD, TN, UT, VA, WI, WY. Louisiana's House is at 90% (2026 only; below).
- **Partly (2):** Florida 40% (2026's House committees are tallies only), Texas 7% (House only, from HRO's floor reports;
  the House committees' minutes, built 2026-12-02, name every House record vote once downloaded; the Senate's minutes give
  tallies only).
- **Committees don't take roll calls; their reports' signatures are shown instead (3):** Alaska, Washington, Maine. Nothing
  more is published, and nothing is missing.
- **Surveyed: 20 without (AL, AZ, AR, CT, DC, DE, GA, ID, IL, IN, KS, KY, MN, MS, NH, NC, SC, VT, WV, Congress), plus
  FL, TX and LA's gaps.**
  - **Doable from allowed sources (5):** **Arizona** (S, under the webmaster's permission: every committee action is a roll
    call, one request a bill), **Idaho** (M, committee minutes PDFs), **Congress** (Senate report text M, House vote PDFs L),
    **Minnesota** (M, House minutes; few roll calls), **Connecticut** (M-L, unverified: its server refused this computer;
    committees always vote by roll call). Louisiana only needs its 2026 download to finish (S).
  - **Need the owner's decision or a request (6):** **Texas** (committee minutes on capitol.texas.gov /tlodocs/, the same
    robots.txt case question as the floor calendars), **Florida** House (robots bars loaddoc.aspx; ask the House Clerk),
    **Indiana** (the API lists vote sheets, but the PDFs are on iga.in.gov, which serves programs a script page: ask IGA),
    **DC** (decided and built 2026-12-02: the committee reports the LIMS API links, read under the owner's decision),
    **Illinois** (the webmaster: FTP only, no roll calls), **Kansas** (minutes behind a Cloudflare challenge, and
    committees seldom take roll calls).
  - **Not published by name (11):** AL, AR, DE, GA (likely), MS, NC, SC, VT, WV (committees act by voice or by signed report,
    with no names), and NH and KY (names only on handwritten sheets in scans). These aren't gaps.
- **Cheap tallies, no names (S):** New Hampshire's Docket already carries "Vote 18-0" on every committee report (1,398 lines
  in 2025, unread); Vermont's calendar PDFs print "(Committee Vote: 5-3-1)"; Arizona's tallies are in the bill detail we
  already download. Tallies improve the pass-rate counts and History, not "Their numbers".

## Table

"Effort": S = already downloaded, or one simple JSON source; M = a new HTML/PDF reader; L = scans, many formats, or
permission needed first. "Votes/session" is a rough count of committee votes on bills.

| ST | Now | Source of names | Format | robots.txt | Votes → bill, member | Already downloaded? | Years | Effort | Value |
|---|---|---|---|---|---|---|---|---|---|
| AZ | **built 2026-12-02** (tallies now; names as the backfill runs) | apps.azleg.gov/api/BillStatusStandingAction/?billStatusId=&lt;BillId&gt;&committeeId=&lt;any&gt;&includeVotes=true | JSON | apps.azleg.gov "Disallow: /", but the webmaster's permission (2026-11-24) covers votes | every committee action, Ayes/Nays and `Votes[]` (LegislatorId, Party, Y/N); match by committee and ReportDate (ActionID is 0) | tallies yes (verbose detail's `StandingCommittee`, unread); names no | 2025-26 confirmed | S (+1 request a bill, 10 s) | high: every committee action is a roll call, about 2,000 bills a year |
| TX | **built 2026-12-02** (House; names as the first copy downloads, about two days); Senate tallies only | TLO committee minutes, capitol.texas.gov/tlodocs/89R/minutes/html/C&lt;code&gt;&lt;date&gt;.HTM, listed by /Committees/MeetingsByCmte.aspx | HTML | "Disallow: /TLODOCS/" (capitals; files at lower-case /tlodocs/): the owner approved 2026-12-02 | House: every record vote by name ("Ayes: Representatives ...; ... (10). Nays: ... Absent: ..."), matched to the history's committee and tally; Senate minutes give tallies only | yes (states/tx/minutes.py) | 89R, 88R | M | high: House, every reported bill |
| FL | **House built 2026-12-10** (third pass, below); was 40% | House vote documents via flhouse.gov loaddoc.aspx (unverified) | PDF | "Disallow: /Sections/Documents/loaddoc.aspx" | committee, day, tally | Senate PDFs and Open States yes; 2026 House tallies only | House 2024-25 named (Open States) | blocked: ask the House Clerk | high: about 1,000 House committee votes in 2026 |
| US | tallies | House: Congress.gov meeting details' "Committee Recorded Vote" PDFs (CRPT-119-JU00-Vote001-...pdf); Senate: reports' roll-call sections on govinfo (CRPT-119srpt*) | PDF (varies; Judiciary's are scans); HTML text | docs.house.gov: none; govinfo bars only /core/, /profiles/ | House votes named "RC #1 - Vote on ... Amendment ... to HR 1071" (mostly amendments); Senate per bill in report text | House meeting details yes (meetings.py), vote PDFs no | 119th | Senate M (built 2026-12-02: 224 roll calls, 222 named); House: built 2026-12-02 from the House reports' text tables (H. Rept.: 100 named of 1,545 tallies; pictures not read) | national; many House votes are on amendments |
| ID | **built 2026-12-02** (roll calls from the minutes, all named) | /wp-content/uploads/sessioninfo/&lt;year&gt;/standingcommittees/&lt;CODE&gt;min.pdf (one cumulative file per committee) | PDF text | allowed (bars /wp-admin/, "/*/action~*/") | bill and motion in the paragraph; surnames to the roster; substitute motions ("HOLD H 7") turned for/against | committee pages yes, minutes no | per year (2025 checked) | M | moderate: House Judiciary 2025, 18 roll calls of 129 motions (the contested bills) |
| CT | **built 2026-12-10** (third pass, below) | www.cga.ct.gov/2025/TS/H/PDF/2025HB-07227-R00JUD-CV189-TS.PDF: committee vote tally sheets named by bill, committee code and the committee's own vote number (CV189) | PDF | /&lt;year&gt;/ allowed, "Disallow: /asp/cgabillstatus/" (NOTES) | the CV number is listed only on the barred bill status page; Open States' 2025 records carry no CT committee votes (HB 7227 checked) | no | 2025 seen (in search results) | M-L, after a probe from GitHub (needs a pushed branch) | moderate: committees vote by roll call on every Joint Favorable report |
| IN | none | the API's `committee-votesheet` per version -> /&lt;year&gt;/votesheets/&lt;HB1001.01.INTR.12&gt;?format=pdf -> iga.in.gov/pdf-documents/... | PDF (content unverified) | API under key terms; iga.in.gov answers programs with a script page | one sheet per bill version | listing in version records; PDFs no | 2026 seen | M after access | moderate (17th); ask IGA |
| DC | built 2026-12-02 (states/dc/reports.py) | LIMS `committeeMarkup[].committeeReport`: lims.dccouncil.gov/downloads/LIMS/&lt;id&gt;/Committee_Report/&lt;B26-0164&gt;-Committee_Report1.pdf | PDF (pdftotext) | lims.dccouncil.gov "Disallow: /"; the owner's decision of 2026-12-02 covers the reports the API links | the report's "Committee Action" section: every member's vote on the print and report, as YES/NO/PRESENT/ABSENT lists or a sentence (Committee of the Whole) | links yes (LegislationDetails); PDFs on GitHub, each once | P25-26 | M | 3-5 member committees and the 13-member Committee of the Whole; mostly unanimous, absences named |
| LA | **done 2026-12-02**: House 93%, Senate's roll calls 100% (2026) | CommitteeVote.aspx?moi=&lt;n&gt; from bill pages | HTML | no robots.txt | already read into cvotes/ | yes | 2026 only (2025 pages have none) | S (let it finish) | the Senate reports "Without Objection": not published |
| MN | **House built 2026-12-02** (minutes); Senate none | www.house.mn.gov/Committees/minutes/&lt;comm&gt;/&lt;id&gt;; Senate unverified | HTML | "Disallow: /Fiscal2/" only | roll calls only on request, names in the text (unverified) | no | 2023+ | M | low: mostly voice votes |
| IL | tallies | www.ilga.gov only | - | the webmaster (2026-11-24): ftp.ilga.gov only, no roll calls | - | tallies yes | - | blocked | high (6th; about 4,750 committee votes a session) |
| KS | none | committee minutes on kslegislature.gov /li/ | PDF behind a Cloudflare challenge | no robots.txt; the challenge turns programs away | committees don't take roll calls (fetch.py) | no | - | blocked, low | not published in practice |
| NH | **tallies built 2026-12-02** (no names) | names only in the Secretary of State's scanned committee files, gc.nh.gov/BillHistory/SofS_Archives/&lt;yr&gt;/house/HB10H.pdf (517 pages) | scans (sheets appear handwritten; unverified) | "Crawl-delay: 11" | tallies in the Docket: "Ought to Pass ... Vote 5-0", "(Vote 18-0; RC)" | Docket yes (tallies unread) | 2023+ | tallies S; names L | names not published as data |
| VT | **tallies built 2026-12-02** (no names) | none; calendar PDFs print "(Committee Vote: 5-3-1)" | PDF text | "Crawl-delay: 30"; /Documents/ allowed | tallies per bill | no | - | tallies S-M | not published (API has floor tallies only) |
| KY | none | LRC daily scans, /record/26rs/committee_votes_House.html -> house_votes/&lt;day&gt;_comm_votes.pdf | 300 dpi scans, hand-circled votes, handwritten totals | none (404) | printed names readable; votes and totals not reliably | no | 2024-26 | L (looked into 2026-11-22, left out) | names exist but can't be read reliably |
| DE | tallies | none: /json/CommitteeDetail/GetCommitteeReportDetail has counts only | JSON | none (302 to /404) | favorable / on its merits / unfavorable counts | yes | - | - | not published (members sign the report; the signatures aren't online) |
| AL | none | none: ALISON's committee lines carry no roll call or tally | GraphQL JSON | no robots.txt | - | yes (history.json) | - | - | not published (reported favorably or not at all) |
| AR | none | only interim-meeting minutes, as PDF exhibits | PDF | "Allow: /" | - | no | - | - | not published for session votes |
| GA | **not published** (checked 2026-12-02) | House Daily Report "Committee Actions": each reported bill's "Committee Action: Do Pass" (or "Do Pass by Committee Substitute"), no tally, no names (LD24 of 2026 read); Senate minutes unverified | PDF text | no robots.txt (www.legis.ga.gov answered this computer on 2026-12-02) | - | Daily Report yes (summaries only) | - | - | not published |
| MS | none | none found | - | not checked | - | - | - | - | not published (voice) |
| NC | none | committee document sites (JavaScript-loaded folders); minutes unverified | PDF (unverified) | "Disallow: /WHPTest/", "/Ethics/", "Crawl-delay: 2" | rare roll calls in minutes text | committee ids yes | - | L | not published in practice (voice) |
| SC | none | none: committee pages have meeting videos only | - | bars /votehistory, /pdfvotehistory.php (floor) | - | no | - | - | not published |
| WV | none | /legisdocs/&lt;year&gt;/committee/minutes/*.pdf | PDF text | allowed | every action "On motion of ... reported the bill"; no names | no | - | - | not published (voice) |
| AK, WA, ME | reports | committees don't take roll calls; report signatures already shown (kind "R") | - | - | - | yes | - | done | not published beyond signatures |

## Per state

Numbers in headings are the state's population rank among the 50 states.

### Texas (2)
House committee votes are named today only from the House Research Organization's Daily Floor Reports (states/tx/hro.py):
bills that reached a second-reading calendar, and only the nays, present and absent (a unanimous vote names nobody); 7% of
split votes. Both houses' committee minutes are on TLO, listed by capitol.texas.gov/Committees/MeetingsByCmte.aspx?Leg=89&
Chamber=S&CmteCode=C570 (allowed; 84 minutes links for Senate State Affairs alone), with files at
/tlodocs/89R/minutes/html/C5702026091509001.HTM (and /pdf/). robots.txt says "Disallow: /TLODOCS/" in capitals; as with the
floor calendars, a strict reading allows lower-case /tlodocs/ but the intent looks like a ban. No file was fetched, so the
format is unverified (Texas committees take record votes when reporting a bill; the minutes are expected to list them by
name). The FTP (ftp.legis.state.tx.us/bills/89R/) has no minutes; senate.texas.gov's committee pages link only to TLO; house.texas.gov
bars ClaudeBot. **M, high value, after the owner decides on /tlodocs/** (one decision covers calendars and minutes).

### Florida (3)
Senate committees are named from the Senate's vote PDFs (flsenate.gov /Session/, allowed), and the House's 2024-25 from
Open States. 2026's House committee votes in Open States are tallies only (1,032 records, e.g. HB 6011 "Favorable (State
Affairs Committee)" 21-0-5). The House's own vote documents appear to be served through loaddoc.aspx (unverified), which
robots.txt bars ("Disallow: /Sections/Documents/loaddoc.aspx"; also "Disallow: /Sections/Bills/bills.aspx"). Routes: ask the
House Clerk (the request drafted for Florida, states/fl/NOTES.md, could add committee votes), or see whether Open States'
2027 House records come back named (unverified). **Blocked; high value.**

### Illinois (6)
Committees take roll calls, but they're only on www.ilga.gov. The webmaster's answer of 2026-11-24 (states/il/NOTES.md):
ftp.ilga.gov only, no roll calls. Tallies from the histories are shown already (about 4,750 committee votes, 0% named; floor
votes are tallies too). **Blocked; ask again only together with floor roll calls.**

### Georgia (8)
No request was made (www.legis.ga.gov doesn't resolve here). Our data has floor votes only. The House Daily Report, which
daily.py already reads through the state-ga-relay, has a "Committee Actions" section; whether it gives tallies or names is
unverified (only its summaries are kept). **Likely not published; look at one relayed Daily Report to settle it.**

### North Carolina (9)
Committees vote by voice almost always, and histories carry no tallies. Each committee's documents site
(/Committees/CommitteeInfo/HouseStanding/225, RSS /Documents/RSS/<id>/; ids already in data/nc/<year>/committees.json) loads
its folders by JavaScript, so whether minutes are posted is unverified. robots.txt allows /Committees/ ("Crawl-delay: 2").
**Not published in practice; L if minutes turn up.**

### Indiana (17)
The API we use lists a `committee-votesheet` on each bill version (/<year>/votesheets/HB1001.01.INTR.12?format=pdf), but the
PDF redirects to iga.in.gov/pdf-documents/..., which answers programs with its JavaScript page, as for floor roll calls
(floor votes are 52% named today, from Open States). Meeting minutes were empty in every 2026 meeting checked (three in
January, both houses). Whether the vote sheets name members is unverified. **Ask IGA (apitoken.request@iga.in.gov) for the
vote sheets and roll calls through the API; M after that.**

### Arizona (14)
**The best next step.** One request per bill, apps.azleg.gov/api/BillStatusStandingAction/?billStatusId=<BillId>&committeeId=
<any>&includeVotes=true, returns every committee action with each member's vote, party and LegislatorId (HB 2090 of 2026:
Ways & Means 8-1 with 9 names, Finance 6-0 with 7, Rules 7-0 with 8). `committeeId` seems ignored (one call gave all four
actions); BillStatusCommitteeAction answers 404. Committee actions carry BillStatusActionID 0, so match them to the history
by committee and ReportDate. apps.azleg.gov's robots.txt is "Disallow: /", but the webmaster's permission of 2026-11-24
covers "bill status, actions, votes and members" at one request every 10 seconds (states/az/NOTES.md). The verbose bill
detail fetch_azleg.py already saves carries the tallies (`StandingCommittee`), unread. Arizona's committees take a roll call
on every action. **S: one more call in fetch_azleg.py's read_bill() for bills with a committee tally above 0, plus
azleg_source.py turning them into kind "C" votes.**
**Built 2026-12-02** (states/az/NOTES.md, "Committee votes by member"): every tallied committee action is a vote with its
result; names fill in as fetch_azleg.py reads each bill's roll calls (about 2,000 requests, several runs). Open States'
2023-24 records have no committee votes (2023 and 2024 checked: every vote a floor passage or the Committee of the Whole's
uncounted "do pass"); 2023-24's come from apps.azleg.gov too, merged into the Open States records (built 2026-12-02,
"Second pass" below).

### Minnesota (22)
House committee minutes are HTML (www.house.mn.gov/Committees/minutes/<comm>/<id>; robots.txt "Disallow: /Fiscal2/" only).
In two meetings of Children and Families Finance and Policy (33 meetings in 2025-26), every motion "PREVAILED" by voice.
Roll calls happen only when a member asks; their format and frequency are unverified. The Senate's minutes weren't checked.
**M, low value.**

### South Carolina (23), Alabama (24), Mississippi (35), West Virginia (39), Arkansas (33)
Not published. SC: "Committee report: Favorable", no tallies; committee pages have only videos (robots.txt bars
/votehistory and /pdfvotehistory.php, which are floor roll calls). AL: ALISON's committee lines carry no roll call or
tally (0 of 3,497 in 2026); committees report favorably or not at all. MS: no tallies, voice votes. WV: Senate Judiciary's
minutes (www.wvlegislature.gov/legisdocs/2026/committee/minutes/, allowed) record every action as "On motion of Senator X,
the committee reported the bill"; House committees post agendas only. AR: committee pages attach minutes only for interim
meetings (Senate Education, June 2025 to August 2026); "Do Pass" lines have no tally.

### Kentucky (26)
Looked into 2026-11-22 (states/ky/NOTES.md): the LRC's daily committee-vote PDFs are 300 dpi scans of report forms with
hand-circled votes and handwritten totals; a prototype got 40 of 42 members right and no total could be read to check a
sheet. **Not published in a readable form; left out until LRC publishes tallies as text.**

### Connecticut (29)
Committees vote by roll call on every Joint Favorable report. Tally sheets are PDFs under www.cga.ct.gov/<year>/TS/
(allowed per states/ct/NOTES.md), but their file names carry a vote number that can only be found on the bill-status page,
which robots.txt bars ("Disallow: /asp/cgabillstatus/"), as for the floor vote sheets NOTES already set aside. The FTP CSVs
have "Joint Favorable" lines with no tally. www.cga.ct.gov refused every connection from this computer on 2026-12-02.
**Unverified; check from GitHub whether a listing or an allowed index names the sheets. M-L.**

### Kansas (34)
states/ks/fetch.py: "committees don't take roll calls". The API has no minutes, and the website's committee documents
(/li/b2025_26/committees/ctte_h_jud_1/documents/) answered a Cloudflare "Just a moment..." challenge. **Not published in
practice; blocked if it ever matters.**

### Idaho (38)
Each committee's minutes for a session are one cumulative text PDF, /wp-content/uploads/sessioninfo/<year>/standingcommittees/
<CODE>min.pdf (HJUDmin.pdf), linked from the committee page fetch.py already reads ("Not downloaded: committee minutes").
robots.txt bars only /wp-admin/ and the calendar's action~ paths. House Judiciary 2025: 63 pages, 129 motions, 18 roll calls
("Motion carried by a vote of 12 AYE, 2 NAY, 1 Absent/Excused. Voting in favor of the motion: Reps. Alfieri, Scott, ...
Voting in opposition: Reps. Gannon, Mathias."), 67 voice votes, and occasional "requested to be recorded as voting NAY".
Names are surnames, matched to the committee roster; a substitute motion ("HOLD H 7") is a vote against the bill. **M; roll
calls cover the contested bills, which matter most.**
**Built 2026-12-02** (states/id/NOTES.md): 2025's two test committees 22 votes, 2026's six 42, all named.

### New Hampshire (41)
Tallies only. The Docket we download writes them on each committee report ("Ought to Pass ... Vote 5-0; CC", "(Vote 18-0;
RC)"): 1,398 in 2025, unread. The public SQL tables have floor roll calls only. Names exist only in the Secretary of
State's scanned committee files (gc.nh.gov/BillHistory/SofS_Archives/2025/house/HB10H.pdf, 517 pages; the voting sheets look
handwritten, unverified). **Tallies S (no new download); names not published as data.**

### Delaware (45)
Committees release a bill when most members sign the report. legis.delaware.gov's committee report detail
(/json/CommitteeDetail/GetCommitteeReportDetail) gives counts only (HB 134: 11 members, 7 on its merits), which we already
show as tallies. **Not published by name.**

### Vermont (49)
The Legislature's API (bill/list, bill/id) has floor tallies only, and no committee votes in any of 1,288 saved 2025-26
bills. The calendar PDFs print each report's tally, "(Committee Vote: 5-3-1)" (legislature.vermont.gov/Documents/2026/Docs/
CALENDAR/hc260212.pdf; "Crawl-delay: 30", /Documents/ allowed). **Names not published; tallies S-M** (the same PDFs the floor
calendar survey suggests).

### District of Columbia
LIMS keeps no committee votes. Each mark-up's committee report is linked in LegislationDetails (already downloaded), at
lims.dccouncil.gov/downloads/LIMS/<id>/Committee_Report/<B26-0164>-Committee_Report1.pdf. The host's robots.txt is
"Disallow: /"; **the owner decided on 2026-12-02 ("Yes, read DC's committee reports as discussed.")** to read the reports
the API links, paced as the API. Checked that day on three reports (B26-0164, B25-0345, B26-0012) and then a sample of 56
across every committee: each report's "Committee Action" section names every member's vote on the committee print and
report. **Built** (states/dc/reports.py, states/dc/NOTES.md).

### Congress
Committee votes today are tallies from the House's markup lines. House: Congress.gov's meeting details (already read by
meetings.py) list "Committee Recorded Vote" PDFs (CRPT-119-JU00-Vote001-20250226.pdf), named "RC #1 - Vote on Scanlon
Amendment #2 to HR 1071 ANS"; formats vary by committee and some are scans; most are amendment votes. Committee reports on
govinfo print "Committee Votes" (Senate reports as text; House reports as text or as images). govinfo bars only /core/,
/profiles/ and its search; docs.house.gov has no robots.txt. **Senate reports M; House vote PDFs L (per-committee formats,
OCR for some).**

### Louisiana (25)
The House's committee votes are named from CommitteeVote.aspx?moi=<n> pages (no robots.txt), already read into cvotes/, but
only 2026's bill pages link them (2025's have floor votes only). The Senate's final committee actions are "Without
Objection", with no names: not published. **S: let 2026's cvotes finish; nothing more to add.**
**Done 2026-12-02:** 2026's pages were already all read (27 "considered but no motions made"); the converter now also keeps
failed motions to report and involuntary deferrals (turned round) with their result. Split votes named: House 168 of 181,
Senate 45 of 45 (states/la/NOTES.md).

### Alaska (48), Washington (13), Maine (42)
Committees don't take roll calls; members sign the report with their recommendation, and those signatures are shown (kind
"R"). Alaska's minutes record an occasional roll call on amendments (unverified). Nothing to build.

## Recommended order (biggest value first)

1. **Arizona** (14; S; permitted; a roll call on every committee action). The only large gap that can be filled now with
   no new decision.
2. **Texas** (2; M, after the owner's call on /tlodocs/; both houses, every reported bill). One decision also settles the
   floor calendars.
3. **Florida House** (3; ask the House Clerk, or wait for Open States' 2027 records). About 1,000 votes a session.
4. **Congress, Senate reports** (M), then the House vote PDFs (L, committee by committee, starting with text PDFs).
5. **Idaho** (38; M; minutes PDFs allowed and linked from pages already read; the contested bills' roll calls).
6. **Indiana** (17; ask IGA for the vote sheets, together with floor roll calls, which are only 52% named).
7. **Connecticut** (29; check from GitHub whether tally sheets can be found without the barred status page; M-L).
8. **Louisiana** (S; finish 2026's cvotes).
9. **Tallies without names, S:** New Hampshire's Docket (already downloaded), Arizona's (comes with item 1), Vermont's
   calendars. Better pass rates and History lines, not members' records.
10. **Minnesota** House minutes (M, low) and **DC** committee reports (M): both built 2026-12-02.

## For the owner: blocked or decisions

- **Texas:** may capitol.texas.gov/tlodocs/ be read? robots.txt says "Disallow: /TLODOCS/" in capitals; the files are
  lower-case. Same question as the floor calendars.
- **Florida:** the House's vote documents are behind loaddoc.aspx, which robots.txt bars. Ask the House Clerk?
- **Indiana:** vote sheets are listed by the API, but the PDFs are on iga.in.gov, which turns programs away. Ask IGA.
- **DC:** decided 2026-12-02: read the committee reports the LIMS API links (built).
- **Illinois:** blocked by the webmaster's answer (FTP only, no roll calls).
- **Kansas:** minutes behind a Cloudflare challenge, though committees rarely take roll calls; not worth asking.
- **Not published (no request would help):** AL, AR, DE, MS, NC, SC, VT, WV (no names recorded); NH and KY (names only on
  handwritten scans); GA likely (check one relayed Daily Report).

## Built 2026-12-02, and what's left

- Built (one commit each): **Arizona** (names, as fetch_azleg.py's backfill reads each bill's roll calls), **Louisiana**
  (failed motions and involuntary deferrals added; 2026 was already read), **Idaho** (minutes), **New Hampshire** and
  **Vermont** (tallies only).
- **Texas:** the owner approved reading the minutes (2026-12-02, states/tx/NOTES.md), but capitol.texas.gov refuses TLS
  from the owner's computer, so the minutes' format couldn't be read: build it against files fetched on GitHub's runners.
- **Congress, Senate reports:** built 2026-12-02 (states/us/committee_reports.py; states/us/NOTES.md): 447 of 451 reports
  of the 118th and 119th read once from govinfo; 224 roll calls on reporting a bill (118th 210, 119th 14), 222 named;
  most reports say voice vote, and Homeland Security's are most of the roll calls (169). House vote documents: all PDFs
  in a sample (24 of 24), not read.
- **Texas** (built 2026-12-02, after the owner's approval; states/tx/minutes.py, written against files fetched by branch
  runs on GitHub, since capitol.texas.gov refuses TLS from the owner's computer): the House committees' minutes name every
  record vote ("Ayes: Representatives ...; ... (10). Nays: None (0). ... Absent: ..."); the Senate's minutes give tallies
  only ("a record vote of 8 ayes, 2 nays, 0 present not voting, and 1 absent"), so the Senate stays at tallies. The first
  copy (595 House minutes of 2025, about 400 of 2023) takes about two days of runs at the site's pace (pages answer in
  10-12 seconds).
- **Congress, Senate reports:** not built. 153 Senate reports cite 119th bills (GovInfo's BILLSTATUS); three read
  (S. Rept. 119-12, 119-146, 119-161, all Commerce) say "by voice vote, ordered ... reported": roll calls are a minority
  (Judiciary, Finance, HSGAC print them). A reader of govinfo.gov/content/pkg/CRPT-119srpt<n>/html/ text is still M.
- **Minnesota House minutes:** built in the second pass (below).

### Second pass (2026-12-02)

- **Congress, House** (built; states/us/NOTES.md): the House committees' written reports (H. Rept., Rule XIII clause
  3(b)) print each record vote with names. 1,568 of about 1,630 reports on bills read from GovInfo; 721 print the tables
  as pictures (Energy and Commerce, Financial Services, Veterans' Affairs, Small Business, Education and Workforce: an
  OCR try on Financial Services' H. Rept. 119-792 was too noisy to add up), and Natural Resources and Veterans' Affairs
  mostly report by unanimous consent. Text tables on reporting a bill: Ways and Means (89 reports), Transportation and
  Infrastructure (21), Homeland Security (1). Named: 118th 52 of 748 House committee votes, 119th 47 of 797. The
  Congress.gov "Committee Recorded Vote" PDFs stay unread (mostly amendments; some scans).
- **Minnesota House** (built; states/mn/minutes.py, states/mn/NOTES.md): roll calls by name from the House
  committees' minutes, taken only when a member asks: 2025-26, 69 on a bill's own motion in 775 meetings (48 failed, the
  tied House), 2023-24 20 so far (names not tied to seats: no past member lists). The Senate gives tallies only.
- **Georgia**: not published (the Daily Report's "Committee Actions" say "Do Pass", no tally).
- **Connecticut**: not reachable from this computer; probing from GitHub needs a pushed branch, which this pass
  couldn't do (a probe script was written, not committed). The sheets are named by a committee vote number found only on
  the barred status page; Open States has no CT committee votes for 2025.
- **DC** (built 2026-12-02; states/dc/reports.py, states/dc/NOTES.md): the committee reports the LIMS API links, read on
  GitHub once each under the owner's decision of 2026-12-02; every member's vote on reporting the bill, by seat for current
  members. Hand-checked against 15 reports.
- **Arizona 2023-24**: built 2026-12-02 (states/az/NOTES.md, "Committee votes by member for 2023-24"): the BillId from
  the session's bill list (already read monthly), so one request a bill, and only for bills Open States shows past their
  readings: about 1,650 requests (4.6 hours), at most 300 a run on GitHub, merged into the Open States records by bill
  number.

### Third pass (2026-12-10)

- **Connecticut** (built; states/ct/tally.py): the tally sheets' index is the public FTP site, whose listing names every
  sheet (about 6,200 for 2022-26); no status page is needed (states/ct/NOTES.md).
- **Florida's House** (built; states/fl/house_votes.py): the House's committee vote pages (billvote.aspx), which
  robots.txt allows, read by their running numbers; no loaddoc.aspx (states/fl/NOTES.md).
- **Indiana**: still blocked. The API's vote sheet answers with a link to iga.in.gov/pdf-documents/, which gives programs
  a script page instead of the PDF. Ask IGA (apitoken.request@iga.in.gov).
- **Arizona 2023**: done. On the live site all 1,010 of 2023's committee votes with a no name the members, and the Dec 10
  download had none left to read.

## Checks still open

Settled 2026-12-02 (second pass):
- AZ: Open States' 2023-24 records have no committee votes, but apps.azleg.gov has them by name for earlier sessions too
  (SessionId 127 = 2023, 128 = 2024; SB 1001 of 2023: DPA 4-3, PFC 4-3, DP 9-6, C&P 5-3, each with every member's vote,
  Rules' C&P included; the W/D action carries none). Built 2026-12-02 (Second pass, above): the BillIds come from the
  bill list, so no status record is read, and the merge into convert.py's Open States path is by bill number.
- TX: built (above).
- GA: not published (table).
- MN: built for the House (below). The Senate's minutes (www.mnsenate.gov/schedule/hearing_minutes.html?hearing_id=,
  from /api/schedule/committee/biennium?cmte_id=) give tallies only ("There were 7 yes votes and 5 no votes", mostly on
  amendments); names only in Rule 12.10 "Report of vote in committee" PDFs the Legislative Reference Library files with
  the meeting (lrl.mn.gov/minutes/comm.aspx lists them): about 3 in all of 2026. Not built.
- CT: built 2026-12-10 (third pass, above). DC: built 2026-12-02 (above).
