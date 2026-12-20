# To do (started 2026-11-14)

One list of open work. Dated chores for January 2027 are in notes/sessions-2027.md's "January 2027 checks" table (and the
january-2027-checks memory); the launch steps are
in docs/hosting.md's launch checklist.

## Open now

- **Search Console on the readership page: wait (2026-12-20, the owner asked if it's worth it).** It would add times shown and
  the searches typed, but Google hides rare searches, so at ~40 Google visits it shows almost nothing; the owner can read
  Search Console's own site meanwhile. Connect it (docs/hosting.md, readership step 3) once GoatCounter's "Visits from
  Google" passes a few hundred a week.

- **Front page issues line (home.html .isrow):** the owner's six (AI, Data centers, Energy costs, Housing, Kids online,
  Property taxes, 2026-12-19). Propose changes when sessions open in January and again mid-session; change only with her yes.
  Clicks: readership's "Front page: the issues line". (reviewed 2026-12-17; finished items move to "Done recently")


Each item says what's left, who it waits on, and when to look again. Detail lives in the notes each names.

- **Site review of 2026-12-15 (as visitors arriving in January would see it; screenshots at 1100 and 375, light and
  dark; timings with Chrome run natively): no sideways scroll, no script errors; pages show in about 0.5 s on a computer,
  1-1.5 s on a phone connection.** Found, in order:
  1. **Fixed:** legislators' pages lost their served title ("Asm. Anna Kelles · New York Bill Tracker"): the script put
     back "New York Bill Tracker", which Google reads after running it (tracker.html, the page title line).
  2. **Done 2026-12-15: "Use my location" for Your legislators** (the owner asked 2026-12-15): the browser's location to the Census
     geocoder's coordinates lookup (geographies/coordinates, the same answer as the address lookup, home.js's lookUp()),
     nothing kept but the districts. To build, with a screenshot first.
  3. **Built 2026-12-15, waiting on the all-state data check before commit: "What it does" leading with boilerplate:** Ohio HB 96's description is "This analysis is arranged by state agency
     in alphabetical order."; Ohio SB 1's has "❖" bullets. Add a data_check for summaries whose first sentence is about
     the document ("This analysis", "This bill summary") and drop that sentence, every state. Also found: Kansas's
     supplemental notes put a list's first "●" on its lead-in's line (HB 2627, HB 2149): moved to its own line.
  4. **Built 2026-12-15 (issues.py's _LEAD_JUNK drops "and 2)"; the "…" cuts are on purpose): issue pages' excerpts begin mid-sentence:** "And 2) the student may use monies ...", "... of education is to
     require ..." (College costs). Start excerpts at a sentence, or leave them out.
  5. **Built 2026-12-15 (a "Sent to the voters" group, now_group()'s "v"; screenshot taken): Arizona HCR 2048 on College costs** sits under "Passed a committee" with "Removed from the ballot by court
     order": check its stage (it passed both houses?) and where issue pages group such measures.
  6. Done 2026-12-16 (an opened law's or veto's top line hidden; the box under the steps says it). **Bill pages say "Signed into law · Chapter 432 · Dec 14, 2026" twice** (beside the title and under the steps).
  7. Done 2026-12-16 (nothing starred: "Find a bill", which opens the front page's search at /?q=, and "Or start from a
     state"; "Your actions" hidden until there's an action or a starred bill; "Your lists" counts only lists made or
     followed). **Your bills for a first-time visitor:** "Your lists · 2" with nothing starred, and the empty "Your actions" box
     first; a pointer to finding bills (search, a state) would help more.
  8. Done 2026-12-16 (STATE_SHORT_FORMS beside SHORT_FORMS in the three copies, check.sh compares them; every state's
     transportation department and a few more agencies; "DNR" site-wide; a "U.S." or "federal" agency keeps its name).
     **Short forms per state** (TxDOT, CalPERS, PennDOT ...) after the site-wide ones in bill_worker.js's SHORT_FORMS.
- **From the owner's look at the abortion pages, 2026-12-15:** built the same day: the Voters box by the result; the
  result as History's last step; "Every action" oldest first; "Official results" and "About the court case" links
  (ballot_results.json's "source" and "more"); Ohio's one-house overrides (HB 258 of 2017 shown as law). **Left:**
  (a) done 2026-12-15: Oklahoma's 16 older laws with a veto and no signature were each overridden by both houses (the
  House and Senate Journals; data_check's OVERRIDES_CHECKED); (b) Texas's two challenged
  amendments (2021 HJR 99, 2025 SJR 3): a court filing or neutral report for "more" (the notes' links aren't neutral);
  (c) the owner said yes: built 2026-12-15: This session's groups in a column on issue pages ("Jump to a group" on a
  phone; the filters were already in the bar), "Second passage; first passed in 2025 as SJ 247 ›", a voters' result in
  green or red everywhere (billfacts.js's shade()). Built 2026-12-15 (the owner said yes): notes for laws later
  struck down, blocked or repealed (states/<st>/law_notes.json, 56 abortion laws in 21 states; notes/law-notes.md); a
  session row of more than four puts the older ones in an "Earlier" menu.
- **Monthly check of the law notes (the owner said yes, 2026-12-15):** first Monday of each month (next: Jan 4, Feb 1,
  Mar 1, 2027): recheck every entry (pending appeals first), search for new suits against laws on the issue pages
  (abortion now; firearms, transgender people, voting next, one issue at a time), propose changes with sources, add only
  what the owner approves. Steps in notes/law-notes.md. Run here when she opens a session after the first Monday (her
  choice, 2026-12-15: not a cloud scheduled task, which would need GitHub write access for a monthly job). Between checks, `python3 states/law_notes_due.py` lists what's due: two weekly from Dec 22 (Indiana SEA 1 of 2022 and
  Utah SB 174, both argued and awaiting a supreme court's ruling); Arizona SB 1457 on Jan 12 (new legislative leaders);
  Tennessee SB 1971 from Feb 16 (6th Circuit argument Mar 10, 2027).
- **Second site review, 2026-12-15 (a returning visitor: a watchlist of New York, Texas and federal bills, opened bills
  at each stage, searches; live site, 1100 light and 375 dark).** Watchlist and Your bills agree; opened bills right at
  each stage; loose numbers ("a 7620") and topics ("ten commandments") found well. Found:
  1. Done 2026-12-15 (tracker.html's termTest(): capitals = whole word, three letters or fewer = start of a word; New
     York's "IDA" 123 title matches to 23, all agencies). **A state's bill search matches short words inside others:** New York's "IDA" finds 258 bills ("guidance",
     "fluoridate", "avoidant"). Words of three letters or fewer should match whole words.
  2. Done 2026-12-15 (SHORT_FORMS in status.js's prepRow and tracker.html's hayOf, check.sh compares the three
     copies; A 7620 now has both words). **The front-page search ranks one-word matches above all-word ones:** "tompkins ida" lists Congress's "IDA Act" and a
     New Jersey bill (Hurricane Ida) before A 7620, under "No exact match. Closest:". Bills matching every word first, and
     the short forms (IDA = industrial development agency, bill_worker.js's SHORT_FORMS) known to the search.
  3. Done 2026-12-15 ("1 legislator and 1 bill found"). **"kelles" on the front page says "1 bill found"** above the legislator it found (and the bill is Congress's "Helen
     Keller" act): the count should name what's listed ("1 legislator, 1 bill").
  4. Done 2026-12-16 (the badge on its own line on a phone, the number whole). **Phone, Your bills:** the state badge pushes bill numbers onto two lines ("NY A / 3029A", "US HR / 1520").
  5. Done 2026-12-16 (tracker.html's fitClamp()). **Phone, an opened bill:** "What it does" fades out across a line cut in half right against "Read more"
     (A 3029A); cut at a whole line.
  6. Done 2026-12-16. **Phone, status lines:** "Deadline: about Dec / 19" breaks inside the date (a no-break space between month and
     day).
  Not reached by the script: the "Contact lawmakers" and "Draft ›" steps; look by hand.

- **New 2026-12-16:**
  - **Tompkins County list as a group list: done 2026-12-16.** "Bills the Tompkins County Legislature backed in 2026"
    under Judith Hubbard's code, /by/judith-hubbard/tompkins2026 and /tompkins2026; 25 bills, each noted with its
    resolution's day, reason, vote and link (A11560: the July 21 letter of 9 of 16 members, Ithaca Voice). The old
    /list/bixerg7g7e forwards (the Worker's `moved:`). The owner needs the new list's key on Your bills ("Have a list's
    key?") and can remove the old entry there. Left off: the two deputies' 20-year retirement bills (2026-119/-120 used
    laws signed in 2025; they didn't back them).
  - **January 2027: the Tompkins 2027 list.** Make it under the owner's code once the Legislature backs its first bill
    (likely the EMS vehicle use tax home rule request, Resolution 2026-292, once a bill number exists), short name
    tompkins2027, a /tompkins2027 line in build_site.sh's _redirects, and its slug as `COUNTIES`' "list" in
    tools/county_resolutions.py (empty until then: the weekly check reads nothing).
  - **Weekly county check** live (county-resolutions.yml, Wednesdays): look at its first runs' logs (Dec 16 and 23)
    and the suggestions on the Tompkins list.
  - **Stored bill pages (live 2026-12-16, about 23:00 UTC):** the owner's URL Rewrite rule "Stored bill pages" sends
    visitors' /<st>/bill/ requests to /<st>/data/billpage/ (free static files); search engines, link previewers and the
    site's checks still get built pages (docs/hosting.md). First report after (2026-12-17 ~00:30 UTC): 657 Function runs
    in the hour against 3,111 before, the day near 15,800 against 66,000. 2026-12-17 10:40 UTC: 9,368 runs so far (about 875 an hour, the day near 21,000).
    The owner then deleted the "Old Chrome scraper" and "Scraper networks" rules (no longer needed: scrapers get the
    stored page; they could challenge real visitors and search engines); "Block DataForSEO" kept. Left: (1) 2026-12-18:
    read the day's total; if it jumps, find the cause before restoring any rule; (2) a bill from an older session
    (/ny/bill/2017/A435) opens on its session page but the tab title is the session's, not the bill's: fix. "nginx-ssl early hints" is Cloudflare's own Early Hints probe: never
    block it (it now gets the stored page, free).
  - **2026-12-19:** the day reached ~78,000 runs (Chrome 145 Linux on Psychz, then Huawei and Tencent clouds). The
    owner's Managed Challenge rule now covers ASNs 395092 40676 55990 136907 132203 45090 plus Chrome 145 on Linux
    (docs/hosting.md). Desktop Linux goes to GoatCounter's crawler counter (a Chrome 159 scraper on home proxies clicked
    and scrolled). Open: (1) "nginx-ssl early hints" ~1,650 an hour on *non-bill* pages (session and legislator pages,
    which cost runs): ask the owner about turning Cloudflare's Early Hints off (Speed > Optimization) and compare the
    next day; (2) Chrome 156 on Linux, ~1,200 an hour: watch its networks; (3) Dec 19's people counts before 3:30 p.m.
    are inflated (no per-visit data then; individual pageviews stored since ~5 p.m.).
  - **Done 2026-12-16:** "Coming up" on bill pages; shorter Google titles ("NY A2889 (2017–18): ..."); "Multiply your
    impact" share line after "Yes, note it" (GoatCounter nudge/share/shown and /clicked: read in a week); the accuracy
    check reads a failed override as a veto (NC S 50).
  - **Open question, not a task (the owner, 2026-12-16): using the site on two devices.** Starred bills, sides, notes,
    actions and legislators stay in each browser (shared lists already move by their key). Options: a one-time "Move
    to another device" link (the data after "#", never sent to a server; merge: stars and actions combined, the newer
    side wins), or accounts (sign-in by emailed link, building on the alerts Worker's confirmed addresses and D1), which
    would supersede it. Either needs the same merge step. Accounts change the privacy promise (sides, notes and actions
    on a server, or encrypted so the site can't read them). Decide together; nothing built yet.
  - **Searches that find nothing** now send their words (search/nothing/<st>/<words>, home/search/nothing/<words>):
    first read 2026-12-17 (fixed what could be); read again about Dec 28.
  - **Transgender law notes:** research done (scratchpad research/tg, part_a-c); merge, verify, then the list to the
    owner for approval; issues.py's transgender rule changes (uncommitted) go with it. The before/after match comparison
    ran 2026-12-16 (15 bills gained on transgender, as meant; also gains on homeinsurance, mentalhealth, proptax,
    initiatives from the curly-apostrophe change, and WV SB 502 lost from colleges): read those side gains before committing.
- **Cloudflare scrapers (2026-12-14):** the free plan's 100,000 Function runs a day (bill and legislator pages) came near
  twice in one day from scrapers posing as browsers; the owner's "Scraper networks" rule (Managed Challenge on bill pages
  from ASNs 64249 212238 9009 62874 30058 55470 396356 27411 18779 3257) and the DataForSEO/KeenableBot block brought it
  back (docs/hosting.md). usage-watch.yml checks every 30 minutes and emails once each at 25% (before noon UTC), 50%, 75%.
  Zone ID and the token's Analytics permission set 2026-12-14; the networks show in every run's summary. Look at the
  first email that arrives; when the owner adds a network to the rule, add it to cf_usage.py's RULE too. Option she has: Workers Paid
  ($5 a month) ends the daily limit.
- **Texas SB 10's sponsors by chamber (live 2026-12-14):** "Wilson" (Rep. Terry Wilson) matched 2026-12-14 (convert.py's
  seats(): a bare last name used by one member). Members who left during the session (Birdwell, Creighton,
  Hancock, Schatzline): their party from the Library's lists (contacts.py's "partyLists", convert.py's past_party(),
  build_data.py's pastParties, 2026-12-15; live after the next Texas download writes partyLists). Also check a Colorado and a California bill listing both houses'
  sponsors. Pre-existing data_check FAIL: Texas 2025 "37 of 1010 leads from bill texts: boilerplate" (SB2467, HB602).
- **Offered 2026-12-14, not built:** sitemap lastmod per bill for Google;
  reading Illinois HB 5607's and Michigan HB 6264's texts. Asked, no answer yet: S 6394B on the Earth list.
- **Texas House elections (checked 2026-12-16):** HD 93 vacant until a special election the Governor hasn't called yet;
  HD 61's recount (Richardson, R, by 7) still unreported, counted R. Look again weekly; update states/elected_2026.json.

### Official-source survey, 2026-12-19 (Oklahoma, Rhode Island, Alabama, Florida)
- **Florida:** the House's committee vote pages go back to 2023; house_votes.py's `back()` now reads 2023-2025 (about 30
  runs). When "older years: ... done" shows in the Florida job, check data_check and that 2024's House committee votes are
  by member, then drop "House committees from 2026" from convert.py's docstring.
- **Oklahoma:** accessible.oksenate.gov answered 403 (Sucuri blocklist, BLACK02) from the owner's computer on Dec 19; it
  answered on Dec 18. states/ok/floor.py reads it only February to May: in the first February run, look for its failure on
  GitHub. If blocked there too, ask the Senate (not work around it). Senate committee votes and staff summaries have no
  readable official source (oklegislature.gov robots-barred): add "committee roll calls" to the pending LSB request.
- **Rhode Island:** committee roll calls exist only on status.rilegislature.gov (`Disallow: /`); the journals print committee
  reports without tallies. Add "committee roll calls" to the pending request (the 12-14 follow-up).
- **Alabama:** alaleg.gov reset connections from the owner's computer on Dec 19, and the GitHub job's members, committees and
  agendas reads failed at 17, 19 and 21 UTC (worked at 13, 15 and 23). Mention it when calling the Legislative Services
  Agency. A new request worth sending (the owner's decision): the Secretary of State's acts search, arc-sos.state.al.us
  (`Disallow: /`). Alabama has no committee roll calls anywhere.

### New 2026-12-17
- **H.R. 185's lessons, for every state** (the override went live on the House Clerk's and senate.gov's roll calls,
  states/us/fastvotes.py, hours before Congress.gov): (1) a data_check rule: a bill with a veto and an override vote
  passed in each house but not law, every state; (2) before the spring veto sessions (about March), look at each state's
  override screens on a real bill: the road, the status line, the thank-you and ask rows; (3) a "hot bill" fast lane:
  a bill many people open or star gets read every run (ask the owner before building). Also: lists and watchlist rows
  don't show override votes (they're in the shards, not the list part).
- **Read in a few days:** GoatCounter's bill pages (/<st>/bill/<number>, counted as /<st>/ until 2026-12-17's fix in
  tools/bill_worker.py: every older bill-page total is low) and visit/first (once a site, abt:lastvisit, since the same
  day); the star line after "Did you send it?" (nudge/act/shown|starred|dismissed); the first new-subscriber notes to
  statebilltracker@gmail.com; the emails' weekly "Chip in" (mail.js CHIP).
- **The checks job** (publish.yml's `checks`, its own job since 2026-12-17): its first runs failed only on the Open
  States cross-check's missing built/status.json (fixed: openstates_check.py's site_status()). Read the 10:50 UTC run on
  2026-12-18.
- **Email capacity:** the alerts Worker stops at DAILY_CAP (95 a day; D1's hits row `sent<day>` counts each day's sends).
  Offered: a warning in the daily checks at 70 a day or 2,000 a month. Not needed at 2 subscribers.
- **Vermont:** Rep. Jay Hooper's own phone left the Legislature's data 2026-12-17 (the audit keeps the last copy). Look
  again Dec 20.
- **Maine to Open States' bulk files** (no loss measured 2026-12-14): proposed to start now; no answer yet.
- Uncommitted on the owner's computer: issues.py (the transgender rule, item below), and the "last checked" plumbing
  (states/sources.py, tools/checks.py, download.yml, publish.yml's gather step, lists_worker).

- **robots.txt: a middle rule, proposed, NOT active (the owner, 2026-12-18: "keep this in mind ... give the emails a
  little more time, since I recently sent follow-ups").** The standing rule stays: obey robots.txt, ask when blocked.
  Proposed for a robots.txt line only (never an active block: 403s, Cloudflare or Sucuri challenges, refused GitHub
  runners): read the barred pages when (1) the legislature was asked in writing and 30+ days passed with no answer, (2)
  the site needs the data, (3) gently (one request every few seconds at most, only changed bills, named
  statebilltracker.org with a contact), (4) stopping at once on a no or a block; each case in the state's NOTES.md with
  the request's date. Would apply to Maine's LawMakerWeb (asked 2026-11-24, follow-up 12-14, Executive Director 12-17),
  South Carolina's /votehistory (asked 12-01; follow-up drafted 12-17), Oklahoma's cf_pdf documents (asked 11-24). Look
  again about mid-January 2027, after the follow-ups have had time; the owner decides.
- **Other sources for what rests on LegiScan or Open States' API (the owner, 2026-12-18: "consider other options ...
  like other sources - this has worked sometimes for some classes of data").** For each state that depends on them (TN,
  OK, RI on LegiScan; ME's freshness on Open States' API; AZ 2023-24 and fallback, HI 2023-26, IA fallback, AL 2027 on
  Open States; VT and DC fallbacks), list each class of data (bill list and status, history lines, floor roll calls,
  committee votes, sponsors, texts and summaries, agendas, governor's actions, laws and chapters) and look for an official
  second source per class, as done before: South Carolina's roll calls from the House and Senate Journals, Maine's
  signings and chapters from its bill pages, Congress's override votes from the Clerk's and the Senate's roll calls,
  vetoes from the White House. Survey first (what each legislature publishes openly, robots.txt allowing), then build in
  order of value.

- **Survey of official sources, done 2026-12-18** (three read-only agents; robots.txt respected, no LegiScan or Open
  States API use). Ranked builds:
  1. Maine committee hearings and work sessions from the calendar backend JSON
     (legislature.maine.gov/backend/breeze/data/getCalendarEventsRawByDayLocation?startDate=&endDate=&OnlyPHWS=true, with
     Cancelled/Postponed; getCalendarEventsBills links events to LDs). Maine has had no agendas since leaving LegiScan. S.
  2. Maine floor roll calls the same evening: House index /house/Documents/RollCalls?Legislature=N, PDFs
     /house/Repository/Documents/<leg>/RollCalls/<day>.<rc>.<leg>R2.pdf; Senate index /132nd-roll-calls, PDFs
     /uploads/visual_edit/roll-call-<n>-ld-<ld>.pdf. M.
  3. Oklahoma: the Secretary of State's execleg.sos.ok.gov/json/dataLegislation.json (every enrolled measure since 2001:
     chapter, signed/filed dates, LWOS, veto, pocket veto, override; signed PDFs). Its robots.txt allows all, with
     "Content-Signal: search=yes,ai-train=no,use=reference", and bars AI crawlers by name: the owner to confirm. S.
     **Built 2026-12-18** (states/ok/sos.py; states/ok/NOTES.md): chapters for every law, the governor's action where
     LegiScan has none, the count check. Its robots.txt also ends with the site's own "User-agent: * / Disallow: /"
     after Cloudflare's lines (RFC 9309 merges the two groups and the Allow wins): the owner to confirm before it runs; sos.py is left out of the LegiScan job's run line until then (2026-12-18).
  4. Oklahoma House floor and committee roll calls: former.okhouse.gov/<NN>LEG/OKH#####.TXT and
     /<NN>LEG/COMMVOTES/<DIR>/OKH#####.TXT (no robots.txt; "former" site may be retired). S-M.
     **Built 2026-12-18** (states/ok/house_votes.py; first fill over about 35 runs).
  5. Rhode Island public-law numbers and dates: built 2026-12-18 (states/ri/laws.py, states/ri/NOTES.md); goes live with
     the branch. Older years (to 2002) could fill the light records' chapters later.
  6. Vermont off LegiScan: roll calls from the Journals (/Documents/<bien>/Docs/JOURNAL/hj<yymmdd>.pdf, sj...), agendas
     from /committee/loadAllMeetings/<bien> and /committee/agenda/<bien>/<id>, members from /people/loadAll/<bien>/House
     and /Senate (30 s crawl delay). M.
  7. Arizona fully official: 2023-24 from apps.azleg.gov or the web service, the service as fallback, drop the people
     CSV. Low.
  8. Iowa passage roll calls by name from the Journals (journals.py already reads them for committee votes). Low-M.
  9. Hawaii 2023-26 from the capitol mirror (HI_CAPITOL_FROM=2023; 2026's archive pages answer again), contacts from
     legislators.aspx. Low.
  10. Alabama Act numbers from "Fiscal Note: Enacted" PDFs. Low.
  Also: Oklahoma Senate contacts from accessible.oksenate.gov/senators (answered 12-18; check from GitHub); Rhode Island
  roster and committee chairs from rilegislature.gov; RI floor votes from votes.rilegislature.gov; Maine sponsors from the
  LD PDFs texts.py already reads. Tennessee: nothing open (all barred or 403); waits on OLIS. Out of date: the "asks
  automated readers not to read it" comment in states/vt/contacts.py (states/ri/contacts.py's fixed 2026-12-18); states/ok/NOTES.md's
  Sucuri note and "no chapter numbers" (fixed 2026-12-18). Owner's: LawMakerWeb is also at www.mainelegislature.org, whose robots.txt bars
  only AI crawlers: not used (it would sidestep legislature.maine.gov's bar), part of the mid-January decision.

### When the site last checked (the owner said yes, 2026-12-17)
- **Per-source times, then three views (screenshots to the owner before anything goes live).** The job's
  data/<st>/last_checked means only "the download job didn't fail": many steps may fail quietly (`|| true`; Arizona's
  status source, apps.azleg.gov, is one). So: (1) each state's sources grouped by what they tell people (bills and votes;
  committee agendas; what bills do; contacts), each step writing its own last good read (one shared helper, one file per
  state), each group with its own schedule ("behind" only when late for it; agendas don't count out of session); a data
  check fails on a state with no bills-and-votes time. New York and single-source states first (their job time is
  already right), then the multi-source states one at a time against their NOTES.md. (2) The opened bill: a grey last
  line of its history, "Checked 40 minutes ago: nothing new since Dec 4" ("Final" for finished sessions); "Checked" a
  dotted word naming the source; the Watchlist once above its list. (3) The state page's "updated ..." a dotted word:
  one sentence when all is current ("Checked every 2 hours with the ... records. Everything answered on the last
  check."), else only what's behind; a known lag in one sentence where there is one (New York: the governor's actions
  appear a day or two later). (4) A "Data status" page linked from the footer: a table, state by group, late cells
  marked, rows opening to the actual sources; the front page says nothing unless a state's main source is down over a
  day ("updates delayed" in its spot). Not for SEO: sitemap lastmod and dateModified stay the day of the last real
  action. (5) With it: a desk bill past its deadline says "Deadline passed Dec 16 · action not posted yet", not
  "Deadline: about Dec 16" (NY A1541B, delivered Dec 4: the Senate's API had Dec 14's actions, none for it, on Dec 17;
  recheck it Dec 18).

### Congress's vetoes from the White House (the owner said yes, 2026-12-17): done 2026-12-17
- Built (states/us/whitehouse.py, then fastvotes.py for override roll calls); H.R. 185 showed vetoed, then law over the
  veto, before Congress.gov. Kept for the record: H.R. 185 (Epstein Files Transparency Act II) was vetoed Dec 16 (whitehouse.gov "Congressional Bill H.R. 185 Vetoed");
  Congress.gov still showed "Presented to President" on Dec 17. Read the White House's "briefings-statements" veto
  posts (robots.txt allows them; its sitemap lists them) as a second official source: mark the bill vetoed, said as
  from the White House, until Congress.gov records it. The same for signings ("signed into law" statements) if they
  come sooner. When the veto lands, check the opened bill: the override line (House 419-4; the Senate passed it by
  unanimous consent, no roll call: overrideOdds() must not call that "too few"), the asks to vote to override, and the
  override votes' labels.

### The National Popular Vote Compact page (the owner, 2026-12-17: ahead of the general compact feature, right after New York's data status work)
- One page of its own (catchy now; the timeline matters most): (1) a step chart, years across, electoral votes up, a
  dashed line at 270, each joining a labeled step ("New York +29, 2014"), the 2020 census's change shown with a note;
  (2) 538 squares, one per electoral vote, grouped by state, members filled, 270 marked; (3) what's pending this
  session in non-member states, with each state's votes and how far its bill got (from the site's records; the
  "popularvote" issue already finds them). Before 2015 (about 11 joinings, 2007-2014) entered by hand, each checked
  against the state's session law, in a band "Joined before 2015"; failed earlier attempts left out and said to be.
  Electoral votes by state for the 2010 and 2020 censuses. Strictly neutral: who joined, when, the count, what's
  pending, repeals and referendums (Colorado 2020); one plain paragraph on how it works, nothing on whether it should.
  About 2-3 days with a mock for the owner's yes.

### The same name or compact in other states (the owner, 2026-12-17; after the data status work, about late January)
- **What:** groups of bills across states held together by their own name: interstate compacts and Uniform acts (about
  100% right), and acts a bill creates by name in 3+ states (about 75% right; a block list of generic names, "School
  Safety Act", "Raise the Wage Act"; the ~100 groups reviewed by hand once). Not matches by wording alone (no full
  texts: real copies scored 0.30-0.46, no better than same-topic bills; about a third right), not amendments or repeals
  of an act. Said as "same name or compact", never "the same bill". Count states, not bills. Exploration and scripts:
  scratchpad xstate/ (acts2.py, hybrid.py; samples hand-checked). About 3-5 days; full texts later would be a separate
  project.
- **Graphics (mock on real groups first; the owner's simple style):** a small tile map colored by how far each state's
  bill got (opened bill and group page); a timeline, one row per state (filed, pending, law, veto), on the group's page;
  a compact's switch-on bar ("7 states needed · 9 joined"; the National Popular Vote Compact counts electoral votes
  toward 270, by census). Not a similarity axis until full texts exist.
- **Older history (the owner):** where a compact began before the site's records (the Nurse Licensure Compact, 2000;
  the National Popular Vote Compact, 2006: about 11 members joined before 2015), show only the successful enactments
  before then, entered by hand with each state's session law as the source and checked, set apart clearly ("joined
  before 2015"), with failed earlier attempts left out and said to be. Strictly neutral wording; repeals and referendums
  (Colorado 2020) shown too. First examples: the Respiratory Care Interstate Compact (all inside 2023-26; confirm the
  seventh state and date from the states' own records) and the National Popular Vote Compact.

### Overdue (found 2026-12-09)
- **Who's in office (2026-12-11):** Mondays' "Check who is in office" run (tools/office_check.py) lists differences with Wikipedia. Arkansas Senate 18's special election is December 15 and Kara Armas's House 8 term ends January 11; Maryland's Jen Terrasa isn't confirmed. After January's swearings-in, clear the profiles' VACANT, VACANT_WHO and SEATED, and states/office_known.json.
- **Special sessions (the owner, 2026-12-10: included, labeled, out of the statistics):** 2023-26 done and live, but
  Alabama (blocked); Vermont, DC and Congress have none. LegiScan states built 2026-12-14 (states/LEGISCAN.md, "Special
  sessions"): Tennessee's from its own datasets (no queries); Oklahoma's four of 2023-24 come with the LegiScan job's
  first two runs after it reaches main. Checked 2026-12-15: all four taken, no refusal; live as 2023's HBXA/SBXA
  (1st), HBXB (2nd), HBXC/SBXC (3rd): 113 records, no "XX" left over. Left: the fourth (session 2145, 2024) shows no
  bills (only resolutions?), and Oklahoma's special laws against the Legislature's own count; Maine and Rhode Island
  have none. 2015-22: 27 states done, four marked (item 9a).
- **LegiScan datasets: nothing before 2026-12-12 08:03 UTC (the suspension, the third, lifts 2026-12-11 20:03 UTC); cause found and fixed 2026-12-09** (states/LEGISCAN.md,
  "Datasets never asked for twice"): light-history.yml's `--partof`/`--overrides` runs re-downloaded finished sessions
  first taken on 2026-11-24, whose record had never been kept. Every getDataset now goes through legiscan.py's
  `may_take()` (records in git, states/legiscan_taken/), and a refusal no longer stops the LegiScan job: from 2026-12-07
  05:02 UTC to the fix, no master list or bill was read for TN, OK, ME, RI, VT. Left: (1) after the fix is on main, read
  the next LegiScan job's log (master lists and bills read; "no getDataset (getDataset paused until 2026-12-12 ...)");
  (2) no note to LegiScan: the owner, 2026-12-09, chose to wait for the lift; (3) after
  2026-12-12 08:03 UTC, the older summaries again by hand, one state at a time, reading each run's log first:
  `gh workflow run light-history.yml -f state=fl -f what=true -f sessions="2018 2019 2020 2021 2022"`, then wv (same
  years), then va ("2017") (11 datasets, under the 24-a-week cap; once-legiscan-what.yml is deleted).
- **Ballot results still to enter:** Tennessee's three amendments entered 2026-12-09 from the final unofficial counts
  (the owner: "the uncertified results look pretty confident"; states/tn/ballot_results.json, 67-76% yes); the official
  sites answer 403 to programs, so swap in certified figures only if the owner reads them. Virginia's Question 1 (HJ 1) carries "the result challenged in court" while the Tazewell
  suit over its ballot wording goes on: drop it when the case ends (states/va/NOTES.md).
  Tennessee's three 2026 amendments are marked unofficial: swap in the certified figures (sos.tn.gov) and drop the
  mark once certified. California's November 2026 results entered 2026-12-15 from the certified Official Declaration of the Vote (Props 1, 2,
  4, 5, 43: SB 417, ACA 20, SB 42, SCA 1 of 2023, ACA 22).
- **Follow-up emails: sent 2026-12-16** to Alabama, Virginia, West Virginia and Georgia (notes/data-requests.md). Look
  for answers about 2026-12-30 (or Jan 5). Illinois answered 2026-12-07 (FTP only). Drafted 2026-12-17, the owner may
  send: South Carolina (to Jon Postiglione, the LSA's Chief of Technology, 2026 Legislative Manual; no email printed:
  call (803) 212-4490 for it) and Utah (no named contact published: the OLRGC staff directory in a browser, or (801)
  538-1408). Kentucky's KRS 61.874 request went 2026-12-17 (below). Ask the owner whether the 2026-12-14 LegiScan email
  went out.

### The owner's lists: review as new bills are filed (the owner, 2026-12-09)
- Lists: the AI list (/by/judith-hubbard/ai, slug ai-bills-that-i-m-watching, key in ~/.judith_ai_list), the Earth
  list (/by/judith-hubbard/earth, slug i3mzzr4vd2, key in ~/.judith_list) and the New York AI list (/list/muaby8j34g,
  "New York AI bills", 10 bills; key in ~/.judith_ny_ai_list, from the owner 2026-12-11). The New York AI list keeps no sides (the
  owner, 2026-12-09: don't copy them); its tenth bill, S10685 (FOCUS Act), was added to the AI list with support.
- When: early January 2027 as sessions open, then every few weeks while legislatures sit (Jan–Jun), and whenever a
  listed bill is signed, vetoed or dies.
- What: propose new bills one at a time with votes and named backers and opponents (memory sides-need-evidence); never
  set a side without her yes. Update notes when a bill's story changes, without current-status phrases. Check the New
  York bills on Hochul's desk (S6954, A6578, S8451, S9934, A9581; A9349 and A11560 not yet delivered).
- **About 2027-01-10: federal bills filed again** (the owner, 2026-12-06): the 119th Congress ends 2027-01-03 and its
  bills die. Swap in the 120th's numbers with her OK: the 13 Congress bills on the AI list, and on the Earth list HR1849,
  HR4482, HR4791, HR6184, HR2881, S1958, and S320/S4822 if the House doesn't act (HR2211 was cut 2026-12-09). The site's
  "Filed again" (merged 2026-12-08, a7c2a2d5) now suggests refiled versions: use it, and check each match by hand.
- Both reviews finished 2026-12-09: the AI list (90 bills, 11 sections) and the Earth list (her decisions: HR11015
  stays oppose with a shortened-PhD note; MI SB394/SB396 oppose with notes naming the House Democrats' alternative; MI
  HB5669 added with support; MO HB41, FL SB56, NJ A5246 and MI HB5103 no side, notes text-only; HR5577 and HR2211 cut;
  HR471 note "cutting environmental review and limiting court challenges"; HR2385 stays support; all sourced note
  corrections made, and A11560's note fixed on both lists). January: when Michigan's 2027-28 session opens, swap HB5669
  for its refiled number if it comes back (Reps. Price, Glanville, Foreman, Grant; package HB5664-5669) and fix the two
  Senate bills' notes.

### New since 2026-12-10's evening
- **Her lists (2026-12-11):** SB 27 and SB 13 (California) are on the AI list with no side, New Jersey A5042 on the Earth
  list with support. Texas HB 1201: add if it gets a hearing. SB 27's and SB 13's sides: look again once their texts'
  limits are filled in and supporters and opponents are on record.
- **Not now (the owner, 2026-12-11: "a bit premature"; look again once people have logged actions):** no badges; instead one line atop "Your actions", "This year you
  contacted legislators about 6 bills. 2 became law, 1 was vetoed, 3 are still moving."
- **Issue pages' wrong matches (2026-12-11):** about 3% of some 500 matches read; eight topics fixed. Left: bills that name
  a subject in passing (California AB 1895, a list of hazards; budget and appropriations bills).
- **California SB 27 (2027):** the site's "What it does" shows only its trade-secret part; AB 1's note on the AI list
  leaves out its other main parts.
- **The site check:** "Check the published site" ran 2026-12-11 14:54 UTC (passed); see that it runs after the next publishes.
  "Check who is in office" (2026-12-11 18:22 UTC): handled the same day (Arkansas's successors in states/office_known.json, Colorado's download run).

### In progress (2026-12-11)
- Louisiana (2026-12-14): the Dec 12 runoffs are in (Firment, Miguez, R; elected.py rerun). When Cleo Fields (S14) is
  sworn in and Miguez (S22) and Firment (H22) resign in January, the Legislature's own members list changes and the site
  follows; check data/la/members.json then and fix the Senate note in states/elected_2026.json.
- "What changed in this version" for North Carolina, Michigan and Ohio: built, filling in over about 8 runs each.
- **Home page in Google** (the owner, 2026-12-10): new icon, site name, title and description; after Google reads the page
  again (Search Console, "Request indexing"), look about Dec 15.
- Downloading: New Hampshire's and Wisconsin's older "What it does" (item 1); Arizona's 2025-26 measures sent to voters
  (item 18c); Connecticut's committee vote sheets (2-3 days) and Florida's House's (about half a day); Connecticut's
  photos (185 of 187, from the caucuses' sites: states short of photos may have such sites too). Open States' last special sessions (item 9a): its daily limit reset 2026-12-11 00:00 UTC, not resumed yet.
- **After the live checks' publish (2026-12-11):** Montana's next download should log "2023: veto polls: 1 of 1" and HB 5
  of 2023 read "Override failed on all 11 line-item vetoes"; Mississippi's JR 201 and JR 1 (third 2026 special session)
  shown as adopted by both houses; Tennessee's HB 308 of 2025 no longer "Set aside"; AZ HB 2096 of 2024 "Voted down on the
  floor". Read the publish's data_check LOOK "at one house with both houses' passage and nothing saying the versions
  differ" across states (new). Left from the checks: NJ A1040 (veterans' rides paid from the Casino Revenue Fund) taken
  off sports betting 2026-12-11 (issues.py EXCLUDE). After Arizona's next publish: HB 2096 of 2024's February 13 vote
  reads "29–28 (1 not voting, 2 seats empty)" and HCR 2038's June 15 line "Senate reconsidered the third reading".
- Older years after 2026-12-12 08:03 UTC: FL, then WV, then VA light-history what=true runs, one at a time.
- January, as each state's main page moves to its 2027 session: an outgoing member's old address (ny, us) says "No longer in
  office" and a new member's opens their full page (docs/features.md, "New and outgoing legislators' pages").
- January: cf_usage.py's daily count (legislators' pages now come from the Function).
- "What changed in this version" beyond New York: Illinois is filling (the job's "1,912 files left" at one request every
  10 seconds; 0 of 970 amended bills worked out on 2026-12-09): read a few bills once in. North Carolina built
  2026-12-10 (464 bills of 2025-26, 1,505 editions, about seven runs; check its "editions left" falls to 0, then read a
  few). Michigan built 2026-12-10 (993 bills, 2,334
  files, about eight runs; the same check). Ohio built 2026-12-10 (343 bills, 1,232 texts, about six
  runs; the same check). Florida waits (PDF texts, its crawl delay spent); Pennsylvania couldn't be sampled (403). From January
  2027 New York's and California's 2025-26 pieces stay while 2027-28's grow: keep the publish's count under 19,500.
- Committee votes by member: Connecticut and Florida's House built 2026-12-10; Indiana blocked (ask
  apitoken.request@iga.in.gov), the rest not published (notes/committee-votes-survey.md).
- Bill-view review step 2, one `billBody(b, ctx)` for every view (notes/bill-views-review.md section 4): not done, and not
  worth it before sessions open (2026-12-20). Visitors would see no change; the drift fixes (step 1) and the parity test
  test/card_parity.js (step 3, 826c41a2, in check.sh) already keep the views alike. Do it only if card_parity keeps
  catching new differences.

### Small carried-over fixes

### Calendar files and hearing video (2026-12-03, live; notes/hearing-video-survey.md)
- Each reader's LOOK count ("hearing videos for ... bills": Congress, Louisiana, Maryland, the Minnesota Senate, New
  Jersey, DC, Massachusetts, Wyoming, Nebraska, North Dakota, South Dakota, Texas, California, North Carolina, Michigan,
  Arizona): not read yet. Arkansas (1,158 / 177 / 1,391 / 180 bills with a meeting video, 2023-26) and Oregon (1,187 and
  1,287 meetings with a recording in 2023 and 2025) are filled in (run log 2026-12-09). In January: Kansas's and
  Maryland's "Livestream" on upcoming meetings, Nevada's "View", Arizona's "50 shown are all new" log line, Michigan's and
  Arizona's committee links once agendas pass.
- **Wisconsin video: left out (the owner, 2026-12-03: "leave it out"):** WisconsinEye asks viewers to make an account and
  may close after 2026. Look again in spring 2027.
- Next: Florida in January 2027 (the Senate's video list once committees meet); Texas House committees meeting twice a
  day told apart by the House minutes' file times (states/tx/NOTES.md); Michigan's 2025-26 committee meetings from
  legislature.mi.gov's numbered meeting pages; Arizona's earlier recordings (POSTed pages at the crawl delay); the rest
  of the survey's maybe list.

### Legislators elected in November: what's left (checked live 2026-12-09; the table is in notes/sessions-2027.md)
Party lines are right in WV (30-4 / 79-21), NH (15-9 / 293-106-1), OK (40-8 / 75-26), AL (24-10-1 / 74-31), CA (32-8 /
68-12), TN (27-6 / 69-30), ME House (87-61-3). Left, each switching by itself when its source lists the new members:
- Members without an email or form on the live site (looked at again 2026-12-09): West Virginia 43 (the rosters, read
  daily, still 2025-26's; no 2027 directory; the address pattern isn't published, so none guessed: states/wv/NOTES.md),
  New Hampshire 212 (the General Court's 2027 files and House pages still list 2025-26; next_court()), Tennessee 22 and
  Oklahoma's 7 new senators (Open States or LegiScan's 2027 people; oksenate.gov still a Sucuri challenge; `stale()`:
  check weekly), Alabama 24 (the alaleg.gov request, below), Nevada 1 (Gallant: the 84th's list and page give none).
  Fixed in branch worktree-agent-ad033caa8088c290d, live after the next download runs: Idaho 18 to 0 (the lists hold
  2027; roster_pages() reads the new page addresses; new members get their page's contact form; their phones are on
  those pages too, not yet read: point members() there), Pennsylvania 29 to 4 (the members lists' "Contact Member"
  pages; the 4 senators-elect have none). New York has none missing.
- states/elected_2026.json to update when decided: Texas House District 93 (the winner ruled ineligible December 4) and
  District 61's recount, Georgia House 103 and 161 (contested).
- Maine: Senate District 29 is the one seat still empty on the live site (21 and 30 are now placed).
- Hawaii: Brenton Awa (S:23) still shows as Republican (he left the party Nov 6; no official list read gives party).
- Tennessee's Senate leader: McNally left on Nov 3 (LEADERS still names him; Jack Johnson from Jan 12, LEADERS_NEXT).
- California: on Dec 12 check A:72 (Kluwe, 924 votes) and the rest against the certified Statement of Vote
  (sos.ca.gov) and re-run states/ca/elected.py if anything differs.
- North Dakota's 20 list no phone anywhere official (states/nd/NOTES.md); Hawaii's 8 new members have no page until
  January; Nevada's Danielle Gallant (Senate 20) lists no email (the other 60 have one, live). Pennsylvania's 29 newest
  members have no phone anywhere official and 4 senators no email or form (feeds, palegis.us pages and caucus contact pages
  read 2026-12-10): look again in January.

### Can be done now (ranked by value: people affected, then how soon sessions need it)
0. **Members-elect photos (2026-12-12, 5955757e):** after the next download runs, read each state's "Add photos" log for
   "two people of that name fit" lines and settle them in photos.py's `INCOMING_PICK`; New York is skipped (photos.py's
   data/ path for ny) — fix so its members-elect get photos too. Also: the alerts Worker reads 12 followed legislators a
   run (members follow, c735c2a4): raise before emails open to everyone.
1. **Older years' "What it does" on GitHub:** all done 2026-12-12 (Kentucky, Wisconsin 2017-21, New Hampshire 2016-22,
   Florida and West Virginia 2018-22, Virginia 2017). Issue recall in the light years measured again: 87% (was 85%;
   issues_recall.json, c62fce78). The /issues/ index no longer has a year row (the 2026-12-03 redesign: plain links with
   this year's counts); each issue's All years view already runs from 2015 with its notes, so nothing more to add there. Also `redo` for Indiana's and Kentucky's twins; after Dec 12, `-f overrides=true` for me,
   tn, ri, ok, vt, dc; Kansas 2015-16 still has 217 laws against the official 219.
2. **Fiscal headlines in other states:** TX, UT, NC, MO, LA and VA checked 2026-12-10 (notes/fiscal-notes-survey.md).
3. **Second-round fiscal notes:** checked 2026-12-10 (Delaware, Maryland, Michigan, South Carolina, North Dakota: coverage,
   65 notes read by hand, the errors fixed; notes/fiscal-notes-survey.md, "Checked again"). Left: after a day
   of downloads, that Delaware's re-read headlines are back (135 before); the coverage chart's "Coming" cells (item 8).
   Later, if wanted: Washington's Department of Revenue tables, Delaware's revenue and named-fund notes.
6. **"Waiting on money" leftovers:** Texas's budget sections built 2026-12-10 (states/tx/gaa.py: laws the budget sets money
   aside for). Arizona's line is live (states/az/NOTES.md); each January its Senate money committee's name; naming
   Appropriations behind a policy committee still needs convert.py to keep pending assignments. Later: Michigan's fiscal agency analyses ("FISCAL IMPACT"), Pennsylvania's fiscal notes (palegis.us, by
   printer's number). By hand when it comes: Minnesota's `fundCal.newGov` (2031), Maryland's new-governor rule (2031),
   Maryland's 2027 budget days from the roll calls in March, NC's `fundCal.released`, NJ's `fundCal.later` (2030),
   Michigan's `fundCal.newGovernor` and Pennsylvania's `fundCal.firstTerm` (2031 if a new governor is elected in 2030).
7. **First GitHub results to read:** Washington's ESSB 5693 of 2022 veto letter read by OCR (`veto messages:` line;
   data/wa/vetoes/2022/2022-veto-5693.txt starts "[read from a scan by OCR]"); Nebraska's 11 letters on the bill pages;
   (Georgia checked 2026-12-10: 830 and 611 leads, all texts read.
   No more to come.)
8. **The coverage chart** (claude.ai/artifact/2zaBRMjgXLDch13k6ghsWR): version 16 published 2026-12-09, measured from
   the live shards after the 23:51 UTC publish (58 cells: fiscal notes, video, "What changed", AZ/OK/GA summaries, 2027
   pages, money steps, veto letters, NV emails, CA seated, MD/VA ballots). Next update: January, when Arizona's,
   Louisiana's, Maryland's, Minnesota's and Wyoming's video cells ("January") and Illinois's "What changed" fill in.
9a. **Special sessions 2015-22:** survey and sources in notes/special-sessions-2015-22.md. The special
   bills already in the old years (AK, CT, ND, MN) are marked and out of statistics (special.py's mark_light()). Seventeen
   states' added 2026-12-10 (that note's "Done since"), and California's 2015 (76 bills, 8 laws) and Texas's 2017 (562, 12);
   then, the same day, GA, KY, LA, IN, MO, AR, KS 2016, VT and IA's, with CT's and ND's marks completed;
   left: the LegiScan states' and Hawaii's; Alaska's marks checked against a list (akleg.gov didn't answer); and Virginia's, Kansas's, Alabama's and
   Arizona's specials through the Open States API with the owner's key (2026-12-10: about 975 bills read, scratch os/;
   the 250-a-day limit stopped it; left: VA 2021 II and 2022 I, and VA pages whose sort ties repeated bills).
9. **File count: solved 2026-12-09**, 9,784 files against the 19,500 stop (docs/hosting.md).
10. **The daily contacts audit** (tools/contacts_audit.py): work through its table on GitHub's copies (`gh workflow run
    copy-data.yml -f state=<st>`); left: PA (29). MO's 155 were fixed 2026-12-02 (checked 2026-12-10: 163 of 163
    2027 representatives with phone and email; its 2027 senators are still the outgoing ones until the Senate's page changes
    in January, and 61 new representatives have no photo yet).
11. **Look for each state's official data service before crawling its website** (2026-12-01, after Arizona's webmaster
    pointed to www.azleg.gov/xml/legservice.asmx, which the survey never found): for each state read from web pages or
    under a crawl delay, look for an API, web service or bulk files, and ask the legislature when one is barred.
12. **The odds chart's headline** can drop its "In 2023-24" qualifier for Nebraska, Virginia and Michigan once the third
    ending reads light sessions' `partOf` (build_data.py's outcomes() already counts it).
13. (Live checks of 2026-12-02's publishes: done 2026-12-11, "Done recently".)
14. **From the review of New York's LRS** (2026-12-02; "the owner doesn't use it"): (2) does nyassembly.gov publish the
    Assembly's floor calendars openly (better than the Rules-agenda estimate)?; (3) statutes: later, "bills that change
    this law" (links on the site since 2026-12-03, notes/statute-links.md); (4) speed of the Senate API vs. LRS, only if
    a public way to check exists; (5) bills before 2015: low value, not planned.
15. **Omnibus bills, the rest** (docs/features.md "Acting on omnibus bills"): Kansas's laws that went to conference and Missouri's
    House laws done 2026-12-10 (after the next download run, look at /ks/ and /mo/; Kansas 2023-24's conferences have no
    briefs to read); a dead bill's text
    inside a same-session law's text (Minnesota: needs the bills' texts, as California's); Minnesota's special-session
    summaries cite nothing; a summary of a version other than the law's year is skipped (SF 2511 of 2026); bills marked
    only by a law's list, a summary or PART_OF have no day, so no news (giving them the law's day as news is a page
    change: ask the owner); a summary saying a bill went into one that isn't a law isn't read. Congress and New York
    have no asks: their records don't say which bills went into the NDAA or the budget.
16. **Small ones:** data_check's LOOK lines were read by kind and fixed or explained 2026-12-10 (docs/data-traps.md).
    Left: 2026 vetoes with no message in the data (CO 12, CA 10, FL 8, AZ 5, DE 4, ME, MS and OR one each: not errors; add from
    notes/vetoes-by-hand.md's sources as they appear); Oklahoma committee votes a little over their committee's size
    (probably another committee's, under LegiScan's label; no second source);
    NY S3591 of 2025, reported and defeated in the same committee on one day (shown as reported).
    Reconcile the 87 LegiScan queries counted on the owner's computer (58 on 2026-11-30, 7 for
    Arizona 2017-22's topics and 22 for Minnesota's older years on 2026-12-01) with GitHub's count. Noted with the ballot
    results (2026-11-30), not yet looked at: "Delaware's explainer says 'the Legislature'; CT and HI's alternative routes
    drawn as one passage."
16a. Done 2026-12-15: email alerts open to everyone (notes/email-alerts.md); Resend's webhook works (a bounce removed
    2026-12-15); the privacy wording is live. 2026-12-17: 2 subscribers; the Worker caps sends at 95 a day; the owner
    gets a note per new subscriber. The history below is kept for reference. Was: **Email alerts: built, hidden, tested by the owner only** (notes/email-alerts.md; not to be public until she says so).
    She approved the email's look 2026-12-10. Built 2026-12-11 (hidden as before): the link in an opened bill; the
    button opening the contact box; meetings moved or gone from an agenda (the data can't say "canceled"); signing in on
    another browser; bounces and complaints; bills that died when their session ended. Left for her: set up Resend's
    webhook and its secret (notes/email-alerts.md, "Bounces and complaints"); approve the privacy wording (proposed there);
    the owner tests alone for now (2026-12-11: no other testers). See that the first real morning email came.
17. **From the review of other trackers (2026-12-02), left:** (c) email alerts: 16a. (e) **Watchlist on
    more than one device** (none by design; the shared-list path covers part). (f) **Public tallies of positions** where
    a legislature publishes them (NV's Opinion Poll reports, the NY Senate's aye/nay, VA House and TX House comment
    compilations). Not planned: keyword alerts (the owner chose issues only), lobbyist-only features.
18. **From the coverage chart's gaps, left:** (b) testimony links: Rhode Island's House Small Business page prints
    "@rillegislature.gov" (a typo; left out until fixed); Vermont's House Appropriations page names no Committee
    Assistant; can't yet: Iowa (an upcoming meeting's submit link: January 2027), Kansas (Cloudflare challenge, from
    GitHub too), Wisconsin (no address published), Michigan and Minnesota Senates (email; not determined); Illinois's
    hearing pages stay unread (www.ilga.gov blocks programs; the webmaster said FTP only, 2026-12-07). (c) **Arizona's
    laws sent to the voters** (built 2026-12-10): after the next download, check that Propositions 316-320 show with their
    results. (d) "What it does": Arizona 33% (bill texts: 3,210 left on 2026-12-09, about 11 a run once
    the staff summaries are read); Alabama 88% and Alaska about 91% are as far as their sources go; Mississippi measured
    and not wired. (f) **Photos still short** (2026-12-10, after the caucus sites and member pages went
    into photos.py): New Hampshire's gc.nh.gov didn't answer from GitHub (its members' photos are linked anyway, about
    85 real ones of the 369 missing (the rest have none there); the 200 new House members have none until the General Court posts them); the rest are mostly
    members elected in November, with nothing official until January: West Virginia 43, Missouri's House 61, Montana 32,
    Alabama 22, South Carolina 18 of its 35 (its /images/ is barred), Oklahoma's Senate 8 (oksenate.gov's firewall turns
    programs away), Georgia 2, Hawaii 7, Nevada 4, Indiana's House Republicans 5. In January, count again.
    (g) **Committee agendas, Georgia's Senate** (only in a
    gated API: asked 2026-12-03, notes/data-requests.md). (h) **Became law inside a bigger bill** is "Not recorded" in
    most states (Missouri and Kansas now have it; Massachusetts's folded bills are one record with the new draft: the
    chart could say so); next would be text comparisons as California's.

### Ideas waiting on the owner
- **"Why it matters" on bills site-wide (idea, the owner 2026-12-08):** a short written statement of why a bill matters
  (what it would change, who it affects, whether it's a first or a model others copy), like the notes on her lists, but
  on bill pages everywhere. To work out: which bills get one (live bills on issues, landmark laws, bills with many
  watchers?), how it's written and checked (the bill's own record and text; nonpartisan, no positions; marked as the
  site's own words, unlike "What it does", which names an official source), how it's kept current, and where it shows
  in the panel. Mock first.
- **First steps for visitors:** the prompts went live 2026-12-05 (a1cf0ec5: star nudge, a decision near, follow a
  list). Read 2026-12-17 (40 days, people only): 11 contact boxes opened, 9 drafts, 6 copied, 5 to the governor's form,
  but 5 stars and 2 actions logged; so the star line after a copied message went live that day. Read the engagement page about Dec 19 (tools/engagement.py: did they turn visits into stars, follows,
  drafts?); the design question (what a first-time visitor sees) waits for real traffic and February's re-weighting
  (`python3 tools/goatcounter.py --days 30`).

### Waiting on a date
- **About 2026-12-12: Cloudflare and search engines:** the owner set AI Crawl Control right on 2026-12-09 (Googlebot and BingBot
  had been refused). Check with them: no Block for 66.249.x / 157.55.x / 207.46.x, and the 403 validation passes.
- **Search Console: done 2026-12-15.** The sitemap read successfully 2026-12-10 (453,019 pages). Look at Pages
  (indexed counts) and Performance in January.
- **Bing Webmaster Tools: done 2026-12-15.** The sitemap read successfully 2026-12-13 (475.8K addresses, no errors or
  warnings); pages show "Discovered but not crawled" or "Not discovered" in URL Inspection while Bing works through them.
  Look at Search Performance in January.
- **About 2026-12-13:** Utah's data request (no answer recorded; the owner chose no follow-up through the form; a
  follow-up drafted 2026-12-17, above).
- **2026-12-15:** New York's scheduled last day into data/session_calendar.json (the Assembly calendar; again Jan 6); US
  Congress, a law moving Jan 3; Hawaii's session calendar (again Jan 20) (notes/sessions-2027.md). Ballot results again
  (California's after Dec 11; any still missing above). South Carolina's LSA follow-up (drafted 2026-12-17, above). Illinois, Georgia and South
  Carolina follow-up emails (Georgia sent 2026-12-16; Illinois answered).
- **About 2026-12-20: Arizona's staff summaries backlog** (the az job's "bill summaries: N read now, M left": 1,388 left
  on 2026-12-09 at about 12 a run); then read a few against the documents. After January 2027, when Open States is
  dropped for Arizona, the API listing of file names (fetch.py's call to summaries.api_index) must keep running.
- **Alabama from Open States: built and on 2026-12-16** (states/al/NOTES.md, "Open States as the fallback"; it replaces
  the Dec 22 LegiScan switch below, which stays as the second fallback). Checked 2026-12-17 on all 1,046 bills of 2026: stages,
  votes and (after reading them from the bills' covers: Open States has none) cosponsors match; only Act numbers and
  name forms differ (NOTES.md). Left: (2) read the first GitHub run's log ("Open States has no 2027rs session yet" until it appears);
  Open States' key (250 a day, shared): since 2026-12-16 Hawaii and Arizona ask it only while their official downloads
  are failing ("Open States not asked" in their logs), and the scheduled cross-check skips a run within 20 hours of the
  last (GitHub started one 18 hours late, so two ran on 2026-12-16: 140 requests, the day's limit reached); (3) when 2027rs
  appears, check a few bills by hand; (4) the shared key's 250 a day: ask Open States for more if Alabama's session
  runs short.
- **(Superseded by Open States, 2026-12-16) 2026-12-22: Alabama switches 2027 to the LegiScan backup if alaleg.gov hasn't answered (the owner, 2026-12-08).**
  alaleg.gov/graphql answers 403 since ALISON moved (2026-12-02); the request went to websupport@al-legislature.gov
  2026-12-02, follow-up 2026-12-08. The live site shows a calm "known wait" until 2027-01-15 (bc6decdd); alaleg.gov's
  pages have no members or committees (dab715ec). If no answer by Dec 22: in states/al/profile.py set `SOURCE =
  "legiscan"` and push (states/al/NOTES.md, "LegiScan as a fallback"; the LegiScan job then adds Alabama itself), then
  `python3 states/al/legiscan_source.py --compare 2026` on a copy of the LegiScan job's data (copy-data.yml,
  state=legiscan) and read every difference before 2027's bills are trusted. Cost: about 35 queries a month out of
  session, 300-450 in January-February 2027, about 1,500 a month March-June. Note the dataset suspension above: the
  backup's first 2026 dataset needs getDataset to work. To switch off when access returns: `SOURCE = "alison"`, then a
  full run of 2027 from the API. Prefiled 2027 bills arrive about January; the session opens 2027-03-02.
- **End of December:** Oklahoma's older texts, read through LegiScan in December only (legiscan.py's
  `read_old_texts()`, laws first; the title reader checked and fixed on 1,378 bills 2026-12-17; at 2,752 of about 6,400
  queries then, so about 95% of laws and vetoes by Dec 31): glance at the sample titles again, then copy
  data/ok/light_texts.json over (copy-data.yml, state=legiscan), `python3 states/light.py --what ok`, commit
  (states/LIGHT.md).
- **The dated list for January is notes/sessions-2027.md's "January 2027 checks" table** (KY's last day Mar 30, MT's
  May 1, Congress's Jan 3, Schumer and Todd Johnson, NH's POSITIONS, all 36 governors' races, 21 new governors entered).
- **January 2027** (the january-2027-checks memory; notes/sessions-2027.md, notes/january-2027-leaders.md):
  - The first week: each state's run log for "a new session not listed in full yet"; the downloads and freshness checks;
    the daily accuracy check (tools/accuracy_check.py) for the first weeks; LegiScan's monthly budget with every session
    live (and the datasets working); Missouri's batch rewrites and run times.
  - Session dates, with the day to look: Nebraska's calendar, DC's 2027 meeting schedule (Jan 6); Wisconsin's
    session-schedule resolution (Jan 8); Georgia's adjournment resolution, sine die and Crossover Day (Jan 12);
    Virginia's adjournment and crossover, cal2027_2.pdf (Jan 14); Washington's cutoff calendar, Vermont's crossover (Jan
    15); Kansas deadlines, Minnesota committee deadlines, Oregon chamber deadlines, Texas rule deadlines, West
    Virginia's calendar, Indiana's rules, Arizona's Senate timeline (Jan 20); North Carolina's and Arkansas's
    adjournment resolutions (Feb 15).
  - Leaders and governors on their days: Nebraska's Speaker (Jan 6), Texas's Speaker (Jan 12), Illinois's Speaker and
    North Carolina's Senate leader (Jan 13), Iowa's governor's day if the oath is Jan 15; Florida's weighin.html
    "Online:" line and profile.js once Donalds's contact page exists (Jan 5; profile.js switches to flgov.com by itself);
    Maine's govReach and weighin.html for Pingree (Jan 6; maine.gov answers 403). New governors (`GOVERNORS`);
    states/ny/profile.js govPronoun "She" changes with the governor.
  - New York's Senate after Andrea Stewart-Cousins's death (2026-11-27): Shelley Mayer leads from 2027-01-06
    (LEADERS_NEXT, 390b24ab); when the Senate's list drops her or a successor is seated, remove VACANT's "S:35" ("Senate
    District 35: vacant" meanwhile).
  - D.C.: on January 2-5 the 27th Council appears (CouncilPeriods) and its first copy is whole within a run or two. If
    LIMS fails for days, build from `DC_SOURCE=legiscan` and put `dc` back in legiscan.py's command.
  - Floor calendars: check each new reader on a live calendar (notes/floor-calendars-survey.md's "January checks").
  - The money step: read the lines on a few live bills in each state (it shows only on live bills; AZ, TN, MD, MN, CO's
    plain words went live 2026-12-06; Maryland bills whose money starts in a later year keep "the money for it would come
    in a later year's budget", the owner, 2026-12-07). New York (states/ny/NOTES.md, states/ca/NOTES.md): check that
    money.py finds the 2027 budget bills' days (exec, 30-day amendments, one-house "B" prints, passage), that
    `STATE.budgetSeason.testimony`'s addresses are still the hearings', and in January-March that
    states/ny/budget_prints.py reads the 2027 prints (the job's log: "Budget prints 2027"), that the governor's bills come
    before the one-house day is known (all "gov"), and read the first "A similar measure is in the governor's budget"
    lines live. Not done, on purpose: predicting which NY bills go to a money committee (55% precise, 30% recall) and
    budget asks for NY policy bills on budget subjects (needs the budget Parts' text: recommendation 3).
  - Budget calendars for Wisconsin and Ohio (states/wi/money.py, states/oh/money.py): that `budget()` finds the 2027
    budget bills once introduced (Wisconsin's "constituting the executive budget act", Ohio's main operating bill,
    money.py's `MAIN`), that Wisconsin's 2025-26 joins the measured sessions, and that contacts name the new Finance
    chairs.
  - Virginia's budget amendments: budget.py finds 2027's budget bills and member requests once public (about January
    22), the report day is read from the history, and the first runs finish the texts within the job's 30 minutes.
  - Vermont: LegiScan reads Vermont bills only for new roll calls (legiscan.py's own_copy()).
  - Omnibus asks: Minnesota's and Nebraska's first weeks (the fact lines, the window, this session's omnibus named once
    it's introduced, a starred bill now part of one following it in the Watchlist and /your-bills/).
  - Arkansas's representatives' own phones: redo for the new House (search again, or the owner's browser with Claude in
    Chrome); 25 found for the old one, 6 keep the House's lines.
  - Source delays once sessions start (2026-12-02): measure how long each source takes to show a day's actions, as done
    for Congress (states/us/NOTES.md "Recent actions"): Iowa, the LegiScan states, Illinois (files synced nightly),
    California (daily zip), Missouri's House; compare with each legislature's own page for a few bills that moved that
    day.
  - Testimony and comment forms for the states left out (notes/testimony-systems.md; docs/features.md "Speaking up at a
    hearing"): Connecticut, Colorado, Hawaii, Michigan, Wyoming, Iowa, Illinois, South Dakota and the rest, each until a
    link can be confirmed. Alaska's robots.txt bars ClaudeBot. South Carolina: read data_check's journal lines after the
    first session days (new layouts?).
- **Late January 2027:** Hawaii from the Legislature's own pages (states/hi/capitol.py, data.capitol.hawaii.gov, from
  2027 on; states/hi/NOTES.md): the Hawaii job's log ("capitol: ..."), data/hi/capitol/2027/complete, then `python3 -m
  states.hi.compare_sources 2027` and `data_check hi`. Open States stays the fallback until the official copy is whole and
  checked; problems with the beta API go to Travis Morita, as he asked.
- **February 2027:** redo the plan's weighting with real visits (tools/goatcounter.py's `hits()` gives every path's count).
- **April 2027:** California's suspense lines first show; check that the hearing's day comes from the committee's list.

### Waiting on others
- **Arizona's web service** (credentials arrived 2026-12-05; agendas, members, chairs and the documents index moved to
  it, 86a65b42, 5c2bbe7f). Bills and votes (step 5) copy beside apps.azleg.gov's (states/az/fetch_service.py, 15 minutes
  a run): on 2026-12-09, 2026 had 8 bills left and 2025 all 1,790 to read. Once data/az/legservice/<year>/complete
  exists for 2025 and 2026, copy the data, rerun the comparison (NOTES.md, "Bills and votes from the service") and ask
  the owner about switching (AZ_BILLS=service); conference committees aren't in the service (ask the webmaster, or keep
  apps.azleg.gov for those few bills).
- **South Carolina's roll calls:** robots.txt bars /votehistory (found 2026-12-01; fetch.py's VOTES_PAUSED, every vote
  kept). The owner asked the LSA 2026-12-01; the follow-up is drafted (to Jon Postiglione, above). Since 2026-12-06 the House and Senate Journals
  give the roll calls (states/sc/journals.py; 99.7% found). Left for the LSA's answer: excused vs not voting.
- **West Virginia: www.wvlegislature.gov answers GitHub again.** The download of 2026-12-09 made 16 requests with no
  failures and listed every session's bills (it had refused GitHub's runners since about 2026-11-23; the owner emailed
  the webmaster 2026-11-30, no answer recorded). Tell the owner; watch a few more runs before calling it settled (the
  relay question is moot while it lasts). Its older years' summaries (drafters' notes) can be tried again.
- **Data requests with no answer:** Tennessee (OLIS, 2026-11-24, follow-up 12-02), Oklahoma (2026-11-24), Maine
  (2026-11-24), Rhode Island (2026-11-30), Utah (2026-11-24), Georgia (2026-12-03), Virginia's LIS API key (2026-12-02,
  acknowledgment only) (notes/data-requests.md).
- **Veto letters** (notes/veto-reasons-survey.md, sent 2026-12-02): Florida's House bills (the House Clerk), Rhode
  Island (the Governor's Office, to post them on governor.ri.gov), Tennessee (the follow-up to OLIS), Virginia's 45 May
  vetoes of 2025-26 (the LIS API key, also for floor calendars).
- **Hawaii:** tell Travis Morita (ticket 10584) if 2026's pages stay unreadable (measurenotfound since the archive move).
- **Connecticut and D.C. older years' links**, **Minnesota's Revisor** (enacted texts; it didn't answer the owner's
  computer): nothing to do until it answers. Minnesota's leftovers there: 2017's elections summary's bill list in a
  sentence, and regular-session omnibus bills passed instead in special sessions.

### The owner's decisions
- **Hawaii's REST API credentials:** whether to request them (needs her name, email and accepting its beta Terms); not
  needed for the pages.
- **Veto letters by hand:** decided 2026-12-07: filled from published copies, each naming its source (news outlets'
  copies not used); 5 filled (22a57b48: RI 3, DE 1, FL 1), 81 left (notes/vetoes-by-hand.md). Still hers: Indiana's
  HEA 1002 of 2024 (hook ready: states/in/vetoes_by_hand.json); the Texas Register on the Portal to Texas History
  (robots bars ClaudeBot by name) for future sessions; Texas's official 2019 totals (lrl.texas.gov, gov.texas.gov, both
  barring ClaudeBot): ask if needed.
- **South Carolina** if the LSA says no (above). (West Virginia's relay: not needed while its site answers GitHub.)
- **The seven open questions on the second ten issues** (Owner's list item 1, below).
- **Albany leftovers in Cloudflare** (2026-12-02): switch off `albany-cron`'s timer (Workers > albany-cron > Triggers; it
  calls a workflow that ignores it). Later, once she is sure, delete the `albany-lists` Worker and its KV `LISTS` (copied
  to state-lists 2026-11-22). Keep albanybilltracker.org's forwarding pages and /welcome/ny/.
- **Leftover GitHub branches:** the owner may delete the remote branches worktree-agent-ab28b0a100b4b3151 and
  worktree-agent-a46771ca073aca745 (still there 2026-12-09; deleting was refused to the agents).
- **Uptime alerts (launch checklist item 8, docs/hosting.md):** the owner, 2026-12-02: "I think we can wait on this."
  Offer again later (no date set). (Item 7, Stripe's website address, was done 2026-11-22.)
- **SEO** (notes/seo-plan.md; done 2026-11-28: bill addresses serve the tracker with the bill's text, bill sitemaps,
  Legislation markup, issue-page openings, legislator h1s, preview titles). Left: her Search Console export
  (Performance: queries and pages), measure in a month (after the Dec 12 check above); links from groups and the press;
  statebilltracker.com 301.
- **Floor calendars, Texas:** the courtesy message is optional.

### The plan, in order (the owner, 2026-12-01), where each step stands
Built from the coverage chart but "weighted by how many people a gap affects (population), how much it matters during a
session, when it matters, and whether it can be done well; not every chart cell is equal." Visitor counts were too thin
to use (launched 2026-11-21): redo the weighting with real visits in February.
- December, before sessions open: (1) session readiness and accuracy: schedules on, opening day done, the daily accuracy
  check built 2026-12-02; left: leaders, governors and 2027 calendars on their days (Waiting on a date; December's three
  Speakers done 2026-12-09). (2) Twin bills: in progress. (3) Constitutional amendments: done. (4) November's certified
  ballot results: Maryland and Virginia done 2026-12-09; Tennessee waits on the owner (blocked site); California after Dec 11.
- During sessions (January-May): (5) floor calendars: built, January checks left; (6) committee votes: in progress;
  (7) "What it does": Arkansas and Oklahoma done, Mississippi measured and left out.
- "Not deferred to summer (the owner, 2026-12-02: do these now, ranked by value)": (8) veto reasons: done in 25 states,
  5 more by hand, the rest waiting on others; (9) older years' summaries and bills that became law inside larger ones:
  California wired; the LegiScan one-off failed (datasets suspended) and the runs above are to restart.

### Long-term (the owner's to-dos, kept as she gave them)

- **Twin bills:** every bicameral state now paired or measured and left apart; Arkansas paired 2026-12-02 (a4cb52f: 33 pairs
  2023-26, 20 of 20 checked). Counts read 2026-12-10: fine.

- **Committee votes, second pass (2026-12-02 late; notes/committee-votes-survey.md "Second pass"):** built Congress's
  House side (names from House reports printed as text: 52 of 748 votes in the 118th, 47 of 797 in the 119th) and
  Minnesota's House (minutes). Not possible now: Georgia (no tallies published), Minnesota's Senate (tallies only).
  Third pass 2026-12-10: Connecticut and Florida's House built (check in a few days that the first copies finished:
  "tally sheets read" and "House committee votes" in the download logs); Arizona 2023 done. Left: Indiana (ask IGA for the vote sheets). DC: built 2026-12-02
  (Can be done now, item 5).
- **Pro: sign in and sync (the owner, 2026-12-18).** The free site stays without accounts: everything in the browser, and
  "Saved in this browser" on Your bills copies it once to another device (a link; nothing stored). Sign-in with email and
  syncing stars, sides, actions and lists across devices is for Pro. Design talked over 2026-12-18: stars readable by the
  server (the emails need them); sides and actions end-to-end encrypted (a new device approved from one already signed in;
  lose every device and they're gone), so neither the owner nor a leak or a legal demand can read who opposes what or whom
  they contacted; little kept, deleted when unused or on sign-out; "new sign-in" emails and "sign out everywhere"; sync
  only on change. One-page description for the owner to approve before building. The bill emails' existing star sync
  between signed-up browsers stays as is, unadvertised.
- **Before Pro (a paid tier: alerts, exports, team lists) can launch (the owner, 2026-12-17).** The plan: the owner's doc
  "State Bill Tracker Pro: a one-page plan" (claude.ai/artifact/YQ3ZXKJ2m73fcein2rAiKQ); the sources' terms:
  notes/data-terms.md; the 2026-12-14 discussion: the pro-plan-history memory. A state not cleared by launch stays out of
  Pro's features at first (the free site unchanged); Pro needn't wait for the slowest one.
  - *Commercial-use review, item by item (2026-12-18; sources' terms in notes/data-terms.md). Each is its own decision:*
    1. [ ] **LegiScan (TN, RI, OK current sessions only).** The owner, 2026-12-18: avoid rather than ask (the 2026-12-14
       email was never sent: "I suspect that they will say no"). Finished sessions (older years' light records, Maine
       2023-24) and the VT and DC fallbacks don't matter for Pro (it's about bills being tracked now). Move TN, RI, OK to
       Open States' public-domain bulk files (a day behind in session) plus the official pieces (RI's floor votes, law
       numbers, roster; OK's House votes and, if allowed, the Secretary of State's file), mid-January if their
       legislatures haven't answered. Losses: TN co-sponsors; RI committee votes; OK staff summaries and Senate
       committee votes.
    2. [ ] **Open States' API** ("free for research and civic use"; Plural also sells a "Commercial API", no price
       posted). Nothing paid may rest on it: Arizona fully on apps.azleg.gov/the service (being built 2026-12-18);
       Alabama 2027 to the bulk files (or the Legislature's answer); Iowa's first copy (official journals and pages
       filling in); openstates_check.py to the bulk files. *Sent 2026-12-19 (notes/data-requests.md), widened to the bulk files' use in Pro and finding new file names; before
       that, not sent (the owner: "I won't send the email right now"):* ask contact@openstates.org for the Commercial API's terms and price, subject "Commercial API pricing for a
       small bill-tracking service (statebilltracker.org)", to keep TN, RI, OK same-day in Pro. Open States' data page
       promises bulk bill files "will update monthly" (seen about daily). The bulk files themselves: public domain, fine.
       *Rechecked 2026-12-19:* /data/ still says "public domain dedication"; the session file lists now need a login
       (the files stay public at data.openstates.org); the login's terms, open.pluralpolicy.com/tos/ (2021): "No
       attribution is required ... We make no copyright claim over any of the data", nothing on commercial use. Plural's
       own terms (pluralpolicy.com/terms-and-conditions/, 2026-09-29) bar commercially exploiting or scraping "Services"
       but don't name Open States, and /data/ links the Open States terms, not them. New bulk file names come from the
       API (openstates_actions.py's legislative_sessions): for Pro, read them from the logged-in list or ask.
    3. [ ] **Kentucky** (KRS 61.874, a state law): the agreement, next item. Fallback if never answered: Open States'
       bulk copy (a lawyer's question whether the law reaches a third party's copy).
    4. [ ] **South Carolina** ("personal, not commercial, uses"): asked 2026-12-18 by email to lsa@scstatehouse.gov
       (with a data feed or the /votehistory permission; notes/data-requests.md). No answer: SC stays out of Pro.
    5. [ ] **Alaska** (permission to reproduce): ask, or AK stays out of Pro.
    6. [ ] **Arizona** (webmaster's permission, 2026-11-24) and **Hawaii** (IT's permission, 2026-12-01): tell them
       about Pro and ask again; **Utah**: courtesy note (credit in exports too).
    7. [ ] **Oklahoma's Secretary of State** (execleg.sos.ok.gov): robots.txt ends with the site's own "User-agent: * /
       Disallow: /" after Cloudflare's Allow (and "Content-Signal: ... use=reference"); the daily download is off
       until the owner decides (ask the office, or leave it off). Chapters already taken stay.
    8. [ ] **New York Senate** (CC+: commercial use allowed if it doesn't "relate to political fundraising"). Facts and
       bill texts are outside it; what it protects is Senate-written prose: New York's "What it does" (the sponsor
       memo's purpose and summary, states/ny/fetch_bills.py). In Pro that prose travels in email alerts and exports;
       team lists only show the pages. The site won't fundraise; the owner, 2026-12-18: pass the text on with the
       original limit stated. So: a line in Pro's terms, in exports carrying that text, and in alert emails' footer for
       New York bills ("New York Senate summaries may not be used for political fundraising").
    9. [ ] **Ballotpedia photos** (2026-12-19: photos.py now looks past them for the member's own page and
       Wikidata/Commons, and each state's photos step prints "Ballotpedia photos left"; Maine 6 → 2. Was about 400 legislators. **2026-12-20, every state's job: 56 left**, New
       Hampshire 39, South Carolina 7, Maine and Nevada 2, Delaware, Florida, Kansas, Michigan, Oklahoma and Tennessee 1; the
       rest 0. Non-commercial only; linked, never copied): Pro members see
       them on the same pages. Replace them with legislatures' official photos or Commons (photos.py already uses both),
       which settles Pro and any ads; or ask editor@ballotpedia.org.
    10. [ ] **Reread** the DC LIMS key terms and Indiana's MyIGA key terms.
    11. [ ] **Credits carried into Pro and exports:** Utah, Minnesota, Commons photo credits (or leave photos out of
        exports), LegiScan's CC BY while any LegiScan data remains. Virginia: never the LIS API.
    12. [ ] **GitHub Actions** (free minutes because the repository is public; Actions are for building and running the
        project): fine now; if Pro grows, pay for minutes or a small server.
    Cleared: Congress's sources, the Census Bureau, Open States' bulk files, Texas, California, Illinois and the other
    legislatures' public files, Ballotpedia's ballot results, Wikidata, GoatCounter, Cloudflare, Stripe.
  - *Ethics (the owner's guardrails, 2026-12-14):* one public price for everyone; no sales to Tompkins County or bodies
    the Legislature funds; no county staff, time, email or title in the business; list the income on her disclosure;
    recuse from any vote touching it; a short note to the ethics board.
  - *The business:* accounts (the site keeps nothing personal now: a privacy policy and terms of service for paid
    accounts), payments (Stripe, already used for contributions), the paid features themselves, and the wording (never
    "nonprofit"; the free site stays nonpartisan and uncluttered).
- **Kentucky: a commercial-use agreement for Pro (the owner, 2026-12-17; sent 2026-12-17 through the contact form, notes/data-requests.md; if no answer by about Jan 5, call 502-564-8100).**
  KRS 61.874 (and KRS 7.520 for electronic access) make commercial use of the LRC's records unlawful without an agreement:
  a certified statement of purpose and a contract, the fee set from the Commission's costs (estimated a few hundred
  dollars a year, possibly nothing, at most a few thousand). The free site needs none. Letter drafted 2026-12-17 (subject
  "Permission for commercial use of legislative records under KRS 61.874 (statebilltracker.org)": the paid service,
  how the site reads apps.legislature.ky.gov/record/ at one request a second, asking what's needed, the fee, and whether
  it covers the current reading). No email published: call the LRC main line, 502-564-8100, for the Business Office's
  (or the Director's) address; else the form at legislature.ky.gov/Pages/ContactUs.aspx, or mail to LRC, Attn: Business
  Office, 702 Capital Ave., Frankfort, KY 40601. Log it in notes/data-requests.md when sent. Until signed, Kentucky
  stays out of Pro (the free site unchanged). Pro's other steps: the pro-plan-history memory and notes/data-terms.md.
- **Ways to pay for the site, possibly including ads** (owner: to-do, 2026-11-28; 2026-12-01: group invite codes (named
  address, introduction, notes per bill, view counts) stay for now, but the direction is paid accounts for people who want
  to add commentary; anyone can share a plain list without a code; her views so far, 2026-11-24/25: accounts are
  worth considering; legislator accounts are fine ("news organizations get paid for politician ads all the time"); price by
  watchlist size, e.g. $15 up to 40 bills, $25 up to 150, with a free trial; how to handle followers was open; monthly
  giving link: revisit spring 2027). Weigh against the site being
  nonpartisan (site-nonpartisan memory: neutral donation service, not ActBlue) and its plain, uncluttered design: ads
  (which networks allow choosing categories, e.g. no political ads; privacy and page-speed costs; Cloudflare/GoatCounter
  setup), sponsorships from neutral foundations, paid features for groups (shared lists with notes, feeds, alerts:
  the accounts discussion), an API or data licensing, grants (civic-tech funders), the existing Stripe contributions
  (site_meta.SUPPORT). Estimate traffic first (GoatCounter) to see what ads could bring.
- **Cities, starting with New York City** (owner: to-do, 2026-11-27; after the January rush, February or March 2027).
  Model on DC (one chamber plus a mayor's veto; NYC: 51 members, two-thirds to override, a four-year session). Source:
  the Council's Legistar (bills "Intros", histories, sponsors, roll calls by member; NYC's web API needs a free token,
  to confirm); write the Legistar reader once so other Legistar cities (Chicago, Seattle, Philadelphia ...) cost little.
  Show local laws only (no resolutions, land use, ceremonial items), council district maps for "Find your council
  member" (NYC Open Data), party features muted where councils are nonpartisan. Read each site's robots.txt and terms first.
  **Legistar checked 2026-12-17** (webapi.legistar.com: no robots.txt; one request a second, as statebilltracker.org;
  scratchpad legistar_probe.py): of 46 large cities, 27 answer the open API (Phoenix, Dallas "cityofdallas", Jacksonville
  "jaxcityc", Fort Worth "fortworthgov", San Jose, Austin "austintexas", Charlotte "charlottenc", Columbus, Seattle,
  Denver, Nashville, El Paso "elpasotexas", Boston, Louisville, Baltimore, Milwaukee, Albuquerque "cabq", Fresno,
  Sacramento, Mesa, Kansas City "kansascity", Oakland, Minneapolis "minneapolismn", Pittsburgh, Cleveland
  "cityofcleveland"; San Antonio, San Francisco, Detroit and Long Beach answer but their newest items are years old);
  403 (a key needed, or not on Legistar's API) for New York (a free key: the owner has it since 2026-12-17; its requests
  must send the User-Agent "GovMeetingsLegistarAPI", Granicus's required name, per the Council's email of 2026-12-18), Philadelphia, Los Angeles and
  Chicago (own systems), Houston, San Diego, Indianapolis, Oklahoma City, Las Vegas, Portland, Memphis, Tucson, Atlanta,
  New Orleans, Honolulu, Cincinnati. Depth varies: Baltimore's ordinances carry the whole path to the mayor's signature
  (no member votes in the API); Seattle's council bills only two lines. Each city needs its own look before it's added.
- **"Most watched" bills** (owner: to-do, 2026-11-29). Stars are counted anonymously in GoatCounter as starred/<st>/<num>
  and unstarred/<st>/<num> (state pages, the front page and Your bills, since 2026-11-30). When traffic supports it: a
  daily job reads the last 30 days (GoatCounter API, ~/.goatcounter_token / a GitHub secret), stars minus unstars per
  bill (`tools/goatcounter.py`'s `stars()`/`most_starred()` already read this, 2026-12-03; that day: 0 stars and 0 unstars
  in 30 days, 146 paths, 481 visitor counts), a list on each state's page and the front page named "Most watched" (not "popular": people star bills they
  oppose), shown only for bills with 5 or more and only when a few pass; watch for one group starring its own bill
  repeatedly.
- **Explaining how bills really pass, with omnibus bills** (owner: to-do, 2026-11-30). Done: the odds chart's third
  ending (2026-12-01); measured and mocked 2026-12-03 (notes/omnibus-explainer.md), and the owner chose all three, built
  2026-12-03 (docs/features.md "Explaining bills that ride in a bigger bill"): How's picture and Statistics' "How
  2023–24's laws passed" for MN, NE, MO, and the committee line paired with the plain odds. Left: the budget calendar as
  a picture for New York (January-April; its records name no bills inside larger ones), with "The budget and bills"
  item 4; other states' pictures once their records name 20 or more bills inside one law (WV's are agency-rule bundles:
  ask the owner first).
- **The budget and bills, beyond New York and California** (owner: to-do, 2026-11-30; order decided 2026-12-01;
  notes/budget-and-bills.md): (1) Virginia done 2026-12-01; (2) "waiting on money" lines (built in about 23 states by
  2026-12-06; leftovers in Can be done now, item 6); (3) predicting which bills will go to a money committee from each
  state's own fiscal flags or fiscal notes, as California's fiscal_committee (measure each before using; New York's memo
  fiscal notes weren't good enough); (4) each state's budget calendar where its budget carries policy (WI, OH by early
  February; then NC, MA, CT, IL, PA, NH, MD and others: governor's proposal, each house's version, conference, passage),
  with asks by season as New York's; (5) "in the budget" matching for those states and California's trailer bills and
  Congress's appropriations, only after New York's matcher reaches its precision bar; (6) late budgets: each state's due
  date and how late it usually runs, so asks follow the real passage day. Prediction, "in the budget" matching and late
  budgets on hold.
- **Following issues, what's left** (built 2026-12-01 after the owner approved the mock: "Follow this issue in [place]",
  Your bills' Issues tab, an RSS feed per issue and per issue and state; docs/features.md's National issues). "2026-12-01,
  the owner: issues only, not free-text searches", so no "Follow this search". Later: phone notifications from the same
  follows (the app/alerts plan); followed shared lists could move into the same tab.
- **Bill links with the sharer's side** (2026-11-29; "· with “I oppose”" beside "Copy link to share"): left, the
  Function's fallback page (billPage) passing the side on by a small script. Watch the "bill-link-copied/side" event
  count before doing more.
- **Older years, left on purpose:** bills with no topic where only an any-subject committee saw them (Arizona's Government,
  Judiciary after 2016, Commerce, Health and Human Services; Vermont 2015-21, about 250 a session; Rules, Ways and Means,
  Appropriations, Finance ...: no precise rule found; states/LIGHT.md); Montana's full titles (one PDF a bill, about 5
  hours a session).
- **New York, parked:** finding bills by typing a law section into New York's search ("Tax Law 606"),
  notes/statute-links.md section 5 (the "also changed by N other bills" line was dropped by the owner 2026-12-03).

## Done recently (moved out of "Open now"; details in the notes each names)
- 2026-12-14: Rhode Island H 7183 / S 2260's December 1 veto override shows as law (Open States as a second source of
  history lines for TN, OK, ME, RI). Issue pages: governor's desk, prefiled and out-of-time groups, a find box, a
  Congress tile, every state by default. Sponsors counted once by chamber (SB 10). A daily check that every bill on the
  published lists is still found (renumberings). Louisiana's December 12 results recorded.

- 2026-12-11: Arizona's empty seats in roll calls (code "vacant", no longer "not voting") and Open States' lost votes and
  reconsiderations read as passages (HCR 2038 of 2024; 50 bills of 2024, two no longer passed both houses): states/az/NOTES.md,
  docs/data-traps.md.
- 2026-12-11: the live-check backlog: the 2026-12-11 publishes (Your bills' folding, a list's top, the news box,
  Earthquakes without Balcones, Mississippi's maps, bills saved under both numbers, the police/child care/heat/minimum wage
  topics, History's last-action date, people in the front page's search, "Members in 2027" on /us/, /ny/, /pa/), the
  2026-12-10 work (TX budget line, 2026 ballot results, ND emails, cost headlines in DE MD MI SC ND, KS and MO bills in
  larger laws, old special sessions, Mississippi's photos, the vote fixes, AZ HCR 2038 of 2024, Alabama's SB 377 of 2018
  and SB 323 of 2022), IL HB 3773's "As changed by", and item 13 (VA's "left in committee" and its 87 KB list part, MO's
  committee votes, MI's journals, NM 2019's three laws, money and testimony rows): all OK. Fixed: the front page's search
  says "governor"/"people" for a governor or president; Mississippi counts a second house's plain passage as passing both
  (JR 201 and JR 1 of the third special session); Montana's HB 5 of 2023 polls (11 files, one per item: fetch.py);
  Tennessee's "Set aside" after a later committee vote (`heldUndone`, 76 bills); a floor vote lost reads "Voted down on the
  floor" (AZ HB 2096 of 2024); Trends' "Peaked at" names the share where another year had more bills (NM teachers); "In the
  X Committee since" dates from the last referral (NJ A1040). docs/data-traps.md has each.

- 2026-12-10: the owner's six (cost notes in DE, MD, MI, SC, ND; Missouri's contacts; special sessions 2015-22 in 17
  states and CA, TX; votes that look wrong; KS and MO bills in larger laws); Kansas's passages read again (urgent);
  Arizona's laws sent to the voters; the twins' counts and Georgia's "What it does" (830 and 611, all texts read) checked;
  the failed publish checks of 2026-12-10 (ND, MS, CO); ND's emails need nothing (all 141 of 2027's members have one).

- 2026-12-09: the small carried-over fixes (docs/data-traps.md's 2026-12-09 entries): NY S700B of 2017 vetoed (the
  governor's steps from the history, not the milestones); Maine's SD 771 no longer passed by the Senate (a passage
  reconsidered and failed, for every LegiScan state's key dates); IL "What it does" leads with a "Reinserts ... with
  changes" amendment (HB 3773); AZ HB 2175 on the AI issue (OVERRIDES: AI only in the bill as introduced); CA titles
  without the trailing period; MT line-item poll tallies (HB 5 of 2023); the chair asked to vote, not to schedule, once a
  bill is on a posted agenda (MA S3288); Preview left out of Share ▾ on the list's own page; `#statFunnel` a plain box
  (axe); card_parity ny:A7620's list "wrote" declared (no follow-ups on someone else's list). Congress's differ levels
  (only HR 4931 on GitHub's 12-08 check, now a 30-day LOOK) and HR 1849's latest action (6d5433f8; live: Mar 5, 2025)
  were already done. New data_check checks: a veto in the history short of the governor, a passage reconsidered and
  failed still flagged, titles ending in a period.

- 2026-12-09: December's Speakers entered as LEADERS_NEXT: Lori Houghton (VT, House Democrats' nominee Dec 5, 81-19; from Jan 6) and Blake Carpenter (KS, House Republicans' nominee Dec 7, 37-29; from Jan 11); Idaho re-elected Moyle and Anthon (Dec 3), nothing to enter. Certified ballot results: Maryland's Questions 1-3 (76%, 69%, 62% yes) and Virginia's Questions 1-3 (HJ 1 63% with a court challenge noted, SJ 3 58%, HJ 2 and SJ 2 57%) (fcae8e98). Tennessee's still open (blocked site).

- 2026-12-09: bills rewritten onto another subject ("gut and amend") marked in NC, CA and IL, with IL titles from the new Act and the same-day history order (merge 8e255779); live with the 19:25 UTC publish.
- 2026-12-09: private suggestions to a list's author (merge 2bfa9612; the Worker deployed) and watchlist bulk actions: every bulk add asks first, no Edit mode, Undo for unfollow, a deleted log entry and Clear all sides (merge 16dc72f2); both live 2026-12-09.
- 2026-12-09: Issue/Topics at the bottom of every opened bill (99d4a941); the list pages (6b8dbc99, 7201877c: Only bills still moving, Add the N still moving, State headings link, Sections first, 7-day dismissable Undo ...); "it's up to them" (3d18e5b9); visitors' browser-extension errors not counted (bbfda7a4).
- 2026-12-09 (checked live): legislators elected in November sit with the right party lines: WV 30-4 / 79-21, NH 15-9 / 293-106-1, OK 40-8 / 75-26, AL 24-10-1 / 74-31 (said 23-11-1 until 2026-12-10), CA 32-8 / 68-12 (A:72 Kluwe, A:32 Couch, 504c0820), TN 27-6 / 69-30, ME House 87-61-3; Oregon's and Massachusetts's Ways and Means chairs named per house. What's left is under "Legislators elected in November".
- 2026-12-09 (checked in the run logs): second-round fiscal notes read (Delaware, Maryland 2023-26, Michigan's re-read, Utah 1,006 of 1,006); Alaska's analyses (182 + 210 bills); Georgia's bill-text leads read; California's "What changed" complete (3,428 of 3,428), Texas, Washington and New Jersey's nearly (2,928 / 1,319 / 1,248 bills read); D.C.'s LIMS reading changed bills ("period 26 ... 44 details read").
- 2026-12-09 (checked): Alaska's governor link works for the new governor ("Email the Kreiss-Tomkins Administration").
- 2026-12-08: "Filed again": a dead bill's refiled version in the next session, naming the new sponsor, with "Watch the new one" and "Switch to the new bill" (merge a7c2a2d5, efe91e96).
- 2026-12-07: hearings count as a bill's latest step and in History (AK SB 124; merge e1d0437b); Nevada members' emails decoded (merge b479cd5f; 60 of 61 live); veto letters under the road and 5 more by hand (982b98f4, ac1348ea, 22a57b48); Illinois's webmaster declined hearing ids (abb643c5).
- 2026-12-07: Congress titles were not a bug (related bills' titles in the raw files; 6a933c4a).
- 2026-12-06: the money step in plain words for every state, AZ, TN, MD, MN, CO included (merge 3525fdc4: 1a0422cb, 0282b4c4, 44521a9d); Tennessee's "Re-ref." check (9c3abbfb); the wording review (a69f991f, 7bca9e15); paired bills count as passed both houses only where one bill did, with the stalled pair's line (5305d3cd, ff51ad94, cab4110c); Washington 2015-20's companions as one record (35cee2f5, e945c62b); South Carolina's and Utah's roll calls from the Journals (3b5db3fb, 6008bcc8).
- 2026-12-05/06: first steps for visitors (a1cf0ec5); chapter numbers on issue-page laws (ea6c2624); side picks counted (c37c9cc4); History shows no future dates (95542f5a); cards show "Your legislators" by the panel's rule (aba77133, 826c41a2); Arizona's web service credentials, then agendas, members, chairs and documents (86a65b42, 5c2bbe7f); Stahl Hamilton's vacancy (23b62d18); the versions' difference (d786271d); issue year pages folded (c95c3150, 18,227 files); the "why it's here" line on Your bills' issue lists (2f995dd9).
- 2026-12-03/05: "What changed since it was introduced" for New York (50063952), California (10f5684e), Texas (8a399e15), Washington (cf604451), New Jersey (91dae08b), Illinois (c79b549f; filling), and on the previous session's page (a1c4242f).
- 2026-12-03: Nevada SB 428 of 2023 (2024 Question 5) approved, 68.5% (061b1255).
- 2026-12-02/04: Congress's Senate Democrats' leader (Schumer from 2027-01-03, 99ac3208); New York's Senate leader Shelley Mayer from 2027-01-06 (390b24ab); D.C.'s and Vermont's "Where the data comes from" (e89c7d0).
- 2026-12-03: "Passed in different versions" read in every state (WA, MI, OH added; AL, AR, CT, OR, WY, RI zeros checked; the chart's "None this session").
- 2026-12-03: New York's "also changed by N other bills" dropped by the owner ("Drop it"; branch worktree-agent-a035197c7355f73cc not merged).
- 2026-12-03: older years' outcomes settled (states/LIGHT.md, "Laws against the official counts"): Massachusetts
  2021-22's veto sweep finished (7,405 histories; 564 laws = the session laws' 564 chapters, 5 vetoes, 27 returned with
  amendments never taken up); Texas 2019's 1,429 laws and vetoes all agree with their FTP histories, and its 56 vetoes
  with the journals (run on GitHub: the Texas hosts don't resolve from the owner's computer; light-history.yml's new
  `settle` input).

- 2026-12-02: DC's committee votes by name from the committee reports the LIMS API links (the owner's decision that day;
  states/dc/reports.py, states/dc/NOTES.md).

- 2026-12-02: the money step ahead, "To pass it" / "To fund it" (NY, FL, NV, HI, WA), live by default after the owner's mock and fixes (4f68cd4; docs/features.md).
- 2026-12-02: testimony and comment links at a posted hearing in 12 states, tips cut to about 40 words, Washington for public hearings only, phone scripts in drafts (7866835).
- 2026-12-02: your legislators at the governor's or President's step, override odds, quiet thank-yous (5fbda78, 8cc0dbb, f41a6bc; notes/override-odds.md); issue lists show the passage that matched (1247eee); the front page's topic filter (d01ba91); committee sponsors' wording (a776f2c).
- 2026-12-02: Arizona "What it does" from bill text merged (a882ed8, merge cb33ba4); Arkansas from bill text (dc11e6c); Oklahoma's staff summaries for every bill (b1b9e31); Mississippi measured again and left out (320eef7).
- 2026-12-02: amendments going to the voters fixed from the record (removed, withdrawn, scheduled; twins' "died" lines; 3fa5aa6); ballot results for about 30 states where certified (4930f7a, 9355b70, 3d9034e); Connecticut's 2024 Question 1 (5ac93a2); Colorado's 2023 Amendments G and H (188b54f).
- 2026-12-02: constitutional amendments tracked in Colorado and Vermont, Connecticut's second adoptions (eb403bf, 8585bf5, 1b08b98); AK, MA, MI, MT, RI checked: none sent to voters in 2023-26 (7602a72).
- 2026-12-02: the checked publish's failures fixed: Idaho minutes (b3d9098), Illinois "Dr." (c3904e4), AZ/OK prefiling counts (1fabb43), North Dakota's departures (0f503d7).
- 2026-12-02: the daily accuracy check (b43c2e6, 8856b21, c467473, 21a63cb); Connecticut over HTTPS with per-file freshness (287e26b); Virginia's newer last actions (5346c01); Missouri's "Voted Do Pass" (c580f6c); Congress from the Congress.gov API (fcd80a8, 89d3145); NY and CA downloads failing silently fixed (da60a20); GOATCOUNTER_TOKEN secret (a40fd25).
- 2026-12-02: floor calendars built in every jurisdiction the survey found possible (8c1c73d; notes/floor-calendars-survey.md); January checks are under "Waiting on a date".
- 2026-12-02: governors' veto reasons in 25 states (0c4a1f1 and the states' commits; notes/veto-reasons-survey.md).
- 2026-12-02: identical House and Senate bills joined in MA, MI, NC, AK, OH, AZ, CA, VT, GA, NM, WY, OR; every other bicameral state measured (a587830; docs/features.md). Wisconsin and Illinois 2026-12-01 (3314983, 1239587); Mississippi's older years (46eaca4).
- 2026-12-02: California's bills whose text became law inside another bill (c4b7e8d); a bill that became law inside a larger one shows that outcome (749247d).
- 2026-12-02: legislators now in office seated (`seated()`): North Dakota's 70th, Delaware, Indiana, South Carolina, Florida, Nevada, Pennsylvania (f149ef2, f3b704e). The live check is under "Can be done now".
- 2026-12-02: Arizona 2023-24's committee roll calls by name from apps.azleg.gov, merged into the Open States records (states/az/NOTES.md); fills in on GitHub, 300 bills a run.
- 2026-12-02: Arizona 2023-24's final dispositions now read on GitHub (the az job's "final dispositions from the bill list"), so its "passed in different versions" marks use them.
- 2026-12-02: older years' "What it does" beside a summary: TX 2015-19, NV, IN, DE, ID, LA 2015-21, MO, KY 2015-16 (4c6c521; states/LIGHT.md); UT 2016/2021/2022, MI 2015/2019, MN 2015, WA 2015 on 2026-12-01.
- 2026-12-01: older years' "became law inside a larger bill" for Connecticut (0 in every session) and D.C. (2017's B317, 6 bills; db7e666); NE, VA, MI, MN earlier the same day (1aa7778, ba21374).
- 2026-12-01: Hawaii from the Legislature's own pages, with its permission (201eefb; checks in late January); following an issue and issue RSS feeds (47833ad, 4894cca); Virginia's members' budget amendments (60e9ec1); opening day holds no state back (7d6a241); the January schedule switched on (eab7eee, 52360c9); LegiScan datasets downloaded only on GitHub (e9b871b).
- 2026-12-01: the review's confirmations: New Jersey's 37 veto messages and Arkansas's 25 own phones live; New York 2015-16 live (issues `nodata` no longer lists ny, checked 2026-12-02).
- 2026-11-30/12-01: Cloudflare's 500 deploys a month settled (direct uploads aren't counted) and bill pages' CPU time measured: moved to docs/hosting.md's launch checklist item 1.
- Issue pages back to 2015: every state and year from 2015 has data on the live site (checked 2026-12-01, issues/summary.json's `nodata`), except Wisconsin 2019-22 (rerunning) and New York 2015-16 (merged 2026-12-01, live with the next publish). Colorado's older years join up on GitHub's data (its 2023 is there). Minimum wage's older matches: 26 of 30 right, as later years.
- "Every version's summary" link: every state looked at (2026-12-01); Congress, California, Texas, North Carolina, Ohio and Minnesota have one; the rest left out, each with its reason (the footer's page already holds them, no page per bill, or one summary only): states' NOTES.md and the 2026-12-01 commit c5b9bb5.
- "First screen without titles" (Minnesota, New York, Nebraska, Virginia): the test was wrong, not the site; test/ports_check.js now sorts by the latest step as the page and the build do (2026-12-01).
- The lists admin page at statebilltracker.org/manage (launch checklist item 5): routes /manage and /admin/* on the zone to the state-lists Worker (lists_worker/wrangler.toml; the token got "Zone: Workers Routes: Edit" 2026-12-01); the workers.dev address stays for every state's listsApi.
- New York 2015-16 as light history (2026-12-01; states/ny/light.py, data/light_2015.json.gz): the Senate's API, 267
  requests; 12,458 records, 1,108 laws (chapters 1-589 of 2015 and 1-519 of 2016, none missing: NYPIRG's and the
  Legislative Gazette's counts) and 225 vetoes (the API's 226: 129 + 96 + the NYRA pocket veto of 2017-02-01; S1555 shares
  a record with its signed 2016 version). states/ny/NOTES.md, states/LIGHT.md.
- Older history (2015-2022): written and checked against official or press totals in every state (states/LIGHT.md has each); gap left is Wisconsin 2019-22 (Open now); New York 2015-16 written 2026-12-01 (above).
- Coverage audit gaps (2026-11-26 report): done 2026-12-01; roll calls named (KS, MT from journals), contacts, NJ veto dates, voice-vote wording (Congress, NH). Not doable from the record: voice votes in WI, ME, MA, VT (their histories never say so). Off the list by the owner's decision.
- South Carolina's members: party and office from the 127th's own list and pages, else the Election Commission's candidate records (2026-12-01; states/sc/NOTES.md). Left: 18 representatives-elect wait for the House to assign offices.
- Older years' "What it does" reruns: done (2026-12-01; states/LIGHT.md); the per-bill runs still going are under "Older years' summaries, one request a bill".
- Bills about one place: 299 more local bills of 2023-26 placed (2026-12-01); about 240 left unplaced on purpose (regions with no fixed counties in law, population classes with no city named, bodies whose name gives no place), shown to everyone, the safe side. Off the list by the owner's decision 2026-12-01; details in docs/features.md's places paragraph and the states' NOTES.md.
- Illinois's line under "Not yet sent to the governor" covers bills returned with the governor's changes too (2026-12-01).
- Passed both houses in different versions (`differ`/`conf`): every state, Arizona last (2026-12-01, from apps.azleg.gov's actions and final dispositions; 21 wrong marks of 2023-24 fixed); Texas's twin records checked (each state's NOTES.md).
- New Mexico's older history (2015-22) rewritten with the coded ActionText and committee names (2026-12-01); 2017's 15 bills left at the governor's desk settled from the ActionText (e304a0c).
- Trends: New Mexico re-picked with 2015-26 (five subjects, Trends shows; 2026-12-01); Florida and Arkansas 2026-11-29; DC still empty (notes/trends.md).
- The governor's deadline under "Not yet sent to the governor", every state, DC and Congress (`waitingLine(live)` in each profile.js, from the constitution; dates only when fixed by law or in `dated`; 2026-11-30, ab70141).
- South Carolina's lost parties, phones and offices restored (2026-11-30, 6dac01f; GitHub's download 2026-12-01: 170 of 170 with a phone).
- Older years' outcomes: about 445 bills left at the governor's desk settled from each state's record (states/light_settle.py, 2026-11-30); laws undercounted in Open States' files fixed against official lists, MA 2015-20, MI 2015-22, MN (2026-12-01; states/LIGHT.md); topics from committees and titles at build time (light_topics()).
- 2015-16 for 21 states, TX 2017-18, AR 2017-18, FL 2017, WV 2017, VA 2022 written from LegiScan's datasets (states/legiscan_records.py; 2026-11-30); MI 2019-20, VA 2018-19 read again; IA and MA 2015-16's stuck bills settled.

## "What it does" (summaries)
- **New York:** done 2026-11-14 for Senate bills and Assembly bills with a Senate twin (the purpose and summary of
  provisions from the Senate sponsor's memo, data/texts_<session>.json, written by fetch_bills.py). Assembly bills:
  states/ny/memos.py (download.yml, started 2026-11-14; about 11,000 pages, three runs for the first copy).
- **Added 2026-11-14, filling in over the next runs:** New Hampshire, North Dakota (bills passed only), Nebraska, Idaho,
  North Carolina (bills a committee heard), Michigan (bills an agency analyzed).
- **Arizona:** House bill summaries and Senate fact sheets on azleg.gov/legtext: approved and built 2026-11-30
  (states/az/summaries.py, states/az/NOTES.md). The backlog (about 2,150 documents, about 11 a run) fills in over about 16
  days of GitHub runs; check in mid-December that it's done (the az job's "bill summaries: N read now, M left" line) and
  read a few against the documents. After January 2027, when Open States is dropped for Arizona, the API listing of file
  names (fetch.py's call to summaries.api_index) must keep running for the new session.
- South Dakota has no summaries; Rhode Island shows the General Assembly's one-line description (the Legislative Council's
  explanation would cost LegiScan queries: left out).
- **Missouri** House bills' summaries, **Kansas** 2023-24 supplemental notes, **Louisiana** digests: their downloads
  read these as extras, a little each run. Checked 2026-11-30: Kansas's 2023-24 notes complete (598); Louisiana's complete
  but 27 unreadable documents (no longer retried); Missouri's House files were being re-read every run by a batch rewrite
  (fixed: states/mo/NOTES.md). Watch Missouri's run times in January.
- No summary exists in the sources: Alaska (decided 2026-11-08: the sponsor statement is an advocate's case),
  Arkansas, Massachusetts, Mississippi, Montana, Oklahoma, Maine, Vermont (LegiScan has bill texts, not summaries).

## States not yet on the site
- Iowa (2026-11-14): legis.iowa.gov's firewall stops each GitHub run after about 45 requests. The first copy now comes
  from Open States (states/ia/openstates.py, 100 requests a day, about 3 days), and fetch.py reads every changed bill
  from the official site first, then the rest over the following weeks. Converter to write once the first copy is in:
  official history when there, else the Open States record.
- Open States' bulk files (2026-11-15; states/openstates_bulk.py, each state's bulk.json): Iowa 2023-24 and Florida
  2024-26 and Hawaii 2023-26 imported as first copies.
- Florida built 2026-11-15 (official pages, else Open States' records; laws and vetoes match the Senate's lists). To fix:
  states/fl/fetch.py's parse_reps() sometimes puts 'Part of Orange">' in the counties field (contacts.py cleans it).
  Companion bills are separate records (about 1,100 "died awaiting a floor vote" are tabled companions): consider
  grouping them, as Tennessee's are.
- Hawaii built 2026-11-15 (Open States' records; a page per two-year Legislature; laws and vetoes match the governor's
  announcements). To check: committee codes for 2023-24 and the Senate's 2025 list were written from memory; members
  missing from Open States' people file (Ward, Kidani, Holt); the House's floor ayes are counted as 51 less the noes and
  excused, one too many while a seat is vacant; the shared committee note "few are sent to a second" is wrong for
  Hawaii (86-92% go to two or more): needs a STATE hook.
- Iowa built 2026-11-15 (official history pages, else Open States' records; renumbering chains as one record). Goes on
  the site once GitHub has read the committee pages (data/ia/incomplete). To do: read fetch.py's roll-call PDFs (votes/)
  and members' committee lists in the converter; 2025-26 chapter numbers fill in only as pages are read (56 of 370 now);
  the shared "Passed both houses" box counts a first-passage amendment as "to the governor".
- Florida, Hawaii: downloads running (Florida about 2/3 through 2026's bills; Hawaii capped at 110 Open States requests a
  day); converters not started (Florida's emails from Open States unless the owner objects).

## National issues and search
- notes/issues-draft.md: the owner answered its four questions 2026-11-15 (all as drafted). The rules are issues.py,
  checked over every state's bills (notes/issues-check.md: 26-30 of 30 random matches right). The owner's two answers
  are in (2026-11-15). Built 2026-11-15: each state's build writes data/issues.json (build_data.py's write_issues()),
  issues_site.py builds /issues/ and /issues/<id>/, and the front page lists the issues. Later: issue tags on the state
  pages, the next issues (notes/issues-draft.md), the free-text search.
## Owner's list (2026-11-16)
1. **More issues.** Twenty now (notes/issues-check.md). Candidates are the italic items in notes/issues-draft.md. First
   settle the owner's seven open questions on the second ten (campaign finance, redistricting, DEI's scope, supplier
   diversity, the name "Immigration enforcement", drag-show bills, school-aid "property tax relief"). Each new issue
   needs a check (30 random matches plus a hunt for misses) and rebuilds every state. Past about 40 issues, add a
   "Find an issue" box to the Show picker.
2. **More years back.** Most states show 2023-26 (New York from 2017, California from 2021). Choose between full
   history (every bill, every step) and laws only for the early years. Weigh per state: how far each source goes back
   (Open States' bulk files reach about 2009-2011 for most states; some official files go back decades), download time
   and LegiScan queries, and site size (Cloudflare Pages allows 20,000 files and 25 MB a file per deploy). Laws only
   would serve the issue trends ("how many states passed X, year by year") at a fraction of the cost.
   **Done 2026-11-16:** every state keeps 2023 on (states/window.py: this year and the four before, never before 2023),
   downloading on GitHub. Recommended next (owner agreed it's most useful): laws only back to about 2015 for the issue
   pages ("where this is already law"). Still open: Virginia's 2023 exists only as legacylis.virginia.gov pages (a new
   reader); Arizona's 2023 needs the owner's Open States bulk file (states/az/bulk.json), Florida's optionally (saves
   about 5 hours of pages).
3. **Federal bills (/us/).** Sources: GovInfo's bulk BILLSTATUS XML (every bill since the 113th Congress, 2013-14; no
   key) or the Congress.gov API (free key); House roll calls (clerk.house.gov XML) and Senate roll calls (senate.gov
   XML), member by member; Congressional Research Service summaries for "What it does". About 15,000-19,000 bills per
   two-year Congress, about 2-3% enacted. It differs from states: the President (10 days, Sundays excepted; pocket
   vetoes), 535 members, most bills never get a hearing, and members' "district" is a congressional district.
   **Done 2026-11-16** (the 117th-119th Congresses, live at /us/). Open: delegates titled "Rep." (should be "Del."); a
   Congress line on the issue pages (kept out of the states' counts for now); the 120th Congress's districts once the
   Census Bureau publishes them; whether to keep the 117th (before the 2023 floor); the White House phone and contact
   page unchecked; the cache is about 300 MB.
4. **Front page (2026-11-17):** in progress: a Congress tile on the map, and a star on each state's tile where the visitor
   has starred bills. "Your bills" shows each bill's stage and date; the legislatures' own last-action wording was
   dropped (capitals and jargon): the state pages' plainer wording could come back later.

## Site checks
- The daily site check (site-check.yml) runs on a schedule. Three moderate accessibility notes remain on every state
  (no main landmark, content outside landmarks, heading order); they don't fail the check.
- New York's data check fails until GitHub re-reads the 518 Assembly memos with stray bytes (states/ny/memos.py, fixed
  2026-11-16).
- In progress: the statistics flow chart's percentage labels overlap on thin bars (Congress).

## Fixes found, not yet made
- Moved into "Open now" (2026-12-02): the LOOK lines, the stage name, the Albany note and leftovers, Alabama, source
  delays, the second ten issues' questions.

## Watching
- The download lanes keep chaining every 2 hours, and the quick lane's publishes go out.
- LegiScan's monthly use stays under budget (see the legiscan-budget-plan memory).
