# To do (started 2026-11-14)

One list of open work. Dated chores for January 2027 are in notes/sessions-2027.md's "January 2027 checks" table (and the
january-2027-checks memory); the launch steps are
in docs/hosting.md's launch checklist.

## Open now (rewritten 2026-12-02 evening against git log since 2026-11-25; finished items move to "Done recently")

Each item says what's left, who it waits on, and when to look again. Detail lives in the notes each names.

### The owner's lists: review as new bills are filed (the owner, 2026-12-09)
- Lists: the AI list (/by/judith-hubbard/ai, slug ai-bills-that-i-m-watching, key in ~/.judith_ai_list), the Earth
  list (/by/judith-hubbard/earth, slug i3mzzr4vd2, key in ~/.judith_list) and the New York AI list (/list/muaby8j34g,
  "New York AI bills", 10 bills; no key on this computer: ask her for it).
- When: early January 2027 as sessions open, then every few weeks while legislatures sit (Jan–Jun), and whenever a
  listed bill is signed, vetoed or dies.
- What: propose new bills one at a time with votes and named backers and opponents (memory sides-need-evidence); never
  set a side without her yes. Swap in refiled versions of the 13 Congress bills on the AI list when the 119th Congress
  ends on Jan 3, 2027. Update notes when a bill's story changes, without current-status phrases. Check the New York bills
  on Hochul's desk (S6954, A6578, S8451, S9934, A9581; A9349 and A11560 not yet delivered).
- The AI list's side review was finished 2026-12-09 (90 bills, 11 sections). The Earth list's was done the same day
  (her decisions: HR11015 stays oppose with a shortened-PhD note; MI SB394/SB396 now oppose with notes naming the House
  Democrats' alternative; MI HB5669 added with support). January: when Michigan's 2027-28 session opens, swap HB5669 for
  its refiled number if it comes back (Reps. Price, Glanville, Foreman, Grant; package HB5664-5669) and fix the two
  Senate bills' notes. Still to take to her from that review: MO HB41 (weather-modification ban, now no side), cutting
  HR5577 and HR2211 (moot), her own HR471 sentence (S.1462 as reported doesn't keep review or court challenges), and the
  sourced note corrections listed in the scratchpad's earth_evidence.md (reasons for HR4776, HR4018, FL SB56, NJ A5246,
  MI HB5103; facts for HR1849, HR2385, HR664, NY S9072, NJ A320, NY A11560, NY A7594, VA SB852). Done 2026-12-09:
  S2129, HR8845, and on the AI list S2750 (reason line), S1792, HR9340 (no titles or statuses that go stale).

### Added 2026-12-09 (list review, list pages, rewritten bills)
- **Gut-and-amend (rewritten) bills: built, not yet merged.** Branch `rewrite-gut-and-amend` (22668a71, then a rebase
  onto main with the Issue/Topics move and the list pages): states/rewrites.py detects them in NC (124), CA (~410, budget
  spot bills counted but not marked) and IL (~240); "Passed the House; rewritten in the Senate", the folded note, road
  lanes "earlier text"/"new text", "(earlier text)" in History, topics from the new text only, data_check FAILs and a
  LOOK, the same-day history order fix (NC roll calls by time; "sent it to the floor" before that day's floor vote).
  Last step in progress: IL rewritten bills show the new Act's name as their title (their short title never updates).
  Then merge, check.sh, publish, read the site check. The owner approved the approach.
- **Private suggestions to a list's author (the owner said yes, 2026-12-09):** a "Suggest a bill or a change ›" form on
  published lists (message; bill optional; state required; name optional; "Email, if you'd like a reply"), stored by
  the Lists Worker for the list's editors only, shown on Your bills with Mark read/Delete; spam limits. Being built in a
  worktree; screenshots to her before it goes live.
- **Watchlist bulk actions (the owner, 2026-12-09):** every "Add N to watchlist" asks to confirm first (the site's own
  inline confirm); no Edit mode on the Watchlist tab or Your bills' Starred: the filled star takes a bill off, with
  "Removed · Undo"; audit of other bulk actions. Being built in a worktree.
- **Links from everything named (the owner, 2026-12-09):** bill numbers on rows link to the bill's page (outside the
  row button, e.g. "Congress ↗ · HR 8031 ↗"), names link to legislator pages, an opened bill's top line names the lead
  sponsor as a link; a site-wide audit and mock under way.
- **The Lists Worker's "opened N times" counts my own keyless reads:** read the owner's lists with their edit key
  (ai_multi.py does), and make the Worker skip reads with User-Agent statebilltracker-admin. Not done yet.
- **The New York AI list** (/list/muaby8j34g) has no sides; nine of its ten bills are on the AI list with support.
  The owner, 2026-12-09: don't copy the sides onto it. Its tenth, S10685 (FOCUS Act), was added to the AI list with support.
- **Carried over, not yet done:** NY 2017 S700B at stage 2 despite a veto and a Senate override; IL HB3773's "What it
  does" shows the introduced version; AZ HB2175 missing from the AI issue; axe flags `#statFunnel`; card_parity
  ny:A7620; the visitors' Share menu has a "Preview" item; CA titles keep a trailing period ("California AI
  Transparency Act."); Montana's mail-poll tallies appear after the next download run (check MT HB5 and the polls).
- **Done 2026-12-09:** Issue/Topics at the bottom of every opened bill; the list pages (Only bills still moving, Add the
  N still moving, State headings link, Sections first, no Coming up sort, same headings, last action and notes on Your
  bills, "Waiting for the next session", the Write button, 7-day dismissable bulk Undo); "it's up to them"; errors from
  visitors' browser extensions no longer counted.

### Calendar files and hearing video (2026-12-03, live; notes/hearing-video-survey.md)
- **Alaska's "Video ↗" links work** (the owner, 2026-12-07: SB124's 2026-03-27 Senate L&C meeting page plays its
  2h48m video; blocked on her VPN, which akleg.gov's challenge refuses, fine without it). Found with it: hearings didn't
  count as the latest action (SB124 showed "Referred ... Mar 10, 2025"; fix in progress on a branch).
- After the first GitHub runs: each new reader's LOOK count ("hearing videos for ... bills": Congress, Louisiana,
  Maryland, the Minnesota Senate, New Jersey, DC, Massachusetts, Wyoming, Nebraska, North Dakota), and Kansas's and
  Maryland's "Livestream" on upcoming meetings in January; Nevada's upcoming rows' "View" then too.
- Built 2026-12-03 evening: South Dakota (SDPB audio), Texas, California, Oregon, South Carolina. After their first
  GitHub runs: the LOOK counts (Oregon's and South Carolina's fill over several runs: 300 meeting pages, 20 weeks and 60
  agenda PDFs a run). The owner: house.texas.gov's robots.txt allows every agent but AI crawlers (ClaudeBot, GPTBot ...);
  our fetcher names itself statebilltracker.org, as for the other Texas pages: say if that's not all right.
- Built 2026-12-03 night: Arkansas (bill pages' meeting videos; fills over about 8 runs a session), North Carolina (House
  floor audio), Michigan (House archive: floor now, committees from kept agendas), Arizona (archive from now on). After
  their first GitHub runs: the LOOK counts; in January, Arizona's "50 shown are all new" log line (a busy day may need
  the archive's second page) and Michigan's and Arizona's committee links once agendas pass.
- **Wisconsin video: left out (the owner, 2026-12-03: "leave it out"):** WisconsinEye asks viewers to make an account and
  may close after 2026. Look again in spring 2027.
- Next: Florida in January 2027 (the Senate's video list once committees meet; the survey's notes); Texas House
  committees meeting twice a day could be told apart by the House minutes' file times (states/tx/NOTES.md); Michigan's
  2025-26 committee meetings from legislature.mi.gov's numbered meeting pages; Arizona's earlier recordings (POSTed
  pages at the crawl delay); the rest of the survey's maybe list.

### In progress elsewhere (2026-12-02 evening: don't touch their files)
- Seating the legislators elected in November in Idaho, Hawaii, Maine, Oklahoma, Tennessee and Alabama (the table is in
  notes/sessions-2027.md). Where they stood: Idaho's /house/membership/ and /senate/membership/ answer 404 on GitHub;
  Hawaii's 34th Legislature is in the PAR's 2027 directory (lrb.hawaii.gov: names, emails, phones; no districts or
  parties) while Open States' people file is old; Maine (sworn in Dec 2), Oklahoma (Nov 18): Open
  States and LegiScan still list the outgoing members (oksenate.gov a challenge; Tennessee seated from the results);
  Alabama's member list is the same alaleg.gov API as its bills (waits on the access request, below).
- "What changed in this version" for New York (notes/version-diffs.md; tools/version_diff.py): the owner asked for a
  plain list of changes first, a "Changes marked" / "Clean" switch, everything since introduction first with each
  amendment folded below, light blue for added words, "Largely rewritten" opens clean. The summary line first, then the
  real build; show the owner the mock before building the download.
