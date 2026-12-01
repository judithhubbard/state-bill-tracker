# To do (started 2026-11-14)

One list of open work. Dated chores for January 2027 are in the january-2027-checks memory; the launch steps are
in CLAUDE.md's launch checklist.

## Open now (updated 2026-12-01; newest first; finished items move to "Done recently" below)
- **The money step, watch it live** (2026-11-30; states/ny/NOTES.md, states/ca/NOTES.md): New York's budget seasons first
  show on bills in Finance and Ways and Means in January 2027 (prep: "include it in the executive budget", due Feb 1,
  2027). Check on the live page in January that money.py finds the 2027 budget bills' days (exec, 30-day amendments,
  one-house "B" prints, passage) and that `STATE.budgetSeason.testimony`'s addresses are still the hearings' (the
  announcement comes in January). California's suspense lines first show in April 2027: check that the hearing's day
  comes from the committee's hearing list. Not done, on purpose: predicting which NY bills will go to a money committee
  (the memo's fiscal note: 55% precise, 30% recall) and budget asks for NY policy bills on budget subjects (needs the
  budget Parts' text: recommendation 3). The enacted budget's Parts are matched, and since 2026-11-30 the governor's and
  the one-house budgets' too (states/ny/NOTES.md). In January-March 2027 check that states/ny/budget_prints.py reads the
  2027 prints as they appear (the job's log: "Budget prints 2027"), that the governor's 2027 bills come before the
  one-house day is known (all "gov"), and read the first matches ("A similar measure is in the governor's budget") on the
  live page; the hearings' testimony row isn't offered for these bills yet.
- **Omnibus asks, the rest** (2026-11-30; CLAUDE.md "Acting on omnibus bills"): watch Minnesota's and Nebraska's first
  weeks in 2027 (the fact lines, the window, this session's omnibus named once it's introduced; and that a starred bill now
  part of one follows it in the Watchlist and /your-bills/, done 2026-11-30: followOf(), follow_targets()); Congress
  and New York have How's tab but no asks: their records don't say which bills went into the NDAA or the budget (CRS's
  "Related bill" lists are too loose); read each other state's LOOK line "laws that took in 5 or more bills" before
  turning on `omnibusAsks` (WV's are agency-rule bundles).
- **D.C. from LIMS, watch the first weeks** (2026-11-30): D.C. no longer spends LegiScan queries (states/dc/NOTES.md,
  "Switched"). Check in December that fetch_lims.py's runs read changed bills (the LegiScan job's log: "period 26 ...
  N details read"), and on January 2-5, 2027 that the 27th Council appears (CouncilPeriods) and its first copy is whole
  within a run or two. If LIMS fails for days, build from `DC_SOURCE=legiscan` and put `dc` back in legiscan.py's command.
- **Bill links with the sharer's side** (2026-11-29): "· with “I oppose”" beside "Copy link to share" (?side=oppose; the
  panel says "The person who shared this opposes it." and suggests that side). Left: the Function's fallback page (billPage)
  passes the side on by a small script; the watchlist's shared lists (/list/) already carry sides ("-"). Watch the
  "bill-link-copied/side" event count before doing more.
- **Passed both houses in different versions, the harder states** (2026-11-29): `differ` (the house whose changes the
  other must agree to) and `conf` (a conference committee asked for since) are set for Congress, New Jersey, California
  and, since 2026-11-29, SC, KS, LA, WV, AL, FL, HI, KY, NM, PA, GA, MA, AZ, ID, MT, ND, DE and the LegiScan states (TN,
  OK, RI, VT, ME: states/legiscan_convert.py's `work_out()`, Maine's `differs()`); each state's NOTES.md has its wordings
  and counts. Also done (2026-11-29, later): the states that reach stage 3 only on enrollment, OR, NC, CO, CT, UT, MD, IL,
  AR, WI, WY, VA, MO, MS, NH, NV, AK, MN, IA, SD, IN, each from its own history wording (the second house's amended
  passage or its message back, the first house's concurrence or refusal, conferences), the twin states MD, VA and MN per
  bill (MD's own ThirdReadingActionOppositeHouse, VA's own history before twins are joined, MN's lead number's
  `work_out()`). What their LOOK lines still list: pairs each passing its own house (MD 7, VA 2, correctly unmarked), and
  IL's HB 3005 of 2025 ("House Concurs", then the sponsor's motion to reconsider, pending: left unmarked on purpose,
  states/il/NOTES.md). Done 2026-11-30: AR's HB 1934 of 2025 (a failed sounding of the ballot undoes the Senate's passage;
  data_check now fails on that trap), NC's S 378 and S 405 of 2025 (the House's committee substitute, "Reptd Fav Com
  Substitute": marked as the House's version), CT's HB 5125 of 2026 ("SENATE RECONSIDERED", "MATTER PASS RETAINED": passed
  the House only), MD's SB 623 of 2026 ("Concurred" but never passed again: the House's version). Still to do:
  - Texas: done 2026-11-30 from its codes (the first house's 806 "Senate/House passage as amended reported"; conference
    codes 715-728): 2021 29 (23 in conference), 2023 20 (14), 2025 8 (4). Its twin records are done too (checked
    2026-12-01): differ/conf are set per bill before twins are joined, and the bill that got further (both houses, a
    conference, a mark) leads the joined record, whose differ/conf are its own; a pair each passing its own house stays
    unmarked (as Alabama's HB 602 of 2025 and Rhode Island's H 7053 of 2024).
  - Arizona: done 2026-12-01 (states/az/NOTES.md). 2025-26 from apps.azleg.gov's own actions (the Committee of the Whole's
    and an additional one's "DPA", concurrence and final votes, conferees and their report, reconsiderations, a house taking
    a passed bill back), agreeing bill for bill with the Legislature's final dispositions: 2025 20 marked (19 before), 2026
    19 (21), none in conference (all 7 conference bills reached the governor). 2023-24 (Open States, no such lines) settled
    from the final dispositions in apps.azleg.gov's bill list: 2023 6 (1 in conference; 9 before), 2024 17 (25 before), and
    11 bills shown as passed both houses now passed one; seven checked against the official records.
  data_check's LOOK line counts each state's unmarked ones.
