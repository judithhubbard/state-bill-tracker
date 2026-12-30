# How State Bill Tracker fits together

A map of the code: what runs, in what order, what it reads and writes, and where to look when something is wrong.
Standing rules are in [CLAUDE.md](CLAUDE.md); features and decisions in docs/features.md, data traps in docs/data-traps.md, each state's data quirks in `states/<st>/NOTES.md`.
Where this file and the code disagree, the code is right: fix this file.

Site: https://statebilltracker.pages.dev/ until launch (statebilltracker.org later). New York's live site,
albanybilltracker.org, runs from another repository; nothing here may change it.

## 1. The pipeline, end to end

```
download.yml (GitHub, every 2 h)       publish.yml (after each quick-lane download)          the browser
  states/<st>/fetch.py ... ──cache──►  build_site.sh                                     ──►  Cloudflare Pages
  (data/<st>/)                           build_data.py --state <st>  (per state, if changed)
                                           states/<st>/convert.py → records
                                           tracker.html + profile.js + how.html + lists_pages/*.js
                                         issues_site.py, compare_site.py, search_site.py
                                         front page (home.html), /your-bills/, /list/, /lists/edit/
```

### Downloading

- **One job per state**, in `.github/workflows/download.yml`. The list of jobs is `.github/states.json`: for each, `code`
  (data folder), `key` (its Actions cache), `paths`, `minutes` (time limit of the Download step) and `run` (the shell
  command). New Jersey's job also downloads Virginia; the `legiscan` job covers TN, OK, RI and the District of Columbia
  (DC also reads the Council's law library, `states/dc/laws.py`, and dccouncil.gov, `states/dc/contacts.py`); Maine
  (2026-12-17) and Vermont (2026-12-18) have their own.
- The commands are each state's `states/<st>/fetch.py`, usually followed by `states/<st>/contacts.py` (writes
  `data/<st>/contacts_<session>.json`). Shared downloaders:
  - `legiscan.py` (TN, OK, RI; Maine's and Vermont's copies kept as fallbacks): LegiScan's API into `data/<st>/legiscan/<session_id>/`. Counts every query in
    `data/legiscan/usage.json` and stops at 9,000 a month (`MONTHLY_STOP`; the free tier is 10,000).
  - `states/openstates_bulk.py <st>` (AZ, HI, IA, FL): Open States bulk files as a first copy (files named in
    `states/<st>/bulk.json`); the API then fills in changes (`states/az/fetch.py`, `states/hi/fetch.py`,
    `states/ia/openstates.py`), sharing the free tier's 250 requests a day (HI stops at 110, IA at 100).
  - `listing_dates.py`: compares FTP/folder listing dates across daylight-saving changes (TX, IL, MI).
  - `states/window.py`: which years every state keeps (`years()`, `first_session()`, `shown()`, `settle()`).
  - `openstates_people.py`: a state's current legislators from Open States' people repository on GitHub (CC0; a
    shallow, sparse clone of data/<st>/legislature/, reused for an hour), in data.openstates.org's people CSV columns.
    Every contacts script, photos.py and fetch_contacts.py read it since 2026-12-29 (Plural: its bulk files' costs are
    rising and the offering will change); checked against data.openstates.org's file for all 7,364 legislators (same
    people, names, emails, parties, seats and photos; only a few offices' phones differ, where that file left a
    Capitol office out).
  - `photos.py` (every job, its own "Add photos" step after the download): legislators' photos where the contacts have
    none, as `data/<st>/photos.json` (Open States' people file, official sites only; Congress: unitedstates/images;
    Louisiana: the Legislature's photos by seat). The source is downloaded again weekly (`photos_source.json`);
    build_data.py's `legislators()` reads it (`photos.image_of()`), and test/data_check.py LOOKs when under 80% have one.
- **Lanes.** The `plan` job reads the run history and splits states: **quick** (last three downloads all 30 minutes or
  less) and **slow** (first copies, crawl delays). Each lane's run starts the next two hours after it began (the `next`
  job; `.github/schedule.json`'s `busy` switch makes the quick lane hourly in weekday hours while legislatures meet:
  tools/schedule.py, read from main); the cron (`5 */2 * * *`) is a backup that downloads nothing and only restarts a
  chain that stopped. Only the quick lane starts `publish.yml` (the `publish` job); slow-lane data goes out with the next
  quick publish. publish.yml uploads only when a state was rebuilt, pages are pending, or by hand, and keeps a deploy
  log (cache `deploy-log-`) of each upload against `deploys_per_month` in schedule.json (null: no limit).
- After a successful download the job writes `data/<st>/last_checked` (the page's "updated" time) and saves the
  folder to its cache only when something changed (or the mark is over 12 hours old).
- **Markers that keep a state off the site:** `data/<st>/incomplete` (first copy not finished: the state isn't built,
  or keeps its last build's pages), and `data/<st>/incomplete_<session>` (one older session left out: `window.mark()`,
  `window.shown()`).
- New York (since 2026-11-22) is a download.yml job like the others, `states/ny/fetch.py`: the Assembly memos
  (`states/ny/memos.py`), the bills from the Senate's API (`fetch_bills.py --if-changed`: only when the API lists an
  update; the next session's prefiled bills in November and December of even years; the session just ended until
  February 15 of odd years), Assembly floor votes (`fetch_assembly_votes.py`), committee agendas (`fetch_agendas.py`) and
  contacts once a day (`fetch_contacts.py`). Its files are at the top of `data/` (its cache, `ny-data-v1`, names them by
  pattern), with the memos, the "last checked" mark and `problems.txt` in `data/ny/`. Past sessions'
  `bills_<year>.json.gz` and starting copies of contacts and Assembly votes are in git. Nothing comes from the
  ny-bill-tracker repository any more. `check_site.py` runs `check_fresh.py` for it once a day.
