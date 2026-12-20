# New York City Council: Legistar Web API survey (2026-12-20)

Base https://webapi.legistar.com/v1/nyc/ , token as `?token=` (~/.nyc_council_api_key, GitHub secret NYC_COUNCIL_KEY),
User-Agent `GovMeetingsLegistarAPI`. Probed with 99 requests, one a second (scripts in the session scratchpad, not
kept). Closest model on the site: DC (states/dc/NOTES.md): one chamber, a mayor with a veto.

Every endpoint used answered 200 except `GET votes` (403 Akamai "Access Denied": no bulk votes list) and
`matters/{id}/histories/{hid}/votes` / `histories/{hid}/votes` (404). OData `$filter`, `$orderby`, `$select`, `$top`
(1000), `$skip` and `substringof()` all work.

## 1. Matter types, numbering, statuses

- Local law bills: MatterTypeName "Introduction" (id 2), MatterFile "Int 1252-2026". Other types 2022-2026 (by intro
  year 2022/23/24/25/26): Resolution 453/427/706/507/792 ("Res 0018-2022"), Land Use Application 157/142/206/249/185
  ("LU 0001-2022"), Oversight 302/296/240/252/299 (hearing topics, "T2026-2890"), Mayor's Message 44/48/27/54/46
  ("M 0009-2022"), Communication ~30 a year, Land Use Call-Up, SLR, Petition, Motion (8 in 2024), plus archive types
  ("Local Laws 2026", "Hearing Transcripts 1999", "Charter Revision Referendums").
- **Numbering restarts every two-year session, not every four-year term.** The suffix is the calendar year of
  introduction, but numbers run on through both years of a session: 2022 Int 1-872, 2023 Int 873-1281; 2024 Int
  1-1158, 2025 Int 1159-1526; 2026 Int 1-1252 so far. (The 2018-2021 term was one four-year run: "Int 2489-2021".)
  `MatterText2` holds the session number: 12 = 2022-23 (1,281), 13 = 2024-25 (1,526), 14 = 2026-27 (1,251).
  Bills die at the end of each two-year session: "Filed (End of Session)" on 2023-12-31 (952 bills) and 2025-12-31.
- Introductions per year (MatterIntroDate): 2022 872, 2023 409, 2024 1,158, 2025 368, 2026 1,251 (to 12-17).
- One record per bill; amended versions are a letter in `MatterVersion` ("*" original, then A, B, C: 3,266 / 748 / 61 /
  6), never in MatterFile. No duplicate numbers.
