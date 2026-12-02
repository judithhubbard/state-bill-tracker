# The plan, the order states were built, and early decisions

Moved from CLAUDE.md (2026-12-02), word for word. Much of it is history now (the launch, New York's move); the standing rules are in CLAUDE.md.

## Goal and plan

- One codebase with a profile per jurisdiction: chambers, session calendar, the governor's (or
  president's) deadline rule, stage wording and topics. Each jurisdiction lives in its own folder on
  statebilltracker.org (/ny/, /us/, /nj/ …). statebilltracker.org and .com are bought, at Porkbun, and
  parked on purpose until launch.
- Order:
  1. Move New York's rules out of the code into an NY profile, with NY's pages unchanged. `test/check.sh`
     guards this.
  2. Build one pilot: New Jersey (/nj/), chosen 2026-10-27. Its Legislature publishes bulk files with
     everything the site needs (see the nj-data-sources memory). Federal (/us/) comes after.
  3. Move New York here last. albanybilltracker.org must keep serving small pages that read each
     visitor's saved watchlist and pass it along while redirecting (a plain Porkbun forward would lose
     them). Map /kelles/ to /ny/kelles/, and so on. Interim forwards must be 302, never 301.
     **Approved by the owner 2026-11-18:** do it right after statebilltracker.org launches, before the January 2027
     sessions. albanybilltracker.org's pages become forwarding pages that pass each browser's saved data (watchlist,
     stances, action log, county; saved here as "abt:ny:..." by welcome-ny.html) to the matching statebilltracker.org/ny/ page,
     which saves it and clears it from the address; its published lists are copied from the albany-lists KV (LISTS) to
     state-lists (state "ny"), keeping their addresses. This is the one change allowed to the AlbanyBillTracker repo.
     Prepared 2026-11-18 (not switched): the forwarding pages and a publish-only workflow are on the local, unpushed
     branch `move-to-statebilltracker` in /Users/jk/Dropbox/Claude/AlbanyBillTracker (commit d34f749; steps in its
     SWITCH.md); this repo's side is lists_pages/welcome-ny.html (/welcome/ny/) and tools/copy_albany_lists.py.
     Albany had no published lists on 2026-11-18 (4 invite codes, 0 lists).
     **New York's downloads are this repo's own (2026-11-22):** download.yml's "New York" job (`states/ny/fetch.py`:
     memos, bills, prefiled bills, Assembly votes, agendas, contacts; cache `ny-data-v1`); publish.yml no longer reads
     the ny-bill-tracker repo, so the switch can freeze it. Past sessions' bills_<year>.json.gz are this repo's (with
     veto messages, which Albany's copies lack).
- **Decided 2026-10-28:** no new features on albanybilltracker.org (the ny-bill-tracker repo); only fixes and the
  January chores, made there and carried here by hand. New work happens here. **Decided 2026-10-29: leave
  albanybilltracker.org on its own code** (an interim switch of its build to this repo was planned, dry-run on
  2026-10-28 and dropped). New York moves only once, to statebilltracker.org/ny, with the forwarding pages
  below; avoid doing that at the start of a session (aim before January or after June).
- **Decided 2026-10-29:** every state is built from its own legislature's official files and done thoroughly, like
  New Jersey; not from Open States. Virginia came next, then California (chosen 2026-10-29), then Texas and Illinois (2026-10-30), then Washington (chosen 2026-10-30; see the wa-data-sources memory), then Ohio, Connecticut, Oregon, Massachusetts, Pennsylvania, Maryland, Georgia, Michigan, Wisconsin, Arizona and North Carolina (2026-10-31); Arizona was the exception (decided 2026-10-31): its Legislature's data service, apps.azleg.gov, has robots.txt
  "Disallow: /", so Arizona's bills came from Open States; on 2026-11-24 the owner asked and the Legislature's webmaster
  allowed it ("This should be fine": bill status, actions, votes and members, changed bills only, one request every 10
  seconds; states/az/NOTES.md), so Arizona's sessions come from apps.azleg.gov once each one's first copy is whole
  (2025-26 from then; 2023-24 stays on Open States), Open States kept beside it as a fallback until after January 2027,
  and azleg.gov pages its robots.txt allows at its 120-second crawl delay; the owner will do every state, in no particular order (see the state-survey-2026-10-31 memory: Oregon next); more states before launch.
- Generalize only what the pilot shows really varies. Label watchlists by jurisdiction, so a combined
  state + federal list is possible later.
- **Progress:** step 1 has started. New York's build settings (names, addresses, session rule,
  governors, delegation, leaders, topics, places, trends) are in `states/ny/profile.py`, which
  build_data.py reads as `P.<name>`. The code that reads NY's own data (Senate API milestones and
  action wording, Assembly vote codes, `memo_text()`) is in `states/ny/convert.py`, which build_data.py
  calls as `C.sessions()` and `C.load_session()`; the shared stage numbers are in `stages.py`.
  `--state nj` picks another state's folder. Still NY-shaped in build_data.py: contacts, legislators,
  parties and the Assembly vote-name resolver, which read NY's contacts file. The page's NY settings and rules are in
  `states/ny/profile.js` (the `STATE` object; see the map below). Still NY-only in tracker.html: its
  explanations (How a bill becomes law, chapter amendments, "held for consideration"), `PLAIN` and
  the NY action wording, which move when NJ needs its own.