- Committee votes by member for the states lacking them (notes/committee-votes-survey.md; built 2026-12-02: AZ, ID, NH,
  VT, LA's lost votes, TX House minutes, Congress's Senate committees).
- Identical House and Senate bills for the remaining states (docs/features.md's twins paragraph; Arkansas measured,
  its texts not reachable from here).
- GitHub runs for older years: Kentucky 2017-22's "What it does" (run 47003559252, about three more runs), Louisiana
  2021-22 (47003563327), Missouri 2015-18 read again with redo (their light files lacked most Senate bills).
- LegiScan's one-off for older summaries, FL 2018-22, WV 2018-22, VA 2017: .github/workflows/once-legiscan-what.yml runs
  2026-12-03 15:00 UTC, after the dataset suspension ends (2026-12-02 21:28 UTC plus 12 hours). **Delete that workflow
  file afterwards.**

- **Seated legislators (newer detail, 2026-12-02 late; merge with item 2 below) — Legislators elected in November 2026 who already sit (2026-12-02; the table is in notes/sessions-2027.md).**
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
  - Oklahoma's Senate: seated 2026-12-02 from the results read once by hand (states/ok/elected.py: Wikipedia and
    NonDoc, every seat in both; 40-8). The 7 new senators (Wood, Herring, Painter, Winegeart, Erwin, Forst, Vernon) have
    no email, phone or page until Open States lists them (contacts.py switches back by itself, `stale()`): check weekly.
  - Tennessee (Nov 3): seated 2026-12-02 from the November results read once by hand (states/tn/elected.py:
    Wikipedia and Tennessee Firefly, Shelby County's write-in report for House 93; 27-6 / 69-30). The 22 new members
    have no email, phone or page until Open States or LegiScan's 2027 people list them (contacts.py switches back by
    itself, `stale()`). Check the live party line and a new member's page after the next run. Senate leader: McNally
    left the Senate on Nov 3 (LEADERS still names him; Jack Johnson from Jan 12, LEADERS_NEXT).
  - Alabama: new members have no email or phone until the alaleg.gov access request is answered.
  - West Virginia (Dec 1): seated 2026-12-02 from the November results read once by hand (states/wv/elected.py:
    Wikipedia and WV MetroNews's returns; 30-4 / 79-21; House 69 Hamrick (R), where Wikipedia's table ticks the
    Democrat). The 43 new members have no email, phone or page until the rosters (read daily) list them; contacts.py
    then removes the results file by itself (`seat_elected()`). Check the live party line after the next run.
  - New Hampshire (Dec 2): seated 2026-12-02 from the November results (states/nh/elected.py: the House Record's
    members-elect and Wikipedia; Wikipedia and Citizens Count for the Senate; 15-9 / 293-106-1). The 211 new members
    have no email, phone or page until the General Court's 2027 legislators file and Members.txt list them
    (contacts.py switches back by itself, next_court()). Check the live party line and a new member's page after the
    next run.
  - California (Dec 7): contacts.py now writes contacts_2027.json (not 2025's) once the houses' lists name the new
    members, and from December 7, if they still don't, from the results (states/ca/elected.py: Wikipedia and a law
    firm's client alert, nine seats settled by later reports; 32-8 / 68-12; 30 new members with a seat contact form
    only). On Dec 7-8 check the live party line and a new member's page; on Dec 12 check A:72 (Kluwe, 924 votes) and
    the rest against the certified Statement of Vote (sos.ca.gov) and re-run elected.py if anything differs.
  - states/seated.py's merge() (2026-12-03): a seat's newcomer no longer inherits the outgoing member's contacts for a
    shared last name; given names must agree (same_member(): nicknames, initials, a quoted nickname) or the email
    must be the same. Re-run on OK, WV, NH, TN, ID, AL, HI, ME, CA: two newcomers no longer inherit (NH Cheshire 8
    Christine Parshall, ID 1A Jane Sauter after Mark Sauter); no returning member lost contacts. NH's workaround removed.

- **In progress 2026-12-03 night:** the "hearing" tip and the sponsor row ("Ask ... to press the chair to put it on the
  committee agenda"; the owner: yes); Illinois witness-slip links from Open States' events (ilga.gov blocks programs;
  the webmaster asked 2026-12-03 for hearing ids on the FTP site: data-requests.md); Illinois's committee names in
  contacts; fiscal notes for MI and MD (then WA, SC, ND, DE, NV, AK headlines and OH, KY, AR, IA, NE links merge
  together); older years: MA 2021-22's veto sweep and TX 2019's settle; video for the remaining states. Merged, being
  checked or pushed: money step for NC, MI, NJ, MA (18 states now); video for CA, TX, SD, OR, SC; omnibus: MO and KS
  "became law inside a bigger bill", ME budgets marked. Decided 2026-12-03: emailing committees only for posted
  hearings, the chair for getting on an agenda (the owner agreed); house.texas.gov's video list is fine to read
  (states/tx/NOTES.md). The owner may delete leftover GitHub branches worktree-agent-ab28b0a100b4b3151 and
  worktree-agent-a46771ca073aca745 (deleting was refused to the agents).

### Can be done now (ranked by value: people affected, then how soon sessions need it)
0. **Bill filed again (idea, the owner said yes to listing it 2026-12-06):** when a watched or listed bill dies with its
   session, find its refiled version in the next (same title or sponsor, new number), show "Filed again as HR 123" with
   a one-click swap on watchlists and shared lists. Matches need checking (titles change; Congress's and states' alike).
   Built 2026-12-07 on a branch (refiled.py; docs/features.md "Filed again"), waiting for the owner's look: wording, and
   whether doubtful matches (a generic title by another member) should be left out too.
0b. **Congress titles: not a bug (checked 2026-12-07).** The 2026-12-06 note came from reading every <title> in the
   BILLSTATUS files, which also holds related bills' and amendments' titles. Each bill's own titles/item (what
   states/us/convert.py reads) are right; HR7250, HR8800, HR7008 show their own titles live. HR8800's "Army Quantum
   Readiness Act" etc. are short titles for portions of the NDAA, as Congress lists them.
0a. **File count near Cloudflare's 20,000:** the issue-year-pages fix (c95c3150) is merged and live; publish of
   2026-12-07 23:59 uploaded 18,227 files (about 1,800 under the limit). Watch it as sessions add bills in January. The three data FAILs
   once listed here (Arkansas's "JBC" meeting names failing the video form, Michigan's 2025-26 lines dated by a journal
   still to come, HB6493 ..., North Dakota's videos for resolutions that aren't records, HCR3001 ...) were from the
   2026-12-04 checked publish and were fixed 2026-12-05 (2dbf04b3, docs/data-traps.md); the 2026-12-08 00:05 checked
   publish (run 47950477542) shows none of them.