- MatterStatusName, Introductions since 2022 (by file year):
  - 2022: Enacted 211, Filed (End of Session) 654, Withdrawn 7
  - 2023: Enacted 77, Filed (End of Session) 332
  - 2024: Enacted 271, Filed (End of Session) 880, Vetoed 1, Withdrawn 6
  - 2025: Enacted 87, Filed (End of Session) 275, Vetoed 2, Withdrawn 4
  - 2026: Committee 816, Laid Over in Committee 269, Enacted 111, Enacted (Mayor's Desk for Signature) 30, Withdrawn 16,
    Filed 5, Vetoed 1, Introduced 2
  - All statuses defined (/matterstatuses): Introduced, Committee, Laid Over in Committee, Reported from Committee,
    General Orders Calendar, Enacted (Mayor's Desk for Signature), Enacted, Vetoed, Returned Unsigned by Mayor, Failed,
    Defeated, Withdrawn, Filed, Filed (End of Session), Enacted (Charter Referendum), Adopted, Approved, Disapproved, ...
  - "Enacted (Mayor's Desk for Signature)" means passed by the Council and with the Mayor (also set right after the
    vote, before "Sent to Mayor"). Resolutions use Adopted (1,503) / Disapproved / Filed (End of Session).

## 2. Fields on a matter

Example Int 1252-2026 (MatterId 79966): 
- `MatterName` short title ("Requiring the repair of substantial defects on sidewalks ... within 30 days."); `MatterTitle`
  the formal title ("A Local Law to amend the administrative code of the city of New York, in relation to ...").
- `MatterIntroDate` (2026-12-17), `MatterAgendaDate`, `MatterPassedDate` (despite the name, the enactment date for laws: Int 0760-2022 passed/enacted both 2023-10-15; null for vetoed Int 0902-2024),
  `MatterEnactmentNumber` "2026/178" (year/local law number), `MatterEnactmentDate`.
- `MatterBodyName` current committee ("Committee on Transportation and Infrastructure").
- `MatterVersion` current version letter.
- **`MatterEXText5`: the Council's own plain summary** (4,029 of 4,082 Intros): "This bill would require the
  Commissioner of Transportation to investigate and resolve any complaint ...". Usable as "What it does" ("From the
  Council's bill summary.").
- `MatterEXText9` prime sponsor's last name ("Zhuang", "Public Advocate Williams"); `MatterEXText10` last action name,
  `MatterEXDate10` its date (unreliable, see traps); `MatterEXText1` the previous session's bill this one reintroduces
  ("Int 1924-2020"; 2,313 bills); `MatterReference` staff notes ("Reintroduced 2/28/24", "RFR", "DO NOT REINTRODUCE");
  `MatterText1` a drafting request number ("24928"); `MatterNotes` RTF notes (package names, "Local Law 129 of 2023").
- `MatterLastModifiedUtc` for incremental refresh (section 7). `MatterGuid` for the public page link
  (legistar.council.nyc.gov/LegislationDetail.aspx?ID=<MatterId>&GUID=<MatterGuid>, the usual Legistar form; not
  fetched).

## 3. Histories and votes

`GET matters/{id}/histories`. Rows are **not in order**: sort by `MatterHistoryActionDate` (it carries times: intro
13:25, stated meeting votes 13:30, "Sent to Mayor" 17:00/18:00, lapse 23:59). Body in `MatterHistoryActionBodyName`
(City Council, Committee on ..., Mayor, Administration); version in `MatterHistoryVersion`; `MatterHistoryPassedFlagName`
"Pass" on votes. `MatterHistoryRollCallFlag` is 0 and `MatterHistoryTally` null everywhere, even on roll calls.

(a) Signed: Int 0134-2022 (LL 2022/059): Introduced by Council, Referred to Comm by Council, Hearing Held by Committee,
Laid Over by Committee, Hearing Held by Committee, Amendment Proposed by Comm, Amended by Committee, Approved by
Committee (v A, Pass), Approved by Council (Pass), Sent to Mayor by Council, Hearing Held by Mayor, Signed Into Law by
Mayor, Recved from Mayor by Council. Same in 2026: Int 0655-2026 (LL 2026/135, signed 2026-08-31).

(b) Vetoed and overridden: Int 0229-2022-A (LL 2023/099): ... Approved by Council 2023-05-25, Sent to Mayor by Council,
Vetoed by Mayor 2023-06-23, Hearing Held by Committee, Approved by Committee 2023-07-13, Overridden by Council
2023-07-13 (Pass). Status Enacted, last action "Overridden by Council". 30 overrides since 2022 (2023: 4, 2024: 2, 2025:
7, 2026: 17), e.g. Int 0549-2022, Int 0586-2022, Int 1443-2025.

(c) Vetoed, not overridden: Int 0902-2024-B (vetoed 2025-12-31, session over), Int 1451-2025, Int 1433-2025, and Int
0175-2026-B (approved 2026-03-26, Vetoed by Mayor 2026-04-24, nothing since). Status "Vetoed".

(d) Law without signature: Int 0741-2026-A (LL 2026/105): ... Sent to Mayor by Council 2026-05-14 18:00, City Charter
Rule Adopted (Administration) 2026-06-13 23:59, Returned Unsigned by Mayor (City Council) 2026-06-15. Older rows may
have the two in the other order (Int 0538-2022: Returned Unsigned 2024-01-19, City Charter Rule Adopted 2024-01-20).
This is the common route: of the Enacted Intros, last action "Returned Unsigned by Mayor" 531 and "City Charter Rule
Adopted" 91, against signed ("Recved from Mayor by Council" 105, "Signed Into Law by Mayor" 3) and overridden 30. A
signature shows as "Hearing Held by Mayor" + "Signed Into Law by Mayor"; `signedLaw()` should require that row.

(e) End of session: Int 0124-2024: Introduced, Referred, Hearing Held by Committee, Laid Over by Committee, Filed (End of
Session) 2025-12-31.

**Votes:** a history row's `MatterHistoryId` equals the `EventItemId` of the meeting item, and
`GET eventitems/{MatterHistoryId}/votes` returns member votes, for the Council and committees alike:
- Int 0229-2022 Approved by Council (394510): 51 votes, Affirmative 41, Negative 7, Absent 2, Excused 1
  (`VotePersonId` 7739, `VotePersonName` "Adrienne E. Adams", `VoteValueName` "Affirmative").
- Overridden by Council (396356): Affirmative 42, Negative 8, Absent 1.
- Approved by Committee (394666): 10 votes, Affirmative 8, Absent 2. Override's committee vote (396506): 10-0.
- Same-day: Int 1227-2026's P-C Item Approved by Comm (445707) 11-0 and Approved by Council (445522) 48-0 (2 absent, 1
  abstain) were there by evening on 2026-12-17.
- Vote values (/votetypes): Affirmative, Negative, Abstain, Absent, Excused, Present, Non-voting, ...
- `eventitems/{id}/rollcalls` is empty (attendance, not votes). The vote-bearing rows are those with a PassedFlag:
  Approved by Committee, P-C Item Approved by Comm, Approved by Council, Overridden by Council.

## 4. Sponsors, members, chairs, party

- `GET matters/{id}/sponsors`: one set per version (`MatterSponsorMatterVersion`), `MatterSponsorSequence` 0 = prime
  sponsor (Int 0229-2022: "Tiffany L. Cabán" 0, then 1..33; the A version adds "Public Advocate Jumaane Williams" 33).
  Use the current version's set. **"(by request of the Mayor)" is itself a sponsor row** (Int 0047-2022: Brannan 0,
  Louis 1, Farías 2, "(by request of the Mayor)" 3). The Public Advocate sponsors as "Public Advocate Jumaane Williams"
  (prime on 199 Intros).
