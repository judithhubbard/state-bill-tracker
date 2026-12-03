# To do (started 2026-11-14)

One list of open work. Dated chores for January 2027 are in the january-2027-checks memory; the launch steps are
in docs/hosting.md's launch checklist.

## Open now (updated 2026-12-02; newest first; finished items move to "Done recently" below)
- **Being finished 2026-12-02 evening (the owner approved going live after fixes):**
  - The money step (NY, FL, NV, HI, WA): "To fund it" / "To pass it" asks; NY's Next box cut to two lines, HI's budget
    wording, FL's subcommittee names, budget dates checked against each state's law, NY build cached; then on by default.
  - Testimony links (12 states) with "what this involves" tips cut to ~40 words, facts verified, WA public hearings only;
    phone scripts in drafts; then on by default. The other 15 states' forms (notes/testimony-systems.md) later.
  - "What changed in this version" (NY): the owner asked for a plain list of changes first, a "Changes marked" / "Clean"
    switch, everything since introduction first with each amendment folded below, light blue for added words, "Largely
    rewritten" opens clean. Mock being redone; show the owner before building the download.
  - Done today, merged: ballot-measure fixes (removed/withdrawn/scheduled, twin "died" lines), checked-publish failures
    (ID minutes, IL "Dr.", AZ/OK prefiling counts, ND departures, VT/FL accuracy).
