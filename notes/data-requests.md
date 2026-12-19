# Requests to legislatures for data access

The record of what the owner has sent and what came back. Drafts are in the owner's doc "Data access requests"
(https://claude.ai/artifact/XyshYW6BoGieok9297Za9g). Check here before saying a request wasn't sent; when the owner
mentions sending one, add it here the same day. (Filled in 2026-11-30 from the session transcripts: the owner's own messages of 2026-11-24 say which were sent.) An answer's terms go in that state's NOTES.md too.

| State | To | Asked for | Sent | Answer |
|---|---|---|---|---|
| Arizona | webmaster@azleg.gov (contact form) | apps.azleg.gov bill data, 1 request / 10 s | 2026-11-24 | 2026-11-24: "This should be fine." (states/az/NOTES.md) |
| Arizona (2nd) | webmaster@azleg.gov, a reply to the 2026-11-24 thread | www.azleg.gov agendas, staff summaries and bill texts at 1 request / 10 s instead of robots.txt's 120 s | 2026-12-01 | 2026-12-01: the webmaster offered the Legislature\'s web service (www.azleg.gov/xml/legservice.asmx, username and password); the owner replied yes the same day, asking for credentials (states/az/NOTES.md). 2026-12-05: credentials received (kept in ~/.azleg_service and the GitHub secrets AZLEG_USER / AZLEG_PASSWORD); the site's agendas, members and committee chairs now come from the service at 10 s a request. The pace question (bulk calls during session hours; /legtext/ documents faster than 120 s) is still unanswered |
| Illinois | the General Assembly's Webmaster | roll calls; a faster rate | 2026-11-24 | 2026-11-24: use ftp.ilga.gov only, once a day, no faster rate (states/il/NOTES.md) |
| Illinois (follow-up) | the General Assembly's Webmaster (a reply in the 2026-11-24 thread) | committee hearings with their ids on ftp.ilga.gov, or permission to read the hearing pages for posted hearings at the 10-second crawl delay (for witness-slip links; www.ilga.gov answered "Automated Request Blocked" 2026-12-03). Subject: "Permission to read committee hearing IDs (statebilltracker.org)" | 2026-12-03 | 2026-12-07: no; the original answer stands (ftp.ilga.gov only, refreshed once a day); they "may add additional information to the FTP site" next year and are exploring better access for automated processes. Witness-slip ids stay from Open States' events; look at the FTP site again in mid-2027 |
| Georgia | LegCounsel@legis.ga.gov (Office of Legislative Counsel, asked to forward to the website's staff) | permission and a key for www.legis.ga.gov/api/meetings (upcoming meetings, every couple of hours), or the Senate's committee schedule in another form. Subject: "Permission to use the committee meeting schedule (statebilltracker.org)" | 2026-12-03; follow-up 2026-12-16 (the owner, in the thread: forward to the website's staff or say who to ask) | none yet |
| Tennessee | Vinay Dattu, Director, Office of Legislative Information Systems | bill status pages and the weekly committee schedule (wapp.capitol.tn.gov) | 2026-11-24 (the owner confirmed the day 2026-12-02); follow-up 2026-12-14 (before the January session; offered a data file or feed instead) | none recorded |
| Tennessee (follow-up) | Vinay Dattu (a reply in the first request's thread) | also the House and Senate Journal pages printing the governor's veto messages, once each | 2026-12-02 | |
| Utah | le.utah.gov (OLRGC), probably through the site's "Contact the Webmaster" form (not in the Gmail Sent folder, checked 2026-12-06) | floor roll calls (svotes.jsp) or an API/bulk file | 2026-11-24 (with Illinois and Arizona) | none recorded; the owner (2026-12-06): no follow-up through the form; check again about 2026-12-13 |
| Rhode Island | publicinfo@rilegislature.gov (Legislative Press and Public Information Bureau), for Nicholas Budano, Legislative Data Systems | status.rilegislature.gov bill status and agendas | 2026-11-30; follow-up 2026-12-14 (in the thread: before the January session; offered to use a data file or feed instead) | none yet |
| Rhode Island (Governor) | the contact form at governor.ri.gov/contact ("General Comments or Concerns") | post the veto transmittal letters on governor.ri.gov (now on files.constantcontact.com, robots refuses) | 2026-12-02 | |
| Oklahoma | Julia Ngo, IT Director, Legislative Service Bureau | bill status, summaries, agendas | 2026-11-24; follow-up 2026-12-14 (before the February session; offered a data file or feed instead) | none recorded. (Older texts 2015-2022 weren't in it: a follow-up could add them.) |
| D.C. | LIMS developer key sign-up | an API key | 2026-11-24 (first key); again 2026-11-30 | no email needed: a key issued for the public API is permission (the owner, 2026-11-24). The 2026-11-30 key replaced the first in ~/.dc_lims_key and DC_LIMS_KEY; both tested 200. D.C. built from LIMS since 2026-11-25; LegiScan downloads for D.C. stopped 2026-11-30 |
| Hawaii | the Senate IT help desk (GLPI ticket system; the owner was given a login 2026-11-24) | capitol.hawaii.gov bill records | 2026-11-24, filed as a ticket | 2026-12-01, Travis Morita: "You are welcome to use data.capitol.hawaii.gov for automated access and web scraping; it is actually our dedicated mirror and preferred location for that purpose", and a public REST API in beta, data.capitol.hawaii.gov/api (states/hi/NOTES.md) |
| West Virginia | webmaster@wvlegislature.gov, cc Drew Ross (Director, Office of Reference & Information); possibly the web developers | whether cloud servers (GitHub's) are blocked from wvlegislature.gov on purpose (refused since about 2026-11-23; home connections answer), and a way through or another source | 2026-11-30; follow-up 2026-12-16 (the owner, in the thread: still refused; deliberate? a way through or another source) | none yet |
| Maine | Casey Milligan, Legislative Information Office | LawMakerWeb bill status | 2026-11-24; follow-up 2026-12-14 (in the thread: before the session resumes in January; offered to use a data file or feed instead); 2026-12-17 to Suzanne Gresser, Executive Director (suzanne.gresser@legislature.maine.gov, the LIO is a division of her office), Casey Milligan copied: "Permission to read LawMakerWeb bill status (statebilltracker.org)", one request a second for changed bills, or a data file or feed | none recorded |
| Vermont | IT@leg.state.vt.us | an API key | 2026-11-24 | 2026-11-30: the owner has the key (legislature.vermont.gov/api/v1/, "Authorization: Bearer <key>"; ~/.vt_api_key, secret VT_API_KEY). Terms, if any came with it: states/vt/NOTES.md |
| South Carolina | the Legislative Services Agency's website form (scstatehouse.gov/contact.php, "send us a message") | permission to keep reading roll calls (/votehistory, newly disallowed in robots.txt), new ones only, a request every few seconds | 2026-12-01 (the owner, through the form) | none yet: follow up about Dec 15. Since 2026-12-06 the roll calls come from the House and Senate Journals (not barred; states/sc/NOTES.md); the request still matters for the absences the journals don't give (excused vs not voting) and as a check |
| South Carolina | lsa@scstatehouse.gov (the Legislative Services Agency's address, from its bill-tracking sign-in page), asking that it reach Jon Postiglione, Chief of Technology | a follow-up to the 2026-12-01 form: (1) a data feed or API for bills, actions, roll calls and committee votes, or else permission to read new roll calls on /votehistory again (a request every few seconds, named statebilltracker.org); (2) whether a small paid tier for organizations (alerts, exports, team lists; the free site stays free) fits the disclaimer's "personal, not commercial, uses", the Legislature credited | 2026-12-18 (the owner, by email) | none yet. (Their personal bill-tracking accounts, scstatehouse.gov/listtracking, give PDFs and email notices only: nothing for programs; not used.) |
| Alabama | websupport@al-legislature.gov (alaleg.gov's Support page) | access for a program to alaleg.gov/graphql (403 since the new site, 2026-12-02), or another feed of bill status, history, roll calls, members and agendas | sent 2026-12-02 by the owner (text below); follow-up 2026-12-16 (the owner, a reply in the thread: data not updated since Dec 2, ask before 2027 prefiling; a phone call to the Legislative Services Agency's IT staff suggested) | none yet |
| Florida (House) | OfficeofTheClerk@flhouse.gov (the Clerk's Office page) | the House Journal pages printing the governor's veto messages (robots.txt bars loaddoc.aspx), once each | 2026-12-02 | |
| Indiana | apitoken.request@iga.in.gov | an API token | 2026-11-01 | key received (api-keys-status memory) |
| Virginia | lis@dlas.virginia.gov (LIS API) | an API key for statebilltracker.org, saying the terms mention personal, non-commercial use (floor calendars; veto explanations after the reconvened session) | 2026-12-02 (not sent 2026-11-22, when the owner chose likely floor votes instead) | 2026-12-02 9:00 ET: automatic acknowledgment only (DLAS Information Services, 804-786-9631); a reply promised by the next business day. Follow-up 2026-12-16 (the owner, a reply to the acknowledgment: anything more needed; the session starts January 13) |
| Kentucky | the Legislature's contact form (legislature.ky.gov/Pages/contactus.aspx), asking staff to forward it to the LRC Business Office or whoever handles KRS 61.874 agreements | a commercial-use agreement for Pro (the certified statement, contract and fee; whether it covers reading apps.legislature.ky.gov/record/ at one request a second, or a data file instead). Subject: "Permission for commercial use of legislative records under KRS 61.874 (statebilltracker.org)" | 2026-12-17 | none yet; if nothing by about 2027-01-05, call the LRC, 502-564-8100 |
| North Carolina | | | not sent: the owner chose not to write (2026-11-01) | |
| Iowa | | | not sent: the owner chose not to write (2026-11-14) | |
| New York City Council | the token form at council.nyc.gov/legislation/api | a Legistar Web API token (webapi.legistar.com/v1/nyc/: matters, histories, votes) | 2026-12-17 | 2026-12-17: the owner has the key. 2026-12-18: requests must now send the User-Agent "GovMeetingsLegistarAPI" (Granicus's, replacing the registered app name). Terms in the email: the token as ?token=, and a User-Agent header of "https://statebilltracker.org/" on every request. That exact header is turned away by the API's firewall (Akamai "Access Denied", 403, even for Seattle's open data), so requests say "statebilltracker.org", which works (checked 2026-12-17). Key in ~/.nyc_council_api_key and the GitHub secret NYC_COUNCIL_KEY. |
| Open States (Plural) | contact@openstates.org | for Pro: (1) confirm the public-domain bulk session files may be used in a paid service; (2) a stable way to find each session's newest file (the lists now need a login), or permission to fetch the list with the owner's account daily; (3) the Commercial API's price for ~100-300 requests a day in 3-4 states (TN, RI, OK same-day). Subject: "Permission to use bulk data in a paid service, and Commercial API pricing (statebilltracker.org)" | 2026-12-19 | none yet |

## Drafts not yet in the doc

**Alabama (sent 2026-12-02 by the owner, from statebilltracker@gmail.com).** To websupport@al-legislature.gov. Subject: Automated access to alaleg.gov/graphql for a free, nonpartisan bill tracker

> Hello,
>
> I run statebilltracker.org, a free, nonpartisan site that helps people follow bills in every state legislature and
> contact their legislators. Since November, Alabama's pages on it have been built from ALISON's GraphQL endpoint: the same
> queries the website's own pages send, one request at a time, a second apart, identified as statebilltracker.org.
>
> With the new alaleg.gov site (congratulations on the launch), the old address redirects to https://alaleg.gov/graphql,
> which answers 403 to our requests. Is there an address or a key we may use for automated access, or another feed of
> bill status, histories, roll calls, members and committee agendas? We only need bills that changed, and we're glad to
> keep to any rate or hours you prefer.
>
> Thank you,
> [your name]
> statebilltracker.org · statebilltracker@gmail.com

## Drafts not yet sent

(Subjects say what's asked, "Permission to ..." (the owner, 2026-12-02).)

(2026-12-02, for governors' veto messages: notes/veto-reasons-survey.md. Addresses in brackets weren't found or checked;
look them up before sending. Colorado needs no request, only the owner's decision on content.leg.colorado.gov's journals.)

**Florida House: the House Clerk's Office (sent 2026-12-02 by the owner).** To: OfficeofTheClerk@flhouse.gov. Subject: Reading
veto messages in the House Journal for a free, nonpartisan bill tracker

> Hello,
>
> I run statebilltracker.org, a free, nonpartisan bill tracker that shows each bill's status and, for vetoed bills, the
> governor's message explaining the veto. For Senate bills we read the letters in the Senate Journal. For House bills
> (about ten a year) they appear in the House Journal, but flhouse.gov's robots.txt asks programs not to read the journal
> files (loaddoc.aspx), so we haven't. May we download the House Journal pages that print the governor's veto messages,
> once each, slowly and identified as statebilltracker.org? Or is there another place the House publishes them?
>
> Thank you,
> [your name]
> statebilltracker.org · statebilltracker@gmail.com

**Texas: the Legislative Reference Library.** To: LRL.service@lrl.texas.gov ("Ask a librarian" on lrl.texas.gov). Not sent: the owner made 2023's 21 files a one-time exception (2026-12-02); keep for future sessions. Subject:
Permission to download veto proclamations (statebilltracker.org)

(2026-12-02: the 21 files of 2023 were read once with the owner's one-time exception, states/tx/NOTES.md; if sent, ask
about future sessions' post-session House vetoes and mention the 21 already read.)

> Hello,
>
> I run statebilltracker.org, a free, nonpartisan bill tracker that shows, for each vetoed bill, the governor's stated
> reasons. For 2023 we have every veto message except the 21 House bills vetoed after the regular session ended. Your
> vetoes database links each proclamation as a scan (for example /scanned/vetoes/88/HB2629.pdf), but your robots.txt asks
> programs not to download PDFs, so we haven't. Would it be all right for us to download those 21 files once, slowly and
> identified as statebilltracker.org (and, in future sessions, the House bills vetoed after adjournment)?
>
> Thank you,
> [your name]
> statebilltracker.org · statebilltracker@gmail.com

**Rhode Island: the Governor's Office (sent 2026-12-02 by the owner, through the contact form).** To: the contact form at governor.ri.gov/contact (no general email published; the site refuses programs); 82 Smith Street, Providence, RI 02903, (401) 222-2080. Subject:
Permission to use Governor McKee's veto letters (statebilltracker.org)

> Hello,
>
> I run statebilltracker.org, a free, nonpartisan bill tracker that shows, for each vetoed bill, the governor's message
> explaining the veto. Governor McKee's press releases link the "transmittal with disapproval" letters, but they are hosted
> on files.constantcontact.com, which asks automated programs not to read its files, so our site can't include them.
> Would the office consider posting the transmittal letters on governor.ri.gov, as its "Legislative Transmittal Messages"
> page did for 2021? We would read each one once, identified as statebilltracker.org.
>
> Thank you,
> [your name]
> statebilltracker.org · statebilltracker@gmail.com

**Tennessee: a follow-up to the Office of Legislative Information Services (sent 2026-12-02 by the owner, in the first request's thread)** (the same address as the request of about
2026-11-24, which has no answer recorded). Subject: Permission to read veto messages in the House and Senate Journals (statebilltracker.org)

> Hello again,
>
> Following up on my earlier note about statebilltracker.org, a free, nonpartisan bill tracker: besides bill status and the
> committee schedule, we'd like to show the governor's veto messages (two so far: SB 455 of 2025 and HB 1882 of 2026),
> which are printed in the House and Senate Journals on capitol.tn.gov. Its robots.txt asks programs not to read the site,
> so we haven't. May we read the journal pages that print veto messages, once each, slowly and identified as
> statebilltracker.org?
>
> Thank you,
> [your name]
> statebilltracker.org · statebilltracker@gmail.com
