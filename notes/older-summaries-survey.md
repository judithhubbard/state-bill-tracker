# Older years' summaries: a survey (2026-12-02)

A survey (its items 1-8 since done or checked: "Done (2026-12-02)" below). For every state, DC and Congress: which light years (2015-22) are on the
site, what share of their records carry a summary or `what` beyond the title, where an official summary exists for the
years that lack one, whether we may read it, what it costs, and what it would add to the issue pages. Background:
states/LIGHT.md ("What it does in the older years", "2015-16 from LegiScan"), notes/todo.md "Older years' summaries, one
request a bill".

## How it was measured

- **Coverage:** every data/<st>/light_<session>.json.gz in git at origin/main as of 2026-12-02 12:38 EST (this branch has
  nothing newer or older: `git log HEAD..origin/main` is empty). A record counts when its `summary`, else its `what`, isn't
  the title again (states/light.py's `restates()`). Runs still going on GitHub (NH, WI 2017, MI 2021) will change those
  rows when they commit; nothing else is stale.
- **Value:** test/issues/light_recall.py on the published 2023-26 records (.issues-cache, 161 session files, 2026-12-01):
  A = the site's matches, B = title + summary cut at 600, C = title only, est = each state's B/C weighted by its light
  records' summary share. Plus one more measure made for this survey, **D = title + summary[:600] + "What it does"[:600]**
  (what a light record would match if it kept "What it does" too; a scratch script on the same cache, not committed). D is
  recall only: precision wasn't checked (New Jersey's and Washington's long texts showed that a text's passing mentions
  add wrong matches; `WHAT_LONG` handles that).
- Overall today: est 83% of the site's matches kept (issues_recall.json says 83.1%). Title-only would be 68%.

## The table

Coverage is the share of light records with a summary or `what` of their own, by session. "Kind" says what that text is:
**digest** (a staff or official summary of what the bill does), **long title** (the official "An Act relating to ..."
title, which is all the full sessions have too in those states), **label** (a subject word or petition line).
Recall columns are the 2023-26 measures: C title only, B with the summary line, D with "What it does" too, est today.

