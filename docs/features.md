# Site features and the owner's decisions about them

Moved from CLAUDE.md (2026-12-02), word for word. Each paragraph: what was built, when, what the owner decided, and the code's names.

- **Fewer yearly chores (2026-10-29):** Virginia's computed session dates and crossover: see states/va/NOTES.md.
  `check_site.py` runs last in publish.yml (daily) and fails the run (GitHub
  emails) when legislators are stale or too few, New Jersey's bill texts are missing, Virginia's date rule stops
  fitting the floor votes, or a state's data stops updating (2026-11-22, `freshness()`: no successful download for 2 days,
  the download failing every run, a live session losing bills since the day before, or, in session only, no new bill
  action for two weeks or more; milder cases are warnings in the run's summary). **Known waits (2026-12-08, the owner;
  Alabama's alaleg.gov):** a state whose source moved or refuses programs while access is asked has
  states/<st>/waiting.json {"since", "until", "notice"}. While it's there and today is no later than "until" (Alabama:
  2027-01-15, before its prefiled bills matter), the page says its notice instead of "the daily update is behind"
  (tracker.html's `staleNotice()`, from `STATE.waiting`, which build_data.py's `state_profile_js()` adds), test/site_check.js
  reports the stale page as a LOOK, and check_site.py lists the stopped download under "Known waits", not Problems, but
  only while the state's download noted a refusal in the last 26 hours (data/<st>/refused.json {"since", "last", "why"},
  written by its fetch.py on each refused run, removed by the first run not refused; state_hash.py ignores it): a crash or
  a job that stops running still fails. After "until" all three fail or warn again, as a reminder. Delete the file when
  access returns. `tools/openstates_check.py` runs after it (2026-11-25, the owner's decision): each live session's newest action and bill count against Open States' (one API request each; a week behind or bills falling against the state's usual ratio fails the run; a session opening next year, prefiled, has no usual ratio: Open States catches up in bursts, 2026-12-17), an early warning of silent failures, not a second source. `tools/contacts_audit.py` runs last (2026-12-01, the owner: "a regular scan to make sure contact info is up-to-date and as complete as possible"; no downloads): each state's newest contacts file against the last audit's snapshot (`.contacts-audit/`, its own Actions cache), member by member: more than 3 members of a state losing a party, email or form, phone, own phone, page, photo or office, or more than max(3, a tenth) gone from the same file, fails the run (South Carolina's redesign lost 17 phones unnoticed, 2026-11-30); a failing state is compared with its old list until fixed, accepted (`gh workflow run publish.yml -f checks=true -f contacts_accept=sc`) or 7 days pass; fewer losses, seat changes and a new session's turnover warn. Losses checked against the legislature's own pages and found to be its change (members who withdrew a phone, photos the legislature never had) go in `EXPLAINED` (state: until a day, why, field: names): listed, not counted (2026-12-17: North Dakota's nine phones, New Hampshire's 41 photos). Its table in the run's summary counts each state's gaps: no phone, only a shared line (a switchboard, message, main or caucus line, or a number 5 or more members share: Arkansas's "House main line", Kentucky's LRC line), no email or form, page, party, photo, office ("n/a" for `CONTACT_GAPS` and Nebraska's parties); who lacks what is the run's contacts-audit artifact. `tools/accuracy_check.py` runs after it (2026-12-02, approved by the owner 2026-12-01, for the January sessions): what the LIVE site's status pieces say about about 8 bills a state (the most starred: stars minus unstars over the last 30 days, read by tools/goatcounter.py, if GOATCOUNTER_TOKEN is set; ones the source or our record shows moving this week; random ones, two in three undecided), against each legislature's own record now, read by tools/accuracy/<st>.py the way the state's download reads it, at its pace or slower (the LegiScan states, DC's and Vermont's lists, Virginia's BILLS.CSV, Connecticut's history file and California's daily zip compare every bill at one read or none); "stale" (their newest real step 2+ days after ours), "different" (stage or outcome disagrees while dates agree), "missing", "not found", "unreachable", "source gap" (Hawaii's mirror has no 2026 pages; Missouri's House at most 3 a day); any different, a starred bill missing, or more than 2 stale in a state fails the run; `KNOWN` holds explained differences, `SKIP` Arizona. Test with `--states "wa ny" --sample 20 --verbose`, `--simulate st:NUM:stage:YYYY-MM-DD`, `CHECK_DATA`. Still by hand: a new governor (`GOVERNORS`) every four years, next January 2030.
- **Search across levels and the chart (2026-12-21, the owner's approved designs; built 2026-12-22):** the front page's
  search names each result by place ("Congress · HR 115", "NYC Council · Int 966", "D.C. Council · B 46", home.html's
  placeLabel()), with All · States · Congress · Cities chips when results span levels (levelF); D.C. sits in the places
  menu's Cities; "Show on the map" only when the results hold states or Congress; on a phone the status takes its own
  line. A search shown on the map has Map | Chart (built 2026-12-22): the chart's bars are the matching bills' sponsors' mix
  (search_site.py's "py", one letter a bill), grouped and ordered as the issue chart (searchChart()); results from cities
  alone say "Show as a chart" and open as the chart only (Chicago's bars are grey: its council is elected without party). The issue chart, on
  the front page and each issue's page: every bar the whole width, showing only the sponsors' mix; Bills and Laws in
  columns; States, Congress and Cities in groups; rows under 10 bills faded; Most bills / Most laws (CSORT); no stripes
  or law badges; the legend "Sponsored by: … Other" (Other explained: committees, the governor's bills, sponsors whose
  party isn't recorded; the panel's "other" follows). Sentences count cities apart: "255 bills in 33 states and 1 city"
  (placesWords()). A state page's search with a bill number whose other words match nothing shows that bill
  (numberFirst(), 2026-12-22: "a9111c vero message").
- **The header's "Your bills" count (2026-12-21, the owner's approved design; built 2026-12-22):** a small gold number on
  "Your bills" in every page's header: starred bills with news since last opened, plus followed legislators' new bills.
  lists_pages/yoursnum.js (YoursNum), put in every page by site_meta.yours_tag() (with the visit counter) and build_data's
  page head. The pages that load the bills save their part in abt:yoursnews ({by: {st: n}, people, t}): a state's page
  its state (yoursNews(), and yoursCount() on each watchlist draw), the front page every place (all: true), Your bills
  every place and the people; the rest show the saved sum. Gone at 0. The header isn't sticky (the owner's choice).
- **Feedback and the returning reader's note (2026-12-22, the owner's words):** statebilltracker.org/feedback/
  (lists_pages/feedback.html, built by build_site.sh) takes a testimonial ("How you use it") or an idea, with an optional
  name, role, state and email and a "may quote this on the site with my name and role" box; it goes to the lists Worker
  (POST /feedback; the honeypot, at most one link, 5 a day from one address, 100 a day in all, the newest 1,000 kept, no
  address stored; test/lists_feedback_check.mjs) and only the owner reads it, in /admin/'s Feedback section. Nothing is
  quoted without the box. `regularNote()` in tracker.html: on the public site, once a browser has come on five days
  (abt:visitdays, the last ten) and opened ten bills (abt:opens), one line under an opened bill: "Glad you keep coming back.
  State Bill Tracker is free and run by one person. Does it help your work? Write a testimonial, share it with a colleague,
  or chip in to keep it running." The share is the page the reader is on (the phone's share sheet, else the link
  copied); it shares supportNote()'s once in 90 days (abt:supportnote). Events regular/shown, testimonial, share, give,
  close. The owner's choice of three asks; "tell us what would make it more useful" is the form's second choice.
