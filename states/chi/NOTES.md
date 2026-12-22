# Chicago City Council (/chi/): notes

Started 2026-12-21 (the owner: "Let's do Chicago"). Not live: like New York City, screenshots to the owner first, and
"chi" goes in build_site.sh's STATES only with the owner's yes.

## Source

- **The City Clerk's eLMS public API**, https://api.chicityclerkelms.chicago.gov (Swagger at /swagger.json, "CITY OF
  CHICAGO LEGISLATION API", version BETA; contact ClerkELMSSupport@cityofchicago.org). Linked as "Public API" from the
  footer of chicityclerkelms.chicago.gov. No key, no robots.txt (404 on both hosts, 2026-12-21). Terms
  (chicityclerkelms.chicago.gov/TermsAndConditions): nothing on APIs or reuse; no use that could "overburden" the site
  and nothing obtained "through any means not intentionally made available": the published API is, read one request a
  second as statebilltracker.org.
- Paths: /matter (filter, top up to 500+, skip, sort; OData-like filter: `fileYear eq 2026 and type eq 'Ordinance' and
  routine eq 'NO'`; date comparisons are refused, 400), /matter/{matterId} (the whole record: actions with votes,
  sponsors, attachments, timeline, relations), /person, /body, /meeting, /meeting-agenda, and votes by meeting.
  The list answers omit actions, sponsors and timeline (null): one /matter/{id} request a bill.

## What it holds (2025's 826 non-routine ordinances read in full, 2026-12-21)

- **Types:** Ordinance, Resolution, Claim, Order, Appointment, Communication, Report, Executive Order. Ordinances a year:
  2023 4,464, 2024 3,962, 2025 3,591, 2026 5,138; of them not `routine` ("NO"): 569, 873, 826, 934. The Clerk's own
  `routine` flag marks the traffic signs, parking, sidewalk cafes, canopies, refunds: leave those out (the "Bills only"
  rule); show the non-routine ordinances.
- **Categories** (`matterCategory`, "TOP | Sub"): Municipal Code amendments 248, alley 143, budget and appropriations 87,
  agreements 79, streets 66, special service areas 63, tax incentives 29, City Council 22, parking 18, property 18,
  bonds 13, landmarks 12, journal corrections 6 ... Alley, streets, special service areas, property, landmarks:
  `narrow: "place"`; journal corrections: leave out.
- **Status** (`status`/`subStatus`): 90-Final Passed 460, Passed as Substitute 118, Published in Special Pamphlet 61,
  Signed 42, Vetoed 3, Failed to Pass 3; 4-In Committee Referred 112, Held 10, Re-Referred 10; 5-Council Consideration.
  Decide stages from the actions, not these.
- **Actions:** Referred, Recommended to Pass (committee), Passed (Council, with 50 members' votes), Substituted (a
  substitute keeps the number with an "S" prefix: SO2025-...), Published in Special Pamphlet, Signed by Mayor (44 of
  683 passed: Chicago's ordinances take effect without the Mayor's signature unless vetoed), Vetoed (3 in 2025, each
  naming its veto letter "Mayoral Veto - F2026-0023291"), Held in Committee, Deferred and Published (a two-member
  delay), Recommended Do Not Pass, Failed to Pass, Committee Discharged.
- **Traps found:** actions are not in date order (sort by actionDate, then `sort`); a placeholder date 1900-01-01 on a
  committee's action; committee votes too (18 members), not only the Council's 50.
- **Votes:** Yea, Nay, Absent, Not Voting, Present, Recused, with personId.
- **Sponsors:** `sponsors` (sponsorName "Last, First", sponsorType Sponsor/Co-Sponsor, office = ward). Many ordinances
  are the Mayor's (sponsor "Johnson, Brandon").

## How the site reads it (built 2026-12-21, not live yet)

- **Sessions are Council terms** (terms.py): four years from the inauguration, the third Monday of May after the city
  election (2019-05-20, 2023-05-15, next 2027-05-17); a matter belongs to the term holding its introduction date.
  Shown as "2023–27"; `YEARS = 5` in profile.py.