| state | light years | coverage now | kind | C | B | D | est | pop. (M) | gap and best source |
|---|---|---|---|---|---|---|---|---|---|
| TX | 2015, 2017, 2019 | 0% | - | 91 | 98* | | 91 | 29.1 | bill analyses, FTP (answers again today): hook written |
| FL | 2015-22 | 2015-17 100%, **2018-22 0%** | Senate description | 53 | 90 | | 66 | 21.5 | LegiScan descriptions 2018-22 (5 queries) |
| PA | 2015-21 | 2015 97%, **2017-21 0%** | official title | 81 | 98 | | 85 | 13.0 | palegis.us bill history zips back to 1969 (1 file a session) or LegiScan (3 queries) |
| MI | 2015-21 | 39-45%, **2021 0%** | fiscal agency analyses | 75 | 93 | | 81 | 10.1 | running (2021); 2015, 2019 partly done |
| VA | 2015-22 | 52-83% | LIS summary | 71 | 94 | | 88 | 8.6 | 2017 low (52%): LegiScan 2017 (1 query) |
| WA | 2015-19 | 72-75% | bill reports | 62 | 83* | | 78 | 7.7 | done but 2015 (pending run) |
| AZ | 2015-22 | 0% | - | 99 | 99 | | 99 | 7.2 | no value measured; Summary of Legislation books exist (16 PDFs) |
| MA | 2015-21 | 52-94% | petition line | 100 | 100 | | 100 | 7.0 | nothing to gain (full sessions titles only) |
| IN | 2015-22 | 83-100% | long title | 57 | 57 | **91** | 57 | 6.8 | digests: same API the light run read (rerun or `what()`) |
| MO | 2015-22 | 25-54% | short description | 69 | 73 | **90** | 71 | 6.2 | Senate summaries (senate.mo.gov, already read); House PDFs at 20 s |
| WI | 2015-21 | 2015, 2019 98%; **2017 0%**; 2021 not written | LRB analyses | 67 | 91 | | 83 | 5.9 | 2017 queued; 2021 times out on GitHub |
| CO | 2015-22 | **2015-16 0%**, 2017-22 86-100% | LCS summary | 47 | 60 | 86 | 56 | 5.8 | 2016 on leg.colorado.gov (3 s); 2015 not on the new site |
| MN | 2015-21 | 11-18% | House Research | 74 | 86 | 94 | 76 | 5.7 | Senate summaries before 2023 almost none; see notes |
| SC | 2015-21 | 100% but **2017 0%** | official title | 54 | 93 | | 83 | 5.1 | LegiScan 2017 (1 query) |
| LA | 2015-22 | 77-81% | **label** (subject) | 57 | 63 | **88** | 62 | 4.7 | digests on legis.la.gov (no robots.txt), 1 PDF a bill |
| KY | 2015-22 | 100% | long title | 44 | 44 | **91** | 44 | 4.5 | LRC summaries on the same bill pages the run read |
| OK | 2015-21 | 0% | - | 100 | 100 | | 100 | 4.0 | December LegiScan texts already designed; little to gain |
| UT | 2015-22 | 99-100%, **2015 0%** | General Description | 44 | 60 | 94 | 58† | 3.3 | 2015: le.utah.gov bill pages (Crawl-delay 10) |
| IA | 2015-21 | 0% | - | 100 | 100 | | 100 | 3.2 | nothing to gain |
| NV | 2015-21 | 100% | long title | 33 | 72 | 81 | 72 | 3.1 | digests in the NELIS Overview the run read |
| AR | 2015-22 | 0% | - | 100 | 100 | | 100 | 3.0 | nothing to gain |
| KS | 2015-21 | 0% | - | 79 | 86 | 91 | 79 | 2.9 | KLRD Summary of Legislation (laws, 8 PDFs, klrd.gov); long titles unsourced |
| NE | 2015-21 | 0% | - | 68 | 68 | **94** | 68 | 2.0 | statements of intent PDFs (106th on checked), 3 s delay |
| ID | 2015-22 | 100% | one-line description | 43 | 59 | **94** | 59 | 1.8 | statements of purpose PDFs, 2015 checked: 200 |
| WV | 2015-22 | 47-88% to 2017, **2018-22 0%** | LegiScan description | 70 | 93 | | 76 | 1.8 | LegiScan 2018-22 (5 queries) |
| HI | 2015-21 | 2015 100%, 2017-21 55-59% | description | 63 | 99 | | 87 | 1.5 | LegiScan 2017-22 (about 6 queries) |
| NH | 2015-22 | 2015, 2017 ~80%, others ~2% | OLS analysis | 87 | 98 | | 89 | 1.4 | running (6-7 more runs) |
| MT | 2015-21 | 0% | - | 100 | 100 | | 100 | 1.1 | nothing to gain |
| DE | 2015-21 | 99% | long title | 50 | 51 | **88** | 51 | 1.0 | synopses on the bill pages the run read |
| DC | 2015-21 | 0% | - | 46 | 46 | **92** | 46 | 0.7 | LIMS abstracts (owner's key), 1 request a bill at 3 s |
| NC | 2015-21 | 25-30% | LAD summaries | 100 | 100 | | 100 | 10.4 | done (heard bills only, as the full sessions) |
| NM | 2015-22 | 63-93% | fiscal impact reports | 55 | 88 | | 83 | 2.1 | done |
| US | 2015-19 | 85-88% | CRS summaries | 39 | 80 | 96 | 75 | (331) | the rest have no CRS summary; 600-char cut is the limit |
| CA | 2015-19 | 100% | digests | 48 | 76* | | 76 | 39.5 | done |
| IL | 2015-19 | 100% | LRB synopses | 42 | 91* | | 91 | 12.8 | done |
| OH, GA, CT, MD, RI, NJ, AL | | 93-100% | digests / long-title clauses | | | | 85-99 | | done |
| OR, TN, MS, ND, WY, AK, VT, ME, SD | | 98-100% | digests or long titles (as now) | | | | 86-100 | | done; D adds little (ND 86 -> 96, WY 92 -> 98) |
| NY | 2015 | 100% | Senate API summary | 66 | 85 | | | 20.2 | done |

\* B with "What it does" standing in where the published summary is empty (light_recall.py's rule). † Utah's est is low
because its published summary is empty but not under the 20% stand-in threshold; its light files' `what` (2016-22) is the
General Description, so the real figure for 2016-22 is nearer D (94%).

## Headline

- **States and years lacking summaries:** 0% coverage in AR, AZ, IA, MT, OK (where titles already find every match the
  site makes: nothing to gain), and in **TX (all), DC (all), KS (all), NE (all), FL 2018-22, PA 2017-21, WV 2018-22,
  SC 2017, CO 2015-16, UT 2015, WI 2017 and 2021, MI 2021**; partial in MI 2015-19, MN, MO, HI 2017-21, VA 2017, NH
  (running). Separately, **six states' light records have only a long title or a subject label where the full sessions
  also show a digest as "What it does"**, which LIGHT.md's table never listed: KY (est 44%), DE (51%), ID (59%), IN (57%),
  LA (62%, its "summary" is the subject keyword), NV (72%). Adding "What it does" there would lift their recall to 81-94%
  (D). The same holds for NE (68 -> 94), DC (46 -> 92) and MO (73 -> 90).
- **Fixable cheaply from sources we already read:** about 15 state-years with one request each (LegiScan getDataset on
  GitHub, already the generic reader's path: FL 2018-22, WV 2018-22, SC 2017, VA 2017, HI 2017-22 [some two years in one]),
  plus PA 2017-21 from palegis.us's own bill-history zips (3 requests). And the KY, DE, IN, NV readers already download
  the very pages that hold "What it does" (their converters write texts_<session>.json), so those 30 state-years need a
  `what()` hook or a rerun at the cost of the original light run (15 minutes to an hour a session), no new source.
- **Biggest value per state** (matches added, weighted by population): Florida (est 66% -> about 88%), Texas (91 -> 98),
  Pennsylvania (85 -> 98), Kentucky, Indiana, Louisiana, Missouri, Delaware, Idaho, DC, Nebraska.

## Per-state notes (gaps only)

**Texas.** 2015 and 2017 are LegiScan files (descriptions are the captions: 0 `what`), 2019 Open States. "What it does"
on the site is the bill analysis. states/tx/light.py's `what()` reads the FTP's analysis folders; it was blocked because
ftp.legis.state.tx.us refused connections on 2026-11-30/12-01. **It answers again today** (2026-12-02, from the owner's
computer: /bills/86R/analysis/html/ and /bills/84R/analysis/html/house_bills/HB00001_HB00099/ listed). About 3,400 bills
and 6,300 files a session; 1-3 hours a session on GitHub. Recall 91% -> 98%. Run `-f state=tx -f what=true` (2019, then
2015, 2017; the hook no longer skips LegiScan sessions since 2026-12-01). If GitHub's runners still can't connect, run
`--what tx` locally (small downloads, FTP, not the robots-barred capitol.texas.gov).

**Florida 2018-22.** Open States' files have no abstracts; 2015-17 (LegiScan) carry the Senate's one-line description as
`what` (100%), and the full sessions use that description as the summary line. LegiScan's datasets for 2018-2022 would
give the same: 5 getDataset queries (GitHub only, never from the owner's computer; never re-ask a dataset already taken).
A `--what` that reads the descriptions into the existing files keeps the Open States outcomes. B 90% vs C 53%: 2018-22
from about 53% to about 90%, the largest gain of any state. The staff analyses (what the site shows as "What it does")
exist for older years too (flsenate.gov/Session/Bill/2019/100/Analyses/2019s00100.atd.PDF; robots "Allow: /Session/",
Crawl-delay 10), but at a page plus a PDF a bill that's about 7 hours a year: not needed for matching once the
descriptions are in.

**Pennsylvania 2017-21.** Open States' CSV/JSON exports carry no abstracts; 2015 (LegiScan) has the official title as
`what` (97%), which is the full sessions' summary. palegis.us/data lists the bill history file
(`/data/file?documentType=BillHistoryData&session=<year>_0`) for every session back to 1969: one request a session,
the same file fetch.py reads now (robots.txt limits only an accessibility scanner). Either rewrite 2017-21 from it with
PA's own converter (official titles, Act numbers, sponsors with party: also fills the CSV sessions' missing chapters) or
add only the official titles as `what`. Alternatively LegiScan 2017-21 (3 queries). C 81% -> B 98%.

**West Virginia 2018-22.** Files from www.wvlegislature.gov's lists and histories (no summary); 2015-17 (LegiScan) carry
LegiScan's descriptions (47-88%). LegiScan's 2018-22 datasets (5 queries) give the same; C 70% -> B 93%. The drafters'
notes (the site's "What it does") still need www.wvlegislature.gov, which answers the owner's computer but not GitHub: a
local `what()` run would be about 2,000 pages a session at 1 s.

**South Carolina 2017.** The only gap (Open States' 2017-18 file has no abstracts; 2015 LegiScan and 2019-21 Open States
have the official title). LegiScan 2017 (1 query). C 54% -> B 93% for that session.

**Virginia 2017.** 52% (Open States), against 70-83% elsewhere. LegiScan 2017 (1 query) has the LIS summary as
description (the generic reader uses it as the summary in Virginia).

**Hawaii 2017-21.** Open States' abstracts cover 55-59%; 2015 (LegiScan) has 100%. LegiScan 2017-2022 datasets (the
second year's repeats carried-over bills; the reader keeps the later copy). C 63% -> B 99%; est 87% -> about 98%. The
Legislature's own pages (data.capitol.hawaii.gov, permission of 2026-12-01) are permitted from 2027 on; asking whether
that covers older years isn't needed if LegiScan suffices.

**Kentucky, Delaware, Indiana, Nevada (all years).** The light hooks read every bill's page from the state's own
source (KY's LRC record, DE's legis.delaware.gov JSON, IN's api.iga.in.gov detail, NV's NELIS Overview), and each
converter writes "What it does" into texts_<session>.json (KY's LRC summary of the original or enacted version, DE's
synopsis, IN's digest, NV's Legislative Counsel's Digest). The files were written on 2026-11-24 to 11-29, before
states/light.py's `add_what()` (2026-11-29) kept that text, and the scratch folders are gone. Either a `what()` hook
reusing fetch.py's per-bill reader (outcomes unchanged; preferred, as for WI and MI) or a rewrite of each file (then
compare `--counts`; settle(), partOf and twins have their own kept files). Cost as the original runs: KY 15-25 min (on
GitHub about 2.5 h, the LRC at ~9 s a request), DE about an hour an Assembly, IN 20-25 min (INDIANA_API_KEY), NV 35-60
min a session. Recall: KY 44 -> 91, DE 51 -> 88, IN 57 -> 91, NV 72 -> 81. Precision unchecked: these are short official
digests (IN's and NV's open with what the bill does), so probably matched as a summary, not WHAT_LONG; read a sample.

**Idaho (all years).** "What it does" is the sponsor's Statement of Purpose, one PDF a bill
(legislature.idaho.gov/wp-content/uploads/sessioninfo/<year>/legislation/H0003SOP.pdf: 2015's answers 200; robots.txt
bars only /wp-admin/ and calendar views). About 550-700 a session at 1 s: 10-12 minutes a session, 8 sessions. Recall
59 -> 94. states/id/texts.py already reads them.

**Louisiana (all years).** The light records' "summary" is the subject keyword ("Criminal/procedure"), which counts as a
summary in light_recall's share (78%) but adds little (B 63 vs C 57). The digests (résumé digest of the bill as passed,
else the newest digest) are PDFs linked from each BillInfo page the light run already read; legis.la.gov has no
robots.txt; fetch.py's pace is 1 s. About 1,000-2,300 PDFs a session, 8 sessions (about 3-5 hours each on GitHub). D 88%.

**Missouri (all years).** The light summary is the House's short description (25-54%). The full sessions' "What it
does" is the Senate's bill summary for Senate bills; the light run already reads each Senate bill's page on
senate.mo.gov (1 s), so the summary is one more request a Senate bill (about 600-900 a session). House summaries are
PDFs at the House's 20-second delay (about 6 hours a session: LIGHT.md's earlier estimate). D 90% (Senate + House); the
Senate's alone gives part of it (Senate bills are about 40% of a session).

**DC (all periods).** No summary in the LegiScan-based light files. The site's "What it does" is the Secretary's
abstract (`additionalInformation`) from LIMS's LegislationDetails, the owner's key, one request a bill at 3 s: 470-630
bills a Council Period, 25-35 minutes each, 4 periods. LIMS bulk data already answered for Periods 21-24 (the settle
step of 2026-11-30). D 92% vs 46%. Small population, but DC's light years are the worst on the issue pages.

**Nebraska (all years).** Open States (2017-21) and LegiScan (2015) files have titles only. The site's "What it does" is
the committee statement, else the introducer's statement of intent (nebraskalegislature.gov/FloorDocs/<leg>/PDF/SI/LB<n>.pdf
and /CS/; robots.txt allows, Crawl-delay 3). Checked today: 106th's LB10 SI answers 200; 104th's and 105th's LB2 answer
404 (LB2 may simply have none: sample more before deciding). About 1,300 bills a Legislature, one or two PDFs each at 3 s:
1-2 hours a Legislature. D 94% vs 68%. **This contradicts LIGHT.md's note "Nebraska: B = C (68%): the first 600
characters of its statements add nothing"**: B there was the published summary line (the one-line title); D, with "What it
does" cut at 600, keeps 94% of the site's matches on 2023-26. Precision not checked.

**Kansas (all years).** Light titles only. The full sessions' summary is the long title (B 86% vs C 79%); "What it
does" the supplemental note (D 91%). kslegislature.org's old archive (li_2016 ... li_2022) answers 403/404 since the
redesign and the API starts with 2023-24, so neither long titles nor notes have a per-bill source yet. klrd.gov (robots:
/wp-admin/ only) posts each year's **Summary of Legislation** (klrd.gov/2016/07/27/summary-of-legislation-2016-...): one
PDF a year covering the enacted bills; 8 requests. That gives laws (about 15% of bills, the most-viewed share) a
summary; parse like Arizona's books. Long titles for the rest: none found (LegiScan's 2015 file and Open States' 2017-21
files carry the short titles, "Updating certain emergency medical services-related statutes.", and LegiScan's
description repeats them).

