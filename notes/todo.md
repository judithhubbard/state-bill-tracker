# To do (started 2026-11-14)

One list of open work. Dated chores for January 2027 are in the january-2027-checks memory; the launch steps are
in CLAUDE.md's launch checklist.

## Open now (updated 2026-11-26; newest first; move items to "done" in the commit that does them)
- **Older history (2015-2022): file names from the owner** (2026-11-28; states/LIGHT.md). Open States session files for:
  Colorado 2017A-2022A (6), Florida 2018-2022 regular (5), Pennsylvania 2017-18, 2019-20, 2021-22 (3), Iowa 2021-22 (1);
  optional West Virginia 2018-2022 (5, its site down). Then run light-history.yml for co, fl, pa, ia. Maine 2019 and
  2021: after the LegiScan suspension (lifted 2026-11-29 04:05 UTC; legiscan.py pauses getDataset until 12:00 UTC):
  gh workflow run light-history.yml -f state=me -f sessions="2019 2021". Reruns started 2026-11-28 for WI, KY, NM.
  No source for 2015-16 in CO KS MA MI MN NE SC PA MD UT AZ, 2015-17 FL TX AR WV, 2015 HI (LegiScan has them; a new reader).
- **Ready for January 2027 sessions** (owner: to-do, 2026-11-28; do in December). (1) Download more often while
  legislatures meet (launch checklist item 1: hourly on weekdays), within Cloudflare Pages' 500 deploys a month (publish
  only on change, or pay); (2) the January checks (january-2027-checks memory): new governors and leaders (LEADERS /
  LEADERS_NEXT, GOVERNORS), each state's 2027 session dates and calendars (data/session_calendar.json and profiles),
  LegiScan's monthly query budget with every session live, Missouri's batch rewrites; (3) New York's Senate leader;
  (4) watch the first week's downloads and the freshness checks closely.
  (5) West Virginia: www.wvlegislature.gov has closed every connection (TLS handshake dropped; browsers too, from
  outside the state) since about 2026-11-23. If still down in mid-December, the owner emails the Legislature's Office of
  Reference and Information (report it; ask whether out-of-state access is blocked on purpose). Don't work around it.
- **Ways to pay for the site, possibly including ads** (owner: to-do, 2026-11-28). Weigh against the site being
  nonpartisan (site-nonpartisan memory: neutral donation service, not ActBlue) and its plain, uncluttered design: ads
  (which networks allow choosing categories, e.g. no political ads; privacy and page-speed costs; Cloudflare/GoatCounter
  setup), sponsorships from neutral foundations, paid features for groups (shared lists with notes, feeds, alerts:
  the accounts discussion), an API or data licensing, grants (civic-tech funders), the existing Stripe contributions
  (site_meta.SUPPORT). Estimate traffic first (GoatCounter) to see what ads could bring.
- **Virginia HB 329 of 2026 (a paired law) has no signing date** ("Signed into law · Chapter 1111 ·"): its own record
  lacks keyDates[5]; find why (both copies' histories) and add a data_check for laws without a signing date in VA.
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
- **A strategy for search engines (SEO)** (owner: to-do, 2026-11-27). Start from Search Console (indexed pages, queries,
  the "not indexed" reasons) and GoatCounter's referrers. Questions: which pages should rank (each bill's own page
  /<st>/bill/<num> is now a real address with a title and description, but bills open in the list by "#"; legislator
  and governor pages; issue pages; state pages), what people search ("<state> bill <number>", "<issue> bill <state>",
  "my state senator"), sitemaps per state and for bill pages (tens of thousands of URLs: Cloudflare Pages' file limit
  doesn't apply to the Function's pages), titles and descriptions per page, structured data (Legislation schema),
  canonical addresses (www, .com, the old Albany pages), speed (Core Web Vitals in Cloudflare), and links from
  advocacy groups and press. Measure before and after.
- **Issue pages back to 2015** (owner: to-do, 2026-11-26). The light history (data/<st>/light_<year>.json.gz, 2015+)
  feeds only Statistics. Needs: issue rows for light sessions (issues.py rules work on their titles and summaries: the
  popular-vote issue finds CT 2018, DE 2019, OR 2019), links to the legislature's own page (no bill pages for those
  years), year buttons and the 90% coverage rule back to 2015, a quiet note that older years are titles and summaries
  only. States with no light history: CO, FL, ME, PA, WV; NM 2019-20 failed. Medium job, every issue.