- **Numbers:** "O2025-0017549" (a substitute is "SO2025-...": same matterId and digits). Kept as O20250017549 (house
  letter "O"), shown with the dash (billfacts.js's numText(), `spacedNums`).
- **Actions** come out of order: sorted by actionDate, then `sort`; 1900-01-01 placeholder dates are dropped. Matters
  "introduced" on a meeting day still to come (submitted early, O2026-0030791) are left out until that day.
- **Stages:** 0 in committee; 1 only when "Recommended to Pass" comes after the last referral (re-referrals reset it);
  3 passed the Council; 5 law; 6 vetoed. Nothing is sent to the Mayor, so no stage 4: a passed ordinance becomes law when
  the Council's next meeting at least five days later comes without a veto (65 ILCS 20/21-16; meeting days from the
  records), or on the Mayor's signature where the history shows one (44 of 683 passed in 2025). profile.js's `noDesk`
  hides the empty "With the Mayor" box. Unpassed ordinances after the term's end died.
- **Votes** are in the actions (voterName, vote: Yea/Nay/Absent/Not Voting/Present/Recused): committee votes as "C",
  Council votes as "F", every name tied to a ward seat by the City Council body's member dates.
- **Members** (contacts.py): persons.json (ward, email, ward office and City Hall phones, office address, website,
  photo from the Clerk's blob storage, shrunk by photos.py's roster like New York City's) and bodies.json (seats by
  date; 20 active committees with chair and vice chair). No party: alderpersons are elected without party labels
  (`nonpartisan`, as Nebraska). LEADERS empty: the bodies data shows an outdated President Pro Tempore and Vice Mayor.
- **Wards and community areas** (wards.py): the city's open data (data.cityofchicago.org p293-wvbd, wards from 2023;
  igwz-8jzy, community areas), saved in data/chi/geo; each area's share in each ward (3% or more) by a grid of points.
- **One place:** over half the non-routine ordinances are about one place by the Clerk's category (alleys, parking
  zones, SSAs, TIFs, one property's tax class): `PLACE_SHARE = 0.65` in profile.py lets data_check's limit fit.
- No summaries: the title is all that's shown; the text is on the Clerk's page.
- **Names** are "Last, First" ("Burnett, Jr., Walter" -> "Walter Burnett Jr."); the sponsors "Dept./Agency" (109 in
  2024-26) and "Misc. Transmittal" aren't people: shown as "A city department" and "Transmitted to the Council".

## The records from before eLMS (2019-22, read 2026-12-21)

- Numbers as the Clerk wrote them then, "O2021-5440" (3 or 4 digits): kept as O20215440 and shown as the Clerk's, not
  padded to seven digits.
- **"Failed to Pass" with no roll call, dated after the term's end** (617, nearly all on 2023-05-24 and 25): the new
  Council's first meetings filing what was left from the term before. Read as "Died when the Council's term ended",
  not a vote. Failures with a roll call (51) stay votes.
- **Vacant wards in roll calls** ("(34th Ward) VACANCY", "(11th Ward) VACANCY"): left out of the votes.
- Steps a few days before the introduction date are normal (587 ordinances introduced directly in committee); a step a
  year or more before it is a typo (O2025-0016358 "Referred" 2019-03-13) and is dated on the introduction day.
- No veto actions in 2019-23's records (0 vetoes); 104 of 2,880 laws show the Mayor's signature. Not yet compared with
  the Clerk's own totals.

## Still to decide

- "What it does" from the attachments' PDFs.

## Leaders (the owner, 2026-12-21)

- The page names no Council leaders for now: the Mayor presides, and the Clerk's President Pro Tempore and Vice Mayor
  records are out of date. `LEADERS` stays empty. Add the President Pro Tempore (reportedly Samantha Nugent since 2023)
  once the Council's own records confirm it; the Vice Mayor post is reportedly vacant since August 2025.