- `GET officerecords?$filter=OfficeRecordEndDate ge datetime'2026-12-01'`: 630 records. Body 1 (City Council) gives the
  51 members + the Public Advocate for 2026-01-01 to 2029-12-31, with `OfficeRecordExtraText` "District 7",
  `OfficeRecordEmail` (District7@council.nyc.gov; 8 blank: Justin E. Sanchez, Thomas-Henry, Hankerson, Wong, Ossé,
  Santosuosso, Encarnación, and the PA), and titles (The Speaker: Julie Menin; Majority Leader: Shaun Abreu; Minority
  Leader: David M. Carr; Deputy Speaker, whips). Mid-term change: Carl Wilson, District 3, from 2026-05-13.
- Committee chairs: OfficeRecordTitle "CHAIRPERSON" (46, e.g. Committee on Finance: Linda Lee; Aging: Susan Zhuang),
  also "Co-Chair", "Vice Chair"; committee membership "Committee Member". `GET bodies`: 134 bodies, 59 active (40-odd
  committees, subcommittees, caucuses, borough delegations, Committee on Land Use, Committee of the Whole).
- `GET persons/{id}`: phone (district office "212-928-6814", legislative office `PersonPhone2` "212-788-7007"),
  addresses, email, website (council.nyc.gov/shaun-abreu/).
- **Party:** Legistar has none on people, but body 5264 "Minority (Republican) Conference" lists the 5 Republicans
  (Paladino 19, Ariola 32, Vernikov 48, Carr 50, Morano 51); the Democratic Conference body has no current records.
  council.nyc.gov/districts/ (robots.txt allows it, Crawl-delay 10; read once) has a Party column: Democrat 46,
  Republican 5, the same five. Use the districts page (one read a day) as the party source.
- Names have stray spaces ("Joann Ariola ", "Althea V.  Stevens", "Carlina Rivera "): strip and collapse.

## 5. Attachments and bill text

- `GET matters/{id}/attachments`: names are free text, links on nyc.legistar1.com/nyc/attachments/<guid>.docx|.pdf.
  Int 0229-2022 has: "Int. No. 229" (introduced text, .docx), "Summary of Int. No. 229", "Committee Report 9/13/22",
  "Hearing Testimony 9/13/22", "Hearing Transcript 9/13/22", "Proposed Int. No. 229-A - 5/23/23", "Fiscal Impact
  Statement", "Veto Message - Int. No. 229-A", "Mayor's Veto Transmittal Cover Letter", "Local Law 99" (pdf), "Int. No.
  229-A (FINAL)", stated meeting agendas, minutes and transcripts, "Legislative Documents - Letter to the Mayor".
  Pattern-match the names (Committee Report, Fiscal Impact Statement, Hearing Transcript, Local Law, Veto Message).
