# State Bill Tracker: the multi-state version

statebilltracker.org: one codebase with a profile per jurisdiction (every state, DC at /dc/, Congress at /us/), each
in its own folder (/ny/, /nj/ …). Started 2026-10-27 as a copy of ny-bill-tracker (commit b312227, in
/Users/jk/Dropbox/Claude/AlbanyBillTracker); launched 2026-11-21; New York moved here 2026-11-22.

The repository is public (since 2026-11-01, for free GitHub Actions minutes). **Never commit secrets:** keys live in
~/.<name> files and GitHub secrets; check `git log -p` before committing anything that reads a key.

## Where things are written down

This file holds the standing rules. The detail is in these files; read the one a task touches before changing code:

- **ARCHITECTURE.md**: the whole site's map: download to publish, which checks run where, where each visible part is
  drawn, shared code, troubleshooting. Read it first when diagnosing a problem.
- **docs/tracker-map.md**: tracker.html and build_data.py in detail (the pieces, data parts and shards, the map of
  tracker.html's functions, startup, Albany's January chores).
- **docs/features.md**: each feature and the owner's decisions about it: daily checks (check_site, openstates_check,
  contacts_audit, accuracy_check), Wikidata photos, tabs, saved settings per state, Congress's vehicle bills, national
  issues and their feeds and follows, Find a bill, /compare/, "What it does" from bill text, bills about one place,
  bills passed inside a larger bill, omnibus bills, the money step, identical House and Senate bills as one record, bill
  pages and link previews, constitutional amendments.
- **docs/data-traps.md**: every data trap found so far, with the check that now catches it.
- **docs/hosting.md**: Cloudflare Pages, the workflows (download.yml lanes, publish.yml), the launch and its checklist,
  the Workers.
- **states/<st>/NOTES.md**: each state's sources, formats, quirks and totals checked; **states/LEGISCAN.md** for the
  LegiScan states; **states/LIGHT.md** for older years' light records. Read the state's notes before changing its code.
- **notes/todo.md**: the to-do list ("Open now"). notes/data-requests.md: requests sent to legislatures.
  **notes/ is its own private repository** (github.com/judithhubbard/state-bill-tracker-notes, since 2026-12-21: the
  main repository is public); commit and push notes there (`git -C notes ...`), never in the main repository.

When a feature or decision is added, write its paragraph in the matching docs/ file (or the state's NOTES.md), not
here; add a line here only for a new standing rule. Keep this file under about 25 KB.

## albanybilltracker.org (the old New York site)

- Since 2026-11-22 it only forwards visitors to statebilltracker.org/ny/, carrying their saved watchlist, stances, log
  and county to /welcome/ny/ (lists_pages/welcome-ny.html), which must keep working. Its repo
  (/Users/jk/Dropbox/Claude/AlbanyBillTracker) and its Cloudflare leftovers (the `albany-lists` and `albany-cron`
  Workers, the KV namespace `LISTS`) are left alone until the owner removes them (notes/todo.md). Both domains are at
  Porkbun: check which one a registrar page is for before changing it.

## Standing decisions

- **Official sources (2026-10-29):** every state is built from its own legislature's official files and done
  thoroughly, not from Open States. Exceptions, each the owner's: the LegiScan states (Tennessee, Oklahoma, Rhode
  Island; Vermont left on 2026-12-18 for its Legislature's API, journals and pages, LegiScan's copy kept as the fallback); Maine (official again since 2026-12-30:
  the Legislature's own data services, in its own job; Open States' copy and LegiScan's of 2023-26 kept as fallbacks,
  `SOURCE` in its profile.py); Arizona (official for every year
  since 2026-12-18: apps.azleg.gov by the webmaster's permission, its web service as the fallback; Open States' copies
  only until those are whole, then as the last fallback); Hawaii (the Legislature's pages on data.capitol.hawaii.gov with
  its IT's permission, every year since 2026-12-18; Open States' copy of a year until that year's is whole); Iowa (official pages, else Open
  States); DC (the Council's LIMS API since 2026-11-30, LegiScan's last copy as the fallback); Alabama (official again since 2026-12-21:
  alaleg.gov's open REST API, with roll calls' members from Open States, which the API lacks; Open States' whole copy
  only for a year the API never gave). Each is in the state's
  NOTES.md.