- By hand: `gh workflow run download.yml -f states=wi` (one state, doesn't publish); `copy-data.yml` hands a state's
  cached data to your computer.

### Converting

- `build_data.py` loads `states/<st>/profile.py` as `P` and `states/<st>/convert.py` as `C`. A converter provides
  `C.sessions()` and `C.load_session(session)` → `(records, index by number, fetched, codes)`; optionally
  `C.agendas(session)` and `C.parties()`.
- A record is a dict with `nums`, `title`, `summary`, `stage` (0-6, `stages.py`), `comm`, `vers` (each version's
  actions), `keyDates`, `votes` (`[house, kind, committee, day, yes, no, [[member, code], ...]]`: kind "F" floor, "C"
  committee; "R" a committee report's signatures, AK, WA, ME (divided reports) and DE (counts: "H#8 members (favorable)"), code the
  recommendation's wording: shown in History by `reportLine()`, never counted as a vote; then optionally the result where
  the count alone misleads, "P"/"F", "RP"/"RF" a motion to reconsider, "H" a motion that carried but held the bill
  (continued, tabled, suspense file, "do not pass"), "VP"/"VF" a voice vote, and what the vote did in the page's words,
  "Continued to next year" or "The {c} recommended it not pass": `voteDid()`; then, on a record joining two bills, the
  other bill's number for its votes, states/twins.py's `of_bill()`; docs/data-traps.md), `topics`, `narrow`, `shell`, `budget`, `ballot`, `chapter`, `prev` ... The stage is
  decided here, from the history: this is where most "wrong status" bugs live.
- Shared converters: `states/legiscan_convert.py` (`Rules`, `load_session(Rules, session)`; each LegiScan state
  subclasses `Rules`), `states/openstates_bulk.py` (puts bulk records in the API's shape). New York's: `states/ny/convert.py`.
- Two Python packages are named after keywords (`states/or`, `states/in`): their files import each other with `importlib`.

### Building one state: `build_data.py --state <st> --github DIR`

`main()` loads every shown session, fills each bill's places from its title where the converter gave none
(`states/places.py`'s `fill()`: the counties a bill is only about, for "Hide bills about other places"; every state but
New York, Congress and DC), links bills across sessions, and for each session:

1. Works out statistics (`insights()`), profiles, networks, similar bills (`similar_bills()`), trends, contacts
   (`contacts_for()`, from `data/<st>/contacts_<session>.json`), party balance (`balance.py`), towns
   (`P.TOWNS_PATH`), agendas.
2. Writes the side files under `DIR/data/`:
   - `issues_<session>.json` (`write_issues()`, matching rules in `issues.py`),
   - `status_<session>.json` and its pieces `data/v/<session>.<hash>.t<k>.json` plus `data/status.json`
     (`write_status()`, `write_status_shards()`): where each bill is, for every page outside the state's own, with its
     status words, "New" day and watchlist flags from `bill_labels()` (which runs `lists_pages/billlabels.js` in Node:
     the page's own `billfacts.js` and the state's profile over every bill; the issues file carries the words too),
   - `data/v/profile.<hash>.js` (the state's `STATE` object, for /your-bills/),
   - `compare.json` (`write_compare()`, for /compare/),
   - `<session>-text/<letter><n>.json` ("What it does" pieces of 500 numbers, from `bill_texts()`, which reads
     `data/<st>/texts_<session>.json`).
3. Splits the page's data (`split_payload()`) into files under `data/v/`, each named by a hash of its contents:
   - **list part** (`<session>.<hash>.list.json`): every bill's numbers, stage, topics, sponsors, dates, places, plus
     titles and histories of the first 150 rows (`FIRST_ROWS`); legislators, contacts.
   - **rows part**: every bill's title, history and `ROW_COLS`.
   - **shards** (`.s<k>.json`, current session only): everything an opened bill shows. A bill's shard is FNV-1a of its
     number mod the shard count (`shard_of()` here, `shardOf()` in tracker.html).
   - **other parts** fetched on demand: `stats`, `net`, `search`, `votes`, `hist`, `cos`, `towns` (big towns lists).
   - a **past session** has no shards: list, rows, and one `more` file.
4. Assembles the page from `tracker.html` (written with New York's names, replaced here), splicing in:
   `states/<st>/how.html` (How tab), `states/<st>/weighin.html`, `lists_pages/watchrules.js` + `billfacts.js` +
   `watchrows.js` (`<script id="watch-rules">`), `lists_pages/rows.css` (at `/*rows.css*/`), `lists_pages/sankey.js`
   (`<script id="sankey">`), `states/<st>/profile.js` (`<script id="state-profile">`, via `state_profile_js()`) and, on
   the public site, `lists_pages/named.js` (`github_page()`). The data tag `#bill-data` names the part files
   (`data-src`, `data-parts`, `data-shards`, `data-texts`); `frame_tabs()` and `sessions_nav()` pre-draw the frame.
   On the public site `github_page()` then moves the styles and shared scripts out of each page into files named by
   their contents (`asset_file()`): `/assets/app.<hash>.css` (tracker.html's styles with rows.css, a `<link>` in the
   head), `/assets/lib.<hash>.js` (named.js, watchrules.js, billfacts.js, watchrows.js, sankey.js) and
   `/assets/app.<hash>.js` (the main script), ordinary blocking `<script src>` tags where the inline ones were (so the
   order is unchanged), preloaded from the head. The state's profile, `#page-names` (the two names the build writes in:
   `SITE_TITLE`, `LEGISLATURE_NAME`) and the data tag stay in the page. The files are the same for every state:
   build_site.sh moves each state's `assets/` to the site's top, one copy, kept by browsers for good (`_headers`). A
   page is about 40 KB instead of 580 KB; a change to tracker.html uploads three new files plus the small pages. The
   Claude copies keep everything inline.
   - **Fonts** are the site's own (`site_fonts.py`, files in `fonts/`, made by `tools/subset_fonts.py`; OFL licenses
     beside them): every source page keeps its Google Fonts lines (for the Claude copies and for viewing unbuilt), and
     the build swaps them for `@font-face` rules (`site_fonts.swap_google()`; on state pages at the top of app.css),
     files at `/assets/fonts/<name>.<hash>.woff2`.
5. Writes `index.html` (current session), `<year>.html` (others), `/governor/index.html` (Congress: `/president/`,
   `GOV_SLUG`), `/watchlist/index.html`, and **`data/people.json`** in place of a `/<slug>/index.html` per legislator
   (2026-12-09, for Cloudflare Pages' 20,000 files: they were about 8,240 files, 45% of the site). `person_pages.py`
   packs every page at `/<st>/<slug>/` (members' pages, "Which Smith?" pages, `MOVED_PAGES` forwards, former members'
   pages) into one file a state: the member page with three gaps (name with title, id, address) and each member's
   values, the other pages whole; the build checks each packed page equals the page it rendered (else it writes that
   page as a file, as before). The Pages Function (`personPage()` in lists_pages/bill_worker.js) serves them at the
   same addresses, byte for byte; tools/sitemap.py lists them from the same file (`person_pages.expand()`). Troubleshooting:
   a member's page 404s → is the slug in `<st>/data/people.json` (`python3 -c "import person_pages as p;
   print(list(p.expand('_site/nh/data/people.json'))[:5])"`), and does `_routes.json` send `/<st>/*` to the Function?

Without `--github` it writes `site/<st>/<session>.html` with all data embedded (gzip+base64): the Claude copies.

### Building the whole site: `./build_site.sh [DIR]`

- Builds each state with `build_one` (4 at a time, biggest data first) into `built/<st>/`, unless `state_hash.py <st>`
  matches `built/<st>.hash` (then the last build is copied). The hash covers the state's data, the shared code, the
  state's folder and New York's (the fallback settings), `SITE_BASE`, `LAUNCHED` and **today's date**, so every state
  rebuilds at least daily. Outcome per state in `built/<st>.result` (rebuilt / failed / copy / skip), log in
  `built/<st>.log`. A failed state keeps its last pages.
- **What's worked out from the data is kept** (`built/cache/<st>/`, `BUILD_CACHE`; `.build-cache/` for build_data.py
  run alone): `bundle.pickle.gz`, build_data.py's `compute()` result per session (the split data files, the inputs of
  the issues, status and status-words files), keyed by `bundle_key()`: `state_hash.data_files()` (the state's data and
  all the build's Python code), the site's address and today's date. A change to the page's code only (`state_hash.
  page_files()`: tracker.html, lists_pages/*.js/css, the state's profile.js, how.html, weighin.html, issues.py) matches
  the key, and the build writes only the pages and page-dependent files ("data unchanged: pages only" in the log):
  seconds per state instead of minutes. Also kept: each bill's issue matches (`issues_<session>.json.gz`, keyed by its
  text and issues.py), billlabels.js's answers (`labels_<session>`), and, on a new day or new data, the last bundle's
  similar bills and split files where their inputs are unchanged. **Finished sessions are converted once**
  (2026-11-24, `load_session_kept()`): each past session's records (`C.load_session()`'s output) are kept in
  `sessions/<session>.pickle.gz` with the files the converter opened or listed while converting it (recorded by an audit
  hook, each with a hash of its contents or listing) and a key of the build's code and the site's address, not the date;
  a new day reuses them while those files are unchanged. What converting a session left in the converters' own tables
  (module-level dicts, lists and sets, and those on objects such as `RULES`: South Dakota's `parties()` reads one) is kept
  with it and put back. Measured 2026-11-24 (a next day's build, the cache in place): New York 93 s -> 70 s, New Jersey
  48 s -> 31 s. `KEEP_SESSIONS=off` turns this part off. A finished session's status words (`bill_labels()`) are keyed
  without the date too. What spans sessions (statistics, trends, networks, links between versions, parties) is still worked
  out every build, from the kept records. `BUILD_CACHE=off` works everything out; `NEXT_DAY=YYYY-MM-DD test/cache_same.sh`
  checks a next day's build from the cache against one without it (build_data.py's `BUILD_TODAY`).
- Then, from the built states: `issues_site.py` (/issues/, `issues/summary.json`, `issues/<id>/bills.json`),
  `compare_site.py` (/compare/, `compare/summary.json`), `search_site.py` (`search/<st>.json`, `search/topics.json`),
  `/status.json` (every state's `data/status.json`), the front page (home.html with JSON blocks `#issues`, `#compare`,
  `#power` from `front_page.map_data()`, `#after` from `front_page.next_data()`, `#past` from
  `states/party_history.json`), /about/, /your-bills/, /list/, /lists/edit/ (from `lists_pages/*.html` with
  `common.css`+`rows.css`, `billfacts.js`+`status.js`+`common.js`+`watchrows.js`, `named.js`, `embed.js`, `watchrules.js`,
  `onelist.js`, `listview.js` spliced at `/*name*/` markers; the front page gets `billfacts.js`, `status.js` and `named.js` the same way), /welcome/ny/, `_headers`, `robots.txt`, 404.html.
- Fails above 19,500 files (Cloudflare Pages' limit is 20,000 a deployment). About 10,100 since legislators' pages moved
  into `data/people.json` (2026-12-09; 18,250 before).
- `ONLY="wy sd" ./build_site.sh /tmp/out` builds a few states locally.

### Publishing: `.github/workflows/publish.yml`

- Triggers: each quick-lane download run (`from_download=true`), by hand (`gh workflow run publish.yml`), and daily at
  10:50 UTC (which also runs the data checks). One publish at a time (`concurrency: site`, queued, never cancelled).
- Restores every state's cache (one step per state, New York's included: `check_site.py` fails if a state in
  states.json has none) and the `built/` cache, runs `build_site.sh _site` with `SITE_BASE=https://statebilltracker.pages.dev/`,
  notes each state's bill counts in `built/freshness.json` (`check_site.py --record`, for the daily check), saves `built/` (and deletes all but the newest two `built-pages-` copies: `tools/prune_caches.py`, which download.yml
  runs for each state's copies too), and deploys with `wrangler pages deploy` (project `statebilltracker`) only if some state was rebuilt
  (or it was started by hand).
- After deploying, every run (rebuilt or not): `tools/agenda_seen.py` logs, per state, when each bill first showed up on
  a committee agenda, to measure how much notice each state gives (collected since 2026-11-22; no page yet). It reads
  the live sessions' `_site/<st>/data/status_<session>.json` (whose rows carry the meetings to come), not the
  converters, and nothing in the build reads its logs. One file per state, `agenda_log/<st>.json`, in its own cache
  (`agenda-log-<run>`, saved every run, older copies pruned); each item keyed session|bill|committee|meeting time, with
  the run that first saw it, the state's `last_checked` then and at the run before (the 2-hour window), when it
  disappeared, and marks for items already listed when the log began or seen after a gap of over 12 hours.
  `python3 tools/agenda_seen.py --report --logs DIR` prints each state's notice (median, 10th and 90th percentile, in
  days); the step prints it in each publish run's log.
- A state whose build failed fails the run after deploying ("The build failed for: ..."), so GitHub emails the owner.

### Checking

| Check | Runs | Reports |
|---|---|---|
| `test/check.sh` | by hand, after editing tracker.html or build_data.py | terminal. Builds **New York** (`data/bills_*.json`), parses scripts, finds duplicate functions, clicks every control in headless Chrome (`test/crawl.js`) |
| `test/same.sh [commit]` | by hand, for changes that shouldn't change what visitors see | terminal; compares snapshots (`test/snapshot.js`) |
| `test/data_check.py [st ...]` | by hand after any converter change; daily in publish.yml | FAIL/LOOK lines, ends "`N problem(s)`"; nonzero exit fails the run. Its "wording:" lines are `test/wording_check.js`, which runs tracker.html's own wording code (`floorLine()`, `lawLine()`, `voteCarried()`, the profile's `resetLine()`) on each session's bills and compares each claim with the record |
| `check_site.py` | daily in publish.yml | contacts fresh and plentiful, NJ/CA texts present, VA date rule, publish.yml restores every state; each state's data still updating (`freshness()`): last successful download (`data/<st>/last_checked`; warn over 26 h, FAIL over 48 h; New York's is `check_fresh.py`'s), the Download step failing in each of a job's last 6-12 runs (FAIL) or half of them (warn), a live session's bill count down 2% and 5 bills from the last build of an earlier day (FAIL; `built/freshness.json`, written by `check_site.py --record` after every build), and, in session only (floor votes this year, before the day past same-parity years' last big floor-vote days say it ends), no new bill action for more than max(14, the state's usual quiet spell + 7) days (FAIL; half that warns); a stopped download under an owner-acknowledged known wait (`states/<st>/waiting.json` until its date, and the state's refusal note `data/<st>/refused.json` under 26 h old: docs/features.md) is listed under "Known waits", not a FAIL. Warnings go to the run's summary only. Test with `CHECK_DATA`, `CHECK_BUILT`, `CHECK_TODAY` |
| `tools/openstates_check.py` | daily in publish.yml (after the data checks) | each live session against Open States' API v3 (one request: the session's bill count and its newest action): our newest action 3+ days behind theirs LOOK, 7+ FAIL; our count's ratio to theirs 10% under the state's own 14-day median LOOK, 20% FAIL (counts never match: we merge companions and keep only bills and amendments, so only a falling ratio counts). History and the jurisdictions list (weekly) in the `openstates-check-` Actions cache, `.openstates-check/`. About 55 requests a day, stops at the daily limit. `--dry-run` prints the mapping |
| `tools/contacts_audit.py [st ...]` | daily in publish.yml (last of the data checks) | each state's newest `contacts_<session>.json` (no downloads) against the last audit's snapshot (`.contacts-audit/<st>.json`, the `contacts-audit-` Actions cache), member by member: more than 3 members losing a party, email or form, phone, own phone, page, photo (`photos.image_of()`) or office, or more than max(3, a tenth) gone from the same file, FAIL; a failing state keeps its old snapshot until fixed, accepted (`-f contacts_accept=sc`, `CONTACTS_ACCEPT`) or 7 days pass; fewer losses, seat changes, new members and a new session's turnover warn. The summary's table counts each state's gaps (a shared line, labeled switchboard/message/main/caucus or shared by 5+ members, isn't the member's own phone; "n/a" for `CONTACT_GAPS`); names in `.contacts-audit/report.md`, the run's `contacts-audit-<run>` artifact. Test with `CHECK_DATA`, `CONTACTS_AUDIT_DIR`, `CHECK_TODAY`, `CONTACTS_AUDIT_DRY=1` |
| `tools/stats_check.py [st ...]` | daily in publish.yml (after the contacts audit) | the statistics on the live site (the page's list and stats parts, compare.json; no legislature's site) against themselves: the past sessions' laws in Outcomes by session, the Odds chart, the Timing chart (its "Next year" columns included) and /compare/ (general bills, with its constitutional amendments added back) must agree; and each finished session's outcomes (bills, passed, laws, vetoed) and /compare/ odds against the last run's snapshot (`.stats-audit/<st>.json`, the `stats-audit-` Actions cache). A difference over max(2, 0.5%) FAILs, smaller ones warn; a failing place keeps its old snapshot until fixed, accepted (`-f stats_accept=ny`, `STATS_ACCEPT`) or 7 days pass. `KNOWN` for explained differences. Test with `STATS_AUDIT_DIR`, `STATS_AUDIT_DRY=1`, `SITE` |
| `tools/accuracy_check.py [--states ...]` | daily in publish.yml (last of the data checks) | a sample of bills (about 8 a state: starred (`tools/goatcounter.py`), moved this week, random) on the live site (/status.json, the status pieces) against each legislature's own record now (`tools/accuracy/<st>.py`, the download's own server and pace; bulk lists compare every bill). Stale 2+ days, different stage or outcome, missing, not found; any different or >2 stale in a state FAIL; `KNOWN` explained, `SKIP` (Arizona). Table in the run's summary. `--simulate st:NUM:stage:day` to see it fail |
| `test/site_check.js` (site-check.yml, 11:30 UTC) | daily, against the live site | freshness (8 h quick lane, 30 h others; a LOOK for a state with a `states/<st>/waiting.json` until its date), bill counts, script errors, phone-width overflow, axe-core, keyboard; the pages beyond the states (`nationalPages()`: Issues, an issue page, the compact page, rules, Compare, How, Members of Congress, Your legislators, Your bills, and Your bills with an issue followed); each kind of page counting its visit under its own address (`countedPages()`, GoatCounter's requests answered in the browser); ends "`N problems:`" |
| `tools/count_check.py` | daily in site-check.yml, after the site check | GoatCounter's last 7 days against the readership page: an event shown nowhere on it (unless in `SILENT`, with its reason), a page `engagement.page_kind()` can't name, a bill's title on another page's address, visitors' script errors. LOOK lines only, and no counts (the log is public) |
| `tools/uptime.py` (uptime.yml) | hourly, against the live site | a page of each kind (front, a state and its script, a bill page, legislators, Your bills, an issue, rules), status.json and both Workers answer 200 with their words; a part failing twice, 3 minutes apart, FAILs |
| `test/issues/get.py`, `check.py` | by hand, after an issue rule change | samples of matches to read |
| `test/consistency.js` | by hand, against a local build (`ONLY="ne co va us tn nv nd de" SITE_BASE=http://localhost:8766/ ./build_site.sh DIR`, served) | FAIL when a bill's status words, watchlist group and deadline, or "New" differ between views; ends "`N problem(s)`" |
| `test/card_parity.js SITE` | by hand, before changing an opened bill (docs/tracker-map.md "Making a change"), against a local build (`ONLY="ny us wa" SITE_BASE=http://localhost:8765/ ./build_site.sh SITE`; no server needed) | FAIL when an opened bill holds different parts (road, Next and odds, Your side, rows and Draft, links, log, actions, What it does with Issues/Topics, folds, copy link, star, list button) in the solo view, the Watchlist tab, Your bills, /list/ or an issue page than in the Bills tab's panel, unless its `DELIBERATE` table names the difference |
| `test/ports_check.js SITE`, `test/profile_check.py`, `test/tokens_check.py` | in `test/check.sh` | FAIL when the build's Python copies of page logic, profile.py and profile.js, or the pages' shared color tokens disagree (notes/duplication.md) |
| `test/hash_check.py SITE` | by hand, after touching `shard_of()` or `BillFacts.hash()` | FAIL on bill numbers the two place differently |
| `node test/deadlines.js` | in check.sh; daily in publish.yml | FAIL when a state's `govDeadline()` gives another day than its constitution's rule for a case in its table; KNOWN for recorded differences not yet fixed |
| `test/cache_key_check.py [st]` | in check.sh (Wyoming) and weekly in cache-check.yml | FAIL on a file the build imports (every state) or opens (one state's build, audit hook) that `state_hash.py`'s lists leave out, or that compute() reads but only `page_files()` lists |
| `test/cache_same.sh st ...` | weekly in cache-check.yml (WY, SD, RI, from publish's `built/cache`); by hand | FAIL when a build from the cache differs from one with `BUILD_CACHE=off` |

**Who sees failures:** only the owner, by GitHub's emails. A Claude session sees nothing unless it looks:
`gh run list --workflow publish.yml`, `gh run list --workflow site-check.yml`, `gh run view <id> --log-failed`.
`update.yml` (New York's old workflow, by hand only), `check_fresh.py` and `fingerprint.py` belong to it and don't run here.

## 2. Where each thing a visitor sees is drawn

### A state's page (`/<st>/`, `tracker.html`)

One script; `STATE` (the state's profile) is defined before it. Start-up: `hydrate()` → `wire()` (all event handlers)
→ `render()`. Data arrives on demand: `readParts()`, `need(part)`, `needBills()`, `needShard()`, `prefetchBill()`,
`getJson()` (a 404 re-reads the page for the new file names: `rename()`), merged by `MERGE`; hidden tabs are drawn when
opened (`later()`, `STALE`, `showView()`).

- **Bills tab** (`#view-bills`): filters `matches()`, `parseQuery()`, `sortBills()`; "Where it is now"
  `renderPipeline()`; topics `renderTopics()`; the Issue filter `loadIssues()`/`fillIssues()`; list `renderList()`.
- **A bill row:** `billRow()` → `statusText()`/`statusParts()` (the status words: `BillFacts.words()` from `BF.factsOf(b)`,
  lists_pages/billfacts.js, the same words every other view shows; the line under them: `STATE.stageText`,
  `endedOf()`, `STATE.endedNote`), `track()` (the pips: `BillFacts.pips()`), `panelTags()`, `partyTag()`, `watchButton()`.
  Every view's bill row has the same parts, styled once in lists_pages/rows.css (`.pips`, the status label `.stg`, the
  grey date line `.stw`): the Bills list, the Watchlist tab and /your-bills/ (watchrows.js), and at a compact size the
  front page's lists, /list/, the list editor and the issue pages (issues_site.py's `pips()` is the Python copy).
- **The opened panel:** `fillDetail()`, indented under the title with a rule down its left, in this order: "What you can
  do" (`nextSteps()` / `planFor()` / `contactBook()` / `holdUp()`, `oddsLine()`; `draftFor()` writes the email), "What
  it does" (the summary, `whatItDoes()`/`loadBillText()`), "History" (`historyBlock()`: the main steps with each passing
  floor vote's tally on its line, other votes on their own, committee reports' signatures (`reportLine()`); only what happened: the governor's due date is in the Next block's head), "Who sponsors it"
  (`sponsorsBlock()`, `panelTags()`), `chapterAmendment()`, `signingMemo()`, `vetoMemo()`, `twinLine()`, `lineage()`,
  `similarBlock()`, `verBlock()` (each version's "Every action"), then the official links (`STATE.textLinks()`) and "Copy
  link to this bill". The bill's own veto message (build_data.py's `veto_note()`) is right under its road, in every view
  that draws the road (`nextSteps()`, so watchlist cards too): `vetoTop()` (2026-12-07, the owner), "Why the governor
  vetoed it · From Gov. Whitmer", a closed row in "History"'s style; opened, the whole letter as a quotation (`.vb-quote`)
  and its source line; after `vetoDay()`'s "Vetoed on Jun 17, 2026." (where `standNote()` dates a moving bill's steps); "It became law over the veto." on a law passed over
  it; a line-item veto's on the law. `vetoMemo()`, lower down, shows only an earlier version's message. A message read
  from a scanned letter by OCR (states/letters.py's `scanned()`/`ocr_letter()`: WY, MT, OR, SC, NC, AZ, KY, TX, a few WI)
  ends with "Read from a scanned letter; a word may be off. Original letter ↗". `pocketNote()`
  (2026-12-07, in the same place): a vetoed bill with no message of its own whose history says "pocket veto" gets the profile's
  `STATE.pocketVeto` line ("Pocket veto: the governor didn't sign it ..., so no message was issued.", "Pocket veto" a TERM
  with the `unsigned` dies line's tip); set for AL, NM, NJ, ME, MI, OK. Letters copied by hand: `vetoes_by_hand.json`
  (notes/vetoes-by-hand.md). A watchlist card opened below its row (`watchCard(x, true)`) is the same panel: its own "What you
  can do" (`.wcan`), then `fillDetail()` of a `details.morebill.inplace`. `historyTags()`.
- **Where you live** (`#whereBox`): `renderMyReps()`, `myReps()`, `setCounty()`, `setTown()`, `setRegion()` (Congress),
  `renderTownReps()`, `renderTownRepsByHouse()`, `lookUpReps()` (Census geocoder's 2026 districts, `STATE.addressLookup`, public
  site only; `censusDistrict()` matches named districts to `DATA.districtNames`, `floterials()` adds New Hampshire's).
- **Watchlist tab** (`#view-watch`): `renderWatchView()`. Its rows, groups and order come from
  `lists_pages/watchrows.js` (`WatchRows.place()`, `.draw()`; the words are `statusLabel()`'s) with deadlines from `lists_pages/watchrules.js`
  (`WR = WatchRules.make(STATE, ...)`; `deadlineOf()` and `W_GROUPS` are aliases). The card: `watchCard()`,
  `keyAction()`, `logBlock()`. News: `newActions()`, `newsBox()`, `updateWatchTab()`. Sharing: `shareBox()`,
  `publishAction()`, `schedulePub()`/`savePub()`. Embedded in /list/ and /your-bills/ frames: `EMBED`, `embedCard()`,
  `embedShow()`, `embedSize()`.
- **Statistics tab:** `renderStats()`, `sankey()` (draws with `lists_pages/sankey.js`), `monthChart()`, `renderNet()`,
  `renderWho()`, `renderTrends()`, `renderOutcomes()`.
- **How tab:** `showHowSec()`, `renderHowComm()` (`STATE.commPairs`), `renderHowCal()`; text from `states/<st>/how.html`.
- **Legislator pages** (`/<st>/<slug>/`, `PRESET.who`): `renderPerson()`, `renderPersonStats()` ("Their numbers"),
  `renderOpenNow()` / `comingUp()` ("Open for comment").
- **/<st>/governor/** (Congress: /us/president/; `PRESET.gov`, `frame_tabs(..., "gov")`): `renderGovCard()` (name, party,
  since: the list part's `govNow`; `GOV_REACH`), `renderGov()` in `#govRec` (the Record view; no tabs on
  this page): the desk (stage 4, by `b.due`), this session's decisions by the governor in office (`GOV_KINDS`: signed,
  without signature, vetoed, overridden), earlier sessions (the stats part's `govRecord`, `governor_record()`) and vetoes
  with a message (`vetoMsgs`). Linked from the party line's Governor panel and decided bills' "What you can do" (`govLink()`).
- **/<st>/watchlist/**: the same page with `frame_tabs(..., "watch")`.
- Notice above the tabs: `sessionNotice()`, `shortNotice()`, `staleNotice()` (a known wait's own notice from `STATE.waiting`, states/<st>/waiting.json). Analytics: `countUse()`, `countOnce()`.

### Pages across states

| Page | Source | Main functions |
|---|---|---|
| Front page `/` | `home.html` (+ `named.js`) | map `drawMap()`, `control()`, `partyPanel()`; Show menu `render()`; issue view `drawIssue()`, `showPanel()` (reads `issues/<id>/bills.json`), `drawChart()`; "Bills that became law" `lawsView()`; Your bills panel `drawMine()`, `starClick()`, `markSeen()`, `mineView()`; search `prep()`, `load()`, `parse()`, `numScore()`, `run()`, `searchView()` (reads `search/<st>.json`) |
| `/issues/`, `/issues/<id>/`, `/<st>/issues/` | `issues_site.py` | `main()`, `by_issue_page()` (the index and each place's issues), `issue_page()`, `tile_map()`, `bill_items()`, `stage_text()` (the build's words, from the issues file); the bar and views (`issue_bar()`, `now_group()`; `lists_pages/issueviews.js`'s `IV`); a row opens in place (`num_button()`; `lists_pages/issueopen.js` with embed.js's `Opener`; older bills' `litePanel()` from `issues/<id>/light.json`, `write_light()`) |
| `/compare/` | `compare_site.py` | `page()`, `latest()`; chart from `sankey.js` |
| `/your-bills/` | `lists_pages/yourbills.html` | tabs `syncTabs()`, `drawStrip()`; `drawStarred()`, `drawLists()`, `drawFollows()`; rows via `OneList.items()`/`.draw()` (`onelist.js`); a row opens the state's card in a frame (`embed.js`'s `Opener`) |
| `/list/<slug>` (older `/list/#<slug>`) | `lists_pages/list.html` | `load()`, `redraw()`, `drawButtons()`; `Frames.show()` with `listGroups()` (embed.js): each state's page draws its bills |
| `/lists/edit/` | `lists_pages/edit.html` | `openList()`, `drawBills()`, `addBill()`, `search()`, `save()` |
| `/about/`, 404 | `about.html`, `notfound.html` | static |
| `/welcome/ny/` | `lists_pages/welcome-ny.html` | takes New York visitors' saved data from albanybilltracker.org's forwarding pages |

## 3. Shared code and settings

- `lists_pages/billfacts.js` (`BillFacts`): **the status words** (`words(S, f)`), the facts they need from a bill's
  history (`make(S, opt).factsOf(b)`: ended mid-session, carried over, amendments and second passage, sent to the voters,
  the session's bills died), an amendment's next step (`nextStep`), "New" (`newsDay`, `isNew`), the bill-number hash
  (`hash`, = build_data.py's `shard_of()`), `runProfile` (a profile outside its page), an action in plain words
  (`make(S).plainAction()`, `newsWhat()`, `latestNews()`: the build writes the last into the status rows) and a bill
  number as shown (`numText`). On state pages, the list pages,
  the front page, and in the build (`lists_pages/billlabels.js`, run by `bill_labels()` in build_data.py).
- `lists_pages/status.js` (the front page and the list pages): watchlist storage (`WKEY`, `readWatch`, `writeWatch`,
  `entryOf`), the status reader (`statusIndex`, `statusOf`, `pieceOf`, `wholeStatus`, `rowOf`: a status row's columns by
  name), `fmtDay`, `numText`, and the number search (`BillSearch`: home.html's and the list editor's).
- `lists_pages/common.js` (/your-bills/, /list/, /lists/edit/): state names `NAMES`, `esc`, `countUse`, `infoTip`,
  `allStarred`, `lookUp`, `billRow`, the lists Worker (`api`, `myList`, `readFollows`, `readNamed`).
- `lists_pages/watchrules.js` (`WatchRules`): deadlines and groups; read by tracker.html, onelist.js and the build.
- `lists_pages/watchrows.js` (`WatchRows`): the watchlist's rows and groups, news box; `rows.css` styles them (classes
  `wr-*`).
- `lists_pages/onelist.js` (`OneList`): /your-bills/'s list across states; runs each state's `profile.<hash>.js`.
- `lists_pages/listview.js` (`ListView`): a shared list's top, Sort by, folding groups and their order, the same on
  /list/ and a list's tab on /your-bills/.
- `lists_pages/suggest.js` (`Suggest`) and `suggest.css`: a list's "Suggest a bill or a change" form on /list/, and the
  author's suggestions on /list/ and /your-bills/ (the lists Worker's `/lists/<slug>/suggest` and `/suggestions`).
- `lists_pages/embed.js` (`Frames`, `Opener`, `listCodes`, `listGroups`): state pages in frames at `#embed=...`. The issue pages carry its `Opener` part with `issueopen.js`.
- `lists_pages/named.js` (`NamedLists`): the list button beside each star; on state pages, the front page, the editor.
- `lists_pages/sankey.js` (`drawSankey`): the odds chart, for the Statistics tab and /compare/.
- `lists_pages/common.css`: styles for the three list pages.
- Python: `governors.py` (`in_office()`: who is governor today, from `P.GOVERNORS` and `states/legislatures.json`;
  `apply_leaders()`), `balance.py` (seats by party), `states/window.py`, `stages.py`, `issues.py` (issue rules),
  `site_meta.py` (link previews, analytics, `SUPPORT`), `states/legislatures.json` (seats, override rule, governor).
- **The profile.** `states/<st>/profile.py` (Python: `DATA`, `SITE_DIR`, `STATE_NAME`, `LOWER`, `YEARS`, `GOVERNORS`,
  `LEADERS`, `TOPICS`, `TOWNS_PATH`, `TIMEZONE`, `session_of()`, `session_label()`) and `states/<st>/profile.js` (the
  `STATE` object). Main hooks: `code`, `houses`, `years`, `sessionLabel`, `stageText`, `govDeadline`, `passedBothBy`,
  `sessionEnds`, `opens`, `dated`, `originDeadline`, `endedNote`, `heldAction`, `amendments`/`amendmentOnce`/
  `amendmentFinal`, `gates`, `lawWord`, `vetoReturns`, `executive` (Congress), `listsApi`. **A missing setting falls
  back to New York's wording, silently.**
- **Saved in the browser** (localStorage): per state `abt:<st>:watch`, `:log`, `:stance`, `:reps`, `:county`,
  `:whoorder`, `:visit`, `:lastvisit`, `:statsec`, `:howsec`, `:commmode`, `:commsort`, `:carried:<session>`,
  `:published:<session>`, `:pubtext:<session>` (prefix `STORE` in tracker.html; New York's are
  `abt:ny:` since `moveNewYork()`, which copies its old plain `abt:...` names once). Site-wide: `abt:lists` (named
  lists), `abt:all:published`, `abt:follows`, `abt:supportnote`, `abt:issueview`, `abt:tabseen`,
  `abt:yourbills:tab` / `:recent` / `:bystate` / `:rows`.

## 4. Outside services

- **Cloudflare Pages**, project `statebilltracker` (secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`).
- **Workers:** `state-lists` (`lists_worker/`, KV namespace STATE_LISTS bound as `LISTS`; secret `ADMIN_TOKEN`; every
  profile's `listsApi`); `state-cron` (`cron_worker/`, no timer); `state-ga-relay` (`ga_relay_worker/`, no storage; secret
  `RELAY_KEY`): fetches public www.legis.ga.gov/api/document/ files (Daily Reports, agendas) for states/ga/daily.py, which
  GitHub's runners can't reach (their connections time out; Cloudflare's network is answered normally); daily.py tries
  directly first and uses it only through `GA_RELAY_URL` / `GA_RELAY_KEY` (GitHub secrets, download.yml's Download step).
  Never deploy as, or bind to, the live NY site's
  `albany-lists` / `albany-cron` or its LISTS namespace. `lists_admin.py` manages lists and codes (token from
  `LISTS_ADMIN_TOKEN` or `~/.state_lists_admin`); `lists-backup.yml` exports (`tools/lists_backup.py`, paged `/admin/export`) and encrypts daily (`LISTS_BACKUP_KEY`), kept 90 days; restore steps in `tools/lists_backup.py`.
- **Keys** (names only): GitHub secrets `NYSENATE_API_KEY`, `OPENSTATES_API_KEY`, `UTAH_API_TOKEN`, `INDIANA_API_KEY`,
  `LEGISCAN_API_KEY`, `LISTS_ADMIN_TOKEN`, `LISTS_BACKUP_KEY`, `GA_RELAY_URL`, `GA_RELAY_KEY` (the relay Worker's
  `RELAY_KEY`; kept nowhere else); on the owner's computer `~/.nysenate_api_key`,
  `~/.openstates_api_key`, `~/.utah_api_token`, `~/.indiana_api_key`, `~/.legiscan_api_key`, `~/.state_lists_admin`,
  `~/.state_lists_backup_key`. The repository is public: never print or commit one.
- **Quotas:** LegiScan 10,000 queries a month (stops at 9,000); Open States 250 requests a day shared by AZ, HI, IA, the daily cross-check (about 55), and
  by local runs; Cloudflare Pages 500 deploys a month and 20,000 files a deploy; KV free tier 1,000 writes a day.
- **Analytics:** GoatCounter (`statebilltracker`), only once `LAUNCHED=1`. The owner's readership page reads it (and Search
  Console, the email Worker's counts and the crawler counter): tools/readership.py, docs/hosting.md "Readership page".

## 5. Troubleshooting: if X looks wrong, look at Y first

- **"Hide bills about other places" hides a bill it shouldn't (or the box doesn't show).** The bill's places:
  `states.places.places_of(st, title, local)` (New York: `states/ny/convert.py`'s `place_counties()`); the box needs the
  visitor's county or a town tied to its counties (`DATA.townCounties`, `places.town_counties()`), tracker.html's
  `homes()` and `farAway()`.

- **A bill's stage or status is wrong.** The stage comes from `states/<st>/convert.py` (or `legiscan_convert.py`'s
  `work_out()` and the state's `decode()`). Load the session (`C.load_session(year)[0]`) and look at the record's `vers`
  actions and `stage`; about 19 converters also print totals against the official lists with
  `python3 -m states.<st>.convert`. Then `python3 test/data_check.py <st>` and read docs/data-traps.md's
  "Data traps". If the stage is right but the words are wrong, see the next item.
- **The words for where a bill is differ between pages.** They all come from `BillFacts.words()`
  (lists_pages/billfacts.js): the state's page works them out in the browser, every other view shows what the build
  wrote (`bill_labels()` → status rows, issue files, search files). A difference means the build's run of a profile hook
  failed or saw other data (billlabels.js catches a hook's error and leaves that fact out), or the page and the build ran on
  different days. `test/consistency.js` compares every view on a local build.
- **A deadline or watchlist group is wrong.** `lists_pages/watchrules.js` (`deadlineOf`, `canAct`) with the profile's
  `govDeadline`, `passedBothBy`, `sessionEnds`, `originDeadline`, `dated`; then `WatchRows.place()`. On /your-bills/ the
  same rules run on a stand-in bill built from the status row (`onelist.js` `itemOf()`), with the facts `f` from
  `/status.json` (`write_status_shards()`).
- **The state Watchlist and Your bills disagree.** /your-bills/ has no history: what it needs from one comes as the status
  row's flags ("e" ended, "r" veto still open, "d" voters done, "a"/"2" amendment and second passage) and its "New" day,
  from the build. Compare `watchRow()`/`canActNow()` in tracker.html with `itemOf()` in onelist.js; `test/consistency.js`
  compares the groups and deadlines.
- **A page change isn't live.** Is a publish queued or running? `gh run list --workflow publish.yml`. A run can take
  35-50 minutes when many states rebuild, and runs queue one at a time. Did it deploy? A run started by a download
  deploys only if some state was rebuilt; start one by hand to force it. Did the change reach `state_hash.py`'s list?
  A file it doesn't cover (front page, issue pages) needs no state rebuild, but a new shared file a state page uses must
  be added there, or states keep their old pages until tomorrow.
- **The daily site check failed.** `gh run list --workflow site-check.yml`, then `gh run view <id> --log` and read from
  the line "`N problems:`" (FAIL lines first, then LOOK). For data checks, the publish run's "Check every state..." step:
  read from "`N problem(s)`". Run one state again: `gh workflow run site-check.yml -f states=wy`.
- **A state is missing from the site.** `data/<st>/incomplete` (first copy not done), no data yet (cache empty), or its
  build failed (publish run log: "BUILD FAILED" with the last 40 lines). Is it in `.github/states.json`, publish.yml's
  restore steps and `build_site.sh`'s `STATES`? A missing older session: `data/<st>/incomplete_<session>`.
- **A state is stale ("updated" old).** Its download job in the latest download.yml run (timed out? `continue-on-error`
  hides a failed Download step: read its log); `data/<st>/last_checked` is written only after a successful download.
  Which lane it's in is printed by the `plan` job.
- **Contacts wrong** (phone, email, committee, party). `states/<st>/contacts.py` → `data/<st>/contacts_<session>.json`
  → `contacts_for()` in build_data.py → `contactBook()` / `phonesHtml()` / `emailHtml()` / `formHtml()` in tracker.html.
  Governor contacts: the profile's `govReach`. Leaders: `P.LEADERS`, `governors.apply_leaders()`.
- **A 404 on a data file.** Files in `data/v/` are named by content and replaced on each build; a page open across a
  deploy re-reads its own HTML for the new names once (`rename()`). Repeated 404s mean the page and its files came from
  different builds, or `_headers` cached an old page. Status pieces fall back to `status_<session>.json`.
  `test/site_check.js` makes such a 404 (or a page timing out) a LOOK when a publish's upload finished in the ten
  minutes before it (`deploysBetween()`, 2026-12-29).
- **Phone layout overflows.** Check `document.documentElement.scrollWidth` with a bill open in a 375px frame; shared class
  names (`.key`, `.more`, `.num`) are the usual cause. `test/site_check.js` reports these per state.
- **Wrong governor or leader.** `governors.in_office()` reads `P.GOVERNORS` by date; never the list's last entry.
- **Issue page counts wrong.** `issues.py` rules → `write_issues()` → `issues_site.py`. Check with `test/issues/get.py`.
- **Search doesn't find a bill.** `search_site.py` reads only live sessions' `status_<session>.json`; home.html's
  `parse()` and status.js's `BillSearch.numScore()` match numbers.
- **The build is near the file limit.** build_site.sh prints the count; shards (`SHARD_GZ`) and status pieces
  (`STATUS_GZ`) are the files that grow.