**Colorado 2015-16.** LegiScan files: descriptions restate the titles. leg.colorado.gov's bill search lists 2016's 685
bills (checked today) but no 2015 bills ("Showing 0 - 0 of 0"; /bills/hb15-1001 answers 404). 2016 through CO's own
reader at its 3-second pace: about 35-40 minutes. 2015: no source found on the new site. (CO's est of 56% understates
2017-22, whose Open States abstracts are the Legislative Council Staff summaries the site shows: D 86% is closer.)

**Utah 2015.** The developer API answers "Invalid request" for 2015GS. le.utah.gov's bill pages
(le.utah.gov/~2015/bills/static/HB0001.html, General Description in the text) are allowed by today's robots.txt
(re-read 2026-12-02: it bars svotes.jsp and the AV archives, Crawl-delay 10): about 770 bills, a little over 2 hours.

**Minnesota.** 11-18% because House Research summarizes only House files and the light files keep both numbers of a
pair; the Senate's summary API lists almost nothing before 2023. The old Senate summary pages
(www.mnsenate.gov/departments/scr/billsumm/summary_display.php?ls=91&session=...) weren't checked for older
Legislatures: worth one request before deciding. MN 2015 (LegiScan) waits for its `what` run.

**Michigan, Wisconsin, New Hampshire, Washington 2015, Utah 2016/2021/2022, Minnesota 2015.** In progress or queued
(notes/todo.md "Older years' summaries, one request a bill"); WI 2021 isn't written at all (its plain run times out on
docs.legis URLErrors from GitHub; consider a local run for the histories and analyses, about 4,000 requests at 1 s).