- **Blocked sites:** obey robots.txt and bot blocks; when one blocks data the site needs, drop it and ask the owner,
  never work around it, and keep data already gathered. Owner-approved exceptions: Wikidata and Commons (2026-11-22:
  one request a second, maxlag, a User-Agent naming statebilltracker.org, no email; governors' and missing legislators'
  photos), NCSL's party tables (2026-11-29, read once; not leave for other sites: ask each time) and DC's committee reports
  the LIMS API links under lims.dccouncil.gov/downloads/ (2026-12-02; states/dc/NOTES.md) and Nevada's member pages'
  Cloudflare-obfuscated emails (2026-12-07, decoded, nothing else; states/nv/NOTES.md) and Milwaukee's district pages' (2026-12-25;
  states/mke/contacts.py) and North Carolina's biography pages' (2026-12-30; states/nc/fetch.py's `own_email()`).
- **LegiScan datasets** are downloaded only by GitHub Actions, never from the owner's computer, and only through
  legiscan.py's `may_take()` (records in states/legiscan_taken/; three suspensions for re-downloads: states/LEGISCAN.md). Don't bulk-download from
  nyassembly.gov on the owner's computer either (`fetch_assembly_votes.py`, `fetch_agendas.py`).
- **Generalize only what a state shows really varies.** Missing profile settings fall back to New York's rules and
  wording, silently: grep built pages for "Assembly", "Albany", "Hochul".
- **The site is nonpartisan;** wording is plain and short, like a person, not a program ("inflation", "actual dollars",
  no invented terms); explain jargon with `TIP("…")`/`TIPI("…")`, not paragraphs. Never rewrite the owner's own
  About/personal prose without asking.
- **Tabs (2026-11-19; Issues and Rules 2026-12-31):** a state's page has Bills, Issues, Rules (where the site reads its
  rules), Watchlist, Statistics and How laws are made (no Weigh in tab); Issues and Rules are links to its own pages.
  Watchlist and /your-bills/ are one watchlist (same rows, groups, order). Bills open in place in every list.
