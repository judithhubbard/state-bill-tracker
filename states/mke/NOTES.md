# Milwaukee Common Council (/mke/): notes

Started 2026-12-25, modeled on Seattle (states/sea/). Not live: the owner sees screenshots first. "mke" goes in
build_site.sh's STATES, Milwaukee in lists_pages/home.js's CITIES and the lists Worker's STATES
(lists_worker/src/index.js) only with her yes (see "Going live" below). The download job (.github/states.json) and the
restore step (.github/actions/restore-data/action.yml) are already in, as Seattle's were before it went live.

## Sources (robots.txt and terms checked 2026-12-25)

- **The City Clerk's Legistar Web API** (webapi.legistar.com/v1/milwaukee/; milwaukee.legistar.com has no robots.txt
  either): no key; states/legistar.py, one request at a time at most one a second, User-Agent "statebilltracker.org".
  Matters of type 3 (Ordinance) and 8 (Charter Ordinance); each file's histories, sponsors and the roll call of every
  history row with a pass/fail flag and a meeting (eventitems/<history id>/votes); office records, persons, bodies, and
  the next weeks' events. The first whole copy: 637 files' details in 2,883 requests (about 1 h 40 min).
- **The Council's pages on city.milwaukee.gov** (robots.txt disallows only /Views/Display/Blocks and PrintPage; the web
  policies set no reuse limit): /CommonCouncil (each member's head shot, name and district) and /District1 to
  /District15 (the office phone beside the phone icon). Read once a day by contacts.py, 1.1 s apart.
- **District outlines:** the City's aldermanic district shapefile (alderman.zip, from data.milwaukee.gov's resource
  link, read once), in NAD27 Wisconsin South (inverse Lambert conformal conic, then NAD27 to WGS84 by a 3-parameter
  shift); the Census's 2020 blocks of Milwaukee County with their internal points (TIGERweb, Tracts_Blocks layer 2,
  attributes only, 7 requests). states/mke/districts.py makes data/mke/geo/districts.geojson (tools/district_maps.py's
  picture, states/mke/district_map_F.json) and the block table in profile.js (Find by address).
