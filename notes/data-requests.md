# Requests to legislatures for data access

The record of what the owner has sent and what came back. Drafts are in the owner's doc "Data access requests"
(https://claude.ai/artifact/XyshYW6BoGieok9297Za9g). Check here before saying a request wasn't sent; when the owner
mentions sending one, add it here the same day. (Filled in 2026-11-30 from the session transcripts: the owner's own messages of 2026-11-24 say which were sent.) An answer's terms go in that state's NOTES.md too.

| State | To | Asked for | Sent | Answer |
|---|---|---|---|---|
| Arizona | webmaster@azleg.gov (contact form) | apps.azleg.gov bill data, 1 request / 10 s | 2026-11-24 | 2026-11-24: "This should be fine." (states/az/NOTES.md) |
| Arizona (2nd) | webmaster@azleg.gov, a reply to the 2026-11-24 thread | www.azleg.gov agendas, staff summaries and bill texts at 1 request / 10 s instead of robots.txt's 120 s | 2026-12-01 | 2026-12-01: the webmaster offered the Legislature\'s web service (www.azleg.gov/xml/legservice.asmx, username and password); the owner replied yes the same day, asking for credentials (states/az/NOTES.md) |
| Illinois | the General Assembly's Webmaster | roll calls; a faster rate | 2026-11-24 | 2026-11-24: use ftp.ilga.gov only, once a day, no faster rate (states/il/NOTES.md) |
| Tennessee | Vinay Dattu, Director, Office of Legislative Information Systems | bill status pages and the weekly committee schedule (wapp.capitol.tn.gov) | yes (day not in the transcripts; likely 2026-11-24) | none recorded |
| Utah | le.utah.gov (OLRGC) | floor roll calls (svotes.jsp) or an API/bulk file | 2026-11-24 (with Illinois and Arizona) | none recorded |
| Rhode Island | publicinfo@rilegislature.gov (Legislative Press and Public Information Bureau), for Nicholas Budano, Legislative Data Systems | status.rilegislature.gov bill status and agendas | 2026-11-30 | none yet |
| Oklahoma | Julia Ngo, IT Director, Legislative Service Bureau | bill status, summaries, agendas | 2026-11-24 | none recorded. (Older texts 2015-2022 weren't in it: a follow-up could add them.) |
| D.C. | LIMS developer key sign-up | an API key | 2026-11-24 (first key); again 2026-11-30 | no email needed: a key issued for the public API is permission (the owner, 2026-11-24). The 2026-11-30 key replaced the first in ~/.dc_lims_key and DC_LIMS_KEY; both tested 200. D.C. built from LIMS since 2026-11-25; LegiScan downloads for D.C. stopped 2026-11-30 |
| Hawaii | the Senate IT help desk (GLPI ticket system; the owner was given a login 2026-11-24) | capitol.hawaii.gov bill records | 2026-11-24, filed as a ticket | 2026-12-01, Travis Morita: "You are welcome to use data.capitol.hawaii.gov for automated access and web scraping; it is actually our dedicated mirror and preferred location for that purpose", and a public REST API in beta, data.capitol.hawaii.gov/api (states/hi/NOTES.md) |
| West Virginia | webmaster@wvlegislature.gov, cc Drew Ross (Director, Office of Reference & Information); possibly the web developers | whether cloud servers (GitHub's) are blocked from wvlegislature.gov on purpose (refused since about 2026-11-23; home connections answer), and a way through or another source | 2026-11-30 | none yet |
| Maine | Casey Milligan, Legislative Information Office | LawMakerWeb bill status | 2026-11-24 | none recorded |
| Vermont | IT@leg.state.vt.us | an API key | 2026-11-24 | 2026-11-30: the owner has the key (legislature.vermont.gov/api/v1/, "Authorization: Bearer <key>"; ~/.vt_api_key, secret VT_API_KEY). Terms, if any came with it: states/vt/NOTES.md |
| South Carolina | the Legislative Services Agency's website form (scstatehouse.gov/contact.php, "send us a message") | permission to keep reading roll calls (/votehistory, newly disallowed in robots.txt), new ones only, a request every few seconds | 2026-12-01 (the owner, through the form) | none yet: follow up about Dec 15 |
| Alabama | websupport@al-legislature.gov (alaleg.gov's Support page) | access for a program to alaleg.gov/graphql (403 since the new site, 2026-12-02), or another feed of bill status, history, roll calls, members and agendas | sent 2026-12-02 by the owner (text below) | |
| Indiana | apitoken.request@iga.in.gov | an API token | 2026-11-01 | key received (api-keys-status memory) |
| Virginia | lis@dlas.virginia.gov (LIS API) | an API key | not sent: the API's terms say personal, non-commercial use; the owner chose likely floor votes instead (2026-11-22) | |
| North Carolina | | | not sent: the owner chose not to write (2026-11-01) | |
| Iowa | | | not sent: the owner chose not to write (2026-11-14) | |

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