- Still by hand: a new governor (`GOVERNORS`) every four years, next January 2030; January checks for new sessions
  (the january-2027-checks memory; docs/tracker-map.md's January list for New York).

## States

Built 2026-10-27 to 2026-11-22: all 50 states, DC and Congress (one paragraph each in states/<st>/NOTES.md; the build
order and dates are in git history). New Jersey was the pilot. Congress (/us/) is on the front page's list, not its map.

**Adding a state (learned from NJ and VA):** missing settings fall back to New York's rules and wording, silently.
Copy states/nj or states/va and decide each of these: in profile.py, `YEARS`, `LOWER`/`LOWER_NAME`/`TITLES`,
`LEADERS`, `GOVERNORS`, `TOPICS`, `TOWNS_PATH`; in profile.js, `code`, `houses`, `titles`, `memberWords`,
`greetings`, `years`, `sessionLabel`, `govReach`, `billUrl`/`textLinks`, `sessionEnds`, `govDeadline`, `dueLabel`,
`passedBothBy`/`passedBothNote`/`passedBothGroup`/`passedBothNext`, `floorVotesEnd`, `diesAfterFloor`,
`outOfTimeLine`, `sessionNotice`, `waitingHead`, `govYearsNote`, `partySource`, `openUntil`, `heldLabel`/`heldTip`/
`heldNote`, `routine`, `oneNumber`, `continuedTo`, `requestsBills` (New York only), `townWord`/`findReps`,
`stageText`/`stageTips`/`pastStageTips`/`outOfTime`, `commPairs`/`commNotes`/`moneyCommittees`/`secondCommittee`,
`calendar`/`calendarDays`, `tracks`/`unsigned`/`override` (How's picture, `renderHowPic()`: "twins" or "relay"; what a
bill the governor doesn't sign does, as `law` and `dies` lines with a tip; Nebraska's `trackVote`); and write how.html
and weighin.html. Add an entry in `.github/states.json` and a restore step in .github/actions/restore-data/action.yml (check_site.py fails if one
is missing). A place with a three-letter code (a city) also goes in both Cloudflare "Stored bill pages" rules,
tools/uptime.py's browser checks (docs/hosting.md) and issues_site.py's `CITY_STATE`. Then run the review: record every tab, Statistics section, How section, bill panels at each stage and a
watchlist, and grep the text for other states' names and rules. Statistics' pictures must say something: if Partners
or Topics is scattered dots, use the small-body tables or a new rule, not a label fix (docs/features.md, 2026-12-24).

**Years kept (2026-11-16): every state keeps the same window,** `states/window.py`: this year and the four before, never
before 2023 (`first_year()` = max(2023, year - 4)). A two-year session counts while any of its years is in the window.
Each fetch.py takes its years from it (`W.years()`, `W.first_session()`); legiscan.py keeps sessions ending in it.
States that already had older sessions keep them (CA, IL, TX, WA, OH from 2021; CT, OR from 2022; NJ from 2018). Only
this year and last (`W.recent()`) can hold a state off the site; `W.settle()` marks an older year's missing parts
data/<st>/incomplete_<session>, and that session alone is left out (`W.shown()`). A failed refresh keeps the last copy;
only data never downloaded marks a state incomplete, and a new session with no bills yet doesn't (`opening()`,
`not_yet()`, `empty_new()`). Exceptions are in the states' NOTES.md (Virginia's 2023, Arizona's 2023, Florida's 2023).

**Shared conventions (2026-11-01), so states can be compared.** `test/data_check.py` fails when a state doesn't follow
them:
- The same 14 topics with the same names (`TOPICS` in data_check.py): ag, biz, const, edu, env, gov, health, housing,
  human, labor, local, safety, tax, transp. A state maps its own committees, subjects or keywords onto them.
- "What it does" names its source as a sentence: "From the Legislative Reference Bureau's synopsis."
- Special sessions are included (2026-12-10, the owner), shown with their year, labeled, and left out of the statistics
  (record field `xs`; docs/features.md, "Special sessions"). Mississippi first; the other states are in notes/todo.md.
