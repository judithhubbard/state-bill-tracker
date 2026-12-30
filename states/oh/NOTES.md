# Ohio

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Ohio (started 2026-10-31):** `python3 states/oh/fetch.py` reads the Legislative Service Commission's API
  (https://search-prod.lis.state.oh.us/api/v2/, JSON; see the oh-data-sources memory). legislature.ohio.gov,
  ohiohouse.gov, ohiosenate.gov and ohiosos.gov all answered automated requests with 403 in October 2026, so (decided
  2026-10-31) everything comes from the API except legislators' emails and page links, which come from Open States'
  public-domain file (data/oh/openstates_people.csv; it has no phones), named as the source in "About this data".
  Office phones (and the Columbus office address) since 2026-11-22: a recheck found both houses' robots.txt
  ("User-agent: *", "Disallow:") allowing everything, and one test from a GitHub runner with fetch.py's own `AGENT`
  (a throwaway workflow on a temporary branch, deleted after) got 200 for both robots.txt files and for
  /members/adam-c-bird and /members/rob-mccolley, with their phones. The owner approved reading them: fetch.py's
  `member_pages()` reads each current member's page (`page_of()` in contacts.py: the member's own house's
  /members/<slug> from Open States' links; a senator's list can name an old House page first, as Blackshear's did,
  which was the page link shown until then) into data/oh/member_pages.json, at most 50 a run, 3 seconds apart, each
  again after 7 days, and stops the run's reading on a 403 or 429 (the last copies stand). House pages say
  "Phone: (614) ..." and a "Fax:" line (left out); Senate pages a "Phone" label, and an address some give without the
  city (Columbus, OH 43215 is added). On 2026-11-22: before, 0 of 130 with a phone; a local read of 40 pages gave 39
  phones (brian-e-lampton answered 500), so the first three runs fill them all. Ohio is no longer in data_check.py's
  `CONTACT_GAPS` for phones. Sessions are
  General Assemblies (`assembly_of()`: 2025 -> 136). Each bill's versions (read again when its entry in the
  legislation list changes, its actions change, or it has passed both houses and waits on the governor: the list's
  `revno` doesn't change on enrollment or delivery, so HB 13, HB 397 and SB 214, sent 2026-11-17, were missed until
  2026-11-19) and actions (the current General Assembly's every run; about 1,500 requests, no change
  feed) go into data/oh/<session>/bills/<HB96>.json. Actions are structured, with each vote's members: committee and
  floor votes are member by member. The governor's signature is the enrolled version's governor_signed_date, not an
  action; a few have none (HB 110 of the 134th), so in a finished General Assembly an enrolled bill without "Veto
  receipt" is law; while one runs, a "Line item veto receipt" or the enrolled version's effective date is (SB 152 and
  HB 479 of the 136th had neither a signing date; a future effective date is dated the day it was sent, and a "sent" date
  after the effective date, SB 152's 2026-06-12, is dropped). "Line item veto receipt" stays as written (a law, part vetoed). "Reported - Re-referred to X" is a
  referral to X. Each house's Rules and Reference Committee schedules floor votes. "What it does" is the Legislative Service
  Commission's analysis where one has been read (below), else the long title's purpose clause, after the last list of
  sections, its verb turned into "Modifies ..." (`purpose()`, `texts.py`).
  Full-time Legislature (`floorVotesEnd: false`); governor 10 days, Sundays excepted. Separate Senate (33) and House
  (99) districts by city, village or county (`states/oh/towns.py`). The governor's phone and address are from the
  governor's contact page, checked by the owner 2026-10-31 (governor.ohio.gov answers automated requests "not found"). Built only once data/oh/incomplete is gone.