- Plain bill text: `GET matters/{id}/versions` gives text ids per version ([{"Key":"72015","Value":"*"},
  {"Key":"74811","Value":"A"}]); `GET matters/{id}/texts/{key}` gives `MatterTextPlain` (3,199 chars for 229-A,
  "Int. No. 229-A / By Council Members Cabán, ... / ..Title / A Local Law ... / ..Body / Be it enacted ...") and
  `MatterTextRtf`. **The plain text has U+FFFD for accented letters** ("Cab�n"); the RTF keeps them ("Cab\'e1n").
- Summary: `MatterEXText5` (section 2) on the matter itself; the "Summary of Int. No." attachment is the longer
  committee staff version.

## 6. Events and hearings

`GET events?$filter=EventDate ge datetime'2026-12-15'&$orderby=EventDate`: 46 events (to 2027-03-25), each with
`EventBodyName`, `EventDate` + `EventTime` ("10:00 AM"), `EventLocation` ("250 Broadway - 8th Floor - Hearing Room 1"),
`EventAgendaStatusName` ("Final", "Draft", **"Deferred"** = cancelled/postponed), `EventComment` ("VOTE*",
"Jointly with the Committee on Public Safety", "CHARTER MEETING"), `EventAgendaFile` (pdf), `EventInSiteURL`. Stated
meetings are body "City Council" (2027-01-06 charter meeting, 01-21, 02-04, 02-25, 03-10, 03-25).
`GET events/{id}/eventitems`: agenda items with `EventItemMatterFile`; e.g. Women and Gender Equity 2027-01-20 lists
"Int 1135-2026" (and an Oversight topic). Most upcoming January hearings are oversight-only. The 2026-12-17 stated
meeting: 185 items, 12 Intros "Approved by Council", 27 introduced and referred. Enough for "next hearing" lines.
Hearings can come before introduction (Int 0741-2026: hearing 03-04, introduced 03-10; preconsidered items).

## 7. Incremental updates

- `matters?$filter=MatterLastModifiedUtc gt datetime'2026-12-18T00:00:00'` works: 149 matters (71 Intros).
- MatterLastModifiedUtc is also touched in nightly batches (many bills at 2026-12-19 10:59), so it over-reports; fine.
- **Histories can change without the matter's date changing:** Int 0175-2026's matter is 2026-10-26, a history row
  2026-10-27 (1 of 16 sampled). And rows are entered late: its "Vetoed by Mayor" (action date 2026-04-24) was written on
  2026-05-26, a month after. So refresh changed matters every run, plus re-read histories of every bill with an open
  status (with the Mayor, vetoed in the last 60 days, active in committee in the last 30 days) once a day, and the whole
  running session once a week.
- Events: `events?$filter=EventLastModifiedUtc gt ...` for hearings.

## 8. NYC Open Data: districts

- `872g-cjhh` "City Council Districts" (clipped to shoreline; current DCP version 26c, updated 2026-11-02; the
  2023-effective lines from the 2020 census): GeoJSON at
  https://data.cityofnewyork.us/resource/872g-cjhh.geojson?$limit=100 , 51 features, property `coundist`, 3.8 MB
  (simplify before shipping). `mkqi-d8x3` is the water-included version; `5qar-bf4m` the 2023 shapefile.