- **New Jersey (built 2026-10-27)**: see states/nj/NOTES.md.
- **Virginia (built 2026-10-29)**: see states/va/NOTES.md.
- **California (built 2026-10-29)**: see states/ca/NOTES.md.
- **Texas (started 2026-10-30)**: see states/tx/NOTES.md.
- **Illinois (started 2026-10-30)**: see states/il/NOTES.md.
- **Washington (started 2026-10-30)**: see states/wa/NOTES.md.
- **Ohio (started 2026-10-31)**: see states/oh/NOTES.md.
- **Connecticut (started 2026-10-31)**: see states/ct/NOTES.md.
- **Oregon (started 2026-10-31)**: see states/or/NOTES.md.
- **Massachusetts (started 2026-10-31)**: see states/ma/NOTES.md.
- **Pennsylvania (started 2026-10-31)**: see states/pa/NOTES.md.
- **Maryland (started 2026-10-31)**: see states/md/NOTES.md.
- **Georgia (started 2026-10-31)**: see states/ga/NOTES.md.
- **Michigan (started 2026-10-31)**: see states/mi/NOTES.md.
- **Wisconsin (started 2026-10-31)**: see states/wi/NOTES.md.
- **Arizona (started 2026-10-31, from Open States; from apps.azleg.gov with permission since 2026-11-24)**: see states/az/NOTES.md.
- **North Carolina (started 2026-10-31)**: see states/nc/NOTES.md.
- **Wyoming (started 2026-11-01)**: see states/wy/NOTES.md.
- **South Dakota (started 2026-11-01)**: see states/sd/NOTES.md.
- **Utah (started 2026-11-07)**: see states/ut/NOTES.md.
- **Colorado (built 2026-11-07)**: see states/co/NOTES.md.
- **Indiana (built 2026-11-08)**: see states/in/NOTES.md.
- **Arkansas (built 2026-11-08)**: see states/ar/NOTES.md.
- **New Hampshire (built 2026-11-08)**: see states/nh/NOTES.md.
- **Alaska (built 2026-11-08)**: see states/ak/NOTES.md.
- **North Dakota (built 2026-11-08)**: see states/nd/NOTES.md.
- **Idaho (built 2026-11-08)**: see states/id/NOTES.md.
- **Alabama (built 2026-11-08)**: see states/al/NOTES.md.
- **Kentucky (built 2026-11-08)**: see states/ky/NOTES.md.
- **Mississippi (built 2026-11-08)**: see states/ms/NOTES.md.
- **Delaware (built 2026-11-08)**: see states/de/NOTES.md.
- **Montana (built 2026-11-09)**: see states/mt/NOTES.md.
- **Nevada (built 2026-11-09)**: see states/nv/NOTES.md.
- **Minnesota (built 2026-11-09)**: see states/mn/NOTES.md.
- **Missouri (built 2026-11-13)**: see states/mo/NOTES.md.
- **New Mexico (built 2026-11-13)**: see states/nm/NOTES.md.
- **West Virginia (built 2026-11-13)**: see states/wv/NOTES.md.
- **Nebraska (built 2026-11-13)**: see states/ne/NOTES.md.
- **South Carolina (built 2026-11-13)**: see states/sc/NOTES.md.
- **Kansas (built 2026-11-13)**: see states/ks/NOTES.md.
- **Louisiana (built 2026-11-14)**: see states/la/NOTES.md.
- **Florida (built 2026-11-15)**: see states/fl/NOTES.md.
- **District of Columbia (built 2026-11-22, /dc/; bills from the Council's own LIMS API since 2026-11-30 (the owner's key and approval; states/dc/fetch_lims.py, one request every 3 s), LegiScan's last copy kept as the fallback (`DC_SOURCE=legiscan`), no longer downloaded; laws from the Council's law library)**: see states/dc/NOTES.md.
- **LegiScan states (2026-11-08): Tennessee, then Oklahoma, Maine, Rhode Island, Vermont.** Their shared design (legiscan.py, the query budget, states/legiscan_convert.py): see states/LEGISCAN.md.
- **Tennessee (built 2026-11-08 from LegiScan)**: see states/tn/NOTES.md.
- **Oklahoma (built 2026-11-08 from LegiScan)**: see states/ok/NOTES.md.
- **Rhode Island (built 2026-11-08 from LegiScan)**: see states/ri/NOTES.md.
- **Vermont (built 2026-11-08 from LegiScan; histories, sponsors, Acts and documents from the Legislature's own API since 2026-11-30, the owner's key, VT_API_KEY; roll calls and hearings still LegiScan's)**: see states/vt/NOTES.md.
- **Maine (built 2026-11-08 from LegiScan)**: see states/me/NOTES.md.
- **Adding a state (learned from NJ and VA):** missing settings fall back to New York's rules and wording, silently.
  Copy states/nj or states/va and decide each of these: in profile.py, `YEARS`, `LOWER`/`LOWER_NAME`/`TITLES`,
  `LEADERS`, `GOVERNORS`, `TOPICS`, `TOWNS_PATH`; in profile.js, `code`, `houses`, `titles`, `memberWords`,
  `greetings`, `years`, `sessionLabel`, `govReach`, `billUrl`/`textLinks`, `sessionEnds`, `govDeadline`, `dueLabel`,
  `passedBothBy`/`passedBothNote`/`passedBothGroup`/`passedBothNext`, `floorVotesEnd`, `diesAfterFloor`,
  `outOfTimeLine`, `sessionNotice`, `waitingHead`, `govYearsNote`, `partySource`, `openUntil`, `heldLabel`/`heldTip`/
  `heldNote`, `routine`, `oneNumber`, `continuedTo`, `requestsBills` (New York only), `townWord`/`findReps`,
  `stageText`/`stageTips`/`pastStageTips`/`outOfTime`, `commPairs`/`commNotes`/`moneyCommittees`/`secondCommittee`,
  `calendar`/`calendarDays`, `tracks`/`unsigned`/`override` (How's picture, `renderHowPic()`: "twins" or "relay"; what a bill the
  governor doesn't sign does, as `law` and `dies` lines with a tip; Nebraska's `trackVote`); and write how.html and weighin.html. Then run the review: record every tab, Statistics
  section, How section, bill panels at each stage and a watchlist, and grep the text for other states' names and rules.
- **Years kept (2026-11-16): every state keeps the same window,** `states/window.py`: this year and the four before, never
  before 2023 (`first_year()` = max(2023, year - 4): 2023-26 now, 2023-27 in 2027, 2024-28 in 2028). A two-year session
  counts while any of its years is in the window (2023-24 until 2029; New Jersey's 2022-23 until 2028). Each fetch.py takes
  its years from it (`W.years()`, `W.first_session()`); legiscan.py keeps sessions ending in it. States that already had
  older sessions keep them (CA, IL, TX, WA, OH from 2021; CT, OR from 2022; NJ from 2018). A year the window added back
  (2023 for the one-year states) never holds a state off the site: only this year and last (`W.recent()`) can;
  `W.settle()` turns an older year's missing parts into its own marker, data/<st>/incomplete_<session>, and build_data.py
  and data_check.py leave just that session out (`W.shown()`) until a later run finishes it. Exceptions: Virginia's LIS
  files start with 2024, so 2023 comes once from the legacy LIS's CSVs (Virginia paragraph); Arizona's 2023
  waits for its bulk file (above); Florida's 2023 is read from flsenate.gov's pages unless the owner adds its bulk file
  (FL_2023_json_<id>.zip) to states/fl/bulk.json. A one-year state's 2023 may need its `STATE.dated` / `SESSION_ENDS`
  entry once the data is there (each falls back to the computed rule).
- **Shared conventions (2026-11-01), so states can be compared later** (a "Compare states" page waits until most
  states are built). Every state follows these; `test/data_check.py` fails when one doesn't:
  - The same 14 topics with the same names (`TOPICS` in data_check.py): ag, biz, const, edu, env, gov, health, housing,
    human, labor, local, safety, tax, transp. A state maps its own committees, subjects or keywords onto them.
  - "What it does" names its source as a sentence: "From the Legislative Reference Bureau's synopsis."
  - Bills only (each chamber's bill type), plus constitutional amendments tagged "const"; other resolutions left out.
  - What skews comparisons is marked on the record: narrow bills (`narrow`: "place" for local bills for one city or
    county, as in GA and NC; "person", "org", "naming"), placeholder bills (`shell`, IL), and the session length
    (`YEARS`, `session_kind()` for states alternating long and short sessions). Two-year legislatures holding a different
    session each year (Arkansas regular + fiscal, Wyoming general + budget, Kentucky short + long; 2026-11-22, the owner's
    decision) set `STAT_CYCLE = True`: Statistics, Timing (24 months), the Sessions table (each cycle, then its two
    sessions by `sessionKind`) and /compare/ count each odd-even pair as one cycle ("2023–24"), as New York's two-year
    sessions (build_data.py's `to_cycles()`, `cycle_years()`); each session keeps its own pages, and the deadline rules
    still read past sessions of the page's own kind (`sessionTiming`).
  - Laws are stage 5 whatever the route (signed, without signature, over a veto, local bills ratified in NC); amendments
    stop at stage 3.
- **Hawaii (built 2026-11-15, from Open States; from the Legislature's own pages on data.capitol.hawaii.gov, with its IT's permission of 2026-12-01, from 2027 (states/hi/capitol.py), each year once its copy is whole, Open States kept as the fallback and for 2023-26)**: see states/hi/NOTES.md.
- **Iowa (built 2026-11-15; official pages, else Open States)**: see states/ia/NOTES.md.