- **Next General Assembly (2026-11-22):** the API answers 500 for the 137th until it's set up, and bills are introduced
  only after it convenes (January 4, 2027), so it's read from January; until March 1 a list never read doesn't hold Ohio
  back, and its contacts wait until its legislators and committees are listed. The General Assembly just ended is read
  again until April 1 for bills still waiting on enrollment or the governor (the list's revno may not change).
- **Bill analyses for "What it does" (2026-11-22):** the Legislative Service Commission writes an analysis of each
  version of a bill, as introduced too, and a "Final Analysis" of a law. Each bill's documents page,
  https://www.legislature.ohio.gov/legislation/136/hb13/documents, lists them under "Analysis", newest first, each a PDF at
  /download?key=<n> (the page's links have "//download", which answers a 301 to "/download"). robots.txt is
  "User-agent: *", "Disallow:". fetch.py's `AGENT` got 200 for every page and PDF asked; curl's default agent got 403 (so
  the October 403s were probably the agent). The host doesn't send Sectigo's "OV R36" intermediate certificate:
  `context()` in states/oh/analyses.py fetches it from Sectigo (data/oh/sectigo_r36.pem, renewed monthly) and adds it to
  the system's trusted ones. `fetch()` reads the documents page and the final analysis if there is one, else the newest;
  pdftotext (-layout, first 12 pages) gives the text, and the SUMMARY's lines (layout kept) go into
  data/oh/<session>/analyses.json. texts.py turns them into paragraphs (`read()`): each bullet one paragraph, its
  sub-items ("") joined into its sentence, the summary's headings, page headers and footers, footnotes and footnote
  numbers left out (older analyses, 2021-24, use Wingdings marks instead, mapped first: docs/data-traps.md,
  2026-12-17). An analysis with no SUMMARY (short bills: HB 13 of the 136th, Roy Rogers Day) uses the DETAILED
  ANALYSIS's opening only when it starts "The bill ..."; else the title's purpose stands. Label: "From the Legislative
  Service Commission's analysis of the bill as passed by the House." (the PDF's "Version:" line: "as reported by the
  Senate Addiction and Community Revitalization Committee"), or "... final analysis." Each run reads at most 160 requests
  in 8 minutes, 2 seconds apart, laws first, then bills with more versions, the newest General Assembly first; a bill again
  only when its versions change (and weekly for 30 days after, while the new analysis is written), or after 60 days when
  none was found; the PDF only when the analysis's key changed. A 403 or 429 stops the reading (the last copies stand);
  PDFs over 20 MB (the budget bills') are skipped. It never fails the run. Coverage: before, 0 bills; a sample of 8 bills
  of the 136th (laws, passed one house, reported, introduced only) all had analyses, and 5 of the 6 PDFs read had a
  SUMMARY; HB 110 and HB 99 of the 134th have them too. About 3,700 bills in three General Assemblies at about 80 a run:
  the first copy takes about 4 days of runs. Needs pdftotext on the runner (poppler-utils).
- **Floor calendars (2026-11-22):** fetch.py's `floor_calendars()` reads the SOLAR API's calendar indexes
  (`/api/v2/general_assembly_<n>/calendars/house/` and `/senate/`, two requests a run; robots.txt allows all) and downloads
  each House and Senate calendar dated today or later when its revno is new (a PDF, read with pdftotext; the newest
  version of a day's calendar, _01, _02 ...; the Senate Rules calendar is left out), into `<session>/floor.json`. Each
  lists the "Bills for Third Consideration" (H. B., S. B., joint resolutions; concurrent resolutions aren't records),
  with the day and time. A calendar is issued the day before. Both are shown as "listed" (can come up that day): of 2026's
  calendars from May 20 to Nov 18 (162 bills on 12 calendars, all records), 32% of the House calendar's bills and 58% of
  the Senate's had a floor vote that day or the next (House bills wait on the calendar for weeks; SB 175 sat on the
  Senate's of Sept. 30 with no vote).
- **Passed both houses in different versions (2026-12-03, the shared `differ`/`conf`):** both houses passed it, the second
  with amendments or a substitute ("Passed - Amended", "Reported - Substitute"), and the first hasn't concurred
  (`agreed()` false; "Refused to concur in Senate amendments", "Insist on amendments; asks for committee of conference").
  "differ" is the second house, or the one house that agreed to a conference report; `conf` from a conference line since
  the last passage. 10 in the 134th (2 in conference: HB 132, SB 19), 21 in the 135th (0; most passed by the second house
  in the December 2024 lame duck), 1 so far in the 136th (HB 3, in conference since 2026-12-02); the unmarked HB 688 of
  the 135th and HB 86, HB 430 of the 136th are companions each passed by its own house. Checked against the API's
  actions: HB 132, HB 151, HB 542, SB 19, SB 110, SB 111, SB 187 of the 134th; HB 27, SB 37 of the 135th; HB 3 of the 136th.
- **Veto messages (2026-12-02):** `states/oh/vetoes.py` (called by fetch.py after the analyses): a bill whose actions have
  a "Veto receipt" or "Line item veto receipt" gets its documents page read (/legislation/136/hb472/documents, weekly for a
  year until it links one, then monthly) for the "Veto Message" PDF (/assets/legislation/legislation-documents/136/
  VetoMessageSubHB472.pdf), read once by OCR (copier scans, no text layer: states/letters.py, tesseract installed in the
  job; first 6 pages of a long budget message) into data/oh/vetoes/<session>/<HB472>.json. Kept: the reasons, without the
  opening formula ("Pursuant to Article II, Section 16 ... I hereby disapprove ... reasons for so doing"), the line-item
  deletions ("On page number 47, delete the boxed text ..."), "ITEM NUMBER n", the closing "... veto is in the public
  interest." and the signature block. Shown on the veto (and HB 68 of the 135th, a law over the veto) and, kind
  "line-item", on laws with items vetoed. Read on GitHub 2026-12-02: every one, 13 of 13 (134th: HB 110 and HB 169 line
  items, SB 113, SB 22; 135th: HB 33 and SB 144 line items, HB 68; 136th: HB 96, HB 479, SB 56 line items, HB 173, HB 472,
  SB 50).
- **Older years' "What it does" (2026-11-29):** states/oh/light.py's texts() writes texts_<session>.json from the long
  titles just downloaded (texts.py's write(), no requests), kept in the light files as `what`. The light records held only
  short titles: 2017 and 2019 wait to be written again on GitHub (delete data/oh/light_2017/2019 in git), and 2015 too
  (`gh workflow run light-history.yml -f state=oh`).

## Older history: four 131st bills with no versions (2026-11-29)
The LSC API answers 500 every time for the versions of HB 3, HB 8, HB 18 and SB 1 of the 131st (2015-16); their actions
load. states/oh/fetch.py (LIGHT) keeps them with the list's entry, `versionsMissing`. Laws come from the enrolled
version's dates, so none of the four can show as a law: SB 1 (agricultural fertilizer, Lake Erie) is known to have
become law in 2015 and shows as passed both houses. Settle each from an official source (the session laws, the Secretary
of State's acts) before adding a correction; don't infer.

**Settled 2026-11-29** from the same API: the versions list (/legislation/<bill>/) still answers 500, but each version
read on its own (/legislation/<bill>/05_EN/, the folder in the list entry's `apn`) answers, with the dates the converter
reads. states/oh/light.py's `FIX` (with each source address) and `correct()` make three of them laws; states/light.py
calls correct() when the session is written again, and `python3 states/oh/light.py --apply 2015` corrected the file
already written (laws 144 to 147).

| Bill | Enrolled version (05_EN) | Light record now |
|---|---|---|
| SB 1 (agricultural fertilizer, Lake Erie) | to governor 2015-03-25, signed 2015-04-02, effective 2015-07-03 | law, 2015-04-02 |
| HB 3 (filing fees, OhioMeansJobs website) | to governor 2015-06-15, signed 2015-06-25, effective 2015-09-24 | law, 2015-06-25 |
| HB 18 (flag display and zoning) | to governor 2016-12-15, no signing date, effective 2017-03-21 | law, dated 2017-03-21 (its effective date, as convert.py dates any enrolled, unvetoed bill of a finished Assembly with no signing date) |
| HB 8 (oil and gas) | none: the list entry and its last version are "As Passed by the House" (03_PH, no dates); its actions end with Senate committee | unchanged: passed the House |

Other sources looked at: codes.ohio.gov's robots.txt is "Disallow: /" (its section histories name each act and its effective
date); www.ohiosos.gov answers 403 to robots.txt; legislature.ohio.gov didn't answer; the 131st's House and Senate journals
(the API's /journals/, read for April 2015 and December 2016) record the presiding officers' signatures and vetoes, not
approvals. The enrolled PDFs (/05_EN/pdf/) have the signature and filing blanks empty. HB 18's signing day isn't in any
of these.

A lesson for other states' light runs: when a list call fails every time, the single record's own address may still answer.
fetch.py could read the list entry's version on its own when the versions list fails (not done: the 131st is the only
Assembly that needed it).

- **Identical House and Senate bills as one record (2026-12-02):** members often file the same bill in both houses
  ("companion bills"; LSC drafts each separately), and the API names no companion. `twins()` in convert.py: states/
  twins.py's `same_words()` on each bill's whole text as introduced: states/oh/twintext.py (run by fetch.py after the veto
  messages, 4 minutes a run, one request a second) reads, for each possible twin (a bill whose long title as introduced
  exactly one bill of the other house shares: about 160 of the 135th, 236 of the 136th), the introduced version's HTML
  from the same API (`download_html`, /api/v2/general_assembly_136/legislation/hb131/00_IN/html/) and keeps a hash
  (`page_hash()`) of its words from the long title on in data/oh/<session>/twins.json. (The heading with the number,
  sponsors and co-sponsors, which differ between companions, is left out; not every text says "A BILL": HB 131 of the
  136th goes from the sponsors to its title.) A pair: the same hash, the only two, introduced within 60 days, the long
  titles the same now or neither amended nor substituted since (the actions' `amended`/`sub`), never two that both passed
  both houses when either was; no appropriation bills (budget_type, a long title opening "To make ... appropriation", or a
  short title "Make capital appropriations ...", "Provide funds to ...": the capital budget is introduced in both houses,
  SB 450 and HB 959 of 2025); then `choose()`.
  - Pairs (all possible twins read here 2026-12-02, 395 requests): 135th 27 (57 same-hash pairs among 80 same-title
    pairs; 16 filed more than 60 days apart, 11 refused), 136th 46 (89 of 118; 23 and 17). The 134th (2021-22) waits for
    GitHub's runs. Read: a random 50 of the 73, all the same proposal; most share the short title, the rest are LSC's two
    wordings of one bill (HB 472 / SB 274 of 2023, "Regards voter registration, voting, and voting systems" / "Revise the
    Election Law"; HB 447 / SB 292 of 2025, caps on civil damages). Laws joined with a dead companion: HB 161 / SB 127 of
    2023 (spousal exceptions to sex offenses), SB 1 / HB 6 of 2025 (Advance Ohio Higher Education Act), SB 100 / HB 99,
    SB 155 / HB 287 of 2025. None both became law or both vetoed.
- **The money step (2026-12-03, the owner's order of 2026-12-01: budget calendars for Wisconsin and Ohio by early
  February; states/oh/money.py, tracker.html's moneyAhead() and fundStep()):** the rules from the Legislative Service
  Commission's "A Guidebook for Ohio Legislators" (2025), Chapter 8, "The Ohio Budget Process" (lsc.ohio.gov; codes.ohio.gov's
  robots.txt bars every robot, so R.C. 107.03 itself wasn't read): "The Governor must present the executive budget
  proposal to the General Assembly within four weeks after its organization early in January of every odd-numbered year.
  However, in years in which a new Governor takes office, the main operating budget may be presented as late as March
  15." The bills are introduced in the House; House Finance and its subcommittees hear the main operating bill and report
  a substitute; Senate Finance "ordinarily begins its hearings ... while the bill is still in the House Committee"; the
  House rarely agrees to the Senate's changes, so a conference committee settles it; the governor signs it with
  line-item vetoes; the fiscal year starts July 1. From the main operating bill's history (money.py's `budget()`): HB 110
  (2021) introduced Feb 16, House Apr 21, Senate June 9, conference report June 28; HB 33 (2023) Feb 16, Apr 26, June 15,
  June 30-July 1; HB 96 (2025) Feb 11, Apr 9, June 11, June 25. (2021's history dates the signing a day before the
  agreements: the earlier day is kept.) What the records show, measured on the finished General Assemblies: bills sent to
  each house's Finance Committee (the budget bills left out; Ohio's histories don't name a referral's house, so it's the
  bill's own house until it passes there): 2021-22 House 54 sent, 10 laws; Senate 29, 11; 2023-24 House 46, 5; Senate 20,
  5 (in all House 100, 15; Senate 49, 16; of the laws 9 and 11 passed after that year's budget: too few to say "most").
  The line, for a bill in a Finance Committee (the version's status names the house): "Of bills sent to the House Finance
  Committee in 2021–24, 2 in 10 became law", with the budget's calendar in its tip. Asks (`STATE.fundCal`, odd years,
  this session's budget only): the governor until the budget bill is introduced (due within four weeks of the session's
  start, or by March 15 in a new governor's first year, as in 2027), then your representative and the House Finance chair
  (`houses.houses`), then once the House has passed it the Senate Finance chair and your senator (`oneBill`), then the
  conference (both chairs, your legislators) until it passes. Not measured: policy from standalone bills put into the
  budget bill (it names no bills; LSC's comparison document itemizes each version's provisions).

- **Fiscal notes (2026-12-03; states/oh/fiscal.py, link only):** the Legislative Service Commission's "Fiscal Note &
  Local Impact Statement" (its Legislative Budget Office), one per version, and a "Final Fiscal Note" for a bill that
  passed. The bill's documents page (/legislation/136/hb13/documents; robots.txt "Disallow:" empty) lists them under
  "Fiscal Notes", newest first, each at /download?key=<n>; states/oh/analyses.py, which already reads that page, keeps
  the list ("fn": [[key, label]] in analyses.json; no extra requests). Bills read before 2026-12-03 are read once more
  for it (`"fn" not in old`), after the due ones: about 117 bills a run (the 8-minute cap), so the 3 sessions' 3,750
  bills take about 3 days of runs. Linked: the newest, with its version ("final", "as passed by the Senate", "as
  reported by the Senate committee"). Branch run 2026-12-03: 117 bills read, 113 with a note (82 final, 19 as passed by
  the Senate, 11 by the House, 1 as reported); HB 13's note (key 28937, "As Passed by the Senate", "The bill has no
  direct fiscal effect on the state or political subdivisions") and SB 56's final note (key 27636) opened as PDFs. No
  headline: the notes' findings are prose.
- **Special sessions (2026-12-10; docs/features.md):** the API's root lists them ("general_assembly_135_special_1"), and
  `specials()` in fetch.py reads each into data/oh/2023-s1/ (a request a run; done 60 days after its last step); convert.py's
  `specials()` shows them. The 135th's (May 28-31, 2024): HB 1 and HB 2, both laws, SB 279 and SB 280. HB 271, a regular
  bill the Senate passed in it, stays the regular session's alone. Pages: legislature.ohio.gov/legislation/135-s1/hb1.

## What changed since it was introduced (2026-12-10; states/oh/version_diff.py, version_diffs.py)

- The source: each version's text as HTML from the API (/api/v2/general_assembly_136/legislation/hb479/03_RS/html/; robots.txt
  "Disallow:" nothing), a second apart, at most 8 minutes a run and not in the run's last 10. The page's link is the
  same address with /pdf/. A text is read again when its version's revno changes.
- Versions read: IN, RH/RS (a committee's report), PH/PS (passed), AH/AS, CH/CS (concurred), CR (conference), RRS; not EN
  (the last one's words) or the ones that only note a referral (RCH, RFS, RCS, PSC). Their days are the actions'; one bill
  (SB 9 of 2025, "As Reconsidered and Passed") has none that fit, so no record.
- New law is <u>, struck current law <strike>. The struck words are left out; how many words a "Sec." changes goes in its
  second token ("4501.21~15"), for the share rewritten.
- 2025-26 on 2026-12-10: 343 bills with a later version (plus the budget, left out for its size), 1,232 texts: about 2.2
  seconds each, so six runs of 8 minutes. 2023-24 isn't read.
  Records about 5 KB a bill gzipped, so 1.7 MB, about 22 pieces; the saved texts about 10 MB in the cache.
- Read here against the API's texts (16 bills with changes, 79 texts; every word of them matched a second reading by
  Python's HTML parser): wholly rewritten SB 106, HB 479 (its re-reported version, from four sections to 50); trivial SB 223, HB
  127; HB 43, 82, 102, 129, 186, 251, 292, 303, 378, 459, 692, SB 280; and HB 13, 95, 464 with none.
- **Photos and member pages from the Legislature's directories (2026-12-29).** Eleven members' photos from Open States
  (www.legislature.ohio.gov/assets/people/<slug>/headshots/...) answered 404 because the slugs had changed
  ("brian-e-lampton" is now "brian-lampton"), so photos.py dropped them, and their member pages answered an error page.
  fetch.py's `directory()` now reads www.legislature.ohio.gov/members/house-directory and /senate-directory (two pages a
  run; robots.txt allows everything) into data/oh/directory.json: each card's member page, name, district and photo.
  contacts.py takes the photo and page address from it by seat, when the last name matches (Open States' as the
  fallback), and member_pages() reads the directory's page addresses. On 2026-12-29: 131 members, 129 with a photo (the
  two new members show a stand-in picture, left out); every 2025 member then had a photo, and the 13 Ballotpedia photos
  were gone. Only 3 page addresses changed against Open States' (Lampton, Caleb Stidham, Sean M. Hutson).

- **Emails (2026-12-30):** representatives' are the seat's mailbox, rep07@ohiohouse.gov (two digits), as the House's
  own phone listing says ("District email addresses are rep##@ohiohouse.gov where ## = the two digit house district
  number", Telephone Listing as of Feb. 3, 2026, posted by the Ohio Library Council). Senators' are Open States'
  (sd08@ohiosenate.gov for 32 of 33, entered by hand in February 2024; district 3's reynolds@ohiosenate.gov): the Senate
  prints none (contact forms only), and a February 2025 member directory (Contact Pro, posted by the Ohio School Boards
  Association) gives name-based ones (blessing@ohiosenate.gov), so which form reaches a senator is unconfirmed. Senators
  get their page's contact form (ohiosenate.gov/members/<name>/contact) instead: an address that bounces tells someone
  their message didn't get through (the owner, 2026-12-30). Back to emails once the Senate confirms a form. Open States' Ohio emails come from neither house's
  site (its scraper sets none).
