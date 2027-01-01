# tracker.html and the build: the map (from Albany Bill Tracker's notes)

Moved from CLAUDE.md (2026-12-02), word for word. ARCHITECTURE.md is the map of the whole site; this is tracker.html's detail.

---

# Albany Bill Tracker: notes for making changes

Read README.md for what each script downloads. This file covers how to change the site safely.

## The pieces

- **tracker.html** is the whole site: one HTML file with all CSS and one large script. There's no
  framework or bundler. `build_data.py` embeds each session's data into a copy of it.
- **build_data.py** reads `data/bills_<session>.json(.gz)` and the other data files, and works out
  stages, topics, places, votes and statistics (`insights()`). It then writes:
  - `site/<session>.html`, with the data embedded (gzip+base64, `data-enc="gzip64"`, unpacked in the
    browser by `unpack()`). These are the Claude copies. They have no ROOT, so public-only features are off.
  - with `--github DIR`: the public site. `index.html` is the current session and `<year>.html` the
    past ones; legislator pages go at `/<slug>/` and the watchlist at `/watchlist/`. `github_page()` adds the
    document head, icons and the analytics tags, and moves the styles and shared scripts into /assets/app.<hash>.css,
    lib.<hash>.js and app.<hash>.js (`asset_file()`, one copy for every state; ARCHITECTURE.md step 4): the main script
    must stay the same in every state, so per-state words go in the page (`#page-names`, the profile), never in the script. Each session's data is split so a visitor downloads only what they
    look at (`split_payload()`, 2026-11-18), in files named by a hash of their contents, `data/v/<session>.<hash>.<part>.json`,
    which build_site.sh's `_headers` lets browsers keep for a year. The page's data tag names them: `data-src` (the list
    part, preloaded), `data-parts` ("rows:<hash> stats:<hash> ..."), `data-shards` (one hash per shard) and `data-v`,
    `data-session` (tracker.html's `readParts()`, `partUrl()`); `data-texts` for the `data/<session>-text/` pieces.
    - The **list part** is what the first view needs: every bill's numbers, stage, topics, sponsors (with their party letters and the sponsors' party), dates, places,
      agendas, flags and current committee (the pipeline, the topic counts, the sort, stars, the notice), and
      everything else about the first 150 bills in the list's usual order (`FIRST_ROWS`, `rowsIn`): titles, histories
      and `ROW_COLS`. Constitutional amendments keep every field there (`STATE.amendmentFinal` can read a summary,
      votes or other sessions, for the row), as do law codes naming the bills a chapter amendment changes (other law
      codes aren't published: nothing shows them). Each legislator carries `apiName`, the name the bill data uses for
      them, worked out by the build (`api_names()`, the one copy: `setupLegislators()` reads it), so the sponsors' districts it's read
      from aren't published.
    - The **rows part** is every bill's title, history and `ROW_COLS` (laws, committees, co-sponsor count, program,
      law, parties, main topic; each version's co-sponsor count, status and committee): `b.rowIn`. Any other list of
      bills reads it, and so do a search (titles), the committee and law filters and the sort by co-sponsors
      (`listNeeds()`), their counts (`fillStaleSelects()`) and How's committees. It's fetched (at low priority) when the
      visitor reaches for the filters, the search box, the sort or "Show more", or when something needs it, else 4
      seconds after the list is drawn once no shard is downloading.
    - The **shards** (`.s<k>.json`) hold everything an opened bill shows: summary, history, co-sponsors, votes, its
      versions in other sessions with their numbers, similar bills, the governor's veto message, the national issues it's on (15th field, `issue_ids()`; names in the stats part), and the titles of the
      similar bills it names (with their histories where the state's `endedNote`/`heldAction` reads them: the build
      checks profile.js for those names). A bill's shard is FNV-1a of its first number without the version letter,
      modulo the number of shards (`shard_of()` = tracker.html's `shardOf()`), so a page can fetch it before the list
      arrives (`#S1234`, a shared `#w=` list, the visitor's own watchlist on `#watch` or /watchlist/:
      `prefetchFromAddress()`). Only a current or upcoming session's page has shards, each about 40 KB gzipped
      (`SHARD_GZ`; 22 KB made NY's watchlist of ten 0.6 s faster but doubled the files): opening a bill fetches one (`needBills()`, `b.full`), and pointing at, touching or tabbing to a
      row starts it (`prefetchBill()`, which also fetches the bill's text piece). The watchlist tab's "N new" reads
      the watched bills' shards (the rows part for more than 20).
    - The other parts are fetched when something needs them (`need(part)`): `stats` (statistics and legislators'
      profiles: the Statistics tab, an opened bill's odds line and votes, the watchlist's deadlines, How's committees,
      the vote filter, a legislator's page), `net` (networks, and each bill's versions in other sessions as [session,
      stage]: the Statistics tab, the history filter, the sort by sessions, `b.earlier`/`b.later`, `b.histIn`),
      `search` (summaries: a text search shows title matches first, then all once it's in), `votes` (the vote filter, a legislator's
      numbers), `hist` (other sessions' bill numbers: the watchlist's "back this session" box), `cos` (co-sponsors:
      legislators' pages, the live network, "Their numbers"), `towns` (a towns list over 500 KB, Congress's: "Where
      you live").
    - A **past session's page** (rarely visited) has no shards and no separate parts: after the list and rows parts,
      everything is one file, `more` (its parts, and every bill's details as one shard without titles and histories),
      fetched the first time anything needs it (`needMore()`; `data-bundle` names the parts it holds). So a past session
      is 3 files, as before 2026-11-18.
    Each part has its own strings table. A new field the first view reads belongs in the list part; one an opened bill
    reads belongs in the shards. test/issues/get.py puts them back together. A current session is 8 files plus about 7
    shards per 1,000 bills (3 to 9 by state; NY 2025-26: 101): mind Cloudflare Pages' 20,000 files a deployment (build_site.sh warns
    at 18,000 and fails the build at 19,500). The site was 10,761 files before shards, and about 12,100 with them (measured on eight states and extrapolated by bills, 2026-11-18) (each
    state's legislator pages are most of it).
- **.github/workflows/update.yml** downloads, builds and deploys every morning, hourly on weekdays
  January through June (agendas, floor votes), every two hours on weekdays July through December
  (the governor's requests and actions), and on every push to main. Contacts refresh once a day.
  A scheduled run publishes only if `fingerprint.py` (the built site minus the time of day in the
  "updated" stamp) differs from the live `/fingerprint.txt`, so at least once a day. The `alert`
  email goes out once a day per set of problems (an Actions cache key per day and problem list). `check_fresh.py` runs after
  each build. If data is behind, the `alert` job fails, which makes GitHub email the owner; the
  site still deploys. It also catches: Assembly agendas that list meetings but yield no bills
  (`fetch_agendas.py` writes to `PROBLEMS_FILE`), one house with upcoming agendas and the other none,
  and contacts parts kept from an older copy (`kept` in `contacts_<session>.json`; a new session's
  Senate committees carry over from the last one until the API names them, warned after Feb 15).
- **Prefiled bills:** in November and December of even years the workflow also downloads the next
  session. `build_data.py` decides the current session by the calendar (`CURRENT`); a later one is
  "upcoming": its page is `<year>.html`, its data has `current` and `upcoming` true, its stages
  read "Prefiled" (`STAGE_TEXT.prefiled`), and it has no Statistics tab. Statistics and
  outcomes leave it out. Stars made there carry into January, since watchlists are keyed by session.
- **cron_worker/** is a Cloudflare Worker that starts the update workflow on time (GitHub's own
  schedule often runs late or skips runs; it stays in update.yml as a backup). It fires hourly and
  checks New York time against the same schedule, then calls workflow_dispatch with `timed=true`, which
  publishes only on change, like a scheduled run. Its secret `GITHUB_TOKEN` is a fine-grained token
  (this repo, Actions read/write) kept in `~/.albany_cron_token`; it expires, so renew it yearly.
  Deploy with `cd cron_worker && npx -y wrangler@4.152.0 deploy`.
- **lists_worker/** is the Cloudflare Worker for published watchlists (KV namespace LISTS):
  - It serves `GET /lists/:slug` publicly and counts views in `views:<slug>`, except views by the
    list's editors.
  - Creating a list (POST) needs an invite code. Changing it (PUT/DELETE) needs the edit key in
    `X-Edit-Key`. `/admin/*` needs `Authorization: Bearer <ADMIN_TOKEN>`.
  - Deploy with `cd lists_worker && npx -y wrangler@4.152.0 deploy`.
  - **lists_admin.py** runs the admin commands: `code-new "Group"`, `codes`, `code-revoke CODE`,
    `lists`, `list-delete SLUG`.
- **Data the build commits back:** `data/assembly_votes_*.json` and `data/contacts_*.json`. Past
  sessions are stored as `data/bills_<year>.json.gz`.

## Map of tracker.html (search for these names; line numbers drift)

ARCHITECTURE.md (repo root) is the map of the whole site: the pipeline from download to publish, which checks run where, where each visible part is drawn, shared code, and a troubleshooting list. Read it first when diagnosing a problem; this section is tracker.html's detail.

- **Top:**
  - CSS, with color tokens on `:root`. Dark mode is defined twice: under
    `@media (prefers-color-scheme: dark)` and under `:root[data-theme="dark"]`. Change both.
  - The page markup: the header, `#notice`, the tabs, `#view-bills`, `#view-watch` (`#wl`,
    `#wlActions`, `#wlList`), `#view-act`, `#view-stats` and `#view-how`.
- **The state's profile:** `states/ny/profile.js` defines `STATE`: the public site and lists
  addresses, house names, the session label, the governor's contact links, links to bill text, the
  governor's deadline (`govDeadline()`), the deadline for bills that passed both houses
  (`passedBothBy()`, `passedBothGroup`), what comes next for such a bill and whom to ask (`passedBothNext()`;
  NJ: the governor, or the house voting on a conditional veto), stage names and tips. build_data.py puts it in each page
  just before the main script (`<script id="state-profile">`). tracker.html keeps short aliases
  (`STAGE_TEXT`, `HOUSE`, `GOV_REACH`, `span`, `LISTS_API`, `PUBLIC_SITE` …), so it can't run unbuilt.
- **Constants:** `STAGE_TEXT` (stage names, live vs. final sessions), `STAGE_TIPS`, and
  `plainAction()` (plain-language wording for actions: lists_pages/billfacts.js's, with its `PLAIN` list; the build
  writes each bill's latest news in those words into the status rows).
- **Bills list:** `matches()` (filters), `sortBills()`, `renderPipeline()` ("Where it is now"),
  `renderList()`, `billRow()`, `statusText()`, `track()` (the progress bar in each row),
  `fillDetail()` (the panel that opens under a bill, indented under its title: What you can do, What it does, History
  (`historyBlock()`: steps and votes in one list), Who sponsors it, the rest, the official links and "Copy link to this
  bill" last; the owner's chosen design "A · Tidied", 2026-11-20; since 2026-11-24 (the owner's design, after several rounds)
  a bill's own panel opens with `roadPic()` (labeled steps: a lane per house, Committee and Floor, joined into Governor; done
  teal with ✓, a law's green, now gold, ahead outlined) and `nextSteps()`'s block (bold "Next: ...", grey context and the
  step's odds from `insights.steps` (`stepOdds()`: per committee, split by whether the bill passed the other house first),
  then one "Ask ..." line and email per person who decides), and folds the rest (`pfold()`: What it does, History, Who
  sponsors it, other sessions, Similar bills, Every action), then the "Issues:" and "Topics:" lines (`topicLine()`, after
  the folds and just above "+ Log an action", the same place for every bill and in every view; 2026-12-09). The action area since 2026-11-25 (the owner's "layout B",
  chosen over a two-pane design): after the "Next:" block, one "Your side" line (`sideLine()`), then one row per person to
  write to (`taList()` from `taGroups()`: label and the ask, and a "Draft ›" button that opens the drafted message under the
  row in one click and becomes "Hide draft" in the same spot; the contacts, email or form and phone, are the draft's "To:"
  line; "Why it matters" two lines, growing as typed); no "What you can do"/"Who to write to" headings or "Take action" step;
  "Copy link to share" and "Your legislators: ... change" in one quiet `.billfoot` row at the bottom (on watchlist cards
  with "+ Log an action"); a decided bill's decision line, then the same rows for whoever is asked something (a vetoed or
  dead bill's sponsors: "reintroduce it next session"), a law with nobody to ask its line alone. A bill out of time this
  session (floor votes over, not carried over; New York's die December 31) has no "Next:" step (`planFor()`'s `headOf()`:
  the line saying why leads), no committee rows (chair, members), and asks the sponsors to reintroduce it and your own
  legislators, unless they sponsor it, to co-sponsor it when it's reintroduced (2026-12-05, the owner, NY S10685). A record
  whose versions wait in different committees in the two houses says "In committee" with "Senate Rules since Aug 21, 2026 ·
  Assembly Education since Sep 2, 2026" under it (build_data.py's `one_committee()`, `commWhere()`). While the visitor scrolls
  inside an open bill, `pinBill()` pins "number · title · status" (`.pinhead`) under the list's bar. Your legislators who
  sponsor a bill are still asked to urge the governor on a bill before the governor (`book.reps(..., sponsorsToo)`).
  Watchlist cards open in the same way; a row's pips, label and date are lists_pages/rows.css's,
  the same in every view) and `nextSteps()` / `planFor()` /
  `contactBook()` (who to contact and what to ask; `draftBtn()` adds "Copy email" / "Copy message",
  which uses `draftFor()`).
  `holdUp()` adds the leader (and, for a money committee, the governor) when a bill stuck in committee
  shows signs the decision is above the committee: it's in or reached Rules; its sponsors are most of
  the committee and the chair is one; or it's in the money committee (`STATE.moneyCommittees`) with
  most of the committee sponsoring. A chair or leader who sponsors the bill is still asked to schedule it ("(you sponsor it)";
  decided 2026-10-29); other sponsors aren't asked. A card shows one "Decides" person (the leader first when the
  decision looks higher up, `leaderFirst`); anyone else who decides goes in its "Also" line. The last two wait until the committee has met `SKIPPED_ENOUGH` (5)
  times since the bill arrived without taking it up (`meetingsSkipped()`, counting days it approved a bill,
  so meetings on resolutions or nominations alone are missed), and the money one until the year's budget
  bills pass (`budgetPassed()`). In 2017–24, about half of NY bills sponsored by most of a house
  still died there, many in Ways and Means. Leaders' pronouns are in `LEADERS`.
- **Your legislators:** `HOME` (county), `setCounty()`, `myReps()`, `votePeople()` and
  `lookUpReps()`. The party line under the title (`#power`, balance.py's `summary_html(buttons=True)`, current session
  only) names each house and the governor as buttons (`data-legs`): `openLegs()` / `renderLegs()` show, in `#legsBox`
  under the header, the house's members (party, district, bills sponsored and laws this session, from the list part's
  sponsors: `legCounts()`; sortable, a name filter; the leader marked) or the governor's contacts (`GOV_REACH`, the
  bills waiting for them); the same name again closes it (2026-11-22). Legislator pages: `PRESET`, `PAST_WHO`, `renderPerson()` and `renderPersonStats()`.
  The governor's page (2026-11-22), /<st>/governor/ (Congress: /us/president/, build_data.py's `GOV_SLUG` from
  legislatures.json's "executive"; `PRESET.gov`): `renderGovCard()` and `renderGov()` (`#govRec`, the Record view; the page
  has no tabs, the owner's choice 2026-11-22: the card's "All bills" link goes to the list): on the desk (soonest deadline first), this session's decisions by the governor in office
  (decided on or after `govNow.since`; signed (only when the record shows the signature: `signedLaw()`), became law (the
  record shows neither), without signature, vetoed, overridden: `GOV_KINDS`), earlier sessions under the same governor
  (`govRecord` in the stats part, `governor_record()`: by the governor in office on the decision's day; stages.py's
  `NO_SIGNATURE`, `SIGNATURE`, `ENROLL_SIGNED`, `has_signature()` are tracker.html's, kept alike: test/wording_check.js compares them) and vetoes with a message (`vetoMsgs`). Bills open in place
  (`billRow()`). Linked from the Governor panel and from a decided bill's "What you can do" line (`govLink()`, `govFrom()`).
- **Statistics:** `renderStats()`, which builds every stats section, plus `sankey()` (odds),
  `monthChart()`, `oddsLine()` (the "In past sessions…" line in a bill panel) and the network
  (`renderNet()` / `drawNet()`, which loads d3 on demand).
  - Timing (`monthChart()`, from build_data.py's `month_counts()`, 2026-12-22): one column a month from the session's
    first month (`MONTH_START`, Chicago's May; `session_months()`), a quarter in a term over two years; only the years
    with something to show (New York City's four-year term beside two-year ones); then "Next year" columns for laws
    and vetoes dated after the session's last month (`MONTHS_AFTER` = 6 kept; NJ's lame-duck January, NYC's and
    Congress's January signings, Illinois up to April), so the totals match the Sessions table.
- **Who works on what:** `whoData()`, `whoLayout()`, `whoSvg()`, `whoPanel()`, `renderWho()` and
  `whoDrag()` (current session only).
  - Each legislator is placed among topic anchors around a ring, weighted by share²÷typical share.
  - The ring order comes from `topic_ring()` in build_data.py: the exact best cycle, where neighbors
    share the most bills.
  - Visitors can drag topics to reorder the ring; the order is saved in `abt:whoorder`.
  - Dots split between two distant topics get a gold outline.
- **Signing memos and chapter amendments:** `amendedBills()` reads a follow-up bill's "as proposed in
  S.x & A.y" line; `chapterAmendment()` shows it. A bill signed with a memo (`b.memo`, from the API's
  `approvalMessage`, cleaned by `memo_text()` in build_data.py) gets `signingMemo()`: the memo text and
  its follow-up bills (`followUps()`) with their status.
- **Veto messages:** `fetch_bills.py` keeps each vetoed bill's `vetoMemo` ({year, signer, text}); past sessions were
  filled in 2026-10-28. `veto_text()` in states/ny/convert.py keeps the reasons (after "NOT APPROVED"). `vetoMemo()`
  shows them on the vetoed bill and on a reintroduced version; if the current governor vetoed the earlier
  version, `planFor()` lists the governor ("support it this time"). Before the year's budget passes, a bill
  stuck in the money committee with most members sponsoring gets "include it in the budget".
- **Near-identical bills:** `twinLine()` names them, and `likelierOf()` says which version is more
  likely to move: matching bills in both houses first, then the one that got further, then the
  sponsor's newer version.
- **What's changing:** `renderTrends()` draws `DATA.insights.trends`, from `trends()` in build_data.py.
  Its subjects (`TRENDS`) and wording pairs (`WORDING`, both in states/ny/profile.py) were picked by
  hand from an automatic phrase scan; check new ones before adding.
  Every state's (and Congress's) were picked the same way on 2026-11-22, in its own profile.py: notes/trends.md has the
  method, each subject's counts and why (AR, KY, NH, UT and WY left empty). A subject that fell makes the heading read
  "Subjects that rose or fell"; committees aren't listed as "Most bills now".
- **Watchlist:**
  - One watchlist, two views (the owner's decision, 2026-11-19): a state's Watchlist tab shows what /your-bills/ shows,
    that state's bills only (this session; other sessions' stars are the "3 more in 2023–24 ›" line), with the same rows,
    groups, order and deadlines: lists_pages/watchrows.js (`WatchRows`: `place()` a bill's group and deadline, `draw()`,
    `rowHtml()`, `newsHtml()`, `ordered()`, `where()`) and rows.css draw both (build_data.py puts them in each state page
    beside watchrules.js; build_site.sh with common.js/common.css). Groups: Coming up, Before the session ends, the state's
    year-end group (`passedBothGroup`), Waiting for the next session ("Later" until 2026-12-09), Out of time this session (current session, nothing to ask for:
    watchrules.js's `canAct` false), Decided or ended (laws, vetoes, past sessions); within a group the soonest deadline,
    then furthest along, then the latest action. No drag order any more (the old `abt:<st>:worder` values are left alone,
    not read). A row opens its card below it: on the state page drawn by the page itself (`toggleRow()`, `watchCard(x,
    true)`: the card's body, with "Your side" and the sponsors at its top), on /your-bills/ by the state's page in a frame
    ({sbtShow, mine: true}: the person's own card, with their side and action log). The header line: "Your bills in New
    York · All your bills (12 in 4 states) ›" (`allStars()`); a Your bills link is in every state page's header
    (`#siteNav`, `siteYours`). `watchRow()` makes a row from the page's bill (`canActNow()`: planFor()'s actionable).
    A list someone shared (`SHARED`) and /list/'s frames (`EMBED`) still show the cards (`watchItems()`: Needs action,
    Out of time this session, Decided).
  - Storage and actions: `WATCH` (localStorage), `watchItems()` (each bill's ask: `keyAction()`), `deadlineOf()` /
    `W_GROUPS` (`sessionEnd()` reads `data/session_calendar.json`, else when past sessions ended), `renderWatchView()`,
    `logBlock()` / `actionRecord()` (the action log) and `draftFor()` (email text; a group's "Copy one email about all
    3" is `groupExtra`).
  - Sharing: the state's tab shares that state's bills ("Share your New York bills"); Your bills shares all of them
    ("Share all your bills"), a separate list on purpose. Both save their bills in the order the list shows them.
  - News: `newsBox()` ("New since you last looked", at the top; rows open the card, "Mark all as seen"),
    `newActions()` (actions since the bill was last opened, skipping `ROUTINE` paperwork,
    most important first by `WEIGHT`), `newsTags()` (the "New: …" and "Coming up: …" tags),
    `nextMeeting()` (from committee agendas) and `updateWatchTab()` (the "N new" badge on the tab).
  - New session: `carryCandidates()` / `carryBox()` offer bills from an earlier session's watchlist that were filed again
    this session (the new bill's `b.earlier` entry marked 1, build_data.py's `refiled_links()`), or continued under their
    own numbers from the session before; "Watch the new one" moves the star, its side and the day last seen (handled ones
    are kept in `abt:<st>:carried:<session>`, as "session:number").
  - Filed again (2026-12-07; docs/features.md): `refiledTo(b)` (its `b.later` entry marked 1), `refiledLine(b)` (the
    panel's "Filed again as HB 123 in 2027–28 ›", before the next step; planFor() then asks nobody to reintroduce it),
    `sessionPage(s)`. A history entry is [session, numbers, stage, chapter, veto, filed again (1)]; lineage()'s own entry
    puts "this page" seventh. Your bills' and shared lists' rows read the status row's later version (onelist.js, watchrows.js,
    yourbills.html's data-again, the list editor's "Switch to the new bill": lists_pages/edit.html).
- **Committee agendas:** `state.agenda` ("On an upcoming committee agenda", a sub-row under In
  committee, turned on by `setAgenda()`, which also sorts by `meeting`), the "On the agenda" tag on
  bill rows, and `comingUp()` (a legislator's "Open for comment" tab: the next two weeks' meetings, each folding open to its bills).
  `CHANGED` also has "Introduced since your last visit" and "in the last 7 days" (`b.dates.intro`).
    `markSeen()` runs when a bill's details or its watchlist card are opened.
  - Feeds (2026-11-25, the owner's plan: groups send their bills' news through their own newsletters): each shared list
    has an RSS feed, GET <listsApi>/lists/<slug>/feed (lists_worker/src/feed.js): one item per bill, its latest step in the
    status rows' words (paperwork left out by the build), newest first, guid per bill and step, the list's title and
    introduction as the channel's, a group's note per bill; read from the site's /status.json and status pieces, kept 30
    minutes at the edge; not counted as a view, nothing about the maker. "Send updates to your followers" (feed address and
    Copy, with a tip on Mailchimp/Substack/Buttondown "RSS to email" and Slack) under a shared list's link: tracker.html's
    shareBox() (feedUrl()), and common.js's feedLine() on /your-bills/ and the list editor. Not offered for personal
    watchlists (they're on the device; phone notifications are the plan for individuals).
  - Sharing (2026-11-18; public site only): "Share this list" makes one live list in the state-lists Worker (every
    profile's `listsApi`), viewed at /list/#<slug> (lists_pages/list.html); no code needed. `shareBox()` draws the
    options (Copy link, share icons, "Use this list on another device", "Stop sharing", the group-code line, the
    contribution line once in 90 days: `thanksOnce()`, shared with `supportNote()` and Your bills), `publishAction()`
    handles them. `saveWatch()` calls `schedulePub()`, which saves (`savePub()`, `pubPayload()`) a minute
    after the last change, and `flushPub()` on pagehide. My list is `myPublished()` ({slug, editKey, title, group,
    saved}); a group code adds the introduction and per-bill notes (`pubText()`). `followedHere()` lists followed lists
    with this state's bills. Old addresses, `watchlist/#list=<slug>`, redirect to /list/ before the data loads; snapshot
    links, `#w=<session>.S1234.-A5678` ("-" means oppose), still open here with "Add all to my watchlist".
  - /list/ draws the same rows as Your bills (2026-11-23, the owner's decision; watchrows.js, onelist.js): the same groups,
    both bill numbers (the status files' last column), the group line ("4 of these need the governor's office. Copy one
    message about all 4", also on /your-bills/), and an ⓘ for a browser that didn't make the list. A bill's side or removal
    is changed through Edit. The paragraph below describes the frames that open each row's card.
  - A shared list's bills open in place on /list/ (2026-11-18): each row is a button that opens, below it, the bill's
    watchlist card drawn by its state's page in a frame. One frame per state's session (list.html's `FRAMES`), loaded at
    `#embed=<session>` (only the list part): the first state shown as soon as the list's bills are known (at the state's
    main page; tracker.html moves a frame asked for another session to that session's page), the next two once the list
    is drawn, one after another; others when a row is pointed at. Opening a bill posts `{sbtShow: "2026.-A1234"}` ("-"
    for oppose) and pointing at a row `{sbtWarm}` (its shard and the stats part); the frame answers `{sbtReady}`,
    `{sbtLoaded}` and `{sbtEmbed: height, bill}` and is shown once it shows the bill asked for. The frame is moved under
    the open row with `moveBefore()` (which keeps it loaded); without it, it's laid over the row's slot (`place()`,
    `aria-owns`). One bill per state is open at a time. tracker.html's `EMBED` mode shows only the card body
    (`embedCard()`, "More about this bill" open), hides the header, tabs and footer (`html.embed`), draws nothing else
    (`drawAll()`), doesn't fetch the rows part on its own, and opens links it doesn't handle in the whole window. "Who
    decides" counts committee meetings from `meetingDays` in the stats part (build_data.py's `meeting_days()`, a port of
    `walkCommittees()`/`meetings()`: test/ports_check.js fails when they differ), so an opened bill never needs the rows part. Measured 2026-11-18
    (slow 4G, 4x CPU, phone, cold cache): first bill 1.3-1.7 s after the list shows, another of the same state 0.1-0.8 s;
    the list itself shows after 6-7 s, almost all of it the states' whole status files (NY's is 517 KB).
  - Your bills as one list (2026-11-19): every tab of /your-bills/ draws its bills from all states and sessions as one
    list (lists_pages/onelist.js, drawn by watchrows.js, as each state's Watchlist tab): Coming up, Before the session
    ends, a later deadline (a state's `passedBothGroup` name when the group is one state's, else "Due later"), No
    deadline yet → Waiting for the next session, Out of time this session, then Decided or ended (laws, vetoes, past
    sessions), soonest deadline first; "Group by state" (abt:yourbills:bystate) instead. A starred bill is new until
    it's opened anywhere (its watch entry's `seen`, which the state's page, the front page and Your bills all set; not
    abt:tabseen, which only list tabs use), and paperwork (the state's `routine`, else `WatchRows.ROUTINE`) isn't news;
    "New since you last looked" is at the top of the Starred tab, as on the state's tab. The deadline rules exist once, in lists_pages/watchrules.js (`WatchRules.make(STATE, facts, hooks)`:
    `sessionEnd`, `floorVotesOver`, `standing` (adjourned, recess, a missed crossover), `live`, `canAct`, `deadlineOf`,
    `dueText`, the groups; `nextMeeting`): build_data.py puts it in every state page before the profile, and tracker.html's
    `WR` calls it (planFor(), the watchlist), so test/same.sh shows the pages unchanged. Your bills runs each starred
    state's own profile (data/v/profile.<hash>.js, written by build_data.py, named by each session's `f.s` in
    /status.json) in its own scope (`new Function` with fmtDate, esc, isoToday, lastYear, span, monthDay, DATA, BILLS), with
    the session's facts in /status.json (`f`: c current, u upcoming, e scheduled last days, v last floor vote, t past
    sessions' last votes) and the bill's status row, whose columns after the seventh are what the rules read: the day it
    went to the governor (stage 4), upcoming committee meetings, flags ("b" budget, "v" sent to the voters), and its
    version filed again, the newest ([session, number], refiled.py's matches: "Filed again as A 1234 (2027–28) ›", with
    "Watch the new one" on Your bills, the new bill's star on a shared list; until 2026-12-07 any later version, "Back in"); trailing empty
    columns are left off (about +50 B a current session, +4-8% on past sessions' pieces). Bills from a session /status.json
    doesn't name say "<session>: no longer on this site" with Remove. What the rows can't know (a bill a floor vote or
    withdrawal ended early, Nevada's exempt bills, whether the state's card has someone to ask) differs from the state's
    own watchlist only there. A row opens its card in place (embed.js's `Opener`: one frame per session page at
    #embed=<session>, {sbtShow}, moveBefore; 1f77f66's design, brought back). Rows are kept in abt:yourbills:rows and
    drawn at once on the next visit. Lists made in the editor are changed there (Edit), not in their cards.
  - Status pieces (2026-11-18): the pages that show a few bills from a state's status file (/list/, /your-bills/, the
    list editor: common.js's `statusOf(st, session, num)`; the front page's "Your bills" and search stars: home.html's
    copy of it) read it in pieces. build_data.py's `write_status_shards()` writes, beside status_<session>.json (still
    written: search_site.py reads it, and it's the fallback), data/v/<session>.<8-hex hash>.t<k>.json, {bills, alias},
    a bill or other number in piece `shard_of(number, n)` (FNV-1a, as the bill shards); an alias's record can be in
    another piece, fetched next. Pieces are about 12 KB gzipped for a live session, 40 KB for a past one
    (`STATUS_GZ`); each state's data/status.json lists its sessions' {"p": page, "l": live, "h": the hashes}, and
    build_site.sh gathers them into /status.json (about 1 KB per big state; revalidated on each visit, preloaded by the
    three lists pages; the pieces are immutable under _headers' data/v rule). A state or session /status.json doesn't
    name reads the whole file; a session missing from a named state is "not found" at once (it would have 404'd), and a
    piece that fails (a deploy mid-visit) falls back to the whole file. About 800 files across the site (12 KB / 40 KB;
    1,450 if past sessions were 12 KB too). Measured 2026-11-18 (slow 4G, 4x CPU, phone, cold cache, HTTP/2): /list/
    with 10 NY bills 6.1 s -> 1.6 s (517 KB -> 124 KB); NJ+NY 6.8 -> 1.4 s; /your-bills/ with 10 bills in 3 states
    5.5 -> 1.5 s; the front page's Your bills 5.4 -> 1.6 s.
  - Named lists from any bill row: `lists_pages/named.js` (one global, `NamedLists`; put in every public state page by
    `github_page()`, in home.html and the list editor by build_site.sh) draws a list button beside the star (state rows
    and watchlist cards: `listButton()`; the front page's search results and panel rows: `listBtn()`) when this browser
    has lists from the editor (common.js's NAMED), and its menu (checkboxes for the lists, "New list…" to
    `/lists/edit/#new&add=<code>`). Changes are kept in localStorage at once and PUT to the Worker 2.5 s later, at least
    10 s after the list's last save (`savedAt`, which the editor also writes and respects); unsent saves go out when the
    next page with named.js opens. The editor's payload and signature are named.js's.
- **Analytics:**
  - `countUse(name)` sends an anonymous GoatCounter event, but only on the public site.
  - `countError()` and `countVisit()` are built on it. `staleNotice()` warns visitors when data is
    2 or more days old.
  - Contact links: `emailHtml()`, `phonesHtml()` and `GOV_REACH` render mailto and tel links that
    carry `data-contact="how|role"`, where the role comes from `roleKind()`. One page-wide click
    listener counts `contact/<role>/<how>`.
  - `step()` counts pairs of steps within one visit (`steps/opened a bill → starred`, and so on).
    `countOnce()` counts tab moves (`move/`), sections (`stats/`, `how/`), tips (`tip/`) and
    searches (`search/used`, `search/found nothing`; since 2026-12-16, the owner's yes, a search that found nothing also
    sends its words, `search/nothing/<st>/<words>`, 2.5 seconds after typing stops, through `searchSaid()`, which drops
    emails, phone numbers, street addresses, long numbers and more than six words).
  - Event names in use (since 2026-11-23 `starred/`, `opened/` and `watchlist/` name the state: `opened/ny/S896`,
    `watchlist/ny/1-5 bills`): `starred/`, `opened/`, `email-copied/`, `email-copied-several`,
    `share-link-copied`, `list-viewed`, `list-published`, `list-updated`, `list-link-copied`,
    `shared-list-added`, `action-logged`, `county/`, `error/`, `visit/first`, `visit/returning`,
    `watchlist/`.
- **How a bill becomes law:** subtabs via `showHowSec()` (sections are `.howsec`; links use
  `data-how="<id>"`). The steps open with a picture (`renderHowPic()`, 2026-11-20, approved by the owner): one lane per
  house, twins or house to house (`STATE.tracks`), the governor's branches (`STATE.unsigned`, `STATE.override`), and "N in 10
  stop here" pills from the stats part's odds (drawn without them until it's in); under 600px the lanes become columns. The Committees tab is `renderHowComm()`: it pairs Senate and Assembly
  committees by name, or through `COMM_PAIRS` when the names differ, with notes in `COMM_NOTES`.
  "N bills" links set `state.comm` and open the Bills tab.
- **Similar bills:** `similar_bills()` in build_data.py (TF-IDF on title, summary and the law
  sections amended; it leaves out narrow bills) adds each bill's matches as the last row element.
  `similarBlock()` shows them in the bill panel, and a score of 70 or more is marked "Nearly the same."
- **View links:** `viewParams()`, `viewLink()`, `applyViewLink()` and `syncViewHash()`. Filters
  ride in the address (`#v&stage=3,4&topics=env&nearby=1&county=Tompkins`). The public site keeps
  the address current as you filter. A link's county is applied without changing the viewer's saved
  county, and `LINK_COUNTY` offers to switch back. "Add all to watchlist" is the `#starAllBox` code
  in `renderList()`.
- **Startup:** `hydrate(raw)` sets `DATA` and `BILLS`, then `wire()` attaches event handlers and
  `render()` draws the Bills tab. On the public site everything else arrives in parts (`need(part)`, merged by
  `MERGE`) and shards (`needBills(bills)`, `mergeShard()`), each fetched once; on Claude copies `SPLIT` is null and
  every part and bill is ready (`partReady()`, `b.full`). What needs data waits for exactly that, with "Loading…" in
  place: a list of bills not in yet (`renderList()`: their shards for up to 3, else the rows part), an opened bill
  (`fillDetail()`: its shard and the stats part), the list under a search, the vote or co-sponsor filter or on a
  legislator's page (`listNeeds()`: `render()` shows "Loading…" in the list; the page's frame stays until they're in,
  as it does for a bill named in the address). Hidden tabs (Statistics, Watchlist, How, a legislator's Open for comment and Their numbers) are
  drawn when opened: their render functions start with `later(view, key, fn, box, needs)`, which keeps them in `STALE`
  and says "not now"; `needs()` returns the parts and bills the drawing reads (the watchlist: its bills, the stats
  part); `showView()` draws what's stale. A drawing that finds it needs a part only while it runs (`meetings()` reads
  every bill's history, for "who decides") adds it to `MISSING` and is drawn again once it's in (`fillDetail()`,
  `renderWatchView()`). `renderNet()`, `renderWho()` and `renderTrends()` wait with `waitParts()`. The "More filters"
  lists are counted only while the panel is open (`fillStaleSelects()`, on its `toggle`), or when one has a choice made
  (the vote filter's counts fetch the votes part). The Statistics tab's buttons are set up the first time it's drawn
  (`setupStats()`).

## Rules and traps

- **One big script, one shared namespace.** A second `function foo` silently replaces the first.
  That happened with `track()`, and the progress bars vanished with no error. A duplicate `const`
  breaks the whole page. Before adding a top-level name, grep for it. `test/check.sh` catches
  duplicate functions.
- **Only the frame shows until the list is drawn.** CSS (`html:not(.ready)`) shows the title, the tabs (not
  clickable: `pointer-events: none`) and `#frameLoad`, a screen-tall box saying "Loading 13,864 bills…" (the build
  writes the count), and hides everything else until the loader adds `ready` after `hydrate()` (on the public site,
  once the list part is drawn, and what `listNeeds()` or a bill in the address needs). This stops layout jumps, which Cloudflare scores as CLS, and
  early taps that ran code before `DATA` existed. The build writes the header line (`#sessionLabel`), the session
  buttons (`sessions_nav()`), the front page link (`github_page()`) and the tabs the page will have (`frame_tabs()`:
  past sessions, prefiled bills, legislators' pages, /watchlist/; the Issues and Rules links, 2026-12-31) into the page so they don't change on load. Anything added later above the tabs, like a banner that appears after loading, makes
  the tabs jump: the notice (`#notice`) still does, when there is one.
- **Public-only features check `ROOT`:** the publish box, analytics, the stale notice and the
  legislator page links. ROOT is empty on Claude copies.
- **Every event handler is in `wire()`**, mostly delegated from `#list`, `#openNow`, `#wlList` and
  `document`. Watchlist card buttons inside the clickable card head must be real `<button>`s;
  otherwise clicking them also opens or closes the card.
- **Wording.** The owner wants plain, short wording that sounds like a person, not a program. Say
  "inflation" or "actual dollars", not invented terms. Explain jargon with `TIP("…")` or `TIPI("…")`
  (the ⓘ tips), not more paragraphs.
- **Layout and colors.** It must work at phone width with no sideways scroll. Check light and dark
  mode.
- **Never print or commit secrets.** The NY Senate API key is in `~/.nysenate_api_key` and the GitHub
  secret `NYSENATE_API_KEY`. The lists admin token is in `~/.albany_lists_admin`, also the Worker
  secret `ADMIN_TOKEN`. The analytics tokens in states/ny/profile.py are public by design.
- **Don't bulk-download from nyassembly.gov on the owner's computer.** That means
  `fetch_assembly_votes.py` and `fetch_agendas.py`. Let GitHub Actions do it, and pull its commits.
- **Commits:**
  - Use the email `84396466+judithhubbard@users.noreply.github.com` and end the message with
    `Co-Authored-By: Claude …`.
  - The daily build pushes data commits, so if a push is rejected, `git pull --rebase` first.

## Making a change

1. Edit `tracker.html` (or `build_data.py` for data and statistics).
2. Run `test/check.sh`. It checks that the script parses and has no duplicate functions, builds
   the current session, then has headless Chrome click every control and report errors.
   - For a change that shouldn't change what visitors see (like moving code into a profile), run
     `test/same.sh [commit] [sessions]`. It records every tab, How section, 25 open bills and a
     watchlist (`test/snapshot.js`) from pages built here and at the commit (default HEAD), and
     compares them.
   - Before a change to an opened bill (the panel, `nextSteps()`, `watchCard()`, `embedCard()`, the frames' pages
     embed.js, onelist.js, watchrows.js, issueopen.js), run `test/card_parity.js` on a local public build of New York,
     Congress and Washington:
     `ONLY="ny us wa" SITE_BASE=http://localhost:8765/ ./build_site.sh /tmp/site`, then
     `NODE_PATH=<node_modules with puppeteer-core> node test/card_parity.js /tmp/site` (no server needed: it answers the build's address from the folder).
     It opens five bills in the Bills tab's panel, the share link's solo view, the Watchlist tab, Your bills, a /list/
     and an issue page, and FAILs on any difference from the panel not in its `DELIBERATE` table
     (notes/bill-views-review.md). Too slow for check.sh: the build takes 20 minutes the first time, the test about 12 (`--only ny:A7620 --views panel,watch`
     for a quick look).
3. To look at the result, append a small `<script>` to a copy of `site/<session>.html`. The script
   should star bills, switch tabs and so on, then screenshot it with
   `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --window-size=1100,1400 --virtual-time-budget=9000 --screenshot=out.png file://…`.
   - Headless Chrome won't go narrower than about 500px, so for phone width load the page in a
     375px `<iframe>`.
   - Set `document.documentElement.dataset.theme = "dark"` to check dark mode.
4. To test public-site features (`ROOT` set), run
   `SITE_URL=http://localhost:8765/ python3 build_data.py --github /tmp/gh` and serve it with
   `python3 -m http.server 8765`. A local SITE_URL leaves out the analytics tags.
5. Commit and push. The site updates about 7 minutes later; GitHub's build takes about 6.
6. Update the Claude copies:
   - Run `python3 build_data.py`, which builds every session into `site/`.
   - Publish each `site/<year>.html` to its URL in `artifact_urls.json`.
   - **Never publish tracker.html itself.**
   - Claude allows 200 publishes a day, reset at midnight UTC.

## Each January of an odd year (new session)

- The workflow switches sessions on its own (see README). Check `LEADERS` and `DELEGATION` in
  states/ny/profile.py.
- Check that the Assembly agenda parser in `fetch_agendas.py` matches the real pages. It was
  written between sessions, without live agendas to test against. The freshness check now warns
  when it reads no bills.
- Check `DELEGATION_NAMES` (Webb, Kelles) against the November election.
- Add the year's scheduled last session day to `data/session_calendar.json` (from the Legislature's
  session calendar), each January, not just in odd years. `check_fresh.py` warns from February if it's missing.
- If a new governor takes office, add them to `GOVERNORS` in states/ny/profile.py (the "In past
  Octobers, the governor usually asked for bills…" line on waiting bills uses only the current
  governor's record).
- Publish the new session's Claude copy (a new artifact) and add its URL to `artifact_urls.json`.