- **Legislators elected in November 2026 who already sit (2026-12-02; the table is in notes/sessions-2027.md).**
  Done: build_data.py's `seated()` (a later session's contacts once its members take office: balance.py's
  TAKE_OFFICE_EARLY, 16 states), pages for members who left, ND (the 70th's members list), DE, IN, SC (2027 contacts),
  FL and NV (their contacts_2027.json now used), PA (its feeds already list today's members). After the next GitHub
  run, check each state's live "Find your legislators" and party line (ND 41-6 / 80-14, DE, IN, SC, FL, NV). Also
  done (2026-12-02, states/seated.py's merge(): returning members keep their contacts, new ones a name, seat, party):
  Idaho (official results, results.voteidaho.gov; 28-7 / 56-14), Hawaii (Office of Elections' results + holdover
  senators + the PAR directory; 22-3 / 44-6-1 G), Maine (the House's export, 87-61-3; the Senate's email list placed by
  its district pages, 22-11 placed), Oklahoma's House (okhouse.gov, 75-26), Alabama (certified precinct results with
  SD-10's recount, states/al/elected_2026.json; 23-11-1 / 74-31). After the next GitHub run, check each live, then:
  - Idaho: the lists moved to /house/house-membership/ and /senate/senate-membership/ (still 2025-26's on Dec 1); once
    they list 2027 (members/roster.json "year": 2027), look at a member page's format and point members() there (party,
    email, phones for the 17 new members).
  - Maine: Senate Districts 21 and 30 are left out until a page names Shanna Cox and Sophie Warren (on the email list).
  - Hawaii: Brenton Awa (S:23) shows as Republican (he left the party Nov 6; no official list read gives party).
  - Oklahoma's Senate: still Open States' (oksenate.gov firewall, results.okelections.us 403): check weekly whether
    Open States has switched, or ask the Senate or the Election Board for access.
  - Tennessee (Nov 3): still the outgoing members, no allowed source (capitol.tn.gov robots-barred; sos.tn.gov and
    elections.tn.gov 403 even for robots.txt): ask the owner (an access request, or wait for Open States/LegiScan 2027).
  - Alabama: new members have no email or phone until the alaleg.gov access request is answered.
  - West Virginia and New Hampshire switch by themselves when their rosters / legislators file list the new members
    (WV read daily now); California on December 7 when the houses' sites do: confirm each.
- **The plan, in order (the owner, 2026-12-01).** Built from the coverage chart (claude.ai/artifact/2zaBRMjgXLDch13k6ghsWR,
  remeasured 2026-12-01) but weighted by how many people a gap affects (population), how much it matters during a session,
  when it matters, and whether it can be done well; not every chart cell is equal. Visitor counts were too thin to use
  (launched 2026-11-21; GoatCounter's per-path paging also needs fixing): redo the weighting with real visits in February.
  **December, before sessions open:**
  1. Session readiness and accuracy: schedules (on), opening-day handling (done), new leaders and governors on their days,
     2027 calendars, and a daily accuracy check for the first weeks of January (statuses and votes against each state's own
     site for a sample of watched bills). Highest stakes; not on the chart. **Accuracy check built 2026-12-02**
     (tools/accuracy_check.py, daily in publish.yml; accuracy.yml runs it alone by hand). Texas, Alaska, Montana read
     fine from GitHub (2026-12-02). Connecticut done 2026-12-02: the CGA's files over HTTPS (www.cga.ct.gov/ftp/pub/data/;
     FTP answered GitHub about half the time), per-file freshness (data/ct/file_times.json: warn 12 h, fail 24 h), the
     accuracy check reading HTTPS or our copy under 6 hours old.
     GOATCOUNTER_TOKEN secret added 2026-12-02 (the accuracy check samples the most-starred bills first). Done 2026-12-02: Virginia's carried-over bills,
     Missouri's "Voted Do Pass", Congress from the Congress.gov API, NY and CA downloads (failing since Dec 1-2);
     Alabama's GraphQL moved to alaleg.gov (403): request sent 2026-12-02, waiting.
  2. Twin bills joined. Done 2026-12-02: MA, MI, NC, AK, OH, AZ, CA, VT (by full-text hashes or the state's own
     substitution records; most fill in as GitHub reads the texts: check the counts in a week). Left: the other states
     without pairs (see docs/features.md's twins paragraph).
  3. Constitutional amendments: done 2026-12-02 (CO, VT added; CT fixed; AK, MA, MI, MT, RI already tracked, none sent to
     voters in 2023-26). Connecticut's 2024 Question 1 result: the owner reads electionhistory.ct.gov's figure (scripts).
  4. November's certified ballot results entered (Dec 8 and 15).
  **During sessions (January-May):**
  5. Floor calendars (notes/floor-calendars-survey.md): built 2026-12-02 in every jurisdiction the survey found possible
     except Arizona (add calendars to the pending credentials request); MA, MS, ME, MI measured or judged low value and
     left out; IL, VA blocked; UT, CT nothing usable. Texas courtesy message optional. January 2027: check each new reader
     on a live calendar (the survey's "January checks"; most were tested only on archived or made-up calendars).
  6. Committee votes by member where published (20 states lack them).
  7. "What it does": done 2026-12-02 for Arkansas (bill text, 51% -> ~73% of 2025) and Oklahoma (staff summaries via
     LegiScan, ~53% of non-law bills, arriving through about March); Mississippi measured again and left out.
  **Not deferred to summer (the owner, 2026-12-02: do these now, ranked by value; California's text matches being wired):**
  8. Governor's veto reasons: done 2026-12-02 in 25 states (notes/veto-reasons-survey.md). Waiting: FL House bills (Clerk),
     RI (Governor's Office), TN (follow-up), VA's 45 May vetoes (LIS API key), Indiana's one letter. Nebraska's reader
     was written untested: read its first GitHub results (python3 states/ne/vetoes.py).
  9. Older years' summaries; bills that became law inside larger ones by comparing texts: California wired 2026-12-02
     (15 bills of 2023-24, 20 of 2025-26 "Passed as part of ..."; fill in over a day of downloads; budget mirrors left out).
- **In progress 2026-12-02:** the bill panel's asks at the President's or governor's step (notes/override-odds.md:
  overrides follow 73% of vetoes that cleared the line under an opposite-party legislature, 12% under the governor's own;
  the owner approved the mock: the urge ask only for the executive's party (independents by caucus), the override/sustain
  ask where an override is possible ("If the governor vetoes it, ask him not to vote to override. An override takes ..."),
  the executive's office its own row, quiet thank-yous; final screenshots before merging). Done today: issue lists show
  the passage that matched (LA SB 425 on Immigration); the front page's topic filter; committee sponsors' wording. After today's publish (about 14:30 UTC), check live: NY's bills updated since Dec 1, CA, Virginia's
  "left in committee" bills and its list part's size (111 KB before), Missouri's committee votes, the odds chart,
  Michigan's journals, the front page's topic filter ("ICE" finds Immigration).
- **From the review of New York's LRS (2026-12-02; the owner doesn't use it — a paid subscription of the Legislative Bill
  Drafting Commission, possibly with republishing limits; the site's free sources cover what it tracks). Topics to explore:**
  1. "What changed in this version": a diff of a bill's amended prints (S1234 -> S1234A), from texts the Senate API (and
     other states' version texts) already provide. Being explored 2026-12-02.
  2. The Assembly's own floor calendars: does nyassembly.gov publish them openly (better than the Rules-agenda estimate)?
  3. Statutes: link a bill to the law sections it changes (the Senate API serves New York's consolidated laws free).
  4. Speed: compare how soon a status change appears in the Senate API vs. LRS's description of its updates (only if a
     public way to check exists).
  5. Bills before 2015: low value; not planned.
- **Next, from the 2026-12-01 review** (updated 16:30 UTC after the checked publish, run 46655579001: data checks 0
  problems, site checks and Open States check passed; checked live: Illinois's line, Minnesota's summary link, the older
  years' law counts on /compare/ (MA 2019-20 521, MI 2017-18 923: narrow bills left out there by design)):
  1. After the next downloads, confirm: New Jersey's 37 veto messages (live 2026-12-01: the 12 recovered 2020-21 messages
     found word for word in the live data), Arkansas's 25 own phones (live 2026-12-01 15:23 UTC: checked in the page data),
     South Carolina's new members.
  2. After the next publish, confirm live: New York 2015-16 (issues pages' `nodata` no longer lists ny), New Mexico
     2019's three laws, New Mexico's Trends section.
  3. Arizona 2023-24's "passed in different versions" fix reads each bill's final disposition from apps.azleg.gov's bill
     list (fetch_azleg.py's chapter_lists(), monthly); the agent ran it on the owner's computer only: check GitHub's copy
     has it (data/az/<year>), else run fetch_azleg once there. (Checked 2026-12-01: GitHub's 12:55 UTC run got HTTP 500 for
     the 2023 and 2024 lists, sessionId 127 and 128; it retries a day later by itself. Look in the Arizona job's log on
     Dec 2 for "final dispositions from the bill list"; until then 2023-24 keep their old marks.)
  4. Merge, checked on its own: Arizona "What it does" from bill text (reviewed and finished 2026-12-02 on branch
     worktree-agent-abe0cec0533c52135; merge it).
  (Done since: the opening-day fix (states/window.py), the January schedule (on from 2027-01-04, hourly to 23:00 ET),
  rewritten bills' sponsors (H.R. 2347), "Not yours? Change where you live", the House's ground-rules line: live with
  the next publish.)
  5. From tomorrow, read the daily contacts audit (first baseline 2026-12-01: DE 16 without phone and 15 without email,
     ND 22, MS 19, HI 9, UT 6 without phone).
- **Hawaii from the Legislature's own pages (2026-12-01; states/hi/NOTES.md):** states/hi/capitol.py reads
  data.capitol.hawaii.gov from 2027 on (in states.json's run, 15 minutes a run). In late January 2027 check the Hawaii
  job's log ("capitol: ..."), that data/hi/capitol/2027/complete appears, then compare the two sources on 2027
  (python3 -m states.hi.compare_sources 2027) and run data_check hi. Tell Travis Morita (ticket 10584) if 2026's pages stay
  unreadable (measurenotfound since the archive move). The owner decides whether to request REST API credentials
  (needs her name, email and accepting its beta Terms); not needed for the pages.
- **Look for each state's official data service before crawling its website** (2026-12-01, after Arizona's
  webmaster pointed us to www.azleg.gov/xml/legservice.asmx, which our survey never found): for each state whose data
  comes from web pages or a crawl delay, look for an official API, web service or bulk files (the legislature's
  "developers", "data", "xml" or "api" pages; its robots.txt's disallowed paths can name one), and ask the legislature
  when one is barred. Arizona: credentials offered 2026-12-01 (states/az/NOTES.md); reply sent by the owner.
- **Hawaii from the Legislature's own data** (2026-12-01): the Legislature's IT allowed data.capitol.hawaii.gov ("our
  dedicated mirror and preferred location" for automated access) and offered its beta REST API, data.capitol.hawaii.gov/api.
  An agent is moving Hawaii from Open States to them, Arizona-style (Open States kept as the fallback until the official
  copy is whole and checked). Report problems with the beta API to Travis Morita, as he asked.
- **Older years: "became law inside a larger bill"** (2026-12-01, the owner; mostly done the same day, states/LIGHT.md
  "Bills that became law inside a larger bill"): the light files now carry `partOf` (states/light.py's mark_part_of() at
  write time, `--partof` for files already written) for Nebraska 2015-21 (163/137/216/223 bills; 20 of 20 read against
  its bill pages), Virginia 2015-22 (20-236 a year), Michigan 2015 and 2017 (17, 16); Congress 2015-19 has none. Left:
  Connecticut and D.C., whose sources didn't answer the owner's computer or are only in the workflow's cache: after merging,
  `gh workflow run light-history.yml -f state=ct -f partof=true`, then `-f state=dc -f partof=true`, and read what they mark
  (the full sessions find 0-2 and 5-8 a year). Minnesota done 2026-12-01 (28/39/36/4 bills, from House
  Research's summaries of the omnibus laws; states/mn/NOTES.md); left there: 2017's elections summary's bill list in a
  sentence, regular-session omnibus bills passed instead in special sessions, and reading the enacted texts once the
  Revisor answers (it didn't, from the owner's computer). West Virginia's older sources have no such lines (3 in LegiScan's,
  worded otherwise). The odds chart's headline can drop its "In 2023-24" qualifier for NE, VA and MI once the third
  ending reads light sessions' `partOf` (build_data.py's outcomes() already counts it).
- **LegiScan dataset downloads suspended** (found 2026-12-01): "excessive downloads of unchanged datasets", until
  2026-12-02 21:28 UTC plus a 12-hour grace period; other LegiScan calls work. Likely cause: the owner's computer and
  GitHub each kept their own record of datasets taken (taken.json), so datasets were taken twice with one key (as on
  2026-11-28). Since 2026-12-01 legiscan_light.py downloads datasets only on GitHub. Check on Dec 3 that the LegiScan job's
  Sunday datasets resume, and that TN, OK, ME, RI, VT, DC stay current meanwhile (master lists and getBill still work).
  Also reconcile queries: 22 more made on the owner's computer 2026-12-01 (Minnesota's older years), so 87 in all here.
- **Constitutional amendments not tracked in some states** (found 2026-12-01 by the coverage chart). **Done 2026-12-02**
  (docs/features.md): Colorado's concurrent resolutions and Vermont's Proposals added, Connecticut's second adoptions
  (HJ 1 of 2023) read; results entered for CO 2024 and VT 2026. Left: (1) Connecticut's 2024 Question 1 result (about
  58% yes) needs an official figure: electionhistory.ct.gov draws it with scripts; enter "2023:HJ1" once read there.
  (2) Colorado's first GitHub run after the merge reads the 21 resolutions of 2024-26 and their votes (check the counts:
  9, 5, 7); 2023's (Amendments E, F, G, H) aren't in the window's download. (3) The coverage chart called AK, MA, MI, MT
  and RI "Not tracked": they keep their amendments, none of which passed in 2023-26; the chart should say "none sent".
- **D.C.'s and Vermont's "About this data" text still says LegiScan** (found 2026-12-01): both switched to their own
  legislatures' data on 2026-11-30 (D.C.'s LIMS, Vermont's API); update their how.html / about text.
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
- **Omnibus asks, the rest** (2026-11-30; docs/features.md "Acting on omnibus bills"): watch Minnesota's and Nebraska's first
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
- **Older years' summaries from LegiScan, after the suspension** (2026-12-02): FL 2018-22, WV 2018-22 and VA 2017 have
  `what()` hooks (states/legiscan_records.py's `whats()`), run on 2026-12-02 and refused: dataset access is still
  suspended until 2026-12-02 21:28 UTC plus 12 hours. After 2026-12-03 10:00 UTC (and once the LegiScan job's own datasets
  are seen to work again), on the branch holding the hooks (or main once merged): `gh workflow run light-history.yml -f
  state=fl -f what=true -f sessions="2018 2019 2020 2021 2022"`, the same for wv, and `-f state=va -f what=true -f
  sessions=2017` (11 getDataset + 3 lists). Nothing was taken on 2026-12-02, so none of these datasets is in any taken.json.
- **Older years' summaries, one request a bill** (status 2026-12-01 13:00 UTC, states/LIGHT.md "Status 2026-12-01":
  committed on GitHub for AL 2015-22, UT 2017-20, MN 2017-21, NJ 2014/2016, WA 2017/2019, RI 2015-22, NC 2015-21 (redo),
  WI 2015, MI 2017 (its 2026-11-30 11:05 run had 43 of 1,264 downloads fail, over the 1% allowed, so it kept them for
  the next run, which finished: not a bug). Running: NH (run 46647838225; then again, `-f state=nh -f what=true`, until
  every year has "whatAdded": 6-7 runs), MI 2021 (46647851676), WI 2017 (46647865207, queued behind a WI run). Once
  the 2026-12-01 code (Utah's number fix, LegiScan sessions read, `restates()`) is on main:
  `-f state=ut -f sessions="2016 2021 2022" -f what=true -f redo=true` (2021-22 were marked done with 0 added),
  `-f state=mi -f sessions="2015 2019" -f what=true` (after MI 2021's run; about one session a run),
  `-f state=mn -f sessions=2015 -f what=true`, `-f state=wa -f sessions=2015 -f what=true`. Blocked: TX (ftp.legis.state.tx.us
  refuses connections, 2026-12-01; also 2015, 2017 once it answers); WV (no hook: www.wvlegislature.gov answers the owner's
  computer again but not GitHub; 2015-17 have LegiScan's descriptions); WI 2019 and 2021 (their plain runs time out on
  docs.legis URLErrors from GitHub); OK in December via LegiScan (0 read so far in the local copy). After each lands:
  `python3 test/issues/light_recall.py <.issues-cache> --write`, commit issues_recall.json)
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
- **South Carolina's robots.txt now bars /votehistory** (found 2026-12-01; the owner asked the LSA 2026-12-01, reads paused meanwhile): scstatehouse.gov's robots.txt
  (checked 2026-11-09 and 11-22 with only /images/, /jpeg/, /gif/, /dashboard/, /sys/) now also says "Disallow:/query",
  "Disallow:/votehistory" and "Disallow:/pdfvotehistory.php". fetch.py reads each session's roll-call list
  (/votehistory?op=votehistorysearch) and every roll call's PDF (/votehistory?KEY=...): all of South Carolina's floor votes
  member by member. Paused 2026-12-01 (fetch.py's VOTES_PAUSED): nothing read from /votehistory; every vote already
  saved is kept and built. The owner decides: ask the Legislative Services Agency for permission (as Arizona's webmaster
  gave), or leave it paused. Matters from January: the 2027 session's floor votes would show tallies from the journals'
  lines only, without each member's vote.
  Asked (the owner sent it 2026-12-01 through the LSA's website form; notes/data-requests.md); follow up about Dec 15,
  settle before January. **Workaround if no or no answer:** the House and Senate Journals (paths robots.txt doesn't bar)
  print each roll call with names ("Those who voted in the affirmative are: ..."); read votes from them as Montana's and
  Michigan's are (check first that every roll call lists every name). Don't drop this: from January, South Carolina's
  votes would otherwise show totals only.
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
    FTP history: 764 of 1,429 read, all agreeing; `--settle tx 2019` reads the other 665 (the FTP drops connections; on 2026-12-01 it refused connections altogether: retry later). Then cross-check Texas's 2019 vetoes with the House and Senate journals (allowed);
    the official totals are on lrl.texas.gov and gov.texas.gov, both barring ClaudeBot (not read; ask the owner if needed).
  - New Mexico 2019: three laws GitHub's rerun left at the desk (HB 2, HB 248, SB 16: "SGND (Apr. 5) Ch.271" without "BY
    GOV") settled 2026-12-01 (states/nm/light_outcomes_2019.json; convert.py's pattern widened).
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
  nearly all in committees that take any subject; states/LIGHT.md). And reconcile the 87 LegiScan queries (58 on 2026-11-30, 7 for Arizona 2017-22's topics and 22 for Minnesota's older years on 2026-12-01)
  counted on the owner's computer with GitHub's count.
- **Ready for January 2027 sessions** (owner: to-do, 2026-11-28; do in December). (1) Download more often while
  legislatures meet (launch checklist item 1: hourly on weekdays), within Cloudflare Pages' 500 deploys a month (publish
  only on change, or pay; prepared 2026-11-29, switched on 2026-12-01 (from 2027-01-04): `busy.on` in .github/schedule.json, and `deploys_per_month` if
  Cloudflare counts direct uploads: docs/hosting.md's launch checklist item 1); (2) the January checks (january-2027-checks memory): new governors and leaders (LEADERS /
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
  US Senate Democrats' leader (voted Dec 1, Schumer against Van Hollen; no result reported by evening: check Dec 2), VT Speaker (Dec 5), KS Speaker (Dec 7), NE Speaker (Jan 6), TX Speaker (Jan 12), IL
  Speaker and NC Senate leader (Jan 13), Iowa's governor's day if the oath is Jan 15.
  (9) Opening day holds no state back (done 2026-12-01): a new session that has opened but lists no bills yet, or whose
  list its source doesn't serve yet, no longer marks a state incomplete while the last session's copy is saved
  (states/window.py's `opening()`/`not_yet()`, through `settle()` and in AK, AR, DE, GA, IA, MI, NC, ND, NE, OH, PA, SC,
  WI and Congress's fetch.py; legiscan.py's `holds_back()`), and build_data.py leaves a current or upcoming session with
  no bills out, so the last session stays the main page until the new one has bills. Before, 25 states could freeze
  for days to weeks after opening day (AK, AR, CO, DE, FL, GA, IA, ID, IN, KY, LA, MI, MO, MS, NC, ND, NE, NM, OH, PA, SC, SD,
  WI, WV, WY, Congress; LegiScan's TN, ME, RI, VT when a dataset failed). legiscan.py's OPENS checked against each
  constitution or statute (Maine's second session corrected; 2027: TN Jan 12, OK Feb 1, ME Dec 2, 2026, RI Jan 5, VT
  Jan 6). Still worth a look in the first week: each state's run log for "a new session not listed in full yet". Governors' contact pages by hand on
  the day (sites bar scripts): Florida's weighin.html "Online:" line and profile.js once Donalds's contact page exists
  (Jan 5; profile.js switches to flgov.com by itself); Maine's govReach and weighin.html for Pingree (Jan 6; maine.gov
  answers 403); Alaska's page titled "Email the Dunleavy Administration" after Dec 7.
  (6) Cloudflare's 500 a month (2026-11-29): the site uploads about 23 times a day (~700 a month; Direct Upload from
  GitHub). The dashboard shows "Workers build mins 0 / 3k" and no deploy counter, so the limit most likely covers only
  Cloudflare-run builds (unconfirmed). If a December upload is refused: Pro (5,000), or set deploys_per_month in
  .github/schedule.json. Settled 2026-12-01: November had 527 publish runs, past 500, and every upload went through, so
  the limit doesn't cover direct uploads. The January schedule is switched on (busy.on: true, 2026-12-01): it changes
  nothing until 2027-01-04 (tools/schedule.py month: December 372 runs a lane as now, January's quick lane 512).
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
- **Follow up on data requests around 2026-12-08** (notes/data-requests.md): Utah, Tennessee, Oklahoma,
  Maine (sent 2026-11-24, over the Thanksgiving weekend), Rhode Island (2026-11-30) and West Virginia (2026-11-30). (Vermont answered: key received
  2026-11-30, in use. Hawaii answered 2026-12-01: data.capitol.hawaii.gov and its beta API allowed, switch under way.
  Arizona answered 2026-12-01: web-service credentials offered, the owner said yes.) Remind the owner if none
  has answered; Utah's matters most before January.
- **SEO** (plan in notes/seo-plan.md; done 2026-11-28: bill addresses serve the tracker with the bill's text, bill
  sitemaps, Legislation markup, issue-page openings, legislator h1s, preview titles). Left: the owner's Search Console
  export (Performance: queries and pages), measure in a month; links from groups and the press; statebilltracker.com 301.
- **Watching a search or an issue** (built 2026-12-01, live with the next publish: "Follow this issue" on issue pages and
  Your bills' Issues tab, and an RSS feed per issue and per issue and state (live). Owner on hold 2026-11-26; decided 2026-12-01: issues only, not free-text searches;
  an RSS feed per issue (and per issue and state) built now for January; the full follow design mocked first, then her
  look before building).
  Draft design: a watched search/issue is a feed of candidates, not a second watchlist. "Follow this issue" on issue
  pages, "Follow this search" on the front page's results; a "Following" tab on Your bills with "N new bills" per
  followed item; opening one lists only bills new since last looked, each with the star (adds it to the watchlist, which
  then tracks every step) and "Not for me" (hides it for that search). Kept in the browser like the watchlist; later the
  same follows drive phone notifications (the app/alerts plan). Open questions: free text vs issues (lead with issues:
  checked rules); scope (the state picked when followed); is "Not for me" worth it; an option "also tell me when one
  becomes law". Mock before building.
  **2026-12-01, the owner: issues only, not free-text searches.** Done that day: an RSS feed per issue and per issue and
  state (/issues/<id>/feed.xml, /issues/<id>/<st>.xml; each issue page's folded "Get new bills by RSS"; docs/features.md's
  National issues). **Built 2026-12-01** after the owner approved the mock (with the tab named "Issues" and a small
  recent.json instead of bills.json): "Follow this issue in [place]" on issue pages, Your bills' Issues tab (docs/features.md's
  National issues). Not done: "Follow this search" (issues only, her decision); phone notifications from the same follows
  (the app/alerts plan); followed shared lists could later move into the same tab.
- **"Most watched" bills** (owner: to-do, 2026-11-29). Stars are counted anonymously in GoatCounter as starred/<st>/<num>
  (front page too, and unstarred/<st>/<num>, since 2026-11-29). When traffic supports it: a daily job reads the last 30
  days (GoatCounter API, ~/.goatcounter_token / a GitHub secret), stars minus unstars per bill, a list on each state's
  page and the front page named "Most watched" (not "popular": people star bills they oppose), shown only for bills with
  5 or more and only when a few pass; watch for one group starring its own bill repeatedly. (Every star and unstar is
  counted by bill since 2026-11-30: state pages, the front page and Your bills.)
- **The budget and bills, beyond New York and California** (owner: to-do, 2026-11-30; order and dates decided 2026-12-01:
  Virginia's member budget amendments now, before its session opens Jan 14 (agent started); then "waiting on money" lines
  (OR, NE, HI, WA, UT, TX) for January-March; then budget calendars for Wisconsin and Ohio by early February, when
  their governors propose; prediction, "in the budget" matching and late budgets on hold; research in notes/budget-and-bills.md,
  its per-state table and ranked recommendations; rows marked "(K)" are from general knowledge and must be checked against
  each state's own sources first). In order: (1) Virginia: link members' budget amendments (filed by mid-January, public
  and dated) to their bills and show the deadline (done 2026-12-01, states/va/NOTES.md; in January 2027 check on the live
  page that budget.py finds 2027's budget bills and member requests once public, about January 22, that report day is
  read from the history, and that the first runs finish the texts within the job's 30 minutes); (2) "waiting on money" lines where bills with costs go to a money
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
- **Twin bills in other states** (next: Massachusetts (about 770; its 733 joined records are committee redrafts, not
  twins), then
  MI, NC, AK; each read on 50 pairs first; waiting on the owner's go-ahead. **Wisconsin done 2026-12-01** (same_words()
  on the relating clause, with "See also" both ways, the same whole title and the same LRB analysis: 1,092 and 1,152
  pairs, 50/50 read; states/wi/NOTES.md). Virginia 2026-11-26; TX, MD, FL, AL done 2026-11-29; IA, WA, MO, HI, KS, SC, MS, KY,
  IN, WV 2026-11-30: states/twins.py, each state's NOTES.md; FL's and AL's light files rewritten and paired 2026-11-29/30).
  **MS, KY, IN, WV done 2026-11-30** with same_words() and each state's guard (MS long titles; KY original-version summary
  plus title, placeholders out; IN introduced digests, vehicles out; WV "SIMILAR TO" both ways plus the same introduced
  title, no retitled bundle); KS's notes' companion lines added (7 pairs); PA measured and left (7 of 21 same-title pairs
  differ in their texts). **2026-12-01:** Mississippi's light history (2015-22) paired from the files' whole long titles
  (`states/light.py --twins ms`: 585 pairs, 40 of 40 read right); KY and IN's light files lack the summary/digest the rule
  needs (titles alone agree 30-40%): **open: run light-history.yml with redo for ky and in** (their converters now pair;
  too slow from the owner's computer); WV's light files can't be paired (no "SIMILAR TO", no introduced titles; states/
  LIGHT.md). Dropped, with reasons: Pennsylvania (same-title pairs 156 and 102 within 60 days in 2023-24 and 2025-26, but
  7 of 21 read differ in their texts: about two in three right, under the bar); Oregon (identical placeholder study bills,
  and 2 of 5 same-title pairs read 2026-12-01 differ: HB 3907 / SB 952, special election vs appointment); Florida's
  companions that both died (only the bill pages' Related Bills table names them, one page a bill: not worth the reads
  for bills that died). **Next, by numbers (2026-12-01 count of same-title House/Senate pairs, the only two, introduced
  within 60 days, 2023-24 / 2025-26, still undecided in the newer):** Wisconsin 1,092 / 1,136 (805 undecided; nearly
  every bill has a companion; 5 of 5 read real), Illinois 689 / 973 (718; 566 / 850 also have the same filed synopsis),
  **Illinois done 2026-12-01** (same_words() on the short title plus the same filed synopsis, placeholders and rewritten
  vehicles out: 493 / 488 / 749 pairs in 2021-22 / 2023-24 / 2025-26, 50/50 read; states/il/NOTES.md),
  Massachusetts about 617 / 773 (same-day filings; 5 of 6 read real), Michigan 253 / 184, North Carolina 155 / 132,
  Alaska 93 / 104 (the governor's bills in both houses), Vermont 85 / 89, Ohio 38 / 75, Arizona 61 / 70; fewer than 60
  elsewhere. Surveyed every state 2026-11-30 (docs/features.md's twins paragraph). Hawaii done 2026-11-30 by text (one HB and one SB of the same year whose
  descriptions are the same word for word, or the same first sentence with 0.8 of the words, the only two either way: 674
  and 700 pairs; 50 of 50 read right; states/hi/NOTES.md). The same rule on summaries, 50 pairs read each (2026-11-30):
  KS 48/50 and SC 48/50, both misses in the first-sentence branch (KS SB 30 / HB 2384 of 2023 add a personal exemption,
  SB 85 / HB 2360 of 2025 another agency; SC H 3396 / S 109 of 2025, H 3249 / S 213 of 2023 differ in substance); with the
  same-words branch alone, fresh samples: KS 49/50 (HB 2060 of 2025 is a gutted vehicle whose substitute matches SB 285),
  SC 50/50 (but 5 of the 50 are the other house's re-filing 7-11 months later, H 4802 of December 2025 for S 233: add an
  introduced-within-60-days test). **KS and SC done 2026-11-30** with the same-words rule alone (`same_words()`): one
  House and one Senate bill, official titles identical, the only two, introduced within 60 days; KS's substituted or
  conference-report bills only when their earliest supplemental notes agree (HB 2060 / SB 285 left apart). KS 99 + 71
  pairs, SC 49 + 39; fresh samples 50/50 each (states/ks/NOTES.md, states/sc/NOTES.md). Vetoes of pairs both vetoed count once (VA 2024: 154 + 47, MD 2025: 21 + 8): Statistics' Sessions table says so in the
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
- **Contacts, left over** (2026-11-30, after the contacts pass: 9 states fixed). Arkansas's 31 representatives with no phone: 25 now have
  their own from their House pages (via search, states/ar/house_phones.json, 2026-12-01), 6 whose pages list none keep the
  House's lines; redo for the new House in January (search again, or the owner's browser with Claude in Chrome). Which members a page lists between the November election
  and January: decided by the owner 2026-12-01, the members in office now; January's update switches them (no need to
  show both). A daily contacts audit since 2026-12-01 (tools/contacts_audit.py, in publish.yml's checks) fails on
  losses and counts each state's gaps; work through its table (local copy of 2026-12-01, older than GitHub's: no phone
  at all in HI 76 and OH 130 (both filled on GitHub since 2026-11-22?), MS 20, ND 22, DE 6, UT 6; IL 177 with no email,
  page or office and WY 93 with no page (look at GitHub's copy first); no email or form in NV 14, US 14, MS 6, DE 5, MN 5).
- **Arizona "What it does" from bill text** (2026-12-01, the owner: do it): wired (states/az/billtext.py;
  states/az/NOTES.md) at the 120-second crawl delay, in the staff summaries' 24-minute window, for bills no summary
  covers (about 3,400 of 2023-27); expected done about mid-January, later once the session's agendas come first. Check
  the Arizona job's "bill texts: ... left" log line. The webmaster has since offered the Legislature's web
  service (www.azleg.gov/xml/legservice.asmx: agendas, documents, BillsUpdated; a username and password in each request's
  SOAP header); the owner asked for credentials 2026-12-01. When they come: save them as a key file and GitHub secret,
  and move agendas, summaries and texts to the service (states/az/NOTES.md). Michigan's leads that only named the laws
  amended (about 45%) are left out since 2026-11-30.

## Done recently (moved out of "Open now"; details in the notes each names)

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
- data_check LOOK lines not yet looked into: finished sessions' bills whose history predates the session
  (GA HB 2 and HB 10 of 2023, NH HB 333 of 2024, TN SB 6 of 2023).
- The stage name "Signed into law" (stage 5's label in counts and filters) covers laws without a signature too; the bill
  rows now say which (2026-11-14). Consider "Became law" as the stage name in states with many unsigned laws (OK, TX).
- notes/from-albany-2026-11-12.md: items 1-3 done; the note itself not committed.
- Alabama: access request sent 2026-12-02 to websupport@al-legislature.gov (alaleg.gov/graphql answers 403). If no answer
  by 2026-12-16, a follow-up (or the Clerk's / Secretary of the Senate's offices); prefiled 2027 bills arrive about January
  and the session opens 2027-03-02. On an answer: states/al/NOTES.md says what to change.
- Source delays, once sessions start (2026-12-02, after Congress's GovInfo delay): measure how long each state's source
  takes to show a day's actions, as done for Congress (states/us/NOTES.md "Recent actions"): Iowa (Open States first,
  official pages ~45 a run), the LegiScan states (TN, OK, ME, RI: LegiScan's own lag plus the getBill allowance),
  Illinois (files synced nightly), California (daily zip), Missouri's House (once a day while it rewrites every file).
  The accuracy check reads the same source in most states, so it can't see these delays: compare with each
  legislature's own page for a few bills that moved that day.
- Albany leftovers in Cloudflare (2026-12-02): switch off `albany-cron`'s timer (Workers > albany-cron > Triggers; it
  calls a workflow that ignores it). Later, once the owner is sure, delete the `albany-lists` Worker and its KV `LISTS`
  (its lists were copied to state-lists 2026-11-22). Keep albanybilltracker.org's forwarding pages and /welcome/ny/.
- The owner's open questions on the second ten issues (above, item 1).

## Watching
- The download lanes keep chaining every 2 hours, and the quick lane's publishes go out.
- LegiScan's monthly use stays under budget (see the legiscan-budget-plan memory).