- **Watching a search or an issue** (owner: on hold, 2026-11-26; wants more thought on how it fits the watchlist).
  Draft design: a watched search/issue is a feed of candidates, not a second watchlist. "Follow this issue" on issue
  pages, "Follow this search" on the front page's results; a "Following" tab on Your bills with "N new bills" per
  followed item; opening one lists only bills new since last looked, each with the star (adds it to the watchlist, which
  then tracks every step) and "Not for me" (hides it for that search). Kept in the browser like the watchlist; later the
  same follows drive phone notifications (the app/alerts plan). Open questions: free text vs issues (lead with issues:
  checked rules); scope (the state picked when followed); is "Not for me" worth it; an option "also tell me when one
  becomes law". Mock before building.
- **Bills passed inside bigger bills by text** (states/part_of.py does record wording only): find a dead bill's text in a
  same-session law's text. Needs full texts of omnibus laws; Minnesota's statute pages list each section's session-law
  chapter (cheap there).
- **Twin bills in other states** (Virginia done 2026-11-26): TX companion field, MD "cross-filed with", FL "Substituted
  for" / "companion bill(s) passed", AL "companion"; states with no field could use Virginia's text rule.
- **Voter results for constitutional amendments** (14 entered 2026-11-28 from Ballotpedia, named as the source: NY, VA, CA,
  SD; states/<st>/ballot_results.json). Still to enter once certified (December): VA HJ1, HJ2, SJ2, SJ3 of 2026; NE LR19C;
  SD HJR5001, HJR5003, SJR503, SJR505; CA SCA1; CO SB135. Not decided by voters: VA HJ4 (voided by the court), CA SCA2 of
  2021 (withdrawn), CA ACA13 of 2023 (removed? confirm). Fix: the predicted election year (NY A1283 of 2023 says November
  2023, voted November 2024) and SD HJR5002 of 2025 (a request to Congress for a convention, shown as going to the
  voters). Delaware's explainer says "the Legislature"; CT and HI's alternative routes drawn as one passage.
- **Bills about one place, outside New York** (2026-11-28, found while scanning for landmarks). Only New York ties bills
  to counties (states/ny/convert.py's place_counties()); every other converter writes "places": [], so "Hide bills about
  other places" hides only titles narrow_kind() flags (namings, one person or group, GA/NC local bills), and never a
  city's charter bill or a road designation. Size: CA 2025 88 titles naming a place, TX 207, PA 48, MI 22, NJ 52, VA 29.
  Per state: match titles against its towns and counties (data/<st>/district_towns.json), fill "places", set COUNTIES.
  Also check tracker.html's farAway(): a GA/NC local bill with no places is hidden even when it's about the visitor's
  own county. Medium job per state.
- **Arizona 2023-24 chapter numbers**: Open States' records have none (data_check's CHAPTER_GAPS marks it a known gap).
  apps.azleg.gov (permission covers bill status) has them: read 2023-24's laws' chapters from it.
- **Coverage audit gaps** (scratchpad report 2026-11-26, summarized): chapters not read in TX, UT, SD, KS, MO; Trends hidden in 21 states (re-pick after light history);
  older sessions' roll calls without names (MT, KS 2023; NY 2019-21; VA 2023-24; OH, TN, NV); contacts gaps (DE emails,
  AR/MS/ND/HI phones); NJ past vetoes' dates; "passed by voice vote" wording where no roll call exists (MA, ME, NH, VT,
  WI, Congress).
- **Arizona "What it does"** from bill text: skipped (www.azleg.gov's 120-second delay: about 57 hours for 1,700 texts).
  Michigan's leads often only name the laws amended (about 45%).
- **Michigan, Minnesota "Amends ..." leads**, an Alaska lead that is only a retroactivity clause (HB 62): boilerplate rules.

## "What it does" (summaries)
- **New York:** done 2026-11-14 for Senate bills and Assembly bills with a Senate twin (the purpose and summary of
  provisions from the Senate sponsor's memo, data/texts_<session>.json, written by fetch_bills.py). Assembly bills:
  states/ny/memos.py (download.yml, started 2026-11-14; about 11,000 pages, three runs for the first copy).
- **Added 2026-11-14, filling in over the next runs:** New Hampshire, North Dakota (bills passed only), Nebraska, Idaho,
  North Carolina (bills a committee heard), Michigan (bills an agency analyzed).
- **Arizona:** House bill summaries and Senate fact sheets on azleg.gov/legtext (allowed, 120-second delay; file names from
  Open States' "documents"): about a week of runs. Waiting for the owner's go-ahead.
- **Michigan joint resolutions** (HJRA, SJRB ...) get no summary: the page and build_data.py key texts by `baseNum()`,
  which strips a final capital letter. Fix the key for letter-numbered resolutions.
- South Dakota has no summaries; Rhode Island shows the General Assembly's one-line description (the Legislative Council's
  explanation would cost LegiScan queries: left out).
- **Missouri** House bills' summaries, **Kansas** 2023-24 supplemental notes, **Louisiana** digests: their downloads
  read these as extras, a little each run (checked 2026-11-14); they fill in over days. Check coverage in a week.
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