- **Not used:** milwaukeemaps.milwaukee.gov (robots.txt: Disallow / for every agent). data.milwaukee.gov's robots.txt
  disallows /api/ (Crawl-delay 10): one request was made to /api/3/action/package_search before the whole robots.txt
  was read (2026-12-25, a mistake; nothing from it is used); the dataset page /dataset/neighborhoods then answered 403,
  so data.milwaukee.gov isn't read at all, and there's no neighborhoods file (district_towns.json, optional, is left out).
  Members' emails on the district pages are hidden by Cloudflare's email protection: not decoded (Nevada's decoding was
  the owner's yes for Nevada only; ask before doing it here). The Wisconsin LTSB's ward and district services answer
  404 (gone).

## What it holds

- **Files:** every item before the Council gets a six-digit file number whose first two digits are the Council's
  April-to-April year (a file of January 2024 is "23xxxx"). Kept as "F260700" (house letter "F"), shown "File 260700"
  (spacedNums; billfacts.js's numText, bill_worker.js's cityNum). One 2020 ordinance has no file number (MatterId 60681,
  "Introduced"): left out.
- **Ordinances a term** (types 3 and 8, by MatterIntroDate): 2020–24 581 (566 ordinances, 15 charter ordinances), 2024–28
  so far 468 (456, 12).
- **The routine rule** (convert.py's ROUTINE; fetch.py lists them but doesn't read their details): ordinances whose whole
  title is "relating to traffic controls." or "relating to parking controls." (the batches of stop signs, parking limits
  and the like at named places) and the amendments "to further amend the YYYY rates of pay of offices and positions in
  the City Service" (and "... offices and positions ..."). 251 of 581 in 2020–24, 161 of 468 in 2024–28. Kept: the
  yearly base salary and positions ordinances, and every other ordinance. City Charter s. 4-23 itself lists "general
  salary, prevailing wage and positions ordinances", "specific locations of stopping ordinances and parking ordinances"
  and "ordinances designating specific locations of certain traffic regulations" among those that need no City Attorney
  review, the same groups.
- **Narrow:** rezonings, planned developments, detailed plans, street namings and the like are marked "place" (or
  "naming"): 50 of 2024–28's 344. 84 zoning files of 2020–24 name their district in the title; none has a lead sponsor
  from another district (convert.py's checks()).
- **What it does:** the full title, where the list shows a shorter one ("From the file's full title."). The texts
  (matters/{id}/texts) aren't read.

## Terms (sessions)

- **A session is a Council term: four years from the third Tuesday in April** (City Charter s. 2-03): 2020-04-21,
  2024-04-16, next 2028-04-18 (terms.py). Kept: 2020–24 and 2024–28 (states/window.py: 2020's term ends in 2024).
- **Files don't die at a term's end.** Files committees never act on are placed on file in batches, sometimes years
  later (2019's file 191677 in 2026). So a file still open is shown in the newest term and left out of its own (convert.py's
  load_session(), as Seattle's): 37 of 2020–24's. The term before the window (2016–20) has 31 files still open, all in
  committee with no step since 2020 at the latest; fetch.py reads them (data/mke/legistar/older/), and one comes into the
  newest term only once it has a step inside the window (none as of 2026-12-25).
- Members' seats: seats.py's DISTRICT (PersonId → district) and Legistar's Common Council office records; Chantia Lewis's
  2020 record is missing (DATES: 2020-04-21 to her removal, 2022-07-18, after her conviction; her last vote in Legistar
  is 2022-07-12). Vacancies' roll-call rows ("VACANCY") are dropped.

## Stages (from the sorted history, never the status field)

- Histories sorted by date, then MatterHistoryId. Action names: "ASSIGNED TO" (the text names the committee),
  "RECOMMENDED FOR PASSAGE" / "FOR ADOPTION", "RECOMMENDED FOR PLACING ON FILE", "REFERRED WITHOUT RECOMMENDATION AND
  ASSIGNED TO", "HELD TO CALL OF THE CHAIR", "SUBSTITUTED", "AMENDED", "PASSED", "RECONSIDERED", "PLACED ON FILE", "NOT
  ACTED ON", "SIGNED", "RETURNED NOT SIGNED", "VETOED", "VETO OVERRIDDEN", "PUBLISHED", the City Plan Commission's and
  the City Attorney's rows ("NOT APPROVED", "DISAPPROVED", "NOT RETURNED BY CITY ATTORNEY"), and paperwork ("DRAFT
  SUBMITTED", "HEARING NOTICES SENT", "Sponsor added").
- 0 in committee; 1 recommended (or sent on without a recommendation) after its last assignment, with no committee hold
  after it; 4 passed (there's no "sent to the Mayor" row, so passage is the Mayor's step); 5 law: signed, returned not
  signed, overridden, or passed and then published; 6 vetoed. "Placed on file" and a failed passage vote ("Failed in the
  full Council") close a file. A passage the Council reconsidered isn't one (File 200720, 2020-11-06).
- **Votes:** "Aye", "No", "Excused", "Abstain". The text's "This motion PREVAILED" / "FAILED" decides, not the flag
  (File 211024's override vote, 8-7 and short of 10, is flagged "Pass": docs/data-traps.md). An override counts only with
  two-thirds of the members in office on the roll call. A committee's recommendation to place a file on file is shown as
  that ("Recommended to be placed on file by the ... Committee · 5–0"), not as an approval. A stray copy of a Council row
  with no body (File 211137) is skipped. City Plan Commission votes (not Council members) aren't recorded as votes.
- Sponsors: MatterSponsorNameId (the PersonId); "THE CHAIR" has no person.

## Totals checked against the City's own count (2026-12-25)

The Clerk numbers no ordinances in sequence (no ordinance number to count by), so the City's own count is Legistar's
status of each file (MatterStatusName), which this site doesn't read. Stages here against it, file by file (routine
ordinances out):

| Term | Files on the site | Law | Vetoed | Placed on file | Voted down | Open |
|---|---|---|---|---|---|---|
| 2020–24 | 292 (37 open moved to 2024–28) | 258 (Legistar "Passed": 258) | 3 (Legistar "Dead": 3; Files 201297, 211024, 211137) | 31 (Legistar "Placed On File": 31) | 0 | 0 |
| 2024–28 | 344 (37 carried in) | 191 ("Passed": 191) | 0 | 18 ("Placed On File": 18) | 1 ("Dead": File 250195, failed 2025-07-15) | 134 ("In Committee": 97 + 37 carried in) |

Every file agrees with its status. Of the 134 open, one is recommended by its committee and waiting for the Council
(File 241536, recommended and then "DISAPPROVED" by the City Attorney); 133 are in committee.

## The Mayor and the Council (checked 2026-12-25)

- City Charter s. 4-23 (CH4.pdf on city.milwaukee.gov): every act passed is certified by the City Clerk and presented to
  the Mayor within 5 days; the Mayor returns a vetoed one within 7 days, Saturdays, Sundays and holidays excluded; one
  not returned in time takes effect as if signed; two-thirds of the members (10 of 15; three-fourths where that was
  needed to pass it) override. govDeadline: the Council's vote + 5 days + 7 weekdays (holidays not counted out: a day or
  two early around one; test/deadlines.js).
- Mayors: Tom Barrett (2004-04-20), Cavalier Johnson (acting from 2021-12-22, elected 2022; Mayor's office
  414-286-2200, city.milwaukee.gov/mayor). Council President: José G. Pérez (LEADERS). City Clerk: Jim Owczarski
  (414-286-2221, also the number some district pages give).
- Committees (Legistar office records, 2024–28): Finance and Personnel (chair Dimitrijevic), Judiciary and Legislation
  (Jackson), Licenses (Zamarripa), Public Safety and Health (Spiker), Public Works (Coggs), Steering and Rules (Pérez),
  Zoning, Neighborhoods and Development (Bauman), Community and Economic Development (Stamper).
- Testimony: committee agendas say how to take part in person or remotely; no general sign-up page was found, so the
  page links the Clerk's calendar (milwaukee.legistar.com/Calendar.aspx).
- The full Council meets on Tuesdays about every three weeks: 85 of the 105 days it passed ordinances since 2020 were
  Tuesdays, the rest mostly the November budget meetings.

## Find your Alderperson

- profile.js's lookUp(): the Census geocoder (JSONP; "Milwaukee, WI" added when the address names neither Milwaukee nor
  a 53xxx ZIP) names the 2020 block, and STATE.blocks (213 tracts, 65 split by block; 8.6 KB) gives its district. Exact,
  since Wisconsin's wards and so the districts are drawn from whole 2020 blocks. Checked 2026-12-25: 200 E Wells St (City
  Hall) 4; 2500 S Kinnickinnic Ave 14; 4800 W Fond du Lac Ave 7; 7500 W Good Hope Rd 9; 3000 N Downer Ave 3; 8500 W
  Capitol Dr 5; 1000 N Water St, Wauwatosa: none. The 2020 population this gives each district (36,639 to 40,247; 577,257
  in all against the city's census count of 577,222) says the outlines were read right.
- findReps: the City's "My Milwaukee Home" (itmdapps.milwaukee.gov/MyMilwaukeeHome), for people who'd rather look there.

## Open

- Emails: 8 of 15 members (Legistar's PersonEmail and office records). Missing: Pratt, Westmoreland, Taylor, Jackson,
  Moore, Burgelis, Brower; their pages' addresses are behind Cloudflare's email protection (ask the owner, as Nevada's).
  Their pages and City Hall phones are there.
- No neighborhoods for districts (data.milwaukee.gov refused).
- The Mayor's photo: tools/governor_photos.py's MAYORS has no Milwaukee entry (Wikidata's "Mayor of Milwaukee" item,
  under the owner's Wikidata rules).
- Not on the issue pages (issues.py covers states and Congress).

## Going live (only with the owner's yes)

1. build_site.sh: add "mke" to STATES (after "sea").
2. lists_pages/home.js CITIES: `{ code: "mke", st: "wi", name: "Milwaukee", place: "Milwaukee city", town: "Milwaukee city" }`
   (check the town name against Wisconsin's town list).
3. lists_worker/src/index.js STATES: add "mke" (test/place_names.py checks it once Milwaukee is live).
4. Cloudflare (the owner): add "/mke/" to both "Stored bill pages" rules (docs/hosting.md: the first rule's `and not
   starts_with(http.request.uri.path, "/mke/")`, and "Stored bill pages (cities)"'s `starts_with(path, "/mke/bill/")`).
5. tools/uptime.py PARTS: `("Milwaukee bill page as people get it", SITE + "mke/bill/F260700", "Milwaukee Common Council", BROWSER)`.
6. tools/governor_photos.py MAYORS: the Mayor of Milwaukee's Wikidata item.
7. GitHub's download job (already in .github/states.json) needs one or two runs for the first whole copy
   (data/mke/incomplete until then); then `gh workflow run publish.yml -f checks=true` and read "Check the published site".
