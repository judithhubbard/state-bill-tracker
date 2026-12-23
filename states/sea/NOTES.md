# Seattle City Council (/sea/): notes

Started 2026-12-23 (the owner approved building Seattle that day). Not live: like New York City and Chicago, screenshots
to the owner first; "sea" goes in build_site.sh's STATES, and Seattle in lists_pages/home.js's CITIES and the lists
Worker's STATES (lists_worker/src/index.js), only with the owner's yes (see "Going live" below).

## Source

- **The Council's Legistar Web API** (webapi.legistar.com/v1/seattle/): no key, no robots.txt; states/legistar.py, one
  request at a time at most one a second, User-Agent "statebilltracker.org". Survey: the Legistar depth survey of
  2026-12-23 (Seattle was its first recommendation: the fullest record per bill of the 20 cities checked).
- **Members' page**, https://www.seattle.gov/council/members (robots.txt allows everything but /searchresults/): each
  member's seat line ("District 1 (West Seattle, ...)", "Position 8 (Citywide ...)"), City Hall phone, email, page and
  300-pixel head shot. Read once a day by contacts.py.
- **Districts:** the City's GIS services on ArcGIS Online (services.arcgis.com/ZOyb2t4B0UYuYNYH; no robots.txt; CORS
  open): "Seattle City Council District 2024" (the 2022 lines, first used in 2023) for the neighborhoods (districts.py,
  once), and the same districts with water areas (Seattle_City_Council_Districts_including_Water, layer 1) for "Find by
  address".
