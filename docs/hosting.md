# Hosting, launch, workflows and Workers

Moved from CLAUDE.md (2026-12-02), word for word. 

- **Hosting (set up 2026-10-29):** statebilltracker.org will be served by Cloudflare Pages (project
  `statebilltracker`), not GitHub Pages. `./build_site.sh [DIR]` builds the whole site: `home.html` (the
  list of states) at the top, the icons, and each state's public site in its folder (`--github DIR/<state>`).
  Until launch it writes `robots.txt` and `_headers` telling search engines not to list anything (`LAUNCHED=1`
  turns that off). Two workflows (split 2026-11-07, so nothing waits on anything else):
  `.github/workflows/download.yml` downloads every 2 hours in two lanes (2026-11-14): a quick lane (states whose last three downloads each took 30 minutes or less; about half an hour a run, then publish.yml publishes) and a slow lane (first copies and crawl delays; it doesn't publish, its data goes out with the next quick publish), the lane decided at each run's start from the run history, so a state moves to the quick lane by itself; (each full run starts the next, two hours after it began, since GitHub's scheduler skips runs; the schedule is only a backup), each state in its own job and cache (a state's runs never
  overlap; states never wait for each other; a copy is saved only when something changed); its states, commands and time
  limits are in `.github/states.json`. Test one state without touching the site: `gh workflow run download.yml -f
  states=wi`. `.github/workflows/publish.yml` builds from every state's latest saved copy and deploys after each download run (a `workflow_run` trigger, not a schedule)
  (about 360 deploys a month; Cloudflare's free plan allows 500) and by hand (`gh workflow run publish.yml`, for a design change); it rebuilds only the states whose data, code or
  settings changed (`state_hash.py`, which includes the date, so each state is rebuilt at least daily; a change to page code
  alone reuses what build_data.py worked out from the data, kept in `built/cache/`: ARCHITECTURE.md) and copies the rest
  from the last build (the `built/` folder, kept in its cache; `ONLY="wy sd" ./build_site.sh` builds a few states locally); the data checks run in its 10:50 UTC run or with `-f checks=true`, as a job of their own (`checks`, since 2026-12-17) that starts after the upload and restores the same data and `built/`: publishes no longer wait the hour they take (the Senate's override of H.R. 185 waited behind them). A new state needs an
  entry in states.json and a restore step in .github/actions/restore-data/action.yml (check_site.py fails if one is missing); it needs the
  secrets CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID. The domain stays parked at Porkbun until launch.
  **Moving a state between jobs changes cache keys (Maine, 2026-12-17):** a cache restores only with the exact paths it
  was saved with, so Maine's leaving the LegiScan job made two new keys: `legiscan-data-v2` (data/legiscan, tn, ok, ri,
  vt, dc) and `me-data-v1` (data/me). Each one's first run starts from the old `legiscan-data-v1` copy (download.yml's
  "Start the LegiScan states and Maine from the copy before Maine left"), and restore-data looks the two new keys up
  first (`lookup-only`) and unpacks the old copy only while one is missing, before the new ones, so an older copy is
  never unpacked over a newer one; cache-check.yml falls back the same way. Those steps can go once both new keys exist.
  **Vermont (2026-12-18)** left the same way: `legiscan-data-v3` (data/legiscan, tn, ok, ri, dc) and `vt-data-v1`
  (data/vt), each one's first run starting from `legiscan-data-v2` (else v1: download.yml's "Start the LegiScan states and
  Vermont from the copy before Vermont left"); restore-data unpacks the older copies first and then v3 and Vermont's over
  them (newest last), and keeps data/vt/incomplete only as Vermont's own copy has it.
  Until then the site is at https://statebilltracker.pages.dev/ (first put up 2026-10-29, built with
  `SITE_BASE=https://statebilltracker.pages.dev/` (each state's SITE_URL is SITE_BASE/<state>/); unlisted, and marked noindex). It's a classic Pages project
  (created with `--force`, which isn't needed again). Deploy by hand from an empty folder, never from
  lists_worker/ or cron_worker/ (wrangler picks up that folder's wrangler.toml):
  `npx -y wrangler@4.152.0 pages deploy <repo>/_site --project-name=statebilltracker --branch=main --commit-dirty=true`.
- **Launched 2026-11-21.** statebilltracker.org is a Cloudflare zone in the owner's account (nameservers aurora and randall
  .ns.cloudflare.com, set at Porkbun; registration stays at Porkbun) with the Pages project's custom domains
  statebilltracker.org and www.statebilltracker.org; statebilltracker.pages.dev serves the same files. **www forwards to the root (2026-12-23, the owner):** a Cloudflare Redirect Rule (the "Redirect from WWW to root" template, 301, query string kept): Search Console had found the www copies and left them "Crawled - currently not indexed" as duplicates. (The dashboard warned the www record might not be proxied; it is, as a Pages custom domain: the warning was wrong.) statebilltracker.com
  forwards with a Porkbun 302 (path kept). publish.yml builds with SITE_BASE=https://statebilltracker.org/ and LAUNCHED=1
  (search engines allowed, GoatCounter on). **New York moved here 2026-11-22:** albanybilltracker.org (the
  AlbanyBillTracker repo's main, merged from move-to-statebilltracker) now serves only forwarding pages that carry each
  visitor's saved settings to statebilltracker.org/ny/ (checked: /, /kelles/, /2023.html, /watchlist/, /#S1234 all
  land with the watchlist); Albany's 4 (revoked, test) invite codes were copied to state-lists; /ny/ is open to search
  engines; New York downloads everything itself (states/ny/fetch.py). The albany-cron timer still calls the Albany
  workflow, which ignores it; switch it off in the Cloudflare dashboard (Workers > albany-cron > Triggers) when convenient. Shared lists stay on
  state-lists.lists-worker.workers.dev (its CORS already allows statebilltracker.org); a route on the zone is optional.
  albanybilltracker.org is also at Porkbun: on launch day its nameservers were changed by mistake and put back within
  minutes; check which domain a registrar page is for before changing it. Checklist items done: 2, 3, 4, 6 (site check);
  still to do: 1 (run more often in January), 8 (uptime alerts); 7 done 2026-11-22 (the owner changed Stripe's website field).
- **Cloudflare's AI bot settings (2026-12-09):** AI Crawl Control's category "Training: Block" also blocked Googlebot
  and BingBot (Cloudflare counts them as training crawlers too; the event shows Managed rules > "Cloudflare Bot Management
  rules for all plans" > "Block AI training crawlers"), so Google couldn't index the site. Keep Training at "Disallow"
  and block AI-training crawlers one by one in AI Crawl Control > Security (Meta-ExternalAgent, FacebookBot, GPTBot,
  ClaudeBot, CCBot, Bytespider, TikTok Spider, Amazonbot, Google-CloudVertexBot, PetalBot and a few others); never block
  Googlebot, BingBot or Applebot. When Search Console reports 403s, check Security > Analytics > Events filtered by
  user agent "Googlebot" first.
- **Launch checklist for statebilltracker.org** (do these together when the owner says to launch):
  1. `.github/workflows/publish.yml` and `download.yml`: run more often while legislatures meet (e.g. hourly on weekdays),
     minding Cloudflare Pages' monthly deployment limit (500 on the free plan; skip deploys when nothing changed, or pay).
     **Prepared 2026-11-29, switched on 2026-12-01 (it starts 2027-01-04):** `.github/schedule.json` (read from main by tools/schedule.py at each run):
     `busy.on: true` runs the quick lane every hour 7:00-23:00 Eastern (until 23:00 since 2026-12-01, so western states' afternoons, Hawaii's too, get hourly runs) on weekdays, 2027-01-04 to 2027-06-30 (19 runs a
     weekday, 12 a weekend day; `tools/schedule.py month`, checked 2026-12-02: quick-lane runs, each followed by a
     publish, 532 in January 2027, 496 in February, 555 in March, 536 in June, against 372 in December; the slow lane
     stays at 2 hours and doesn't publish). That is past 500 a month, which is fine: November 2026 had 527 publish runs
     and every upload went through, so Pages' 500 counts Cloudflare-run builds, not direct uploads (2026-12-01). If an
     upload is ever refused, set `deploys_per_month` (e.g. 480). Full-year legislatures (CA, MA, MI, NC, NJ, NY, OH,
     PA, WI, Congress) keep meeting after June 30, when the hourly window ends: widen `until` then if visits warrant. `deploys_per_month`
     (null: no limit) makes publish.yml hold back uploads after a download that run ahead of an even monthly pace (hand
     runs always upload; held-back pages go out with the next upload, `deploy_log/pending`). publish.yml counts every
     upload in its deploy log (the run summary shows the month's count). The backup cron no longer downloads; it only
     restarts a stopped chain. LegiScan's master lists are read at most every 110 minutes (13 a day), so hourly runs
     don't change its budget.
     **Cloudflare's 500 a month (settled 2026-12-01, moved here from notes/todo.md):** the site uploads about 23 times a
     day (~700 a month; Direct Upload from GitHub). The dashboard shows "Workers build mins 0 / 3k" and no deploy counter.
     November had 527 publish runs, past 500, and every upload went through, so the limit doesn't cover direct uploads.
     If an upload is ever refused: Pro (5,000), or set deploys_per_month in .github/schedule.json. The January schedule
     (busy.on: true, switched on 2026-12-01) changes nothing until 2027-01-04 (tools/schedule.py month: December 372 runs
     a lane, January's quick lane 512).
     **Bill pages' CPU time (2026-11-29, moved here from notes/todo.md):** the free Workers plan allows 10 ms a request;
     the dashboard showed 17,240 ms for 3,500 requests (~5 ms average). The owner stays on the free plan; the $5 Workers
     Paid plan (10 million requests a month, no 10 ms limit) when cf_usage.py first warns. Measured 2026-11-29 (live files
     of NY, CA, TX, US, NJ, 1,200 bills, current and a past session; arm64 workerd from wrangler pages dev, the handler
     timed on files held in memory, so no I/O counted; and under node with html-rewriter-wasm): a warm cache miss is
     1.2-2.4 ms median, 4 ms at the 99th percentile (past sessions most: their status pieces are ~250 KB raw, 0.6 ms to
     parse; status.json, the .p piece and the JSON-LD under 0.3 ms; the rewrite of the ~45 KB page about 0.6 ms). A new
     isolate's first request was 14-21 ms for any bill with co-sponsors: `toLocaleString("en-US")` loaded the locale data
     (about 10 ms). Replaced by `commas()` (the same text; 1,200 pages compared identical): first requests now 2-6 ms, a
     few 8-10 (past sessions, likely GC). A cache hit is well under 1 ms. Safe on the free plan; if the dashboard's
     average stays near 5 ms, look at how often isolates start cold (most crawler requests), not the code.
  2. Build with the real address: drop `SITE_URL` from the workflow (states use `PUBLIC_URL`), and set
     `LAUNCHED=1` so `build_site.sh` stops telling search engines to stay away.
  3. Point statebilltracker.org (and .com, forwarding with 302) at the Pages project: add it as a custom domain
     in Cloudflare Pages and change the DNS at Porkbun.
  4. Analytics: GoatCounter's code is `statebilltracker` (site_meta.GOATCOUNTER, one for the whole site; counted only
     with LAUNCHED=1). The front page and issue pages count anonymous events too ("home/...", "issue/...": topics, Map or
     Chart, party filter, search found / found nothing / opened, stars, Your bills, links into states; typed words only for a search that found
     nothing, since 2026-12-16 with the owner's yes: "home/search/nothing/<words>", after searchSaid() drops anything
     that could be about the person: emails, phone numbers, street addresses, long numbers, more than six words).
     Cloudflare Web Analytics: turned on 2026-11-23 in the Pages project's Metrics tab (Cloudflare adds its beacon to
     each page at deploy; real visitors' load times, Core Web Vitals). GoatCounter's API (read statistics only, this site
     only) is in ~/.goatcounter_token (GOATCOUNTER_TOKEN on GitHub): /api/v0/stats/hits, sizes, browsers, toprefs.
     `tools/goatcounter.py` reads it (2026-12-03): every path's count over the last N days (`hits()`: start/end,
     "Authorization: Bearer", 100 paths a page, the next page asked for with exclude_paths= the ids seen until "more" is
     false; no path filter exists, an unknown parameter is a 400) and stars per bill (`stars()`, `most_starred()`: the
     starred/<st>/<num> and unstarred/<st>/<num> events). `count` is visitors (a visitor's repeats in a session count
     once). `python3 tools/goatcounter.py [--days 30] [--min 5]` prints stars by state.
     Contributions (the owner's settings, 2026-11-18: $25 preset, $5 minimum, $1,000 maximum, Klarna off; she reports
     contributions in her regular county ethics disclosures; a monthly-giving link is for spring 2027 at the earliest).
     The site's email is statebilltracker@gmail.com (the owner's, set up 2026-11-18: About page, requests to legislatures).
     Contributions: site_meta.SUPPORT (a Stripe Payment Link; the About page, the footers, and the state pages' "Glad this
     helped" note, `supportNote()` in tracker.html: after an email is copied or an action logged, once per 90 days per
     browser; events support/shown, give, share, close).
  5. Shared lists: the `state-lists` Worker is deployed with its own KV (2026-11-18); check each state's `listsApi`
     points at it (not albany-lists).
     Done 2026-12-01: statebilltracker.org/manage and /admin/* are routed to the Worker (since 2026-12-22 /admin/ is the owner's home, the shared lists with a link to Readership, and /manage forwards to it) (lists_worker/wrangler.toml; not
     /lists/*, where the site's own /lists/edit/ is); every `listsApi` still uses the workers.dev address, which stays.
  6. Check every state's pages once more (test/crawl.js) and republish the private NJ Claude copy.
  8. Uptime alerts (the owner sets them up with Claude's help, not before launch): UptimeRobot (free) with
     statebilltracker@gmail.com, monitoring https://statebilltracker.org/ and the lists Worker's /health address.
  7. Contributions: in the State Bill Tracker Stripe account (a separate account, not the Substack one), Settings →
     Business details: change the website from https://statebilltracker.pages.dev/ to https://statebilltracker.org/.
- Fixes made in ny-bill-tracker still get carried over here by hand (compare against `git log` there since
  b312227; 5fe4339 is already in).


## What's switched off in this copy (so it can't touch the live NY site)

- **The workflow** (`.github/workflows/update.yml`) runs only when started by hand: no schedule, no
  push trigger. It has no GitHub Pages site.
- **The Workers are renamed:** `state-lists` and `state-cron` (with no timer, aimed at this repo). **Uploaded automatically since 2026-11-30:**
  `.github/workflows/workers.yml` uploads `state-lists` and `state-ga-relay` when their folders change on main (or by hand:
  `gh workflow run workers.yml -f worker=lists`); the GitHub token has Workers Scripts: Edit. Until then they were
  uploaded by hand, and state-lists ran its 2026-11-18 version, so the shared lists' feeds (2026-11-25) answered 404.
  `state-cron` (cron_worker/, uploaded by hand) is, since 2026-12-19 (the owner), the hourly timer: at :07 it starts
  usage-watch.yml (which starts the readership page when none ran in 30 minutes), because GitHub's own schedules run
  hours late. Its secret GITHUB_TOKEN is a fine-grained token for this repository with only Actions: read and write,
  no expiry (the owner's choice; kept only in Cloudflare; revoke it on GitHub's token page if it ever leaks; a new one:
  `npx -y wrangler@4.152.0 secret put GITHUB_TOKEN` in cron_worker/).
  From 2026-12-19 (the owner) it also starts, at even UTC hours, the states named in its HOURLY windows, so they're read
  every hour then: New York Dec 19-23 and Dec 28-Jan 2 (the governor's year-end decisions), Congress and Michigan Dec
  19-Jan 16 (Congress's last weeks and the 120th's first bills; Michigan's year-end session and the governor's 14
  days). Each window ends by itself; add one for another busy week. Only states whose download asks for what changed:
  not Ohio (about 1,500 requests every run, no change feed), Massachusetts (every bill active in 60 days, every run) or
  the District (inside the LegiScan job). Never deploy them
  under the names `albany-lists` or `albany-cron`. A third, `state-ga-relay` (ga_relay_worker/, 2026-11-22; no KV, secret
  `RELAY_KEY`), fetches only public www.legis.ga.gov/api/document/ files for Georgia's download, because GitHub's runners
  can't reach that server (Cloudflare can; states/ga/NOTES.md). `state-lists` (https://state-lists.lists-worker.workers.dev, deployed
  2026-11-18) has its own KV namespace, STATE_LISTS (id in lists_worker/wrangler.toml); the account's other namespace,
  LISTS, is the live NY site's: never bind or write to it. Shared watchlists (2026-11-18): anyone can share a list (random
  address, up to 10 new lists a day per IP, title only); a group with an invite code also gets a named address, an
  introduction and notes, and view counts (KV's free tier allows 1,000 writes a day, so other lists aren't counted);
  a view is a person's read of `GET /lists/<slug>` or `/by/<group>/<short>` (`countsAsView()`, 2026-12-09): not the
  list's editors (a valid `X-Edit-Key`), the owner (the admin token in `Authorization`), our scripts (User-Agent
  `statebilltracker-admin`, which lists_admin.py and tools/engagement.py send; any User-Agent naming statebilltracker),
  link previews (`X-Link-Preview`), nor programs and bots (no User-Agent, a bot's, headless Chrome's or a library's such
  as curl or Python, or no Accept-Language, which every browser sends); the feed isn't counted either. The answer is the
  same for all (test/lists_views_check.mjs);
  saves at least 10 seconds apart. **`lists_admin.py`** now talks to `state-lists` (token in ~/.state_lists_admin, also
  the Worker secret ADMIN_TOKEN): `lists`, `list-hide`/`list-show SLUG`, `list-delete SLUG`, codes as before. Every
  state's `listsApi`, New York's included, points at state-lists. `lists-short SLUG SHORT` and `by-backfill [--dry]`
  (2026-12-08) set a group list's short address and put lists made before it on their group's page (docs/features.md).
  **Suggestions to a list's author (2026-12-09, docs/features.md):** `POST /lists/<slug>/suggest` (anyone: `message`,
  `state` required; `bill`, `name`, `email`; the hidden `website` field; 5 a day per list from one hashed address, 40 a day
  per list) stores into `suggest:<slug>` (newest 200); `GET /lists/<slug>/suggestions`, `PUT /lists/<slug>/suggestions
  {"read": [ids]}` or `{"all": true}` and `DELETE /lists/<slug>/suggestions/<id>` need the list's `X-Edit-Key`.
  Additions only: older pages and every earlier request work as before.
- **The Pages Function's routes** (tools/bill_worker.py writes `_routes.json`; everything else is plain files and costs no
  Function request): `/*/bill/*` (bill pages), `/issues/*.xml` but not `/issues/*/feed.xml` (an issue's feed for one
  state), `/list/*` (a shared list's page with its preview; a group list with a short name is forwarded, 302, to its
  /by/ address) and `/by/*` (2026-12-08: /by/<group>, a group's lists, and /by/<group>/<short>, a group's list). The
  Function reads the lists from the lists Worker's workers.dev address (`LISTS`), not from a route on the site: the
  Worker's own routes on statebilltracker.org stay /manage and /admin/* only.
  **Legislators' pages from the Function (2026-12-09, for the 20,000 files a deployment):** the publish of 2026-12-09
  had 18,248 files, about 8,240 of them legislators' pages, and January's new bills and members would have reached
  build_site.sh's 19,500 stop around February or March 2027. Each state's /<st>/<slug>/ pages (members, "Which Smith?",
  moved addresses, former members) are now one file, <st>/data/people.json (person_pages.py; ARCHITECTURE.md), and the
  Function's `personPage()` puts each page together at its address: the same bytes as the file was (checked on NH, WY
  and ND, 666 pages fetched from `wrangler pages dev` and compared with the old build's files: all identical; the
  sitemap identical too). About 10,100 files now, and members no longer add files. So _routes.json now sends each
  state's folder, `/<st>/*` (52 rules, which take in `/*/bill/*`), less `/*/data/*`, `/*/20*.html` (session pages),
  `/*.ico`, `/*.png`, `/*/watchlist/*`, `/*/governor/*`, `/us/president/*`, `/dc/mayor/*` and (2026-12-31) a place's
  rules, `/*/rules/*`: 55 includes and 10 excludes of Pages' 100. A rule ending in "/" or "/*" also takes the address without it and "*" spans slashes
  (wrangler's `isRoutingRuleMatch()`), so a rule can't pick out one-segment addresses: the state's own page (/ny/) and
  a session's (/ny/2023) reach the Function and are passed on to the files (about 0.1 ms; each counts as a Function
  request in the 100,000 a day, so watch cf_usage.py's count in January). Kept as Pages did: /ny/kelles and
  /ny/kelles/index (308 to /ny/kelles/), /ny/kelles// (the page), an unknown name (the 404 page, status 404), headers
  (text/html, `public, max-age=0, must-revalidate`, an ETag from people.json's and the slug's, 304s). (Pages adds
  its load-time counter only to files, so the Function adds it to these: `withBeacon()`.) One difference:
  /ny/kelles/index.html was a 308 to /ny/kelles/ and is now a 404 (it isn't routed; nothing links to it). If the
  Function is ever down or over the day's limit, members' pages fail with it, as bill pages do.
  **CPU (measured 2026-12-09, arm64 Chrome's V8, the handler on files in memory, every page five times):** New
  Hampshire's people.json (100 KB, 427 pages, the most members of any state): a request that parses the file 0.5 ms
  median, 2.8 ms at the 99th percentile; with the parsed file kept (the isolate keeps it while its ETag is the same)
  0.3 ms median, 0.5 ms at the 99th. JSON.parse alone 0.16 ms; putting a page together 0.1 µs. Congress's file
  (the largest: 141 KB, 568 pages, as many as the live sitemap lists): 0.7 ms median, 4.0 ms at the 99th percentile when
  parsed, 0.4 / 0.6 ms kept (JSON.parse 0.26 ms). The single slowest request (the first of a run) took 20-28 ms in
  this harness, likely compiling on first use; not measured in workerd (the bill pages' first requests were 2-6 ms there):
  check the dashboard's CPU after the first publish. Well inside the free plan's
  10 ms; no need to shard the file.
- **Crawlers and the daily limit (2026-12-11):** Cloudflare warned at 75,000 of the 100,000 Function runs a day (30,000 to
  36,000 the two days before). A 78-second sample of the live Function (`wrangler pages deployment tail <id>`): 103
  requests, 77 from Claude-SearchBot and 19 from DataForSeoBot, nearly all bill pages. robots.txt now asks the first
  to slow down (Crawl-delay; build_site.sh) and tells DataForSeoBot (links for marketers) to stay out, the owner's choice. It kept coming (19 requests a minute four hours
  later), so the owner added a Cloudflare custom rule the same evening (Security rules: "Block DataForSEO", User Agent
  contains DataForSeoBot, Block): blocked there, it never reaches the Function or counts. Cloudflare's preview: 189,000
  of its requests in four days, 38% of the site's traffic over 30 days. If they don't: a rate-limiting rule in Cloudflare, or Workers Paid (taken 2026-12-26).
- **Scrapers posing as browsers (2026-12-14):** 75% warning again at 16:09 UTC. An 80-second tail: 134 requests, about 60%
  Chrome-on-Mac agents with no referrer from hosting and proxy networks, 14% KeenableBot (an AI search crawler), 22%
  Meta's link previews (kept), 5% Claude-SearchBot. The owner added two custom rules (Security rules): "Scraper networks",
  `(ip.src.asnum in {64249 212238 9009 62874 30058 55470 396356 27411 18779} and http.request.uri.path contains "/bill/")`,
  Managed Challenge (20 Point, EGIHosting, Subnet Digital, code200, LeaseWeb, web2objects); and KeenableBot added to the
  DataForSEO block rule (`... or (http.user_agent contains "KeenableBot")`). Next sample: 17 in 80 seconds. Not used:
  Bot Fight Mode (can't be skipped for the site's own checks from GitHub or for link-preview fetchers) and "Block AI
  bots" (AI search engines cite the site). New networks: tail the deployment (`wrangler pages deployment tail <id>
  --format json`, the request's `cf.asn`) and add them to the list; or Workers Paid ($5 a month; taken 2026-12-26).
- **"Old Chrome scraper" (2026-12-16, the owner, about 11:55 UTC):** a scraper sending one exact old browser name from
  many networks drove about 6,500 Function runs an hour. Custom rule (Security rules), Managed Challenge:
  `(http.user_agent contains "Chrome/145.0.0.0" and http.request.uri.path contains "/bill/") or (http.user_agent contains
  "Chrome/48.0.2564.116")` (the second part added 2026-12-16 about 19:30 UTC, the owner: a 2016 browser name, about 60
  bill pages an hour) `or (http.user_agent contains "X11; Linux x86_64" and http.user_agent contains "Chrome/159.0.0.0"
  and http.request.uri.path contains "/bill/")` (added about 20:45 UTC the same day, the owner: a scraper renting home
  connections, about two bill pages from each address on RCN, Deutsche Telekom, Free and BT, 365 an hour at 18:45 and 994
  at 20:30, each followed by an Early Hints probe; real Linux Chrome visitors send the same name and get the challenge on
  bill pages only). Runs fell to about 1,500
  an hour; the day ended near 58,000. Left at 17:00 UTC, all small: "nginx-ssl early hints" as the browser name (347
  bill pages an hour then, about 800 at 18:45 UTC: **Cloudflare's own Early Hints probe**, which Pages runs on every
  Pages domain and which can't be turned off on Pages (developers.cloudflare.com/pages/platform/early-hints); not a
  robot: never block it) and a scraper
  spread over home connections and VPNs (exactly 100 bill pages from each address: left alone, since challenging those
  networks would challenge real visitors). Logs ("observability events") stay off, for privacy (the owner).
- **Challenge rules removed (2026-12-17, the owner):** with the stored bill page on (next paragraph), the day ran near
  21,000 Function runs, so "Old Chrome scraper" and "Scraper networks" (both Managed Challenge, described above) were
  deleted: scrapers of bill pages now get the free stored copy, and a challenge answers 403 to search engines and can
  stop real visitors. "Block DataForSEO" (Block) stays.
- **The stored bill page (2026-12-16, the owner; the rewrite rule on for every state since about 23:00 UTC):** the free plan counts every run of the
  Function, and every bill address runs it, though only search engines and link previews need the page it builds. So
  tools/bill_worker.py writes a copy of each state's page to /<st>/data/billpage/ (a file: "/*/data/*" is outside
  _routes.json), whose first script shows the bill's words in the loading frame from the same files as the Function
  (bill_worker.js's shared part, run in the browser; the sessions inside the page, the bill's two pieces fetched at once)
  and opens the tracker on it. Measured 2026-12-16 on A11560 (a good phone connection): words at 0.46-0.53 s on a preview
  deployment against 0.46-0.78 s for the built page, the tracker ready at the same time; the pictures identical. `?static=1`
  on a bill address shows it through the Function (for trying it on a preview). The plan: a Cloudflare Transform Rule
  (Rewrite URL) sending /<st>/bill/* to /<st>/data/billpage/ unless the request is a verified bot (`cf.client.bot`) or a
  link previewer, first for Wyoming, then every state; then the Early Hints probes (about half the runs) and scrapers
  posing as browsers cost nothing. Switching the rule off restores today's behavior at once.
  **The rule as set (Rules > Transform Rules > URL Rewrite, "Stored bill pages"; Wyoming alone first, then all):** if
  `(http.request.uri.path contains "/bill/" and not http.user_agent contains "Googlebot" and not ... "statebilltracker")`,
  the names left out being Googlebot, Google-InspectionTool, bingbot, DuckDuckBot, YandexBot, OAI-SearchBot, ChatGPT-User,
  PerplexityBot, Claude, facebookexternalhit, Twitterbot, Slackbot, Discordbot, LinkedInBot, WhatsApp, TelegramBot,
  Applebot, redditbot, Bluesky, Mastodon, Iframely, Embedly, Pinterest and statebilltracker (the site's own checks keep
  testing the built pages); path rewritten (Dynamic) to `concat("/", substring(http.request.uri.path, 1, 3),
  "/data/billpage/")`, query kept. The free plan refuses `cf.client.bot` in Transform Rules, so search engines are known
  by name: a scraper calling itself Googlebot gets the built page. A new link previewer missing from the list shows the
  state's preview, not the bill's: add its name. Checked after: NY, US, TX, CA, WY bills as a browser (stored), as
  facebookexternalhit and Googlebot (built); a 2017 bill goes to the 2017 page (its tab title then the session's, not the
  bill's: to fix).
  **The cities (2026-12-24):** the rule's `substring(path, 1, 3)` takes two letters, so people opening a New York City
  bill's address got New York State's page and Chicago's and Seattle's got "Page not found" (search engines, let through,
  got the right pages; the site's own checks, named statebilltracker, never saw it). Now "Stored bill pages" ends `and not
  starts_with(http.request.uri.path, "/nyc/")` (and "/chi/", "/sea/"), and a second rule, "Stored bill pages (cities)",
  matches `starts_with(path, "/nyc/bill/")` (or chi, sea) with the same crawler list and rewrites to `concat("/",
  substring(http.request.uri.path, 1, 4), "/data/billpage/")`. **A new place with a three-letter code goes in both
  rules.** tools/uptime.py fetches a state's and each city's bill page as a browser every hour.

- **statebilltracker.pages.dev redirects (2026-12-27):** the Function sends any request on Pages' own address to the same
  path on statebilltracker.org (301), first thing in lists_pages/bill_worker.js's fetch(). ClaudeBot and GPTBot were reading
  bill pages there, where the zone's stored-copy rules and crawler rules don't apply: 513,000 Function runs in a day,
  invisible in the zone's analytics (found with `wrangler pages deployment tail <id>`). Only that host: preview deployments
  still answer, and static files (data, scripts) are still served there for the tools that read them.
- **Workers Paid (2026-12-26, the owner):** the account moved to Workers Paid ($5 a month): no daily limit; 10 million
  runs a month included across Workers and Pages Functions, then $0.30 a million (the billing month runs from the 27th: cf_usage.py's BILL_DAY); 30 million CPU ms, then $0.02 a million.
  The owner still wants usage watched: cf_usage.py now gives each run's summary the month so far and its projection (the runs so far plus the last
  24 hours' pace, since 2026-12-29: the month's own average kept the 27th's 586,520 pages.dev runs in it for weeks)
  (and the Workers' CPU time), and emails once a month when the month heads past 10 million, once each at 10, 15 and 20
  million (with the cost past the allowance), and once a day on a surge (today past 300,000, or heading past it at the last
  hour's rate, with the networks and browser names). The steps and limits below are the free plan's, kept for the record.
- **The usage watch (2026-12-14, the owner):** .github/workflows/usage-watch.yml runs tools/cf_usage.py every 30 minutes
  and fails (GitHub emails the owner) once a day at each of 25% (before noon UTC), 50%, 75% and 90% (since 2026-12-25) of the 100,000 runs. Each
  run's summary and each email name the last hour's top networks on bill pages, leaving out verified crawlers and
  requests already blocked or challenged, and give the "Scraper networks" rule with any network over 15% of the hour
  added (cf_usage.py's RULE: keep it in step with the rule in Cloudflare). The free plan's analytics give visitors'
  addresses, not networks: each address's network comes from iptoasn.com's public table (ip2asn-v4.tsv.gz, about 9 MB,
  downloaded weekly into the workflow's cache), looked up inside the run. Needs the repository variable
  CLOUDFLARE_ZONE_ID and "Zone: Analytics: Read" on the deploy token (both set 2026-12-14).
- **`artifact_urls.json` is empty.** Never publish to the NY Claude copies from here.

The notes below are ny-bill-tracker's, copied as they were. They describe the code as it stands.

- **Bing's search numbers (2026-12-15):** `python3 tools/bing_stats.py [--days 30]` reads Bing Webmaster Tools' API
  (times shown, clicks, searches, pages). The key is the owner's, in ~/.bing_webmaster_key (Bing Webmaster Tools, gear,
  API access); never printed or committed. The searches and pages lists lag the dashboard by a few days.
- **Readership page (2026-12-18, the owner):** `tools/readership.py [OUT.html]` builds one page of who reads the site and
  what they do, from 2:00 p.m. UTC on 2026-12-14 (when the visit counter began leaving crawlers out; earlier visits are
  one line at its foot): visits and new/returning visitors a day, how far people went (each step's events, and since
  2026-12-18 `reached/<step>`, once a page view, so how many visits got that far), the bills that moved people to act
  (`acted/<st>/<num>/<side|box|write|sent|did>`, tracker.html's `countAct()`, beside the old totals' names), states,
  bills, issue, legislator, list and other pages, searches and the words that found nothing, where visitors came from
  and the pages they landed on (each page's own referrers: the site-wide list counts events too), Google Search Console,
  the email alerts' counts, and the crawler counter on its own. `--save F`/`--load F` keep and reuse what it read, to
  work on the page without reading again. Since 2026-12-18 it also leads with different visitors: site_meta.counter_tag()
  sends unique/day, unique/week and unique/month once per browser in each (localStorage `abt:seen`), and shows stars
  and follows item by item (starred/<st>/<num>, followed-person/<st>/<slug>, list/followed/<slug>,
  issue/starred/issues/<issue>/) and where people said they live (lookup/..., county-in/<st>/<county>).
  **Where it lives (the owner chose a password over Cloudflare Access, 2026-12-18):** `.github/workflows/readership.yml`
  builds it every hour (from 2026-12-19, the owner: with "Today so far" under the tiles; the usage watch starts it when
  GitHub's hourly timer is late; about 100 GoatCounter requests a run, one a second) and PUTs it to the state-lists Worker (`/admin/readership`, LISTS_ADMIN_TOKEN), which keeps it
  in KV (`readership:page`, left out of the lists backup's export) and shows it at
  https://statebilltracker.org/admin/readership/ only after the password (the Worker's READERSHIP_PASSWORD secret; a
  30-day cookie holding the password's hash, ten wrong tries an hour from one address). Never on the Pages site.
  When GoatCounter can't be reached (2026-12-30: its server reset every connection, and each hourly run failed and
  emailed the owner), readership.py exits 75 and the run keeps the last page with a warning; it fails only once the page
  on the Worker is six hours old (the "GoatCounter down" step, from this workflow's runs).
  Going live:
  1. The owner sets the password: from lists_worker/, `npx -y wrangler@4.152.0 secret put READERSHIP_PASSWORD`.
  2. `gh secret set GOATCOUNTER_CRAWLERS_TOKEN < ~/.goatcounter_crawlers_token` (GOATCOUNTER_TOKEN and
     LISTS_ADMIN_TOKEN are already there), then `gh workflow run readership.yml`.
  3. Google Search Console (optional): console.cloud.google.com → a project → APIs & Services → enable "Google Search
     Console API" → Credentials → Create credentials → Service account (no roles) → its Keys tab → Add key → JSON
     (downloaded once). In Search Console, the statebilltracker.org property → Settings → Users and permissions → Add
     user → the service account's email (…@….iam.gserviceaccount.com), permission Restricted. Then
     `gh secret set GSC_SERVICE_ACCOUNT < the-key.json`, keep a copy at ~/.gsc_service_account.json (chmod 600) for
     local runs, and delete the download. GSC_SITE only if the property isn't sc-domain:statebilltracker.org or
     https://statebilltracker.org/.
  4. Email counts (optional): alerts_worker's `GET /emails/stats` (counts only; 404 until its STATS_KEY is set). From
     alerts_worker/: `npx -y wrangler@4.152.0 secret put STATS_KEY` (a random key), `npx -y wrangler@4.152.0 deploy`;
     the same key in ~/.alerts_stats_key and `gh secret set ALERTS_STATS_KEY`. That upload also starts keeping the
     emails sent a day for 400 days (they were kept two), confirming emails a day and unsubscribes a day. Without a
     key, a local run reads the same counts with wrangler (`d1 execute`).
  5. The email Worker's limits, said out loud (2026-12-22, the owner: "Can we make it not quiet?"): Resend's free plan
     (100 emails a day: `DAILY_CAP` 95 for alerts; more costs a paid plan), and Cloudflare's free plan's requests a
     round, so the morning reads about 90 followed lists (15 a round, 11:00-11:30 UTC) and 100 followed legislators (12
     a round, to 11:45). At the last round (13:55 UTC) `shortfall()` counts what's left (lists and legislators not
     read, states not taken in, people with news and no email) and, if any, sends the site's inbox one note that day
     ("Bill emails: some held over today", mail.js `shortMail()`), and keeps `short<day>:<what>` for the readership
     page's warning line. Reading more costs nothing (more rounds); test/alerts_check.mjs covers the note.
- **Place names as addresses (2026-12-22, the owner):** /chicago, /california, /new-york, /newyork, /congress,
  /washington-dc, /new-york-city forward to the place's page (/chi/, /ca/ ...): tools/place_aliases.py writes a small
  forwarding page for each name (68, noindex). Not _redirects rules: Pages applied only the first 100 lines of
  _redirects (the 136 rules stopped at /oklahoma), so keep that file short. Only the place's page: bill and legislator addresses keep the short
  code (the Function takes /*/bill/*). /washington is Washington State.
- **ExaSearchBot (2026-12-18):** with the challenge rules gone and bill pages stored, the day climbed back to 56,000-70,000
  Function runs. A 90-second tail: 136 of 152 runs were ExaSearchBot (Exa's AI search; Cloudflare verifies it as a search
  crawler, from Amazon's network) asking for session pages (/or/2025 61 times, /il/2023, /hi/2023 ...), which still pass
  through the Function (one-segment addresses can't be left out of _routes.json): about 5,000 runs an hour, likely every
  "/or/2025#HB2001" link read as /or/2025. robots.txt gives it Crawl-delay: 10. If it doesn't slow, add
  `or (http.user_agent contains "ExaSearchBot" and not http.request.uri.path contains "/bill/")` to "Block DataForSEO".
  The bill-page counts in usage-watch's summary (Alibaba's 1,960 an hour) are all requests, mostly answered by the free
  stored page: check a tail before blaming a network for runs.
- **The visit counter's person test (site_meta.py's counter_tag()):** a page counts in GoatCounter's people site once a
  person shows they're there (mouse move, touch, click, key, wheel; or 30 seconds open and in front, except desktop
  Linux); else after 5 seconds it goes to the crawler site, and an automated browser that says so always does.
  **2026-12-18 (the owner):** desktop Linux counts only on a click, key, touch or wheel, not a mouse move alone: a scraper
  calling itself Chrome 159 on Linux, from rented home connections, gets the stored bill page since the challenge rules
  went, moves the mouse, and was counted (about 80% of one hour's visits, from Google, one bill each). Its visits now land
  on the crawler site: check there that they're that pattern, not real readers.
- **The usage watch missed 50% (2026-12-18, the owner: 55,847 with no email):** GitHub ran the "every 30 minutes" watch
  every 4-7 hours, and a step emailed only if it was passed in the half hour before a run. Now each step (25% before noon
  UTC, 50%, 75%) emails once a UTC day whenever a run first sees it passed (cf_steps.txt in the Actions cache, key
  cfsteps-<day>-), and every publish (about hourly) starts the watch (publish.yml's "Start the usage watch").
- **More crawlers (2026-12-18, the owner):** "Block DataForSEO" now also blocks ExaSearchBot everywhere but bill pages
  (`or (http.user_agent contains "ExaSearchBot" and not http.request.uri.path contains "/bill/")`); within the hour it was
  gone from a 90-second tail. robots.txt tells SemrushBot, AhrefsBot, MJ12bot, DotBot and BLEXBot (marketers' link tools)
  to stay out. Next on top: OAI-SearchBot (OpenAI's search, verified, Microsoft's network), about 7,000 built bill pages an
  hour going through Congress's Senate bills in order: a crawler the site wants, so left alone; Workers Paid ($5 a month, taken 2026-12-26)
  is the answer if the search crawlers themselves fill the day.
  OAI-SearchBot then given Crawl-delay: 3 (the owner: slowed some, not to Claude's 10; not ready for Workers Paid): at most
  28,800 a day if OpenAI obeys it (it doesn't say whether it does), against about 21,000 for everything else on a day
  with the stored bill pages: room under 100,000. Check a tail the next day.
- **Contribute clicks (2026-12-19, the owner):** the visit counter (site_meta.counter_tag()) counts a click on any
  buy.stripe.com link as support/clicked/footer, /about, /note or /other; the readership page's Contributions section
  shows them with the About page's visits and the "Glad this helped" note's support/shown and support/give.
- **Shock Hosting scraper (2026-12-19, the owner):** a scraper posing as Chrome 145 on Linux, from 232 addresses of
  Shock Hosting (ASN 395092), read about 6,400 stored bill pages and 600 session pages (Function runs) an hour, and was
  the "Linux" visits in GoatCounter. The owner added the custom rule "Shock Hosting scraper", `(ip.src.asnum eq 395092)`,
  Managed Challenge (a person on a VPN there can pass; Block if it keeps coming). Narrow, by one network: not the broad
  "Scraper networks" rule deleted 2026-12-17. After it: about 1,750 runs an hour, mostly OAI-SearchBot obeying its delay.
- **Eastern time everywhere (2026-12-19, the owner):** the visit counter's "unique" days, weeks (from Monday) and months
  are Eastern (site_meta.counter_tag()), as GoatCounter's and the readership page's days are; the usage watch's messages
  give Eastern times, and Cloudflare's day (UTC) as "since 7 p.m. Eastern" (8 p.m. in summer). Its alarm now names a
  network that stands out for a narrow rule, not the deleted "Scraper networks" rule.
- **Readership time spans (approved 2026-12-21, built 2026-12-22):** buttons at the top, "Since Dec 21", Today,
  Yesterday, and Last 7 days / Last 30 days once they differ from the whole period (`spans()`); `page()` builds each
  from the same reading (`window()` keeps each path's days in the span) and the browser keeps the choice
  (localStorage `readership:span`). What GoatCounter gives only for the whole period (where visits came from and
  started) shows under the whole period only (the Visits from Google tile gave way to Picked a side, 2026-12-28, the owner); Search Console and the email counts keep their own.
- **Readership page sections (2026-12-19, the owner):** Watchlists (browsers coming back with starred bills, from
  watchlist/<st>/<size>; what people do on Watchlist tabs and Your bills; the copy link), On a state's page (tabs, filters,
  Find your legislators, explained words, Statistics and How sections) and Legislators' and the governor's pages (bills
  opened from them, person/opened a bill; follows; contacts), from counts the pages already sent.
- **The usage watch after stored bill pages (2026-12-19):** a scraper ("Chrome 145 on Linux", Shock Hosting, then Ace
  Data Centers ASN 40676 within hours) took the day to 61,000 on session pages while the watch named only the networks
  reading stored bill pages (free) and said nothing past its 50% email. Now its network and browser lists count the
  other pages (the Function's runs), and a pace heading past 80,000 emails once a day, naming them, and once more if the pace points past 100,000 itself (2026-12-25, the owner: a second surge the same day sent nothing new until the next step). The owner's rule
  "Chrome 145 scraper": `(ip.src.asnum in {395092 40676}) or (http.user_agent contains "Chrome/145.0.0.0" and
  http.user_agent contains "X11; Linux x86_64")`, Managed Challenge: by its browser name, so a new host doesn't help it.
- **Alibaba Cloud challenged (2026-12-20, the owner):** Alibaba (US) Technology, ASN 45102, about 1,000 of the
  Function's runs an hour from 372 addresses (the 50% email at 3 p.m.; the day heading for ~67,000), added to the
  "Chrome 145 scraper" rule's networks: `ip.src.asnum in {395092 40676 55990 136907 132203 45090 45102}`. Early Hints
  ("nginx-ssl early hints", ~2,000 an hour, the largest single name): **can't be turned off on Pages** (Cloudflare's
  Pages docs, read again 2026-12-20: "Early Hints cannot be disabled for Cloudflare Pages"; the zone's switch doesn't
  apply; `! Link` in _headers only drops the generated Link headers). Its probes follow requests to addresses without
  stored hints, so they rise and fall with scrapers; the docs call them internal subrequests that "do not reach your
  Pages project", so they may not be Function runs at all (to compare with the Workers invocation count).
- **"Shock Hosting scraper" widened (2026-12-20, the owner):** the day heading for ~84,000 at 7 p.m.; the largest name
  "Chrome/156.0.0.0" on X11 Linux (931 requests an hour), the same scraper with a new version, and China Mobile (391 from
  33 addresses, ~12 pages each an hour) and China Telecom (146 from 21) added, reversing 2026-12-19's choice:
  `(ip.src.asnum in {395092 40676 55990 136907 132203 45090 45102 9808 4134}) or (http.user_agent contains "X11; Linux
  x86_64" and http.user_agent contains "Chrome/")`, Managed Challenge. (The rule's name stayed "Shock Hosting scraper";
  notes below calling it "Chrome 145 scraper" mean the same rule.)
  An hour later the day still headed for ~82,000: ColoCrossing (HostPapa, AS36352, a hosting company: 1,100 requests an
  hour from 41 addresses) and China Mobile Zhejiang (AS56041, 113 from 10) took their place; both added the same evening
  (`... 9808 4134 36352 56041}`).
- **GTT and Hetzner challenged (2026-12-25, the owner):** the day heading for ~101,000 at 8 p.m. Eastern, yet the networks
  named on other pages made only a few hundred of 4,200 runs an hour. The watch now counts every request by kind (bill
  pages 15,600 an hour, everything else ~1,500) and names bill pages' readers by network and browser name: a scraper posing
  as Windows and Mac Chrome and Safari, GTT Communications (ASN 3257, a backbone renting proxy addresses: 2,800 bill pages
  from 1,060 addresses) and one Hetzner server (ASN 24940, 488), with 26,000 Early Hints probes on bill pages, the likely
  runs (their own reads get the free stored copy). Both added to the "Shock Hosting scraper" rule: `ip.src.asnum in
  {395092 40676 55990 136907 132203 45090 45102 9808 4134 36352 56041 3257 24940}`, Managed Challenge.
- **What the Function's runs are (2026-12-26, measured):** ten minutes of `wrangler pages deployment tail <deployment id>
  --project-name statebilltracker --format json` (read-only; run from an empty folder) gave 452 runs, about 2,700 an hour,
  matching the dashboard: OAI-SearchBot 44% (one bill page every 3 seconds, its Crawl-delay: ~29,000 a day),
  a scraper posing as browsers 32% (legislators' pages, which have no stored copy, ~850 an hour from 143 addresses),
  Claude-SearchBot 13% (every 10 seconds), Apple, Yandex, Bing and DuckDuckGo 10%, session and state pages 3%. No Early
  Hints checks: they don't run the Function, so taking bill addresses out of _routes.json would save nothing. The
  scraper (tools/cf_profile.py, `gh workflow run usage-watch.yml -f profile=true`): a rotating-proxy service, about 5,000
  addresses an hour, most making one request (Datacamp, M247, Web2Objects, FDCservers ...), 101 browser names, reading
  bill pages through the sitemap's addresses, largest states and old sessions first; its bill-page reads cost nothing. The
  owner's decision: leave it as it is and watch (the crawlers may slow once through the whole site). Ready if it grows:
  OAI-SearchBot's Crawl-delay 6 (halves it), stored copies of legislators' pages (as bill pages'), Workers Paid ($5; taken 2026-12-26).
  (The night of 2026-12-25 went to ~4,200 an hour; the watch's count matched the dashboard throughout.)
- **Desktop Linux not counted as people (2026-12-19):** a scraper calling itself Chrome 159 on Linux, from about 150
  rented home and proxy addresses (Cox, AT&T, Charter, Datacamp, HostRoyale), began clicking and scrolling and made
  77% of the people counter's day (GoatCounter's Systems: Linux 421 of 548). site_meta.counter_tag() now sends every
  desktop Linux visit to the crawler counter; the readership page says real Linux readers are left out.
- **Chinese cloud networks challenged (2026-12-19):** Huawei Cloud (AS55990, AS136907) and Tencent (AS132203, AS45090),
  about 1,300 of the Function's runs an hour from ~130 addresses, were added by the owner to the Managed Challenge rule
  ("Shock Hosting scraper"): `(ip.src.asnum in {395092 40676 55990 136907 132203 45090}) or (Chrome/145 on X11 Linux)`.
  China Mobile (a phone network) left alone. Also seen: "nginx-ssl early hints" (~1,700 an hour), apparently
  Cloudflare's own Early Hints fetches (they can't be turned off on Pages: see 2026-12-20 above).

**A dry run of a future day (2026-12-23):** `.github/fakedate/sitecustomize.py` makes every Python script think it's
another day (date.today(), datetime.now(), time.time(), moved by whole days) when its folder is on PYTHONPATH and
SBT_TODAY is set. For a January check: a branch whose download.yml step sets `SBT_TODAY: "2027-01-07"` and
`PYTHONPATH: ${{ github.workspace }}/.github/fakedate`, LegiScan's job replaced by `legiscan.py --dry-run --today=...`
(never datasets from a branch), then `gh workflow run download.yml --ref <branch> -f states=<every code but legiscan>`.
Branch runs start no publish and send no source times. The first (2026-12-23) found Colorado's and Alaska's contacts
crashing before a session opens and Utah's agenda reader running out the clock; all else moved to 2027 cleanly.

**Security review (2026-12-29, three reviews: the Workers, the pages, the repository and workflows).** Fixed: the action
log is checked as it's read (tracker.html `loadLog()`: number ids, dates, text), since /welcome/ny/ and /copy/ save
settings a link hands them; pages may be framed only by the site's own (`frame-ancestors 'self'` in _headers and
bill_worker.js's `FRAME`) and HSTS; the admin key kept for the tab only (sessionStorage); at most 40 sign-up and sign-in
emails a day in all, IPv6 counted by network (on reaching the cap, the inbox gets one note that day, "Bill emails: sign-ups reached today's cap", and the readership page counts those turned away; the owner: evaluate then whether to upgrade Resend); pinned pip packages; cf-hosts' input through `env:`; update.yml (the NY
copy's leftover, with write and Pages rights) removed. No keys found anywhere in git history. Left open, in
notes/todo.md: each state's download job gets every secret; no branch protection on main; the group-list view counter
writes to KV on each browser read; the readership cookie is a fixed hash of the password; a stranger's sign-up to an
address already subscribed carries their bills into its sign-in email; GoatCounter's script without an integrity check.