0. **In progress or waiting on the owner (updated 2026-12-06).**
   - **Waiting on the owner:** (a) money step for AZ, TN, MD, MN, CO in plain words: done and live 2026-12-06 (merge
     3525fdc4: 1a0422cb plain words for every state, 0282b4c4 no "Approved by ... now in Appropriations", 44521a9d
     percentages). It shows only on live bills, so look at a few in January when sessions open. Maryland bills whose
     money starts in a later year keep "the money for it would come in a later year's budget" (the owner, 2026-12-07). (b) Dec 8 follow-up emails to legislatures (drafts:
     scratchpad followups-dec8.md: UT, AL, WV, TN, OK, ME, RI, VA optional; IL, GA, SC about Dec 15): log the ones sent.
   - **In progress:** a site-wide review of robotic generated wording (read only; worst examples to the owner first);
     paired bills count as "passed both houses" only when one bill passed both (the owner, 2026-12-05), in every state
     and year, with a line on stalled pairs ("Each house passed its own copy; neither passed the other house"):
     screenshot first; then Washington's older companions (2015-20, branch worktree-agent-a52c05b70a4831bc6) merge.
     Tennessee's "Re-ref." data_check check (branch tn-reref-check) merges with the money step.
   - **Arizona web service, bills and votes (merged 2026-12-05, owner's yes):** states/az/fetch_service.py copies the
     service 15 minutes a run beside apps.azleg.gov (about 60 runs). When data/az/legservice/<year>/complete exists,
     compare again and ask the owner before switching (AZ_BILLS=service). Conference committees aren't in the service:
     ask the webmaster, or keep apps.azleg.gov for those few bills.
   - Done and published 2026-12-05/06: chapter numbers on issue-page laws; first-steps prompts (star nudge, "She could
     decide any day. Deadline: about Dec 16.", "Follow this list"); side picks counted; History shows no future dates
     (the governor's estimated deadline moved to Next, with a check); cards show "Your legislators" by the panel's rule
     (test/card_parity.js); bill-view drift fixes + Issues/Topics line; Arizona documents index, agendas, members,
     chairs; Stahl Hamilton's vacancy; watchlist redesign; Your bills sidebar; "different versions"; issue year pages
     folded; publish-check FAILs.
   - Follow-ups: Congress differ levels after the next us download (data_check us no "no level" FAILs); Maine contacts
     (contacts_accept=me or the auto-accept ~Dec 10); Search Console ~Dec 10 (Sitemaps "Last read"); engagement page
     ~Dec 19 (did the first-steps prompts turn visits into stars, follows, drafts?); states/ny/profile.js govPronoun
     "She" changes with the governor; Congress HR 1849's procedural latest-action line; the "why it's here" line on Your
     bills' issue lists.
   - Bill-view review step 3 (one shared renderer for every view): not approved yet; the parity test is built.

0d. **Alabama: switch 2027 to the LegiScan backup on Dec 22 if alaleg.gov hasn't answered (the owner, 2026-12-08).**
   The access request (2026-12-02, follow-up 2026-12-08) is open; prefiled bills start about January. If no answer by
   2026-12-22: set states/al/profile.py `SOURCE = "legiscan"` (states/al/NOTES.md "LegiScan as a fallback"), run the
   LegiScan job on GitHub, and check the 2026 comparison. Members/committees from alaleg.gov's pages and a calm notice:
   in progress 2026-12-08.
0c. **"Why it matters" on bills site-wide (idea, the owner 2026-12-08):** a short written statement of why a bill
   matters (what it would change, who it affects, whether it's a first or a model others copy), like the notes on her
   lists (the Earth list; the all-states AI list being drafted 2026-12-08), but on bill pages everywhere. To work out:
   which bills get one (all is too many to write: live bills on issues, landmark laws, bills with many watchers?), how
   it's written and checked (the bill's own record and text; nonpartisan, no positions; marked as the site's own words,
   unlike "What it does", which names an official source), how it's kept current, and where it shows in the panel.
   Mock first.
1. **Congress: the Senate Democrats' leader.** Done 2026-12-02 (Schumer from 2027-01-03, LEADERS_NEXT).
2. **Legislators now sitting:** checked live 2026-12-03 morning: ND (80-14 / 41-6), DE, IN, SC, FL, NV, PA, ID, HI, ME,
   TN (69-30 / 27-6), OK House all right. Alabama wasn't (its job stopped at fetch.py's refusal under bash -e: fixed
   1d0d72b): check it after the next run. OK Senate, WV, NH merged 2026-12-03 (067242d): check after the next run.
   California switches December 7 (in progress: states/ca and seated.merge()'s same-surname fix).
3. **"Waiting on money" lines for Oregon, Nebraska, Utah and Texas:** built 2026-12-02 (docs/features.md, each NOTES.md
   "The money step"). Left: (a) Oregon's contacts: contacts.py now names each house's Ways and Means co-chair; check the
   chair rows after the next download run; (b) Utah's fiscal notes' amounts: built in the fiscal-notes mock (2026-12-03,
   states/ut/fiscal.py, pf.utleg.gov; moneyAhead()'s line before a bill is held); (c) Texas's LBB fiscal notes (read on
   GitHub by states/tx/fiscal.py since 2026-12-03) and the General Appropriations Act's Article IX
   contingency sections ("due to enactment of SB 14"), read by a download run (the FTP and capitol.texas.gov don't answer
   the owner's computer; house.texas.gov's robots.txt bars Claude's crawlers): then a Washington-style "the House's budget
   includes money for it" line; (d) in January, read the lines on a few live bills in each state.
4. **2027 calendars:** done 2026-12-02 (KY Mar 30, MT May 1 draft; notes/sessions-2027.md).
5. **Live checks after today's publishes:** New York's bills updated since Dec 1; California; Virginia's "left in
   committee" bills and its list part's size (111 KB before); Missouri's committee votes; the odds chart; Michigan's
   journals; the front page's topic filter ("ICE" finds Immigration); New Mexico 2019's three laws and New Mexico's
   Trends section; the money step and testimony rows on a few bills. (New York 2015-16 confirmed live: `nodata` no longer
   lists ny.)
6. **First GitHub results to read:** twin counts in a week (below). (Read 2026-12-02 night and fixed where wrong: NE's
   veto letters, WA's veto archive, HI's veto messages, CO's amendments, VT's API copy, MI's joint resolutions'
   analyses, KS 2023-24 votes, RI's texts; each state's NOTES.md.) Next GitHub runs to look at: Washington's ESSB 5693
   of 2022 veto letter read by OCR (`veto messages:` line; data/wa/vetoes/2022/2022-veto-5693.txt starts "[read from a
   scan by OCR]"); Nebraska's 11 letters on the bill pages.
7. **The daily contacts audit** (tools/contacts_audit.py, in publish.yml's checks): work through its table, GitHub's copy
   first (`gh workflow run copy-data.yml -f state=<st>`: a local data/ copy can be weeks old, and the first list here,
   "IL 177 with no email or page, US 14, MN 5", came from one). **Worked through 2026-12-02** against GitHub's copies
   (fixes on their way with the next download and publish): Delaware's 154th from the caucuses' own member pages (no
   phone 10 -> 0, no email 9 -> 0); Mississippi's 19 and Utah's 6 with no number of their own get the official shared
   line (Capitol switchboard; House main line); Illinois's offices from the member files (177 -> 0); Congress's Mark
   Tedford (sworn in 2026-11-28) a page and form. **Left:** North Dakota's 20 list no phone anywhere official (states/nd/
   NOTES.md); Nevada's 15 members-elect without an email: the owner approved decoding leg.state.nv.us's
   Cloudflare-obfuscated addresses (2026-12-07; states/nv/NOTES.md), done in fetch.py; the live lists gave 60 of 61
   members one (Danielle Gallant, Senate 20, lists none): check the live "Find your legislators" after the next GitHub
   run; Hawaii's 2027 file (in
   since 2026-12-02 evening) gives all 76 a phone, 8 new members no page until January; "No office" in WY, ND, HI, TX
   and others is what their sources don't have. Not looked at here: MO (155 lost on its 2027 file) and PA (29).
8. **D.C.'s and Vermont's "Where the data comes from":** done 2026-12-03 (e89c7d0).
9. **Budget calendars for Wisconsin and Ohio:** built 2026-12-03 (states/wi/money.py, states/oh/money.py; each NOTES.md
   "The money step"), live with the next publish. Left: in January 2027, check that the 2027 budget bills are found by
   `budget()` once introduced (Wisconsin's "constituting the executive budget act", Ohio's main operating bill's title,
   money.py's `MAIN`), that Wisconsin's 2025-26 joins the measured sessions, and that contacts name the new Finance
   chairs (Wisconsin's Assembly co-chair comes from contacts.py's "Co-Chair" since 2026-12-03).
10a. **The /issues/ overview's year row back before 2023** (the owner, 2026-12-03): the redesigned index page's years run
    2023 to this year (every state full). Once the remaining older-summary runs finish (Kentucky 2017-22, Missouri
    2015-18's redo and Senate summaries, Nebraska, DC, Wisconsin, New Hampshire; notes/older-summaries-survey.md), rerun
    `test/issues/light_recall.py` and, if the older years' estimated recall is near the recent years', add 2019-2022 to
    the row (and the range), marked as partly counted where a state is.
10. **Older years' runs to start again on GitHub** (states/LIGHT.md, "The per-bill `what` runs, checked 2026-12-02
    evening"): Wisconsin 2021 (still missing on the live issue pages: `nodata` lists wi for 2021-22), Wisconsin 2017 and
    2019 (`what=true`), New Hampshire 2016 and 2018-22
    (`-f state=nh -f what=true`, about a year a run). Then `python3 test/issues/light_recall.py <.issues-cache> --write`
    and commit issues_recall.json. (2026-12-03: MI 2021 done, run 47022892254, 1,523 bills with "What it does". The WI and NH runs started at
    01:36 restored an empty cache saved by two cancelled runs and began again from nothing (states/LIGHT.md, "Why those
    two ended"; light-history.yml fixed): delete light-keep-wi-47012967025 and light-keep-nh-47012971042 with `gh cache
    delete`, and if those runs end unfinished, compare their saved copies' sizes with light-keep-wi-46761949011 and
    light-keep-nh-46647838225 before the next run.) Also the twins in the light files: `light-history.yml` with `redo` for Indiana, and for
    Kentucky after its `what` runs finish (too slow from the owner's computer; states/LIGHT.md "Identical House and Senate
    bills in the older years").
11. **Older years on the owner's computer:** done 2026-12-03 (Massachusetts 2021-22 564 laws / 5 vetoes; Texas 2019
    1,373 / 56 checked against the FTP histories and the journals; "Done recently").
    **Vetoes overridden later (2026-12-03, docs/data-traps.md; states/LIGHT.md "Vetoes overridden later"):** fixed KS
    2015/2017/2021, HI 2015/2019/2021, MD 2017, UT 2018/2022 light files, Idaho 2023's H 292 and Massachusetts's three
    chapters without "An Act". Left, after the branch is merged: `gh workflow run light-history.yml -f state=<st> -f
    overrides=true` for me, tn, ri, ok, vt, dc (their LegiScan zips are on GitHub only), then read data_check's
    "not yet checked ... for overrides" LOOK lines; and Kansas 2015-16 still has 217 laws against the official 219.
12. **Look for each state's official data service before crawling its website** (2026-12-01, after Arizona's webmaster
    pointed to www.azleg.gov/xml/legservice.asmx, which the survey never found): for each state read from web pages or
    under a crawl delay, look for an API, web service or bulk files (the legislature's "developers", "data", "xml" or
    "api" pages; robots.txt's disallowed paths can name one), and ask the legislature when one is barred.
13. **The odds chart's headline** can drop its "In 2023-24" qualifier for Nebraska, Virginia and Michigan once the third
    ending reads light sessions' `partOf` (build_data.py's outcomes() already counts it).
14. **The coverage chart** (claude.ai/artifact/2zaBRMjgXLDch13k6ghsWR): done 2026-12-03 evening (version 15),
    remeasured from the publish that went live at 19:31 UTC (commit 83251e6): new columns "What it costs" (fiscal notes)
    and "Hearing video"; "Committee agendas" is now "Agendas and calendar files"; "Voters' results" counts referred laws
    too; "None this session" where a zero in "Passed in different versions" was checked by hand (AL, AR, CT, OR, WY, RI).
    Cells marked "Coming" (merged after that publish) to update once the next publish is live: fiscal notes for WA, MI,
    MD, SC, ND, DE, NV, AK (headlines) and OH, KY, AR, IA, NE (links); hearing video for AZ, AR, MI House and NC House
    floor audio. "Filling in" for video in TX, OR, LA, MD, MN Senate, WY (no recordings on the page yet). Remeasure with
    the scratchpad's cov4 scripts (fetch.py now keeps the shards' fiscal notes, version diffs and videos; measure3.py).
15. **From the review of New York's LRS** (2026-12-02; "the owner doesn't use it": a paid subscription of the Legislative
    Bill Drafting Commission, possibly with republishing limits; the site's free sources cover what it tracks). Topics to
    explore: (2) does nyassembly.gov publish the Assembly's floor calendars openly (better than the Rules-agenda
    estimate)?; (3) statutes: link a bill to the law sections it changes (the Senate API serves the consolidated laws
    free; on the site since 2026-12-03, notes/statute-links.md; later: "bills that change this law"); (4) speed: how soon a status change appears in the Senate API vs. LRS's description of its updates (only if a
    public way to check exists); (5) bills before 2015: low value, not planned. ((1) is "What changed", in progress.)
16. **Omnibus bills, the rest** (docs/features.md "Acting on omnibus bills"). Done 2026-12-03: Missouri (combined bills'
    "Combined into" lines and the Senate's summaries of truly agreed bills: 31, 97, 28 bills in 2024-26), Kansas (the
    supplemental note on a law that didn't go to conference: 12 in 2025-26), Minnesota's worded source lists; Maine's
    budgets marked omnibus, Idaho has none (one appropriation per agency). Asks (`omnibusAsks`) stay MN and NE only:
    Missouri's bills are added on the floor and in conference, not by one committee (states/mo/NOTES.md); Kansas's a few a
    session; WV's are agency-rule bundles; VA, DC, NM, CT committee merges of a few. Searched every state's history lines and
    summaries (2026-12-03) for "contents/provisions/language of", "combined/merged into", "identical to": nothing else
    official (Massachusetts's "Accompanied a new draft" bills are already one record with the draft). Left: Kansas's laws
    that went to conference (26 more bills named in their notes) need the conference committee report briefs (the CCR
    PDFs answer a Cloudflare check here: try from GitHub); Missouri's House laws (the House's summaries don't name what
    they match); a dead bill's text inside a same-session law's text (Minnesota: needs the bills' texts, as California's);
    Minnesota's special-session summaries cite nothing; a summary of a version other than the law's year is skipped (SF
    2511 of 2026); bills marked only by a law's list, a summary or PART_OF have no day, so no news (giving them the law's
    day as news is a page change: ask the owner); a summary saying a bill went into one that isn't a law isn't read.
    Congress and New York have no asks: their records don't say which bills went into the NDAA or the budget.
17. **Small ones:** data_check LOOK lines (went through GitHub's 2026-12-03 run, 2,222 LOOKs, 0 FAILs, on 2026-12-03:
    the "history predates the session" bills are prefiles and carry-overs, now left out; fixed: WV's mistyped year, IN's
    Open States names joined only bills 1000+, MI's 2025 Senate roll calls split over lines, MO's "Excused from voting"
    and ex officio notes, leads that were only definitions or tie-bars (TX, MA, AK, MI); WY's line-item vetoes and
    introduction votes quieted. The local-only items were stale data: TX's "37 of 1010 boilerplate", MO/PA split votes,
    WY's contacts pages, MA's House roll calls 0% (pdftotext, fixed 2026-11-22). Not yet looked into, by kind: bills
    passing a house where every floor vote had more noes (AZ, ME, NH, OK, VT, NC, US), first committee's votes against its
    report (HI, MO, MT, NJ, PA, TN, WY, NY), committee votes over the usual size (25), floor votes on a day with no history
    line (18), vetoed bills with no veto message (11), laws' summaries sharing no words with their title (PA 77 of 239
    in 2023), MA's new-draft numbers with floor votes (expected?). Fixed the same day: PA's contacts.py rewrote contacts_2025.json with the
    members-elect, so 2025-26's votes by members who left lost their seats (12.4% untied); the members-elect now go in
    contacts_2027.json and the 2025 file keeps the 29 who left, marked "left" (1.9% untied). Other early states checked.)
    notes/from-albany-2026-11-12.md (items 1-3 done) sits
    uncommitted in the main checkout; reconcile the 87 LegiScan queries counted on the owner's computer (58 on 2026-11-30,
    7 for Arizona 2017-22's topics and 22 for Minnesota's older years on 2026-12-01) with GitHub's count; noted with the
    ballot results (2026-11-30), not yet looked at: "Delaware's explainer says 'the Legislature'; CT and HI's alternative
    routes drawn as one passage."

18. **From the review of other trackers and legislatures' own sites (2026-12-02; found missing from this list
    2026-12-03).** Done: testimony/comment links (12 states), phone scripts, "What changed" (NY). Left, ranked by value ((a) and (b) started 2026-12-03, the owner's yes):
    (a) **Hearing video links and calendar files:** most legislatures publish a livestream or archive link per meeting
    (read per state like agendas); an .ics file per hearing, per watchlist and per committee from the agenda data
    (easy). (b) **Fiscal notes:** live 2026-12-03 (the owner approved after the mock; TX, OR, UT, WY, NM, VA, NC, MO, LA
    with headlines, Texas's held to links until checked; FL, US links; notes/fiscal-notes-survey.md). Second round built
    2026-12-03 on a branch (WA, MI, MD, SC, ND, DE, NV, AK headlines; OH, KY, AR, IA, NE links; CA dropped as a duplicate
    of "Committee analyses"; KS, IN, MT not built: the survey). Left: the checks under "Waiting on a date". (c) **Email or text alerts for one bill** ("tell me when SB 12 moves"),
    as legislatures (Texas's MyTLO, nysenate.gov's My Bills), Congress.gov and GovTrack offer: the owner, 2026-12-03: "I do want them in
    the future, but it is a bigger discussion - not just one bill - and we'll need to think carefully about design and
    how to host." Prepare options for that discussion; don't build yet. (d) **"What changed" beyond New York:** California built 2026-12-03
    (states/ca/version_diffs.py; notes/version-diffs.md section 6): after merging, check the CA job's "version diffs
    2025: N of 3428 amended bills with records" lines until the first copy is in (about 14,300 files, a few runs), then
    read a few bills on /ca/ and the publish's file count (about 95 more files). The fold is on the current and the
    previous session's pages (2026-12-03): from January 2027 New York's and California's 2025-26 pieces (about 75 + 95
    files) stay while 2027-28's grow; check the publish's count stays under 19,500. Texas, Washington and New Jersey
    built 2026-12-03 on a branch (notes/version-diffs.md section 7; states/version_common.py): after merging, check
    each job's "version diffs: N bills with records, M of K amended bills read" lines until the first copies are in
    (TX about 11,000 files at about 120 a minute, 8 minutes a run: about 12 runs; WA about 4,500 at three at a time:
    several runs; NJ about 2,300, two or three runs), read a few bills on each page, and the publish's count (about 120
    more files). Next by value: Illinois (ftp.ilga.gov's engrossed/enrolled texts, about 2,500 files a session at its
    10-second crawl delay, with the LRB amendment synopses already held as the top line), then North Carolina, Michigan,
    Ohio; Florida waits (PDF texts only, its 10-second delay already spent), Pennsylvania couldn't be sampled from the
    owner's computer (403). (e) **Watchlist on more than one
    device** (none by design; the shared-list path covers part). (f) **Public tallies of positions** where a
    legislature publishes them (NV's Opinion Poll reports, the NY Senate's aye/nay, VA House and TX House comment
    compilations). Not planned: keyword alerts (the owner chose issues only), lobbyist-only features.

19. **From the coverage chart's gaps (remeasured 2026-12-03, claude.ai/artifact/2zaBRMjgXLDch13k6ghsWR), not yet
    planned elsewhere:** (a) **Money step in more states** (WI and OH built 2026-12-03; Pennsylvania, Illinois and Georgia
    built 2026-12-03; North Carolina, Michigan, New Jersey and Massachusetts built 2026-12-03, each NOTES.md "The money
    step"); Arizona, Tennessee, Maryland, Minnesota and Colorado built 2026-12-05 (profile `moneyLine`). Left from them:
    Arizona's "also referred to Appropriations" line needs convert.py to keep pending assignments (GitHub's cache only) and
    the Senate money committee's name each January; Minnesota's `fundCal.newGov` (2031) and Maryland's new-governor rule
    (2031) by hand; Maryland's 2027 budget days from the roll calls in March; Tennessee's and Arizona's chairs aren't in
    the contacts (asks go to the leaders); a data_check check for Tennessee's "Re-ref." trap (docs/data-traps.md). Left for later: Michigan's fiscal agency analyses
    ("FISCAL IMPACT", MCL 4.1502/4.1602) would say which bills cost money (only "What it does" is kept); North Carolina's
    governor's release days (`fundCal.released`) and New Jersey's later budget message for a new governor
    (`fundCal.later`, next 2030) and Michigan's `fundCal.newGovernor` (2031 if one is elected in 2030) are by hand;
    Massachusetts's Senate Ways and Means chair shows the joint committee's two chairs until contacts.py's fix (2026-12-03)
    runs at the next download. Left for later: Pennsylvania's fiscal notes themselves (palegis.us, by printer's
    number: would say which bills cost money); Illinois's contacts name the appropriations committees in short
    ("Approp-Health and Human Services"), so their chairs aren't matched to the records' names (the asks fall back to the
    Speaker; also affects the chair rows of bills waiting there); Pennsylvania's `fundCal.firstTerm` needs 2031 if a new
    built 2026-12-03, each NOTES.md "The money step"): next by population and how much a budget decides bills' fates:
    North Carolina, Michigan, New Jersey, Massachusetts, Arizona, Tennessee, Maryland, Minnesota, Colorado; measure each
    state's money-committee routing first. Left for later: Pennsylvania's fiscal notes themselves (palegis.us, by printer's
    number: would say which bills cost money); (Illinois's shortened committee names in contacts: done 2026-12-03,
    states/il/NOTES.md "Committee names in contacts": chair rows 25 -> 93 of 93 bills in committee; the asks go to the
    bill's appropriations committee chair, else the Speaker); Pennsylvania's `fundCal.firstTerm` needs 2031 if a new
    governor is elected in 2030.
    (b) **Testimony links: second round done 2026-12-03** (docs/features.md, notes/testimony-systems.md): SD, MA, ID,
    CT, CO, MI House and DC linked; "Or email the committee" for NJ, DE, NM Senate and MN House. Third round (2026-12-03,
    the owner's "yes" to each): every email row now drafts "Testimony on <bill>" like the other Draft rows; Vermont and
    Rhode Island from each committee's own page (states/committee_emails.py, weekly, fill at the next downloads); NJ's
    Register to Testify form linked when a meeting has it (fetch.py's registrations()). **Illinois: blocked** (www.ilga.gov
    answered robots.txt itself with 403 "Automated Request Blocked ... use the public file repository", 2026-12-03, first
    request): not wired, nothing read; owner's call whether to ask the webmaster (who answered on 2026-11-24) for the
    hearing ids in the repository or permission to read the hearing pages. Found: Rhode Island's House Small Business
    page prints "@rillegislature.gov" (a typo; left out until fixed); Vermont's House Appropriations page names no
    Committee Assistant (no row). Left, can't yet: Iowa (submit link for an upcoming meeting: January 2027), Kansas (Cloudflare challenge,
    from GitHub too), Wisconsin (no address published), Michigan and Minnesota Senates (email; not determined).
    Found on the way: Massachusetts's chair row (from the plan's book, no contacts committee) still asks the chair to
    "put it on the committee agenda" while the bill is on one (S3288, hearing Dec 10).
    (c) **Voters' results for the last 7 states (done 2026-12-03, but for November 2026's certified figures):** New
    Jersey's six amendments of 2018-21 entered from the Division of Elections' official lists; Mississippi, Nevada,
    Pennsylvania and Wyoming sent nothing to the voters from the sessions shown (each NOTES.md); Maryland's three and
    Tennessee's three November 2026 amendments wait for certification (below). Referred laws (the owner, 2026-12-03:
    yes): marked in every state with results (states/referred.py; docs/features.md). Still open: **Nevada SB 428 of 2023**
    (2024 Question 5) has no result: the Secretary of State's canvass is behind a bot block; the owner could read it in a
    browser (reported 942,828 yes, 433,583 no) for states/nv/ballot_results.json. **California SB 417 and SB 42 of 2025**
    (November 2026 Propositions 1 and 4): enter the results from the Statement of Vote after December 11, 2026.
    **Arizona's referred statutes** (concurrent resolutions, kind "measure": Propositions 311-315 of 2024, 316-320 of 2026)
    aren't kept at all: keep them as Colorado's referred bills (fetch_azleg.py and convert.py take only amendments now)?
    And SCR 1021 of 2024 (Prop 313) still shows as an amendment, though amended into a statute.
    (d) **"What it does" where it's partial:** Georgia: bill-text leads built 2026-12-03 (states/ga/billtext.py; after
    the branch is merged and workers.yml has uploaded the relay, check the GA job's "<session> bill texts: N read, M left"
    lines until both sessions are read, about a day, then remeasure: about 76% of 2025-26 and 43% of 2023-24 expected;
    2023-24's Daily Reports, `daily.py --backfill`, would add more). Arizona 33% (bill texts filling to mid-January).
    Alabama 88%: the rest are local bills (95%: no synopsis is written for them; the "Relating to X County; to ..." title
    shows as the summary) and a few statewide amendments: nothing to add. Alaska 77%: the rest only change wording inside
    existing sections; the owner chose the agencies' fiscal notes' analyses (2026-12-03, states/ak/analysis.py; about 95
    more bills a Legislature, about 91% then; after merging, check the AK job's "<year> analyses: N bills" lines). Mississippi: measured twice, not wired
    (states/ms/NOTES.md, 2026-12-02: the long title already says what the leads say).
    (e) **"Passed in different versions" unmarked** in Alabama, Arkansas, Connecticut (and others the chart shows "No"):
    read each state's concurrence/conference lines. (f) **Photos** where under 90%: Colorado 70%, Delaware 69% (new
    members), Connecticut 79%, Hawaii 87%, Arkansas 90%: the legislatures' own member pages, then Wikidata (approved).
    (c) **Voters' results for the last 7 states:** MD, MS, NV, NJ, PA, TN, WY (certified results; quick).
    (d) **"What it does" where it's partial:** Georgia 50% (1,120 bills have only the official title: the Daily
    Report covers only bills that moved; try the bill texts' opening, as Arkansas), Arizona 33% (bill texts filling to
    mid-January), Alaska 77%, Alabama 88%; Mississippi none (no summaries published: bill-text openings as Arkansas?).
    (e) **"Passed in different versions": done 2026-12-03.** Alabama, Arkansas, Connecticut, Oregon, Wyoming and Rhode
    Island's current-session zeros are real (every bill sent back ended agreed; 10 checked each, in their NOTES.md);
    Washington, Michigan and Ohio had no reading at all and now do (WA 5/8/5, MI 63/2, OH 10/21/1); Maine's missed
    insisted-on engrossments (SD 1908). Left: the chart says "No" for a true zero: show "None this session" there.
    Maine's SD 771 shows a Senate passage that was reconsidered and failed (not fixed). (f) **Photos: done 2026-12-03
    where the legislature allows** (before → after, locally; GitHub's runs finish the copies): Arkansas 120→134/134,
    Delaware 43→61/62, Hawaii 66→69/76, Idaho 84→105/105, Indiana 95→139/150 (API portraits), New Mexico 88→110/110,
    Mississippi 151→170/170, Maine 80→165/184, Colorado 70→73/100 (Commons titles), Connecticut legpics by seat (only
    reachable from GitHub). Still short, for later or the owner: Colorado's photos are under a robots.txt-barred path
    (ask the Legislature); South Carolina's /images/ and Tennessee's capitol.tn.gov are barred; Vermont's member pages
    have them (crawl-delay 30, ~46 pages: a slow roster); New Hampshire's gc.nh.gov doesn't answer from GitHub; North
    Dakota's, Nevada's and Hawaii's new members have no photo posted yet (January); Maine's 14 new senators.
    (g) **Committee agendas, Georgia's Senate** (only in a gated API: ask for access?). (h) **Became law inside a
    bigger bill** is "Not recorded" in most states: searched every state's records on 2026-12-03 (item 16): Missouri and
    Kansas now have it; elsewhere the records don't say (Massachusetts's folded bills are one record with the new draft:
    the chart could say so). Next would be text comparisons as California's (needs each state's bill texts).

- **New York "also changed by N other bills" (dropped 2026-12-03, the owner: "Drop it"):** built on branch
  worktree-agent-a035197c7355f73cc (525c37a, not merged). Bills sharing a law section are mostly unrelated (Insurance Law
  § 3221 is the catch-all for group policies: 165 bills); "Similar bills" already finds related bills by what they say.
  Parked: finding bills by typing a law section into New York's search ("Tax Law 606"), notes/statute-links.md section 5.

- **First steps for visitors (2026-12-03; GoatCounter, last 30 days):** about 480 visits; almost every visitor-day had no
  starred bills (watchlist/<st>/none: NY 25, the front page 18, US 5 ...; one visitor-day with 1-5 bills), no stars, no
  drafts sent or copied recorded. Visitors browse but almost nobody acts yet. A design question for the owner when she's
  ready, not urgent: what a first-time visitor sees and whether the first step (star a bill, find your legislators,
  write to someone) is obvious enough. Look again with real traffic (with February's re-weighting of the plan);
  `python3 tools/goatcounter.py --days 30` prints the counts.

### Waiting on a date
- **About 2027-01-10: the owner's list's federal bills filed again** (the owner, 2026-12-06): the 119th Congress ends
  2027-01-03 and its bills die. Look up which bills on her list (earth-and-environment-bills-i-m-watching) were filed
  again in the 120th (HR1849, HR2211, HR4482, HR4791, HR6184, HR2881, S1958, and S320/S4822 if the House doesn't act) and
  swap in the new numbers with her OK. By hand: the site doesn't link a bill to its refiled version.
- **Search engines were blocked by Cloudflare (found 2026-12-09):** AI Crawl Control's "Training: Block" (Cloudflare
  Bot Management rule "Block AI training crawlers") blocked real Googlebot (AS15169) and BingBot: 632 refused crawls in
  a week, Google knew 5 pages and had indexed 1 (403 on /, /pa/, /us/). The owner set Training to Disallow and blocked
  only the AI-training crawlers one by one (Googlebot, BingBot, Applebot, AI search/assistant fetchers and archives
  allowed); live test of / passed and indexing requested 2026-12-09. Check about 2026-12-12: Security events show no
  Block for 66.249.x / 157.55.x / 207.46.x, Search Console's 403 validation passes, Pages' known count climbs.
  Optional: "Enable Bot Preference Sync" (adds the Disallow to robots.txt).
- **About 2026-12-05: Google Search Console** (the owner set it up; traffic strategy 2026-12-03): the sitemap
  (https://statebilltracker.org/sitemap.xml, 175 child sitemaps) showed "Couldn't fetch" since Nov 28; resubmitted
  2026-12-03 and Google's live test says "URL is available to Google". Ask the owner whether Sitemaps now shows
  "Success" and a page count, and the Pages report's indexed count; the 2 "403" pages: get their addresses.
- **About 2026-12-08: Maryland's and Tennessee's November 2026 amendments, certified.** Maryland: the State Board of
  Canvassers certifies within 35 days (elections.maryland.gov's results pages read "Unofficial" until then): enter
  Questions 1-3 as "2026:HB604", "2026:SB933", "2026:HB2100" in states/md/ballot_results.json. Tennessee: the
  State Election Commission's certification (December; sos.tn.gov refuses automated reading, so read it by hand or
  find another official copy): "2025:SJR1", "2025:SJR9", "2025:SJR25" (states/md/NOTES.md, states/tn/NOTES.md).
- **Texas's fiscal note headlines (built 2026-12-03, held back):** after the branch is merged and Texas's download job has
  run once (states/tx/fiscal.py reads 6 minutes of notes a run into data/tx/89R/fiscalnotes.json), read 20 against the
  notes themselves:
  `gh workflow run copy-data.yml -f state=tx`, then `gh run download <run id> -n data-tx -D /tmp/data-tx`, then
  `python3 states/tx/fiscal.py --check /tmp/data-tx/89R 20` (the folder holding billhistory/ and fiscalnotes.json,
  wherever the artifact unpacks it; each line: the headline, the words it was read
  from, the note's address on capitol.texas.gov: open it in a browser and compare). If all 20 are right, set
  `FISCAL_HEADLINES = True` in states/tx/profile.py (until then Texas shows the links only). Also look at Utah's, NC's,
  MO's, LA's and VA's first headlines on a few live bills (their notes are read on GitHub too; the rules were checked on
  samples: notes/fiscal-notes-survey.md).
- **Second-round fiscal notes (built 2026-12-03 on a branch; notes/fiscal-notes-survey.md), after merging:** the notes
  are read only on GitHub, so read each state's data_check LOOK line ("fiscal notes: N of M bills linked, K with a
  headline") on a copy of its job's data (copy-data.yml) once they've filled in. **About 12-05:** Delaware's and Alaska's
  headline counts (DE about 35-40% of linked notes; AK about 280 + 330 notes to read); Ohio's backfill of the documents
  pages' Fiscal Notes lists (about 3 days; near every bill linked). **About 12-07:** Washington (about 4 days of runs;
  headlines for about 60% of linked bills in all three biennia); Michigan's re-read caught up (its log's "fiscal impact:
  N read again now ... left"; the headline share, 14% so far, lower than the survey's 30%: look again once all are read;
  appropriation bills' totals not yet shown). **About 12-09:** Maryland filling in (the log's "<year> fiscal notes: ...
  read"). **About 12-06:** South Carolina's first full copy (about 30 runs): the real coverage, and whether H 3529's "may
  not begin until funding ... is appropriated" should still allow its "Costs the state's general fund about $X a year"
  line (none shown yet). North Dakota's ~240 older notes a biennium fill in over the first 2-3 runs; a few of its "by"
  names are abbreviations ("NDPERS", "WSI", "NDUS"): spell out if wanted. Iowa's links grow as its official bill pages
  are read (up to 255 of 2025's bills). Later, if wanted: Washington's Department of Revenue notes' own revenue table,
  Delaware's revenue and named-fund notes (both link only now). Delete the helpers' remote branches
  worktree-agent-ab28b0a100b4b3151 and worktree-agent-a46771ca073aca745 on GitHub (the permission check refused it).
- **DC's committee votes (built 2026-12-02, states/dc/reports.py; not yet on main when written):** after the branch is
  merged and a few download runs have read the reports (about 6 minutes a run, newest first; a few hundred reports a
  period), run `PYTHONPATH=. python3 states/dc/convert.py` on a copy of the job's data and read the "reports' votes" counts: reports
  with no vote read (a committee writing its own way: add the wording to reports.py's `votes()`), names not matched to
  one member, votes of another committee or day. Hand-check a few new committees' wordings.
- **The dated list for January is notes/sessions-2027.md's "January 2027 checks" table** (2026-12-02 late: KY's last day
  Mar 30 and MT's May 1 entered; Congress's Jan 3 confirmed; Schumer (US Senate Majority Leader from Jan 3) and Todd
  Johnson (NC Senate pro tem from Jan 13) entered; NH's POSITIONS fixed; all 36 governors' races checked, 21 new
  governors entered with their days). Next looks: Idaho caucuses Dec 4, VT Speaker Dec 5, KS Speaker Dec 7, NY and HI
  calendars Dec 15.
- **2026-12-03:** after the LegiScan one-off (above), check that the LegiScan job's Sunday datasets resume and that TN, OK,
  ME, RI, VT and DC stayed current meanwhile (master lists and getBill still worked). Since 2026-12-01
  legiscan_light.py downloads datasets only on GitHub.
- **2026-12-05:** Vermont's Speaker (Lori Houghton expected, from 2027-01-06). **12-07:** Kansas's Speaker; California's
  members switch when the houses' sites do (confirm); Alaska's governor's page titled "Email the Dunleavy
  Administration" after Dec 7. Each in notes/january-2027-leaders.md.
- **About 2026-12-08:**
  - Follow up the data requests (notes/data-requests.md): Utah, Tennessee, Oklahoma, Maine (sent 2026-11-24), Rhode
    Island (11-30), West Virginia (11-30). Remind the owner if none has answered; Utah's matters most before January.
  - Ballot results, again 12-15 (states/<st>/ballot_results.json): still to enter once certified, Virginia's HJ1, HJ2,
    SJ2, SJ3 of 2026 and California's SCA1 (Statement of Vote due by mid-December). Entered 2026-12-02 for about 30
    states where certified (4930f7a, 9355b70, 3d9034e).
  - Alabama's two bills still "on the governor's desk", SB 377 of 2018 and SB 323 of 2022: try the Secretary of State's
    act records (arc-sos.state.al.us, down on 2026-12-01) again: Act 2022-374 (SB 323 may be it) and 2018's acts for
    Colbert County. Tried already: states/al/NOTES.md. Until then both stay at the desk (never a law by default).
- **About 2026-12-09:** the twin-bill counts of the states joined 2026-12-02 (most fill in as GitHub reads the texts).
- **About 2026-12-09:** Arizona 2023-24's committee roll calls read in full (the az job's "older sessions' committee
  roll calls: N bills read, M left" line; about 1,650 bills, 300 a run after 2025-26's backfill); then run
  `python3 test/data_check.py az` on GitHub's copy and read a few against apps.azleg.gov (states/az/NOTES.md).
- **Mid-December:** Arizona's staff summaries backlog done (the az job's "bill summaries: N read now, M left" line; read a
  few against the documents); D.C.'s LIMS runs read changed bills (the LegiScan job's log: "period 26 ... N details read").
- **2026-12-15:** New York's scheduled last day into data/session_calendar.json (the Assembly calendar; again Jan 6); US
  Congress, a law moving Jan 3; Hawaii's session calendar (again Jan 20). notes/sessions-2027.md.
- **January 2027** (the january-2027-checks memory; notes/sessions-2027.md, notes/january-2027-leaders.md):
  - The first week: each state's run log for "a new session not listed in full yet"; the downloads and freshness checks;
    the daily accuracy check (tools/accuracy_check.py) for the first weeks; LegiScan's monthly budget with every session
    live; Missouri's batch rewrites and run times.
  - Session dates, with the day to look: Nebraska's calendar, DC's 2027 meeting schedule (Jan 6); Wisconsin's
    session-schedule resolution (Jan 8); Georgia's adjournment resolution, sine die and Crossover Day (Jan 12);
    Virginia's adjournment and crossover, cal2027_2.pdf (Jan 14); Washington's cutoff calendar, Vermont's crossover (Jan
    15); Kansas deadlines, Minnesota committee deadlines, Oregon chamber deadlines, Texas rule deadlines, West
    Virginia's calendar, Indiana's rules, Arizona's Senate timeline (Jan 20); North Carolina's and Arkansas's
    adjournment resolutions (Feb 15).
  - Leaders and governors on their days: Nebraska's Speaker (Jan 6), Texas's Speaker (Jan 12), Illinois's Speaker and
    North Carolina's Senate leader (Jan 13), Iowa's governor's day if the oath is Jan 15; Florida's weighin.html
    "Online:" line and profile.js once Donalds's contact page exists (Jan 5; profile.js switches to flgov.com by itself);
    Maine's govReach and weighin.html for Pingree (Jan 6; maine.gov answers 403). New governors (`GOVERNORS`).
  - New York's Senate after Andrea Stewart-Cousins's death (2026-11-27): LEADERS "S" is None and VACANT has "S:35". When
    Senate Democrats choose a leader, set LEADERS "S" (or LEADERS_NEXT with the start day); when the Senate's list drops
    her or a successor is seated, remove "S:35" ("Senate District 35: vacant" meanwhile).
  - D.C.: on January 2-5 the 27th Council appears (CouncilPeriods) and its first copy is whole within a run or two. If
    LIMS fails for days, build from `DC_SOURCE=legiscan` and put `dc` back in legiscan.py's command.
  - Floor calendars: check each new reader on a live calendar (notes/floor-calendars-survey.md's "January checks"; most
    were tested only on archived or made-up calendars).
  - The money step (states/ny/NOTES.md, states/ca/NOTES.md): New York's budget seasons first show on bills in Finance and
    Ways and Means; check that money.py finds the 2027 budget bills' days (exec, 30-day amendments, one-house "B" prints,
    passage), that `STATE.budgetSeason.testimony`'s addresses are still the hearings' (announced in January), and in
    January-March that states/ny/budget_prints.py reads the 2027 prints (the job's log: "Budget prints 2027"), that the
    governor's bills come before the one-house day is known (all "gov"), and read the first "A similar measure is in the
    governor's budget" lines live (the hearings' testimony row isn't offered for these bills yet). Not done, on purpose:
    predicting which NY bills go to a money committee (the memo's fiscal note: 55% precise, 30% recall) and budget asks
    for NY policy bills on budget subjects (needs the budget Parts' text: recommendation 3).
  - Virginia's budget amendments: budget.py finds 2027's budget bills and member requests once public (about January 22),
    the report day is read from the history, and the first runs finish the texts within the job's 30 minutes.
  - Vermont: LegiScan reads Vermont bills only for new roll calls (legiscan.py's own_copy()).
  - Omnibus asks: Minnesota's and Nebraska's first weeks (the fact lines, the window, this session's omnibus named once
    it's introduced, a starred bill now part of one following it in the Watchlist and /your-bills/).
  - Arkansas's representatives' own phones: redo for the new House (search again, or the owner's browser with Claude in
    Chrome); 25 found for the old one, 6 keep the House's lines.
  - Source delays once sessions start (2026-12-02): measure how long each source takes to show a day's actions, as done
    for Congress (states/us/NOTES.md "Recent actions"): Iowa (Open States first, official pages ~45 a run), the LegiScan
    states (LegiScan's lag plus the getBill allowance), Illinois (files synced nightly), California (daily zip),
    Missouri's House. The accuracy check reads the same source in most states, so compare with each legislature's own
    page for a few bills that moved that day.
  - Testimony and comment forms for the states left out (notes/testimony-systems.md; docs/features.md "Speaking up at a
    hearing"): Connecticut, Colorado, Hawaii, Michigan, Wyoming, Iowa, Illinois, South Dakota and the rest, each until a
    link can be confirmed (most need a posted hearing to test). Alaska's robots.txt bars ClaudeBot.
- **Late January 2027:** Hawaii from the Legislature's own pages (states/hi/capitol.py, data.capitol.hawaii.gov, from
  2027 on; states/hi/NOTES.md): the Hawaii job's log ("capitol: ..."), data/hi/capitol/2027/complete, then `python3 -m
  states.hi.compare_sources 2027` and `data_check hi`. Open States stays the fallback until the official copy is whole and
  checked; problems with the beta API go to Travis Morita, as he asked.
- **About mid-January:** Arizona's bill texts for bills no summary covers (states/az/billtext.py, at the 120-second crawl
  delay; the az job's "bill texts: ... left" line: 1,532 left on 2026-12-02).
- **End of December:** Oklahoma's older texts, read through LegiScan in December only (legiscan.py's `read_old_texts()`,
  laws first, about 7,500 of the ~30,900 queries all bills need): check `python3 states/ok/light_texts.py`'s sample
  titles, then copy data/ok/light_texts.json over (copy-data.yml, state=legiscan), `python3 states/light.py --what ok`,
  commit (states/LIGHT.md).
- **February 2027:** redo the plan's weighting with real visits (tools/goatcounter.py's `hits()` gives every path's count).
- **April 2027:** California's suspense lines first show; check that the hearing's day comes from the committee's list.

### Waiting on others
- **Alabama:** alaleg.gov/graphql answers 403 since ALISON moved (2026-12-02); access request sent 2026-12-02 to
  websupport@al-legislature.gov. Follow up **2026-12-08** (the owner, 2026-12-03: "December 16 is a long ways away"; or the Clerk's / Secretary of the
  Senate's offices); test/site_check.js's KNOWN_OUT keeps Alabama's staleness a LOOK until 2026-12-09. If no answer by
  about 2026-12-15: propose LegiScan (GitHub only) as Alabama's interim source until access returns (the owner's call). Prefiled 2027 bills arrive about January; the session opens 2027-03-02. On an answer: states/al/NOTES.md.
  **The LegiScan fallback is built and OFF (2026-12-03; states/al/NOTES.md, "LegiScan as a fallback").** To switch it on
  (the owner's decision): in states/al/profile.py set `SOURCE = "legiscan"` and push; nothing else. The LegiScan job then
  adds Alabama by itself (its 2026 dataset once, and 2027 from LegiScan's first listing); 2023-26 stay the Legislature's
  own. After its first run: `python3 states/al/legiscan_source.py --compare 2026` (on a copy of the LegiScan job's data:
  copy-data.yml, state=legiscan) and read every difference before 2027's bills are trusted. Cost: about 35 queries a
  month while out of session, 300-450 in January-February 2027 (prefiled bills), about 1,500 a month in session
  (March-June; peaks near 2,000), of the shared 9,000; other states' minor changes then wait more often for Sunday's
  datasets. To switch off when access returns: `SOURCE = "alison"`, then a full run of 2027 from the API.
- **South Carolina's roll calls:** robots.txt now bars /votehistory (found 2026-12-01; fetch.py's VOTES_PAUSED, every vote
  already saved kept). The owner asked the LSA 2026-12-01 through its website form; follow up about **Dec 15**. Since
  2026-12-06 (the owner's decision) the House and Senate Journals give the roll calls (states/sc/journals.py; 99.7% of
  the saved roll calls found, states/sc/NOTES.md). Left for the LSA's answer: excused vs not voting, which the journals
  don't say. In January: read data_check's SC journal lines after the first session days (new layouts?).
- **West Virginia:** www.wvlegislature.gov answers the owner's computer but refuses GitHub's runners (since about
  2026-11-23; the last copies are kept). The owner emailed webmaster@wvlegislature.gov (cc the Director of Reference &
  Information) 2026-11-30; follow up around **2026-12-08**; if still down in mid-December, the owner emails the Office of
  Reference and Information. A relay would get around the block: the owner decides, after asking. Don't work around it.
  Its older years' summaries (drafters' notes) wait on it too.
- **Arizona's web service** (www.azleg.gov/xml/legservice.asmx: agendas, documents, BillsUpdated; a username and
  password in each request's SOAP header): the owner asked for credentials 2026-12-01. When they come, save them as a key
  file and GitHub secret and move agendas, summaries, texts and floor calendars to the service (states/az/NOTES.md).
  Step 5 (bills and votes) built 2026-12-05 beside apps.azleg.gov's copy (states/az/fetch_service.py, 15 minutes a
  run): once data/az/legservice/<year>/complete exists for 2025 and 2026 (about 60 runs), copy the data, rerun the
  comparison (NOTES.md, "Bills and votes from the service") and ask the owner about switching; conference committees
  aren't in the service (ask the webmaster, or keep apps.azleg.gov for those few bills).
- **Veto letters** (notes/veto-reasons-survey.md, sent 2026-12-02): Florida's House bills (the House Clerk), Rhode
  Island (the Governor's Office, to post them on governor.ri.gov), Tennessee (the follow-up to OLIS), Virginia's 45 May
  vetoes of 2025-26 (the LIS API key, also for floor calendars; automatic acknowledgment only).
- **Hawaii:** tell Travis Morita (ticket 10584) if 2026's pages stay unreadable (measurenotfound since the archive move).
- **Utah, Tennessee, Oklahoma, Maine, Rhode Island:** their data requests (dates above, follow up about Dec 8).
- **Connecticut and D.C. older years' links**, **Minnesota's Revisor** (enacted texts; it didn't answer the owner's
  computer): nothing to do until it answers. Minnesota's leftovers there: 2017's elections summary's bill list in a
  sentence, and regular-session omnibus bills passed instead in special sessions.

### The owner's decisions
- **Hawaii's REST API credentials:** whether to request them (needs her name, email and accepting its beta Terms); not
  needed for the pages.
- **Veto letters by hand or not:** Florida's House bills (about ten a year, if the Clerk says no), Tennessee (2), Rhode
  Island (about 11), Delaware (the four vetoes of 2026-09-30, HB 329, HB 393, SB 231, SB 279, and HB 140 of 2024: no
  official copy found; states/de/NOTES.md), Indiana's HEA 1002 of 2024 (hook ready: states/in/vetoes_by_hand.json); the
  Texas Register on the Portal to Texas History (robots bars ClaudeBot by name) for future sessions. Texas's official
  2019 totals (lrl.texas.gov, gov.texas.gov, both barring ClaudeBot): ask if needed.
- **West Virginia's relay**, after asking (above). **South Carolina** if the LSA says no (above).
- **The seven open questions on the second ten issues** (Owner's list item 1, below).
- **Albany leftovers in Cloudflare** (2026-12-02): switch off `albany-cron`'s timer (Workers > albany-cron > Triggers; it
  calls a workflow that ignores it). Later, once she is sure, delete the `albany-lists` Worker and its KV `LISTS` (copied
  to state-lists 2026-11-22). Keep albanybilltracker.org's forwarding pages and /welcome/ny/.
- **Uptime alerts (launch checklist item 8, docs/hosting.md):** the owner, 2026-12-02: "I think we can wait on this."
  Offer again later (no date set). (Item 7, Stripe's website address, was done 2026-11-22.)
- **SEO** (notes/seo-plan.md; done 2026-11-28: bill addresses serve the tracker with the bill's text, bill sitemaps,
  Legislation markup, issue-page openings, legislator h1s, preview titles). Left: her Search Console export
  (Performance: queries and pages), measure in a month; links from groups and the press; statebilltracker.com 301.
- **Floor calendars, Texas:** the courtesy message is optional.

### The plan, in order (the owner, 2026-12-01), where each step stands
Built from the coverage chart but "weighted by how many people a gap affects (population), how much it matters during a
session, when it matters, and whether it can be done well; not every chart cell is equal." Visitor counts were too thin
to use (launched 2026-11-21): redo the weighting with real visits in February.
- December, before sessions open: (1) session readiness and accuracy: schedules on, opening day done, the daily accuracy
  check built 2026-12-02; left: leaders, governors and 2027 calendars on their days (Waiting on a date). (2) Twin bills:
  in progress. (3) Constitutional amendments: done. (4) November's certified ballot results: Dec 8 and 15.
- During sessions (January-May): (5) floor calendars: built, January checks left; (6) committee votes: in progress;
  (7) "What it does": Arkansas and Oklahoma done, Mississippi measured and left out.
- "Not deferred to summer (the owner, 2026-12-02: do these now, ranked by value)": (8) veto reasons: done in 25 states,
  the rest waiting on others or the owner; (9) older years' summaries and bills that became law inside larger ones:
  California wired, the LegiScan one-off and the runs above.

### Long-term (the owner's to-dos, kept as she gave them)

- **Twin bills:** every bicameral state now paired or measured and left apart; Arkansas paired 2026-12-02 (a4cb52f: 33 pairs
  2023-26, 20 of 20 checked). Check the counts in a week.

- **Committee votes, second pass (2026-12-02 late; notes/committee-votes-survey.md "Second pass"):** built Congress's
  House side (names from House reports printed as text: 52 of 748 votes in the 118th, 47 of 797 in the 119th) and
  Minnesota's House (minutes). Not possible now: Georgia (no tallies published), Minnesota's Senate (tallies only).
  Left: Connecticut (test from a GitHub run: scratchpad probe ct_probe_cv.py; the tally sheets' only index is the
  barred bill status page), Arizona 2023 (apps.azleg.gov has them: about 4,000 requests at 10 s). DC: built 2026-12-02
  (below).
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
  notes/budget-and-bills.md): (1) Virginia done 2026-12-01; (2) "waiting on money" lines (Can be done now, item 3);
  (3) predicting which bills will go to a money committee from each state's own fiscal flags or fiscal notes, as
  California's fiscal_committee (measure each before using; New York's memo fiscal notes weren't good enough); (4) each
  state's budget calendar where its budget carries policy (WI, OH by early February; then NC, MA, CT, IL, PA, NH, MD and
  others: governor's proposal, each house's version, conference, passage), with asks by season as New York's; (5) "in
  the budget" matching for those states and California's trailer bills and Congress's appropriations, only after New
  York's matcher reaches its precision bar; (6) late budgets: each state's due date and how late it usually runs, so
  asks follow the real passage day. Prediction, "in the budget" matching and late budgets on hold.
- **Following issues, what's left** (built 2026-12-01 after the owner approved the mock: "Follow this issue in [place]",
  Your bills' Issues tab, an RSS feed per issue and per issue and state; docs/features.md's National issues). "2026-12-01,
  the owner: issues only, not free-text searches", so no "Follow this search". Later: phone notifications from the same
  follows (the app/alerts plan); followed shared lists could move into the same tab.
- **Bill links with the sharer's side** (2026-11-29; "· with “I oppose”" beside "Copy link to share"): left, the
  Function's fallback page (billPage) passing the side on by a small script. Watch the "bill-link-copied/side" event
  count before doing more.
- **Older years, left on purpose:** Minnesota's 2020 special sessions (20 laws: their bill numbers repeat 2019's, so links
  would point to 2019); bills with no topic where only an any-subject committee saw them (Arizona's Government,
  Judiciary after 2016, Commerce, Health and Human Services; Vermont 2015-21, about 250 a session; Rules, Ways and Means,
  Appropriations, Finance ...: no precise rule found; states/LIGHT.md); Montana's full titles (one PDF a bill, about 5
  hours a session).

## Done recently (moved out of "Open now"; details in the notes each names)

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