- **"Every version's summary" link for states** (2026-11-29): `STATE.summaryLink(b)` puts a quiet link under "What it
  does". Done: Congress; California (billAnalysisClient.xhtml, bills heard in committee); Texas (BillLookup/Text.aspx, when
  "What it does" is from a bill analysis); North Carolina (/Legislation/Bills/Summaries/<session>/<H4>, when it's the staff's
  summary). Left out because the footer's bill page already holds the analyses or summaries on the same page: AK, CO, DC,
  DE, FL, HI, IN, KY, LA, MD, MI, MO, MT, NE, NV, OR, PA, UT, VA, WA, WI, WY (NM's fiscal impact report is in the footer).
  Done 2026-11-30: Ohio (the bill's /documents tab, when "What it does" is the LSC's analysis). Michigan and New Jersey
  need none: their footer links already go to the bill page with every analysis ("status, text, analyses and votes") or
  statement and fiscal estimate ("text and statements").
- **Older years' "What it does" reruns** (2026-11-29; states/LIGHT.md "What it does in the older years"): done for CT
  2015-21, MD 2017-22, CA 2015-19, GA 2015-21, OH 2015-19 (and FL/AL twins). Left: New Mexico with its rerun (item above).
  issues_recall.json recomputed after them (light_recall.py --write, 2026-11-29); again after New Mexico's.
- **Older years' summaries, one request a bill** (status 2026-11-30 14:20 UTC: committed on GitHub for AL 2015-22, UT
  2017-22, MN 2017-21, NJ 2014/2016, WA 2017/2019, RI 2015-21; running: RI 2022, NC (redo, 2015 done), WI 2015 (3 s pace),
  NH (about 8 runs); MI 2017's rerun finished without saving: check why; TX waits for its FTP; WV and NM for their sites;
  OK in December via LegiScan. When the runs are in: `light_recall.py --write`, commit issues_recall.json)
  (2026-11-29 measurement, states/LIGHT.md): WI (LRB analyses) and
  MI (fiscal analyses) written 2026-11-29, to run on GitHub (`what=true`, states/LIGHT.md); WV (drafters' notes) waits for
  wvlegislature.gov to answer; NC (LAD summaries), TX (analyses), MN (House Research), WA (bill reports) and UT
  (General Description, developer API) written 2026-11-30, to run on GitHub (states/LIGHT.md: NC `redo=true`, the
  others `what=true`; WA's precision was poor, 15 of 24; since 2026-11-30 its `what` is matched as a long "What it does" (WHAT_LONG): worth running now, as NJ's); also Montana's full titles (one PDF a bill, 10 s delay: about 5 hours a session).
  Each could bring its older years from title-only recall (44-79%) to 83-95%.
  AL, NJ, NH (2026-11-29): written, to run on GitHub: `light-history.yml -f state=al -f redo=true` (minutes),
  `-f state=nj -f what=true` (2-3 hours a session), `-f state=nh -f what=true` (about one year a run, ~8 runs). Skipped,
  with reasons in states/LIGHT.md: KS (old archive gone), MO (small gain, 20 s delay), PA (light titles already long),
  NE (no gain), AR, IA, MT (titles already find what the site finds; MT's full titles not worth 5 hours a session).
  Rhode Island (2026-11-29): written, the Legislative Council's explanations from webserver.rilegislature.gov; run
  `gh workflow run light-history.yml -f state=ri -f what=true` (about 4 hours; run again if it stops). Oklahoma: its
  site bars robots, so LegiScan in December 2026 only (legiscan.py's `read_old_texts()`, laws first, about 7,500 of the
  ~30,900 queries all bills need); check `python3 states/ok/light_texts.py`'s sample titles after December 1's runs, and
  at the month's end copy data/ok/light_texts.json over (copy-data.yml, state=legiscan), `python3 states/light.py --what
  ok`, commit. Rhode Island's full sessions: done 2026-11-30 (states/ri/texts.py; about 20 runs to read 2023-26: check
  its "ri texts:" log lines in the LegiScan job).
- **Illinois's line under "Not yet sent to the governor"** (2026-11-30): "Sent within 30 days of passing; the governor then
  has 60 days" doesn't fit bills sent back with an amendatory veto, which share the row; small.
- **South Carolina's members after the site's redesign** (2026-11-30): party, phones and offices now fall back to the
  2026-11-13 pages (states/sc/parties.json, offices.json); all 170 have both. Left: members seated after that (special
  elections, January 2027) need party from another official source (the State Election Commission's results, scvotes.gov,
  by district) and an office if the new pages never show one; watch whether the list's markup changes again.
- **Older years: outcomes and topics, what's left** (scanned 2026-11-30):
  - Two Alabama bills still "on the governor's desk": SB 377 of 2018 and SB 323 of 2022 (HB 227 of 2016 and SB 392 of 2018
    settled 2026-12-01: died on the governor's executive amendment). Tried: ALISON's Act numbers and enrolled texts, the
    LSA's county local-law compilations, the Department of Revenue's memos (states/al/NOTES.md). The Secretary of State's
    act records (arc-sos.state.al.us) didn't open on 2026-12-01 for the owner's browser either (down, not just blocked; no
    Wayback copy); Justia's Code of Alabama (Title 45, ch. 17, Colbert County) answers 403. Try the SOS site again in a
    week: Act 2022-374 (no bill in ALISON has it; SB 323 may be it) and 2018's acts for Colbert County. Until then both
    stay at the desk (never a law by default).
  - Running on the owner's computer (2026-12-01): Massachusetts 2021-22's veto sweep (`python3 states/light.py --settle ma
    2021` resumes it; should reach the session laws' 564 chapters) and Texas 2019's check of each law and veto against its
    FTP history: 764 of 1,429 read, all agreeing; `--settle tx 2019` reads the other 665 (the FTP drops connections). Then cross-check Texas's 2019 vetoes with the House and Senate journals (allowed);
    the official totals are on lrl.texas.gov and gov.texas.gov, both barring ClaudeBot (not read; ask the owner if needed).
  - Minnesota's 2020 special sessions (20 laws) left out: their bill numbers repeat 2019's, so links would point to 2019.
  - Bills with no topic (worked on 2026-12-01; states/LIGHT.md, "Topics for bills the files leave without one"): Arizona
    2015-22 now from LegiScan's history lines (2015-16 395 -> 217, 420 -> 240; 2017-22 from datasets downloaded for it, 7
    queries: 358 -> 237, 378 -> 251, 400 -> 361, 511 -> 471, 535 -> 478, 508 -> 464); left: Arizona's bills whose first
    committee takes any subject (Government, Judiciary after 2016, Commerce, Health and Human Services), Vermont 2015-21
    (about 250 a session, no committees in the files), and bills that went only to committees taking any subject (Rules,
    Ways and Means, Appropriations, Finance, Capital Investment, IL's "Assignments", MA's "Bills in the Third Reading"):
    no precise rule found.
- **Watch after today's changes (2026-11-30):** Vermont's API copy filling on GitHub (about six runs; fetch_api.py's log)
  and, in January, LegiScan reading Vermont bills only for new roll calls (legiscan.py's own_copy()); Michigan's joint
  resolutions' analyses arriving (states/mi/fetch.py now downloads "SJRF"/"000F" files); Kansas 2023-24 members' votes
  arriving (fetch.py's biennium fix); Arizona's summaries backlog (about mid-December).
- **Older years missing on the live site, what's left** (checked 2026-11-30): Wisconsin 2019 and 2021 (the first run hit
  its time limit when Wisconsin's server stopped answering; restarted 2026-12-01, run 46637419519, resuming from its cache).
  Topics for the LegiScan-read years: done as far as precise rules go (2026-12-01; those counts were the files'; the build's
  `light_topics()` already matched inside names, leaving MA 2015-16 461, MI 2019-20 102, IA 2015-16 163, MN 2015-16 670 -> 635,
  nearly all in committees that take any subject; states/LIGHT.md). And reconcile the 65 LegiScan queries (58 on 2026-11-30, 7 for Arizona 2017-22's topics on 2026-12-01)
  counted on the owner's computer with GitHub's count.
- **Older history (2015-2022)** (2026-11-28; checked 2026-11-29): written and checked against official or press totals:
  CO 2017-22, FL 2018-22 (fixed: budget-project bills read as vetoes), PA 2017-21 (2017-20 from Open States' CSV files),
  IA 2017-21, WV 2018-22, WI 2015/2017, KY 2015-22. Maine 2015-21 fixed against the Laws of Maine statistics (states/me/light_fix.py).
  Maine 2023-26 checked 2026-11-29: laws (every chapter), vetoes and LDs match the Laws of Maine; a page guard now catches
  misses (states/me/NOTES.md). New Mexico: item above.
  2015-16 in CO KS MA MI MN NE SC PA MD UT AZ, 2015-17 FL TX AR WV, 2015 HI IA and VA 2022: from LegiScan's datasets
  (2026-11-30, states/legiscan_records.py), checked against official counts (states/LIGHT.md).
- **Ready for January 2027 sessions** (owner: to-do, 2026-11-28; do in December). (1) Download more often while
  legislatures meet (launch checklist item 1: hourly on weekdays), within Cloudflare Pages' 500 deploys a month (publish
  only on change, or pay; prepared 2026-11-29, off: set `busy.on` in .github/schedule.json, and `deploys_per_month` if
  Cloudflare counts direct uploads: CLAUDE.md's launch checklist item 1); (2) the January checks (january-2027-checks memory): new governors and leaders (LEADERS /
  LEADERS_NEXT, GOVERNORS), each state's 2027 session dates and calendars (data/session_calendar.json and profiles),
  LegiScan's monthly query budget with every session live, Missouri's batch rewrites; (3) New York's Senate leader;
  (4) watch the first week's downloads and the freshness checks closely.
  (5) 2027 session dates (checked 2026-11-30: notes/sessions-2027.md; CO, ME, NE, ND, WY entered in `dated`). Still to
  enter or confirm, with the day to look: New York's scheduled last day into data/session_calendar.json (Assembly
  calendar, by Dec 15 and again Jan 6); US Congress, a law moving Jan 3 (Dec 15); Kentucky's posted 2027 calendar
  (blocked here: read by hand, now); Montana's leadership-adopted draft (legmt.gov unreachable here: read by hand, now);
  Hawaii's session calendar (Dec 15, then Jan 20); Nebraska's official calendar (Jan 6); Virginia's adjournment and
  crossover, cal2027_2.pdf (Jan 14); Georgia's adjournment resolution, sine die and Crossover Day (Jan 12); DC's 2027
  meeting schedule (Jan 6); Wisconsin's session-schedule joint resolution (Jan 8); Washington's cutoff calendar and
  Vermont's crossover (Jan 15); Kansas deadlines, Minnesota committee deadlines, Oregon chamber deadlines, Texas rule
  deadlines, West Virginia's calendar, Indiana's rules (Jan 20); Arizona's Senate timeline (Jan 20); North Carolina's
  and Arkansas's adjournment resolutions (Feb 15). Rules settled 2026-11-30 (South Dakota's 2027 veto day; Nevada's days 103/110; Colorado's opening day fixed and Oregon's kept, 2026-11-30): notes/sessions-2027.md.
  (8) Leaders and governors still to enter on their days (checked again 2026-11-30; notes/january-2027-leaders.md has each):
  US Senate Democrats' leader (Dec 1), VT Speaker (Dec 5), KS Speaker (Dec 7), NE Speaker (Jan 6), TX Speaker (Jan 12), IL
  Speaker and NC Senate leader (Jan 13), Iowa's governor's day if the oath is Jan 15. Governors' contact pages by hand on
  the day (sites bar scripts): Florida's weighin.html "Online:" line and profile.js once Donalds's contact page exists
  (Jan 5; profile.js switches to flgov.com by itself); Maine's govReach and weighin.html for Pingree (Jan 6; maine.gov
  answers 403); Alaska's page titled "Email the Dunleavy Administration" after Dec 7.
  (6) Cloudflare's 500 a month (2026-11-29): the site uploads about 23 times a day (~700 a month; Direct Upload from
  GitHub). The dashboard shows "Workers build mins 0 / 3k" and no deploy counter, so the limit most likely covers only
  Cloudflare-run builds (unconfirmed). If a December upload is refused: Pro (5,000), or set deploys_per_month in
  .github/schedule.json. Switch on the January schedule there ("busy": on) once this is settled.
  (7) Bill pages' CPU time (2026-11-29): the free Workers plan allows 10 ms a request; the dashboard showed 17,240 ms
  for 3,500 requests (~5 ms average). The owner stays on the free plan; the $5 Workers Paid plan (10 million requests a
  month, no 10 ms limit) when cf_usage.py first warns. **Measured 2026-11-29** (live files of NY, CA, TX, US, NJ, 1,200
  bills, current and a past session; arm64 workerd from wrangler pages dev, the handler timed on files held in memory, so
  no I/O counted; and under node with html-rewriter-wasm): a warm cache miss is 1.2-2.4 ms median, 4 ms at the 99th
  percentile (past sessions most: their status pieces are ~250 KB raw, 0.6 ms to parse; status.json, the .p piece and the
  JSON-LD are under 0.3 ms; the rewrite of the ~45 KB page about 0.6 ms). A new isolate's first request was 14-21 ms for
  any bill with co-sponsors: `toLocaleString("en-US")` loaded the locale data (about 10 ms). Replaced by `commas()` (the
  same text; 1,200 pages compared identical): first requests now 2-6 ms, a few 8-10 (past sessions, likely GC). A cache
  hit is well under 1 ms. Safe on the free plan; if the dashboard's average stays near 5 ms after this deploy, look at
  how often isolates start cold (most crawler requests), not the code.
  (5) West Virginia: www.wvlegislature.gov has closed every connection (TLS handshake dropped; browsers too, from
  outside the state) since about 2026-11-23. **2026-11-30:** it answers from the owner's computer (200) but GitHub's
  runners still fail every request ("failed three times": lists, roster, committees; the last copies are kept), so it
  refuses cloud servers, as Georgia's does (which goes through the state-ga-relay Worker). A relay would be a way around
  the block: the owner decides, after asking the Legislature. **The owner emailed webmaster@wvlegislature.gov (cc the
  Director of Reference & Information) on 2026-11-30** (notes/data-requests.md); follow up with the others around 2026-12-08. If still down in mid-December, the owner emails the Legislature's Office of
  Reference and Information (report it; ask whether out-of-state access is blocked on purpose). Don't work around it.
- **Ways to pay for the site, possibly including ads** (owner: to-do, 2026-11-28; her views so far, 2026-11-24/25: accounts are
  worth considering; legislator accounts are fine ("news organizations get paid for politician ads all the time"); price by
  watchlist size, e.g. $15 up to 40 bills, $25 up to 150, with a free trial; how to handle followers was open; monthly
  giving link: revisit spring 2027). Weigh against the site being
  nonpartisan (site-nonpartisan memory: neutral donation service, not ActBlue) and its plain, uncluttered design: ads
  (which networks allow choosing categories, e.g. no political ads; privacy and page-speed costs; Cloudflare/GoatCounter
  setup), sponsorships from neutral foundations, paid features for groups (shared lists with notes, feeds, alerts:
  the accounts discussion), an API or data licensing, grants (civic-tech funders), the existing Stripe contributions
  (site_meta.SUPPORT). Estimate traffic first (GoatCounter) to see what ads could bring.
- **New York Senate after Andrea Stewart-Cousins's death (2026-11-27)**: LEADERS "S" is None and VACANT has "S:35".
  When Senate Democrats choose a leader (expected January 2027), set LEADERS "S" (or LEADERS_NEXT with the start day).
  When the Senate's own list drops her or a successor is seated (special election, or the 2027 session's member), remove
  "S:35" from VACANT (Find your legislators says "Senate District 35: vacant" meanwhile).
- **Cities, starting with New York City** (owner: to-do, 2026-11-27; after the January rush, February or March 2027).
  Model on DC (one chamber plus a mayor's veto; NYC: 51 members, two-thirds to override, a four-year session). Source:
  the Council's Legistar (bills "Intros", histories, sponsors, roll calls by member; NYC's web API needs a free token,
  to confirm); write the Legistar reader once so other Legistar cities (Chicago, Seattle, Philadelphia ...) cost little.
  Show local laws only (no resolutions, land use, ceremonial items), council district maps for "Find your council
  member" (NYC Open Data), party features muted where councils are nonpartisan. Read each site's robots.txt and terms first.
- **Follow up on data requests around 2026-12-08** (notes/data-requests.md): Utah, Tennessee, Oklahoma, Hawaii (ticket 10584),
  Maine (sent 2026-11-24, over the Thanksgiving weekend), Rhode Island (2026-11-30) and West Virginia (2026-11-30). (Vermont answered: key received
  2026-11-30, in use.) Remind the owner if none
  has answered; Utah's matters most before January.
- **SEO** (plan in notes/seo-plan.md; done 2026-11-28: bill addresses serve the tracker with the bill's text, bill
  sitemaps, Legislation markup, issue-page openings, legislator h1s, preview titles). Left: the owner's Search Console
  export (Performance: queries and pages), measure in a month; links from groups and the press; statebilltracker.com 301.
- **Issue pages back to 2015: left over** (built 2026-11-29: states/LIGHT.md "Issue pages", CLAUDE.md "Earlier
  years"). After the first publish: check each early year's state count on GitHub (local data lacked 2023 for the
  one-year states, so locally only 18-34 states had early years). Statistics still skips light sessions past a gap (CO's
  2017-22, whose pages begin 2024; the issue pages show them). Rhode Island's older bills now link to their text as
  introduced on webserver.rilegislature.gov (2026-11-29, `STATE.oldBillUrl()`; states/ri/NOTES.md). Minimum wage's rule picks up bills that only mention it (prisoners' pay, noncompetes for low-wage workers: 26 of
  30 right in the earlier years), as in later years.
- **Watching a search or an issue** (owner: on hold, 2026-11-26; wants more thought on how it fits the watchlist).
  Draft design: a watched search/issue is a feed of candidates, not a second watchlist. "Follow this issue" on issue
  pages, "Follow this search" on the front page's results; a "Following" tab on Your bills with "N new bills" per
  followed item; opening one lists only bills new since last looked, each with the star (adds it to the watchlist, which
  then tracks every step) and "Not for me" (hides it for that search). Kept in the browser like the watchlist; later the
  same follows drive phone notifications (the app/alerts plan). Open questions: free text vs issues (lead with issues:
  checked rules); scope (the state picked when followed); is "Not for me" worth it; an option "also tell me when one
  becomes law". Mock before building.
- **"Most watched" bills** (owner: to-do, 2026-11-29). Stars are counted anonymously in GoatCounter as starred/<st>/<num>
  (front page too, and unstarred/<st>/<num>, since 2026-11-29). When traffic supports it: a daily job reads the last 30
  days (GoatCounter API, ~/.goatcounter_token / a GitHub secret), stars minus unstars per bill, a list on each state's
  page and the front page named "Most watched" (not "popular": people star bills they oppose), shown only for bills with
  5 or more and only when a few pass; watch for one group starring its own bill repeatedly. (Every star and unstar is
  counted by bill since 2026-11-30: state pages, the front page and Your bills.)
- **The budget and bills, beyond New York and California** (owner: to-do, 2026-11-30; research in notes/budget-and-bills.md,
  its per-state table and ranked recommendations; rows marked "(K)" are from general knowledge and must be checked against
  each state's own sources first). In order: (1) Virginia: link members' budget amendments (filed by mid-January, public
  and dated) to their bills and show the deadline; (2) "waiting on money" lines where bills with costs go to a money
  committee and are decided in the session's last weeks (Oregon's Ways and Means referrals, Nebraska's "A" bills, Utah,
  Hawaii, Washington's fiscal committees, Texas fiscal notes...): who decides and when; (3) predicting which bills will go
  to a money committee from each state's own fiscal flags or fiscal notes, as California's fiscal_committee (measure each
  before using; New York's memo fiscal notes weren't good enough); (4) each state's budget calendar where its budget
  carries policy (WI, OH, NC, MA, CT, IL, PA, NH, MD and others: governor's proposal, each house's version, conference,
  passage), with asks by season as New York's; (5) "in the budget" matching for those states and California's trailer
  bills and Congress's appropriations, only after New York's matcher reaches its precision bar; (6) late budgets: each
  state's due date and how late it usually runs, so asks follow the real passage day.
- **Explaining how bills really pass, with omnibus bills** (owner: to-do, 2026-11-30). Think about visualizations and
  explanations of how bills become law when many pass inside omnibus or budget bills: How laws are made's picture and
  Statistics' odds ("pass" rates) currently count a bill folded into a law as one that stopped. Ideas to weigh: a third
  ending in the odds chart ("became law inside a larger bill"), per-committee rates of "made it into the omnibus", the
  budget calendar as a picture (New York's January-April steps), and the share of a state's new law that arrived inside
  omnibus bills. Mock before building; the data is part_of/folded (states/part_of.py, states/mn/folded.py) and omnibus.py.
- **Omnibus bills, and tracking bills that end up in them** (owner: to-do, 2026-11-29). Today states/part_of.py marks a
  dead bill "Passed as part of <law>" only when a record says so (NE, VA, CT, WV, MI, DC wording; MN's popular-vote compact
  by hand). To do: (1) how omnibus bills themselves show (a budget or omnibus law naming dozens of subjects: its panel,
  issue matches by section, Statistics); (2) find more absorbed bills: a dead bill's text inside a same-session law's
  text (needs omnibus laws' full texts; Minnesota's statute pages list each section's session-law chapter, cheap there),
  committee reports or conference reports listing bills folded in, and summaries saying "incorporates HB ..."; (3) done
  2026-11-29: a bill whose history says it went into another (law or not) reads "Now part of HB148", is news that day on
  the Watchlist tab and /your-bills/, and its panel and card show that bill as a row to open in place and star. (1) done
  2026-11-30: states/omnibus.py marks budget and omnibus bills (tag "Omnibus bill"), a law's panel lists the bills that
  went into it, Statistics' odds note counts them. (2) partly done 2026-11-30: Minnesota's omnibus summaries' "[H.F. 764]"
  (states/mn/folded.py), WV's "amendment to include the provisions of S.B.300 adopted", Congress's "incorporated this
  measure in". Left: text containment; omnibus rules for states with none yet (DE, HI, IA, ID and others: read their
  budget titles); Minnesota's special-session summaries cite nothing; a summary of a version other than the law's own
  year is skipped (SF 2511 of 2026, the liquor omnibus, from a 2025 summary). Left: bills
  marked only by a law's list, a summary or PART_OF have no day, so no news (status words only); a summary saying a bill
  went into one that isn't a law isn't read (only history lines).
- **Twin bills in other states** (Virginia 2026-11-26; TX, MD, FL, AL done 2026-11-29; IA, WA, MO, HI, KS, SC, MS, KY,
  IN, WV 2026-11-30: states/twins.py, each state's NOTES.md; FL's and AL's light files rewritten and paired 2026-11-29/30).
  **MS, KY, IN, WV done 2026-11-30** with same_words() and each state's guard (MS long titles; KY original-version summary
  plus title, placeholders out; IN introduced digests, vehicles out; WV "SIMILAR TO" both ways plus the same introduced
  title, no retitled bundle); KS's notes' companion lines added (7 pairs); PA measured and left (7 of 21 same-title pairs
  differ in their texts). Left: PA could be retried on its 2025-26 memo titles or on bill texts; the light histories of
  MS, KY, IN, WV aren't paired. Surveyed every state 2026-11-30 (CLAUDE.md's twins paragraph). Hawaii done 2026-11-30 by text (one HB and one SB of the same year whose
  descriptions are the same word for word, or the same first sentence with 0.8 of the words, the only two either way: 674
  and 700 pairs; 50 of 50 read right; states/hi/NOTES.md). The same rule on summaries, 50 pairs read each (2026-11-30):
  KS 48/50 and SC 48/50, both misses in the first-sentence branch (KS SB 30 / HB 2384 of 2023 add a personal exemption,
  SB 85 / HB 2360 of 2025 another agency; SC H 3396 / S 109 of 2025, H 3249 / S 213 of 2023 differ in substance); with the
  same-words branch alone, fresh samples: KS 49/50 (HB 2060 of 2025 is a gutted vehicle whose substitute matches SB 285),
  SC 50/50 (but 5 of the 50 are the other house's re-filing 7-11 months later, H 4802 of December 2025 for S 233: add an
  introduced-within-60-days test). **KS and SC done 2026-11-30** with the same-words rule alone (`same_words()`): one
  House and one Senate bill, official titles identical, the only two, introduced within 60 days; KS's substituted or
  conference-report bills only when their earliest supplemental notes agree (HB 2060 / SB 285 left apart). KS 99 + 71
  pairs, SC 49 + 39; fresh samples 50/50 each (states/ks/NOTES.md, states/sc/NOTES.md). OR fails (identical placeholder study bills, "Requires the Oregon State Bar to study
  attorneys", and SB 5513 / HB 5014 of 2025, two appropriations both law). FL companions
  that both died aren't named in histories (the bill pages' Related Bills table would, if all pages were read);
  vetoes of pairs both vetoed count once (VA 2024: 154 + 47, MD 2025: 21 + 8): Statistics' Sessions table says so in the
  Vetoed cell's tip since 2026-11-29 ("201 vetoes, counting each pair once: 154", outcomes()' eighth count); /compare/
  doesn't count vetoes.
- **Voter results for constitutional amendments** (14 entered 2026-11-28 from Ballotpedia, named as the source: NY, VA, CA,
  SD; states/<st>/ballot_results.json). Still to enter once certified (December): VA HJ1, HJ2, SJ2, SJ3 of 2026; NE LR19C;
  SD HJR5001, HJR5003, SJR503, SJR505; CA SCA1; CO SB135. Checked 2026-11-30, none certified yet: SD's
  results page (electionresults.sd.gov) still says "Unofficial" (Amendments I 44.2% yes, J 61.5%, K 60.9%, L 42.4%: enter
  once certified); VA's Department of Elections lists November 3 under "Unofficial Results"; CA's Statement of Vote not
  posted (due by mid-December); NE's results page answered 404 and CO's 403 to an automated read (check those two by
  hand, or Ballotpedia once it marks them certified). Look again around 2026-12-08, then 12-15. Not decided by voters: VA HJ4 (voided by the court), CA SCA2 of
  2021 (withdrawn), CA ACA13 of 2023 (removed? confirm). (Checked 2026-11-30: NY A1283 of 2023 shows its entered result, November 2024; SD HJR5002 of 2025, a
  convention request, is no longer shown.) Delaware's explainer says "the Legislature"; CT and HI's alternative routes drawn as one passage.
- **Bills about one place: what's left** (done 2026-11-29: states/places.py ties bills to counties from their titles in
  every state but New York, Congress and DC; North Carolina's local bills from their pages' "Counties" line; farAway()
  keeps local bills whose place isn't known; 2026-11-29/30 loose_places() for MN, TN, LA, GA, RI, AL). 2026-12-01: 299 more
  of 2023-26, every one read (MN 160: a bare name is the city, a same-named township aside; GA 35: judicial circuits from
  O.C.G.A. 15-6-1, the official title's first clause, "Carrol", "St. Mary's", Mulberry, bodies opening a title; DE 25:
  charter acts' long titles; SC 17: the county delegation a bill went to; TN 16: private acts' formal titles; AL 10: the
  subject field; LA 9, ME 9, MS 7, RI 4, VT 4, FL 2, VA 1). Own county fields looked for in every converter: only Alabama's
  subjects and South Carolina's delegations (now read) beside North Carolina's; Iowa's, Missouri's, Mississippi's and New
  Mexico's "county" fields are members' home counties. Left (local bills still unplaced, 2023-26): MN 114 (colleges and
  universities named for a city, kept out on purpose; "X Area" bodies; regional trails; "Ramsey;" (city or county); grants
  with no place); LA 49 (regions with no fixed parishes in law, "Acadiana", "Northeast Louisiana Multimodal District" (its
  parishes are whichever join), "Central Louisiana Regional Port"; bodies with no place in the name, "French Quarter
  Management District", "Cajundome Commission"; titles with "statewide"; CATS placed from R.S. 48:1454); AL 25 (Class 1-8
  municipalities with no city in the record: the classes are population brackets, and the subject is "Counties &
  Municipalities"); GA 14 (regional authorities: "East Georgia Regional Airport", "Mid-State Energy", "Macon Water
  Authority" (Macon County is another place), Chatham Area Transit (blocked by the "Area" rule)); RI 13 (fire and water
  districts named for villages, Harrisville, Bonnet Shores, Kingston; the casino contracts; Chariho's H 8001, whose title
  says "including"); ME 9, TN 7, SC 6 (Florence-Darlington Technical College, sent to one county's delegation; bills sent to none), MS 3, DE 2 (technical corrections), VT 1, FL 1
  (four counties). Oklahoma County bills stay out on purpose (its titles name state acts "Oklahoma County ... Act").
  Other states: none of the rest flag local bills (Texas's special districts aren't marked local; their titles name the
  county when there is one). Summaries aren't read in general (they mention places in passing).
- **Contacts, left over** (2026-11-30, after the contacts pass: 9 states fixed). Arkansas's 32 representatives with no phone: the House's
  office lines since 2026-12-01 (arkansashouse.org refuses every script; their own numbers would need the owner's browser
  with Claude in Chrome connected, or the House's staff). Which members a page lists between the November election
  and January: decided by the owner 2026-12-01, the members in office now; January's update switches them (no need to
  show both). A daily contacts audit since 2026-12-01 (tools/contacts_audit.py, in publish.yml's checks) fails on
  losses and counts each state's gaps; work through its table (local copy of 2026-12-01, older than GitHub's: no phone
  at all in HI 76 and OH 130 (both filled on GitHub since 2026-11-22?), MS 20, ND 22, DE 6, UT 6; IL 177 with no email,
  page or office and WY 93 with no page (look at GitHub's copy first); no email or form in NV 14, US 14, MS 6, DE 5, MN 5).
- **Coverage audit gaps** (scratchpad report 2026-11-26, summarized): 
  older sessions' roll calls without names (checked 2026-11-30: NY, VA, OH, TN, NV name every split vote, only
  unanimous ones go unnamed; KS 2023-24 fixed, the detail request now names the biennium; MT 2023 from the House and Senate
  Journals since 2026-11-30, 97% of split floor votes named once GitHub's runs have the journals, states/mt/NOTES.md); contacts gaps (worked through 2026-11-30: see "Contacts, left over"); NJ past vetoes' dates; "passed by voice vote" wording where no roll call exists: done 2026-11-30
  where a passage line says so (tracker.html's voicePass(): Congress's "by Unanimous Consent", "Agreed to by voice vote";
  "Passed the Senate · by unanimous consent"), with STATE.voicePass for a state's own reading. Done 2026-11-30: NH (its "MA VV" passages read "PASSED HOUSE BY VOICE VOTE", 699-833 a session).
  Left, and not doable from the record: WI (its passage lines give a tally, "Ayes 53, Noes 45", or nothing; none says
  "voice vote", and a missing tally doesn't prove one), ME, MA, VT (their records never say "voice vote": a "without a
  roll call" reading needs each house's lines told apart first).
- **Arizona "What it does"** from bill text: skipped (www.azleg.gov's 120-second delay: about 57 hours for 1,700 texts);
  the staffs' bill summaries and fact sheets fill it instead since 2026-11-30 ("What it does" below). Michigan's leads that only named the laws amended (about 45%) are left out since 2026-11-30.

## Done recently (moved out of "Open now"; details in the notes each names)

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
- data_check LOOK lines not yet looked into: finished sessions' bills whose history predates the session
  (GA HB 2 and HB 10 of 2023, NH HB 333 of 2024, TN SB 6 of 2023).
- The stage name "Signed into law" (stage 5's label in counts and filters) covers laws without a signature too; the bill
  rows now say which (2026-11-14). Consider "Became law" as the stage name in states with many unsigned laws (OK, TX).
- notes/from-albany-2026-11-12.md: items 1-3 done; the note itself not committed.
- The owner's open questions on the second ten issues (above, item 1).

## Watching
- The download lanes keep chaining every 2 hours, and the quick lane's publishes go out.
- LegiScan's monthly use stays under budget (see the legiscan-budget-plan memory).