- **Not used:** the bills' attachments (the "Summary and Fiscal Note" .docx, which has a plain summary) are on
  legistar2.granicus.com, whose robots.txt disallows everything (2026-12-23): left alone. "What it does" is the
  bill's full title ("From the bill's full title."), where the list shows a shorter one: the "Relating to" clause and
  the clauses after it up to the first that lists sections amended or acts ratified (convert.py's title_of()).

## What it holds

- **Types** (MatterTypeName): Council Bill (CB) 53, Ordinance (Ord) 62, Resolution (Res), Appointment (Appt), Clerk File
  (CF), Council Budget Action (CBA), Statement of Legislative Intent (SLI), Introduction & Referral Calendar, Minutes,
  Information Item. **A council bill is "Council Bill (CB)" while pending and "Ordinance (Ord)" once passed**: same
  MatterId, same number ("CB 121276"), the ordinance number in MatterEnactmentNumber ("Ord 127537"). Both types are read;
  the others are left out ("bills only"; the budget's CBAs and SLIs are amendments and statements, not bills).
- **The weekly claims bills** ("Appropriating money to pay certain claims for the week of ...", one a week, about 50 a
  year: a quarter of all council bills) are left out as routine (convert.py's ROUTINE, as Chicago's routine flag), and
  fetch.py doesn't read their details.
- Bills a year (introduced; claims bills included): 2022 246, 2023 232, 2024 193, 2025 216, 2026 195. Nearly all pass:
  2022 240 of 246, 2024 185 of 193.
- **Names**: MatterName is the number again; the title (MatterTitle, "AN ORDINANCE relating to ...; amending ...") is
  the only description. Shown without "An ordinance": "Relating to land use and zoning; amending ...".
- **Sponsors** per version (MatterSponsorMatterVersion): the newest version's are used. The sponsor of the Mayor's bills
  is the committee chair who agreed to carry it.
- **Members** (officerecords): dates, title (Council President), email; **no district or position** (only 2020-23's
  records say "Council Position No. 4"). The seats are in seats.py, checked against the members page (contacts.py warns
  when the page names someone else for a seat) and the Council's records of appointments and elections. One record says
  "Mayor" as Nilu Jenks's title on the City Council (2026-11-24): ignored. Committee records of 2024-25's committees
  run on past their end: only bodies Legistar marks active are listed. persons have no phones; the members' page does.

## Sessions

- **A session is a two-year Council period from January of an even year** (2022-23, 2024-25, 2026-27): members elected
  in odd-year Novembers take office then (districts 2023, 2027; Positions 8 and 9 2025, 2029), the members elect a
  Council President for two years, and committees are set up anew (bills re-referred, as on 2024-01-02). Legistar numbers
  bills continuously (CB 120xxx since 2021), so the number says nothing about the period; a bill belongs to the period
  of its introduction date (MatterIntroDate).
- **Bills don't die at a period's end.** The Clerk "retires" stale bills now and then (2023-12-12, 2025-04-22,
  2026-06-09; 5 to 10 a year), and bills introduced late in a period pass in the next. So a bill still open (not law,
  vetoed, failed or retired) is shown in the newest period and left out of its own (convert.py's load_session()); it
  moves again when a new period begins (its watchlist key changes with it: 4 bills of 2025 as of 2026-12-23).
- Kept: 2022, 2024, 2026 (states/window.py: 2022-23 counts through 2023).
- Numbers: "CB 121276" kept as "CB121276" (house letter "C"), shown "CB 121276" (spacedNums; bill_worker.js's cityNum).

## Stages (from the sorted history, never the status field)

- Histories come out of order: sorted by date, then MatterHistoryId. The action names (lower case unless shown):
  "Mayor's leg transmitted to Council", "sent for review" (routing, not shown; its text names the committee when the
  referral's doesn't), "referred" / "re-referred" (the text names the committee: "referred to the Public Safety
  Committee."; "to the City Council" = straight to the full Council), "discussed", "postponed" (sometimes a vote: not a
  recommendation), "held", "not heard in Committee ", "pass" / "pass as amended" (committee, roll call), "do not pass"
  (committee recommends against; the full Council still votes), "passed" / "passed as amended" / "not passed" (full
  Council, roll call), "submitted for Mayor's signature", "Signed", "returned unsigned", "vetoed", "returned" and
  "attested by City Clerk" (paperwork), "sustained" (the override vote that fell short), "Retired".
- 0 in committee; 1 a committee's "pass" after the last referral (a re-referral resets it); 3 passed; 4 sent to the
  Mayor; 5 law (an ordinance number: signed, returned unsigned, or over a veto); 6 vetoed.
- Votes: "In Favor", "Opposed", "Abstain", "Absent", "Excused", from eventitems/<history id>/votes for every row with a
  pass/fail flag and a meeting. Names tied to seats by seats.py on the vote's day.
- **CB 121283** (RV permits, 2026): passed 2026-10-20, vetoed by Mayor Wilson 2026-11-02; the override vote on
  2026-11-12 was 5-4, short of 6: "sustained" with passed flag "Pass" (the motion's flag, not the bill's). Stage 6.

## Totals checked against the city's own count (2026-12-23)

The Clerk numbers ordinances in sequence, so each year's first and last ordinance number is the city's own count of
laws. Laws in Legistar by passed date (claims bills included) against the numbers issued that year:

| Year | Laws in Legistar | Ordinance numbers | Range |
|---|---|---|---|
| 2022 | 220 | 221 | 126521-126741 |
| 2024 | 183 | 184 | 126985-127168 |
| 2025 | 211 | 211 | 127169-127379 |
| 2026 | 201 | 202 | 127380-127581 |

Ordinance numbers with no Legistar record: 127039 (2024) and 127531 (2026) (the API answers nothing for them). Two
laws have no passed date (CB 120314, Ord 126570; CB 120651, Ord 126895), and CB 120170's passed date (2023-11-27) is two
years after its ordinance number (126438, a 2021 number): stages here come from the history, not these dates.

Stages on the site (2026-12-23, after the whole first download; claims bills left out; bills open at a period's end
counted in the newest period):

| Period | Bills | In committee | Passed a committee | Law | Vetoed | Closed without becoming law |
|---|---|---|---|---|---|---|
| 2022-23 | 390 | 15 | 0 | 374 | 1 (CB 120325, override failed 5-3) | 12 retired, 3 voted down |
| 2024-25 | 300 | 7 | 1 | 292 | 0 | 5 retired, 3 voted down |
| 2026-27 | 150 (4 carried in) | 8 | 3 | 138 | 1 (CB 121283, override failed 5-4) | 1 voted down |

Laws by period (374 + 292 + 138 = 804, claims bills out) don't match the table above directly because ~50 claims
ordinances a year are left out; with them, Legistar's laws by year match the Clerk's numbers to within the two missing
records.

## The Mayor and the Council (checked 2026-12-23)

- Mayors: Jenny Durkan (2017-11-28), Bruce Harrell (2022-01-01), Katie Wilson (2026-01-01; seattle.gov/mayor).
- The City Clerk's "How a Bill Becomes a Law" (seattle.gov/cityclerk, and its brochure): majority to pass; the Mayor
  signs, lets it become law unsigned, or vetoes, and "regardless of the action the Mayor takes, the Bill is submitted to
  the City Clerk within 10 calendar days"; at least 6 Councilmembers override; ordinances take effect 30 days after
  they're returned to the Clerk unless they say otherwise (an emergency clause: at once). Public comment at committee
  and full Council meetings, in person or by phone (sign-up opens an hour before; 2 minutes), or by email to
  council@seattle.gov (seattle.gov/council/meetings/public-comment).
- Council President: Joy Hollingsworth (Legistar's office record, seattle.gov/council/members). LEADERS in profile.py.

## Find your Councilmember

- profile.js's lookUp(): the Census geocoder (JSONP, as lists_pages/home.js; "Seattle, WA" added when the address names
  neither Seattle nor a 98xxx ZIP) for the point, then the City's district map with water areas. A point outside
  Seattle has no district (null). Checked 2026-12-23: 600 4th Ave (City Hall) District 7; 5601 California Ave SW 1;
  1301 E Yesler Way 3; 5400 Ballard Ave NW 6; 17500 Midvale Ave N, Shoreline: none.
- The two citywide members are everyone's: STATE.atLarge [8, 9] (tracker.html takes a list since 2026-12-23; the
  District's one number still works), and the district picker lists Districts 1-7 only.
- Neighborhoods: the city's 53 Community Reporting Areas, each split among districts by a grid of points (districts.py;
  3% or more).

## Open

- No "What it does": the Summary and Fiscal Note is behind legistar2.granicus.com's robots.txt. The Legistar API's
  /matters/{id}/texts has the full text (not a summary); not read.
- The Mayor's photo: tools/governor_photos.py's MAYORS has no Seattle entry yet (Wikidata's "Mayor of Seattle" item
  needs looking up there, under the owner's Wikidata rules).
- Not on the issue pages (issues.py covers states and Congress).

## Going live (the owner said yes 2026-12-23; done that day)

1. build_site.sh: add "sea" to STATES (after "chi").
2. lists_pages/home.js CITIES: `{ code: "sea", st: "wa", name: "Seattle", place: "Seattle city", town: "Seattle city" }`
   (Washington's town list names it "Seattle city"; Chicago's entry says town "Chicago", which doesn't match Illinois's
   "Chicago city": worth checking).
3. lists_worker/src/index.js STATES: add "sea" (test/place_names.py checks it once Seattle is live).
4. GitHub's download job (.github/states.json, already in) needs a few runs to read every bill (data/sea/incomplete
   until then).
