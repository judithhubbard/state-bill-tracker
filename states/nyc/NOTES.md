# New York City Council

The first city on the site (code "nyc", three letters; built 2026-12-20 to 2026-12-21, not yet on the site until
build_site.sh lists it). Modeled on DC: one house of 51 Council Members, the Mayor in the governor's place. The full
survey of the source, with examples, is notes/nyc-council-survey.md; this file is the short version and what was decided.

## Source

- **The Council's Legistar Web API** (webapi.legistar.com/v1/nyc/), with a free key issued to the owner on 2026-12-17
  (~/.nyc_council_api_key; GitHub secret NYC_COUNCIL_KEY). Requests send the User-Agent "GovMeetingsLegistarAPI", the name
  Granicus requires (the Council's email of 2026-12-18; notes/data-requests.md), one a second. `GET votes` is refused
  (Akamai 403): member votes come per vote row, `eventitems/<history id>/votes`.
- states/legistar.py reads any Legistar city (written once for later cities: notes/todo.md lists which answer);
  states/nyc/fetch.py downloads; states/nyc/convert.py builds the records; states/nyc/contacts.py the members.
- **Members:** Legistar's office records (seats, posts, committees, emails) and persons (phones, offices); party,
  borough, neighborhoods and head shots from https://council.nyc.gov/districts/ (robots.txt allows it, crawl delay 10;
  read once a day, kept in data/nyc/members/). Past terms' parties from archived copies of that page
  (states/nyc/archive/districts_2022.html, districts_2024.html). Members who left in 2023 (Kagan, Richardson Jordan,
  Velázquez) have no district in their records: their seats come from the term's contact file (commit 6e33efb6).
- **Photos:** the Council's own head shots (its GitHub repository NewYorkCityCouncil/districts, 2-4 MB each), shrunk by
  photos.py (`nyc_council`, a local roster: Open States doesn't cover the city, `NO_SOURCE`).
- **What it does:** the Council's own summary on the bill (`MatterEXText5`, "This bill would ..."), labeled "From the
  Council's summary of the bill." 1,219 of 2026's 1,251 bills have one (2022: 1,275 of 1,281; 2024: 1,511 of 1,526).
  The record's `summary` is the title (data_check's LOOK line about summaries repeating the title is expected).
- **Upcoming meetings:** Legistar events for the next 60 days with their agenda items, each run.

## Sessions

- A session is a Council term: bills are numbered afresh at its start and die on December 31 of its last year ("Filed
  (End of Session)"). Terms run 2, 2, then 4 years around each redistricting: 2022-23, 2024-25, 2026-29 (Legistar's own
  numbering, checked 2026-12-20: Int 0001 began 2022, 2024 and 2026; Int 1500-2025 continued 2024's count). After 2029
  four-year terms are assumed until the next redistricting: **check in 2030** (profile.py `STARTS`).
- Each session's own length is used in the build and the page (build_data.py `span()`, tracker.html `lastYear()`).
- Kept: 2022, 2024, 2026 (states/window.py).
- Numbers: "Int 1252-2026" kept as "INT1252", shown "Int 1252". Amended versions are a letter in `MatterVersion`, never
  in the number.

## Stages (from the sorted history, never the status field)

- Histories come out of order: sorted by their time. Rows are entered late (a veto written a month after its date) and
  change without the bill's own date changing: fetch.py re-reads a bill's details daily while its newest row is under
  30 days old, and every 14 days for the rest of the current session.
- 1 committee approval ("Approved by Committee", "P-C Item Approved by Comm"); 3 passed ("Approved by Council"); 4 with
  the Mayor ("Sent to Mayor by Council"); 5 law: signed ("Signed Into Law by Mayor"), without signature ("City Charter
  Rule Adopted" / "Returned Unsigned by Mayor", in either order; the common route: about 85% of laws), or over a veto
  ("Overridden by Council"); 6 vetoed. A passage counts as reaching the floor.
- The Mayor has 30 days from "Sent to Mayor" (Charter s 37); an override needs two-thirds of all members (34 of 51)
  within 30 days of the veto, after the committee approves it again.
- Traps (also in the survey, section 9): a bill typed "Resolution" with an Int number (Int 0508-2026: left out); a
  lowercase "int"; preconsidered bills with a referral row after their Council vote; vetoes of one term overridden in the
  next (the 2026 Council overrode 17 of Mayor Adams's 2025-12-31 vetoes); Int 908 of 2024 became law without a local
  law number (treated as a law, commit 9150fa65). Numbers with no name, title, summary or sponsor (Int 612 and Int 634 of 2026) are placeholders: left out
  (convert.py, 2026-12-21; data_check's "bills with no title" LOOK line would show any that come back).

## Totals checked against the Council's statuses (2026-12-21)

| Session | Bills | Laws | Vetoed | Withdrawn | Died at the end |
|---|---|---|---|---|---|
| 2022-23 | 1,281 | 288 (Enacted 211 + 77) | 0 | 8 (status: 7) | 985 |
| 2024-25 | 1,526 | 358 (271 + 87) | 3 | 10 | 1,155 |
| 2026-29 | 1,251 | 111 | 1 | 16 | (running: 30 passed, 19 of them with the Mayor) |

## Settings worth knowing

- profile.py: `LOWER` "I" (seats "I:1" to "I:51"), `LEADERS` the Speaker (Julie Menin from 2026), `GOVERNORS` the
  Mayors (de Blasio, Adams, Mamdani from 2026-01-01), topics from committee names (`_COMMITTEE_TOPICS`), narrow bills
  ("naming" for street co-namings, "place").
- The Public Advocate sponsors bills but has no vote; "(by request of the Mayor)" is a sponsor row, read as the
  Mayor's program.
- How and Weigh in text checked against the Charter and the Council's rules by an independent agent (2026-12-20;
  notes/todo.md "Text fact-check").
- The front page lists it under Cities, and its map shows it as a dot in New York's corner (home.html `CITY_IN`).

## Open

- 7 of 51 members have no email or contact form on record (Legistar's email is blank for them, 2026-12-21).
- Not on the issue pages yet (issues.py covers states and Congress).
- The first copy on GitHub takes several download runs (about 14,000 requests): started 2026-12-21.
- **Find by address (2026-12-21, the owner):** the Census geocoder has no Council districts, so profile.js's `lookUp()`
  asks NYC Planning's GeoSearch (geosearch.planninglabs.nyc/v2/search, no key, CORS) for the point, then NYC Open Data's
  Council districts with water areas (mkqi-d8x3, `intersects(the_geom, POINT)`, column `coun_dist`). GeoSearch knows only
  the city and always answers its best match ("250 Broadway" alone was Brooklyn's; "10 Main Street, Albany" Brooklyn's
  Main Street), so the address must name a ZIP code, borough or neighborhood that agrees with the match. Checked: 250
  Broadway 10007 is District 1, 1 Prospect Park West Brooklyn 39, 31-10 Thomson Ave 11101 26.