**Oklahoma, Iowa, Arkansas, Montana, Arizona, Massachusetts, North Carolina.** Nothing worth doing for the issue pages:
titles alone already find the site's matches (A = C), or (NC) the gap is the same as in the full sessions. Arizona's
Summary of Legislation books do exist for older years (www.azleg.gov/alispdfs/54leg/1R/House/SummaryComplete.pdf and
.../Senate/... answer 200; 16 PDFs at the 120-second crawl delay, about 32 minutes) if laws' summaries are ever wanted
for something other than matching.

**Congress.** 85-88% have CRS summaries; the rest never got one. D 96% vs B 80% says the 600-character cut costs more
than missing summaries; that's the matching rule, not a source.

## Done (2026-12-02)

Items 1-8 of the order below were worked through the same day (states/LIGHT.md, "What it does beside a summary" and the
table, has the details and run numbers). Share of records with "What it does", before -> after:

| state | before | after | notes |
|---|---|---|---|
| TX 2015-19 | 0% | 44-45% (2,927 / 3,051 / 3,327) | every bill with an analysis; 10 of 10 read right |
| NV 2015-21 | 0% (long titles only) | 91-97% | beside the long title (`WHAT_BESIDE`) |
| IN 2015-22 | 0% | 83% (2015), 100% after | beside the long title |
| DE 2015-21 | 0% | 97% (2015), 100% after | beside the long title |
| ID 2015-22 | 0% | ~100% | statements of purpose; matched as a summary (~21 of 30 added matches right; WHAT_LONG no better) |
| LA 2015-20 | 0% | 99-100% | digests, matched as a long text (WHAT_LONG: 17 of 28 right vs 16 of 30); 2021-22 running |
| MO 2015-22 | 0% | 2015-18 3-5%, 2019-22 29-30% (every Senate bill) | 2015-18's light files lack most Senate bills: a redo is needed first |
| KY 2015-22 | 0% | 2015-16 100%; 2017-22 running | about three more runs at the LRC's pace |
| FL 2018-22, WV 2018-22, VA 2017 | | (hooks written) | LegiScan dataset access suspended until 2026-12-03; the coordinator runs them |
| HI 2017-21, SC 2017, PA 2017-21 | | nothing to gain | HI's titles are its descriptions and 91% have abstracts; SC's and PA's titles are already the official long titles (the survey's B/C measured short titles) |