- **The statistics checked against themselves (2026-12-22, the owner's yes):** single bills were checked daily
  (accuracy_check), the numbers built from thousands of them weren't: New York City's Timing chart left out 41 and 49 laws
  signed after its terms, and Chicago's committees looked far more open than they were. `tools/stats_check.py`, daily in
  publish.yml, reads the live site: the same laws in Outcomes by session, the Odds and Timing charts and /compare/, and
  every finished session's numbers unchanged since the day before (a converter change breaking old data shows the next
  morning; accept an intended change with `-f stats_accept=<st>`). Its first run: all 53 places agree. `test/place_names.py`
  (check.sh) fails when a place the site builds is missing from the name lists that decide whether its addresses work
  (New York City's bill and member pages answered 404 from its launch to 2026-12-22, tools/bill_worker.py lacking it).
- **Five more checks (2026-12-29, the owner's yes, after "these checks seem very useful"):**
  - *Session openings* (`tools/session_watch.py`, daily in publish.yml): a session that has convened must be the place's
    main page within 3 days (counted from January 1 for one that convenes in December, as the main page follows the
    calendar year: California's December 7). Fails otherwise; notes a session whose first day isn't known, or that opens
    within 21 days and isn't on the site yet. `WATCH_TODAY=2027-01-15` tries another day. Replaces the January list by hand.
  - *Bills past the governor's deadline* (`test/desk_check.py`, in data_check.py; 2027-01-02, the owner's ok): a bill still
    on the desk more than 10 days after the state's own deadline (profile.js's `govDeadline()`), as of its last download:
    a LOOK, a failure at five. A state that posts outcomes late goes in `SLOW` there, with its reason.
  - *Federal laws against Congress.gov's list* (`tools/law_check.py`, daily in publish.yml; 2027-01-02, the owner's ok):
    a bill on that list that isn't a law here, or has another number, fails.
  - *New warnings in the download logs* (`tools/log_warnings.py`, daily in publish.yml; 2027-01-02, the owner's yes): a
    download that can't read something says so in its log and goes on. A new kind of such line fails the run once, if it's
    a crash or in each of the job's last three runs; then the run's summary lists it while it lasts, and it fails again
    after 30 days. Its first reading found Congress's and D.C.'s failures below (docs/data-traps.md).
  - *Who's in office daily in January* (office-check.yml): daily from January 1 to February 15, weekly otherwise.
  - *Links to other sites* (`tools/links_check.py`, links-check.yml, Tuesdays): a sample changing weekly of each place's
    legislature bill pages (the bill page's sameAs) and members' official pages, contact forms and photos (the list part's
    legislators); robots.txt and Crawl-delay obeyed, hosts in parallel. A 404 or a link landing on a front page or a
    not-found page fails; a site refusing programs, an incomplete certificate chain (Illinois: browsers complete it) or no
    answer to GitHub's computers (Georgia, Texas) is one note a site. Its first run (492 links) found Montana's member pages
    moved to legislators.legmt.gov and dead photos in Ohio and Montana; photos.py now replaces a contacts photo that answers
    404 or a web page from the other sources (`dead_own()`, photos.json's "dead").
  - *The shared lists' backup read back* (monthly-checks.yml, the 1st): the newest backup downloaded, decrypted and compared
    with the live lists (`tools/lists_backup.py verify`: every list and invite code unchanged since must match exactly, and
    restore's files hold every key). Counts only.
  - *Domains and email records* (`tools/domains_check.py`, monthly-checks.yml): fails within 60 days of a domain's expiry
    (statebilltracker.org and .com, albanybilltracker.org) or when Resend's DKIM key or the bounce subdomain's SPF or MX is
    missing; notes a missing DMARC record.
- **Moving off Ballotpedia's photos (Pro launch condition, the owner, 2026-12-29):** Ballotpedia allows its photos only in
  "non-commercial settings", so none may be left when Pro launches. A Ballotpedia photo in a state's own member files
  (Open States' records carry them) is now looked past like one photos.py found: official photos, member pages and
  Wikidata first. New sources the same day: Alabama's API `imageUrl` (states/al/contacts.py), Arizona's roster portraits
  (states/az/contacts.py: its member pages ask two minutes between requests), Hawaii's member pages, the New York
  Assembly's headshots, Michigan's Senate caucus pages (photos.py `PAGES`). 146 were left that day; each state's photo
  step prints "Ballotpedia photos left". Still open: New Hampshire's new House (the Legislature's pages show "no photo"),
  West Virginia's and Alabama's new members (not posted yet; Alabama's are looked for at its usual address, photos.py `al_photo()`, since its member list comes from the refused /graphql), Montana (its member site's
  API has a photo field, call not found), Ohio, Oklahoma, Maine, Nevada, Tennessee (robots.txt), the NY Senate (refuses programs).
- **Photos from the states' own data first (2026-12-30, the owner's ok of the review's build order):** so a photo no longer
  depends on Open States' people file: the contacts carry the legislature's own photo in Wyoming (the API's `legPhoto`),
  the Minnesota Senate (`mem_bio_pic`), Maryland (the member pages fetch.py reads), the New York Assembly (its member
  list's headshots) and the Oklahoma Senate (its accessible roster); and photos.py's `PAGES_FIRST` asks the member pages
  of every member in Kansas, Kentucky, Oregon, Vermont and the Texas Senate (monthly, those without a photo first), whose
  photos then win over Open States'. Iowa's stay Open States' links (legis.iowa.gov isn't to be read automatically).
- **Which emails are shown (the owner, 2026-12-30):** an address the legislature itself gives (its feed, file, member
  page or a caucus's own page), or one that two independent copies agree on (Open States' and LegiScan's, an earlier
  session's LegiScan record counting for a returning member in the same seat: seated.agreed() and legiscan_emails());
  otherwise the member's contact form or official page, where a person can read it. The owner: an address that bounces
  tells someone their message didn't get through, which is discouraging. Open States alone is never enough: on
  2026-12-30 its addresses were wrong or unconfirmed for Ohio's senators (contact forms now), Indiana's districts 6 and
  57 (the seat mailbox always), an Oklahoma representative (Alonso-Sandoval; the House's pages now, every member monthly)
  and nine Pennsylvania House Democrats (their caucus's pages now: RepHarkins@pahouse.net, where Open States had
  pharkins@). Where things stood that day: Ohio representatives the seat mailbox (the House's own listing); Oklahoma's
  senators and Pennsylvania's Senate and House Republicans contact forms (Pennsylvania's Senate prints its addresses
  through an anti-collection script: decoding them would need the owner's yes, as Nevada's and North Carolina's got);
  Tennessee 110 of 132 where Open States and LegiScan agree, the 22 new members their capitol.tn.gov page until LegiScan
  lists them (capitol.tn.gov asks programs not to read it; the owner's call with OLIS after Jan 12 could add member
  pages); Rhode Island 111 of 112 until the Legislature's roster after Jan 5; Arizona, Hawaii, Montana, North Carolina
  and Nevada official first, with no Open States fallback; Maine's past years only where the two copies agree.
- **Wikidata and Commons (the owner's decision, 2026-11-22):** query.wikidata.org's robots.txt disallows /sparql and
  commons.wikimedia.org's /w/ (the API), but Wikimedia's User-Agent policy and API rules welcome identified programs; the
  owner chose to use them, gently (one request a second, maxlag, a User-Agent naming statebilltracker.org, no email), for
  governors' photos (tools/governor_photos.py) and legislators' and members-elect's photos missing elsewhere (photos.py's Wikidata fallback;
  credits in photos.json, shown on each photo and in How's "About this data"). The photos themselves (upload.wikimedia.org)
  are allowed. Every other host's robots.txt is still obeyed.
- **Governors' photos (2026-11-22):** states/governor_photos.json, from Wikidata (P18) and Wikimedia Commons thumbnails, by
  tools/governor_photos.py (matched by name and the state's governor's office; a governor-elect by name when only one U.S.
  politician fits; `PICK` settles namesakes, e.g. Wisconsin's David Crowley). publish.yml asks again weekly and when
  legislatures.json names someone new (its own cache, gov_photos/). The build shows the photo of whoever is in office that
  day (`govNow.photo`): the governor's page card and the header's Governor panel; the credit is in How's "About this data".
- **Tabs (2026-11-19):** a state's page has Bills, Watchlist, Statistics and How laws are made. The Weigh in tab is gone
  (the owner's decision): "Find your legislators" (`#whereBox`, `renderMyReps()`, drawn when opened; "Where you live"
  until 2026-11-20; the names link to their pages) follows the party line under the title (`.hdrrow`; its own line on a
  phone), the only place to pick a
  county, town or address (the sidebar keeps only "Hide bills about other places", shown once a county is chosen); each state's weighin.html (how to weigh in, the governor's office, who decides)
  is still put in `#view-act` by the build and moved at startup to the end of How's "Having an impact" (`#impact`). A
  legislator's page keeps `#view-act` as its "Open for comment" tab (`renderOpenNow()`). Statistics opens on "Odds of
  becoming law" (the "How far bills get" bars were dropped). The compact header (2026-11-26, the owner's choice): the
  session menu beside the title, the party line and "Find your legislators" under them, `#notice` under the tabs as one
  grey line; on Statistics and How only the title row and the tabs (`html[data-view]`); on a phone no eyebrow line and a
  Filters button (`#fbtn`) beside the search box instead of the folded sidebar's bar. Statistics' Committees and Timing link to How's Committees and
  calendar, and How's Committees back (`data-gostat`).
- **Saved settings are per state (2026-10-29):** the states share one web address, and a browser keeps one set of saved
  settings per address, so tracker.html prefixes every saved name with `STORE` ("abt:nj:", "abt:va:", and "abt:ny:" since
  2026-11-19; New York kept the plain "abt:" names until then, which made other states' old stars show as New York's in
  Your bills). `adoptShared()` takes a state's own bills, once, from the watchlist, log and stances saved under the plain
  names before this; New York's page moves its own once (`moveNewYork()`: odd-year A and S bills, odd-year sessions'
  settings). Every watchlist scan (`/^abt:([a-z]{2}):watch$/`) needs the state in the name. Site-wide names stay plain:
  abt:follows, abt:lists, abt:memberfollows (legislators followed), abt:all:published, abt:yourbills:*, abt:tabseen, abt:billseen, abt:groupby, abt:listmoving (a list's "Only bills still moving"), abt:listfold, abt:bulkwatch (Add all's Undo, below), abt:issueview, abt:supportnote, abt:visitdays and abt:opens (regularNote(), below), abt:yoursnews (the header count, below), abt:laststate (the
  front page's "Your state" menu: the last state page visited, set by tracker.html and the front page's links),
  abt:did (today's steps already counted as "people/<step>", the readership page's people counts, 2026-12-20), abt:lastvisit (the day of the browser's last visit to any state's page, for the visit counts' first or returning, 2026-12-17; each state's own STORE + "lastvisit" gates its watchlist-size count), abt:wlweek (the week, from Monday Eastern, the whole watchlist's size was last counted as watchlists/week/<size>, the readership page's Watchlists tile, 2026-12-28), abt:signoff (Take action's "Your name and town", for every state), abt:nudge (the first-step prompts' state, below), abt:rules:log (comments on rules open for comment, below), abt:rules:side and abt:rules:why (a rule's side and the reason in its draft, 2026-12-31) and abt:sendwith (how its emails are sent: gmail,
  outlook, yahoo, app). Per state, STORE + "why": Take action's "Why it matters to you", one per bill; never published.
- **First steps for visitors (2026-12-05, the owner approved after a mock; engagement: ~135 visits and 27 bills opened a
  week, but no stars, drafts or follows).** Three quiet prompts, each at the moment it fits, each with a ×, never again
  once acted on or closed (abt:nudge, site-wide: { follow, near, list }: "done" or "no"). (a) `followNudge()`: on the first
  3 bills opened (not in cards or frames) while nothing is starred in any state, a line under the row, "☆ Star this bill
  · See it on your Watchlist when it moves", the row's star lit; any star ends it. **Off since 2026-12-23** (the owner: 205 shown, 3
  stars from it in a month; followNudge() returns nothing). (b) `nearOf()` in `taList()`: the
  decider's own row lit (no extra button), "Write now ›" opening its draft: the governor's desk with a deadline within
  30 days ("She could decide any day. Deadline: about Dec 16."; the owner: a date alone suggests there's time; the
  pronoun is the profile's `govPronoun`, else "The governor could ..."), New York's bills waiting to be called for ("She
  could call for it and decide any day."), a floor vote set within 7
  days ("Vote set for Tue, Dec 9."), a committee agenda within 7 days ("Hearing …", "Committee vote set for …", else "On
  the committee's agenda …"); not once the person has logged an action on the bill. (c) lists_pages/list.html: a
  visitor who didn't make the list and doesn't follow it sees "Follow this list · See when any of these N bills move, in
  Your bills" above its bills (the small Follow link hides meanwhile); gone since 2026-12-08, when the page's top got a real
  Follow button (below). GoatCounter: nudge/follow/shown|starred|dismissed,
  nudge/near/shown/<gov|floor|comm>, nudge/near/clicked/<kind>, nudge/near/dismissed, nudge/list/shown|followed|dismissed;
  compare acted ÷ shown, then act/sent and act/copied.
- **"Email me when it moves" on every bill that can still move (2026-12-30, the owner approved the second mock).** The
  traffic review found no stars and no new email sign-ups in ten days: the emails were offered only on a starred bill's
  panel, Your bills and lists, and nobody stars. Now a bill's own panel (not watchlist cards) has a small link with an
  envelope beside "+ Log an action" in the quiet row (tracker.html's `billMail()`; the owner rejected a rounded button under
  "Next" as too big for a busy page). A click opens the address box under the row (lists_pages/emails.js's `ask()`: the
  address, "Email me", and "When S413 moves, at most one email a day."); a second click closes it. The sign-up carries
  the bill with the starred ones, and once it's in the bill is starred: "★ Starred. Check your email: we sent … a link to
  confirm." (kept in `MAIL_SAID` for the visit, since starring redraws the panel). Signed up already: one click stars it
  (and turns the starred bills' emails on if they were off, `starsOn()`): "★ Starred. You'll get an email when it moves."
  Not on a bill that can't move (`stillAlive()`), nor on a starred bill whose emails are on; it replaced a starred
  bill's "Email me updates". GoatCounter: emails/offer/shown (once a visit), emails/offer/opened, emails/signed up/bill,
  emails/added a bill; readership's Features used. Checked by hand on a local build with the Worker's answers faked (not
  signed up, signed up, emails off, a starred bill, a law, 375px): emails.js offers emails on the public site only.
- **Emails when a session ends and when a bill is filed again (2027-01-01, the owner, of eleven "Died when the session
  ended" entries by number alone: "I'm not sure it's useful").** Bills whose only news is that they died with their
  session are one notice per state's session, each a line with its title (alerts_worker/src/mail.js's `diedNotices()`).
  A followed bill of a session that's over, filed again: "NY A 4716 from last session is back as S 123." only where the
  legislature's own record names the earlier bill (refiled.py's `named_by()`: New York and New Jersey, the profile's
  `PREV_NAMED`; Pennsylvania's "Formerly HB 1934" memos, the record's `named`), else "NY A 4716 from last session may be
  back as S 123." (the old number first in both, the owner), both with the new one's title and lead sponsor. build_data.py's `write_refiled()` writes
  data/refiled.json, only bills filed in the last 55 days (`REFILED_DAYS`, under the 60 the Worker remembers what it
  sent); said once, not to someone following the new one already. test/alerts_check.mjs covers both.
- **Congress (/us/, built 2026-11-16; on the front page's list, not its map)**: see states/us/NOTES.md.
- **The front page's place list (2026-12-20, the owner):** three groups under the map, each with its own heading and
  rule: CONGRESS ("Federal bills"), STATES (the 50) and CITIES (Washington, D.C., and every three-letter place, as New
  York City once live). "D.C. is a city"; Congress and D.C. are off the states' list. build_site.sh fills `#federal`,
  `#states` and `#cities`; the script reads every place's link as `.allst a`. Decided for NYC's going live (not built
  yet): a small white star on New York's tile, the city's name on hover, the click to its page (cities reached on
  phones from the list); not option C's dots and pills, nor city tiles beside Congress.
  Since 2026-12-21 the cities are dots (placeCities()); since 2026-12-22 (the owner: pointing at a city should update
  the panel) each dot shows its place in the side panel like a state's tile: on the party map its mayor and council
  (front_page.py; Chicago's "nonpartisan"), on an issue its bills (issues_site.py now puts New York City and Chicago in
  summary.json's `by` and the totals, as D.C.; not counted as states, and still out of the issue pages' own counts).
  Vehicle bills (2026-11-29, the owner): a record's `rewrite` ([house, day, the earlier version in words]; build_data.py's
  row column 31, tracker.html's `b.rewrite`) marks a bill whose text the second house replaced (H.R. 2347 of the 119th):
  status "Rewritten by the Senate · House votes next" (billfacts.js), the road's "earlier text"/"new text" lanes and "House
  vote on new text" step (`roadPic()`, `rewriteNote()`), asks on "the Senate's new text" (`agreeWhat()`), and "The Senate
  replaced its text" as the top news (`newsWeight()`). data_check FAILs on one not passed by both houses.
  Its sponsors (2026-12-01, the owner): the party count and badge count only the new text's versions (build_data.py's
  `current_vers()`, tracker.html's `nowVers()`); "Who sponsors it" labels each version "(the Senate's new text)" / "(the
  House's original text)", new text first (H.R. 2347's co-sponsors Moore and Meeks backed the small tax bill, not the package).
- **How different the two houses' versions are (2026-12-05, the owner; Congress first, then the states):** a bill passed
  in different versions (`differ`) carries `differHow` ({lv: "small" | "substantial" | "rewrote", add, drop, more, lines};
  build_data.py's `differ_how()`, row column 34 in the list part, tracker.html's `b.dh`). Congress compares the two texts
  (states/us/differ.py: the waiting house's engrossed text against the other's engrossed amendment, from GovInfo, read by
  fetch.py's `differ_texts()`; section by section, parts added and dropped named by their headings, the biggest first;
  H.R. 2317 of the 119th: "substantial", added the Truckee Meadows title, the Federal Land Commission, Washington County,
  Utah, water infrastructure, the Clark County and North Las Vegas conveyances ...; dropped Greenlink West, Incline Village
  fire protection, northern Nevada flood protection, the Sparks conveyances). States (states/differ_level.py, applied in
  build_data.py's `compute()` and data_check): New York, California, Texas, Washington, New Jersey and Illinois from their version
  records (the amendments made between the two passages: one "largely rewritten" is "rewrote", under a tenth of the words
  and no section added or dropped "small"), with those amendments' lines; elsewhere "rewrote" when the history between
  the passages names "an amendment in the nature of a substitute", "strike everything" or a substitute; otherwise no
  level. The page: the row's line "House Sep 14 · Senate's substantial changes Dec 3" ("Senate rewrote it", "Senate's
  small changes"; `differWords()`); "What the Senate changed" under the road with Added / Dropped (`differNote()`); for a
  rewrite or substantial changes, "The Senate's version adds 9 parts (listed above), which the House has never voted on." and
  the members asked to accept or reject it (small changes keep the routine "vote yes on the Senate's version"); the road
  (`roadPic()`'s `asym`): the waiting house's lane goes on to its own "Vote on the Senate's version" step (now, gold) and
  the governor, the other lane's floor curves into it, its name captioned "changed it" / "rewrote it" / "small changes";
  in conference the middle step is "Conference committee, then both houses vote on its version". data_check FAILs on a
  Congress differ bill with no level and LOOKs at each state's levels.
- **Bills rewritten onto another subject ("gut and amend", 2026-12-09, the owner approved after two mocks):** a bill the first
  house passed whose text the second house replaced with something else keeps its stage (where it is in the process), and
  the page says the first house's vote was on an earlier version. North Carolina's H565 of 2025 passed the House 110-1 as
  "Check Yes, Save Lives" (organ donation on tax returns); the Senate Health Care Committee's substitute of Jun 3, 2026 made
  it "Limit Use of AI Medicaid/Commercial Insurance", and the page showed the 110-1 as a vote on the AI bill. The record's
  `rewrite` (Congress's vehicle bills' field, above) gets two more fields: [the house, the day, the earlier version in words,
  the committee ("" on the floor), the earlier version's official name] (row column 31; tracker.html's `b.rewrite.by`,
  `.about`, `.newVer` false). Found by states/rewrites.py's `differs()` (no content word in common, shortened words and
  initials counting as the same) in North Carolina (each roll call's title against the title now, after the other house's
  committee substitute), California (the version in force at the first house's passage against the other house's
  amended versions; "Budget Act of" spot bills left out and counted) and Illinois (a later amendment of the other house
  replacing everything after the enacting clause whose synopsis names none of the earlier version's Acts). The page: the
  status "Passed the House; rewritten in the Senate" (billfacts.js) and "Rewritten Jun 3, 2026" under it (a watchlist card:
  "Rewritten in the Senate · Jun 3, 2026"); under the road one line, "Rewritten in the Senate: the House vote was on an
  earlier version, “Check Yes, Save Lives.”", and the fold "More about the rewrite" with "The Senate Health Care Committee
  replaced this bill's text on Jun 3, 2026. The House had passed it in April 2025 as “Check Yes, Save Lives.” The House
  hasn't voted on the new text." (the dotted words explain it, "Often called gut and amend"; `rewriteNote()`); the road's
  lanes "earlier text"/"new text" and a "House vote on new text" step after the Senate's floor; the Next block's "If the
  Senate passes the new text, it goes back to the House for a vote on it."; History's "Passed the House (earlier text) ·
  110–1" and the step "The Senate Health Care Committee replaced its text"; a legislator's line "You voted for it when the
  House passed it in April; the Senate has since replaced its text."; the news "The Senate replaced its text". Topics come
  from the new text only (the committees from the rewrite on and the title: NC's keyword list keeps every edition's).
  data_check FAILs on a `rewrite` below stage 2 or on a bill the first house hadn't passed, and on a law with no floor vote
  on or after the rewrite; it LOOKs at changes of subject not marked (the converters' `subjectWas`). Illinois's short description
  never changes, so a rewritten bill's title there is its new subject from the synopsis ("End-of-Life Options for
  Terminally Ill Patients Act" for SB 1950, filed as "Sanitary Food Preparation"; a bill about several things keeps its
  short title, "Revenue-Various"), the short title kept as the rewrite's
  sixth field, searched and said in the fold ("Its official short title is still ..."): states/il/NOTES.md.
- **National issues (built 2026-11-15):** the same subjects across states, eighty-two of them (2026-12-14): data centers, PFAS, AI, children
  online, phones in schools, housing supply, minimum wage, right to repair, sports betting, prescription drug costs (the
  first ten, chosen in notes/issues-draft.md with the owner's answers), and abortion, firearms, school vouchers and
  education savings accounts, voting and elections, immigration (named "Immigration enforcement" until 2026-11-17; the id
  is still "immigration"), rent and tenants, property tax relief, transgender people, diversity, equity and inclusion,
  cannabis (the second ten, added the same day), and data privacy, campaign finance, redistricting, paid family and sick
  leave, child care, IVF and fertility, fluoride in drinking water, nuclear energy, wildfire, noncompete agreements (the
  third ten, 2026-11-17, after the owner's answers on the second ten), and short-term rentals, water rights and supply,
  psychedelics, crypto ATMs, Medicaid work requirements, daylight saving time (group "", shown under "Other"), book
  removals in schools and libraries, medical debt, police accountability, death penalty (the fourth ten, the same day),
  and vaccines and public health powers, unions and collective bargaining, ballot initiatives, ranked-choice voting
  (nearly all ranked-choice and about two thirds of initiative bills also match voting), energy costs and utility
  rates, climate and clean energy, ESG investing and boycott laws, religion in public schools, child labor, protest and
  assembly laws, and kratom (the fifth ten plus one, the same day), and health insurance coverage, sexual assault and
  domestic violence (the sixth batch, with PFAS's "Sludge on farmland" filter and Voting's "Presidential electors and
  popular vote"), and homelessness and camping bans, income tax cuts (now income tax rates), homeowners insurance, bail and pretrial release, drug
  penalties and overdoses, contraception, mental health and 988, food additives and dyes, school meals, plastics and
  packaging, heat protections for workers, same-sex marriage (the seventh batch, the same day), and the National Popular Vote compact (2026-11-26, the owner: joining, leaving or repealing it, and amendments adopting it; presidential electors in general stay in Voting's filter; Minnesota's 2023 omnibus, HF 1830, is in `OVERRIDES`). **Earthquakes** (2026-12-03, the owner's watchlist for her earthquake readers): seismic safety and retrofits, building codes' seismic rules, early warning, earthquake insurance and mitigation, tsunamis, fault zones and hazard maps, and quakes set off by injection wells, fracking, geothermal and carbon storage (only where the bill names the quakes); filters "Buildings and retrofits", "Early warning and monitoring", "Insurance", "Quakes set off by wells", "Tsunamis", "Faults and hazard maps". **Volcanoes** and **Landslides** are their own issues (the owner's choice the same day: eruptions, lava-zone insurance and relief, vog and ash, volcano monitoring; landslides, mudslides and debris flows, rockfall, unstable slopes), both small (mostly Hawaii and Congress; Pennsylvania, California, Tennessee, New Jersey and Congress). Left out of Earthquakes: oil and gas "seismic surveys" and offshore seismic testing, "a seismic shift", and earthquakes named in a list of disasters (issues.py's `QUAKE` and `SLIDE`); the checks are in notes/issues-check.md. **Natural hazards** (2026-12-03, the owner): a group of its own after
  Environment and energy, holding Earthquakes, Volcanoes, Landslides, Wildfire and (2026-12-06) **Flooding and sea-level
  rise** (the owner): floods and flood insurance (the NFIP, private flood insurance, telling buyers and renters about flood
  risk), floodplain maps and building in floodplains, levees, dams and dam safety, stormwater and green infrastructure,
  buyouts and relocation, flood warning and stream gauges, sea-level rise, coastal erosion and storm surge, hurricanes when
  the bill speaks of their flooding, and resilience funds aimed at flooding; filters "Flood insurance and disclosure",
  "Floodplains and maps", "Levees, dams and stormwater", "Buyouts and relocation", "Sea-level rise and coasts", "Warning and
  gauges" and "Projects, funds and relief" (added for the many flood-control projects, funds and relief bills the others
  missed). Left out: a flood named in a list of disasters or a metaphor (issues.py's `FLOOD`), stormwater as water
  pollution or only who pays a stormwater fee and how it's billed (`STORMWATER`, `NOT_STORMWATER`), "coastal" outside the
  coastal-hazard phrases (fisheries, tourism, offshore drilling's "coastal protection"), bills that only extend the NFIP
  (as on Homeowners insurance); "What it does" never puts a bill on it alone (the title and summary must name the
  subject: districts, permits and budget bills name flood control among a dozen things). Checks in notes/issues-check.md.
  **Bills for one place on the natural hazards (2026-12-14, the owner: for earthquakes, bills about one city can
  matter):** on Earthquakes, Volcanoes, Landslides, Flooding and Wildfire (issues.py's `PLACES`) the bills for one city
  or county (narrow "place") are kept, under a filter "One place" (`PLACE_FILTER`, a filter with no words: build_data.py's
  `issue_inputs()` keeps their rows apart in "place", not counted in "total"; `issue_matches()` drops them from every
  other issue and gives them the filter); the page's footer says so. Every other issue still leaves them out. Only 14
  states mark bills for one place (MN, NC, GA, AL, LA, MS, TN, FL, RI, SC, DC, VT, ME, DE), none of them earthquake
  states, so it adds no earthquake bills today: about 42 flooding bills over all years (Minnesota's flood-mitigation
  bonding bills for one city, Louisiana's levee districts) and 1 wildfire bill (notes/issues-check.md). To undo for an
  issue, take it out of `PLACES`. **Carbon capture and storage** and **Oil
  and gas drilling and fracking** (2026-12-03, the owner, after deciding wells and carbon storage bills that don't mention
  quakes stay off Earthquakes): CO2 capture, CO2 pipelines (Iowa's "hazardous liquid pipelines" with eminent domain),
  Class VI wells and primacy, pore space, liability and stewardship, direct air capture, but not carbon kept in soil,
  forests or farms (`NOT_NATURE`); and fracking, setbacks and bans, permits, spacing and pooling, wastewater and disposal
  wells, orphaned wells and plugging, methane and flaring, offshore drilling and induced quakes, but not oil and gas taxes
  and their revenue (except breaks for stripper and idle wells), pipelines, royalties or gas utility rates. Groups (`GROUPS`) include
  "Drugs" (cannabis, psychedelics, kratom, overdoses). Each issue may have `words`, a few extra terms for the front page's search (not used for matching).
  **Taxes** (2026-12-03, the owner: the group had only income tax cuts and property tax relief): eight more, **Sales tax
  on groceries**, **Taxes on tips and overtime**, **Taxes on Social Security and retirement income**, **Child and earned
  income tax credits**, **Gas taxes and electric vehicle fees** (filters "Gas and diesel taxes", "Electric vehicle fees
  and mileage charges"), **Film and TV tax credits**, **Estate and inheritance taxes**, and **Tobacco, vaping and
  alcohol taxes** (filters "Tobacco and vaping", "Alcohol"). Left out: other business incentives (too many kinds to read
  as one subject; data centers' exemptions stay on Data centers), sales tax in general (exemptions for hundreds of
  things), and tax rebate checks (few, and mostly property tax rebates, already on Property tax relief). Child and
  dependent care credits stay on Child care; tips and retirement income stay off Income tax rates (`NOT_TAXITEM`). **Income
  tax rates** (id `incometax`, named "Income tax cuts" until 2026-12-04, the owner): bills that raise rates too, new top
  brackets and surtaxes on high incomes (Massachusetts's Fair Share tax, Hawaii's, Vermont's and Virginia's new brackets,
  Congress's millionaires' surtax), with filters "Cuts", "Increases", "Elimination" and "Flat tax"; wealth taxes on net
  worth and local income tax surcharges are left out. The checks are in notes/issues-check.md.
  **College costs and student debt** (id `collegecost`) and **Colleges: oversight, speech and campus life** (id
  `colleges`), both in Education (drafted 2026-12-14 with the owner's approval; not shown until she sees the counts). College
  costs: tuition and fees (caps, freezes, waivers, in-state rates), free community college and promise programs, state aid
  and scholarships for college, student loans and forgiveness, textbooks, 529 savings; professional loan-repayment programs
  (doctors, nurses, teachers, lawyers in rural or public service) count, under "Student loans". K-12 private-school
  scholarships and accounts stay on Vouchers (`NOT_K12AID`, `NOT_K12SCHOL`: by name, Invest in Kids, Georgia Promise,
  West Virginia's Hope Scholarship ...), as do early learning and child care "scholarships". Filters "Tuition", "Financial aid
  and scholarships", "Free community college", "Student loans", "Textbooks", "College savings". Colleges: tenure and faculty
  (adjuncts too), campus free speech, accreditation, governing boards' membership and powers, for-profit colleges, foreign
  gifts and the endowment tax, admissions, college athletes' NIL pay and agents, hazing (bills that don't say where count;
  those for middle and high schools alone don't), campus sexual assault and Title IX, campus safety and police, antisemitism
  and bias on campus, closures and mergers, funding formulas and a college's buildings (the owner, 2026-12-14: not money to
  one college for a program, positions or research), and (the owner, the same day) a "Students" filter: hunger and food
  pantries, student housing, mental health, pregnant and parenting students, disability services, transfer credit and
  dual enrollment; "What it does"
  never puts a bill on it alone (`"body": 0`: boards and universities are named in passing everywhere), its opening still
  does. Left out: budget bills (by their titles, both issues' `"budget": False`: California's budget trailer bills, New
  York's budget bills ...; issues.py's `BUDGET`) and a university's yearly operating appropriation (Illinois's "ordinary and contingent
  expenses", Arkansas's), money to one college for a program, positions, research, a registry or a clinic, who may play on
  women's teams (on Transgender people: `NOT_SPORTSEX`), and campus police pay and pensions. DEI on campus stays on DEI and in-state tuition for
  undocumented students on Immigration; a bill can be on both, and each page links its neighbours (`RELATED`: college
  costs to Colleges and Immigration, Colleges to College costs, DEI and Sexual assault). Checks in notes/issues-check.md.
  **Feeds (2026-12-01, the owner: issues only, not free-text searches; the full "follow" design waits on a mock):** RSS
  per issue, /issues/<id>/feed.xml (a file: the newest 200 bills of the states' current and next sessions, Congress left
  out) and /issues/<id>/<st>.xml (us.xml for Congress; made on request by the Function, lists_pages/bill_worker.js's
  `stateFeed()`, from the issue's by-state.txt, since about 2,650 issue-state files would pass Cloudflare Pages' 20,000
  files with the site at 17,269), newest first by the day each bill was introduced (build_data.py's issues files'
  `first`; until a state's next build, its last action's day), one item per bill (guid state:session:number, link
  /<st>/bill/<session>/<NUM>, status words, sponsors' party). issues_site.py's `feeds()` and `feed_box()` (each issue
  page's folded "Get new bills by RSS", with a state menu and Copy, and a `<link rel="alternate">`).
  **Following an issue (2026-12-01, the owner approved the mock):** "Follow this issue in [place ▾]" beside each issue
  page's title (lists_pages/issuefollow.js and .css, put in by issues_site.py; the place defaults to the state picked on
  the map, else abt:laststate, else "every state"; Congress is a place), and Your bills' **Issues** tab (/your-bills/#issues,
  shown once an issue is followed): a row per issue ("3 new" as a badge until opened: bills new on it and bills that
  became law since, one count, each marked New in the list), opening in place to "N bills in current sessions": every
  bill recent.json lists for the place followed (the same N; it was "See all N bills", which went to the issue page's All
  years, many more: the owner, 2026-12-04), as the Starred tab's rows (onelist.js, each with its star, each opening in
  place with the full card drawn as the person's own, `mine`, so it has "Lists" and the action log as Starred's). One menu
  orders it: Latest action (default; the New bills first, then by last action), Furthest along (stage, then last
  action), By state (a heading per state, its first 3 and "Show N more" under each). New stays first only in Latest
  action. recent.json carries each bill's last action's day and stage (write_recent()), so ordering needs no downloads;
  only the rows shown load their status pieces (about 11 KB each), 10 at a time ("Show 10 more"). Then "Map and older
  years" (the issue page) and Unfollow. (embed.js also reads an open card's height from its frame twice a second: the
  frame's own size messages could stall, leaving a card cut short or a tall blank under it.) "New" = newly on the issue: keys (st:session:num) not seen
  when it was last opened, so bills amended into it or brought by a late download count. No "Not for me" (the list empties
  itself), no sync between devices. Kept in localStorage `abt:issuefollows` ({id: {name, st, since, seen, known, laws}};
  not abt:follows, the followed shared lists). Data: /issues/<id>/recent.json (issues_site.py's `write_recent()`: {st:
  [[session, number, introduced, became law]]}, each state's current and next sessions; Firearms about 27 KB, 5 KB gzipped
  with 20 states), never bills.json. Later the same follows drive phone notifications. A row whose title doesn't name the
  issue says why it's there, under it in grey (three lines; on a phone all of it): the passage that matched, as the issue page's row
  (issues_site.py's `why_shown()`, written into recent.json as each row's 8th item; watchrows.js's `why`, a <p
  class="wr-why"> outside the row's button; 2026-12-06: HR 1849 "Disaster Mitigation and Tax Parity Act of 2025" shows
  its passage, "Earthquake Resilience Act" nothing). Only there: the person's own lists hold bills they chose.
  **Several places (2026-12-14, the owner):** a follow covers every state, one place, or any set of places. `st` in
  abt:issuefollows is "" (every state), a code (one place: still a string, so older follows read the same) or a sorted
  list of codes; issuefollow.js's `places()` reads all three, `norm()` writes them, `label()` names them: "Every state",
  "New York", "New York, California", "4 states" ("places" when Congress is one; the names in the button's title). The
  place is a button (dotted underline, ▾) that opens a checklist in place (`pickerHtml()`, issuefollow.css's .ipk, which
  build_site.sh adds to the shared styles): "Every state", then every place in columns with its bills on the issue in
  current sessions (counts from recent.json, already read), and Done. Each tick applies at once (`pick()`: Every state
  clears the others; unticking the last place goes back to Every state, never none). Changing an existing follow's places
  (`place()`) marks the bills already in the places added as known, so they aren't "new", and keeps what was new in the
  places kept. On the issue page the checklist opens under "in [every state ▾]" over the page (in the flow on a phone);
  places picked there before following are what Follow uses (the map's pick no longer changes it then). On Your bills the
  rows are one grid with each row a subgrid (`#fiList`): name, place, count, so the places line up in one column; the
  place button lies over the row's head in its empty place column, opening the checklist under the row (the open list
  of bills is drawn again); on a phone the place sits under the name. Only the Issues tab's rows: the Legislators tab
  keeps its own. **"Follow another issue"** (the owner wasn't sure she could pick a state from it) opens a line under the
  list: an issue menu (the issues not yet followed, by group: ISSUE_LIST, written in by build_site.sh from issues.py),
  "in [Every state ▾]" with the same checklist, and Follow; then "See every issue, with its map" (/issues/). Chosen over
  sending people to /issues/ and its pages: the issue and the places are picked where the follows are, in one step,
  with the same control the rows use. GoatCounter events: issue/followed/several places, issue/places changed,
  your-bills/issue places opened/changed, your-bills/follow another issue, your-bills/followed an issue/<scope>.
  No other reader: the alerts Worker doesn't read issue follows (only stars, lists and legislators).
  **Following a legislator (2026-12-12, the owner: yes, built the same day):** "Follow" on each member's page, under their
  contact details (tracker.html's `followHtml()` in `renderPerson()`, the current session's page only, public site only:
  `ROOT`; "Following ✓" once followed, pressed again it unfollows; "Their new bills show in Your bills" beside it then), and
  on Your bills a **Legislators** list in the column (/your-bills/#legislators, shown once someone is followed), drawn as the
  Issues tab: a row per member ("Sen. Zellnor Myrie", the state, "3 new" as a badge until opened), each named under
  "Legislators" in the column, opening in place to "N bills in the current session": the bills they sponsor (prime
  sponsor: each version's sponsor, as the rows' sponsor line; not co-sponsors, not votes) in the state's live sessions
  (current and prefiled), as Starred's rows (onelist.js, `mine`), Latest action (New first) or Furthest along, 10 at a time;
  then "Sen. Myrie's page" and Unfollow. "New" = a bill introduced since the row was last opened (or newly theirs) or one
  whose last action is newer than it was then. Every state, DC and Congress. Kept in localStorage `abt:memberfollows`
  ({"st:slug": {st, slug, house, name, title, since, seen, known: {"st:session:num": last action's day}}}; site-wide).
  Data: no Function calls: each live session's member pieces, data/v/<session>.<hash>.m<k>.json (build_data.py's
  `write_members()`, about 12 KB gzipped each; their hashes in data/status.json's "m" for the session), {last name:
  [[slug, house, name, title, [[number, last action's day, stage]]]]}, a member in piece FNV(last name) % n, every sitting
  member listed with or without bills. A follow is found by last name, then the whole name (the same house first), else
  the same page address with the same first letter (lists_pages/memberfollow.js's `lookUp()`), so it survives a new
  member taking a shared last name's address or a member moving to the other house in January 2027; their address, house
  and title are updated as found. A member found in no live session shows "Not in office now". Signed up for emails: their
  bills are in the same email (notes/email-alerts.md).
  **What they did lately, and news in the header (2026-12-20, the owner):** an opened follow's card starts with a line on
  the last 7 days (yourbills.html's `recentLine()`, from each bill's last action's day and stage): a governor's "Last 7
  days: 178 became law, 141 vetoed · 1 on the desk now", a legislator's "Last 7 days: 6 of their bills had a step, 2
  became law" (or "No action on their bills in the last 7 days"), with "<name>'s page ›" beside it (it was only at the
  card's foot, under every bill); the session's total is the smaller line below. Every state page's header link reads
  "Your bills <N new>" (tracker.html's `yoursNews()`, after the list is drawn): the news of every follow
  (MemberFollow.news()) and of the state's own starred bills; other states' starred bills aren't fetched there.
  **Following a governor (2026-12-14, the owner: "No follow for Hochul?"):** Follow on the governor's page card
  (/<st>/governor/, Congress's President at /us/president/, DC's Mayor; tracker.html's `followGov()` in `renderGovCard()`,
  public site only) and on the governor's card on /your-legislators/, as a legislator's; a row on Your bills' Legislators
  tab ("Gov. Kathy Hochul", the list's heading then "People you follow"), opening to "N bills sent to the governor in the
  current session": the bills that reached their desk (on it, stage 4) and their decisions since taking office (became
  law, stage 5; vetoed, 6), not laws sent to the voters instead; ordered by Latest action or On the desk first; New = a bill
  newly sent, or one with a newer last action (a decision). Same store, `abt:memberfollows`, as house "G" with the page's
  folder as the slug and the last name in the id ("ny:governor:hochul"); data: the governor is one more entry in each live
  session's member pieces, [GOV_SLUG, "G", full name, "Gov."/"President"/"Mayor", [[number, last action's day, stage]]]
  (build_data.py's `write_members()`; no new files). Found only by the full name (legislatures.json's governor, as the
  page's), never the slug, so when the office changes hands the follow shows "Not in office now", as a member who left,
  and the new governor's Follow is a new follow; a legislator's follow never turns into the governor's entry. Emails
  (alerts_worker): "ny|G|governor|Kathy Hochul"; a bill newly sent is "Sent to Gov. Kathy Hochul: NY S 120" (subject "A
  bill was sent to Gov. …"), its decision then comes as a step of a bill followed (the follows view takes in member_bills),
  never "By Gov. …"; settings say "Bills sent to Gov. Kathy Hochul".
  **Your legislators (2026-12-13, the owner: "one that shows both state and federal", "will need to be able to handle
  different years"):** the Legislators tab on Your bills is always there and opens with a "Your legislators" box: the
  visitor's state (the governor, their state senator and lower-house member, several where a district elects several),
  then Congress (their two senators and representative), "Sen. Lea Webb (D)", each a link to their page; "Tompkins County,
  New York · change". "Your legislators" is in the site links at the top of every page (tracker.html's `#siteNav`,
  build_data.py's `github_page()`, home.html, the bill pages' bill_worker.js), going to /your-bills/#legislators. Where
  the visitor lives: one address, looked up there or in any state page's "Find your legislators", fills both the state
  and Congress (lists_pages/home.js, in both page scripts; localStorage `abt:home`: the state, its FIPS code, the county's
  name and each map's districts as the Census names them, never the address; looking one up clears districts picked by
  hand earlier on that state's page and Congress's, `abt:<st>:reps`, and a pick made afterwards on a page wins there).
  Without an address, a state page's own choice (its county, town or districts) and Congress's are read as before;
  Congress's choice of a state alone gives the senators ("Your representative: look up your address"). Names: each
  state's data/seats.json (build_data.py's `write_seats()`, the current session's members by district, the governor, the
  counties' largest districts, the district names, members-elect), not people.json (that is page templates). **Years:**
  the lookup asks the Census geocoder for four vintages at once, each a set of maps (checked 2026-12-13): Current_Current
  (the 2026 state legislative districts and the 120th Congress's), ACS2025 (2024's, the 119th's), ACS2023 (2022's, the
  118th's), ACS2021 (2018's, the 116th's, which the 117th kept), kept as `d` by the first session elected on them
  (`Home.period()`: 2027, 2025, 2023, 2019). Each session's page uses its own maps (`homeReps()` in `myReps()`), so a past
  session's header reads "Your legislators in 2023–24: …" (an earlier session has no member list: each sponsor's district
  comes from the bill records, build_data.py's `sponsorDistricts`, so only where the records carry it, New York's do;
  checked for an Ithaca address: 2019–20 Sen. Thomas F. O'Mara and Asm. Barbara Lifton on the 2018 maps, 2023–24 Sen.
  Lea Webb and Asm. Anna Kelles), the people who held the visitor's districts then, each a link
  to that session's page with only their bills (`?who=`, `repA()`), and opening it says where to change the place. Until
  2026-12-13 the lookup used only Current_Current, so the current session's page already read the 2026 maps (wrong
  wherever a district's lines changed for 2026, as several states' congressional maps did); it now uses ACS2025 for the
  2025–26 sessions. **Members-elect** (until the next session's first day, `seats.json`'s "e" from
  next_session.py's `member_lists()`, whose rows now carry the district, "d"): the seats that change hands, in the next
  maps' districts, "From Jan 6, 2027: Sen.-elect Jane Doe (D)", on Your bills and after the state page header's names
  (`electLine()`); a governor-elect too, on Your bills. What it can't do: a county alone keeps the county's largest
  district in every year (no per-year county maps); New Hampshire's floterial districts and at-large members (DC's
  Council) aren't in seats.json's districts, so Your bills shows the base district's members only (the state's page still
  shows them); sessions before 2019 (New Jersey's 2018) use the 2018 maps; a members-elect row with no district number
  (a named district the list doesn't number) is left out. Also fixed the same day: "Find your legislators" vanished from
  the header after it was moved into a bill's row ("Find yours ›") and the bill was closed or drawn again (the owner's
  Congress page): the box is now kept (`WHERE_EL`) and goes back when its bill closes or its row is gone (`lostWhere()`).
  **Its own page, /your-legislators/ (2026-12-13, the owner: "I thought this would take me to a clean page with my actual
  legislators"; Your bills' box had shown New Jersey's, picked there once to try something, and its names ran off the
  edge):** lists_pages/yourlegislators.html, built by build_site.sh with the list pages, out of the sitemap. A title, one
  line "Tompkins County, New York · change" (change: an address lookup, or a state and county), then the home state's
  cards (the governor, the state senator, the lower-house member) and Congress's (the two senators, the representative):
  a photo or initials, the name linking to their page, the office in words and the district ("State Senator · District
  52", "U.S. Representative · New York's 19th District"), the party in words, phone (tap to call) and email (else the
  contact form), and Follow (memberfollow.js); members-elect as cards marked "Takes office Jan 6, 2027". Shared logic:
  lists_pages/yourlegs.js (`YourLegs.load()`). seats.json's members now carry photo, phone, email, form and the
  district's words, its "w" the offices in words and "g" the governor's photo (`office_words()`, `seat_label()`).
  **One home state:** the last address looked up, or a place chosen on this page (`abt:home`); else the state of the
  senators chosen on Congress's page (`abt:us:reps`); else the state whose page had a place chosen most recently
  (`abt:<st>:picked`, written by the state pages' county and district picks). Congress's choice counts only when it is
  the home state's. All "Your legislators" links go here; Your bills' Legislators tab keeps one line, "Your legislators:
  Gov. Kathy Hochul, Sen. Lea Webb, … · See them all ›", above the legislators followed.
  Each one's scope, the checks, the owner's answers
  and open questions are in notes/issues-check.md. `issues.py` holds each issue's rules (patterns that must appear within
  400 characters of each other, exclusions, filters such as AI's "Chatbots"); a match in the title or summary counts, one
  only in a long "What it does" needs two mentions (budget bills name subjects in passing), or as many as the issue's
  `"body"` says (`0`: the title or summary must name it; homelessness, income tax rates, bail, assault, plastics); for those
  issues the opening of "What it does" (`lead()`) counts like the summary, except school meals (`"lead": False`). A large
  bill (budget, omnibus) also counts when one of its sections creates or changes the issue's program (2026-11-25, the
  owner: H.R. 1 of 2025's tax-credit scholarships, Sec. 70411, on School vouchers): `part_issues()`, a section's opening
  matching the issue with a change verb (`CHANGE`) and not money or riders (`FUNDS_ONLY`); sections are Congress's full CRS
  summary ("(Sec. N)" paragraphs, records' `sections`) or a long "What it does" marked off in sections, "Section N." or
  "(Sec. N)" (`sections()`: Kansas, Missouri, Delaware, some New Jersey; most states' summaries are short or unmarked);
  `"sections": False` keeps an issue out (voting: its patterns trip on short passages); the issue lists say "One part of a larger bill" (issues bills' last column); `OVERRIDES` (empty)
  is for what the rule still misses, each with its reason. Under a title that doesn't name the issue, the issue lists
  (issue pages, the front page's panel) show the passage that put the bill on it (2026-12-02, the owner: `issues.where()`,
  `excerpt()`: the sentence, clause, list item or line holding the match, about 240 characters, cut at words around the
  match with "…"; a part of a larger bill, its section's opening), not the summary's opening (Louisiana's SB 425 of 2026,
  on Immigration for its digest's "(5) Knowingly releases a person ... U.S. Immigration and Customs Enforcement").
  Minimum wage is only bills
  that set or change one (the owner's decision). Each state's build writes data/issues_<session>.json
  (`write_issues()` in build_data.py; local and placeholder bills left out); `issues_site.py`, run by build_site.sh
  after the states, builds /issues/ and /issues/<id>/ (a table by state, every bill linked to its state's page, filters)
  and issues/summary.json (each issue's counts by state). **Since 2026-12-13 (the owner):** an issue's page no longer
  holds its list of every bill by state: that is /issues/<id>/list.html, which the page reads once open and then runs its
  scripts (the voting page was 21 MB, firearms 20, sexual assault 17: past the 15 MB a search engine reads of a page; left
  out of the sitemap); each map square, table row and state heading links that state's own page, /issues/<id>/<st>/
  (Congress: us/), for the places with bills on the issue (about 3,760): "Sexual assault and domestic violence in New
  York", titled "New York bills on sexual assault and domestic violence", the same bar and views (This session, Laws
  passed, All years) with that state's bills in the page itself, its own sentence of counts (`one_facts()`), "Follow this
  issue" set to it, the state's card in link previews, "← All states" and the other places with bills (issue_page()'s
  `one`; the map, the chart and the table out of sight). The front page's map has a "Show" menu: party control, or an
  issue, which shades each state by its bills on it (none, 1-4, 5-14, 15 or more; a gold mark where one became law) and
  links each square to the state's bills on the issue page (the owner's choice 2026-11-15: no issue cards on the front
  page), with a Year menu: counts are by calendar year (last year, this year, and next year's prefiled bills once any
  state lists them; a bill counts in the year it was introduced, its session's first year at the earliest, and if it
  became law in that year too), each square showing the number that became law (the owner's choice: a number, not a
  dot; "became law", not "signed", since many aren't signed); `#issue=ai&year=2027` in the address picks one. Each
  state's build writes data/issues_<session>.json for every session it shows. **Earlier years (2026-11-29):** also one for
  each light session (`write_light_issues()`; states/LIGHT.md): matched on titles and the file's 600-character summaries,
  each bill linking to the legislature's own page (`STATE.billUrl(num, session)`, lists_pages/billurls.js; none where that
  isn't the bill's page for that session), no star. **One range (2026-11-29, the owner, replacing that day's "Earlier"
  menu and "Since 2023" button):** every year from 2015 (issues_site.py's `EARLIEST`) through next year's prefiled bills is
  one list, `years`; the default is "All years" (each bill once, counted together on the map, the counts line "In
  2015–2027, ...", the panel and the table), the issue's main page (index.html; one year is All years showing it on the same page, #all-2025, since 2026-12-05,
  below), and one year menu picks it or a year, newest first ("All years ▾", the same on the
  issue pages and the front page, one line at 375px; since 2026-11-29 party control uses the same menu, its years newest
  first, this year the default). An issue
  picked from party control opens on All years; `#issue=ai` is All years, `#issue=ai&year=2017` one year. The years most
  states have only from the older records (`thin`: before the first year 90% of states have in full, 2015–2022) are said
  so quietly: in the chart their bills' part of each bar is striped (each party's part, `barParts()`; the key "2015–2022:
  fewer states, and only bill titles and short summaries, so more bills are missed"); a single such year keeps the map's
  "no data" hatching and its line "2015: data from N of 51 states, M of them only titles and short summaries"; All years
  says "N states have fewer years of data here" with the states and their years as the words' tip (`year_spans()`; each
  tile's tip and the table's Years column too). The issue pages take every light session, past a gap too
  (`load_light(skip=...)`: Colorado's light history ends with 2022 and its pages begin with 2024); Statistics keeps the
  unbroken run. Data: summary.json (in the front page) holds All years (its counts also carry the older records' share by
  party, for the stripes) and the recent years; the thin years one at a time are in issues/summary-early.json (about 35 KB
  gzipped), fetched when one is chosen. Each issue's bills.json is {state: [rows]}, each bill once with the years it counts
  in and its law's year (`panel_row()`), fetched when the panel needs it (a state pointed at, the party menu, or starred
  bills in this browser). The issues index (since 2026-12-30: "Issues by year and place" below; before, 2026-12-03, the owner's choice, "option 4"): each group a soft tinted tile with its name as a heading (three across, one on a phone), its issues plain links to this year's page, no counts on the page; an issue's counts this year ("2026: 216 bills · 20 laws") show on hover or keyboard focus in a small tip card just above its name, over the row above, never the name, so nothing moves; a touch just opens the page. "Find an issue" narrows the names and hides empty tiles. No year row for now ("All years" may return when older years are added, notes/todo.md 10a). The front page's controls (2026-11-15, the owner's
  choices): the year menu first (for party control, this year is now, next year the reported 2026 election results, and
  earlier years states/party_history.json's, 2015-2025: NCSL's yearly partisan composition tables, one near each year's
  March 1, cross-checked with Ballotpedia's trifecta table (1,615 of 1,617 agree); coalitions shown by who ran the chamber;
  corrections and rules in party_history.py). **The owner's decision, 2026-11-29:** NCSL's robots.txt bars ClaudeBot, and
  these tables were read anyway (a few public PDFs, once, slowly); she judged that fine (public data; the block is about
  traffic) and the data is kept. Don't take this as leave for other blocked sites: ask her each time. Then the Show menu. A chamber where no party holds more than half the seats is the largest party's when the
  member list's presiding officer (contacts' "leaders") is one of its members (balance.py; Maine's House, 75-73-3 under
  Speaker Fecteau, 2026-11-29); a tie stays split. Party control colors
  each state: red or blue when one party holds the governor and both houses (darker with a supermajority in both),
  purple when split, grey for Nebraska; states not on the site are outlined. With an issue shown, a panel beside the
  map (below it on a phone) lists the bills of the state pointed at, or clicked to keep it open
  (issues/<id>/bills.json, from issues_site.py). The panel's top line is the issue's own (2026-12-05, the owner):
  its name, a Follow button (issuefollow.js's `IssueFollow`, every state, the same follow as the issue page's and Your
  bills' Issues tab; "✓ Following" unfollows) and "Open its page ›"; home.html's `issueLine()`, drawn only when the
  issue changes so pointing at states keeps the button's focus. Each issue page leads with the same map, the table under "Show as a
  table", and one menu (all bills, became law, still moving, the issue's filters). A second menu, "Sponsor's party"
  (approved by the owner 2026-11-17, to tell apart, say, transgender bills that restrict from those that protect, with
  party as an honest stand-in), filters by `sponsor_class()` in build_data.py (each issues row's last field): "D"/"R" when
  every prime sponsor with a known party is of that party; "B" when the primes include both, or the other party has at
  least one in five of the bill's sponsors and co-sponsors with a known party (one Democrat among twenty Republican
  co-sponsors isn't bipartisan; a Republican and a Democrat alone are); "" for committee bills, bills by request, unknown
  parties and Nebraska. Only Democrats and Republicans count (independents don't make a bill bipartisan). On an issue
  page both menus now drive the map's shading, the counts line and the table (counted in the browser from the list's
  items); "Sponsors" in the panel's party key is an explained word (iterm(), 2026-12-04; the menu's ⓘ is gone). The front page's panel has the same menu (`#pparty`, `PARTY`, `#...&party=R` in the
  address); the map follows it, counted from bills.json (rows carry the class and whether they count in the year's bills
  and laws), so summary.json stays small. Each bill in the panel and on the issue pages carries a small badge before its
  stage, "D", "R" or "D+R" (none for committee bills), in the map's muted party colors (`--ctl-d1`, `--ctl-r1`).
  **On the watchlist rows too** (2026-12-06, the owner): shared lists, each state's Watchlist tab and Your bills, the same
  badge beside the status words (watchrows.js's `partyTag()`, `.wr-pty`; the tokens are now in tracker.html and
  common.css too), from the status rows' 16th field (write_status(); older status files have none) and the state page's
  column 35 (`b.pclass`; in the list part since 2026-12-07). **Under every bill's title too** (2026-12-07, the owner):
  `sponsorsLine()` writes each version's sponsor with their party letter where it's known ("David Tikoian (D) / Gregory
  Costantino (D)": column 36, build_data.py's `sponsor_letters()`, in the list part; none for committees or unknown
  members), then "· D", "· R" or "· D+R" from `b.pclass` unless the letters already say it, in the line's own muted
  color. "Who sponsors it" counts everyone on either bill of a joined record, the same people (by house and name) as
  its party count: "David Tikoian, Gregory Costantino and 14 others · 14 Democrats, 2 Republicans" (`sponsHint()`, the
  parties column's third number, `sponsor_total()`; Rhode Island's S830 had said "8 others", its own bill's alone).
  **One rule everywhere** (2026-12-07, the owner keeps the one-in-five rule): every party tag and party grouping reads
  `sponsor_class()`: the badge in "Who sponsors it" and on watchlist cards (`partyTag()`, from `b.pclass`, with the head
  counts beside it; no badge where no main sponsor's party is known), the Bills tab's "Sponsors' party" filter
  (`partyKey()`; its keys "D", "R", "DR" kept for saved settings; it no longer waits for the rows part) and Statistics'
  "By sponsors' party" (build_data.py's insights, "Both parties", "Democrats", "Republicans"). Until then those three
  called a bill "D+R" or "both parties" when it had any sponsor or co-sponsor of each party, so RI S830 (two
  Democratic sponsors, 2 Republicans among 16) showed "D+R" in its panel and "D" in the lists; it is "D" everywhere now.
  The issue pages, the front page's panel, issueopen.js and the watchlist rows already read it. Its words ("Sponsors' party: every main sponsor is a Democrat", "... sponsors from both
  parties") are its tip and spoken name, dotted: it sits inside the row's button, so it can't be a tappable term. Past
  sessions with no parties of their own (Virginia's; California's now come from each session's LEGISLATOR table) borrow
  a name's party from the other sessions shown when they all agree (`other_party` in main()). In a build of CA, NE, NY,
  TX, VA and Congress (2026-11-17): transgender 65% D, 28% R, under 1% both, 7% none; abortion 57/28/2/13; firearms
  57/30/6/7. Check a rule change with test/issues/get.py and check.py (30
  random matches and possible misses per issue; notes/issues-check.md has both checks: 26-30 of 30 right).
- **Issue pages' structure (2026-12-04, the owner's decisions).** Under the description, a bar that stays at the top
  as the page scrolls (issues_site.py's `issue_bar()`; it then names the issue and offers Follow): three views, **This
  session** (the default on the issue's main page), **Laws passed** and **All years**; one set of choices every view
  follows: the issue's topics as buttons with counts (`TOPIC`), the outcome (`#outcome`), the state (`#stsel`), the
  sponsors' party (`#party`), and the year only in All years (`#yearSel`, which shows the year on the same page, #all-2025). On a phone the
  choices fold under "Filters" and the topics scroll sideways. lists_pages/issueviews.js (`IV`) draws This session and
  Laws passed from the All years list's own rows (copies with their own ids, "s~", "l~"); apply() filters the list,
  the map and the table and calls `IV.draw()`. This session: the bills of each state's current session and next
  session's prefiled ones, by `now_group()` (`data-g`: Passed a committee, In committee, Became law this session, Didn't pass; `OVER`
  lists the statuses that say a bill is over); the visitor's state first ("Showing Oregon first · change": chosen
  here, abt:issuefirst, "-" for none; else abt:laststate; unknown: none first), then the furthest along, then the latest
  action (`data-d`); a group of more than six shows five and "Show all N, by state". Laws passed: every law, by state,
  the state with the newest first. Congress is in every list by its name (in All years too, in alphabetical place).
  The counts sentence under the description follows the view ("This session: 1 passed a committee, 7 in committee, 7 became
  law, in 2 states and Congress."; Laws passed: the laws since 2015; All years and the link previews: the since-2015
  sentence). The "your state first" choice lists every state on the site, DC and Congress. A budget or omnibus bill
  (`is_omnibus()`: "omnibus", "trailer bill", "Budget Act", California's one-word titles) says "One part of a larger
  bill" as a part bill does. The map, the table, the sponsors' party bar and the older years are All years'.
  Fixes after launch (2026-12-04, the owner): the menus always open on their defaults (every state, the page's year:
  browsers kept an earlier choice); the remembered state only orders, and its line shows only with every state; This
  session folds the session's bills that didn't pass (`data-g="x"`) under "Didn't pass" and says "none still moving"
  when that's so; All years is a mini-map (small tiles, law dots) beside the counts ("193 bills in 15 states, and 32 in
  Congress", so they add up to the topics' All), the bills right below, the table and feed after them; a tile sets the
  State choice, and with one state chosen its bills by year (`data-y`) replace the country's counts (`oneState()`).
  Fewer words (the owner): the panel keeps the counts line and the sponsors' bar; "Since 2015" in it is an explained
  word saying what the older years miss and which states have fewer years (no notes paragraph); in All years the
  since-2015 sentence under the description is hidden (still in the page without scripts and in link previews).
  Then (the owner, "really big"): no card and no sponsors' bar beside the mini-map, only the counts line at the body's
  size (beside the map on a wide screen, under it on a phone); "All years" in the year menu shows every year (`#all`).
  The bar (the owner's picks, 2026-12-04): the choices as one sentence of words, "Showing [all bills] in [All states]
  from [any party]" (menus with a dotted underline, as wide as their words; the year before it in All years), and the
  topics as a line of words with counts, by their short names (`SHORT_TOPIC`; the full name is the tip). This session
  leads with one bar of its bills by outcome (became law, moving, waiting in committee, didn't pass), each part and
  its key a link to its group (`summary()`).
  The map (the owner, 2026-12-04) sits at the top right in every view (under the bar on a phone; issueviews.js moves
  it there), shaded by the view's count with its choices: This session's bills, Laws passed's laws, All years' year
  (`recolor()`); a tile sets the State choice, and the heading and the page's title then name the state ("Earthquakes ·
  California", with "All states" to go back: `heading()`). One map, so no Map|Chart switch any more. Without scripts the bar stays hidden
  and All years shows. A "This bill would ..." excerpt (issues.py's `_bill_would()`: in a digest's numbered part,
  when the match is in what existing law does, the part's "This bill would" sentence naming the issue, else its first)
  leads the row as "Would ...", with "Official title: ..." under it. An opened bill is the person's own card
  (`mine: true`: their side, lists and log). Older bills' facts are one file per state (issues/<id>/light/<st>.json)
  when an issue's are over 300 KB (`LIGHT_SPLIT`; `#idata`'s data-light).
- **One page per issue, the years on it (2026-12-05, the owner: notes/todo.md 0a, Cloudflare Pages' 20,000 files).** The
  issue pages' own page for each year (<year>.html, 13 an issue) and all.html are gone, about 1,100 files: All years
  shows one year on the same page, chosen in the year menu, the year in the address (`#all-2025`, so Back and Forward
  step through the years chosen; `#all-2025-ca` scrolls to a state's bills, the front page's map links). The counts, the
  map (no session, no data, nothing prefiled yet), the key, the notes, the table (that year's sessions and bill totals)
  and the titles-only marks are the year's as its page had them: each bill row carries its years (`data-a`:
  introduced, last year alive, became law; issues_site.py's `row_years()`, the same as `year_view()`), and `#iyears`
  (`year_data()`) the rest; lists_pages/issueyear.js (`IY`) draws it. The old addresses go there through _redirects
  (build_site.sh: /issues/<id>/2025.html and /issues/<id>/2025 to #all-2025, all.html and /all to #all; four dynamic
  rules, "20:y" so feed.xml and the other files aren't caught; checked with `wrangler pages dev`). The issues index links
  each issue to this year (`#all-2026`). summary.json is unchanged; link previews are the issue page's; the sitemap no
  longer lists the year pages. Without scripts the page shows every year.
- **Related issues (2026-12-05, the owner).** A quiet line under an issue's description, "Related: Data privacy ·
  Children online and social media · Data centers", plain links to the other issues' pages (issues_site.py's
  `related_line()`), from a hand-made list in issues.py (`RELATED`: a few each, closest first; subjects that share bills
  or readers, never a pairing that reads as taking a side; issues without a clear neighbour have none). No new files.
- **AI: algorithms and automated decisions (2026-12-05, the owner).** Artificial intelligence also takes bills that
  themselves say "algorithm"/"algorithmic", "automated (employment) decision(-making) tool/system/technology", "machine
  learning", "facial recognition" or "large language model" (rent-setting and pricing algorithms, algorithmic feeds,
  clinical and insurance algorithms, hiring tools, facial recognition by police and stores), with the filters
  "Algorithms and automated decisions" and "Facial recognition". Not bills only near the subject (surveillance pricing
  that never names an algorithm stays on Data privacy), license plate readers' definition, encryption, hashing or
  distributed ledgers, nor privacy acts' "profiling in furtherance of automated decisions" boilerplate. The check is in
  notes/issues-check.md.
- **Issue pages' bills open in place (2026-12-04, the owner: as on Your bills; no row leaves the site).** Each row's
  number is a button (issues_site.py's `num_button()`, the whole row its target). A bill from a session on this site
  opens the state's own panel below the row, drawn by the state's page in a frame: embed.js's `Opener` (one frame per
  session page at `#embed=<session>`, loaded when one of its rows is first pointed at or opened), wired by
  lists_pages/issueopen.js; both go inside each issue page (`OPEN_JS`, about 10 KB). No new files. Cost of a first bill
  from a state (measured on CA 2025, compressed): the page 16 KB, its list part 128 KB, stats 36 KB, the bill's shard 39
  KB, its text shard (2025-text/S1.json) 315 KB, plus the shared app script and styles (310 KB, once for the whole
  site, cached); another bill of the same state: its shard and text shard only. An older bill (the light history,
  2015-2022) opens a short panel from its light record: what it does, its sponsor and party, first committees, its days,
  its chapter, and the legislature's page as a link inside it (`litePanel()`); the facts are build_data.py's
  `light_facts()`, the light issue rows' 16th field, moved by issues_site.py's `write_light()` into
  issues/<id>/light.json (one file per issue, read on the first older bill opened), not the pages. A bill in the panel
  beside the map scrolls to its row and opens it there. The rows' right side is four fixed columns (party, an empty slot
  for committee bills; pips; the label, wrapping in its slot; the date, right-aligned), so they line up down the list;
  on a phone the date joins the number's line and the rest go on the next. The counts say "Since 2015" on the All
  years page, not "In 2015–2027" (its last year is next year's prefiled bills). **Stage 5's name is "Became law" in
  every state** (every profile's `stageText` since 2026-11-23; the owner asked for it again 2026-12-07 for states with
  many unsigned laws). Measured 2026-12-07 on the two newest sessions, laws without a signature or over a veto run from 0%
  (CA, NY, NJ, WA, Congress) to 47% (Oklahoma 2025; Alaska 75%, Rhode Island 29%, Kentucky 28%, Texas 12%), and several
  states' records never show the signature at all, so one name for every state is kept, not a per-state switch; the
  counts, filters, Statistics, menus, issue pages, /compare/ and shared lists all read it. Only a law's own line says
  "Signed" (`signedLaw()`). Stage 5's tip (`stageTips[5]`) may say "Signed by the governor." only where every law is
  signed (Virginia's laws enacted with the governor's amendments: changed 2026-12-07), and an older bill's steps on the
  issue pages (issueopen.js) say "Became law", not "Signed"; test/wording_check.js fails on either. **A law's number (2026-12-05, the
  owner):** a law's label says its chapter or act number in the state's own word (profile.js's `lawWord`, else
  "Chapter"): "Became law · Chapter 412, 2025", "Act 45, 2025", "Session Law 2025-13" (North Carolina), "Chapter
  2023-16" (Florida's carry the year), "Public Law 119-21" (Congress), "Act 176, 2023" (Hawaii's "176 of 2023");
  Laws passed shows the number alone in the label. issues_site.py's `law_no()`, from the issues files' "ch"
  ({number: chapter}, build_data.py's `issue_inputs()`/`write_issues()`; an older bill's from its light facts); "in
  2024" after a law from another year is left off when the number says the year (issueyear.js too). No chapter in the
  records (2026-12-05): DC, Missouri, Nebraska, Ohio, Oklahoma and Rhode Island; some laws in Maine, Minnesota and
  Vermont.
- **A long "What it does" in parts, as a list (2026-12-04, the owner: California's AB 130 of 2025, "Housing.", a
  33-part digest, was a wall of text):** tracker.html's `digestSplit()` finds the parts (paragraphs starting "(1)",
  "(2)" ... in order, each opening with a long sentence of its own, so a list's items "(1) requires ...;" stay as
  `paras()` draws them; or "Section N" / "Article N" paragraphs, three in four of them marked: Minnesota, Nevada,
  Georgia, Delaware, New Mexico), only in a text of 2,000 characters or more; `digestHtml()` shows a line a part (its
  "This bill would ..." sentence as "Would ...", the one leaning least on what came before, not the findings and other
  boilerplate: `digestLine()`), each opening to its whole text, the first six and "N more parts". California's
  converter puts the digest's first "This bill would" paragraph at the top; the list puts it back into part 1. About
  400 California bills a session, 160 Minnesota, 220 Nevada, a few dozen elsewhere. Opened from an issue (its rows, and
  Your bills' followed issues), the part that matched comes first, open and marked "On Earthquakes", then "and 32 other
  parts": build_data.py keeps where in "What it does" each bill matched (`issues.anchor()`: "offset|words", only for
  texts marked off in parts) as the issues file's `at`; issues_site.py puts it on the row (`data-at`) and in
  recent.json (7th field); issueopen.js and Your bills pass `{issue: {id, name, at}}` through Opener to the state's
  frame (`ISSUE_AT`), which checks the words at the offset (its text may be newer) and else looks for them.
- **Calendar files and hearing video (2026-12-03, approved by the owner; live the same day after a mock):** "Add to
  calendar" after a bill's next meeting in its panel (with the room where the data gives one) downloads one event; the
  watchlist's "Coming up: 2 committee meetings, 1 floor vote · Add to calendar" downloads every meeting still to come
  for its bills, one event per meeting with its bills, and /your-bills/ has the same line for every state's starred bills
  (the meetings from each bill's status row, each state's zone from the status index's "z"). One copy of the file's
  making, `CalFile` in lists_pages/watchrules.js: in the browser, nothing sent or stored; times in the state's zone
  (`DATA.tz`, the profile's TIMEZONE) written as UTC; no time is an all-day event; the same meeting keeps the same UID,
  so adding a newer file updates it. Canceled meetings are already out of the agendas; floor votes only guessed
  ("likely") aren't offered. "Livestream ↗": an agenda entry's `live` (the legislature's page for that meeting) on the
  same line; "Video ↗" (or "Audio ↗" for a sound recording, New Jersey's most), past recordings (a converter's
  `videos()`, column 33) in the History: on that day's committee vote or floor line, else "Taken up by the X Committee" /
  "Debated on the House floor" (a line only for a video isn't counted in the fold's steps). No "watch" in these words:
  the owner read "Watch" as "add to the watchlist". States and sources: notes/hearing-video-survey.md (added
  2026-12-03 evening: South Dakota's SDPB audio, Texas, California, Oregon and South Carolina; then Arkansas (each bill
  page's own meeting list), North Carolina's House floor audio, Michigan's House archive and Arizona's archive; a state
  with no meeting id is matched by committee and day only where that committee has one recording that day, with the
  bills from its record or from agendas kept as meetings pass).
- **Floor calendars, "comes up for a vote soon" (2026-11-22; more states 2026-12-02):** a bill's day on a house's floor
  calendar is an agenda entry of kind "floor" (states/floorcal.py: ["Senate floor", day, "floor"] a vote set for that day,
  "listed" on the day's calendar but may wait, "likely" a guess from the history), from each converter's `agendas()`;
  only days from today on (`since()`; `FLOOR_TODAY` replays a past day). The page: the row's tag ("Senate floor vote Thu,
  Oct 22" / "On the Senate calendar ..." / "Likely floor vote ..."), the panel's line, the card's ask of your own
  legislators, "On an upcoming floor calendar" under "Awaiting a floor vote", the watchlist's deadline and "Coming up:".
  Sources and rates are in notes/agendas-survey.md's "Floor calendars" table and each state's NOTES.md; the survey of the
  rest is notes/floor-calendars-survey.md. Readers of a day the bill's own history names ahead go through
  `floorcal.named()` (the latest line per house, unless a later line takes the bill off; a line may give (day, listed))
  and LegiScan states through legiscan_convert's `floor_lines()`. Built 2026-12-02 (measured on the last sessions):
  Florida (special order calendar lines, sure, 85-90%), the New York Assembly (Rules agendas, listed, 68-74%), the Georgia
  House (the Daily Report's "Next on the Floor", sure; not yet tested on a real report), North Carolina ("Placed On Cal For",
  sure, 78-90%), Indiana (the API's daily calendars: third reading sure, second listed; 84% that day), Tennessee (LegiScan
  lines; House regular and Senate resets listed; 84%), the Minnesota House ("placed on Calendar for the Day", sure, 84-86%),
  the Louisiana House ("Scheduled for floor debate", sure, 78%; concurrence 93-98%), Kentucky ("posted for passage in the
  Orders of the Day": Senate sure 91-100%, House listed), Rhode Island (LegiScan lines, sure, 95-100%), Hawaii (48-hour and
  one-day notices, sure, 91-98%), the New Hampshire Senate (committee report lines dated the floor day, sure, 85-98%),
  Alaska ("ADVANCED TO THIRD READING 4/20 CALENDAR", sure, 82-92%; held lines listed), Colorado (/agenda/floor/, the
  owner's decision 2026-12-02, listed; not yet tested on a real calendar) and Texas (TLO's calendars at /tlodocs/, the
  owner's decision 2026-12-02, listed, 30% that day). Then, from new readers of allowed sources (rates and tests in
  notes/agendas-survey.md's table): Maryland (floor agendas, sure 93%), Iowa (debate calendars: Senate sure 90%, House
  listed), Nevada (the Daily File: Senate General File sure 80%), Oklahoma's Senate (sure 89%), the Georgia Senate (Rules
  Calendar PDFs through the relay, sure), the North Carolina Senate (current calendar PDF, sure), the Missouri Senate
  (journals' SENATE CALENDAR, listed), Alabama's House (proposed Special Order Calendar, sure 14 of 15), the Louisiana
  Senate (Order of the Day, listed), South Carolina's House (listed), New Mexico (Senate sure, House listed), the Minnesota
  Senate (listed), the Pennsylvania House and Senate (listed), the New Hampshire House (House Calendars' session days,
  sure), North Dakota (calendar reports, listed), the U.S. Senate (unanimous-consent orders, sure), Delaware (consent
  agendas sure, others listed), Idaho's House (third reading, listed), Montana and Vermont (history statuses), and "likely"
  rules for Wyoming and DC. Not built, with the reason in the survey's rows: Massachusetts (a standing list), Mississippi,
  Maine, Michigan (low value), Utah and Connecticut (nothing usable), Illinois and Virginia (blocked), Arizona (waiting on
  the owner's credentials request). Most were built out of session: "not yet tested on a live calendar" until January 2027.
- **Find a bill (built 2026-11-17):** a search box on the front page's controls row (its own line on a phone; results
  open over the map). `search_site.py`, run by build_site.sh after issues_site.py, writes search/<st>.json for each
  built state and Congress from its live data/status_<session>.json (the current session and next year's prefiled
  bills; past sessions left out, as they'd more than double the download): number, title cut at 110 characters, stage,
  "c" for an amendment, the record's other numbers. home.html loads nothing until the search box is focused, then
  every state's file, the most populous first (`BY_PEOPLE`: Congress, California, Texas ...), four at a time (2026-11-18);
  a query naming a state ("texas data center", "NY A5663"; two-letter codes that are words, "in", "or", "me", count
  only in capitals) or one picked in the results loads that one at once. A state's name can be part of a title: when the
  state named has no bill with the other words, every place is searched with the name kept as a word, for titles with
  every word (2026-12-31, the owner: "Finish the Arkansas Valley Conduit Act", Congress's bill for a Colorado water
  project, said "No bills found in Arkansas"; "Colorado River" now finds the river bills in Congress, Arizona and Utah,
  while "arkansas abortion" still says none in Arkansas rather than listing every state's abortion bills). Results update as each file arrives. Numbers in any form ("H.B. 1234", "hb1234"; "HB" also
  finds "H", "LD" Maine's "HLD"; aliases such as NY's other house's number) come first, then bills whose title has
  every word (a word matches the start of a title word; three letters or fewer only whole); bills with most of the
  words show only when none has them all ("No bill has all those words; these have most of them"), rarer words
  first. 50 at a time; each with its status label and a star that writes the state's watchlist (with the last
  action's date from the status file). Size: 50,000 bills (NY, NJ, TX, VA, US) are 0.9 MB brotli; all states should
  be about 3 MB the first time someone searches every state.
  **Earlier sessions (2026-11-22):** an "Earlier sessions" checkbox in the results' head (remembered in abt:searchpast)
  also loads search/<st>.past.json (every other session the state's site shows, newest first; a state whose earlier
  sessions are over 600 KB gzipped, as New York's, puts the others in search/<st>.past.<session>.json, named in "more"),
  most populous first, four at a time. Their bills come after this session's under "Earlier sessions", each with its
  session's label, linking to that session's page (#<num>) with a star for that session's watchlist; "Show on the map"
  then counts every session, and the panel groups a state's bills by session, newest first. Sizes (5 states, brotli):
  past 1.8 MB vs. current 0.7 MB; all states' past files should be about 7 MB, about 60 files.
  **Legislators (2026-12-11, the owner):** the same box finds legislators and governors by name (search/people.json, all
  states in one file, about 130 KB gzipped, from each state's data/people.json): listed above the bills, three until
  "Show all", nicknames included ("bernie sanders"), in one state when the search names it ("rivera ny").
- **How the states compare (built 2026-11-19, approved by the owner):** each state's build writes data/compare.json
  (`write_compare()` in build_data.py): every finished session's odds chart numbers (`reached()`, as `insights()` counts
  them) one session at a time, without shells, narrow bills and constitutional amendments; as a check, the same counts with
  the amendments kept, summed over the Statistics tab's sessions, must equal its "general bills" odds chart (a mismatch is
  printed as "compare: ..." in the state's build log). `compare_site.py`, run by build_site.sh after issues_site.py, writes
  /compare/ (one sortable table, a row per state, Congress apart; a menu for the latest finished session, all since 2023,
  or sessions that began in a year; the odds chart for one state or two, stacked) and compare/summary.json, which
  build_site.sh puts in the front page for the map's "Bills that became law" (a CUSTOM view, `lawsView()` in home.html:
  shaded under 10%, 10-24%, 25% or more). The odds chart's drawing is `drawSankey()` in lists_pages/sankey.js, shared by
  tracker.html's `sankey()` (build_data.py puts the file in each page) and /compare/; its styles stay in each page.
- **"What it does" from a bill's own text (2026-11-22):** for bills with no official summary, `states/billtext_lead.py`
  quotes the bill as written, no AI: its statement of intent ("It is the intent of the legislature to ..."), the opening
  sentence of each section that makes new law (skipping definitions, effective dates, severability, short titles,
  appropriation boilerplate), or the whole sentences an amendment adds (underlined) (since 2026-11-30 a lead that would only name the laws
  amended, "Amends RCW 59.12.040.", is left out, and data_check counts one as boilerplate); only
  whitespace and section numbers change, a long sentence is cut at a clause with "…". Paragraph plus "• " lines (as other
  states' lists), label "From the bill's text as introduced: its statement of intent and the opening of its new sections."
  (worded for what's there). Shared readers: `paragraphs()` (HTML with underline/strike), `split()` at "SECTION 1." marks.
  Wired in WA (bills with no bill report), AK and MA (no summaries), and (2026-11-26) TX, MI, MN and NC (bills
  with no staff summary; each state's NOTES.md); and (2026-12-01, slowly) Arizona, for bills with neither a Summary of
  Legislation entry nor a staff bill summary or fact sheet (states/az/billtext.py: the introduced text,
  /legtext/<56>leg/<1R>/bills/<HB2001>P.htm, at www.azleg.gov's 120-second crawl delay, after the agendas and the staff
  summaries in azleg.py's existing 24-minute window; about 3,400 bills of 2023-27, done about mid-January 2027 at
  December's pace; since 2026-12-05 the agendas come from the Legislature's web service, one request a run, so the
  window is the summaries' and texts' alone; the texts stay at 120 s until the webmaster answers about pace;
  states/az/NOTES.md); and (2026-12-02) Arkansas, for bills the BLR's Summary of General Legislation
  doesn't cover, appropriations left out (states/ar/billtext.py: each bill's current PDF from the BLR's file server,
  re-read when it changes; its text layer has no underlining, so only sections that add law and uncodified ones are
  quoted, never an amended section; about 59% of those bills get one; states/ar/NOTES.md); and (2026-12-03) Georgia, for
  general bills and amendments the House Daily Report never summarized, local bills left out (states/ga/billtext.py: the
  latest version's PDF from www.legis.ga.gov, directly or through the state-ga-relay Worker; again only text new as a
  whole, a reserved chapter written anew, and an amendment's ballot question; the official title's clauses stay as the
  summary; 52% of a 151-bill sample got one; states/ga/NOTES.md); measured and left out: MS (long titles already say
  it, and quoted sections of restated law misled; measured again 2026-12-02 quoting only new and added text: of 30 leads,
  3 added a detail the long title leaves out, the rest repeated it, an amount or boilerplate: states/ms/NOTES.md). Oklahoma (2026-12-02) needs no quoting: its bills that aren't laws
  or vetoes get the House or Senate staff's own bill summary, as its laws do (states/ok/summaries.py, through LegiScan's
  getSupplement, one query a bill, after the laws' and vetoes'; about 2,400 a Legislature have one; no allowed
  Oklahoma site has texts or summaries: states/ok/NOTES.md).
  **Alaska's fiscal note analyses (2026-12-03, the owner: "fiscal notes"):** Alaska's bills with no lead (those changing
  only wording inside existing sections, about 140 a Legislature) get the "Analysis" section of their agencies' fiscal
  notes instead (states/ak/analysis.py): the newest note first, the next when one only discusses the cost, up to four;
  the paragraphs that describe the bill from the first sentence naming it ("This bill", "HB 170"), without the sentences
  about cost, staff, budgets, the agency's own work or the note, cut at a sentence near 600 characters; labelled "From
  the Department of Public Safety's fiscal note analysis." The PDFs are read only on GitHub, each once, in fetch.py's 15
  minutes a run (data/ak/<year>/analyses.json keeps each note's section, so the rules can change without a download);
  billtext.py's write_texts() adds them to texts_<year>.json where a bill's own text gave no lead.
  States cache sections (not leads) in data/<st>/<session>/leads.json, so a rule change needs no download. data_check
  fails (over 1%) on leads that are boilerplate, over 1,200 characters, or the title's words again.
- **Titles in capitals shown in sentence case (2026-12-04, the owner):** a title, summary or "What it does" written
  (nearly) all in capitals (`is_caps()`: at least 12 letters, 90% of them capitals) is shown in sentence case
  everywhere: state pages, bill panels and pages, issue pages, Your bills, shared lists, feeds, previews and search.
  It's done once, in the build, by `states/allcaps.py` (build_data.py's `caps_fix()`: every full session's records in
  compute() just after they're loaded, the light records in load_light() after twins are paired, and `caps_text()` for
  "What it does" paragraphs in bill_texts()); the page script never does it, and mixed-case text is left as written. The
  original stays on the record as `titleCaps` (`summaryCaps`, `whatCaps`), and everything that compares titles (twins,
  places, cross-session links) runs before it. Kept in capitals: words with a digit (CO2, 48-43-400), roman numerals,
  a list of acronyms (with those issues.py's rules match only in capitals, "(?-i)\bEITC\b", so a bill stays on its
  issue), words with no vowel (DWI) and the abbreviations a state's own mixed-case titles write in capitals
  (Illinois's "CRIM CD", "SCH CD", "DCFS"). Names come back from the bill's own mixed-case summary or "What it does"
  ("Oil and Gas Act"), the converter's `CAPS_NAMES` (South Carolina's name list), the states, months and a few others,
  the state's counties and places (its TOWNS_PATH table: "Pulaski County", "Abbeville, Greenwood, and Laurens counties",
  "the towns of Charlestown, Richmond and Hopkinton"), "the House Committee on Education", and names its other bills write with capitals at least three
  times; a law's name in quotes or after "the" ("the Public Water System Service Act") gets title case. Where it applies
  (2026-12-04): Illinois's light 2015-19 short titles (about 26,000) and a few dozen since, Arkansas's light 2019-22
  titles (about 3,900), South Carolina's light 2017 titles and 2019-21 summaries (about 5,800), Mississippi's long
  titles with a stray lower-case word (about 100), and a few budget bills in New York, Rhode Island, Missouri and
  Massachusetts. A state whose short titles are in Title Case (95% of its mixed-case titles of 60 characters or less:
  Illinois, Utah, Maine) has its short titles in capitals written its own way instead, each word as its mixed-case
  titles write it most often, else capitalized (`title_form()`): Illinois's "MENTAL HLTH MODERNIZATION ACT" -> "Mental
  HLTH Modernization Act", "SCH CD-BLOCK GRANTS-CHICAGO" -> "SCH CD-Block Grants-Chicago" (Illinois writes HLTH, SCH,
  CD, TX, INC in capitals in its current titles; "Pen" more often than "PEN"). Congress's short titles in capitals ("STOP TRUMP ACT") are acronyms: left alone under 12 letters, and a
  longer one of five words or fewer only gets "Act". test/data_check.py's `check_caps()` FAILs when a title would still
  be shown in capitals.
- **Bills about one place, every state (2026-11-29):** `states/places.py` (`fill()`, called once in build_data.py's
  compute() and in data_check) ties a bill to the counties its title names as places ("X County", "County of X", "City
  of X", "Atlanta, City of", "X Township", "X Independent School District"; a local bill's leading "Clearbrook;"), each
  city or township through states/place_counties.json (Census 2020 place-by-county and county-subdivision files,
  tools/place_counties.py, run once). Never a bare name; none for bills that reach beyond ("statewide", "including",
  "other than", "certain counties"), name more than 3 places (bare place names counted too), or a court case; a county
  named like the state only as "County of X". Labels are the Census's ("Alameda County", "Richmond city"): P.COUNTIES
  for states without their own; the page ties the visitor's town to its counties (DATA.townCounties, beside DATA.towns;
  tracker.html's homes()), so "Hide bills about other places" shows once a town is picked. North Carolina's local bills
  take their page's "Counties" line instead (states/nc/convert.py's bill_places()). Places make a bill narrow
  (narrow_bill()), so they leave the odds and /compare/ counts as New York's do. Precision read 2026-11-29: 30 tagged
  titles each in CA, PA, NJ, VA, MI, GA, NC 30/30, TX 29/30. data_check LOOKs at each session's share with samples.
  Local bills whose title names a place bare (`loose_places()`, 2026-11-29, only `LOOSE_STATES`: MN, TN, LA, AL, GA, RI):
  a title that is the name alone or the name then "authorized"/a local tax, TN's private acts from the summary's "relative
  to the Town of X.", "Authorizes Cranston to", new cities "Mableton, City of", and a name opening or ending the title
  only when the place is in the sponsor's district's counties (`district_counties()`, from data/<st>/district_towns.json).
  MN +275, TN +112, LA +21, GA +6, RI +3, AL +1; samples read all right. Add a state only after reading its sample.
  (2026-11-30) A local body named for its city anywhere in the title (`BODY`: "the Shreveport Downtown Development District",
  "the New Orleans Sewerage and Water Board", "the North Tiverton fire district"; two joined, "Shreveport-Bossier"), a city
  inside the county of its name (Lafayette), `COUNTY_ALIASES` (Louisiana's "DeSoto"); Rhode Island's summary field (its
  official title: "Authorizing the City of Pawtucket to ...") and possessives ("Tiverton's ... Act"). LA +25, RI +17, MN +6;
  every change read. Louisiana's retirement bills with a cut-short keyword ("STATE EMPLOYEE RET") aren't local.
  (2026-12-01) A record's own county field, `placeField` (Alabama's subject "Henry County", South Carolina's county
  delegation; `field_places()`), Georgia's judicial circuits (O.C.G.A. § 15-6-1) and official titles (`officialTitle`),
  Tennessee's private acts' formal titles, Minnesota's bare names as cities (a same-named township aside), aliases
  ("Carrol", "St. Mary's", "Miami Dade", "King & Queen") and Mulberry and Essex Junction (`NEW_PLACES`); DE, ME, MS, VT and
  FL added to `LOOSE_STATES`. 299 more bills of 2023-26 placed (MN 160, GA 35, DE 25, SC 17, TN 16), every one read.
- **Bills that passed inside a larger bill (2026-11-26, the owner):** `states/part_of.py` marks a bill that didn't reach
  the governor whose contents became law in a same-session law: its own record says so (NE "Provisions/portions of LB80
  amended into LB814", VA "Incorporated by Courts of Justice (HB1912-...)", CT "INCORPORATED IN" + the bill's column, WV's
  list "Incorporated into Com. Sub. for SB 325" (`statusLine`), MI "FOR FINAL DISPOSITION OF BUDGET, SEE HB 4706", DC's
  notes "Provisions of this bill have been incorporated into Bill 25-131" (`part_of_number()`), VA/KS summaries "This bill
  was incorporated into SB 180"; NE laws' "adds LB55, ... to LB261"), or the profile's `PART_OF` with its source (MN HF 642,
  the National Popular Vote compact, in HF 1830, ch. 62). A bare "incorporated into" needs a shared distinctive word (CT's
  January drafting lines into bills that became something else); fiscal notes (AK "FN1: ... INCORPORATED INTO") don't count.
  The rows' column 29 ([law, chapter, day, the day its own line says so]); status words "Passed as part of HF1830" (billfacts.js), its panel "Became law
  as part of HF1830 · Chapter 62 · date" (`partHead()`), out of time (`stillAlive()`), no "reintroduce it" (`lawTwin()`). It
  keeps its own stage: Statistics' odds count it as a bill that stopped (the law counts once). data_check LOOKs at counts.
  **Into a bill that isn't a law (2026-11-29, the owner's to-do):** a history line naming a bill of the session that hasn't
  become law (VA's committees in January, CT's drafting, NE's "amended into" a bill that stalled; `PO.into()`, only from
  lines, chains followed to the last bill) is the rows' column 32 ([number, day]) and billfacts.js's `foldOf()`/`endedOf()`:
  status "Now part of HB148", out of time, and on that day the news "Now part of HB148" (`newsWhat()`, `foldLine()`, weighed
  as a decision), so the state's Watchlist tab and /your-bills/ (status rows' words and news, bill_labels()) say the same.
  `partHead()` (panel and watchlist card, a law's too) shows the bill it went into as a Bills-list row that opens in place,
  with its star (`.foldrow`). VA 2024: 44 such bills, 2026: 26 (HB688 -> HB148); CT 2023: 4; NE 2025: 3.
  **More sources (2026-11-30, the owner):** a law's summary naming where each part came from: Minnesota's House Research
  and Senate summaries of omnibus bills ("... statute of limitations for arson ... [H.F. 764]", "(SF 2393)"; states/mn/
  folded.py, the profile's `part_of_cited()`, read through `PO.fixed_for()` beside PART_OF, kind "cited"): only a
  summary dated in the law's own year, of the law itself or a companion about the same thing (S.F. 200 of 2023 was a
  judiciary bill, its companion H.F. 447 became a revisor's bill), the cited bill's own description sharing a word with
  the words around the citation (a staff slip, "[H.F. 1803]" for 1083), and never chained through (a summary names where
  one part came from, not the whole bill). 2023-24: 104 bills (S.F. 2909, the 2023 public safety omnibus, 61; S.F. 4097
  22), 2025-26: 21; read against the enacted text of chapters 52 (2023), 114 (2024) and 35 (2025): 19 of 20 sampled found.
  A law's own history naming an amendment that put another bill's provisions in it (WV "Floor amendment to include the
  provisions of S.B.300 adopted": `INCLUDES`), and Congress's "Senate incorporated this measure in H.R. 2670" (`LINE`).
  Searched every state's summaries and history lines for "incorporates HB", "contains the provisions of", "as amended to
  include": nothing else reliable (NY, KS, US, WV summaries use "incorporate" about other things). The law's panel lists
  them, "Bills that became law inside it" (or "Bills now part of it": `foldedBlock()`, ten rows, the rest folded), and
  Statistics' odds note counts them (outcomes()' ninth count: "N bills that stopped became law inside a larger bill").
  The odds chart (lists_pages/sankey.js) draws them as their own ending, "Became law in an omnibus bill" (2026-12-01):
  at each step they go down the exit with the bills that died there, a pale green strip along the bottom of its grey band,
  into the exit's block (its bottom part pale green), and leave from there to the ending (2026-12-03, the owner: "bills
  that get into an omnibus do first go to a committee", so the green comes out of "Died in committee", not past it). The
  exit's label and share count only the bills that died; the strip carries its own share where it's 13 units thick. Every
  step's branch leaves from its own exit at its true width, a fine line where it's under 1 unit (2026-12-03, the owner;
  it replaces 2026-12-02's rule that joined branches under 4 units to the first step's, which drew Congress's
  House-passed bill out of "Died in committee"). The least width (3 units) applies once, to the merged ribbon and the
  ending, never branch by branch ("thicker bars added up create an unrepresentatively large final share"). Each branch
  curves smoothly down to the ribbon, no straight drops; the ribbon sits as high as what lies to the right allows, so a
  branch with nothing in its way runs level ("Why the step downward?"). Where an exit's label sits beside the green
  part, the label (Died in committee's parts too) moves right of where its branch's curve has come down below it, and
  the branch runs along under it. "Passed one committee, died in the next" is a slate blue (`--sk-c3`), not the step
  nodes' teal, which read as a block of its own (2026-12-03). Under 1% of the chart's bills (California 2023-24's 15),
  no branches or ending are drawn: one line under the chart says "15 more bills became law inside larger bills."
  (`inFew`, the owner).
  data_check LOOKs at counts by source. **By the bills' texts (California, 2026-12-02, the owner):** states/ca/folded_text.py
  compares each dead bill's own new language (existing law and earlier laws taken away) with every same-session law's
  chaptered text; a bill with 75% of it in one law (MIN_SHARE) is that law's, kind "text", through the profile's
  `part_of_cited()` (data/ca/folded_<session>.json, matched by states/ca/fetch.py only when a new law is chaptered); budget
  mirrors (AB 104 -> SB 104, the other house's copy of a trailer bill) left out. 2023-24: 15 shown, 2025-26: 20 (AB 609 ->
  AB 130, the CEQA infill exemption in the 2025 housing trailer); 34 of 37 read right (states/ca/NOTES.md).
  **Missouri and Kansas (2026-12-03):** Missouri's committee substitutes for several bills ("Combined into SB 81 (SCS SBs 81
  & 174)": part_of.py's `LINE`, `combined into`) and the Senate's summary of a truly agreed Senate bill naming a bill whole
  after a provision ("This provision is identical to HB 141 (2025)"; never "a provision in", "similar to" or a substitute
  for several bills: states/mo/folded.py), 2024-26: 31, 97 and 28 bills; Kansas's supplemental note on a law naming the
  bills a committee put into it ("inserted the contents of SB 234 into HB 2313": states/ks/folded.py), only for laws that
  didn't go to conference, 2025-26: 12. Each state's NOTES.md has the rules and the hand checks. Not done elsewhere.
  **The rest of both (2026-12-10):** Kansas's laws that went to conference, from the Research Department's conference
  report briefs (states/ks/fetch.py's `briefs()`): 2025-26 12 -> 78 bills; Missouri's House laws, from the Senate's
  summaries of them, and dead Senate bills whose own summary says a law has all of it (states/mo/fetch.py's
  `house_bill_summaries()`): 2024-26 156 -> 274.
  **Older years (2026-12-01):** light records carry `partOf` too (states/light.py's mark_part_of() runs find() on the
  source's history lines while the file is written; `--partof` for files already written): NE 2015-21, VA 2015-22, MI
  2015-17 so far; CT and DC wait for a workflow run (states/LIGHT.md).
- **Budget and omnibus bills (2026-11-30, the owner):** `states/omnibus.py` marks a record `omnibus` (rows' flags & 32768,
  tracker.html's `b.omnibus`) from its title only, precision first: the state's budget and implementing bills, "omnibus"
  naming the bill itself, Minnesota's "... finance and policy bill", Congress's appropriations packages, NDAA and bills
  with 60 or more CRS sections; per-state wording in `STATE`, California's "Budget Act of 2023." placeholders and
  Illinois's "-TECH" shells left out. A converter's `budget` flag alone isn't enough (most set it on any appropriation).
  The panel's tag "Omnibus bill" (with a tip; `OMNIBUS_TIP`) in place of "Budget bill"; its parts (Congress's sections,
  "Its main parts", "Every section") are bill_parts()'s, as before. data_check LOOKs at each session's count and a few
  titles.
- **The money step in the bill panel (2026-11-30, the owner approved notes/budget-and-bills.md's recommendations 1 and 2):**
  a state with states/<st>/money.py gets `DATA.moneyFacts` on its current page (build_data.py). New York
  (states/ny/money.py: the budget's days from the budget bills; `STATE.budgetSeason`): a bill in Finance or Ways and
  Means gets the step that fits the day (tracker.html's `budgetStep()`, from `holdUp()`): the governor's office from
  October ("include it in the executive budget"), the budget hearings' testimony, the 30-day amendments and your
  legislators until March (the hearings' testimony last, as a row for groups), your legislators and the leaders until the
  one-house budgets, the governor and the leaders until it passes, a line about the veto risk in each of those
  ("Bills that cost money usually wait for the budget. One can pass on its own, but the governor often vetoes it if its
  cost isn't in the budget (57 of 140 vetoes in 2025 gave that reason)"); once it passes, one line ("If this bill's idea
  isn't in it, it can still pass on its own before the session ends in June, but the governor often vetoes ...") and
  only the chairs, the leader and your legislators (the veto counts: money.py's `vetoCost`). A standalone bill whose act clause's subject
  is word for word an enacted budget Part's (money.py's `in_budget()`, about 95%+ right when read; 82 bills in 2023-26) says
  "A similar measure is in the enacted budget (Part BB of S3006C, ...)" instead, with "That's now law. If this bill does more than the
  budget did, the rest still needs to pass.", a folded "Compare the two", and the sponsors asked what's left first for
  supporters; "introduce a bill to change it" for opponents (`budgetMatch()`; states/ny/NOTES.md). **The earlier prints (2026-11-30, the
  owner):** states/ny/budget_prints.py keeps each Article VII bill's prints (the governor's, the 30-day amendments, each
  house's one-house print; day and act clause) in data/ny/budget_prints_<session>.json.gz (in git and the cache; one API
  request per budget bill with a new print, run by states/ny/fetch.py), and money.py's `earlier()` matches them by the same
  rules (about 97-100% right when read, 2023-26). Each bill's matches, enacted and earlier, are money.py's `by_bill()`
  ({e, d, x}), in the bill's shard (its 12th field; `moneyOf(b)`), not the list part, which keeps only the season facts
  (2026-11-30: the list part 304 to 287 KB gzipped, the shards +22 KB in all). tracker.html's
  `budgetDraft()`: "A similar measure is in the governor's budget (Part K of S9005, Jan 21, 2026)." (your legislators and
  the leaders: keep it in or take it out of your house's budget), "The Senate's budget includes a similar measure ..."
  (the other house's leader, the governor, your legislator there: agree to it in the final budget), each with "Compare the
  two" and the sponsors; after the budget passes, "It was in the Senate's budget but not the final one." where the final
  text has nothing like it. California (states/ca/money.py): a bill on a suspense file gets its hearing's day, the
  committee's held share and the chair and your legislator (`suspenseStep()`); a policy-committee bill whose version is
  marked fiscal gets one line about Appropriations ahead (`aheadLine()`). The rows are `moneyRows()` in `taGroups()`;
  before passage they replace the money committee's own rows. Predicting NY money referrals and budget asks for policy
  bills were measured and left out (states/ny/NOTES.md, the first NOTES.md for New York; states/ca/NOTES.md).
  Virginia (2026-12-01, states/va/money.py, budget.py, fis.py): members' budget amendments from budget.lis.virginia.gov,
  tied to a bill only when one names it by number (2026: 490 bills; 49 of 50 read right, the miss now ruled out), and the
  Department of Planning and Budget's "Budget Amendment Necessary: Yes" (fiscal impact statements); tracker.html's
  `budgetAmendStep()`: before the deadline (the House's 5 p.m. on the session's first Friday) the sponsors and your
  legislators asked to file one, then "A budget amendment for this bill was filed: Item 282 #5h, $600,000, by Del. ...",
  each money committee's budget and the final budget, with the chairs, your legislators and the amendment's patron
  (`moneyRows()`' "patron"; season "amend" keeps the bill's own committee rows); states/va/NOTES.md.
  **The money step ahead, and "To pass it" / "To fund it" (2026-12-02, the owner approved it after a mock behind `?money=b`; live since
  2026-12-02):** tracker.html's `moneyAhead()` (grey lines after the step's odds) and `fundStep()` (the
  funding rows), and taGroups() putting the rows in two groups with a small heading each (funding first until the budget
  passes). New York (states/ny/route.py, rates from the finished sessions' raw bills in the stats part as
  `DATA.moneyRoute`, cached in BUILD_CACHE/ny/route_<session>.json; each bill's signal in its shard, money.py's bills
  "s"), two lines at most (the owner: short, plain): "Of bills like this ⓘ that got out of the Assembly Education
  Committee in 2017–24, 9 in 10 went to Ways and Means next." (shown 15 points or more from the house's average, the
  Senate's only January to May and in its own words) and "Most bills like this pass after the budget, in June (97% in
  2017–24) ⓘ", the tip holding the veto count and the other house's version in its money committee (a line of its own
  only when there's no routing line); once the budget passes, the routing line and budgetStep()'s one line; no season
  note or committee odds line for New York; funding rows are
  budgetStep()'s seasons (January–February: "put it on your list of budget priorities"); a law that sets up a program
  ("p") gets "Laws that set up a program need money in the budget to start" in budget season. Florida and Hawaii: the
  referral naming the money committee behind a policy one (convert.py's `moneyRef`), "It's also referred to the ... ,
  where bills that cost money are weighed." with the measured share that got there. Nevada: the fiscal note line and the
  "Notice of eligibility for exemption" (convert.py's `fiscal`). Washington: the governor's, each house's and the final
  budget's provisos naming a bill (states/wa/budget.py, a few PDFs a year from fiscal.wa.gov and lawfilesext). Each
  state's calendar: `STATE.fundCal`; days from its budget bills (states/money_common.py's budget_days()).
  **Oregon, Nebraska, Utah, Texas (2026-12-02, the owner's order for the January-March sessions; the same shape: one grey
  line from moneyAhead() with the rule in a tip, plus fundStep()'s season note; rates measured by each money.py on finished
  sessions; each state's NOTES.md "The money step"):** Oregon: the Joint Committee on Ways and Means named behind the policy
  committee (convert.py's `moneyRef`, as Florida's) with what became of bills sent there in sessions of the same kind ("2 in
  10 became law, most in the session's last month"), or, once assigned to a Ways and Means subcommittee (`wmSub`), that
  nearly all such bills became law; asks to each house's co-chair (contacts.py now gives a joint committee's own co-chair
  in each house). Nebraska: the bill's A bill ("Its A bill, LB13A, carries the money it needs") with the share of bills
  with one that became law; asks to the Appropriations chair until the mainline budget passes, then `fundCal.afterNote`.
  Utah: a "fiscal note bill" held by the other house (Joint Rule JR4-4-101; convert.py's `fiscalHold`) with the share that
  became law, most in the last three days; asks to your legislators (rank it) and the leaders (`fundCal.leadRole`).
  Texas: a bill in House Appropriations or Senate Finance, with what became of such bills (nearly all laws passed in May);
  asks from the General Appropriations Act's calendar (`fundCal.prep`, `govLabel`: the Legislative Budget Board's bills, not
  the governor's). fundStep()'s new hooks: `govWhen` and `houses.note` may be functions of the budget year, `houses.role`,
  `leadRole`, `chairLabel` (moneyRows()' chair row), `afterNote`, `prep`, `govLabel`.
  **Wisconsin and Ohio (2026-12-03, the owner's order of 2026-12-01, for the 2027 budgets; each NOTES.md "The money
  step"):** one budget every two years, the first business of a new session. Wisconsin: a bill in the Joint Committee on
  Finance (s. 13.093(1)) gets "Of bills sent to the Joint Committee on Finance in 2023–24, 7 in 10 became law, nearly all
  after the budget passed", with s. 16.47(2) (no bill costing over $10,000 a year passes either house before the budget,
  except emergency bills) in its tip; asks: the governor until the budget bill is introduced (due the last Tuesday in
  January unless extended, as for 19 of the last 20 budgets), then your legislators and each house's co-chair of Joint
  Finance, then "Now bills that cost money can pass on their own." Ohio: a bill in the House or Senate Finance Committee
  gets what became of such bills ("2 in 10 became law"), the calendar in its tip; asks: the governor (due within four
  weeks of the session's start, or March 15 in a new governor's first year), then your representative and the House
  Finance chair, then Senate Finance and your senator once the House has passed it (`oneBill`), then the conference.
  The budget bill's introduction day, from the records, ends the governor's season (`govDue`). fundStep()'s new hooks:
  `sameSession` (no asks about the next session's budget), `houses.houses`, `finalRole`, `finalReps`; the final season's
  note names the houses in the order they passed it, and a `oneBill` state's as one bill ("The House passed the budget
  bill on Apr 9 and the Senate on Jun 11.": Ohio, Hawaii). Not yet: Utah's and Texas's fiscal
  notes (amounts) and Texas's Article IX contingency riders (notes/todo.md).
- **Fiscal notes (2026-12-03, the owner approved them after a mock; live; notes/fiscal-notes-survey.md):** a "What it
  costs" box under "What it does" (tracker.html's `fiscalNote()`): the note's headline where it states one plainly ("No
  cost to the state", "Costs the state's general fund about $50,000 once, in FY2027", with its version and a tip), then
  who wrote it and the link ("Legislative Fiscal Office · Fiscal note ›"; "Cost estimate ›" for CBO, "Staff analysis ›"
  for Florida, "Fiscal impact statement ›" for Virginia). Each state's states/<st>/fiscal.py `notes(session)` gives
  {bill: {u, by, c, v, t, k}} (shared wording and the GitHub reader `read_pdfs()`: states/fiscal_common.py); build_data.py
  puts it in moneyFacts.bills[index].fn on every session's page (the shards; a past session's "more" file), never the
  list part. Headlines: OR and WY and NM from data in hand; UT, VA (fis.py), NC, MO, LA and TX from the notes read once
  each on GitHub by the state's fetch.py (each `fiscal.main()`, the site's crawl delay apart; data/<st>/.../
  fiscalnotes.json). Texas's are held back by its profile.py's `FISCAL_HEADLINES = False` until 20 from the first run
  are read (`python3 states/tx/fiscal.py --check <folder>`, notes/todo.md). FL and US are links only. A second round the
  same day: headlines for WA (OFM's first-biennium totals), MI ("No cost" from the Fiscal Agencies' analyses' FISCAL IMPACT,
  kept apart by texts.py), MD (DLS's "State Effect: None."), SC (RFA's statements), ND (section 1's table, read by
  position), DE (the Controller General's Cost table), NV (the bill's printed "Effect on the State: No.", no download)
  and AK (all "N" notes whose analyses don't hedge); links only for OH, KY, AR (retirement cost studies), IA and NE.
  Not built: CA (its Appropriations analyses are already the "Committee analyses" link), KS (Cloudflare), IN (no address
  confirmed), MT (no addresses in the data); each state's NOTES.md "Fiscal notes". Utah's money step:
  `fn.big` (a cost of $20,000 or more to the General, Income Tax and Uniform School Funds) gives moneyAhead() a line
  before the bill is held (what the rule allows, not a prediction). test/data_check.py's `check_fiscal()`: each
  session's coverage (LOOK) and the headlines' words (FAIL).
  **Pennsylvania, Illinois, Georgia (2026-12-03, notes/todo.md item 19(a); each NOTES.md "The money step"):** in each the
  money committee's referral alone wasn't a sign of cost, so the line says what the records do show. Pennsylvania: nearly
  every bill goes to Appropriations for a fiscal note before its final vote (House Rule 19(a), Senate Rule 12(p)(1)(ii)):
  "It's in the House Appropriations Committee for a fiscal note before its final vote ⓘ. Of House bills sent there this way
  in 2023–24, nearly all then passed the House." with no asks; the asks are for a bill whose official title makes an
  appropriation of its own ("It makes an appropriation of its own ⓘ."), and the final season lists the last budgets' days
  (all past June 30). Illinois: an appropriation bill ("$" in its short title): "Of appropriation bills in 2021–24, almost
  none became law on their own." (the May 31 three-fifths rule in the tip), or a bill in an appropriations committee; for
  other bills a fiscal note requested ("... requested Mar 12, 2025; none has been filed yet"); the House's ask goes to the
  Speaker (several appropriations committees). Georgia: the Appropriations Committees take only the budget bills, so the
  bill's documents: a retirement bill's actuarial investigation ("By law it takes effect only if its cost is funded at the
  same time", O.C.G.A. § 47-20-50; asks), or its fiscal note, linked (no asks). fundStep()'s new hooks: `final` may be a
  function of the year, `withinSession` (Illinois: no asks about a budget proposed after the General Assembly ends).
  **North Carolina, Michigan, New Jersey, Massachusetts (2026-12-03, notes/todo.md item 19(a); each NOTES.md "The money
  step"):** North Carolina: each bill's chain of referrals from its own history (states/nc/money.py reads
  data/nc/<session>/bills: "Ref to the Com on Health, if favorable, Appropriations, ..."): sent straight to Appropriations
  ("Of bills sent there first in 2023–24, almost none became law on their own": 0 of 240), Appropriations named behind the
  policy committee (4 of 67) or reached after it, each with House Rule 38(a) / Senate Rule 42(a) in the tip and asks;
  Finance (taxes, fees, bonds) a line only; the governor's release days in `fundCal.released` (by joint resolution, G.S.
  143C-3-5), due June 15 / June 30 (G.S. 143C-5-4). Michigan: a bill in an Appropriations Committee gets what became of such
  bills (House 38 of 80, 2023–24) with no asks, since many are about fees and property; the asks are for a bill whose title
  says it provides funding ("Funding for ...; provide for"); budget within 30 days of convening, 60 for a newly elected
  governor (MCL 18.1363; 2027), due July 1 (MCL 18.1365). New Jersey: a version sent to Assembly Appropriations or Budget or
  Senate Budget and Appropriations as the second reference ($100,000 or more: Senate Rule 12:11, General Assembly Rule
  10:18a), "for a look at its cost", 5 in 10 became law (2022–25), with asks to the Senate Budget and Appropriations and
  Assembly Budget chairs; a bill sent there first (often a tax cut) gets its line only. Massachusetts: a bill in House or
  Senate Ways and Means (House Rule 33, Senate Rule 27): "almost none became law" (20 of 811, 2023–24), asks to each branch's
  Ways and Means chair; one bill from the House to the Senate (`oneBill`, whose chair rows now take `houses.role`).
  fundStep()'s new hook: `budgetComms` (the committee that writes a house's budget, by its contacts
  name, when it isn't STATE.moneyCommittees: New Jersey's Assembly Budget Committee, Massachusetts's "Ways and Means"; its
  row's label from `chairLabel`).
  **Arizona, Tennessee, Maryland, Minnesota, Colorado (2026-12-05, notes/todo.md item 19(a); each NOTES.md "The money
  step"):** the line is written in each profile, `STATE.moneyLine(b, M, R, inComm)` -> {lines, likely, comms}, through one
  hook at the end of moneyAhead() (the words stay in the page). Arizona: a bill whose short title says it makes an
  appropriation: "Of bills like that in 2024–25, almost none became law on their own" (5 of 285), else a bill in an
  Appropriations Committee with what became of such bills (2025: House 10 of 186, Senate 24 of 149; only apps.azleg.gov's
  records name committees, so 2025 on); no asks for tax bills; the governor until five days after the session opens (A.R.S.
  35-111), then your legislators and each Appropriations chair (else the leader) until the general appropriations act
  passes. Tennessee: a bill "placed behind the budget" and still waiting (moneyOf(b).bb): "Of bills placed there in
  2023–24, 5 in 10 became law, nearly all in the session's last days, after the budget passed" (130 of 272), else a
  version in Finance, Ways and Means with its rate; the calendar from the appropriations bill's own history; asks to the
  governor, then your legislators and the leaders (no chairs in the contacts); no rule cited (capitol.tn.gov bars robots);
  states/tn/convert.py now reads "Re-ref. Finance, Ways, and Means Committee" as a referral. Maryland: committees are by
  subject (B&T and Appropriations bills became law at the state's usual rate), so the sign is the DLS synopsis's clause
  naming the Governor and the budget bill (money.py's `kind()`): "It would require the governor to put money for it in the
  budget." (mandated appropriation), "... let the governor ..., but wouldn't require it.", or "... change money the law
  requires ..." (no asks); no rate; asks follow the executive budget (the governor until the third Wednesday of January;
  the General Assembly may cut and move money but not raise the total, art. III sec. 52), then each budget chair and your
  legislators, the other house once one has passed it (`oneBill`); the budget's days from the roll calls' calendar dates
  (the bill list's are legislative days, weeks late), else money.py's `KNOWN`. Minnesota: nearly every committee is a
  finance committee, so the sign is the Revisor's title: "and money appropriated" ("Few bills like this pass on their own
  (17 of 1,268 in 2023–24): the finance committees usually hold them for possible inclusion in their omnibus budget
  bills.") or "bonds issued" (the bonding bill, 1 of 591); asks to the chair of the committee writing the omnibus bill for
  the bill's area in each house; the governor's budget due the fourth Tuesday in January, the third Tuesday in February
  after a new governor's election (16A.11; `fundCal.newGov` by hand). Colorado: a bill in a house's Appropriations
  Committee: "8 in 10 became law, about half of them after the budget passed" (Senate 9 in 10; House Rule 25(e)(1)(E.3) and
  the Long Bill in the tip; Colorado passes about 3 in 4 of all bills); until the Long Bill passes, your legislators and
  each Appropriations chair asked to "fund it from the money the budget leaves for new laws", then `afterNote` only
  (money.py gives no house days: bills there carry their own appropriation, not money in the final budget).
  **The money step in plain words (2026-12-05, the owner: the wording read "weirdly robotic and unclear"; she approved this
  pattern for every state):** (1) one plain sentence of what's going on ("This bill would spend state money, so it also needs
  a spot in the budget." / "This bill would cost money, so it also goes to the Appropriations Committee." / "This bill would
  require the governor to fund it in the budget." / "This bill is on hold until the budget passes (since Apr 2)."); (2) how
  bills like it did, as a person says it, from `likeIt()` ("Since 2023, 30% of bills like it became law, most after the
  budget passed in April"; "In 2025, ..." for one year; percentages, as everywhere on the site: the owner, 2026-12-06); (3) one or two
  sentences of how the state makes its budget (fundStep()'s note: Arizona's "worked out by legislative leaders and the
  governor, and usually passes in a few days in June", Maryland's "the governor writes the budget. Legislators can cut it
  or move money around, but can't add to it", Minnesota's "Bills like this rarely pass on their own. They're usually folded
  into one of the large budget bills each committee writes in April" (the counts in its tip), Tennessee's "Bills that cost
  money wait until the last days of the session, when lawmakers decide which ones to pay for", Colorado's "After the budget
  passes in April, the committee decides which bills to pay for from the money left over"); (4) the asks in plain verbs
  ("include it in the budget", "help get it into the budget", "fund it" / "not fund it", Maryland's chairs "find room for
  it", Minnesota's chairs "include it in their budget bill"; a state's chair words for every season in `fundCal.chairAsk`,
  your legislators' once one budget bill has passed a house in `fundCal.repsAsk`, Minnesota's "The House passed most of
  its budget bills by May 4" from `fundCal.passedWords`). Legal detail and citations only in the dotted words' tips.
  test/wording_check.js (via data_check) fails when the money step or a profile's moneyLine/fundCal says one of the old
  phrases ("push for money for it in the budget", "urge the Appropriations Committee to …", "makes an appropriation",
  "placed behind the budget", "became law on their own", "Of bills sent to the …, n in 10 became law", "include money for
  it"). Arizona's House Appropriations chair, which the web service doesn't name, is in profile.py's `HAND_CHAIRS` (from
  the committee's agenda; until the next Legislature convenes), so the asks go to the chair, not the Speaker. The owner approved it for publishing on 2026-12-06 with two changes: no
  "Approved by the ... Committee Feb 17; now in Appropriations" line in the box, and the reader's legislators listed once:
  a "To pass it" row of theirs whose people are all in the "To fund it" row joins it ("Ask them to help get it funded and
  to sign on as a co-sponsor.", taGroupsOf()). Odds stay percentages.
- **Acting on omnibus bills (2026-11-30, the owner):** where bills become law inside a committee's omnibus bill, the panel
  says so and asks for it, for both sides. Measured from laws only (build_data.py's `omnibus_comms()`, in the stats part as
  `insights.omnibus`): a committee counts when 5 or more bills waiting in it became law inside a law that went through it in
  that house (`OMNIBUS_MIN`); a committee most such laws went through but few of their bills came from (MN's Ways and Means,
  Finance) is left out. Per state, 2023-26 (part_of's laws): MN 2023-24 105 bills (S.F. 2909 61, S.F. 4097 22), 2025-26 21
  (H.F. 2432 15), 5 committees; NE 2023-24 423, 2025-26 284 (LB814 37, LB727 28), 9 committees; WV 76 and 31, all agency-rule
  bundles (SB369 46: not asked); VA, DC, NM, CT a few each (committee merges); Congress 1 (S. 2226 into the NDAA), New York
  0: their records don't say, so no asks there. Asks only where a profile opts in after reading the sample
  (`STATE.omnibusAsks`: MN, NE; Missouri read 2026-12-03 and left out: its bills are added on the floor, in the other
  house's substitute and in conference, not by one committee, states/mo/NOTES.md). tracker.html: `omniComm(v)` (until the latest month-day a past one passed that house, and
  not once this session's has) gives the step's odds line in place of "22% of bills make it out of this committee", which
  counted bills that became law inside the omnibus as stuck (the owner, 2026-11-30): "Of bills sent here in 2023–24, 22% were
  approved on their own and another 6% became law inside the committee's omnibus bill. The chair chooses what goes in, in
  April and May." (`insights.omnibus.share`: of the last finished session's bills sent there, by firstComms as the step odds,
  approved, and not approved but law inside a larger bill that went through it; months from the days a committee first
  approved those laws; `STATE.omnibusWho`, NE "The committee"; only with 20 bills sent and 3 taken in, else the old line:
  MN's Senate committees, whose bills these records file under the House number). Numbers (2023-24): MN House Public Safety
  22% + 6%, House Commerce 32% + 4%; NE Revenue 30% + 23%, Appropriations 7% + 37%, Banking 38% + 23%, Judiciary 32% + 5%,
  HHS 45% + 9%. insights.steps' committee and house counts carry [4], [5]: bills that didn't get out but became law inside
  a law that went through that committee (fresh, after); How's picture caption says the "stop here" pills include them
  ("105 in 2023–24"), and Statistics' odds note already counts them. `chairAsk()` (the chair's row: "put it on the
  committee agenda, or include it in the committee's omnibus bill" / "keep it off the committee agenda and out of the
  committee's omnibus bill"). A bill now part of an omnibus bill still moving (b.into; Minnesota's summaries of an omnibus as
  a house passed it count while the session runs: part_of.py's `into(cited=True)`, build_data.py's `part_of()`): `viaOf()`,
  `viaPlan()`: its own road stops, "Now part of SF1740" with that bill's row (star it there), "Next for SF1740: ...", and
  whoever decides that bill's step is asked to "keep HF2023's provisions in SF1740" or "take ... out of" it (your legislators
  on its floor: "back an amendment taking ..."); in conference, each house's conferees as one row (`confereesOf()`, from
  "House conferees: ..." lines); at the governor, with `STATE.itemVeto` (MN, NE) and an appropriation, "veto the item in
  HF2442 that pays for HF1013". How's "Omnibus bills" tab (`omnibusTab()`, `renderOmnibusHow()`, `STATE.omnibusHow`: MN, NE,
  Congress, New York, Missouri), with the last two sessions' counts of 5 or more. data_check LOOKs at laws that took in 5 or more. Limits:
  a bill waiting in a money committee gets no omnibus ask.
  **Explaining bills that ride in a bigger bill (2026-12-03, the owner chose all three mocks in notes/omnibus-explainer.md):**
  build_data.py's omnibus_comms() also writes `pics` (`omni_pic()`: each session's biggest law with 20 or more bills inside,
  OMNI_PIC_MIN: its number, short name (`omni_name()`: "public safety", "state designations", "state budget"), count, the
  first eight bills by introduction, the first and nine-in-ten introduction days, the day a committee first approved it,
  its last passage, its signing), `stuck` (`omni_stuck()`: per committee and session, bills sent to it first and approved,
  bills still waiting in it when the session ended and how many of those became law inside a larger bill, 5 of 20 or more,
  and the two laws most went into) and, in `sessions`, the session's laws and the biggest laws' names. (a) How's "Omnibus
  bills" opens with a picture (`omnibusPic()`): small bill cards flow into one big card, then the law, over the months
  (a bracket over the months nine in ten were introduced); a phone draws it top to bottom. The caption and labels come
  from `STATE.omnibusPic` ({into, at: "floor" or "final", atLabel, pass}: MN "a committee puts them inside one bigger
  bill", NE "a committee amends them into one bigger bill", MO "they're added to a bigger bill as it moves through both
  houses", marked at its last passage, "the second house passes it"). Caption, one idea a sentence: "Many bills don't pass
  on their own. A committee puts them inside one bigger bill. In 2023, 61 bills became law inside SF2909, the public
  safety bill." (`omniBig()`: "the state budget", "the state designations bill"). MN 2023-24: S.F. 2909, 61 bills; NE
  2023-24: LB814, the state budget, 37; MO 2025: SB348, state designations, 41. Every such count carries its caveat as a
  TERM on the number, never an ⓘ (`omniAtLeast()`: "Counted only where the Legislature's records name the bill, so it may
  be more."), the tab's counts paragraph too ("In 2023–24, 108 bills became law inside larger bills. The biggest, the
  public safety bill, held 61."). (b) Statistics' Odds (all bills), after "Once a bill gets this far", in the owner's
  words (2026-12-03; a first version with a bar, "233 bills became law" and the four biggest confused her): "Bills folded
  into bigger bills, 2023–24. 108 bills became law without passing on their own. Lawmakers folded them into 9 bigger
  bills. The biggest, the public safety bill, held 61 of them." (`omnibusStats()`; profiles with omnibusPic; the latest
  finished session with 30 or more such bills and a tenth of its laws' bills: MN shows 2023-24, its 2025-26 names only 21;
  NE 2025-26; MO 2025). (c) A committee's line (`omniStuck()`): on a stopped bill once the session is over
  (`omniStuckLine()`, the panel's road), "In 2023–24, the House Public Safety Finance and Policy Committee approved 22% of
  the bills sent to it. About 1 in 8 of the bills it left waiting still became law inside a larger bill, most of them in
  SF2909 or HF5216." ("About 1 in 8" a TERM: "40 of the 301 bills still waiting there when the session ended. Counted
  only ..."; NE Appropriations: 7%, about 4 in 10, 58 of 145); on a live bill, stepOdds()'s "X% of bills make it out of
  this committee." gets the second sentence (with the last finished session's years), and omniComm()'s line ("approved on
  their own and another 6% ...") gives way to it, keeping "The chair chooses what goes in, in April and May." In states
  without omnibusPic, only with 10 or more such bills and a tenth of those waiting (WV's Senate Judiciary, DC's
  Judiciary and Public Safety); never under 1 in 20 (MO's House Emerging Issues, 23 of 932) or with fewer than 20 sent.
  **In the Watchlist and /your-bills/ (2026-11-30, the owner):** a bill now part of an omnibus bill (tracker.html's
  `followOf()`, which viaOf() uses; build_data.py's `follow_targets()`, the same rule, writes that bill's number as the
  status row's last column, `into`) is grouped and sorted as that bill (watchrows.js's `place()` on it, `sortIn()` by its
  stage and day; onelist.js reads that bill's own status row), so it follows it: "In the legislature" or "Coming up" while
  it moves, "Out of time" if it stops, "Decided or ended" once it's a law (the bill then has partOf: a bill whose contents
  became law inside a larger bill is decided in every state, place()'s `law`, the status flag "l"). Its row says "Now part of
  SF1740", then "SF1740: Passed the House · <that bill's day>" (`via`: {num, label, stage, last}).
  **A record waiting in a committee in each house (2026-11-30, the owner: "Why is the House committee next but not the
  Senate? Weird to have two 'the chair's"):** `bothComms()` (from the versions, so states numbering a bill once, VA, MD, TX
  twins, count too): "Next: a committee in each house", a line per house with the committee's name and its own odds
  (stepOdds(), the omnibus wording where it qualifies), both lanes of the road in committee, and taGroups()' rows per house
  ("House chair, Rep. Kelly Moller", "House committee members who don't sponsor it", "Senate chair, ..."), each chair with
  chairAsk(); a committee meeting counts only for its own house (VA's House and Senate Privileges and Elections). One house
  in committee: as before.
- **Your legislators at the executive's step, override odds and thank-yous (2026-12-02, the owner; notes/override-odds.md):**
  once a bill has passed both houses and waits on the governor (or President, or DC's Mayor), a legislator in the executive's
  party is asked to urge the executive to sign it (veto it), (the row dropped "A Democrat, like the governor." and the votes' dates on 2026-12-11, the owner: "Both voted yes. Ask
  them to urge the governor to sign it. Not yours?", votesShort()); any other legislator only
  where an override could happen: "If the governor vetoes it, ask Rep. Hall (not) to vote to override. An override takes
  two-thirds of each house; it passed the Senate 36–0 and the House 98–4." (or "It passed the House 78–40, two short of the
  80 an override takes."; the rule's words from the state's own rule, overrideRule()), else no row and one grey line ("An
  override is out of reach: the House passed it 249–176, and overriding takes 284.", naming parties only when everyone in it
  has the same one). An override is possible when the bill's last passage vote in every house cleared the line or came
  within 3 votes (or, under a members-based rule, had too few noes to block one) and the state overrode at least 10% of such
  vetoes; where the legislature overrides its own party's governor at least a fifth of the time (Oklahoma, Montana, South
  Carolina, Wyoming, Missouri, Delaware), the executive's own party is asked to override too. The rates come from each
  state's records at build time (override_rates.py's rows() and rates(), build_data.py's insights.override; tools/
  override_odds.py measures every state at once). Independents: counted with the party they caucus with where the record
  says so (Congress's congress-legislators "caucus", Sanders and King with the Democrats: caucusParty()), else never asked
  to urge the executive, only the override row; Nebraska's nonpartisan Legislature and an independent executive get no
  party rows. A legislator asked about the override whose passage vote was the visitor's side gets one message, thanking
  them for the vote and asking for the override vote. Thank-yous (execAsks(), thankRows()): after the asks, a quieter list
  with "Thank ›": your legislators whose passage vote matched your side and who aren't asked anything else, and on a decided
  bill the executive who signed or vetoed it as you wanted (the side picker shows on a decided bill when there's someone to
  thank). Surnames keep their particles in display ("Rep. von Haefen", shortName()); lastName(), the matching key, doesn't.
  Each row leads with the person's passage vote ("Voted yes when the House passed it, Jan 22, 2026."), or what the record
  says instead (passVoteGap(): "The House's roll call doesn't list how he voted.", "The House passed it by voice vote."); the
  override sentence ("An override takes ...; it passed ...") is said once, on the first row that has it. Drafts acknowledge
  the vote ("I know you voted for HB4679 ..., but if the governor vetoes it, please don't vote to override."; "Thank you for
  voting against ... If the governor vetoes it, please vote to sustain the veto."), and thank-yous say how things turned out
  (thankOutcome(): "It passed the General Assembly anyway, and I was glad the governor vetoed it.", "I was disappointed by the
  governor's veto.", "It became law, but I appreciate your vote.", "I'm glad it didn't pass."; "If it comes up for an override
  vote, please ..." only while one is still possible). Members who joined mid-session (profiles()' "start", their votes
  before it not shown: tracker.html's voteOf()) are decided on evidence (build_data.py's joiners(), 2026-12-02): the day
  the contacts give (Congress's "joined", states/us/contacts.py: the term's start), a seat the roll calls show filled
  (seat_fills(): a house whose roll calls account for every member, its count rising from one held level to another;
  only when the members who fit are no more than the seats filled), or a member who sponsored bills only in a two-year
  session's second year and was never named on its first year's roll calls. Never a chamber's leader or a member who
  sponsored bills the session before. Until then it was anyone whose first bill came after March 1: 631 members in 40
  states on the live site (Michigan's Speaker Matt Hall, first bill June 2026, among them; his vote on HB4679 in January
  wasn't shown); about 50 remain, special elections and appointments (the build's log lists them, "joined mid-session").
  Not caught: a joiner whose seat the roll calls don't show empty and who fits neither rule (Washington, D.C.'s Trayon
  White, expelled and re-elected in 2025: the at-large members who also fit the seat filled make it ambiguous).
- **Speaking up at a hearing, and a phone script (2026-12-02, the owner; mocked behind `?testify=b`, then
  approved and live the same day; notes/testimony-systems.md):** while a bill is on a posted committee agenda and the state's form is open, the bill
  panel's rows add one after that committee's people: "Or speak up at the Feb 11 hearing" (worded for what the state
  offers), a line saying what to do and the deadline, a button to the Legislature's own form ("Sign in ›", "Send testimony
  ›"), and a ⓘ tip saying what it involves, because speaking is intimidating, in about 40 words (the owner: the first drafts
  were too wordy): "You don't have to speak" first (NY and NV: what it is), the quickest option and how long it takes,
  whether it's public with your name, the deadline; an account or a window only where it matters (Maryland's MyMGA and
  one-day House window). Each state's `STATE.testify` in profile.js ({head(day), desc, tip, button, url(b, v, meet, code),
  houses, opens(when, h), closes(when, h)}; tracker.html's `testifyRow()`, from taGroups()); `code` is the committee's own
  code where the converter gives one (`committee_codes()`: Oregon, Virginia; build_data.py's `DATA.commCodes`). Wired (each
  URL read once on 2026-12-02): Washington (Committee Sign In, /csi/House|Senate|Joint; closes an hour before), Maryland
  (the bill's WitnessSignup page; the House's window, 10 a.m. to 6 p.m. two business days before), Oregon (OLIS written
  testimony for the committee; until 48 hours after the start), Texas House (the public comment site; until the hearing
  ends), Virginia House (HODSpeak, the committee's bill_feedback form), New York Senate (the bill's Aye/Nay on
  nysenate.gov, worded "Or tell the Senate where you stand", while it's on a Senate committee's agenda), Nevada (NELIS's
  opinion poll on the bill's page), Nebraska (the bill page's comment for the hearing record, by 8 a.m. Central that day),
  Maine (/testimony), New Hampshire House (online sign-in), Montana (participate.legmt.gov) and California (the Position
  Letter Portal). Added 2026-12-03 (notes/testimony-systems.md has each source): South Dakota (the meeting's registration,
  sdlegislature.gov/Testify/<the agenda's DocumentId>, kept by fetch.py's agendas()), Massachusetts (the hearing's page,
  /Events/Hearings/Detail/<EventId>, which says how that committee takes testimony), Idaho (the committee page's Testimony
  Registration tab, by code, only committees whose page has the tab: convert.py's `testimony_codes()`), Connecticut (the
  committee's Written Testimony Submission form, by code, for public hearings only: fetch.py marks PHR/PHC events
  "hearing"; read from GitHub, as this computer can't reach cga.ct.gov), Colorado (leg.colorado.gov/testimony, one form for
  every hearing: the app keeps the chosen bill in the browser, so no deep link), Michigan House (house.mi.gov/SubmitTestimony,
  one form; until 11:59 p.m. meeting day) and D.C. (the Council's hearings page, lims.dccouncil.gov/hearings, for public
  hearings: no hearing ids in the API, and LIMS's pages are robots-barred to us). And "Or email the committee" where the
  notice gives a testimony address (the agenda entry's `{email}`; the button is a mailto: with "Testimony on <bill>"):
  New Jersey (the aide's OLSAide<code>@njleg.org from COMMITTEE.TXT), Delaware (the meeting's AgendaComments: each Senate
  committee's own, HouseCommitteeComment@delaware.gov for the House; fetch.py's `comment_address()`), New Mexico (Senate
  committees' own agendas, "SJC.Zoom@nmlegis.gov"; the House's give an address only for amendments and handouts) and
  Minnesota House (the staff addresses a meeting's notice names for testimony and handouts, not for bills heard "invite
  only": fetch.py's `testimony_address()`, `invite_only()`), and since 2026-12-03 (the owner's "yes") Vermont (each
  committee's Committee Assistant) and Rhode Island (each committee's clerk) from the committee's own page
  (states/committee_emails.py, weekly). **Every email row drafts the message** (2026-12-03, the owner: "how are people
  supposed to know what to do?"): a mailto: url makes testifyRow() give the row `mail` (the addresses), so it gets
  "Draft ›" like the other rows and opens a draft (taDraft()'s "testify" branch): subject "Testimony on <bill>", "Dear
  Chair and members of the committee,", "I'm writing in support of <bill phrase>, which the <committee> takes up on
  <day>.", the visitor's reasons ("Your reasons" box; a "[Why: ...]" line when empty) and their saved name and town
  (else "[Your name, your town]"), with "Open in your email app"/Copy and "Did you send it?" (logged as written to "the
  ... Committee"). Its ⓘ tip, ~40 words: what to include, whether it's public (only where the state says so; else "may
  be posted online"), and "Writing to the chair or your legislators, above, is separate and still worth doing." New
  Jersey's row links the meeting's online Register to Testify form instead when it's open ({reg}; fetch.py's
  `registrations()`). `head(day, meet)`, `desc`, `tip` and `button` may be functions of the meeting. An agenda entry's
  dict may carry `hid` (with Illinois's `cid`), `email` and `reg` (data_check.py checks them). Illinois (2026-12-03): the hearing's Create Witness Slip page,
  ilga.gov/<House|Senate>/hearings/details/<cid>/<hid>/createwitnessslip, the ids from Open States' events (www.ilga.gov
  turns programs away; fetch.py's `hearings()`, convert.py's `with_hearing_ids()`, the agenda entry's `{hid, cid}`;
  states/il/NOTES.md). Still left out: Iowa (meeting ids need a new read of the meetings list, and the submit link for an upcoming
  meeting is unconfirmed), Kansas (committee pages behind a Cloudflare challenge, from GitHub too), Wisconsin (notices name
  no address), Hawaii (/submittestimony answered 404), Wyoming (page unreadable), Alaska (robots.txt bars ClaudeBot), Missouri (403 and
  404), North Dakota (the Testimony tab only lists testimony). Washington's row shows only for a public
  hearing on the bill: states/wa/fetch.py records the API's HearingTypeDescription ("Public Hearing", as against an
  executive or work session) as the agenda entry's kind "hearing", so its tags read "Hearing: House Housing" (until the next
  download, none do). Facts read in official sources, not guessed: Maine's testimony is browsable online by name (the
  Committee Testimony Display); Virginia's HODSpeak says comments are "for House Committee members' review" and nothing about
  publishing, and its sign-up to speak closes at midnight before a morning meeting, noon before an afternoon one; Washington's
  guide gives no minutes ("Time is usually limited"), so the tip says "briefly"; California's speaking-at-the-microphone line
  was dropped (no official page found). Where a phone number shows in a draft's "To:" line, "If you call:" gives the email's ask as a few short
  sentences for whoever answers ("Hi, I'm [your name], from [your town]. I'm calling about HB1000, which I support. Please
  ask Representative Burnett to vote yes on it at the Feb 11 meeting."; `phoneScript()`).
  The Maryland mock found an older slip: in a record waiting in a committee in each house, a meeting named "House Ways and
  Means" wasn't matched to the "House of Delegates" committee, so its chair was still asked to schedule a bill already on
  the agenda; the house is now matched by its first word. The second round (2026-12-03) found two more: a joint
  committee's meeting ("Joint Public Service") didn't count as the bill's "Public Service" committee (now "Joint" is
  dropped on both sides), and a meeting named for one house counted for a bill waiting in the other house's committee of
  the same name when that was its only committee (New Jersey's S4128/A5049 was offered the Senate committee's address):
  a house-named meeting now always has to be the committee's house.
- **Your actions and follow-ups (2026-12-03, the owner; mocked behind `?actions=b` three times, then live the same day
  with the switch removed):**
  the action log stays each state's, in this browser (STORE + "log"). (1) "Your actions": one line per action, newest
  first ("Dec 3 · Emailed Sen. Diegnan · S2431 Defibrillators on trains — now: in committee"), a count ("You've taken 7
  actions on 4 bills this month"), and "Copy as text"; on /your-bills/ every state's (`drawActs()`, every
  `abt:<st>:log`) under the starred bills, with a state filter, each line opening the person's own card in place
  (Opener); on a state's Watchlist tab its own (`actionList()`, in place of the "Your actions" table; a line opens the card
  under it, not the bill's row). Both drawn by watchrows.js's `actionsHtml()`/`actionsText()`. (2) A follow-up: when a
  bill's latest news (its day and words: the status rows' `news`/`action`, the page's `BF.latestNews()`) came after the
  newest action logged on it and moved it on or stopped it (`WatchRows.follow()`: words like Approved/Passed/Signed, or
  Held/Vetoed/Died), the watchlist row says "You wrote to Sen. X Nov 26; it was approved by committee Dec 10. Say thank
  you?" (both pages: `fuLine()`, onelist.js's `wrote()`), and the bill's panel and card get a row first in the action area
  (taGroups()'s "fu"): the way the person wanted, a thank-you drafted like the thank-you rows to whoever they contacted
  (`fuPeople()`: the entry's `ps`, saved with new entries, else the names in `who`; `fuThank()`: their own vote that day,
  the committee's vote, the scheduling, the signature or veto, else their work on it; names, never pronouns); the other
  way, "Next: <the first row that asks someone>" whose Draft opens that row. "Done" puts it away, "Not now" for three days;
  a newer event shows again (abt:<st>:followups, `WatchRows.seenOf()`/`setSeen()`); sending the thank-you and noting it
  answers it too. After the owner's first look (2026-12-03): a stopped bill is said in its status words where they say it
  ended ("it died in the Transportation Committee", not the state's own line), and one the person wanted that died, with
  nobody to ask now, offers its sponsor (still a member) a drafted "please bring it back next session"; the watchlist's
  top line counts them ("3 to follow up on") in place of "Nothing new". Marking an action: "I did this" under every row's
  "Draft ›" (`taDidBox()`): Emailed, Called, Met or Other, logged for today with whom (`taWho()`) and the bill, then
  "✓ Noted ... · Undo"; "Did you send it?" after a draft sits in a gold box (`taDidAsk()`); an empty "Your actions" says
  "Actions you mark with “I did this” show up here." (Since 2026-12-18, the owner: on /your-bills/ it is its own row in the
  column, "Your actions" with its count, after Legislators, #actions; no longer a box under the starred bills.) Third look (2026-12-03, approved to take forward): "Your actions"
  shows the current session's and the last three months' actions, older ones under "Earlier (N) ›" by session (rows'
  `cur`, `sess`); each bill's own actions fold "Your actions (N)" just under its rows, in the panel and the card
  (`billActs()`); a logged email keeps the message as written here (`msg`: To, subject and text, `taMsg()`), shown with
  "Show message" ("The message as you wrote it here") and in "Copy as text" only with its "with messages" box; past
  about 150,000 characters per state the oldest lose theirs (`capMsgs()`, `msgGone`: "(message no longer kept)").
- **Action rows name the committee, fewer at once, and "approved, now in" (2026-12-03, the owner; live, not behind a
  flag):** a committee's rows say which: "Assembly Appropriations chair, Asm. Lisa Swain", "Senate Military and Veterans'
  Affairs members who don't sponsor it" (taGroupsOf()'s `cn`: the committee's short name, the house once). The members'
  rows fold under "More people to ask (N) ›" (taList(); open while one's draft is), so the chair, the sponsor and your
  own legislators show first; testimony and funding rows are as before. Since 2026-12-08 (the owner: it sat between
  rows) the button comes after every row it doesn't fold ("Find yours ›", your legislators, a second house's chair, a
  leader), at the end of its "To pass it" group, with the folded rows right under it when open.
  **Mock of three rows (2026-12-08, the owner: NJ A4799's ten rows were "wildly overwhelming"; approved to mock, not to
  ship):** taGroupsOf() marks at most three rows `lead` 1-3: who decides the next step now (the chair of the committee
  holding it in the house where it is; the money step's chair or leaders while it's under way; the leader at a floor vote;
  the executive on the desk), that house's sponsor who can press them (on the desk: the sponsor, "press the governor"),
  and your own legislators as one row ("Find yours ›" when unknown). Your legislator who chairs or sponsors it is asked in
  that row, "(your Assembly member)", not again. taList() folds every other row under "More people to ask (N) ›"; the
  "To fund it"/"To pass it" headings show only when a funding row is among the three. Plan rows naming a chair or member
  of a committee the bill isn't in now (another version's, A4799's "The chair, Asm. Joe Danielsen" of Public Safety) are
  dropped; one of a committee it is in is named with it. (The line "Approved by the
  Assembly Military and Veterans' Affairs Committee Oct 22; now in Appropriations" first under "Next", `movedOf()`, was
  dropped on 2026-12-06 by the owner; New Jersey's money line now says "This bill would cost money, so it also goes to
  the ...".) A bill that died when its session ended gets no committee rows (nobody can put it on an agenda).
  In committee, the "Your Assembly member and state senator" row (whereRow()) says the lookup also shows "whether they
  sit on these committees" ("this committee" for one); once they're known and neither sits on it, one line says so
  ("Neither sits on these committees; you can still ask them to support it.").
- **An opened bill in three zones (2026-12-09, the owner's feedback, then the coordinator's design pass the same day):**
  the same in every view that opens a bill (Bills tab, Watchlist, Your bills, /list/, issue pages, a bill's own link).
  1. *What it is and where it stands.* "What it does" first, at the body's size (15px, not the panel's 14px), about three
     lines with "Read more" and its source sentence small at the end (`whatBox()`, `.wb-body.clamp`); a bill with none
     starts with its road. Then the road and one sentence on where it stands: in a committee, merged with the step's odds,
     "In the House Energy and Commerce Committee since Mar 20, 2026. 10% of bills get out of this committee." (the row's
     label, the road, "Introduced ... and sent to ..." and "Next: House Energy and Commerce Committee" had said it four
     times). The gold "Next:" bar only for a concrete next step or deadline (a meeting or floor day with its date, the
     executive's desk); otherwise its lines are plain (`.nxb.plain`). A state's reset note (New York's "that vote stopped
     counting") takes the place of the "Passed the ..." sentence it repeats, else follows it.
  2. *What you can do*, one tinted card (`.actcard`, in nextSteps(); a watchlist card's `.wcan.actcard`): "Your side"
     (a list's suggestion pressed in outline with "This list supports it"; a shared link's with no words, the line above
     says whose), the "Contact lawmakers about this bill ›" box, and the quiet "+ Log an action" row
     (fillDetail() puts it at `<!--actfoot-->`; choosing a side redraws the block and moves it along). The box: every row to
     ask or thank, a teal border, the label in bold 16px and a grey line naming who is in it, your own first, then the
     sponsor, the chair, the executive, members, leaders, three at most, "and others" after ("Your lawmakers, the sponsor,
     the chair and others": `taWhoLine()`); "Thank lawmakers ›" with only thank-yous; no count (the owner: "(48)" meant
     nothing). Closed by default (`details.ta2-box`); open while one of its drafts, an "I did this" or a "Noted" is, or the
     place lookup in its row, and once opened (TA_STATE's `fold`); closing it by hand puts the draft away. Inside, the lead
     rows and "More people to ask ›" (no count) work as before; the follow-up row stays above it. The rows are compact
     (2026-12-09, the owner: open, the box took most of a phone's screen): the name line puts role and person together,
     "Committee chair · Rep. Brett Guthrie", "Sponsor · Rep. Donald Beyer Jr." (`rowLabel()`; the committee named where
     the rows have two chairs); the reason is one sentence, "Ask them to put it on the committee agenda.", a dropped lead-in
     ("The chair decides when it comes up.") becoming the tip on the row's words (`rowWords()`, display only: the drafts
     keep their own words); the sponsor's "Can press the chair to take it up."; "Your representative and senators" says "Add
     your address to find them.", what the lookup shows in its tip. Over 600px to 375px the open box went from 390 to
     343px tall on a desktop and from 607 to 403px on a phone. 9px above and below each row; under 480px the buttons sit on one line under
     the words ("Draft ›" then "I did this"), on wider screens to the right, centred. A watchlist card has nothing else here: no "Remove from your watchlist" (the row's "Remove" is enough).
  3. *More about it*: the folds, all alike (History, Who sponsors it, Similar bills and the rest). "Nearly the same as
     S4113, S4216" is Similar bills' summary ("· 2 more") and its first line inside, not a grey box. Then one footer
     (`billFooter()`): "Issue: ..." and "Topics: ..." each on a line (topicLine()), "Official page ↗ · Text ↗ · All actions ↗" on
     the next; no link floating at the top right.
  Spacing: 16px between a zone's items, 28px between zones (`.next.nx` gap 16px; the card and the footer add 12px to the
  panel's 16px gap). On a watchlist card opened below its row, fillDetail() puts "What it does" in the card's own slot
  above its road (`.wcwhat`), not in "More about this bill".
- **A row's latest action that only repeats its status (2026-12-09, the owner):** when the row's latest action says what
  its status label says (billfacts.js's `restates()`: "Referred to the Energy and Commerce Committee" under "In the Energy
  and Commerce Committee"), the row gives a short verb and the day (`restateVerb()`): a referral "Sent there Mar 20, 2026",
  a house's vote "Passed Mar 18, 2026", a committee's report "Approved Mar 3, 2026", sent to the governor "Sent Dec 8,
  2026" (its deadline after it as before); any other such action keeps its own words, and so does one under a finished
  status (a law, a veto, the voters' decision, a bill that failed or died). "Since Mar 20, 2026" was unclear.
  The Bills tab (`statusParts()`) and every watchlist row (watchrows.js) alike. A bill one house passed, whose line was the
  day alone ("Feb 3, 2026"), now says "Passed Feb 3, 2026"; Congress's "Referred to the House Committee on Ways and Means"
  counts as restating "In the Ways and Means Committee".
- **No ⓘ icons, again (2026-12-03; the owner's rule of 2026-11-28):** the money lines, fiscal notes' headlines, the
  members row ("who don't sponsor it"), testimony rows (the verb: "speak up") and the omnibus counts explain themselves
  with TERM() on their own words; TIP/TIPI/TIPR are gone, and `test/no_info_icons.py` (in check.sh) fails on a new icon.
  Its one exception: the search box's help (no words beside a text field).
- **"Hearing" explained (2026-12-03, the owner):** the word is a dotted term (TERM()) with the tip "A committee meeting
  where a bill is taken up. Members discuss it and often hear from the public. Most bills never get one." where it first
  shows: the bill row's agenda tag ("Hearing: House Housing, ..."), the meetings list's "(hearing)", a bill panel's "Next:"
  block (its "Hearing: ..." line, any other "hearing" there) or else its testimony row ("Or speak up at the Dec 4 hearing";
  `HEARING_SAID` remembers per bill whether the block already explained it), and the History fold's first one (a history
  line, "Public hearing held"). tracker.html's `HEARING_TIP()` and `hearingTerm()` (first plain-text "hearing" in a piece
  of HTML, never inside a link, button, form field or another term). Per state in profile.js: `hearingsAll`, the third
  sentence where the state's own pages say every bill is heard ("Every bill gets one.": Colorado, Maine, Massachusetts,
  Montana, Nebraska, New Hampshire, North Dakota, South Dakota; Maryland "Nearly every bill gets one.", from each state's
  how.html or profile's How text), and `hearingVotesLater`, adding "The committee votes on it at a later meeting." where
  the hearing and the vote are separate meetings (from the agendas and NOTES.md: Washington's public hearings and executive
  sessions, Maryland's hearings and voting sessions, Congress's and D.C.'s hearings and markups, Wisconsin's, Missouri's and
  New Hampshire's executive sessions, Montana's executive action, Nebraska's executive sessions, Maine's work sessions,
  Connecticut's public hearings (PHR/PHC) and committee meetings, Massachusetts's joint committee hearings and reports,
  Kansas's hearings and "final action" meetings). Not set where the committee usually votes at the hearing (Colorado,
  Idaho, South Dakota) or where it wasn't checked.
- **The sponsor while a bill waits for the committee's agenda (2026-12-03, the owner):** in taGroups()'s committee rows,
  right after the chair's: "The sponsor, Asm. Cleopatra Tucker" / "Ask Asm. Tucker to press the chair to put it on the
  committee agenda." (the chair row's own `agendaAsk()` words, so a state's `chairAsks` and the recess tail carry over;
  with no side picked, "Sponsored it, and can press the chair to ..."). Its draft (taDraft()'s `sponsorAsk`): subject
  "Thank you for sponsoring <bill>", "Thank you for sponsoring <bill phrase>. Please press Sen. Cryan, who chairs the
  Senate Education Committee, to put it on the committee agenda." Only in the current session, while the bill is in
  committee and not on a posted agenda, for a supporter or before a side is picked (never for "oppose"); not when the
  sponsor (the waiting version's prime sponsor) chairs that committee, is a committee (a committee's own bill), has left,
  is your own member on the committee (that row asks them), or is already in a money-step row. The sponsor is taken out
  of the committee members' rows, so they're never asked twice; the later "The sponsor, ... Sponsored it." rows (the
  plan's book, at other steps) skip anyone a row already names.
- **The chair's ask once the bill is on a posted agenda (2026-12-09):** `chairAsk(v, opp, b)` asks the chair how to vote,
  not to put it on the agenda, when the bill's next posted meeting is that committee's (`agendaHere()`, the same test the
  committee rows use): "vote yes" / "vote no", or where the committee votes at a later meeting than the hearing
  (`STATE.hearingVotesLater`) "bring it to a committee vote after the hearing" / "keep it from a committee vote after the
  hearing". Massachusetts's S3288, with a hearing on Dec 10, had asked the chair (a row from the plan's book: the joint
  committee's members aren't listed) to "put it on the committee agenda".
- **Identical House and Senate bills as one record (Virginia 2026-11-26; Texas, Maryland, Florida, Alabama 2026-11-29;
  Iowa, Washington, Missouri, Hawaii, Kansas, South Carolina, Mississippi, Kentucky, Indiana, West Virginia 2026-11-30;
  Wisconsin, Illinois 2026-12-01; Massachusetts, Michigan, North Carolina, Arizona,
  California, Ohio, Alaska, Vermont, Georgia, New Mexico, Wyoming, Oregon, Arkansas 2026-12-02):**
  `states/twins.py` (choose(), merge_twins(), merged(), same_title_pairs(), pair_up(), same_words()) joins a pair the state's own record names: TX's
  companions field ("Identical", both ways, one partner each), MD's CrossfileBillNumber, FL's substitution lines and
  "companion bill(s) passed, see", AL's companionInstrumentNbr, IA's substitution and "attached to companion" lines (both
  ways; its light history's "Replaced by SF 583"), WA's Companions field (both ways), MO's Senate summaries ("This act is
  identical to HB 1075 (2025)", one way); `pair_up()` (links in, pairs out: one partner each, STATS with "unlike", pairs
  sharing almost no words, to read). Already one record by their own code: NJ, NY, MN, TN, RI. Surveyed 2026-11-30: WV's
  "SIMILAR TO" field (about 270-390 mutual links a year, but "similar": an omnibus rules bill and one rule, different bills
  on one subject) is used only with the same words (below), KS's supplemental notes ("[Note: A companion bill, HB 2249,
  ...]") only where the two records still read alike (below), the others no field or wording. **Hawaii by text (2026-11-30, the owner: a strict test)**, having no field (Open
  States' related bills are empty): `twins()` in states/hi/convert.py pairs one House and one Senate bill introduced in the
  same year whose descriptions (the Legislature's, of each current draft) are the same word for word, the only two, or
  share the same first sentence, the only two, and 0.8 of their words (a later draft adds a sentence); 674 pairs of
  2023-24, 700 of 2025-26; a sample of 50 read: 50 the same proposal. The same rule measured (not wired) on summaries:
  KS 48/50, SC 48/50 (the misses all in the first-sentence branch: SB 30 / HB 2384 of 2023 add a personal exemption, H 3249
  / S 213 differ in Senate terms), OR far below (identical placeholder "study" bills, "Requires the Oregon State Bar to
  study attorneys", and SB 5513 / HB 5014 of 2025, two appropriations, both laws). **Kansas and South Carolina by the
  same-words rule alone (2026-11-30, the owner: state by state, 49 of 50):** `same_words()` (texts in, pairs out): one
  House and one Senate bill of one kind whose official titles are the same word for word, the only two, introduced within
  60 days of each other (SC's re-filings months later, H 4802 of December 2025 for S 233, left apart). Kansas's titles
  follow the bill, so a bill substituted or given a conference committee report (a vehicle: HB 2060 of 2025 carrying SB
  285, HB 2335 carrying SB 18) pairs only when both earliest supplemental notes share 0.8 of their keywords. KS 99 and 71
  pairs, SC 49 and 39; fresh samples of 50 each read: 50 and 50 the same proposal; never two that reached the governor with different
  results, nor two laws whose words differ (alike() < 0.4). Kansas also joins a pair its notes' companion lines name when the
  smaller record's words are 0.8 in the other's (most named pairs are agency bills one of which became a vehicle: SB 22 of
  2025): 4 and 3 more, all read right (KS now 107 and 73 on GitHub's copy). **The same rule in four more states
  (2026-11-30, each with its own words and guard; counts 2023/2024/2025/2026; each state's NOTES.md):** MS on its long titles
  ("AN ACT TO AMEND SECTION ... TO ..."): 48/84/55/68, read 50/50 + 15/15 of 2023; KY on the LRC summary of the original
  version plus the official title, placeholders left out (pairs of "include gender-neutral language" / "make a technical
  correction" bills, about 100 a year) and the title needed against committee-substitute vehicles (SB 197 of 2026 became
  the budget): 20/25/24/33, read 49/50 (a placeholder, now caught) + 21 of 2023; IN on the introduced digests, vehicle bills
  left out and each latest digest keeping 0.4 of its first: 25/10/18/6, all 59 read right; WV on "SIMILAR TO" both ways plus
  the same introduced official title, and no later retitling (a rule bill made its agency's bundle, SB 31 of 2024):
  174/211/174/210, read 49/50 before the retitle test (that miss), then 50/50 + 15/15 of 2023. PA measured and left
  unpaired: its titles name the sections amended, not what a bill does, and 7 of 21 same-title pairs read against their
  introduced texts differ (HB 180 / SB 180 of 2023, two different free-meals bills; states/pa/NOTES.md). **Wisconsin
  (2026-12-01):** same_words() on the relating clause (`lower="A"`: Assembly numbers), refused unless the pages name each
  other under "See also" (the LRB's companion link, fetch.py's seeAlso) and the whole titles (statutes changed) and LRB
  analyses as introduced are the same word for word; plus "See also" pairs of a clause three or four bills share:
  1,092 pairs of 2023-24 and 1,152 of 2025-26 (20 named pairs whose drafts differ left apart: SB 1027 / AB 1049 of 2025,
  60 days and 90), read 50/50; history lines now sorted by day (states/wi/NOTES.md). **Illinois (2026-12-01):** same_words() on the
  short title (catchline), refused unless the LRB synopses as filed are the same word for word, neither is a placeholder
  (shell, "-TECH", "Contains only a short title provision", an appropriation with no amount) and neither was rewritten
  ("Replaces everything after the enacting clause") unless both now read the same (about half of those became other
  bills); the files name no companion: 493/488/749 pairs (2021-22/2023-24/2025-26), read 50/50 (states/il/NOTES.md). **Massachusetts (2026-12-02):** same_words() on the title (the only two documents of the court with it), refused unless the whole texts as filed are the same (a hash of each, billtext.py's leads.json; never on its shortened sections alone); committee redrafts that "Accompanied" a bill were already one record: 30 pairs of 2025-26 now, about 390 once the possible twins are read again for their hashes, 2023-24 once its texts are read; read 50/50 (states/ma/NOTES.md). **Michigan and North Carolina (2026-12-02):** same_words() on the whole text as
  filed itself (twins.py's `page_hash()`: the bill's HTML from its long title on, letters and digits only, bills it names,
  Michigan's tie-bars, as one word; kept by each billtext.py as `full`), the only two with it, within 60 days, never two
  that both passed both houses when either was amended on the way; Michigan: not tie-barred to each other, the digest
  titles the same or neither changed, no appropriations bills; North Carolina: the same counties, the short titles the
  same or neither changed, no budget bills. Neither names companions. The hashes are read by GitHub's runs (the possible
  twins first, bills sharing a title with one bill of the other house, then the rest; 2023-24's possible twins too), so
  pairs join as they come: upper bounds MI 241/182, NC 139/121 (2023-24/2025-26); in samples of 70 with the texts read,
  60 and 55 had the same text, all read the same proposal (states/mi/NOTES.md, states/nc/NOTES.md). **Arizona
  (2026-12-02):** pair_up() on the Legislature's own substitutions (apps.azleg.gov's bill list, SubstBill/SubstBill2: a house
  passing the other's identical bill in place of its own on third reading; 2023-24's kept beside the chapters), a pair
  whose titles share almost nothing left apart (HB 2826 / SB 1075 of 2023): 36/22/5/52 (2023-2026), every one read
  (states/az/NOTES.md). **California (2026-12-02):** same_words() on the whole text as introduced (title and operative
  sections, from states/ca/folded_text.py's fulltext cache; the introduced version of each possible twin, an AB and SB whose
  introduced subject only they share within 60 days, read for it), refused unless neither is a placeholder, nor a Budget
  Committee mirror, and both still the same bill (subject now the same, latest digests' own sentences 0.8 alike): most
  identical introductions are spot bills amended apart; 1 and 2 pairs (2023-24/2025-26), all read (states/ca/NOTES.md).
  **Ohio (2026-12-02):** same_words() on the whole text as introduced (states/oh/twintext.py: the API's introduced HTML of
  each possible twin, a bill whose introduced long title one bill of the other house shares, hashed from the long title
  on), the long titles the same or neither amended, no appropriation bills: 27 and 46 pairs (2023-24/2025-26; 2021-22 on
  GitHub's runs), read 50/50 (states/oh/NOTES.md). **Alaska (2026-12-02):** same_words() on the
  whole text as introduced (billtext.py's `full`, BASIS's text page from the title on; possible twins, same introduced
  title, read again for it on GitHub's runs: akleg.gov refuses this computer), the full titles the same or neither changed,
  no appropriation bills: up to 81 and 89 pairs (2023-24/2025-26, measured with the cached sections), read 50/50, mostly
  the governor's bills filed in both houses by request (states/ak/NOTES.md). **Vermont (2026-12-02):** same_words() on the
  whole text as introduced (texts.py's `full`, the "As Introduced" PDF from the title on, running heads and drafting
  numbers left out; possible twins, an H and S bill with the same title within 60 days, read for it at the 30-second crawl
  delay), the titles the same now: half of 30 sampled same-title pairs had the same text (the rest differ in drafting
  details), 15 of 15 the same proposal; about 40 a biennium expected from GitHub's runs (states/vt/NOTES.md).
  **Georgia, New Mexico, Wyoming, Oregon (2026-12-02):** GA same_words() on the official title (every Code section and
  what it does), within 60 days: 60 and 57 pairs (2023-24/2025-26), every one read, the same proposal (HB 78 / SB 23 of
  2025, one signed and one vetoed, left apart). NM pair_up(mutual=False) on the LFC fiscal impact reports' "Duplicates
  Senate Bill 68" ("in part", lists and other sessions' bills don't count): 31/37/13 (2024-26), every one read. WY
  same_words() (`kind`: a House Bill pairs with a Senate File) on the introduced PDF's words from "A BILL for" on
  (states/wy/twintext.py, possible twins by catch or official title): 7/7/6 (2024-26), all read. OR same_words() on the
  "Introduced" PDF from "Relating to" on (states/or/twintext.py, possible twins by relating clause, catch line and summary,
  study placeholders left out; the rest read on GitHub's runs): 2/22/1/18 so far (2022-25), all the same proposal.
  **Arkansas (2026-12-02):** same_words() on the whole text as introduced (states/ar/twintext.py: the oldest PDF in each
  possible twin's folder on the BLR's file server, a House or Senate bill whose subtitle one bill of the other house
  shares, hashed from "For An Act To Be Entitled" on; appropriations left out), the subtitles the same or neither
  amended; two that both passed both houses amended only when their latest texts are the same too (Arkansas often passes
  both twins as two acts): 17/1/14/1 pairs (2023-2026), 9 both acts; half the same-subtitle pairs differ in their texts
  and stay apart; 20 read (states/ar/NOTES.md).
  **Measured and left unpaired (2026-12-02; each state's NOTES.md):** CO, UT, DE and ME file each bill once (ME one LD
  for both houses); CT's same-idea bills are separate members' proposed bills; ID, MT and ND's few same-title pairs are
  different bills (one drafting request each); NH (6-13 same-title pairs a year, some rival bills), OK (LegiScan's sasts
  only carry-overs; 5-7 pairs), SD (4 real pairs in 2024-26 once leadership's placeholder bills are left out), LA (2 same
  texts in 2024-26) and NV (7 and 4 same titles) too few. Congress was already
  one record (states/us/convert.py's pair_identical(), the CRS's "Identical bill").
  The further bill leads; both numbers answer. **Passed both houses only where one bill did (the owner, 2026-12-05):** a
  pair (here, and New York's same-as bills, New Jersey's identical bills, LegiScan's companions, Congress's identical
  bills, Minnesota's companions) whose copies each passed only their own house stays at passed one house everywhere
  (stage, the passage flags, Statistics, /compare/, issue pages, odds, light totals): it keeps the lead's own passage, each
  version its own (`passes`). `stalledPair` holds each copy's own facts, the lead's first (states/roadfacts.py's
  `copy_facts()`, New York's `pair_facts()`, LegiScan's: its passages in its own house, their reset, its referral to and
  report out of the other house's committee, its floor votes there; build_data.py's `stalledPairs`, the shard's 16th
  field). Its History lists both copies' steps, so the line under the road (`stalledNote()`, after rewriteNote()) tells
  each copy's own passage (2026-12-06, the owner): "The House passed HB2120 on Jan 29, 2026. The Senate passed its copy,
  SB5879 ↗, on Feb 13, 2026. Neither house voted on the other's copy." (the other copy's number links to its page as the
  panel's own links do; a floor vote on a copy in the other house is said instead of the last sentence; a passage the
  end-of-year reset undid: "..., on Jun 13, 2025, but that vote stopped counting in January 2026", New York's same-as
  pairs, 21 of 26 in 2017-26), and the state's resetNote() says nothing more. The road (`stalledLanes()`) shows the lead's
  own steps only: its own house ✓ while its passage counts; in the other house Committee ✓ only where that house's
  committee reported it out, waiting where it was referred there, else not reached (Congress's bills held at the desk);
  Floor never. test/stalled_check.js runs both on every pair; data_check's `check_stalled_panels()` holds them against
  the copies' histories. WA HB 1804 of 2021-22, SB 6166 of 2023-24, HB 2120 of 2025-26; light totals in
  docs/data-traps.md. **Every bill's road (2026-12-06):** a passage the end-of-year reset (dates.died) undid isn't
  "Floor ✓" (New York's S27 of 2025-26, passed in February 2025, back in committee since January 2026: `roadOf()`'s
  `passed()`); and a one-number bill one house passed shows "Committee ✓" in the other where that house's committee
  reported it out since (`b.secondReport`, build_data.py's `second_reports()`, the shard's 17th field), though its
  committee now reads as Rules (Washington's HB 1347 of 2025-26 and others). That report's kind (the 17th field's third
  item): "d" discharged ("Committee skipped"), "x" reported against it (stopped in committee: New Hampshire's
  "Inexpedient to Legislate"), "r" only referred there (in committee), "c"/"n" placed on the calendar or never referred.
  Congress's reports count ("Reported by Senator X", "Reported (Amended) by the Committee on ..."; "Ordered to be
  reported" only with a later report). **Road and status from the record (2026-12-06, the owner):** a house that passed
  the bill with no committee acting on it (discharged without a report, passed under suspension with no report, never
  referred, or referred only for printing) shows its committee skipped, not ✓ (`commSkips`, roadfacts.py's
  `committee_skips()`, the shard's 18th field); a bill its committee approved and sent toward the floor, then sent to or
  held in a Rules committee and never voted on, shows Committee ✓, Floor ✕ with the tip, status and Next line "Held in
  the Rules Committee; never got a floor vote" (billfacts.js's `heldOf()`; sent from Rules to another policy committee,
  it's back in committee); Maine's bills both houses passed to be engrossed show both floors ✓ and "Enactment" as the
  step not taken, "Engrossed by both houses; never enacted" (`STATE.engrossedBoth`), and a bill killed before the
  session ended says when and how (`endedNote()`). Every ✕ and "skipped" step has a tip saying what stopped it ("Referred to
  the Senate Social Services Committee; no vote", "Never voted on in the Senate", "Voted down in the House May 21,
  2026, 204–216", "The House committee recommended against it"); a bill held at the other house's desk reads "Next: the
  Senate sends it to a committee" ("... takes it up" once on its calendar). **In words, under the road (2026-12-07, the
  owner):** a skipped committee is the words "Committee skipped" (dashed, grey; no ↷ icon), its tip in plain words ("Taken
  out of committee without a committee vote", "Put straight on the Senate's calendar, without a committee": Congress's
  Rule XIV, H.R. 755 of the 119th, secondReport "c"); and every bill short of a law or veto has a sentence right under the
  road saying where it stands with dates (`standNote()`): "Passed the Senate on Mar 5, 2026, without a committee vote.",
  "Passed the House on Jan 29, 2026, but the Senate never voted on it. The Senate passed its own copy, SB5879 ↗, on Feb
  13, 2026, instead.", "Introduced in the Senate on Jan 5, 2026; it never got out of the Senate Judiciary Committee."
  The Next block's "It passed the House but not the Senate." (planFor()'s `stopped`) isn't said again. The top links'
  "·" ends the first line when they wrap at phone width. The road's lanes: the lower house always on top and the Senate
  below, whichever the bill started in (the owner, 2026-12-07, for consistency; `roadOf()`'s houses). The handoff
  arrow (approved by the owner 2026-12-07): a thin arrow for the handoff from the bill's own house's Floor ✓ to the other house's
  first step (its Committee, or its Floor when that was skipped), down for a House bill and up for a Senate bill, the lanes
  22px apart where it's drawn; none for one-house legislatures, bills that never left their house, or pairs whose copies
  each passed only their own house. Measured with test/panel_check.js (checks 4 and 6) on 18 states;
  docs/data-traps.md. "twinLaws" (a law
  that is two chapters), "twinVetoes", outcomes()' seventh count (pairs; the odds note says so where no pair both became
  law). Light history: MD and TX paired by title; FL by its Open States actions' substitution lines (states/fl/light.py,
  2026-11-29, checked against 2024-25's converter pairs) and AL by the converter's own field (both files rewritten
  2026-11-29/30: FL 2018-22 126-211 pairs a year, AL 2015-22 106-189; states/light.py's KEEP keeps "twinLaws", "chapter2",
  "twinVetoes"); IA by its light files' "Replaced by" status at build time (`light_twins()`); WA's and MO's light history
  aren't paired (WA's titles alike find its field's pairs at 78-88% precision; MO's light files keep a 36-character description, not the Senate's summary; its light-history script would have to read
  the "identical to" line from the Senate pages it already reads). data_check's check_twins()
  LOOKs at each converter's counts (`TW.STATS`) and FAILs on a pair all of one house or a number in two records. Each
  state's NOTES.md has its counts.
- **Moving between things by their names (2026-12-09, the owner: "I want that kind of ability to jump around"; mock):**
  a name is a link to this site's own page for it; a row still opens its bill in place.
  - **A bill number** links to the bill's own page (`/<st>/bill/<NUM>`). In a list row (watchrows.js: /list/, Your bills,
    the Watchlist tab) and on the issue pages (`num_button()`), the link is drawn over the number from outside the row's
    button, as the state's name is; the button keeps the number unseen for screen readers. Same tab (cmd-click for a
    new one). The state's own Bills tab too (its number laid over the row's summary); so the opened bill no longer has
    "Open on its own page" (the owner: unclear, and unlike the ↗ link beside it): its one link is "The bill on the
    Legislature's site ↗" ("on Congress.gov ↗": the profile's `billSite`).
  - **A person's name** links to their page here (`legLink()`, `legHref()`, `legA()`: sponsor lists, the "who to ask"
    rows, your own legislators in vote lines). Every row names its sponsors under the title as the Bills tab does, "Anna
    Kelles (D) / Brian Kavanagh (D)", the names links laid over the line from outside the row's button (the Bills tab:
    `sponsorsOver()`; the other lists: watchrows.js's `wr-spov`, from the status rows' sponsors, build_data.py's
    `status_sponsors()`, a page for the current session's members only). Not yet on the issue pages.
  - **Other bills in an opened bill** (nearly the same, similar, follow-up, chapter amendment, bills an action names:
    `billBtn()`, `billLinks()`) are real links to their pages that open in place on a plain click.
  - **A committee** in a version's line links this session's bills in it, the Bills list's Committee filter
    (`commLink()`, only where `DATA.commList` has it).
  - **The legislature's site** only as a small ↗ (the opened bill's top line, "This bill in other sessions"), never the
    main click.
- **State and legislator pages' previews (2026-12-12):** their og:image is the state's card (/cards/<st>.png, build_data.py's
  `page_meta()`), not the site's og-image.png, so a member's page shared on social media shows its state (the owner's
  Bluesky post of /us/ocasio-cortez/). A card per member (name, photo) would need ~7,400 images: not done.
- **Bill links with their own previews (2026-11-24, approved by the owner):** "Copy link to share this bill" (`billLink()`)
  copies /<st>/bill/<NUM> (another session: /<st>/bill/<session>/<NUM>). Link previews ignore what follows "#", so a Pages
  Function (advanced mode: tools/bill_worker.py writes lists_pages/bill_worker.js to _site/_worker.js; `_routes.json` sends
  only /*/bill/* to it, and since 2026-12-01 /issues/*.xml but each issue's feed.xml: the per-state issue feeds) answers with og: tags (the bill's number and title, its status from /status.json's pieces, the
  state's card /cards/<st>.png, made once by tools/state_cards.sh) and sends people on to /<st>/#<NUM>&share, the clean
  single-bill view (`soloOn()`: the site's home link, the state's name, the bill, "See all <state> bills"). Plain
  /<st>/#<NUM> still opens the bill in the tracker. Cached an hour; one Function request per preview or click. **With the sharer's
  side (2026-11-29, the owner):** once a visitor has picked a side, "Copy link to share" has "· with “I oppose”" beside it
  (`copyLinks()`), copying /<st>/bill/<NUM>?side=oppose (`billLink(b, side)`; without ROOT #<NUM>&share&side=oppose). The
  Function ignores ?side (its cache key, canonical and og: text stay neutral; its early script keeps the query); the panel
  then says "The person who shared this opposes it." (`linkSideLine()`), and its "Your side" starts there as a suggestion
  (`linkSide()`: outlined, "from the link; pick one to keep it"), drafting with it but saving nothing until the visitor
  picks; their own saved side wins. **The bill's title is the page's main heading there (2026-12-31, the owner, after
  her Search Console review):** the server-drawn h1 for the bill is in the loading frame, hidden once the page is ready, so
  Google, which reads the page after its script runs, found only the mast's "New Jersey Bill Tracker". `billRow()` now
  writes the opened bill's title as `<h1 class="title">` when `b.idx === ONE` on html.solo, `<div>` everywhere else; the
  CSS rule `#list .bill > summary h1.title` undoes h1's own margin, letter spacing, font stretch and balanced line breaks
  so it looks exactly as before: checked pixel for pixel against a div on desktop, phone, light and dark, this session and
  2018. (Screen readers flatten a heading inside a <summary>, as before; the panel's headings become h2 under it.)
  The site's name above it is a div there, not a second h1 (2027-01-01, Bing's Site Scan: lists_pages/bill_worker.js's
  page for search engines). Long page titles (Bing's other warning) are the bills' own titles, already cut at a word, and stay.
- **"Share" at the top of an open bill (2026-12-14, the owner: "Copy link to share" in the quiet bottom row was too easy
  to miss):** one small outlined button, a link icon and "Share", at the top right of every open bill (`copyLinks()`:
  first in fillDetail()'s panel and in a watchlist card's body, so the Bills tab, Watchlist, /your-bills/, /list/,
  person and issue pages all have it, absolutely placed, the first block beside it padded to leave it room). It copies
  `billLink(b)` and says "Link copied"; on a touch screen with a share sheet (`navigator.share`) it opens that instead.
  "with “I oppose”" sits beside it once a side is picked. Not in the bottom row any more: one place.
- **A bill's number in the address may carry its version letter (2026-12-14):** the front page's search linked New York's
  amended bills as /ny/#S6394B, which the state page's pattern (`ONE_RE`, `HASH_NUM`) didn't read, so the whole list
  opened instead of the bill (1,971 New York bills); /your-bills/ and /list/ link the full number too. The page now reads
  #S6394B as S6394 (`openNum()` compares numbers without the letter), and Nebraska's "LR5CA" and Michigan's "HJRA" too
  (the bill-page Function's `NUM` as well); the search links the number without its letter. test/site_check.js's
  "Search" step types a few awkward numbers (a letter, a twin's number, letters after or only letters) and opens every
  result.
  **Since 2026-11-28 (the owner's choice, notes/seo-plan.md) it's a real page, not a redirect**, so search engines index
  every bill: number(s), title, status words, "What it does", sponsors, the main steps. **It is the state's own tracker
  page** (the bill's session's page, read from the site's files by the Function and rewritten with HTMLRewriter: no extra
  click, the owner, 2026-11-28): the bill's title, description, canonical and preview tags (no image), schema.org
  Legislation JSON-LD, html.solo, a `<base href="/<st>/">` (the page's files are relative) and a tiny script setting
  `#<NUM>&share` before the tracker reads the address, so it opens the bill on its own and soloAddress() puts
  /<st>/bill/<NUM> back in the address bar; the bill's words go in #frameLoad (shown until the page is ready), so a crawler
  reads them without JavaScript. soloOn() guards on .solofoot, not the class the Function sets. If the state's page can't
  be read, billPage(): a small page of its own with "Open in the tracker ›". Its details come from build_data.py's seo_record() (status_inputs(); "What it does" from the
  record's summary, else bill_texts()'s statement), written beside the status pieces as data/v/<session>.<hash>.p<k>.json
  (about 30 KB gzipped each, SEO_GZ; the state's own data/status.json lists their hashes as "s", left out of /status.json).
  Per request the Function reads the state's data/status.json, the bill's status piece (twice when the number is an alias)
  and its .p piece, all from the site's own files; each page is cached by Cloudflare under the state's status.json version,
  so it's never older than the latest publish. A twin's other number (VA's SB322) shows its record with the canonical
  address of the first (HB965); an unknown number is a noindex 404 linking to the state.
  In Google (2026-12-10, the owner): the title is the state, number, years and the bill's title, without the site's name
  (Google and previews show it above); the description is where it stands, then "What it does" without its empty opening
  words (bill_worker.js's plainWhat(), firstSentence()), or the whole title where there's no summary. Every bill is in the sitemap:
  tools/sitemap.py writes sitemap-bills-<st>-<session>.xml (the state's main page's session at /<st>/bill/<NUM>, others
  at /<st>/bill/<session>/<NUM>), with sitemap.xml their index. Legislator and governor pages' h1 is the person's name
  (the site's name in their header is a div.h1).
  **Titles in the form people search (2026-12-05, the owner):** `naming()`: "<State> <NUM> (<session>): <title> · State
  Bill Tracker" ("New York S9408 (2025–26): Prohibition on chatbot toys"; Congress "U.S. Congress H.R. 2317 (119th
  Congress)", its numbers in the official H.R./S.J.Res. style), the number without its amendment letter, the session as
  the state's pages write it (status.json's "y", `P.session_label()`; build_site.sh leaves it out of /status.json), the
  title without "Relates to"/"A joint resolution" and cut near 80 characters (`plainTitle()`, `fitTitle()`). The same
  name heads the h1 ("New York S9408 (2025–26) · also A11144B"). Description: status words, last action, "Also <twin>.",
  then the first sentence of "What it does". The tracker leaves the title alone on these pages (html[data-bill-page]).
  The canonical is always the bill's own short address (?issue= and ?side= left out; og:url keeps ?issue=). JSON-LD
  (`legislation()`): Legislation with legislationIdentifier, name, alternateName, legislationType, legislationJurisdiction
  (State; Country for Congress), creativeWorkStatus, dateCreated (introduced), legislationDate only once it's law,
  legislationDateVersion/dateModified (last action), sponsor (Person), abstract, and sameAs: the legislature's page for
  the bill (the profile's billUrl, run by lists_pages/billurls.js with "own" in write_status(), the .p record's sixth
  item; none where the profile only has an aggregator's). Google has no rich result for Legislation, so it stays plain.
- **"Passed the Senate · floor votes over" (2026-12-06, the owner, from the shared-list mock):** a bill that passed one
  house, in a session still open on paper whose floor votes are over (New York's S9072A: passed the Senate Feb 10, floor
  votes ended in June, it dies December 31) says so in its status words, everywhere they're shown (billfacts.js's
  `factsOf()` `floorOver` and `words()`: the state page's rows and panel, the bill's page, and through the build's status
  rows Your bills, shared lists, search and issue pages). Decided by the profile: `floorVotesEnd !== false`, the floor
  votes over (watchrules.js's `floorVotesOver()`), the bill still alive (not died by `diesAfterFloor`), not carried over
  or ended; the words "floor votes over" are the profile's `floorOverWord` where a state sets one. Stage 2 only: bills
  still in committee keep their words (the break is said once, in the notice and the "Out of time" heading). On
  2026-12-06 the live status rows had 1,084 such bills in New York 2025, 135 in Washington 2025, 82 in Virginia 2026 (fewer
  once bills carried over are left out), 72 in Tennessee 2025 and 41 in Vermont 2025; none elsewhere.
- **Shared lists: no side by default, sections, Sort by, the state's name (2026-12-06, the owner's complaints about the
  Earth and environment list; built as a mock on a branch, not live):** (1) **No side unless the author chose one.**
  Lists saved since then carry `sides: 1` and write "+" for support, "-" for oppose, nothing for no side (the Worker's
  cleanList(); common.js's `sideOf()`/`listBills()`). An older list (no `sides`) reads as it showed before: no sign is
  support on a group's list or one with a bill opposed, else no side; named.js's `upgrade()` rewrites a list this browser
  made in the new form when read, so it's saved so the next time it's sent (the editor's "Clear all sides" then clears
  them). A bill without a side shows no word on /list/, "Add all to my watchlist" gives it none, its card suggests none
  (embed.js asks "2026.~A1234", tracker.html's `EMBED.noSide`). The editor's control is Support · Oppose · No side; a
  bill added starts with none.
  Starred's shared list (yourbills.html) writes the same form. (2) **Sections:** `sections: [{title, first}]`, a heading
  before the bill `first` (its code without sign), at most 50, each as long as a list's title; kept apart from `bills`
  so every count and older reader is unchanged. A save from a page that doesn't send `sections` keeps the headings still
  before a bill on the list; a bill taken off moves its heading to the next bill (named.js's `unhead()`). The editor shows
  headings among the bills (rename, "Remove heading", "+ Heading" above a bill; ↑/↓ past a heading moves a bill into the
  next section). (3) **Sort by** on /list/ and a list's tab on Your bills (one menu since 2026-12-15, the owner: "a lot to look at all at once"; on Your bills a followed list's line has "Following ▾", a menu with Add the N still moving to my watchlist and Stop following, then Share ▾ and Email me updates, kept in view, at its right): Sections · State (a list of several states' bills) · How far
  along. (2026-12-09, the owner: every list opens in its author's Sections, else State, else How far along; a choice lasts
  while the page is open and isn't kept (`abt:listsort`, per list until then, is cleared on load); "Coming up", the
  watchlist's groups, is no longer a list's sort: the state Watchlist tab and Your bills' Starred keep their own groups.)
  **Latest action** (2026-12-12, the owner) comes after How far along, as on Starred: the newest action first (the day
  of the step the row names, `stepDay`), under Today, This week and Earlier (watchrows.js's `LATEST_GROUPS`,
  `latestGroupOf()`, `lastOf()`; listview.js's `groupsOf()`), with the groups column, "Jump to" and Collapse all as for
  the other sorts; its groups open unfolded (the newest at the top is the point). Deadline and Your side stay the
  watchlist's.
  Under State each state's name in its heading links to the state's tracker (/ca/, Congress /us/, DC /dc/), looking like
  the heading, underlined on hover or focus; the heading's chevron is its fold button and a click elsewhere on the heading
  folds it too (watchrows.js's `g.href`, `.wr-sec-a`). **"Only bills still moving (N)"** (2026-12-09, the owner), a
  checkbox beside Sort by: leaves out the laws and the bills that didn't pass, in every sort; a section left with no
  moving bills is hidden and the column follows; "moving" is `stepOf()` in `KINDS[0]` (common.js: on a governor's desk,
  passed both houses, passed one house, in committee), the same as the groups' "Still moving" label. Off at first, one
  setting for every list in this browser (`abt:listmoving`); shown only when some bills are moving and some aren't. The
  list's add link adds only the moving bills not on the watchlist yet, ticked or not: "Add the 27 still moving to my
  watchlist", "Add all 90 to my watchlist" when every bill is moving, none when no moving bill is left to add
  (`ListView.addMoving()`, both pages). A list's rows show the last action's words with its day on both pages, a new
  action too (`allActs`). **The order inside every group (the owner, after the mock):** bills still
  moving first, the furthest along at the top (on the governor's or President's desk, passed both houses, passed one
  house, in committee), then the laws, newest first, then those that didn't pass (died, then vetoed), newest first
  (list.html's `progress`). Inside sections, an author who moved a bill by hand in the editor keeps their own order (the
  list's `order: "author"`, set by ↑/↓, cleared by the editor's "Order by progress instead"; kept when a save doesn't send
  it). State: Congress first, then states A to Z, full names, by state alone even on a list with sections (2026-12-06, the
  owner: keeping the sections with states inside looked the same as Sections). How far along: Sent to the governor (or President), Passed both
  houses, Passed one house, Not yet through either house (in committee or waiting for a floor vote), Became law, Didn't pass. Under Sections (not in the author's own order) and inside each state, a group with bills of two kinds or more has small grey labels, "Still moving · 3", "Became law · 2", "Didn't pass · 1" (died, out of time, vetoed or voted down: one honest name; `parted()`). Under Sections, State and How far along each heading is a button (a chevron, aria-expanded) that folds its group to its name and count, kept per list and sort in `abt:listfold` ({slug: [section names], "slug|state": [...], "slug|stage": [...]}, the last 200; [] once all are open); a sort this browser hasn't folded yet opens with every group closed when it has 3 or more, like a table of contents, and fewer stay open (2026-12-06, the owner; Coming up is one list by date); since 2026-12-16 (the owner, on a 24-bill list opening as three closed headings) only on lists of more than 30 bills, and by How far along only the groups whose bills are all done; "Collapse all" / "Expand all" at the right of Sort by where two groups or more fold. Drawn by watchrows.js's `opt.groups` (parts: `.wr-lab`). (4) Every row on /list/ names its state in full above the number ("New Jersey",
  "Congress"; `opt.fullState`), not the grey "NJ" badge; Your bills and Watchlist tabs are unchanged.
- **A list's saves keep its sections and sides (2026-12-09, after the owner's Earth and environment list lost its 11
  headings and 4 unsided bills became support):** pasting the list's key into Your bills' "Have a list's key?" kept only
  its title, bills, intro and notes, with a signature in another form ([title, bills, intro, notes]); named.js then read it
  as a pre-sides list (`upgrade()`: every unsided bill on a group's list became "+") and, the signature never matching,
  sent it at once with `sections: []`. Now every copy taken from the Worker is kept whole (named.js's `fromWorker()`, used
  by connectNamed and refreshLists on Your bills and by the editor through `merge()`), and a copy whose signature is in an
  older form (`stale()`) is never sent as it stands: it's rebuilt from the Worker's copy first (`sync()`, `merge()`), keeping
  only bills, title, intro and notes changed here. The Worker (`guardSave()`) keeps a list's headings when a save sends
  none while they're still before its bills, unless the editor says the last one was taken off (`dropSections: true`), and
  keeps no side on the bills when a save turns every unsided bill (3 or more) to support at once. test/lists_save_check.mjs
  (in check.sh).
- **Shared lists: headings and the open bill kept in sight, each state's "How" (2026-12-08, the owner; a mock on a
  branch first):** (1) Under Sort by's groups (Sections, State, How far along) each group's heading (`h2.wr-sec`) is
  `position: sticky` at the top of the window while its bills scroll by, until the next one takes its place, with a rule
  under it while stuck (watchrows.js's `pinNow()`: `wr-stuck`). (2) **The pinned bar on lists.** The state page's bar
  (tracker.html's `pinBill()`, `.pinhead`) is drawn only on the Bills list and a bill's own page: a list's card is drawn
  by the state's page inside a frame sized to the whole card (embed.js's Opener), so nothing in it ever scrolls and a
  sticky bar there can't stick, and a card (`inCard`) never draws one anyway. So the row draws its own: watchrows.js puts
  `.wr-pin` (number with the state's name, title, status, "Close ▴") first in each row's `.wr-emb`, sticky under its
  section's heading, taking no room, shown (`wr-pin-on`) once the row has scrolled under the heading and until the end of
  the card; clicking it closes the bill (the row's own button) and goes back to the row. The same rows, so the same bar
  on Your bills and each state's Watchlist tab (tracker.html's `toggleRow()` keeps it when it redraws the card; embed.js's
  `open()` adds its slot after it). Heading z-index 6, bar 5: above the frames laid over rows in browsers without
  `moveBefore` (`#frames`). (3) **Each state's "How a bill becomes law".** On a list of several states the state's name
  above each number is a quiet grey link to that state's How tab (`/<st>/#how`, Congress `/us/#how`) in a new tab, with
  "↗" (watchrows.js's `howLink()`); a link can't be inside the row's button, so the name in the button keeps its place
  unseen (`.wr-ghost`, its words for screen readers in `.wr-vh`) and the link is laid over it. A list of one state says it
  once at the top, after the state's name: "How a bill becomes law there ↗". (4) **Odds:** a list's open bill shows the
  same "Next:" block and odds line as its state's panel (checked on the live site 2026-12-08: HR 9734 "6% of bills get out
  of this committee.", MI SB 760, MA H 4832, OH HB 469); laws, vetoed and dead bills have none, as on the state's page, and
  where a leader decides (NC H 565, IL HB 35) the panel gives that reason instead. 43 of the AI list's 70 bills are
  decided. (5) **Odds on the closed rows (the owner chose it, 2026-12-08):** a shared list's rows, on /list/ and on Your
  bills' list tabs (not Starred, which stays the state's Watchlist tab's rows), say the step's odds in grey under the title
  and note, in the opened bill's own words ("6% of bills get out of this committee."), hidden once it's open. The
  sentence is in one copy, billfacts.js's `oddsLine()`, which tracker.html's `stepOdds()` now calls (its omnibus lines,
  `omniComm()`/`omniStuck()`, stay the page's); the build writes it into the status row's last column (bill_labels()'s
  fifth, run by lists_pages/billlabels.js with the current session's `insights` steps, odds and waiting: core["oddsIn"]),
  for a live bill that can still move (the "p" flag), where `BillFacts.stepNow()`, the plain cases of the page's
  `roadOf()`, can tell the step; it says nothing where it can't (in committee in both houses, a stalled pair, passed in
  different versions, reported out of or held at the other house, approved and held in Rules) or where the committee's
  bills go into omnibus bills (insights.omnibus), and the opened bill says it. A bill whose panel gives a reason instead
  (a leader decides) still shows the step's odds on its row. test/row_odds.js compares every current bill's row with the
  page's own sentence on a local build. **More air (2026-12-08, the owner chose this of three mocks: the row felt
  crammed):** the odds moved to the status column, under the stage, in a few words (watchrows.js's `shortOdds()`: "5% get
  out of committee", "69% pass the floor vote", "51% get out of Senate committee", "60% become law" for bills still
  waiting for the governor; any other sentence whole), the full sentence as the line's title; the middle column holds
  the title and note alone. These rows (`wr-roomy`, set with `opt.rowOdds`) have a little more room between their lines,
  and the status column's last action and deadline each on its own line, neither bold ("Approved with changes · Dec 7,
  2026" / "Session ends Jan 11, 2028"). "Session ends" stays. Turned down: the sentence kept in the middle, smaller with
  its number in bold, and a small meter beside the stage (it looked like the stage bar). Starred and each state's
  Watchlist tab are unchanged.
- **A list's sections on Your bills (2026-12-08, the owner chose it; the sticky headings approved):** a list
  (one's own or followed) whose author divided it into sections is drawn by them on Your bills too: "Sections" first in
  Group by (watchrows.js's `groupBar(…, {sections})`), the same groups and order as /list/'s Sections (common.js's
  `sectionGroups()`, with `stepOf()`, `progress()` and `parted()` moved there from list.html; onelist.js's
  `opt.groupsOf(rows)`); another choice is kept per list (`abt:yb:secoff`, the lists read by another way; since the same
  day a list's tab uses the list's own Sort by, below, and both are gone). Under the
  selected list's name in the column, its sections with their counts, smaller and indented, each going to its section
  (`jumpTo()`: the section's top at the top of the window, its sticky heading not covering its first bill); the one at the
  top of the window is marked as you scroll (`secSpy()`). Narrower than 900px, where the column is a menu: a "Jump to a
  section…" select above the list (`#secSel`, not sticky: the owner turned down a sticky one). A "Sections:" row of links on
  /list/ was mocked and turned down (2026-12-08).
- **The column follows the grouping, on /list/ too (2026-12-08, the owner approved a mock with this change):** the links
  under the list's name are its groups as the bills are shown now, not only its sections: on /list/ by Sort by (Sections;
  State, "California 14"; How far along, "Became law 7"), on Your bills by Group by (Sections, Deadline,
  State, Your side), for every tab, Starred too. A link goes to its group (opened if folded on /list/) and never changes
  the sort; the group in view is marked as you scroll, whatever the sort; narrower than 900px the menu above the bills
  follows the same way ("Jump to a section…", "a state…", "a group…"). Shown where there are two groups or more, so a
  list with no sections gets it under State or How far along. /list/ has the column at 900px and wider, headed by
  what it lists (Sections, States, Stages; the same heading under the list's name on Your bills, `SecNav.links(xs, head)`, 2026-12-09), the page widening to 1010px like Your bills. One copy, common.js's `SecNav`, reading
  the groups from the bills as drawn (each group a `<section>` with its heading: `SecNav.groups()`); its styles in
  common.css (moved from yourbills.html). Your bills redraws the links when the selected tab's bills are drawn again (a
  MutationObserver on the rows' boxes, `navAgain()`, only when the groups or counts changed).
- **The shared list's top, reorganized (2026-12-08, the owner asked for it):** the title, then what the list is about
  (its introduction), then one quiet line, "A list by Judith Hubbard · 107 bills · updated Dec 8" (the year only when it
  isn't this year); then one row of actions: Follow as a real button ("Following ✓" once followed; pressed again, it
  unfollows) with "Add all to my watchlist" as a link beside it ("All on your watchlist", with "Take them off" when
  that applies), then Share ▾ (the owner, 2026-12-08: visitors pass lists on too), the same menu as the maker's (common.js's
  `sharePop()`: Copy link, email and social links (Preview only where the menu is off the list's own page, 2026-12-09),
  for the list's /by/ address when it has one, else
  /list/<slug>; nothing in it is the maker's alone, the key and "Use this list on another device" are on Your bills); on a
  list made in this browser, Edit and Share ▾ instead. What they say ("It's in Your bills.", Add
  all's Undo, the take-off's question) is on its own line under the row (`#msg`). "Made this list?" is at the bottom
  of the page, above the footer. The "Follow this list" prompt above the bills is gone from this page. Sort by and
  Collapse all share one line above the bills (on a phone, Collapse all at the right of "Sort by:"), with "Write to
  your legislators…" under them.
- **A list on Your bills looks and works as its own page (2026-12-08, the owner: "the standalone one is better organized
  and has more controls"):** a list's tab (one's own or followed) has the /list/ page's top, Sort by and groups, drawn by
  one shared module, lists_pages/listview.js (`ListView`; build_site.sh puts it in both pages): the list's name (hidden
  narrower than 900px, where the button above names it), its introduction, "A list by … · 61 bills · updated Dec 8"
  (`factsHtml()`), then a row of actions: on a followed list "Following ✓" (pressed, it unfollows and leaves Your bills),
  the add link ("Add the 27 still moving to my watchlist", above) and Share ▾, their messages on their own line (`.lmsg2`); on a list made here "Rename or add
  bills" and Share ▾. Sort by is the list's (Sections · State · How far along, for the visit, above),
  "Only bills still moving" beside it, with the groups folding and "Collapse all" (`abt:listfold`), and Remove on each row of a
  list made here; the rows name their state in full (`fullState`). What stays Your bills' own: the column of lists with
  each list's groups under its name, the news box ("61 with news since you last looked", Mark all as seen), New on rows,
  "Write to your legislators", the key for another device. Starred keeps its Sort by (Deadline · State · Your side ·
  Latest action). The introduction (both pages): shown whole when it's one paragraph of 280 characters or less; a longer
  one shows the start of its first paragraph and "More", then "Less" (`introHtml()`; the owner, 2026-12-08: a collapsed
  "About this list" took nearly as much room as a one-sentence introduction). onelist.js's `opt.view(rows)` gives the
  rows' groups and folds when they're drawn (it replaced `opt.groupsOf`).
- **The list's name over a stuck heading, on a phone (2026-12-08, the owner chose this of two mocks):** narrower than 900px,
  where no column names the list, a section heading stuck at the top of the window (`wr-stuck`) has a small grey line
  above its name, "AI bills that I'm watching ›" (watchrows.js's `opt.listName`, `.wr-secof`), on /list/ and Your bills'
  list tabs. An inline version ("AI bills · Jobs, housing, lend…") was turned down.
- **Suggestions to a list's author (2026-12-09, the owner approved it):** every shared list's page (/list/<slug>,
  /by/<group>/<short>; any list, a group's or not) has a quiet "Suggest a bill or a change ›" under its actions, which
  opens a short form in place: "Your suggestion" (required, up to 1,000 characters), State (required, a select of
  Congress, the states and DC, the list's own state chosen on a list of one state's bills: the author weighs where a
  suggestion comes from), "Bill number (optional)", "Your name (optional)" and "Email, if you'd like a reply" with "Only
  the list's author sees it." (the owner's wording; entering an email is the consent to a reply, no checkbox). Sent, it
  says "Sent to the list's author." Nothing is shown publicly. **The author** sees them where the list's key is: on Your
  bills, "3 new suggestions" under the list's name in the column (opens the list's tab with them shown) and under the
  list's actions in its tab; on the list's own page in a browser holding its key (lists made in the editor or Your bills,
  or shared from a state's Watchlist tab). Each: the date, state, bill, name, email (a mailto link) and the message, with
  Mark read and Delete; "Mark all read" when more than one is new. Code: lists_pages/suggest.js and suggest.css (put in
  list.html and yourbills.html by build_site.sh). **Storage and spam checks** (the lists Worker; routes in
  docs/hosting.md): `suggest:<slug>` holds the newest 200; a hidden field only robots fill in (answered as sent, kept
  nowhere), at most one link in the message and none in the name, 5 a day to one list from one address (counted under
  a hashed address in `rate:sg:...`, expiring after two days; no address is kept with a suggestion), 40 a day to one list
  in all (KV's 1,000 writes a day: each suggestion is two). Deleting a list deletes its suggestions. The admin backup
  (`/admin/export`) includes them. test/lists_suggest_check.mjs (in check.sh) checks all this.
- **County resolutions as suggestions (2026-12-16, the owner):** she forgot to add the two bills Tompkins County's
  Resolution 2026-260 urged the Governor to sign. `tools/county_resolutions.py`, weekly (county-resolutions.yml,
  Wednesdays), reads the county Legislature's meetings on its iqm2 portal (robots.txt: one request a minute, kept), its
  adopted resolutions (all but budget adjustments, contracts and appointments: titles needn't sound like legislation),
  and each one's RESOLVED clauses for New York bill numbers ("S.1004-B (Brouk)/A.5567-B (Simon)" is one bill). A bill
  not on the county's list (`COUNTIES`' "list": empty until the 2027 list is made; a county with none is skipped) and not
  suggested before goes to the list as a suggestion from "County resolutions check", saying what the resolution asks
  (sign, veto, pass, oppose); it adds nothing itself, since a resolution may oppose a bill. In the suggestions box on
  Your bills, a suggestion with a bill number has "Add to the list" (suggest.js `codeOf()` finds the site's record from
  any number given, newest session first; `NamedLists.add()`), which also marks it read. Meetings whose votes aren't
  posted yet are read again the next week; what was read is in tools/county_resolutions.json. Another county on iqm2 is
  one more entry in `COUNTIES`.
- **Shared lists' own addresses and previews (2026-12-05, the owner):** a list's link is /list/<slug> (common.js's
  `listPath()`/`listLink()`, tracker.html's `listUrl()`, the lists Worker's feed and admin links), not /list/#<slug>,
  which previews can't read. The same Function (`_routes.json` includes /list/*; bill_worker.js's `listPage()`) reads the
  list from the lists Worker (public view, header `X-Link-Preview` so a group list's views aren't counted; kept 5 minutes
  in Cloudflare's cache) and serves list/index.html with og:/twitter: tags: the title, "9 bills in New York[, from
  <group>]. " plus the introduction (else "See where each one is and what's next."), og:url, and /cards/<st>.png when all
  the bills are one state's (else the site's card). A missing or hidden list: the plain page with status 404 (the page
  says "List not found"); the Worker unreachable: the plain page, 200, not cached. list.html reads the slug from the path
  or, for older links, after "#" (on the public site it then shows /list/<slug> in the address bar). Local copies
  (http/localhost, no Function) keep making /list/#<slug> links.
- **Group lists' named addresses (2026-12-08, the owner approved them after a mock):** a list made with a group's invite
  code can have a short address, statebilltracker.org/by/<group>/<short> (/by/judith-hubbard/earth,
  /by/judith-hubbard/ai), and the group a page of its lists, /by/<group>: each visible list's title, its introduction's
  first line, how many bills and when it changed, newest change first. Quick anonymous lists keep /list/<random>.
  - **Names.** The group's part is its slug: the invite code's `slug` (codes made since this feature store one, from the
    group's name, or one given with `POST /admin/codes {"slug"}`, `-2` added if another group has it), else the group's
    name slugified (codes made before). The list's part is the short name its editor picks in the list editor's
    "Short address" field (edit.html: the site and group in grey, the full address below it, saved by its own "Save
    address" button since it changes the link; on a phone the field shows /by/<group>/ alone): lowercase letters,
    digits and hyphens, 1 to 40, not starting or ending with a hyphen, unique within the group (another group may use the
    same name). Empty clears it (the list goes back to /list/<slug>). A group list gets none by itself.
  - **Storage (the lists Worker).** The list keeps `short` and `gslug`; the key `by:<gslug>` holds `{group, lists:
    [slugs], names: {short: slug}}`. `names` keeps every name a list has had, so a renamed list's old address still
    reaches it and forwards to the new one; a name is taken while the list holding it is stored; deleting a list takes it
    off `lists` and frees its names. A group list joins `lists` when it's made; lists made before 2026-12-08 joined
    through the one-time backfill (`python3 lists_admin.py by-backfill [--dry]`, `POST /admin/by-backfill`, 200 keys a
    request, safe to run again).
  - **Requests.** `PUT /lists/<slug>/short {"short"}` with the list's `X-Edit-Key` (the editor), `PUT /admin/lists/<slug>
    {"short"}` (`lists_admin.py list-short SLUG SHORT`), `GET /by/<group>` and `GET /by/<group>/<short>` (a group list's
    opening counted as a view, as `GET /lists/<slug>`). The short name is apart from the list's saved payload (named.js's
    `payload()`), so saves and the 10 seconds between them are unchanged. `publicView` adds `gslug`, `short` and `by`
    ("by/<group>/<short>").
  - **Pages.** The site's Function (bill_worker.js's `listPage()` and `groupPage()`; routes in docs/hosting.md) serves
    /by/<group>/<short> as the list page with og:url and a canonical link at that address and the list's slug in
    `<meta name="list-slug">`, and forwards /list/<slug> of a list with a short name, and an earlier short name, to its
    address with a **302** (temporary for now, the owner: browsers keep a 301 for good while names can still change),
    the query kept. list.html shows "A list by <group>" under the title, the group's name a link to /by/<group>, then
    "Made this list?" below it, and on the public site puts the list's own address in the address bar when it was
    opened at an older one (/list/#<slug> too). Copy link, Preview and the share icons (common.js's `listPath(slug,
    by)`, `sharePop()`) use the short address in the editor and on the list page; Your bills' and the state pages'
    share boxes still give /list/<slug>, which forwards. Feeds stay at /lists/<slug>/feed; a feed's channel link and the
    admin page's View use the short address.
- **A list that moves keeps its old address (2026-12-16, the owner: the Tompkins County list, shared in a Google Group,
  became a group list):** a list made again with an invite code gets a new slug and its old one is deleted; both
  editors (Your bills' and edit.html's "code" action) delete it with `?moved=<new slug>`, and the lists Worker then keeps
  `moved:<old slug>` -> the new slug (`markMoved()`, only to a group's list that exists; the old list's pending
  suggestions go along). Reading the old slug gives the new list (`movedList()`, following a few moves), so
  /list/<old> forwards to the new short address and list.html puts the new address in the address bar.
  `lists_admin.py list-delete <old> <new>` does the same for the owner.
- **Links in a group list's notes and introduction (2026-12-16, the owner):** a web address (http, https) becomes a
  link in a new tab; words just before it ending in a colon are its text ("Resolution 2026-57: https://…"), else the
  address is shown short. A note's link is a span inside the row's button (a link can't work inside a button):
  watchrows.js's `noteLinks()` and a capture-phase click listener open it; a real link follows the button for the
  keyboard, shown only when focused. listview.js's `linked()` does the introduction. The editor's empty note and
  introduction boxes say how in their placeholder.
- **Search engines and lists (2026-12-10, the owner):** a group's lists and its "Lists by" page may be indexed (the Function
  drops list.html's noindex when the lists Worker's answer has `gslug`) and are in /sitemap-lists.xml (the Function, from
  the Worker's `GET /by`). A list made without a code, shared by its link alone, stays noindex.
- **The star and the list button on every bill row (2026-12-05, the owner, after a mock):** every row (a state's Bills
  and Watchlist, Your bills, shared lists, issue pages' lists and map panel, the front page) has the star (the
  watchlist) and beside it, for everyone, the list button (lists_pages/named.js), side by side in the same place whatever
  is under them (tracker.html's `rowStar()`/`.rowicons`, watchrows.js's `.wr-icons`, issues_site.py's `rowButtons()`;
  40px each to tap on a phone). Tips: "Add to your watchlist" / "On your watchlist"; "Add to a list" / "On one of your
  lists" / "On 2 of your lists" (spoken names add the bill's number). On a list, the icon is a teal outline with a light
  teal fill, quieter than the gold star. Its menu lists the browser's lists with checks and ends with "New list…": a name
  box and "Make", which makes the list with the bill on it (POST /lists, as the editor), kept in `abt:lists` like the
  editor's. The side taken is one coloured word under the icons ("Support" green, "Oppose" red; nothing when none); the
  Support/Oppose buttons left the rows, so the side is chosen in the opened bill's "Your side". "Lists" left the card.
  The owner had moved the list button off rows into the card on 2026-11-19; it came back quiet, for everyone.
- **The watchlist's rows: news, the side's colour, Edit, Group by (2026-12-05, the owner):** the same on Your bills
  and every state's Watchlist tab (lists_pages/watchrows.js, rows.css). "N with news since you last looked" folds open
  (closed at first) to one line per bill: its number (with its state on Your bills), what happened, the day; a line
  opens that bill's row and goes to it; "Mark all as seen" stays. **New is one idea per bill:** a bill is new when it
  has an action (not paperwork) after the day this browser last saw it, wherever that was (`WatchRows.news`: a starred
  bill's day is its star's `seen` in abt:<st>:watch, which the state's pages keep; any other bill's, abt:billseen,
  `{"ny:2025:A7620": day}`; a bill shown the first time, not starred, starts as seen; `see()` writes both). It shows on
  every row where the bill is (Starred, the person's lists, followed lists, the state's Watchlist tab), each list in the
  column counts its own, and opening the bill (in any list, or on its state's page: `markSeen()`) or "Mark all as seen"
  clears it everywhere. Looking at a list's tab no longer clears its news (only a followed list's "added since" mark,
  abt:tabseen, which was moved into abt:billseen once: abt:billseen:moved). The side is in words under the number (2026-12-06,
  the owner: the coloured strip down a row's edge and its key were unclear, both gone): "You support", "You oppose", "You
  supported · now law" for the reader's own; "This list supports", "This list opposes" for a list's (2026-12-09; "List supports" before; watchrows.js's `sideWords()`,
  `opt.sideWho`); nothing without a side. **One message to your own legislators** (same day, in place of "2 of these need
  Sen. Thune. Copy one message about all 2" above each group, which named leaders and chairs who aren't the reader's and
  mixed sides): one quiet line at the top of a list (the Watchlist tab, Your bills, /list/), per state where the reader
  set their legislators and took a side on some of its bills, "Write to your senators and representative about the 3
  Congress bills you support or oppose ›" ("you support" or "you oppose" when all the reader's sides are the same, 2026-12-07, the owner), opening one drafted message to them, bills grouped by the reader's side, with
  "Email them" (where their emails are known) and "Copy" (tracker.html's `writeMine()`, `embedWrite()` for the list
  pages through the state's frame, embed.js's `Opener.write()`, watchrows.js's `writeHtml()`). Nothing without
  legislators set. Leaders and chairs stay in each bill's card. **As a button above Sort by (2026-12-09, the owner):** under
  Sort by in the same link style it read like another sort choice, so it is an outlined button, one per state, stacked,
  above Sort by with space under it (the page's `.wr-wslot`: list.html, Your bills' Starred and lists' tabs, the state's
  Watchlist tab), and shorter: "Write to your legislators about 8 New York bills ›" ("your members of Congress" for
  Congress); who exactly is on the draft's "To" line. **Pills, only live bills, and the governor (2026-12-12, the owner):**
  the stacked buttons were heavy and obtrusive, and her New York button said 33 bills after the session had ended: it
  counted every bill she took a side on, laws, vetoes, dead bills and bills on the governor's desk too. Now one quiet row,
  "Write one message to:" and a small pill per draft (13px, rounded, thin navy border; wraps on a phone; filled while its
  draft is open; aria-expanded), e.g. "New Jersey legislators · 3", "New York legislators · 5", "Governor Hochul · 12"
  ("Your members of Congress · 2"; DC "Your Councilmembers"); legislators' pills first (Congress, then the states A to Z),
  then the governors'. A pill opens its draft below the row, one at a time. `writeMine()` returns a list of drafts: the
  legislators' has only bills still before the legislature (`planFor()`'s actionable: not out of time or ended, not passed
  both houses, not folded into another bill; or a veto still open to override, Nevada); the bills waiting for the
  governor (on the desk, or passed both houses where the card asks the governor, `plan.gov`) get a second draft, "Dear
  Governor Hochul," ("Dear Mr. President," for Congress: `EXEC.dear`), "I urge you to sign" / "I urge you to veto"
  grouped as the legislators' draft. It needs no legislators set (the governor is everyone's), has no email (governors
  take messages by form) and shows the governor's contact links (`GOV_REACH`) beside Copy. Laws, vetoes, dead and
  out-of-time bills and amendments past the floor are in neither; nothing shows when no bill with a side qualifies. The
  list pages ask a state's frame only for sided bills not ended or law, where the reader set legislators or the bill
  passed both houses. A list's tab on Your bills shows the same rows as its page: a list
  made in this browser is read as a list of several states' bills (its copy here has no `state`), so its notes show and
  Sort by offers State (2026-12-09: the owner's own lists showed no notes on Your bills).
  **No side unless the reader chose one** (2026-12-06): a watchlist entry that is just a date (from before sides were
  kept) reads as no side, not support (tracker.html's loadWatch(), status.js's entryOf(), welcome-ny.html); a bill carried
  to its new number keeps its side or none; "Add all to my watchlist", a followed list's Add all, another device's list
  and a state's shared list bring only a side the list states ("-", or "+" on a list with `sides`: common.js's
  `explicitSide()`), never an older list's support with no sign (its editor's default). Stars made before 2026-11-17 on a
  state's page, and before 2026-12-05 on /list/ and Your bills, saved "support" and still show it.
  **No star on the person's own rows** (Starred, the state's Watchlist tab, lists made here; `noStar`):
  a quiet "Remove" is always under each row's number (since 2026-12-09, the owner: "Why should I have to click Edit to
  edit my own watchlist?"; it was behind an "Edit" beside "Group by"); a removed bill stays greyed with
  "Removed · Undo" until the page is loaded again (Undo puts a list's bill back in its place: `NamedLists.insert()`). The
  opened bill's card no longer has its own "Remove from your watchlist" (2026-12-09, the owner: it doubled the row's
  "Remove", and every row that opens such a card has one). Stars stay on the Bills tab, search results, other people's
  lists and issue lists. **"Group by: Deadline · State · Your side"** replaces "Group by state" (abt:groupby, shared with
  the state's Watchlist tab, which offers Deadline and Your side); Your side is Support, Oppose, No side yet, each in
  the deadline order. A list's "Edit" link to the editor is now "Rename list or add bills" ("Rename or add bills" until 2026-12-10: it read as renaming bills).
  **A star never picks a side** (2026-12-05, the owner): a bill starred anywhere (a shared list, Your bills, the front
  page) has "no side yet" until the person picks one in its card. "Add all to my watchlist" (/list/, a followed list on
  Your bills, a shared watchlist link) copies the list's own side only where the list states sides (a group's list, or
  one with a bill opposed: `showStance()`); otherwise no side yet.
- **Your bills' column folds (2026-12-11, the owner):** a click on the name of the list in view folds its sections away and
  back (▾ / ▸ after the name; `SHUT`, not kept); the Issues tab lists the issues followed under it the same way, each
  opening its row. The small "Sections" heading above them is gone there (the list's own page keeps it).
- **A list's top, calmer (2026-12-11, the owner: "a lot to look at"):** on Your bills a list's actions are all links
  ("Rename list or add bills", "Following ✓", Share ▾, Email me updates), and "Write to your legislators ..." is the one
  button, right under them; a line; then the news, Sort by and the bills. In the news box every row reads the same way:
  what happened with its day under it, then the title with its number under that (a step on the matching bill, "A 11669:
  Referred ...", puts that number beside the bill's own: "New York S 10685 / A 11669"); a bill added to a followed list
  says "Added by list owner" (it was blank, or an old action).
- **The news box grouped, Sort by and Latest action (2026-12-08, the owner; a mock for her yes):** opened, "N with news
  since you last looked" lists the news grouped by what happened and when, "Sent to the governor · Dec 4" once, then
  each bill it happened to by its title, cut at a word before about 90 letters (watchrows.js's `cutTitle()`), the number
  small after it (she doesn't know bills by number; one line per bill had repeated "S 4574B Sent to the governor · Dec
  8, 2026" nine times). On a wide screen the heading is on the left and the titles in one column on the right (a grid);
  on a phone, the titles under the heading. A title opens its bill's row, as before; "Mark all as seen" stays. A row
  with news no longer has its bold "Sent to the governor · Dec 4, 2026" line (the status column beside it and the box
  above both say it): the "New" badge stays, and on the state's tab the step's odds in grey. "Group by" is now **"Sort
  by"**, as /list/ says it, on the right of the list's count ("40 bills in 2 states" on Your bills, "12 bills" on the
  state's Watchlist tab), with Edit; the news box and "Write to ..." come under it. On a phone the sort goes under the
  count. **"Latest action"** is a new choice (the owner asked for it on 2026-12-08, beside the news box; until then the
  watchlist offered the deadline order and Your side only): the newest action first, under Today, This week (the last
  seven days) and Earlier. Kept with the other choices in abt:groupby, site-wide, so Your bills and every state's
  Watchlist tab stay in step.
- **Add all's Undo (2026-12-08, the owner clicked Add all by accident: 98 bills, no way back).** On /list/ and on a
  followed list's tab in Your bills, "Add all to my watchlist" says "Added 98 bills to Your bills. Undo" (on Your bills,
  "to Starred"), and the Undo stays after a reload for 7 days (30 until 2026-12-09, the owner), as "You added 98 bills from this list to your watchlist
  on Dec 8. Undo ×", until it's used, dismissed with its × (a button, "Dismiss": `BulkWatch.forget()`) or none of those bills is still on the watchlist. Undo takes off exactly the bills Add
  all put on that are still there. Kept in abt:bulkwatch (site-wide; common.js's `BulkWatch`): per list, the last step
  ("add" or "off"), its time and the watch entries it added or took off. **Taking a list's bills off again** (for an Add
  all made before this was kept): when every bill of a list (two or more) is on the watchlist and there is nothing to
  undo, the line says "All on your watchlist · Take them off"; that asks first, "Take 98 bills off your watchlist? 9 stay:
  2 you wrote about, 7 on your other lists. Take them off · Cancel", and is undone the same way. A bill stays when the
  person wrote about it (abt:<st>:log), noted why it matters (abt:<st>:why, or a note on the list shared from that state,
  abt:<st>:pubtext:<session>), picked a side other than the list's, starred it before sides were kept (an entry that is
  only a date), or it's on another list made in this browser (abt:lists) or followed here (abt:follows' `known`).
- **Every bulk add asks first (2026-12-09, the owner: "Add 258 more to watchlist" from a filtered list, and its Undo
  vanished when the filter changed).** "☆ Add N to watchlist" on a state's Bills list, "Add the 27 still moving to my
  watchlist" (or "Add all 90") on /list/ and a followed list on Your bills, and a shared state list's "Add all to my
  watchlist" each turn into "Add 258 bills to your watchlist? Add · Cancel" in place (no browser dialog; focus moves to
  Add; common.js's `BulkWatch.askAdd()` on the list pages). The Undo right after an add stays. (A lasting "Take them off"
  line for a state page's add, abt:<st>:bulkadd and a `bulk` time on each entry, was built and dropped the same day: with
  the question first it wasn't needed. Both pages delete what it kept on load.) **Other ways back the same day:**
  unfollowing a list on Your bills says "Stopped following “…” Undo" above Starred until the page is loaded again; a log
  entry deleted with its × shows "Deleted · Undo" in its place until the page is loaded again (`LOG_GONE`); the list
  editor's "Clear all sides" says "Cleared 12 sides. Undo" until the next change.
- **Filed again (2026-12-07, the owner approved it 2026-12-06 and asked for it 2026-12-07; notes/todo.md item 0):** a bill
  that dies with its session is often introduced again in the next under a new number, and stars and shared lists keyed
  "session:number" would point at the dead one. **Matching** (refiled.py, called by build_data.py's `refiled_links()` after
  the cross-session links): each state's converter already links a bill to its earlier versions (`prev`: the
  legislature's own "previous version" fields in New York, New Jersey and Pennsylvania's "Former HB"; text alike in
  California, Texas, Virginia, Washington, Illinois, Ohio, Oregon, Connecticut; the same title with the same lead sponsor
  elsewhere, LegiScan's states and Congress too). A link is offered as "filed again" only when: the old bill didn't become
  law and isn't a placeholder (`shell`); the new one is in the first later session that has a version of it and is the
  only one there (or the only one by the old bill's lead sponsor); it isn't the same number a year on (a bill carried
  over: Virginia's continued, New Hampshire's retained); and `sure()`: the same lead sponsor with titles sharing half their
  words (or one bill's title the other's summary, Pennsylvania's memo titles), or another sponsor with the same title word
  for word, five words or more, three for a named act ("BENES 2.0 Act", Casey's, then Ruiz's). `found()` adds what the
  converter missed: the same lead sponsor's title in the next session, 80% of its words the same, one such bill (Congress's
  "Arctic Refuge Protection Act of 2023" → "... of 2025"; never budget or placeholder bills). A bill filed again whose new
  version died and was filed again goes to the newest (`chain()`). **Measured by hand (2026-12-07)** on 2023→2025 (annual
  states 2025→2026), 30 random matches per family: the legislature's own links (NY, NJ, PA) 29 right, 1 doubtful (PA's
  Safe2Say amendment → "Anti-Hate Crimes Package"); same title and sponsor (GA, MD, WI, KY, FL, CO, NH) 28 right, 2
  doubtful (generic titles by another member: Georgia's cigarette tax); text alike (CA, TX, VA, WA) 28 right, 2 doubtful
  (California's "Insurance: the California FAIR Plan Association." by another author); LegiScan (TN, OK) 28 right, 2
  doubtful (Oklahoma's "Crimes and punishments; increasing penalties for certain unlawful act" by another member);
  Congress 30 right. None plainly wrong in the samples; Kentucky's 363, checked against the LRC's summaries, about 5 wrong.
  What `sure()` drops was mostly wrong (a different bill by the same member: TN's "Fundamental Right to Reproductive Health
  Care Act" → "Maternal Health Care Protection Act"; a stock heading by another: CA's "... credits: educator housing" →
  "... credit: childcare"). Recall, against the dead bills with a same-sponsor bill of nearly the same title next session
  left unmatched, about half of which are real refiles: about 98% (official links), 93% (Congress), 89% (text), 80%
  (titles), 65% (LegiScan; Oklahoma's titles change); refiles by another member under a new title aren't found. The build's
  log says per session how many ("filed again: 2023: 196 (left out: ...)"); test/data_check.py LOOKs at the counts and
  FAILs on a bill "filed again" as itself or after becoming law. **Data:** the link is marked on both bills' entries in
  their histories (a sixth item, 1: `b.earlier`/`b.later`, the shards and the hist part), and the old bill's status row's
  later version is the newest filed-again version ([session, number]; before this, any later version, "Back in"): no new
  files. **Pages:** a dead bill's panel (and so its bill page) opens with "Filed again as HB 123 in 2027–28 ›" ("Filed
  again" dotted: `refiledLine()`), and its sponsors and your legislators aren't asked to reintroduce it. The state's
  Watchlist tab: `carryBox()` says "A bill you watch from 2025–26 was filed again this session, with a new number" with
  "Watch the new one" (or "... ones") and "No thanks"; it moves each star, with its side (none if none) and the day last
  seen, to the new bill, and does the same for Virginia's continued bills (until 2026-12-07 it added the new ones beside
  the old). Your bills (watchrows.js's `wr-again` line under the row): "Filed again as HB 123 (2027–28) ›" and "Watch the
  new one" (onelist.js, yourbills.html's data-again), nothing more once the new one is starred. A shared list's visitors
  see the line with the new bill's star; its editor (lists/edit/) "Switch to the new bill", which puts the new number in
  the old one's place with the list's side ("+"/"-"), its note (notes are keyed by bill) and its heading (a section's
  `first`), and offers nothing when the new bill is on the list already. **Another member (the owner, 2026-12-08, approving
  the feature):** when the new bill's lead sponsor isn't the old one's, every one of these lines names them, "Filed again
  by Rep. McClain as HB 395 in 2025–26 ›" (refiled.py's `by_whom()`: the profile's `TITLES` for the new bill's house and
  the last name; none for a committee): the old bill's history entry carries the name in place of the 1, and its status
  row's later version a third item ([session, number, "Rep. McClain"]). The same sponsor: the wording as before.
- **Your bills' lists as a column, in the person's order (2026-12-05, the owner chose it over three rows of tabs after
  mocks):** on /your-bills/ the lists are a column beside the bills, like email folders (lists_pages/yourbills.html,
  900px and wider; the page widens to 1010px so the bills keep 760): Starred and Issues, a thin line, then every list
  made here or followed, mixed, each name in full (two lines at most, the whole name on hover), its count in a quiet
  column, an amber dot when something on it is new, and "+ New list" last. Followed lists carry no mark (hover says
  "Followed list from …", as the list's summary line does). Narrower, one button at the top names the list in view
  ("Your lists · 7" above it, with an amber dot when another list has something new, and a round arrow) and opens the
  same column as a menu. The order is the person's: drag a list (mouse: past 5px, a line marks where it lands, Esc
  cancels; touch: the ⋮⋮ handle at once, or a 350 ms long press, so a swipe still scrolls), or Alt+↑/↓ on a focused list
  (announced, "School funding, 2 of 5"); ↑/↓ move between lists. Starred and Issues stay first. Kept in localStorage
  `abt:yourbills:order` (slugs; named.js's `NamedLists.order()/setOrder()/ordered()`), the first time frozen from the old
  newest-change-first order; a list made or followed later goes at the end. The same order is used by the "Lists" menu
  beside a bill's star (`NamedLists.lists()`) and a state Watchlist's "Your lists with … bills" line (`followedHere()`).
  The row of tabs, its "More lists" menu and abt:yourbills:recent are gone.
- **One opened bill in every view (2026-12-05, the owner approved steps 1 and 2 of notes/bill-views-review.md):** the
  Bills tab's panel and the bill's own page (`fillDetail()` + `nextSteps(b)`) and the watchlist card in every frame
  (`watchCard(x, true)`: the Watchlist tab, Your bills, /list/, issue pages) now offer the same things. **Your side** is
  the panel's widget (`sideLine()`, `data-panelstance`) in every card, starred or not, so a draft never assumes support;
  an unstarred bill's side is kept in `abt:<st>:stance` and choosing it doesn't star the bill; on someone else's list
  the list's side is pressed as a suggestion ("from the list; pick one to keep it"). The card's "Next:" block keeps the
  step's **odds** (the bare `nextSteps()`; the Watchlist row's own odds line hides while its card is open, rows.css). In a narrow card the road scales down a step at a time (`.next` is a container, `zoom`) so the governor's step fits at 375px. **"The bill on the Legislature's site ↗ · Open on its own page"** is one line
  at the top right of every opened bill (`topLinks()`; the own-page link only on the public site, hidden on that page;
  embed.js's footer "Open on this site's … page" is gone). **"+ Log an action"** is in the panel's footer too, and on
  someone else's list the visitor's own "Your actions", log and legislators show (the log handlers are the document's).
  A shared "I oppose" link keeps `?side=` when the address is rewritten (`soloAddress()`). The front page's star tips say
  "Add to your watchlist" / "On your watchlist" like every other star. **Issues and Topics on the bill:** at the bottom of
  every opened bill, after the folds (History, Who sponsors it, Similar bills) and just above "+ Log an action · Copy link
  to share", the same place whether or not the bill has a "What it does" (`topicLine()` in `fillDetail()`; until
  2026-12-09 at the foot of "What it does", the owner moved them after a mock), "Issues: Earthquakes · Data privacy" (each to the state's own page, /issues/<id>/<st>/, its count "· 896 bills in 50 states ›" to every state's, since 2026-12-30: the "#<st>" the national page never read; public
  site only; "(one part)" for an issue it's on through one section; in an issue page's frame that issue first, "(this
  page)", not a link; a large bill whose main parts name their issues lists only "Other issues") and "Topics: Labor ·
  Housing" (each to the state's Bills list with that topic, `#v&topics=labor`, handled in place on the state's page). The
  topic tags left the "Who sponsors it" fold. The ids are each bill's shard's 15th field (build_data.py's `issue_ids()`,
  from the same cached matches as write_issues(): `issue_matches()`, run before the split), the names `issueNames` in
  the stats part.
- **Amendments' own steps, explainer and results (2026-11-28, the owner):** with "Only constitutional amendments" the
  sidebar shows amendment steps, not bill stages (tracker.html's amendStep()/renderAmendSteps(), the filter state.astep):
  In committee, Passed one house, Passed the first round (two-Legislature states: "Must pass again in 2027–28"), Going to the
  voters, Done (Delaware, no popular vote), Approved / Rejected by voters, Went to the voters (no result entered), Out of
  time, Died; each amendment is in one step, so the counts add up. How has a "Changing the constitution" tab
  (amendTab()/renderAmendPic(), from the profile's amendmentOnce/amendmentNext/amendmentDone/amendmentVote/ballotEvenYears).
  Voters' results are entered by hand, only from an official source read (an election board or secretary of state):
  states/<st>/ballot_results.json, {"<session>:<number>": {"election": "2025-11-04", "result": "approved" | "rejected",
  "yes": 52.1, "source": "<url>"}} (build_data.py's ballot_results(); entries without a source are ignored). The status
  then reads "Approved by voters (November 2025, 52% yes)" (billfacts.js's resultWords()).
  **What the record can't show (2026-12-02, after an audit of every amendment shown as going to the voters):** an entry
  can also be `"result": "removed"` (a court took it off the ballot or voided it: {"date", "words"?}, "Removed from the
  ballot by court order (June 2026)"; ND SCR 4008 of 2025, UT SJR 10 of 2023, AZ HCR 2040 and 2048 of 2026, VA HJ 4 of 2026),
  `"withdrawn"` (by the Legislature: CA SCA 2 of 2021, ACA 13 of 2023; Maryland's are read from the record, a later bill
  "Withdrawing and repealing a certain proposed Constitutional amendment": states/md/convert.py's `withdrawals()`, the
  record's `offBallot`), `"scheduled"` (the election it goes to, where the state's rule would guess wrong: CA ACA 7 of 2025,
  November 2028; LA SB 68 of 2026, April 17, 2027; ballotLine() then says that day), and on a result `"challenge"` (TX HJR 99
  of 2021, SJR 3 of 2025: "...; certification challenged in court"). b.ballotResult is [result, yes %, day, words,
  challenge]; removed and withdrawn are the sidebar's "Taken off the ballot" step (Ended). Classification fixed at the
  source: NC's 2023 Appropriations Act (keywords alone now count only for a bill never presented to the governor), OK's
  Article V convention resolution, AL's amendments needing three-fifths of each house (HB 151 of 2024 "adopted" 20-15), AZ
  SCR 1040 of 2024's stale short title (`TITLE_FIX`), and paired records showing the companion's later steps (KS HCR 5004's
  "Died in committee", AL HB 210's "Carried over": states/twins.py's `left_behind()`). data_check's wording check LOOKs at
  amendments shown as sent to the voters with no result or correction and an election over 60 days past (what still needs
  one), and compares the rule's election month, not only its year, with an entered result's.
  **Laws referred to the voters (2026-12-03, the owner: "mark them as sent to the voters and add their results, as
  Colorado does"):** statutes, bond acts and tax questions a legislature passed on condition the voters approve them.
  Colorado's converter marks its own (`ballot`: a bill "Adopted", not sent to the governor, SB26-135); every other one is an
  entry in the state's ballot_results.json with `"referred": true` and the usual result and source (or `"scheduled"` with
  its election before the vote), and states/referred.py's mark() (build_data.py's compute(), data_check) sets `ballot` and
  stage 3 on that record, whether or not the governor signed it first (most bond acts are signed). So it reads "Passed both
  houses; goes to the voters", then "Approved by voters (November 2024, 54% yes)", its picture ends at "Voters", and it
  isn't counted as a law; a signed one's grey line and History say
  "Signed ...; sent to the voters" (referredWord(); "Enacted" without a signature in the record: Oregon's HB 2004). Entered after a search of every state's sessions shown (official canvasses, a second
  source agreeing): NJ S2293 of 2018 (2018 Public Question 1, school bond), ME LD 416, 912, 1156 (2024 bond Questions 2-4)
  and LD 86 (2024 Question 5, the flag), GA HB 808 of 2024 (Referendum A), AR SB 421 of 2025 (2026 Issue 4, water bonds),
  CO's signed TABOR questions (HH, II, JJ, KK, LL/MM), CA AB 531, SB 326, AB 247, SB 867 (2024) and SB 417, SB 42 (November
  2026, "scheduled" until the Statement of Vote) and SB 895 (March 2028), NM HB 308 of 2024 and HB 248 of 2026 (bond
  questions), OR HB 2004 of 2023 (Measure 117), NV SB 428 of 2023 (no result: the canvass is behind a bot block). Left as laws: bonds authorized inside a budget bill (Rhode Island's
  every even year, H 7225 of 2024 and H 7127 of 2026, Article 5; New York's 2022 Environmental Bond Act, Part NN of S 8008
  of 2022), since the budget itself is law whatever the vote; advisory questions (Illinois 2024, SB 2412; Wisconsin 2023, SJR 4) aren't laws. data_check
  FAILs on an entry naming no record or one that never passed both houses; wording_check.js LOOKs at referred laws with
  no result 60 days after their election.
  **Arizona's (2026-12-10)** are concurrent resolutions, marked `ballot` by its converter whatever their stage, so one that
  stopped early shows as any bill would, with "Voters" as its last step (states/az/NOTES.md). Where a session has both
  amendments and such laws, the sidebar's row and the filter say "Measures for the voters". /compare/ leaves them out with
  the amendments; the Statistics tab counts them among the bills introduced, as it does amendments, never as laws.
- **Constitutional amendments (2026-10-31):** shown in every state where the data has them, tagged "const": as bills (PA, MD),
  concurrent resolutions (NY), or joint resolutions the converters now include (OH, WA, IL, GA, MI, WI; CA, OR, AZ, TX, CT,
  NJ, MA, VA in progress). Each state's profile.js says how they pass (`amendments`, `amendmentOnce`, `amendmentVote`,
  `amendmentFinal()`, `amendmentAgain()`) and when the voters decide (`ballotEvenYears`, `ballotYear()`, `ballotLine()`
  when the resolution names the election: OH, WI). They never reach the governor's stages, even where the state logs the
  governor receiving them (GA numbers them as Acts). **2026-12-02:** Colorado's concurrent resolutions (HCR/SCR, read
  from the resolutions' list by states/co/fetch.py), Vermont's Proposals (from the Legislature's API; records "SPR3",
  shown "PR 3", a two-Legislature state with `amendmentNext`), and Connecticut's second adoptions ("RESOLUTION APPROVING
  ...", HJ 1 of 2023) are now kept; voters' results entered for Colorado 2024 (I, J, K) and Vermont 2026 (Props 3, 4).
  Alaska, Massachusetts, Michigan, Montana and Rhode Island already kept theirs: none passed both houses (or Montana's 100
  combined votes, or Massachusetts's joint session) in 2023-26, which the records show correctly.
- **Committee votes by member (2026-12-02; notes/committee-votes-survey.md, the survey of the states without them):** a
  record's committee votes are `[house, "C", committee, day, yes, no, [[member, code], ...], result]`; only votes on the
  bill's own question (a recommendation, or a motion against the bill turned round), never amendments, with the result
  (vote[7]) where the count says otherwise. Added: **Arizona** (apps.azleg.gov's BillStatusStandingAction, one request a
  bill within the webmaster's terms; committee members from each committee's latest roll call; 2023-24's merged into
  the Open States records by bill number, about 1,650 requests filling in at 300 a run: states/az/NOTES.md).
  **Louisiana** 2026: failed motions to report and involuntary deferrals kept with their result (states/la/NOTES.md).
  **Idaho**: roll calls read from the committees' minutes PDFs (states/id/minutes.py, states/id/NOTES.md).
  **New Hampshire**: the Docket's committee report tallies, no names (states/nh/NOTES.md).
  **Vermont**: the calendars' "(Committee Vote: 5-3-1)" tallies, no names (states/vt/calendars.py).
  **Congress, the Senate**: the roll call on reporting a bill printed in the committee's written report (S. Rept.),
  member by member, from GovInfo (states/us/committee_reports.py; 118th and 119th: 224 roll calls, 222 named; most
  reports say voice vote). The House's recorded-vote documents are PDFs: not read (states/us/NOTES.md).
  **Texas** House: every record vote to report a bill, by name, from the House committees' minutes on capitol.texas.gov
  (states/tx/minutes.py, the owner's approval of 2026-12-02; failed motions to report kept with vote[7] "F"); the Senate's
  minutes give tallies only (states/tx/NOTES.md).
  **Congress, the House** (2026-12-02): the roll call on reporting a bill that a House committee's written report (H.
  Rept.) prints as a text table (House Rule XIII clause 3(b); Ways and Means, Transportation and Infrastructure, Rules),
  put on the markup's tally of the same committee and count (committee_reports.py's `house_votes()`, convert.py's
  `house_report_votes()`); many committees print the table as a picture, which isn't read (states/us/NOTES.md).
  **Minnesota** House: roll calls from the committees' minutes, taken only when a member asks, failed motions kept
  (states/mn/minutes.py, states/mn/NOTES.md). **D.C.** (2026-12-02, the owner's decision to read the committee reports
  the LIMS API links, though lims.dccouncil.gov's robots.txt bars /downloads/): each report's "Committee Action" section,
  every member's vote on the committee print and report, read once on GitHub (states/dc/reports.py; a report of a
  committee "with comments", like the budget acts', isn't the bill's own vote: states/dc/NOTES.md). Checked and not
  possible now: Georgia (the Daily Report's "Committee
  Actions" carry no tallies), Minnesota's
  Senate (names only in a few Rule 12.10 reports a year).
  **Connecticut** (2026-12-10): the joint committees' vote tally sheets, listed on the FTP site (states/ct/tally.py,
  states/ct/NOTES.md); `STATE.jointVotes`: a committee vote holds both houses' members.
  **Florida's House** from 2026 (2026-12-10): its committee vote pages, read by number (states/fl/house_votes.py,
  states/fl/NOTES.md).
- **What changed since a bill was introduced (New York, 2026-12-02, the owner; notes/version-diffs.md):** a bill with an
  amended print (S620 -> S620A -> ...) gets a fold under History, "What changed since it was introduced · 3 amendments,
  the last Jan 21, 2026" (· "Largely rewritten in S8852B" when one print changed more than half the words). Inside: a
  short plain list of what changed between the bill as introduced and its current print (the sponsor's memo's own words
  when its "difference between original and amended version" section has any, "From the sponsor's memo", else what a
  program can state: the effective date, numbers, sums, dates and years as whole phrases, definitions added, dropped or
  changed, clean list additions, one- or two-word swaps, cross-references counted; else "Section 1 changed (the education
  law)"), then a switch, "Changes marked" (struck grey, light blue added: `--vd-add`, not gold) / "Clean" (the changed
  passages as they read now; a rewrite opens on Clean), unchanged text collapsed, "Full text of S620C ›"
  (`STATE.versionUrl`), and "Each amendment", one fold a print ("S620C, Jan 21, 2026: takes effect in 180 days instead
  of right away"). Data: states/ny/version_diffs.py in the New York download (one Senate API request,
  `fullTextFormat=TEMPLATE`, per bill with a new print, 5 minutes a run; texts and records in the Actions cache,
  data/ny/version_texts_<session>.json.gz and version_diffs_<session>.json.gz; `RULES` reworks every record from the
  saved texts, no requests); states/ny/version_diff.py reads and compares the prints. The build (public pages only; the current
  session's page and the one before it, 2026-12-03: people still look up last session's bills when a new one opens; a
  past page's lines are in its `more` file) puts each bill's line per print in its shard (13th field, `b.vdiff`, `vdOf()`), the details in diff pieces
  "d0", "d1" ... in data-parts (`diff_pieces()`, DIFF_GZ 40 KB, by the number's hash: `vdiffPiece()`), fetched when the
  fold opens (`vdiffFill()`, `vdiffBody()`). Nothing shows for a bill without a record. A record with numbers in both
  houses shows the first number with one.
  - **California (2026-12-03; states/ca/NOTES.md, notes/version-diffs.md section 6):** the same fold and page code.
    California's versions have no letters, so the profile names them (`STATE.vdNames(n, v, day)`: "Amended in the
    Senate", "Largely rewritten in the Assembly, Mar 19, 2026", "Full text of AB2656 on the Legislature's site" →
    `versionUrl()`, its bill text page); New York's default stays `S620C`. Each amendment is read from the version's own
    marks (California prints what an amendment adds and strikes against the previous version) where they reproduce the
    previous version's text exactly, else word by word as New York's (`how` in the records: marks, words, whole); the
    whole history is always word by word. Its own plain lines: urgency clause added or dropped, the vote it needs, an
    appropriation, the new subject; sections named by what their opening line changes ("section 4996 of the Business
    and Professions Code", "adds section 3558.10 to the Government Code", "the Legislature's findings"); sections merging
    the bill with another bill's (SEC. 1.5) one line. The top line, as New York's memo: the other house's floor
    analysis's paragraph on its amendments (the Senate's "Assembly Amendments", the Assembly's "Senate Amendments"),
    labelled "The Senate's amendments, from the Assembly's floor analysis." (`mf` in the record; the page's default stays
    "From the sponsor's memo."); when the bill was also amended in its own house the rules' lines stay under it. Data:
    states/ca/version_diffs.py in the California download (fetch.py, after the text match, until 22 minutes into the
    run; data/ca/<session>/version_texts.json.gz and data/ca/version_diffs_<session>.json.gz in the Actions cache);
    pieces of 80 KB (`DIFF_GZ` in states/ca/profile.py, build_data.py's `diff_pieces()`), about 95 files for 2025-26.
  - **Texas, Washington and New Jersey (2026-12-03; notes/version-diffs.md section 7, each state's NOTES.md):** chosen
    from ten states measured (population, how often bills are amended, each version's text from an allowed source).
    Shared code in states/version_common.py (New York's comparing and plain list with each state's effective-date
    sentence and section names; `record()` leaves out a version with the same text as the one before; `work_out()`,
    `for_page()`); each state's reader in its version_diff.py, its fetching in its version_diffs.py (run by fetch.py,
    a time budget a run, each file read once; texts and records in the state's Actions cache). The legislature's own
    account of an amendment leads that amendment's list and the whole history's (`memo`/`mf` in a step, `memos` when
    several have one; tracker.html's `vdMemos()`): Texas's House committee bill analysis of a substitute ("Comparison of
    introduced and substitute", "From the House committee's bill analysis ..."), Washington's bill reports ("Compared
    to Original Bill:", the Senate's "Effect of changes made by ... (First Substitute):"), New Jersey's committee and
    floor statements ("Committee amendments:", "From the Assembly Health Committee's statement."). Versions named by
    each profile's `vdNames()`: Texas "House committee version", "As the House passed it", "Final version"; Washington
    "Substitute", "Second substitute, amended on the floor", "As passed by the Legislature"; New Jersey "Amended in an
    Assembly committee", "Amended on the Senate floor", "Senate committee substitute" (record codes "R2.SF", "U1.S").
    "Full text" links go to each bill's page on the Legislature's site. Pieces of 80 KB. Texas and Washington from
    2025, New Jersey from 2024 (its current and last session's pages). After the coordinator's review (2026-12-03,
    every state): the bill's own marks against current law ("[words it deletes]") are muted in "Changes marked" and
    left out of "Clean" (`vdLaw()`, `.vd-law`); a passage longer than about 90 words shows about eight lines and "Show
    more" (`vdCut()`; it replaced the 60-word clip); the amending clause a section's line already names ("RCW
    49.12.390 and 2017 c 303 s 3 are each amended to read as follows:") is left out of the passages (version_common's
    `trim()`); a section that amends existing law, added to or taken out of the bill, says "amends RCW 39.04.350" /
    "it amended ..." (`amending()`); a number whose only change is its paragraph's label isn't a line.
  - **Illinois (2026-12-05; notes/version-diffs.md section 8, states/il/NOTES.md):** the same shared code; the texts
    from the General Assembly's file repository (introduced, engrossed, enrolled, and an adopted amendment that replaces
    the whole bill), only those a bill needs (its status file says which amendments were adopted), 10 seconds a request,
    40 minutes a run. Each step is led by the Legislative Reference Bureau's synopses of the amendments it took in.
    Versions: "As the House passed it", "As both houses passed it", "House Committee Amendment 1"; "Full text" links go to
    the version's file in the repository. From 2025. data_check's `check_version_diffs()` checks every state built on
    version_common.py.
  - **North Carolina (2026-12-10; notes/version-diffs.md section 9, states/nc/NOTES.md):** the same shared code; each
    edition's HTML from ncleg.gov (Edition 1 on, then the ratified bill), for the bills with a second edition only, 2
    seconds a request, 8 minutes a run. Each is compared as the law would read with it, as Illinois's (the law's struck
    words left out). No official account: the staff's summaries describe each version, not the change. Versions:
    "House committee’s version", "Amended on the Senate floor", "Conference committee’s version", "As both houses passed
    it". From 2025.
  - **Michigan (2026-12-10; states/mi/NOTES.md):** the same; the texts as introduced, as each house passed it and as
    both did, from the Legislature's file server, one request a second, 8 minutes a run. Compared as the law would read.
    A section is called by its number in the law it amends: "Section 1115 added (amends the Michigan liquor control code
    of 1998)" (a section newly in the bill is shown whole, though most of it may be current law). An "enacting section"
    (effective dates, tie-bars, repeals) keeps that name; a tie-bar's new bill number isn't spelled out. In North Carolina,
    Michigan and Ohio, whose sections are long, "Other changes in section 105." says when the list doesn't cover a section.
  - **Ohio (2026-12-10; states/oh/NOTES.md):** the same, from the Legislative Service Commission's API (never the
    legislature's, House's or Senate's sites): as introduced, each committee's and each house's version, a conference
    committee's. The two sections that only list the Revised Code sections amended and their old versions repealed are
    left out. "New title" is the end of the long title ("regarding electric vehicle charging stations"). In Ohio and Michigan,
    which print a whole section of current law to change a few of its words, a section added to or taken out of a bill
    counts, for "largely rewritten", only the words it changes (version_common.py's `marked()`); Ohio's HB 378, one small
    section plus a long list of license-plate funds with one line added, isn't a rewrite.
- **Laws it changes (New York, 2026-12-03, the owner; notes/statute-links.md):** a fold under "What changed", "Laws it
  changes · Insurance Law and 2 other laws" (or "· Education Law § 7209", "· Tax Law, 3 sections"). Inside: the sections
  grouped under each law, one line each, the number linked to the Senate's page for it
  (nysenate.gov/legislation/laws/EDN/7209: its current text) and its heading in words; "new section", "repealed",
  "replaced" or "renumbered" in grey where the bill doesn't just amend it; up to ten lines, more as eight and "Show all
  N"; then "Links open the Senate's copy of each law as it reads now." (and "As the bill it amends would leave them." for
  a chapter amendment). The sections come from each bill's law code (`lawCode`, "Amd §§3216 & 3221, Ins L; add §4406-j,
  Pub Health L", the Bill Drafting Commission's; states/ny/law_refs.py's `parse()`), the headings from the Senate's law
  trees (states/ny/law_heads.py in the New York download: one request a law, again after a week; sections a tree leaves
  out asked one at a time; data/ny/law_heads.json.gz in the Actions cache). A section a bill adds has no heading or link
  unless the bill is law (docs/data-traps.md). Session laws ("Chap 108 of 2016") and the New York City Administrative
  Code and Charter aren't listed (no Senate page). The build (current session, public pages only) puts the fold's line in
  each bill's shard (14th field, `b.lawSecs`: [sections, [law ids], location, flags]), the rows in law pieces "law0",
  "law1" ... in data-parts (`law_pieces()`, LAW_GZ 40 KB, by the number's hash: `lawsPiece()`), fetched when the fold
  opens (`lawsFill()`, `lawsBody()`), and the laws' names in the stats part (`DATA.lawNames`). 2025-26: 12,451 of 13,845
  records have a section; the text in place was left out (about 9 MB a session, stale weekly).
- **Generated sentences in plain words (2026-12-06, the owner's approval of a wording review):** odds stay percentages
  (the owner: "keep the percentages"), in plainer sentences: "83% of bills that pass both houses become law", "In past
  years, 62% of bills still waiting for the governor on December 5 became law"; bills about one place, person or group at
  95% or more: "Nearly every bill like this one ... becomes law once both houses pass it." A committee's pass rate is said
  one way, `commOdds()`: "23% of bills get out of this committee." (the panel, both-houses committees, How's committee
  cards). The governor's deadline is said one way,
  `dueWords()`: "Deadline: about Dec 16" (row, panel head, Next line, Your side, Watchlist; no "(est.)", no year when it's
  this year's). Each profile's `passedBothNext()` is one short sentence ("it goes to the governor, who has 6 days to sign
  or veto it.") with the legal detail as a TERM tip (`term`, `tip`). History: a tally that names every seat says "every
  member voted", a unanimous committee vote is only its tally; a floor vote off a passage line says what it was
  (`floorVoteWhat()`: "House vote", "Assembly accepted the Senate's changes"; Congress's labels in its `voteWhat()`, its
  passage votes joining "Passed the House"); the first line names house and number when there are two versions
  (`introLine()`); the committee's floor line names its house (`floorWords()`). Stage 2 reads "Passed the Senate" ("... only"
  once over). The odds chart and Timing say "became law", not "signed". Congress's Watchlist groups read "In Congress: ends
  ..." and the profile's `passedBothHead`. test/wording_check.js (6b) FAILs on the old phrases.

**Special sessions (2026-12-10, the owner; Mississippi first).** A special session's bills are shown with their year's,
labeled, and kept out of the statistics. The number carries the session: "HBXC1" is the third special session's HB 1
(the house's letter first, the type, X, A for the first special session, B the second ..., the number), because links,
stars and lists need letters then digits. People see "HB 1" over "3rd special" in a row and "HB 1 (3rd special)"
elsewhere: billfacts.js's `specialOf()` and `numText()`, tracker.html's `SN()`, issues_site.py's `shown()` and
bill_worker.js's `special()` (the same rule in each). A converter marks the record `xs` (the session's place in the
year); build_data.py's `apart()` leaves it out of the statistics, /compare/, the governor's past sessions, the last floor
vote and legislators' numbers, as it does placeholder bills. A special bill is "live" for three weeks after its last step
(watchrules.js's `special()`), whatever became of the regular session; while it is, the sidebar counts it as "In special
session" under Still in play (`stageKey()`, 7) and the note above the list says lawmakers were called back. A state may
set `noGovernor(b)` (Mississippi's redistricting resolutions, in effect once both houses adopt them) and gets a third
argument, `special`, in `govDeadline()`.
For any other state, states/special.py does the converter's part: `Special` (a session that is the year but knows its
code), `together()` (reads each special session with the state's own reading, renumbers and marks its records); Arkansas's
convert.py is the model. A special session's records need their own `link`s, and a profile that writes `v.p` should
write `SN(v.p)`.
The LegiScan states (2026-12-14): `legiscan_convert.load_all()` reads LegiScan's own special sessions (Oklahoma) and
Tennessee's blocks of numbers (6001, 7001 ...) with their regular session; states/LEGISCAN.md, "Special sessions".
The old years' light files hold them too (2026-12-10): `states/light.py --specials ST [SESSION]` adds them, already
numbered "HBXA1", marked `xs` and with their own link, changing nothing else in the file (states/LIGHT.md, "Special
sessions").

**Bills that skip the governor (2026-12-10, the owner).** A profile's `noGovernor(b)` (Mississippi's joint resolutions
redrawing a house's districts, Constitution sec. 254) makes the road end at the second house's floor vote ("Takes effect if it passes" beside it, no step: the vote itself puts it in effect), and
BillFacts.noGov() draws four progress blocks, not five (issues_site.py's pips() the same); adopted by both houses, they
say "Adopted by both houses", never "Became law". The House's and Senate's maps are separate measures, not one bill: each
links the other with its status (`sister`, sisterLine()), and `simOwn` on a record keeps them from being called "nearly the same" (or one
"became law as" the other). What the map does is told from the resolution's own stated rules (convert.py's `REDRAWN`,
read by hand), never as "gerrymandering" in the site's own voice.

**2027 pages reworked (2026-12-29, the owner: "pretty unwelcoming", and "think about how links into and out of the page
should work"):** what happens next comes first ("The 2027–28 session opens January 6." No bills yet, they'll appear as
filed), with *Find your legislators* (/your-legislators/?st=<st>, which opens with that state chosen and saves nothing until
a county or address is picked), *Follow an issue* (/issues/) and a link to the current session's bills; then the members;
the balance of power on the side (below on a phone) as its sentence, the seats table folded under "Seats before and after
the election". The way in: the year buttons, and now a line in the current session's notice, "The 2027–28 session is next:
see who's in it ›" (tracker.html, from the data's `emptyNext`).

**2027 pages: the balance of power before there are bills (2026-12-10, the owner: "people can see changes in the balance
of power, even though no bills will be there yet").** A state with no 2027 bills yet gets a light page at /<st>/2027
(one file, no bill app), reached from its year buttons and the phone's session menu, never the main page: each house's
seats before the election and in 2027, the governor, the change in words, and one sentence on what it means.
build_data.py's `next_page()` writes it under the state's own header; `next_session.py` has its contents, and
`empty_session()` decides (the session covering 2027 is after the current one and has no bills). Once bills are
downloaded the ordinary page of prefiled bills takes the same address, with the balance as its party line
(`power_line()`, "In 2027: Senate D 20–10 (was R 17–13)"). The data's `emptyNext` gives the page's script the button
(renderSessions()); the session stays out of `DATA.sessions`, so nothing else counts it. New Jersey has none (its 2026–27
session covers 2027); Louisiana, Mississippi and Virginia elected no legislators in 2026, so theirs say so and show the
current members. The seats are states/elected_2026.json's, before and after (its `_about` says where from; the page links Wikipedia, plus
a seat's own source where `sourceAlso` names one), which the
front page's "From January" map reads too; correct a number there. Vacant and undecided seats are shown as such;
Nebraska's house is nonpartisan, Alaska's are coalitions.
  **Members (2026-12-11, the owner):** under the balance, "Members in 2027" lists each house's members (party, seat, "New",
  a link where they have a page here), closed until opened, with a box to find a name or place. next_session.py's
  member_lists(): the state's own contacts_2027.json once downloaded; this session's members where none were elected; else
  states/elected_members_2026.json, read by hand, 2026-12-11 (tools/elected_members.py, states/us/elected.py: Wikipedia; South Dakota's Legislature,
  Vermont's Secretary of State, MultiState for Illinois, Rhode Island and Utah, where Wikipedia's
  table repeats two winners) and matched
  to elected_2026.json's party totals, plus the senators who weren't up. A list under 90% whole isn't shown.
  Independents' caucus: `caucus` in elected_2026.json's chambers (Congress's only).

**Mistakes on a person's page (2026-12-10, the owner):** each legislator's and governor's page ends with "See a
mistake? Tell us", an email to statebilltracker@gmail.com with the name and page filled in (`mistakeLine()`); since
2026-12-13 a quiet line at the page's foot (`#pMistake`, `pcMistake()`), not in the card.

**A person's card and their page's search (2026-12-13, the owner: the card was "text-heavy", and the full search "turns a
nice clean page into just another version of the main search page"):** the card is two columns (`.pcard`): at the left
the photo, name, one line (party · seat · "Since 2021"), where they represent and Follow, with their committees under it
as chips, chaired ones first ("Rural Resources · Chair"), six then "+N more" (`pcComms()`); at the right a light box with
the session's numbers as tiles (bills and laws; the governor's on the desk, signed or became law, vetoed, filled by
`renderGov()`) and Contact (email, each office's phone with its town, the official page). One column on a phone: who, the
box, the committees. The session buttons sit at the right of the tabs row (`#personSessions.ptabs`); "← All bills" is gone
(the header's links cover it). Under a legislator's tabs there is only a search box, the count and their bills, newest
step first: `html.whopage` hides the sidebar, sort, Share, the Sponsor chip, the session notice and "Hide bills about other
places", and saved filters are reset so nothing hidden narrows the list. The governor's page has the same plain box
(`#govQ`, `GOV_Q`, `govHit()`) above its lists: each heading counts "(14 of 320)", sections with no match go, and "No
bills match" when none do. The governor's card keeps its left side for a line about the desk ("123 bills await a
decision; the next deadline is about Dec 16.", `#govDeskLine`, filled by `renderGov()`) and the contact line; its box
holds only the tiles; the session notice is left out there too (`html.govpage`).

**Who's in office (2026-12-11, the owner: "is there a scheduled periodic sweep?"):** every Monday
`tools/office_check.py` (.github/workflows/office-check.yml) compares each house's members and leaders and every governor
on the site with Wikipedia's articles (ordinary pages, one every 1.2 s), which catch a death, a resignation or a new
Speaker before the legislature's own list does. It changes nothing: a difference fails the run until it's checked against
an official source and fixed (the profile's `VACANT` and `VACANT_WHO`, `LEADERS`) or put in states/office_known.json.
Houses changing over after an election, and Congress's members (its own list is current), aren't compared; their leaders
are (2027-01-01). Majority and minority leaders (collected in the contacts' "position", shown nowhere yet) are compared by
`tools/floor_leaders.py` in the daily data checks: a report of differences and blanks, never a failure.
`test/vacant_check.py` (check.sh, and data_check every day) fails when someone who left a seat marked vacant is listed as
a member-elect or leader. A successor sworn in whom the official list doesn't have yet goes in the profile's `SEATED`
(balance.in_office()); each stops counting once the list has someone else in the seat. The daily contacts audit still watches each state's own list.

**New and outgoing legislators' pages (2026-12-11, the owner):** a member elected in 2026 gets a small page ("Sen.-elect
Abdul El-Sayed", party, seat, when the session opens; build_data.py's `incoming_page()`), linked from the 2027 page's
members and found by the front page's search, at the address their full page takes in January (`next_session._new_pages()`:
the last name, or first-last while another member has that address). Every member of 2026's address keeps working after they
leave (`kept_pages()`, from the snapshot states/members_2026.json, tools/members_snapshot.py): "No longer in office", their
bills in the last session and who holds the seat now, or on to their new address. Not done while a member list is under 90%
whole. The next snapshot: December 2028.
  **Their photos (2026-12-12, the owner, on /us/'s "Sen.-elect Abdul El-Sayed"):** a member-elect's page shows a photo
  the way a full member's page does (96×120, rounded, the Commons credit as its tooltip, How's "About this data" naming
  Commons): first the one the state's own list of the new session's members gives (contacts_2027.json's `image`, or
  photos.json's match for it), else Wikidata's portrait as a Commons thumbnail, under the Wikidata/Commons permission
  above. photos.py's `add_incoming()` runs in each state's "Add photos" step on GitHub (not in the build, not on the
  owner's computer): the members-elect not in today's list (`incoming_members()`: elected_members_2026.json and any
  later session's contacts file) are looked up by name, 20 names a request, answers (none too) kept a month in
  photos_incoming.json; found photos go in photos.json's "incoming". A person counts only when exactly one human of that
  name is tied to the seat (`elect_fits()`): a 2026 election for that house in that state (P3602, which Congress's
  members-elect nearly all have), the state legislature's member position (P39), or a description naming the state as a
  politician ("Michigan politician"); for Congress the election must name the state. Two who fit: no photo, printed in
  the step's log, settled by eye in `INCOMING_PICK`. No photo is fine (most new state legislators have none on
  Wikidata): the page shows none. The page holds the photo's address only (people.json stays small). In January the
  member's full page takes the address and its photo comes from the usual places; "incoming" empties as the state's
  list names them. A test of 12 Congress and 7 Michigan names: 6 and 1 found, no wrong person (Ben McAdams and the
  Michigan namesakes left out).

**A legislator's page, for search engines (2026-12-10, the owner):** each member's page holds their name, party, seat,
committees and latest bills (five, or three where a state has over 260 members) in the page itself, where it said
"Loading bills…" (build_data.py's `person_words()`); tracker.html's card replaces it. Kept short: a state's members are all
in one people.json, which the Pages Function reads.

**Links search engines can follow (2026-12-21, the owner):** Search Console found legislators' pages only in the sitemap
("Referring page: None detected") and left them "Discovered - currently not indexed": every link to them was drawn by
the script. Now in plain HTML: /<st>/legislators/ (build_data.py's `legislators_page()`: every member by chamber and
seat, and the governor; "Members of Congress", "Council members"), linked from every state page's footer
("Legislators · How laws are made · About"); each sponsor's name on a bill page links their page (bill_worker.js's
`billParts()`, from the status row's sponsors). The governor's page has its own words too (build_data.py's `governor_words()`, 2026-12-29, the owner: it had
only "Loading 1,606 bills…" for search engines): their name and party, the session's count of bills waiting for a decision,
that became law and that were vetoed since they took office, and up to eight of each, with no dates (a bill's latest step is
often not the decision: Florida's laws' is July 1, the day they take effect). Next year's prefiled bills link to that session's roster (build_data.py's `next_legs()`: returning members'
pages and members-elect's; 2026-12-28, the owner: 2027's sponsors had no links). The How tab is also a page, /<st>/how/ (`how_page()`: the tab's steps
and "How to have an impact", the same text), and /how/ (how_site.py) lists every place's; the front page's footer links
/how/ and /compare/.

**Every bill as a plain link (2026-12-21, the owner):** Search Console listed 440,000 bill pages "Discovered - currently not
indexed", never crawled (Alaska's and Alabama's 2023 bills among its examples): issue pages link only the bills on an
issue, members' pages their five latest, so most bills were in the sitemap alone. tools/bill_index.py (build_site.sh,
after every place is built) writes /<st>/bills/ (the sessions, newest first) and /<st>/bills/<session>/ (each bill's
number linked to its own page, its title and where it stands; 2,000 to a page, then /2/, /3/ ...), at the sitemap's
addresses. Every state page's footer links it: "Legislators · All bills · How laws are made · About".

**Bing and IndexNow (2026-12-14; person pages 2026-12-29, the owner):** after each upload tools/indexnow.py tells Bing and
the other IndexNow engines (Google doesn't use it) which pages changed: bill pages whose last step is from the last 3 days,
the state page when any of its bills did, and (from 2026-12-29) every person page whose content changed since it was last
sent (a fingerprint of its entry in the state's data/people.json, in the record's "people"; noindex pages left out). Bing's
URL Inspection showed /fl/berfield/ "Discovered but not crawled" since December 15, when every page was sent once, while
bill pages, sent at each change, were crawled and cited by Bing's AI. The first run after the change resent every person
page (about 10,000). Likewise every other page of sitemap-1.xml that's a file (issue pages, "All bills" lists, legislators
lists, governors', session and How pages) when its visible text changes (`visible()`: no scripts, tags or "updated ..."
time, so code file names and the time alone don't count; the record's "files").

**Where a legislator represents (2026-12-13, the owner: "Ithaca legislators" should find them, no page per county):** a
line under the seat on a member's card (tracker.html's `renderPerson()`, `.pplaces`, current members only), in the words for
search engines and at the end of the page's description: "Represents Ithaca, Cortland and Dryden, in Tompkins and Cortland
counties." build_data.py's `represents()` writes it into each legislator's record (`places`) from
states/district_places.json, made once by tools/district_places.py: each district's three largest towns by people living
in the part inside it (the Census Bureau's 2024 city and town estimates, sub-est2024.csv, times the share of the town's land
in the district, from each state's data/<st>/district_towns.json; New York, which has none, from the Census's 2024
district-to-town relationship files, New York City's boroughs as their counties) and their counties (more than three: "and
other counties"). A district whose towns file lists counties only (California, Texas, Virginia) or census-designated places
only (Hawaii) says "Represents a district in Alameda and San Joaquin counties."; a town name two towns of a state share has no
single population and is left out. Congress: a senator "Represents New York.", an at-large seat "Represents all of
Wyoming.", a delegate "Represents the District of Columbia."; New York City's districts "Represents New York City.". The
District's Council has none (its wards' neighborhoods have no populations). The description's place is its own gap in
people.json (person_pages.STANDIN["p"]), so the pages stay packed.

## The empty watchlist (2026-12-13)

GoatCounter showed people opening the Watchlist tab and finding nothing (about 45 in 30 days, almost no stars). An
empty watchlist (this session, nothing starred) now says what a star gives ("its deadlines, what changed since your
last visit, and who to write to") and lists five bills moving now to star, `emptyWatch()` in tracker.html: on the
governor's desk soonest deadline first, then the latest to pass one house, then the latest out of committee; no narrow,
shell or amendment bills. Under them, on the public site, "Or start from bills by issue or your legislators." Not on a
shared list, a frame, or a session that's over. (The weekly report's watchlist/<st>/none counts visitors with an empty
watchlist on each daily visit, not openings of the tab: openings are move/bills → watch.)

**Issue pages, December 14 changes (the owner).** This session's groups: On the governor's desk (the President's for
Congress), Passed a committee (still able to move), In committee, Prefiled for next session (an upcoming session's
bills, which had been lost among "In committee"), Became law, Out of time (a session whose floor votes are over: its
bills short of passing both houses; a bill that passed both still goes to the governor), Didn't pass (folded). The
summary bar has the same parts. A find box at the end of the topics' row filters every view by words in a bill's number,
title or excerpt (`textOk()`). The map has a Congress tile in its empty top row, as on the front page; it picks Congress
in the "in" menu. "Follow this issue in [place]" and the list's "in" menu are one choice: picking one place in either
shows that place's bills and is where a follow goes; before a choice the national page says "every state" (not the
state last visited, which read as if the page were that state's alone).

**Who sponsors it, by chamber (2026-12-14, the owner).** When a bill's names come from both houses (Texas's Senate bills
list their House sponsors; a joined record's twins name the same people; Colorado, California and South Dakota list both
houses' sponsors), the fold lists each person once under their own chamber, the bill's own first, then by party, each
bill's first-named sponsor marked "(lead)" (`sponsorGroups()`). A full name is matched to one member anywhere; a
co-sponsor not matched that way goes with the house most of that version's matched co-sponsors are in (SB 10's "David
Cook" is the House's, not Sen. Molly Cook). The fold's line counts the same people ("Phil King, Candy Noble and 86 others ·
1 Democrat, 82 Republicans"). One house's names alone keep the version-by-version list.

**Ballot results before certification (2026-12-15, the owner).** A result is entered once its outcome is clear, marked
`"unofficial": true` in states/<st>/ballot_results.json; the page then reads "Approved by voters (November 2026, 67% yes);
the count isn't certified yet" (build_data.py's ballot_results()). The certified figures replace it when the state
certifies, and the mark comes off. Close results (within about a point, like California's Proposition 4 of 2026 at 49.8%)
wait for certification. Tennessee's three 2026 amendments carry the mark until its certification is confirmed.

- **Search wording on bill pages (2026-12-15, the owner):** a bill page's description starts "Status: Became law (last
  action Dec 14, 2026)." and its title and description add the short form people search by after a long form the title
  spells out ("industrial development agency (IDA)", MTA, SUNY, DMV, EMS, PILOT, SNAP, AI ...: bill_worker.js's
  SHORT_FORMS). The bill sitemaps give each bill's <lastmod>, the day of its latest action (tools/sitemap.py's day()), so
  search engines fetch a bill again when its status changes; since 2026-12-31 the index (sitemap.xml) gives each bills'
  sitemap its newest bill's day too, so Google refetches a session's moving bills first (Search Console, Dec 27: 14,201
  pages indexed, 444,335 "Discovered - currently not indexed", 2,156 "Crawled - currently not indexed", about 50 for
  the site's own reasons: redirects, 404s, noindex, canonicals). The same list (one copy each in bill_worker.js, tracker.html and lists_pages/status.js; test/check.sh fails when they differ) lets both searches find a bill by its short form: the front page's "tompkins ida" and a state's "IDA" find A 7620 (2026-12-15). In a state's search box a word typed in capitals ("IDA", "AI") matches only the whole word, and a word of three letters or fewer the start of a word, so "IDA" no longer finds "guidance".

- **"Multiply your impact" (2026-12-16, the owner):** once someone answers "Did you send it?" with "Yes, note it", one
  line under the draft asks them to share the bill ("Multiply your impact: share this bill with others and encourage them
  to act.", the owner's words) with a Share button carrying their side (`?side=`; a phone's share sheet). Not while the
  question is open: shown beside it, it was "kind of overwhelming". Once per bill per browser (`STORE + "sharenudge"`),
  never for a law; tracker.html `shareNudge()`; GoatCounter nudge/share/shown and nudge/share/clicked.

- **Short labels in bill pages' titles (2026-12-16, the owner):** the title (what Google and link previews show) starts
  "NY A2889 (2017–18):", "U.S. H.R. 10835 (2025–26):", "TX HB 266 (2025, 2nd special session):" (bill_worker.js's
  naming(), `tag`), so the bill's own name fits in Google's 60 or so characters; "U.S. Congress H.R. 10835 (119th
  Congress): Advanced ..." left one word of it. The page's heading keeps the long form.

- **"Coming up" on bill pages (2026-12-16, the owner):** a bill page (/<st>/bill/<number>, the page Google and shared
  links open) lists the bill's committee meetings and floor days still to come, above "What it does", in the tracker's
  words: "Hearing: Senate Finance Committee, 10:00 AM", "Markup (committee vote): ...", "On the agenda: ...", "House
  floor vote", "On the House calendar" (a calendar's days run together: "Dec 16–18"). From the record's seventh item
  (build_data.py's status_inputs(): the bill's agenda entries, without meetings that name no bills, guessed votes, or floor
  days after a house passed it) and bill_worker.js's comingUp(), which keeps those from today on (Hawaii's day); a page's
  cache key carries the day. Found with H.R. 11245 of 2026 (the FISA renewal): the tracker showed its Rules Committee
  meeting and House calendar days, its bill page only "Introduced". A vote pulled from the floor is in no official record:
  the bill stays "On the House calendar" until the schedule drops it.

- **"Use my location" (2026-12-15, the owner):** beside "Look up" in Find your legislators, where the browser can give a
  location (a secure page). The latitude and longitude, rounded to four places, go only to the Census geocoder's
  coordinates lookup (home.js's lookUpAt(), the same answer as an address); only the districts are kept. A refusal or a
  place in another state says so and asks for an address.

## What happened to a law later (2026-12-15)

The owner asked "Do all these laws still stand?" about Ohio's abortion laws. A law later struck down, blocked or
repealed keeps "Became law" and gets a red line under its title ("Struck down by an Ohio court, Oct 2024") in every list,
state and issue pages alike; the opened bill shows it first with its source ("· AP ↗"), and the row's copy hides while
it's open. Entered by hand in states/<st>/law_notes.json, from a court or a neutral news report, and rechecked monthly
with the owner's yes for each change: notes/law-notes.md has the format, the wording rules and the monthly check.

## Earlier sessions in a menu (2026-12-15, the owner)

A state with more than four sessions shows the last three as buttons and the older ones in an "Earlier" menu before them
(New York's six wrapped onto two lines); on an older session's page the menu shows that session, dark like the current
button. Phones keep the single session menu. build_data.py's sessions_nav() and tracker.html's foldSessions() agree.

- **A shared list's numbers, counted from 2026-12-18 (the owner: feedback for a list's author, a Pro feature later).** A
  bill opened from a shared list's rows (list.html, a followed list's tab on Your bills; not the author's own clicks on
  their own list) counts `list-opened/<slug>/<st>/<number>` (embed.js's Opener), and each step taken in its card counts
  `list-acted/<slug>/<st>/<number>/<step>` beside the usual `acted/...` (tracker.html's countAct(), EMBED_VIA from the
  list page's message). Counts only, nothing about the person. Plan (chat, 2026-12-18): reach and followers free for every
  author; bill-by-bill actions, a weekly email and the timing chart for Pro; numbers under 5 shown as "fewer than 5".

- **Find a bill on Your bills (2026-12-18, the owner: "I should be able to type into a box to filter my bills").** A box under
  the tab's count, left of Sort by, on Starred and each list's tab with 6 or more bills (yourbills.html's findBox(),
  filterRows()). Every word typed must be in the row (number with or without its space, title, sponsor, status, note);
  other rows and empty groups are hidden, folded groups open, headings say "· 2 of 10". It filters the drawn rows, so an
  open bill stays open; applied again when rows are redrawn (a MutationObserver), emptied on another tab.

- **Use on another device (2026-12-18, the owner).** The free site keeps everything in the browser (no accounts; sign-in and
  sync are for Pro: notes/todo.md). Your bills' sidebar, under "Have a list's key?", has a fold "Use on another device":
  everything is saved in this browser only, and a link copies it to another phone or computer. The link (yourbills.html's
  copyLink()) gzips every "abt:" setting but the visit counter's (stars, sides, actions, lists, the drafts' reasons and
  sign-off), locks it with a new AES-GCM key, and sends the locked copy to the lists Worker (POST /copy), kept 15 minutes
  (KV expirationTtl 900; left out of the backups); the key is only in the short link's part after "#":
  /copy/#<id>.<key> (lists_pages/copy.html fetches it, retrying a minute for KV to spread, unlocks it and merges it in:
  stars joined, logs by entry id, the rest added where missing). Copy link, and Share… on phones. Counts copy/opened,
  copy/copied, copy/shared.
- **Sticky headings on Your bills (2026-12-18, the owner).** Starred's group headings and, sorted by state, each state's
  heading stay at the top while their bills scroll (yourbills.html's CSS), as a list's section headings already did; an
  open bill's pinned bar sticks under them (watchrows.js's pinTop(), HEADS).
- **What people read in a bill (2026-12-19, the owner).** Each fold opened in a bill's panel is counted once per bill
  shown, as fold/<name> (tracker.html's foldName(): the panel's folds by name, "Every section", "What it does: a part",
  "Veto letter", "A hearing or meeting", "Others to contact", a memo by its label without numbers; a main part's "More"
  as "A main part, whole"; the contact box counts itself as act/contact box opened). The readership page's "What people
  read in a bill" shows them, and the links out (read/bill-text, summary, bill-page, fiscal-note…), against the bills
  opened.
- **A bill's visits counted under its own address (2026-12-30, the owner: GoatCounter showed visits to NH SB129, the
  readership page "opened only once").** A bill of another session than the main one (/nh/bill/2027/SB129) is sent on to
  its session's page (/nh/2027#SB129&share), which kept that page's canonical address, so GoatCounter counted the visit
  as /nh/2027's, under the last such bill's title (count.js counts a page under its canonical address). soloAddress()
  now sets the canonical to the bill's own address too, and the counter (site_meta.counter_tag()) holds the page view while
  the address still has "&share", up to 8 seconds, so a visitor who moves the mouse at once, or a test browser, isn't
  counted before the bill is shown at its address. The readership page's "Times opened" (tools/readership.py) and the
  weekly page's "Opened most" (tools/engagement.py) count a bill's visits at its own address with its openings in lists
  (before, only the openings).
- **The counting audit (2026-12-30, the owner: "Is there any kind of audit you should be doing across the site?").** Each
  kind of page loaded with GoatCounter's requests caught, and each event name of the last 30 days put through the
  readership page's build() alone. Found and fixed: the bills index (/<st>/bills/), a state's How page (/<st>/how/), its
  legislators list (/<st>/legislators/), /how/, /feedback/ and a group's lists (/by/<group>, the Worker's groupPage())
  sent no count at all (built without the counter: site_meta.counter() now, the counter alone for plain pages); the
  readership page's "Found their legislators" counted the box opened from a bill (where/from a bill), "Copied a bill's
  link" missed links copied with a side, and /by/ pages were "Other"; and about 40 steps were sent and shown nowhere (the
  front page's map, search and year, the issue pages', the rules' Comment and More, shared lists', the prompts with how
  often each was shown): "Features used" lines now. Left off on purpose, each with its reason: tools/count_check.py's
  SILENT. Kept checked daily: test/site_check.js's "Visit counts" (each kind of page counts itself under its own address)
  and tools/count_check.py in site-check.yml (LOOK lines: a step shown nowhere, a page page_kind() can't name, a bill's
  title on another page's address, visitors' script errors; no counts printed, the log being public).

**Issue counts on a bill (2026-12-19, the owner):** the "Issue:" line at the bottom of an opened bill gives each issue's
size, "Artificial intelligence · 887 bills in 46 states ›", from issues/counts.json (issues_site.py, the year the issue
pages open on), read once when a bill first opens. The owner turned down a box or line in the middle of the bill as too busy.

**Front page issues line (2026-12-19, the owner):** under the search box, "Issues: AI · Data centers · Energy costs ·
Housing · Kids online · Property taxes · All 82 issues ›" (home.html's .isrow; the count filled in by build_site.sh). The
owner's pick of issues people are talking about, not a rule ("most bills" doesn't say which bills matter); revisited each
January and mid-session (notes/todo.md). Clicks count as home/issues line/<id> (readership: "Front page: the issues line").
The beside-the-map finder says "Find an issue"; the small "All issues" link above the map was removed.
- **Floor vote filter (2026-12-23, the owner, from Chicago Councilmatic's "Divided Votes").** "Floor vote" in More filters:
  "Divided: 1 in 10 or more voted no" (a recorded floor vote on the bill, in either house, with at least one in ten of
  those voting against) or "Unanimous: no one voted no" (every recorded floor vote had no one against). One rule in every
  place: unanimous final votes are 93% of DC's and 84% of Alabama's but 3-10% of Maine's, New Hampshire's, Vermont's and
  Congress's (2023-26), where a roll call is mostly held when someone asks for one. Voice votes and motions to reconsider
  don't count; votes with fewer than five voting are skipped. build_data.py's divided_vote() (flags & 65536 / 131072),
  tracker.html's DIVIDED; the field is hidden in a session with no recorded floor votes. Missed votes were already on
  member pages ("Excused or absent", with the typical member's number).
- **A city on the site, from its state's page (2026-12-23, the owner: "Should this be wired in more generically?").**
  When the visitor's place is in a city the site covers, "Find your legislators" on the state's page and Your legislators
  say "You're in New York City. See the City Council's bills ›". One list, lists_pages/home.js's `CITIES` (code, state,
  the Census's place name, and the counties when the city is exactly those, or the town picked): add a city there when
  it's added to the site. An address looked up now keeps its place's name too (abt:home's `place`, "New York city"; never
  the address); a county picked counts when the city is whole counties (New York City's five); Chicago needs an address or
  the town "Chicago" (Cook County is more than the city). tracker.html's cityLine(), yourlegs.js's `city`.
- **Governors' photos in the party line's box: 56 pixels (2026-12-23, the owner asked why the Mayor's was so small; 40
  before).**

- **Busyness review, first pass (2026-12-23, the owner approved before-and-after pictures):** a row's grey line says only
  what its label doesn't ("Signed · Chapter 416 · Nov 24, 2026"; no veto memo number in lists); "Who sponsors it" gives
  only the others and the parties ("+5 others · 7 Democrats"), the lead sponsors being named under the title; the
  governor's page drops its desk sentence and the Signed/Vetoed tabs' counts except while searching. Kept on the owner's
  word: the progress bars on laws and vetoes (they help scanning), "What it does" even when it repeats the title, the
  front page's three points (her own lines).
- **The governor's page: the tiles pick the list (2026-12-23, the owner approved a mock):** "123 on the desk", "1,130
  signed" and "162 vetoed" are buttons; the chosen list shows right under the search box (renderGov()'s GOV_VIEW), the
  desk when anything is on it, else the laws. The "Signed / Vetoed" tabs and "session so far" heading are gone (with 123
  bills on the desk they sat some 3,300 pixels down). While searching, every list's matches show, as before.

- **Rules open for comment (2026-12-23, the owner, after two mocks: a page of their own, not among the bills).**
  states/us/rules.py (Congress's download job) reads every federal proposed rule whose comments are open from the
  Federal Register's API (no key), leaves out technical ones (TECHNICAL: airworthiness, drawbridges, fisheries, state
  air plans, wine regions ...), matches the rest to issues with issues.py's matcher plus RULE_PATTERNS (rule wording:
  "PERM", "gender ideology", "Head Start"; NOT_ISSUE drops a wrong match), and writes data/us/rules.json with one plain
  line each (states/us/rule_lines.json, written from the agency's summary and checked; a new rule gets the summary's
  first sentence made plain until one is written). issues_site.py: the issue page says "3 rules open for comment ›"
  (rules_link(), only while one is open; a state's issue page links the same federal rules for now), and
  /issues/<id>/rules/ (write_rules()) lists them soonest deadline first: "← <Issue> bills", three short lines (public,
  not a vote, the deadline and the agency's answer), cards with agency, title, the plain line, "Comments due",
  "Comment ›" (Regulations.gov's form), the comment count linked to the docket's comments, and "I did this", which logs
  the comment in this browser (abt:rules:log, {document number: [entries]}); Your bills' Your actions lists it as a
  RULE line linking back ("Commented to ... · comments close Jan 11"; "1 action on 1 rule"). Regulations.gov's key
  (REGULATIONS_GOV_KEY, ~/.regulations_gov_key; the owner's, 2026-12-23) is for the plain-language summaries agencies
  now post with some rules: none readable yet on 2026-12-23. A rule without a checked line shows its title alone, and the
  download's log lists those waiting (LOOK). After the deadline (the same day, before the first closed on Dec 30): rules.py
  keeps every rule it listed in "closed" for a year (KEEP_DAYS) and once a day reads the Federal Register's later
  documents with the same RIN (outcome(): a final rule, withdrawn, a revised proposal, comments reopened); each rules
  page folds "Comments closed (N)" below the open ones, each with what became of it ("Final rule published Dec 1, 2026 ·
  How the agency answered comments ›", "No final rule yet") and "✓ You commented" where the visitor did. /rules/
  (write_all_rules()) lists every rule on any issue, each naming its issues, with a plain "Find a rule" box (no year
  filter: a year at most is kept), linked from each rules page and the Issues index; /rules/status.json gives Your
  actions what became of a rule commented on ("final rule published Dec 1"). Next (notes/todo.md): state rules on the
  same page, starring a rule, linking Congressional Review Act resolutions.
- **New York's rules and each rule's own page (2026-12-31, the owner, after a Howe Caverns email asked her to comment on
  Parks' PKR-48-26-00001-P: "We do need a way for people to share a rule page"; the layout approved from mocks, action
  first).** states/registers/ny.py (in New York's download job, after fetch.py; there and not in states/ny/, whose files
  are in every state's build hash) reads the Department of State's weekly State Register (dos.ny.gov/state-register lists
  the last nine issues; each issue's address forwards to its PDF): each PDF once, column by column (pdftotext per half
  page: read whole, two notices side by side ran together), its text kept gzipped in data/ny/register/ for 120 days.
  Each notice of proposed rule making (-P, -EP, -RP) becomes a record in data/ny/rules.json: the agency (the heading over
  its notices), subject, purpose (the cards' line), the agency's text (its summary), statutory authority, hearings, the
  full text's address, the comment deadline (60 days after the issue, 45 for a revised one, a day the notice names, or
  five days after the last hearing) and whom to write to (the "Data, views or arguments may be submitted to" person, or
  the one above: name, address, email). Guards: fields are read only inside the notice (up to its impact statements; a
  contact once came from the next notice), an email outside the agency's usual domain is dropped (LOOK), a notice whose
  printed title and Subject differ is held back (LOOK). The Public Service Commission's one-company notices (submetering,
  escrow, securities, a minor rate filing, a tariff waiver ...) and Civil Service's single job titles ("Jurisdictional
  Classification") are kept but marked narrow and left off the pages (42 of 109 on 2026-12-31). Issues: issues.py's
  matcher plus the federal RULE_PATTERNS; NOT_ISSUE by I.D. number drops a passing mention ("the second amendment to Part
  400"). Closed rules stay a year; a later notice with the same number says what became of it (-A adopted, -W
  withdrawn, -RP revised), as rule_fate()'s "Adopted Mar 4, 2027". issues_site.py reads both places (RULE_PLACES).
  **Rules live with their place, as bills do** (the owner, 2026-12-31: one page of every place's rules wouldn't hold 50
  states, and New York's rules should fit with New York's pages): each place's rules page, /ny/rules/ and /us/rules/
  (place_rules(): the place's header and tabs with Rules shown, "New York rules open for comment", a side bar of Agency and
  Issue, kept in the address as ?agency=...&issue=..., each choice's count following the other choice and the words, a
  choice with none hidden; on a phone "Agency, issue ▾"; "Find a rule" and "N rules, due soonest first"; at the foot "Rules
  open for comment in other places ›"); /rules/, the
  first page (rules_hub(): a search across every place, from /rules/all.json, read on the first word; the places with
  rules open, "New York · 67 open · next due Jan 3 ›", the visitor's state first by abt:laststate; the federal rules due
  soonest). A place's way in is its Rules tab (below, "One row: Bills, Issues, Rules"; /rules/places.json, {place: rules
  open}, is what the site check compares it with). The addresses are files, not the Function (_routes.json leaves out
  /*/rules/*). Cards link their title to the rule's own page and have Share; a New York card's "Comment by email ›"
  opens its More in place
  with the draft open. Each rule's own page, /<st>/rules/<doc>/ (write_rule_page(), for open and closed rules, in the
  sitemap): eyebrow, title, the line, then one tinted card (the deadline and days left, counted in the browser; "Your
  side" Support/Oppose; "Write a comment ›", which opens the draft: To, Subject, "To the <agency>:", "I support the
  proposed rule "<title>" (I.D. No. ...).", "Why it matters to you", "Thank you,", "Your name and town", "Open in Gmail",
  "Copy message", "Send with", then "Did you send it? Yes, note it"; or, for a federal rule, "Comment on Regulations.gov
  ›"; "I sent a comment" and "Share this rule"), then the agency's summary (its first 900 characters, cut at a sentence,
  and the rest of the 3,000 the reader keeps folded under "The rest of the summary") and "From the notice" (proposed,
  hearing, the law it's under, whom comments go to; its issues, each to the issue's page for the rule's place, else to
  the issue's rules). The side, the reason and the sign-off are
  kept in the browser (abt:rules:side, abt:rules:why; abt:signoff and abt:sendwith are the bills'). Counted:
  rules/write/<doc>, rules/sent/<how>, rules/copied, rules/share/<doc>. An issue's rules page groups its cards under
  "Federal agencies" and "New York agencies" (a state's issue page counts federal rules and its own). Your bills' Your
  actions labels them "Rules" and knows "adopted". Next: a law's own bill panel line ("Rules to carry it out: comments due ...") where the
  notice names the section the bill changed, and other states' registers (notes/todo.md).


## When the site last checked (the owner, 2026-12-17; plumbing 2026-12-23)

A download job's own time (data/<st>/last_checked) says only that the job didn't fail; many steps fail quietly. So
each source's last good read is kept apart (states/sources.py, data/<st>/sources.json: group "bills", "agendas", "what"
or "contacts", a plain name, ok, tried, every (hours), quiet (agendas out of session)). Every state gets a "job" entry
from download.yml's gather step (its bills-and-votes time until its own steps mark their sources; right as it is for
single-source states); New York's fetch.py marks its five sources. Each job hands its sources.json over as an artifact
(checks-<key>, 2 days); publish.yml's tools/checks.py merges the last 8 hours' into the lists Worker's set (PUT
/admin/checks; the newer good read wins), served at GET /checks (cached 5 minutes). A source is behind when its last
good read is over 3 times its schedule (and 6 hours) old. On the page (7172390d, the owner approved the mock):
tracker.html's loadChecks() reads GET /checks once (public site, current sessions), at the visitor's first move, touch, key or wheel, not at load (2026-12-26: crawlers running the script made each load a Worker run, ~220 to ~575 an hour); an opened bill's History ends with
checkedSlot()'s "Checked 1 hour ago · nothing new since Dec 4" (or what's behind), "Checked" a dotted word naming the
bills sources; the header's "updated ..." gets updatedTip(). A profile's checkLag says a known lag (New York's governor's
actions). Still to come (notes/todo.md): the Data status page, the Watchlist's one line, the multi-source states' own
marks.

## The National Popular Vote compact's page (the owner, 2026-12-17; approved 2026-12-23)

/issues/popularvote/compact/ (npv_page.py, its own step in build_site.sh after issues_site.py, so a change to it rebuilds
no state), linked from the issue page ("The compact: 222 of 270 electoral votes ›", issues_site.py's rules_link()).
From states/npv/compact.json: each joining checked 2026-12-23 against the state's official pages (session law, bill
page or code), electoral votes for the 2000, 2010 and 2020 censuses, Colorado's 2020 referendum. Parts: one neutral
paragraph; the count; a step chart (each year's joinings labeled, placed where they overlap nothing; hidden on phones);
538 squares, 27 a row so the tenth row ends at 270; this session's bills from the issue's records, one line a state
(numbers, the furthest one's progress marks and short status, the title in the tip), "To join" and "To leave it" in
two boxes (the owner: the titles made a wall of text); the states that have joined, newest first (the owner), each with
its law linked. A new joining: add it to compact.json with its official source.
The page has "Follow this issue" beside its title (issuefollow.js with data-all: the same follow as the issue page's,
every state, no place menu). A safeguard: npv_page.py writes check.json with any compact bill that became law and isn't
in compact.json; check_site.py's compact_table() reads it from the live site and fails until the table is updated.

## Rules in followed issues (the owner, 2026-12-23)

Your bills' Issues tab: under an issue with federal rules open for comment, "N rules open for comment ›" to its rules
page (fiRules() in yourbills.html, from /rules/by-issue.json, written by issues_site.py's write_all_rules()), with a
"N new" badge for rules opened since the person last followed that link (rulesSeen on the follow in abt:issuefollows;
the rules open when the issue is first shown there count as seen). New rules count in the Issues tab's dot and the
issue's line in the column (fiFresh()). Bill emails don't cover followed issues yet.

## Issues by year and place: /issues/ and /<st>/issues/ (the owner, 2026-12-30)

"Issues pages for states could be a big draw": each place (every state, D.C. and Congress) has its own page of issues,
/<st>/issues/, "Virginia bills by issue", beside its /<st>/bills/ index, and the national index, /issues/, became the
same page for every state. Both: a place menu ("Every state", then each place, Congress last) that opens the other page
keeping the year; a year picker (the years most states have in full, each a place met in, then "2027 (prefiled)" while
next year's bills are only prefiled, and All years; #2025 or #all in the address); Find an issue (the rows and the quiet
names). The issues by group, two tiles across (one on a phone), each issue a row of aligned numbers: Bills (alive that
year, as on the issue pages), States with any (the index only; dropped on a phone) and Laws (a light dash for none); the
issues with none that year on a quiet line under the tile ("None in 2026: Wildfire · Volcanoes"). Each row opens the
issue's page for that place at that year (#all-2026, so the list matches the count; an issue the place never had a bill
on opens the national page). A place's page opens with a sentence of its top issues, in full names: "In 2026, the most
Virginia bills are on voting and elections (58), firearms (50) and rent and tenants (43). The most became law on voting
and elections (26) and firearms (24)." (the index keeps its own sentence: the owner found a counts sentence there
"terrible" on 2026-12-03). The page as built shows the year it opens on, for search engines; the script draws another
year the same way (issues_site.py's `by_issue_data()`, `by_issue_tiles()`, `by_issue_sentence()` and `BY_ISSUE_JS`'s
tiles() and sentence(), which must match: the browser test compares them). Ways in: the place menu on /issues/; a state's
issue page's crumbs ("State Bill Tracker / Issues / Virginia", and at its foot "Virginia's other issues"; the issue in
every state is the foot's first link); the state's Issues tab (2026-12-31, below); the sitemap.

On a state's issue page, All years and Laws passed list the bills by year (below). The rules pages' cards have a More
(the same day, the owner: "ways to allow users to expand these to see more"): the agency's own summary, when the rule
was proposed and how many days comments are open, and the full proposal (`rule_more()`). GoatCounter counts "Comment ›"
clicks as rules/comment/<doc> and More as rules/more/<doc> (the comment form is on regulations.gov, so the click is all
the site sees), beside "I did this" (rules/commented/<doc>).

## From a state's bills to its issue page (the owner, 2026-12-30)

The owner couldn't find the way from Virginia's bills, filtered to Data centers, to Virginia's page on the issue: the one
link, "This issue in every state ›", went to the national page with "#va" after it, which that page never read (it
showed the state last used, New Jersey for her), and a bill's "Issues:" line did the same. Now the Issue menu's line
reads "Issue page: Virginia · every state" (`syncIssue()`; shown once the menu's data is in; the national page alone for
an issue with no bills in the session), a bill's issue name goes to the state's page and its count to the national one,
and the national page sends an old "#va" link to va/ (where the state has a page). On the national page the Cities list
(Chicago, New York City, Seattle, Milwaukee: `CITY_STATE` in issues_site.py, which a new city needs) shows every city,
or only the chosen state's; the footer says "States' bills for one city or county are left out", since the cities' own
bills are listed. The state pages are in the sitemap with their own titles ("Virginia bills on data centers").

On a state's issue page, All years lost This session's summary bar and column and the page reflowed (the owner, the same
day). Now All years and Laws passed there list the bills by year, newest first (a law by the year it became law, a bill
by the year it was introduced), with a Years column (a "Jump to a year" menu on a phone), and All years has a bar of how
they ended: "Since 2015: 26 bills in Virginia", became law, sent to the voters, still moving, vetoed, didn't become law
(issueviews.js's `byYears()` and `summaryAll()`; the page's own list stays, hidden, as the rows' source and for readers
without scripts). The national page's views are as they were (the map is its summary).

## One row: Bills, Issues, Rules (the owner, 2026-12-31)

The owner asked whether a state's bills, issues and rules should be options at the top, and found the sidebar's
"Agency rules open for comment (67) ›" under the Issue menu confusing. Now a state's page has one row of tabs: Bills,
Issues, Rules (only where the site reads the place's rules: data/<st>/rules.json, New York and Congress), ★ Watchlist,
Statistics, How. Issues and Rules are links to the place's own pages (build_data.py's `frame_tabs()` writes them in,
public builds only, on the session pages, not a legislator's, the governor's, /watchlist/ or a city's; tracker.html's
click handler skips a tab without a view). The Issue menu's line is only for an issue picked ("Issue page: Virginia ·
every state"). The place's own pages, /<st>/issues/, /issues/<id>/<st>/, /<st>/rules/ and each rule's page, open with the
place's header: its name, the site's links and the same row, their tab shown (issues_site.py's `place_mast()`, which
reads the name, How's words and whether there's a Rules tab from the place's page as built, so the two agree); their own
heading under it is smaller (30px). On a phone the six tabs fit one line at 375px: 14.5px, 7px padding, 2px apart,
"Stats" for Statistics. The site check fails a state page without its Issues tab, or without a Rules tab where
/rules/places.json has rules, or with one where it hasn't.

The header (the same day, the owner: "a little crowded because everything is smushed together", and the prefiled
session's button on a line of its own): the session buttons on one line beside the title, set at its foot (from 821px);
"Updated Dec 31, 10:46 a.m." moved from the line above the title to the start of the line under the tabs, keeping its
tip on the checks (not shown on phones, as before); more room between the rows from 641px.

Bills and rules are linked by issue: the issues page of a place with rules has a Rules column, its rules open for
comment now on each issue, its own and federal ones as the issue's page for the place counts them (`by_issue_rules()`;
the tip says "open for comment now", since the bills' columns follow the year picked); the issue's page for the place
links "N rules open for comment ›"; a rule's issues link back to it. How explains rules for every state, DC and Congress
(build_data.py's `how_rules()`): after the steps, "After it becomes law. State agencies often write rules that spell out
how a law works. Anyone can comment on a proposed rule before it's final." (where the site reads the rules: which
register prints them and a link, "New York rules open for comment ›"), and a last tip under "How to have an impact",
"After it becomes law, watch for the rules."

For search engines (the owner asked whether the pages are designed for SEO): the place's pages carry breadcrumbs
(schema.org BreadcrumbList, `crumbs_ld()`: State Bill Tracker › New York › Rules › the rule), as bills' and legislators'
pages do; the rules pages say "Proposed rules (regulations)" in their descriptions, the word people search with; each
rule's page and the rules lists carry the day they last changed (`<meta name="sbt:changed">`, `changed_meta()`), which
tools/sitemap.py gives as <lastmod>, since a rule is open only about 60 days.

## Small councils, search words and issue filters (the owner, 2026-12-24)

- **A small body's Statistics are tables, not pictures** (tracker.html's `smallBody()`, 15 members or fewer: Seattle, DC).
  Seattle's Partners network was nine dots and one line (almost every bill has one sponsor) and its Topics ring nine
  dots near topic names: "They communicate nothing." Partners there is a sentence ("9 of this session's 125 bills had a
  co-sponsor") and the twelve strongest sponsor-and-co-sponsor pairs; Topics is a table of each member's bills by topic,
  shaded by count. Larger bodies keep the pictures. A new place: look at Partners and Topics and ask whether they say
  anything; if not, it's a small-body case or a new rule, not a label fix.
  Two later rules use the same table under Partners' menus: a chamber whose picture would be mostly lone dots (fewer
  lines than half its members), and a nonpartisan body (2026-12-26: Chicago's 50 gray dots in a tangle, Nebraska's),
  this session only, so the Period menu goes with it.
- **Members table:** a district with its area ("District 7 (Downtown to Magnolia, ...)") shows the area on a second line,
  and that column gets half the table (`.legtab:has(.lt-area)`).
- **Search word endings** (`stemOf()`): "floods" and "flooding" find what "flood" does ("flood", "flooded",
  "floodplains"); "counties" finds "county". Not when fewer than four letters would be left ("news", "buses"), nor "-ss"
  words.
- **Why a bill is on the issue filtered by:** each row shows the passage that put it there ("On Earthquakes: ... a seismic
  retrofit of one Library facility"), from the issues file (issues.py's `excerpt()`), under the sponsor (`issueWhy()`).
- **Another session keeps the view** (`withView()`): the issue, topics, words searched, party and order go along when a
  session button is clicked; stages, committees and a legislator don't (they belong to one session).
- **"What it does" that is only the full title** (Seattle, Montana) isn't folded behind "Read more": opening the bill is
  how to read the title whole.
- **District maps** (the owner, 2026-12-24; tools/district_maps.py → states/<st>/district_map_<house>.json → data/,
  listed in DATA.distMaps; tracker.html's `distSvg()`): beside the members table (pointing at a row lights its district
  and the reverse; a district clicked shows its member alone; a wide map or one of over 60 districts goes above the
  table) and on each member's page (their district filled; citywide seats the whole city; a district under a fifteenth
  of the map drawn close up with its neighbors, `distBox()`). Cities from their open data; states from the Census's 2024
  cartographic boundary files (SLDU/SLDL), matched to seats.json by number or district name, Maryland's 1A/1B as one,
  vacant seats' districts drawn as "_<name>". Left out: Mississippi (districts redrawn for its 2025 special elections,
  after the Census's May 2024 plans). New Hampshire's House is drawn without its 39
  floterial seats (no map on those members' pages). A chamber with a seat that has no outline is left out and printed.
  Congress (`--congress`): the Census's 119th districts (keys: state code × 100 + district, 0 at large or a delegate;
  territories have no map) and states for the Senate, Alaska and Hawaii moved beside the lower 48 (`usa()`). DC: its 2022
  wards (DC GIS, CC BY 4.0); at-large members show the whole city. Shown only for the current session; a file's "until"
  (`UNTIL` in the tool: Congress's House and Michigan's Senate, 2026) drops it from later sessions, so a redrawn chamber
  shows no map rather than a wrong one (build_data.py's `dist_maps(session)`). Past sessions' maps: notes/todo.md.
  Made once by hand; again after a redistricting.
- **The signing memo first:** "Signed with an approval memo" / "Signed with changes to come" opens the bill's panel, under
  its title (signingMemo()). A governor thanked by the follow-up prompt isn't offered again in "Thank lawmakers".