- Point lookup works: `resource/872g-cjhh.json?$select=coundist&$where=intersects(the_geom,'POINT(-74.0060 40.7128)')`
  gives district 1. An address needs geocoding first (not on Open Data; the site's own point-in-polygon with the
  simplified GeoJSON, as other states' "find your reps", is enough).

## 9. Data traps

- **Mis-typed file:** "Int 0508-2026" (MatterId 77988) is MatterTypeName "Resolution", status Filed: filter on the type
  and say so; "int 0201-2026" has a lowercase prefix: match case-insensitively.
- **Bills cross sessions:** the new Council overrode Mayor Adams's 2025-12-31 vetoes of 2024-25 bills on 2026-01-29
  (17 laws, e.g. Int 1443-2025 LL 2026/066, Int 1279-2025 LL 2026/060). A session's bills can become law in the next
  session; Int 0902-2024 (vetoed the same day) was not overridden and stays Vetoed.
- **Enacted without a law number:** Int 0908-2024-A (council advice and consent for commissioners) lapsed into law
  2024-07-06 but has no MatterEnactmentNumber (it needed a referendum that didn't happen). Don't count it as a law
  without a number; "Enacted (Charter Referendum)" exists as a status.
- **Preconsidered bills** ("P-C Item"): Int 1227-2026: Hearing on P-C Item by Comm and P-C Item Approved by Comm 11:00,
  Introduced 13:25, Approved by Council 13:30, then a "Referred to Comm by Council" row also at 13:30, so
  `MatterEXText10` says "Referred to Comm by Council" for a bill with the Mayor. Decide stages from the sorted history,
  and treat a referral after a Council approval as noise.
- Late or out-of-order rows (sections 3, 7); "City Charter Rule Adopted" and "Returned Unsigned" in either order.
- Mayor's deadline: 30 days after "Sent to Mayor" (Charter s 37); a lapse row dated day 30 at 23:59. Override within 30
  days of the veto, two-thirds of all members (34 of 51); the committee re-approves first ("Approved by Committee"
  before "Overridden by Council").
- Local Law numbers restart each calendar year ("2023/129"), counted by enactment date: 2022 74, 2023 174, 2024 135,
  2025 199, 2026 177 among Intros since 2022.
- U+FFFD in plain bill text; stray spaces in names; `MatterPassedDate` is the enactment date, not the vote date (take
  the vote date from the "Approved by Council" row).
- Reintroductions: MatterEXText1 links the earlier session's bill; 2024's mass reintroductions are dated 2/8, 2/28, 3/7
  2024.

## Recommended build

Endpoints (a new folder such as states/nyc; "nc" is North Carolina):
1. `matters?$filter=MatterTypeId eq 2 and MatterIntroDate ge datetime'2022-01-01'` (paged, ~5 requests) for the list;
   then `MatterLastModifiedUtc gt <last run>` each run.
2. Per changed bill: `matters/{id}/histories`, `matters/{id}/sponsors`, `matters/{id}/attachments` (3 requests).
3. Per vote row (PassedFlag set) not yet read: `eventitems/{historyId}/votes`.
4. Optional per enacted/passed bill: `matters/{id}/versions` + `matters/{id}/texts/{key}` (RTF) only if bill text is
   wanted; the summary in MatterEXText5 makes this unnecessary at first.
5. Daily: `officerecords` (current term), `persons/{id}` for 52 people, `bodies`; council.nyc.gov/districts/ for party.
6. Each run: `events?$filter=EventDate ge <today>` (1) and `events/{id}/eventitems` for new or changed events (~10-40).

Request estimate (one a second): full download of 2022-23, 2024-25 and 2026-27 (~4,060 Intros): ~5 list + 3 x 4,060
= ~12,200, plus ~1,700 vote reads (~800 bills that passed committee, 2 or 3 votes each), plus ~60 for members and
events: ~14,000 requests, about 4 hours (finished sessions once, then weekly at most). Hourly refresh: 1 list query +
~3 per changed bill + votes; quiet hours ~2-20 requests, the night after a stated meeting ~150 bills x 3 + ~30 votes
= ~500 once; plus the daily re-read of open bills' histories (~300) and a weekly re-read of the running session.

Stage mapping (sorted history, current version):
- 1 introduced: "Introduced by Council", "Referred to Comm by Council", "Hearing Held by Committee", "Laid Over by
  Committee", "Amended by Committee", "Hearing on P-C Item by Comm".
- 2 committee approved: "Approved by Committee", "P-C Item Approved by Comm" (Pass).
- 3 passed the Council: "Approved by Council" (Pass).
- 4 with the Mayor: "Sent to Mayor by Council", "Hearing Held by Mayor"; status "Enacted (Mayor's Desk for
  Signature)". Deadline 30 days from "Sent to Mayor".
- 5 law: "Signed Into Law by Mayor" (signed; "Recved from Mayor by Council" follows), "City Charter Rule Adopted" /
  "Returned Unsigned by Mayor" (without signature), "Overridden by Council" (over a veto); require an enactment number
  "YYYY/NNN".
- Vetoed: "Vetoed by Mayor" (back to stage 3 with a veto mark; override window 30 days; at session end it is final).
- Died: "Filed (End of Session)"; "Withdrawn"; "Filed by Administration" (status Filed).

Profile notes: one chamber of 51 ("Council Member"), the Speaker (Adrienne Adams 2022-25, Julie Menin 2026-), the Mayor
in GOVERNORS' place (Eric Adams 2022-25; Zohran Mamdani 2026-, check), the Public Advocate as a non-voting sponsor; two-
year sessions inside four-year terms (STAT_CYCLE-like pairing by session number in MatterText2); committees from
`MatterBodyName` mapped onto the 14 topics.