- Bills only (each chamber's bill type), plus constitutional amendments tagged "const"; other resolutions left out.
- What skews comparisons is marked on the record: narrow bills (`narrow`: "place", "person", "org", "naming"),
  placeholder bills (`shell`), and the session length (`YEARS`, `session_kind()`). Two-year legislatures holding a
  different session each year set `STAT_CYCLE = True` (Statistics, Timing and /compare/ count each odd-even pair as one
  cycle).
- Laws are stage 5 whatever the route (signed, without signature, over a veto, local bills ratified in NC); amendments
  stop at stage 3. Say "Signed" only where the record shows a signature (`signedLaw()`).
- Saved settings are per state: every localStorage name is prefixed with `STORE` ("abt:nj:"); site-wide names stay
  plain (list in docs/features.md). Every watchlist scan (`/^abt:([a-z]{2}):watch$/`) needs the state in the name.

## Data: checks and traps

- Run `python3 test/data_check.py` after any change to a state's data code, on **every** state, and read its LOOK lines.
  When a new trap turns up, add it to docs/data-traps.md **and** a check for it in data_check.py, and run it against
  every state, not just the one where it turned up. Run `test/wording_check.js` (via data_check) for wording rules.
- Decide stages from the history, not from status flags or law numbers; count bills by stage against the legislature's
  own totals; when a legislature's page is silent on an outcome, look for a second official source before saying
  "no outcome recorded".
- When editing code with a script, check the file's size afterwards (a bad edit once emptied convert.py).

## Hosting (detail in docs/hosting.md)

- Cloudflare Pages project `statebilltracker`; statebilltracker.org and www are its custom domains; .com forwards with
  a Porkbun 302. `./build_site.sh [DIR]` builds the whole site (`ONLY="wy sd"` for a few states).
- `.github/workflows/download.yml` downloads every 2 hours in a quick and a slow lane, each state in its own job and
  cache (`.github/states.json`); `publish.yml` builds the changed states and deploys after each download run (mind
  Cloudflare's 500 deploys a month and 20,000 files a deployment). Test one state's download with
  `gh workflow run download.yml -f states=wi`; republish with `gh workflow run publish.yml` (`-f checks=true` for the
  checks). After every publish, read the "Check the published site" result and fix FAILs.
- Deploy by hand only from an empty folder, never from lists_worker/ or cron_worker/:
  `npx -y wrangler@4.152.0 pages deploy <repo>/_site --project-name=statebilltracker --branch=main --commit-dirty=true`.
- Workers `state-lists` and `state-ga-relay` upload by themselves from main (`workers.yml`). `lists_admin.py` talks to
  state-lists (token in ~/.state_lists_admin).

## Rules and traps in the code

- **One big script, one shared namespace.** A second `function foo` silently replaces the first; a duplicate `const`
  breaks the page. Grep before adding a top-level name; `test/check.sh` catches duplicate functions.
- **Explanations are dotted words (TERM), never ⓘ icons (the owner, 2026-11-28).** `TERM(html, text)` on the most
  natural words of the same sentence, never inside a link, button, form field or another term; `test/no_info_icons.py`
  (in check.sh) fails on an icon outside its short list of exceptions.
- **The main script is the same in every state** (/assets/app.<hash>.js): per-state words go in the page (the profile,
  `#page-names`), never in the script.
- **Only the frame shows until the list is drawn** (`html:not(.ready)`): anything added above the tabs after load makes
  them jump.
- **Public-only features check `ROOT`** (empty on Claude copies).
- **Every event handler is in `wire()`**; buttons inside a clickable card head must be real `<button>`s.
- **Layout:** works at phone width (375px iframe) with no sideways scroll; check `document.documentElement.scrollWidth`
  with a bill open, and light and dark mode (dark is defined twice: the media query and `:root[data-theme="dark"]`).
- **Data placement:** a field the first view reads goes in the list part; one an opened bill reads goes in the shards
  (docs/tracker-map.md).
- **Requests to outside sites** identify themselves as statebilltracker.org only, never the owner's name, email or GitHub
  account (the owner, 2026-12-10).
- **Secrets:** never print or commit them. Keys in ~/.<name> (e.g. ~/.nysenate_api_key, ~/.state_lists_admin,
  ~/.goatcounter_token) and GitHub secrets.

## Making a change

1. Edit `tracker.html`, the shared `lists_pages/` files, or `build_data.py` / a state's converter.
2. Run `test/check.sh` (parses, no duplicate functions, builds, clicks every control). For a change that shouldn't
   change what visitors see, `test/same.sh [commit] [sessions]`. Run `test/site_check.js` locally before pushing UI.
3. To look at a page: headless Chrome screenshots (`--headless=new --window-size=1100,1400 --virtual-time-budget=9000`);
   for phone width load it in a 375px `<iframe>`. Public-site features: build with
   `SITE_URL=http://localhost:8765/ python3 build_data.py --github /tmp/gh` and serve with `python3 -m http.server 8765`.
4. Commit with the email `84396466+judithhubbard@users.noreply.github.com`, ending with the Co-Authored-By line. The
   workflows push data commits: if a push is rejected, `git pull --rebase` first.
