# Governors' veto reasons: survey (2026-12-02)

For the to-do's "Governor's veto reasons (22 states)". A survey only; nothing is wired. Counts are from the live site
(statebilltracker.org, 2026-12-02): each state's status files (bills at stage 6, so vetoes that stand; vetoes overridden
are laws and aren't counted) and the vetoed bills whose record carries `vetoMemo` (past sessions: the shard's veto note
marked as the bill's own; the current session: the stats part's `vetoMsgs`). "Messages" can exceed "vetoes" where
overridden vetoes keep their message (NC, KY, WY, LA). Sources were found by four research passes; each host's
robots.txt was read with the User-Agent "statebilltracker.org (a free, nonpartisan bill tracker)", a few requests a host.

## States that have messages now (no work, or a gap to check)

| State | Vetoes 2023-26 (standing) | With a message | Note |
|---|---|---|---|
| AZ | 541 | 524 | |
| CA | 587 | 614 | |
| NY | 402 | 379 | 2025-26: 140 of 162; recent messages arrive late (expected) |
| WI | 167 | 167 | |
| TX | 102 | 80 | **2023 done 2026-12-02**: the 21 without were exactly the House bills vetoed after the session; the LRL's scans of them read once with the owner's one-time exception (robots.txt bars PDFs), kept as states/tx/vetoes_88_lrl.json: 76 of 76. Future sessions need the LRL's permission (draft in notes/data-requests.md). 2025's HB 4885 fixed the same day (its whole objection, "I veto this bill.", was dropped as too short): 26 of 26 (states/tx/NOTES.md) |
| OK | 126 | 113 | **Done 2026-12-02**: the governor's vetoes index (oklahoma.gov/governor/vetoes.html, every year since 2019) for 2023-25, the 2026 page as before. By year, vetoes/with message: 35/30, 28/28, 27/22, 36/33; the 13 without are pocket vetoes (no message). states/ok/NOTES.md |
| LA | 72 | 82 | |
| MT | 64 | 67 | |
| NM | 76 | 47 | Checked 2026-12-02: 33 of 76 vetoes had one (47 counts line items); 41 of the 43 without are pocket vetoes (no message exists). SB 17 and HB 65 of 2025 were scans: now read by OCR (fixed, branch) |
| NH | 58 | 68 | |
| GA | 45 | 45 | |
| NJ | 54 | 17 | Absolute vetoes; pocket vetoes have none; conditional vetoes counted apart. To-do already checks the 37 recovered |
| WY | 17 | 36 | |
| IA | 9 | 10 | |
| KY | 5 | 16 | |
| UT | 15 | 19 | |
| CT | 12 | 14 | |
| MD | 18 | 3 | **Partial**: veto_letters() (md fetch.py) should give nearly all; look at why GitHub's copy has so few |
| MS | 24 | 19 | |
| OR | 10 | 9 | |
| SD | 9 | 9 | |
| IL | 8 | 7 | |
| SC | 6 | 6 | |
| NC | 6 | 4 | 2023-24's vetoes were nearly all overridden |
| US | 14 | 9 | |

## States without messages