## Recommended order

By value (recall gain x population) over cost, cheapest first where close:

1. **Texas** `--what` 2019, 2015, 2017 now that the FTP answers (hook written; 1-3 h a session).
2. **Florida 2018-22** from LegiScan descriptions (5 queries on GitHub; a small `--what` path in states/fl/light.py or the
   generic reader).
3. **Pennsylvania 2017-21** from palegis.us bill-history zips (3 requests; official titles, and chapters as a bonus).
4. **Kentucky, Indiana, Delaware, Nevada** `what()` hooks reusing fetch.py's per-bill reads (no new source; recall
   +34 to +43 points in KY, IN, DE).
5. **West Virginia 2018-22, South Carolina 2017, Virginia 2017, Hawaii 2017-22** from LegiScan (about 13 queries).
6. **Louisiana** digests (1 PDF a bill, no robots.txt; 3-5 h a session on GitHub).
7. **Missouri** Senate summaries (one more request a Senate bill on pages already read).
8. **Idaho** statements of purpose (10-12 min a session).
9. **Nebraska** statements (first sample the 104th/105th paths) and **DC** LIMS abstracts (owner's key).
10. **Kansas** KLRD Summary of Legislation books (8 PDFs, laws only), then **Utah 2015** and **Colorado 2016**.

After each: `python3 states/light.py --counts ST` unchanged, a 30-match precision read for states whose text is long
(LA, NE, MO, DC: consider `WHAT_LONG`), then `python3 test/issues/light_recall.py <.issues-cache> --write`. Teach
light_recall.py that Louisiana's subject keywords aren't summaries (they inflate its share).

## Blocked or needing the owner

- **LegiScan datasets run only on GitHub** (two suspensions, 2026-11-28 and 12-01); each new session is one getDataset,
  never ask again for one already taken. About 15 queries for items 2 and 5: fine within December's budget, but December
  is also Oklahoma's getBillText month (about 7,500 queries); schedule them before it or after.
- **West Virginia's drafters' notes and Wisconsin 2021:** their sites don't answer GitHub's runners reliably; local runs
  only.
- **Kansas per-bill notes and Colorado 2015:** no source found (kslegislature.org archive gone; leg.colorado.gov's new
  site starts with 2016).
- **DC:** uses the owner's LIMS key and approved pace (3 s); a few hours in all.
- Nothing found needs a robots.txt exception: every source named above is allowed (TX's FTP, palegis.us, flsenate.gov
  /Session/, legislature.idaho.gov, legis.la.gov (none), nebraskalegislature.gov FloorDocs, klrd.gov, le.utah.gov
  bill pages, azleg.gov /alispdfs/).