| State | Vetoes 2023-26 (site) | Now | Source (URL pattern) | Format | robots / access | Matching | Effort |
|---|---|---|---|---|---|---|---|
| **VA** (**done 2026-12-02**, states/va/vetoes.py: records vetoed/with message 6/6, 154/123 locally, about 154/154 once GitHub reads 2024's other 44 legacy LIS pages, 163/133, 22/7; the 45 May vetoes of 2025-26 have no allowed source; states/va/NOTES.md) | 344 (6/154/162/22; twins counted apiece) | 0 | (a) legacy LIS per bill: `legacylis.virginia.gov/cgi-bin/legp604.exe?241+amd+HB46AG` ("Governor's veto explanation"), 2023-24 only; (b) DLS yearly `dls.virginia.gov/pubs/vetoes/Vetoes2025.pdf` (vetoes before the reconvened session; 2025: 157 of 195) | HTML; text PDF | legacylis allows all; dls no robots.txt. Governor's site blocks bots (notes); new LIS API key personal-use | (a) number in URL; (b) "HB 1607. <title>" headings, one entry can cover a twin pair | M (the May vetoes of 2025-26, about a quarter, stay missing) |
| **NV** | 162 (75/87; the 73/84 first written here was a miscount: the live site has 75/87, the governor's counts) | **Wired 2026-12-02** (states/nv/vetoes.py): letters linked for 74/75 and 77/87, plus unlinked ones found under the page's own file-name patterns (AB 328 of 2025 so far) | gov.nv.gov index `www.gov.nv.gov/executive-actions/2025-veto-messages/` (and 2023-), PDFs e.g. `.../vetos/SB99.pdf` | Scans with an OCR text layer (letterhead garbled) | gov.nv.gov `Allow: /`. NELIS `*/Reports/*` **barred** (not needed) | Number in file name (patterns vary) and "Re: Senate Bill 99"; skip cover letters | S-M. Also gives SB 99's letter (replaces `VETO_FIX`). Governor counts 75 and 87: check the site's 73/84 |
| **KS** | 91 (17/21/19/34; 49 overridden) + 8 line-item; SoS: 21/27/27/37 messages a year (13 are "without my signature", not shown) | **Wired 2026-12-02** (states/ks/vetoes.py): every veto and line-item veto has a message (2025's SB 24 under a file named SB-27) | Secretary of State session laws: `sos.ks.gov/publications/sessionlaws/2025/Message-15-HB-2291.html`; index `/publications/session-laws.html`, `...-archive.html` | Clean HTML | sos.ks.gov allowed (register vols 40-45, /api/ barred). governor.ks.gov 403 (not needed) | Number in file name and heading; line-item messages separate files | **S** |
| **MI** | 22 (2023-24) + 2 line-item | 0 | House/Senate Journal HTML ("The following veto message from the Governor was received and read"), e.g. `legislature.mi.gov/documents/2023-2024/Journal/House/htm/2024-HJ-12-31-090.htm` | HTML | no robots.txt; 1 request/s (journals.py already reads these) | Veto line in status XML names journal and page; one letter can name several bills | S-M. The 9 vetoes of 2026-07-10 (after the Legislature ended): journal unknown |
| **WA** | 3 whole + 43 partial vetoes (laws) | 0 | Governor's veto archive `governor.wa.gov/official-actions/bill-actions/veto-archive` (2013-26), e.g. `.../files/2024-01/2023-Veto-1590.pdf` | Text PDF | allowed | Year heading + link text (bill number); "*" partial | S (partial-veto messages need showing on laws, kind "line-item") |
| **HI** | 27 (18/9) + line-item | 0 | Governor's messages: `data.capitol.hawaii.gov/sessions/session<YEAR>/bills/GM<NNNN>_.PDF` | Text PDF ("STATEMENT OF OBJECTIONS TO SENATE BILL NO. 31") | data.capitol `Allow: /` (permission 2026-12-01) | Exact: our action line says "(Gov. Msg. No. 1362)" | **S** |
| **ME** | 55 (47/8; 2023-24 includes 32 pocket vetoes with no letter) | **Wired 2026-12-02** (states/me/vetoes.py): 19 of the 20 with a letter (12/12, 7/8: HLD 307 waits for the House record of 2026-04-29); the 35 pocket vetoes have none | House's Legislative Record (one PDF a day, `/house/Documents/LegislativeRecord?Legislature=132`; the calendars' old ids are gone) and the Senate Calendar PDFs | HTML; text PDF | legislature.maine.gov allowed. www3.maine.gov mirror not used (same blocking site: owner's call) | "(H.P. 617) (L.D. 958)" after each letter | M (walk calendar ids and Senate dates; no index) |
| **AK** | 44 (12/32) + 11 line-item budgets | **Wired 2026-12-02** (states/ak/vetoes.py): 44/44, read on GitHub; line-item: only SB 187 (2024) and SB 57 (2025) cover letters give reasons (the other budgets' files are the struck bill) | `www.akleg.gov/PDF/<legislature>/Vetoes/<HB23>.pdf`; journals print them too (`/pdf/34/J/H2025-04-22.PDF`) | Mostly scans: OCR | robots allows *; akleg.gov answered 403 (Cloudflare) from the owner's computer: try from GitHub, where fetch.py reaches it | Number in file name; BASIS veto action gives journal page | M |
| **WV** | 27 (1/8/6/12) + budget line items | **Wired 2026-12-02** (states/wv/vetoes.py): 8/8, 6/6, 12/12 (2026's scans by OCR); 2023's one and the budget line items have none | Links on the VETOED list fetch.py already reads: `wvlegislature.gov/Bill_Text_HTML/<Y>_SESSIONS/RS/veto_messages/<BILL>_veto.pdf` | Text PDF | allowed | Number in file name and list row | **S** (2023's one veto has no link) |
| **OH** | 3 whole (+ HB 68 overridden) + 8 line-item bills | **Wired 2026-12-02** (states/oh/vetoes.py): 13/13 of 2021-26 (4 whole incl. HB 68, 9 line-item), read on GitHub by OCR | Bill documents page "Veto Message PDF": `legislature.ohio.gov/assets/legislation/legislation-documents/136/VetoMessageSubHB472.pdf` | **Scans, no text layer**: OCR | allowed (needs Sectigo cert as analyses.py) | Link on bill's documents page (analyses.py reads it) | M (OCR; HB 96's line-item message 57 pages) |
| **FL** | 40 (7/14/11/8) | **Wired 2026-12-02** (states/fl/vetoes.py): Senate bills 6/6 of 2024, 1/1 of 2025 + SB 2500's line items; 2026's 2 with the 2027 journal; House bills still barred | Senate bills: next session's first-day Senate Journal, "VETOED BILLS <year> REGULAR SESSION", e.g. `flsenate.gov/Session/Journals/2025/3-4-2025` | Two-column text PDF | flsenate.gov allowed, crawl-delay 10. **House bills (about half): House Journal is robots-barred (flhouse.gov loaddoc.aspx); flgov.com behind a bot challenge** | "I withhold my approval of CS/CS/SB 494" | M for Senate half; **House half blocked: ask the owner** |
| **MO** | 1 whole on the site (SB 189 of 2023), checked right 2026-12-02: the governor's list has no whole veto in 2024-26; the press's 2025 "vetoes" are budget items | 0 | Line-item letters on governor.mo.gov (/media/pdf/hb-2008-veto-letter; allowed). Veto-session journals: `documents.house.mo.gov/billtracking/bills241/jrnpdf/jrn079.pdf`, `senate.mo.gov/<yy>info/Journals/...` | Text PDF | allowed; House docs crawl-delay 20 | "Herewith I return ... House Bill No. 2002"; items by section | M. Check the site's whole-veto count first |
| **CO** | 39 (10/6/11/12) | **Wired 2026-12-02** (states/co/vetoes.py, approved by the owner): checked locally on 2024 and 2025, 6/6 and 10/11 (SB25-005, vetoed after the 2025 session, is in neither 2025 journal: the Senate's has no addendum, nor is it in the 2025 special session's); 2023 comes with GitHub's next run; 2026's journals aren't out yet (both names 404 on 2026-12-02; 2025's were published September 2025), checked weekly | The cumulative House/Senate Journals on content.leg.colorado.gov (`/sites/default/files/2025-house-cumulative-journal-accessible.pdf`, `2024a-house-...`, `2024-senate-...`) | Text PDF, 10-60 MB a house a year; checked weekly by HEAD, read again only when Last-Modified changes | content.leg.colorado.gov robots (`User-agent: *`) bars only Drupal paths; leg.colorado.gov's journal pages (barred) never used | Letters found by "Dear ... Members" ... "Sincerely,"; the bill from "I vetoed House Bill 25-1065" | Done |
| **VT** | 18 (5/13) | **Wired 2026-12-02** (states/vt/vetoes.py, the House/Senate Calendars that print the letters): 2025-26 9 of 13 locally (4 vetoed after adjournment are on no calendar yet); 2023-24 with GitHub's runs | Governor's year pages `governor.vermont.gov/governor-scotts-blog/action-taken-governor-scott-bills-during-<Y>-legislative-session` → `/sites/scott/files/documents/H.91%20Veto%20Letter.pdf` (2026 page 404); journals `legislature.vermont.gov/Documents/<yr>/Docs/JOURNAL/hjYYMMDD.pdf` | Text PDF | governor allows * (bars ClaudeBot by name, not our UA); legislature crawl-delay 30 | File names vary; journals by heading | S-M |
| **NE** | 9 (2/7) + line items | **Wired 2026-12-02, untested** (states/ne/vetoes.py: the journal pages the bill pages link; the host doesn't answer from here, read the first GitHub run) | Legislative Journal `nebraskalegislature.gov/FloorDocs/<leg>/PDF/Journal/r<1\|2>day<N>.pdf`; governor's .txt letters `governor.nebraska.gov/sites/default/files/doc/press/Governor-letter-to-the-Legislature-LB-839.txt` | Text PDF; plain text | allowed (crawl-delay 3; host didn't resolve from here today) | "LB nnn" in message | M |
| **ND** | 9 (5/4) + item vetoes | **Wired 2026-12-02** (states/nd/vetoes.py): 5/5 and 4/4 standing + 7 item vetoes; HB 1416, HB 1463 of 2023 (overridden) not in VETOM | Session Laws "Vetoed Measures": `ndlegis.gov/assembly/69-2025/session-laws/documents/VETOM.pdf` (2023: `68-2023/.../vetom.pdf`) | Text PDF | allowed | "CHAPTER 598 / SENATE BILL NO. 2261", then the letter | S-M (one file a session; months after) |
| **ID** | 11 (4/2/1/4) | **Wired 2026-12-02** (states/id/vetoes.py, OCR): 3 (2023), 2/2, 1/1, 4/4 | `legislature.idaho.gov/sessioninfo/<YEAR>/vetoes/` → `.../legislation/H0133-VetoLtr.pdf`; also gov.idaho.gov | **Scans**: OCR | allowed | Number in file name | S-M |
| **AR** | 6 (3/0/3/0) + line items | **Wired 2026-12-02** (states/ar/vetoes.py): 3/3, 3/3 + 2 line items | `governor.arkansas.gov/news_post/sanders-veto-letter-for-sb509/` | HTML | allowed | Number in URL | S (or by hand). VetoBook.pdf covers to 2022 (light history) |
| **MN** | 1 (HF 2369 of 2023) | **Done 2026-12-02** by hand (states/mn/vetoes_by_hand.json) | LRL `lrl.mn.gov/vetoes/vetodetails?years=2023` → `www.leg.mn.gov/archive/vetoes/2023veto_ch65.pdf` | OCR'd scan | allowed | Index row | S (by hand, or read index) |
| **PA** | 0 whole (1 line-item, HB 611 of 2023) | **Done 2026-12-02** by hand: HB 611's line-item message (pa.gov PDF) | Senate/House Journal; pa.gov release | Text PDF | journal host unreachable from here (works from GitHub) | — | S by hand, low value |
| **MA** | 0 whole (budget item vetoes each year) | 0 | Governor's messages as House documents (`malegislature.gov/Bills/194/H4250`) | HTML | allowed (per notes) | Title names the bill | Only if item-veto reasons are wanted |
| **DE** | 5 (1/4; plus overrides) | **Partial 2026-12-02** (states/de/vetoes_by_hand.json: HB 500's 2026 line-item veto); the rest are Drive files (robots bars downloads) or not found: listed in states/de/NOTES.md | news.delaware.gov posts; Meyer's letters as Google Drive links | HTML; Drive PDFs | allowed | Post titles | S by hand (about 8) |
| **RI** | 11 (3/5/2/1) | 0 | Governor's press releases link "transmittal with disapproval" on files.constantcontact.com; journals print a message only when an override is taken up (none since 2023); Law Revision's veto pages have numbers only; governor.ri.gov hosted them only for 2021 | PDF | governor.ri.gov allowed; **files.constantcontact.com robots 403** | Link text "H7733/S2621" | By hand, or ask the office to post them on governor.ri.gov (draft in data-requests.md) |
| **IN** | 1 (HEA 1002 of 2024) | Not found 2026-12-02 (no official copy reachable); hook ready (states/in/vetoes_by_hand.json) | Governor's statement on in.gov/gov; journals on iga.in.gov (JS app, blocked) | HTML | in.gov allowed | — | By hand; not worth a fetcher |
| **TN** | 2 (2025-26) | 0 | **Blocked everywhere** (re-checked 2026-12-02): tn.gov 403, capitol.tn.gov and wapp robots Disallow /, sos.tn.gov, publications.tnsosfiles.com, tnsos.net CloudFront 403 | — | blocked | — | By hand (2), or a follow-up to OLIS (draft in data-requests.md) |
| **AL** | 6 (pocket vetoes) | 0 | None: Alabama's 2023-26 vetoes were pocket vetoes (no message); executive amendments aren't vetoes | — | — | — | None. Could say "Pocket veto: no message was issued" |
| **DC** | 0 permanent bills (3 emergency acts vetoed, all overridden) | 0 | LIMS API (owner's key) names documents; /downloads/ PDFs not clearly covered by the owner's permission | — | lims.dccouncil.gov Disallow /: ask before downloads | API JSON | None needed now |

## Recommended order (people affected × vetoes × feasibility)

1. **Virginia** (8.6M; 344 vetoes): legacy LIS for 2023-24, DLS PDF for 2025-26's early vetoes. M.
2. ~~**Kansas**~~ done 2026-12-02 (states/ks/vetoes.py).
3. ~~**Nevada**~~ done 2026-12-02 (states/nv/vetoes.py).
4. **Oklahoma** (4.0M; 93 missing): extend the existing vetoes.py to 2023-25's pages. S-M.
5. **Michigan** (10.1M; 24): parse the journals journals.py already downloads. S-M.
6. **Hawaii** (1.5M; 27 + line items): exact link from our own history lines. S.
7. **Washington** (7.7M; 46, mostly partial vetoes): one index page. S.
8. **Maryland** (6.2M; 15 missing): a fix to an existing fetcher, not new work.
9. ~~**West Virginia**~~ done 2026-12-02 (states/wv/vetoes.py).
10. **Maine**: done 2026-12-02 (19 of 20; HLD 307 when the House record of 2026-04-29 is posted).
11. **Alaska**: done 2026-12-02 (44 of 44).
12. **Ohio**: done 2026-12-02 (13 of 13).
13. **Florida** (21.5M; 40): Senate half M; House half needs the owner.
14. **Vermont, Nebraska, North Dakota, Idaho, Arkansas**: S-M each, few vetoes.
15. **Missouri**: whole-veto count checked right (one, SB 189 of 2023: by hand from the veto-session journal); line-item letters from governor.mo.gov, S-M, if wanted.
16. By hand (a file of a few messages): Minnesota, Pennsylvania, Delaware, Indiana.
17. Nothing to do: Alabama (pocket vetoes), DC, Massachusetts (item vetoes only, optional).

## For the owner (blocked sources)

- **News outlets' copies (the owner, 2026-12-07):** not fetched automatically (whether one is fit depends on the outlet,
  and it would be hard to keep up by machine). But letters filled in by hand (notes/vetoes-by-hand.md) may come from any
  source that can be read legitimately, news outlets included (the owner, later the same day), each naming its source.

- **Colorado**: done 2026-12-02 (the owner approved the journals on content.leg.colorado.gov; states/co/NOTES.md).
- **Florida, House bills**: House Journal robots-barred; flgov.com bot challenge; the Senate Journal prints Senate bills only
  (checked 2026-12-02). Ask the House Clerk (draft in notes/data-requests.md), or copy about ten a year by hand.
- **Tennessee**: every official host blocks (2 vetoes; re-checked 2026-12-02). By hand, or the drafted follow-up to OLIS.
- **Rhode Island**: letters on files.constantcontact.com, whose robots.txt refuses us (about 11); no other official copy
  (2026-12-02). By hand, or the drafted request asking the Governor's Office to post them on governor.ri.gov.
- **Texas 2023** (done 2026-12-02: the LRL's 21 scans, once, the owner's one-time exception; future sessions still need
  the drafted request): 21 House bills vetoed after the session. LRL's scans are under "Disallow: /*.pdf" (drafted request); the
  Texas Register printed them in full, and its 2023 issues are now only on the Portal to Texas History (texashistory.unt.edu:
  robots allows "*", bars ClaudeBot by name), which the Secretary of State names as the archive: the owner's call.
- **Maine**: www.maine.gov blocks; the legislature's calendars are an allowed second source (no need to ask unless the
  www3.maine.gov mirror is wanted).
- **DC**: LIMS /downloads/ PDFs, if emergency acts are ever shown.

## Wired 2026-12-02 (Michigan, Hawaii, Washington, Maryland)
- **MD:** 18 vetoes, 18 with a letter (+15 overridden laws keep theirs). The converter looked for HB557.txt; the download saves HB0557.txt.
- **MI:** 23 vetoes + 1 line-item; 13 with a letter + HB 4437's line-item letter, from the journals journals.py already reads. Missing: the 9 vetoed 2026-07-10 (no journal prints them yet) and HB 5190 (pocket veto).
- **WA:** states/wa/vetoes.py (the governor's archive, from 2021); partial vetoes shown on the law. Counts arrive with GitHub's next run; the archive lists 14 whole vetoes for 2021-22 against the site's 8: look then.
- **HI:** states/hi/vetoes.py (Gov. Msg. PDFs on data.capitol.hawaii.gov); all 36 messages of 2023-26 expected after GitHub's next run.

## More sources, pocket vetoes, the by-hand list (2026-12-07; the owner's approval of that day)
- **Florida, House bills: still blocked.** flsenate.gov's House bill pages show the action lines only ("Veto Message
  transmitted to Secretary of State"), its journals are the Senate's; the Department of State's dos.fl.gov and the State
  Archives' floridamemory.com answer with a Cloudflare challenge; laws.flrules.org (allowed) has chapter laws only. 27
  House bills of 2023-26 go to the by-hand list.
- **Rhode Island: still blocked.** governor.ri.gov (allowed) links every letter on files.constantcontact.com (refused);
  its own pages host 2016-21 only; rilegislature.gov's journals print a letter only on an override, and one was taken up
  (H 7183 / S 2260 of 2026, reported 2026-12-01): that journal, once posted, is an allowed copy. 11 to the by-hand list.
- **Michigan: wired** (states/mi/journals.py `fetch_letters()`): the Legislature's "Public and Local Acts" pages list the
  governor's veto letters as PDFs (www.legislature.mi.gov, no robots.txt), the nine of 2026-07-10 among them (filed under
  2024). 2023-24: 22 of 23 (HB 5190 is a pocket veto).
- **Vermont: wired** (states/vt/vetoes.py `_governor()`): governor.vermont.gov's press release of the veto day and year
  page link the letters; the four vetoed after the 2026 adjournment (H.710, H.817, S.190, S.230) read locally: 13 of 13.
- **Colorado: not reachable.** governor.colorado.gov didn't answer our User-Agent (timeout); 2026's 12 wait for the
  journals (checked weekly); SB25-005 to the by-hand list.
- **Virginia: wired for 2026** (states/va/vetoes.py's third source): governor.virginia.gov answers now, and its releases'
  JSON feed leads to each "official veto statement"; 2026 now 29 of 31 (HB 1263, SB 378 in no release). Gov. Youngkin's
  2025 releases are gone from the site: 2025's 40 without (38 of May 2) to the by-hand list.
- **Pocket vetoes:** the bill panel says "Pocket veto: the governor didn't sign it within 10 days after the session ended,
  so no message was issued." where the bill's own history says "pocket veto" and there's no message (tracker.html's
  `pocketNote()`; the words are each profile's `pocketVeto`, set for AL, NM, NJ, ME, MI, OK; "Pocket veto" is a dotted
  word with the profile's tip on unsigned bills). Michigan's HB 5190 now says "VETOED (a pocket veto: ...)".
- **By hand:** notes/vetoes-by-hand.md lists the rest, 88 records (TN 2, RI 11, DE 5, FL 27, VA 42, CO 1), with the page
  to read each in a browser and the file to paste it into (`vetoes_by_hand.json`, now read by FL, RI, TN, VA and CO too).
- **Vermont's source, decided (the owner, 2026-12-07):** the governor's site, governor.vermont.gov, as wired.
