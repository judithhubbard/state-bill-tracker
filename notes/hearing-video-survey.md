# Hearing video: survey and readers (2026-12-03)

The owner approved (2026-12-03) video links on hearings: "Livestream ↗", the legislature's own video page for an upcoming
meeting (on the bill panel's meeting line), and "Video ↗", the recording of a past hearing or floor debate (in the bill's
History). (First called "Watch", which the owner read as "add to the watchlist": no "watch" in this feature's words.) Only where the
legislature's own data ties one meeting to its video (a meeting id, or a link in the same row as the bill's hearing), never
a channel or a guess by committee name. A mock behind `?video=b` first; the owner approved it live the same day.

How it's carried: a converter's `videos(session)` gives past recordings, {bill: [["2025-04-09", "Senate Judiciary",
"https://..."(, "audio": a sound recording, shown "Audio ↗")], ...]} (column 33 of the record rows, in the rows part and the shards, build_data.py's `videos_of()`);
a committee name ending in " floor" ("House floor") is a floor debate. An upcoming meeting's page is the `live` key of the
dict an agenda entry may end with ({"room": ..., "live": ...}). test/data_check.py checks both and LOOKs at the counts.

We only link to video hosts; we never fetch them. Several (sg001-harmony.sliq.net, dc.granicus.com, lims.dccouncil.gov)
bar robots entirely, which is no obstacle to a visitor's link.

## Built

| State | Source (already downloaded) | What | Count |
|---|---|---|---|
| NV | NELIS bill pages' hearings table: each row's "View" button (Harmony, `.../PowerBrowserV2/<yyyymmdd>/-1/?fk=<id>`) | past hearings that took the bill up (row's recommendation "Heard", "Do pass", "Amend ..."; not "Mentioned no jurisdiction", "Not heard", "Discussed as BDR"); an upcoming row's button as the meeting's `live` page (not yet seen in session) | 2025: 3,039 for 861 bills; 2023: 2,919 |
| UT | glen API bill records: `agendaList[].markerID`, `floorDebateList[].markerID` (the links le.utah.gov's bill page builds) | committee meetings (`utleg.gov/event-streaming/committee/timeline/<id>`, from the meeting's start) and floor debates (`.../floor/marker/<id>`, at the bill) | 2026: 3,522 for 768 bills; 2025: 3,537 |
| AK | BASIS bill JSON `AllMeetings`: `HasVideo` + the meeting's `Url` | the meeting's BASIS page, for meetings that took the bill up ("Heard & Held", "Moved ... Out of Committee", testimony). **Unverified:** akleg.gov answers us with a Cloudflare challenge, so the page's video is the flag's word | 2025-26: 2,308 for 509 bills; 2023-24: 2,128 |

| Congress | meetings.py's committee-meeting details: `videos[]` (kept since 2026-12-03; meetings with bills and a video kept for the Congress) | recordings; an upcoming meeting's listed video as its "Livestream" | from 2026-12-03 |
| LA | the BillInfo pages fetch.py reads: each history row's video links (a fifth cell, kept since 2026-12-03) | a committee's hearing ("APP 4/13 Video" on the referral row, named by it); the day's floor session only on a roll-call day and when one part | HB1 of 2026: 4; bills read again from now on |
| MD | the hearing schedule page fetch.py reads: each meeting's "Stream Recording" link and its room | upcoming: "Livestream" and the room; past (yesterday's in the range) gathered into videos_<year>.json | from 2026-12-03 (Jan 28, 2026's page: 22 of 24 meetings had one) |
| MN Senate | the schedule API fetch.py reads: `live_video_link`, the YouTube id in `streaming[].pivot.url` | upcoming: "Livestream"; past: the YouTube recording, gathered into videos.json | from 2026-12-03 |
| NJ | new: states/nj/videos.py, the media archive's meetings per committee (getCommitteeParams/<code>/<year>), once a day, about 40 requests | each BAGENDA committee meeting with a recording, matched by committee, day and time; most are sound only ("Audio") | 2026: 1,370 for 1,032 bills (1,087 audio) |
| DC | LIMS details (fetch_lims.py): committeeHearing[]/committeeMarkup[] `videoLink` (OCT or Granicus), http written https | hearings and mark-ups, with the committee the bill was referred to | 2025-26: 503 for 315 bills |
| MA | hearings.json (fetch.py) plus each completed hearing's page, read until it plays a recording (hearing_videos(): 40 a run) | the hearing's own page, only when it has a recording (1 of 4 sampled) | from 2026-12-03 |
| WY | the calendar API fetch.py reads: meetingMedias "Video Stream" (YouTube live, then the recording) | upcoming: "Livestream"; past: gathered into videos.json | from 2026-12-03 |
| KS | the hearings API fetch.py reads: `streaming` (the room's live Sliq page) | "Livestream" only (no archive), and the room | live only |
| NE | new in fetch.py: each bill's get_video.php list, when its page changed (100 a run, crawl delay) | hearings (by committee), floor sessions (whole sessions, only a day with one) | from 2026-12-03 |
| ND | new in fetch.py: each bill's video page (bv<n>.html), when its actions changed (150 a run) | a clip per hearing, committee work and floor day, starting at the bill (video.ndlegis.gov over http) | from 2026-12-03 |
| SD | the committee documents lists fetch.py reads for agendas: each meeting document's `AudioLink` (SDPB's mp3), into audio.json; a past year's once | committee meetings at the time of the committee's action on the bill (the same timestamp), floor days with a vote on it; sound only, "Audio" | 2026: 1,584 for 527 bills; 2025: 1,428 for 468 |
| OR | new: states/or/videos.py, each heard meeting's OLIS page (its mediaplayer eventID link), once, 200 pages or 12 minutes a run | committee meetings CommitteeAgendaItems says heard the bill ("Heard ...") | fills on GitHub over about two weeks (2026: 714 for 235 bills; 330 pages read here, all recorded) |
| SC | the meeting schedules fetch.py reads for agendas: each meeting's "Archive Broadcast" (its id: /video/archives.php?key=<id>&part=1), with the bills its title or agenda PDF names; the session's earlier weeks backfilled (20 weeks, 60 PDFs a run) | committee meetings whose agenda named the bill | fills on GitHub (5 weeks of 2025 tested: 28 meetings) |
| CA | new: states/ca/videos.py, the Assembly's past events and the Senate's media archive (day, title, /media/ page), once a day, backfilled to December 2020 | a committee's roll call on the bill tied to that committee's one recording that day; floor votes to the day's "Floor Session" when not in parts | 2025-26: 19,576 for 3,608 bills; 2023-24: 20,433; 2021-22: 18,446 |
| TX | new: states/tx/videos.py, the House's video list (GetVideoEvents, committee and floor) and the Senate's archive by month, 8 requests a session | a "Considered in public hearing" day of the bill's committee in that house when that committee has one recording that day; floor days with action on the bill and one recording | 2025: 8,675 for 2,957 bills; 2023: 8,078; 2021: 7,222 |

Also: rooms for Alaska (BASIS `Location`), Utah (`mtgPlace`), Maryland and Kansas, for calendar files.

Texas and California match a bill's hearing to a recording by committee and day, only where one recording fits; South
Dakota by the meeting's exact time, South Carolina and Oregon by meeting id (with the meeting's agenda or "Heard" rows
for the bills). The counts above are from data read here on 2026-12-03, not yet from a GitHub run.

None of the new readers has run on GitHub yet, and none was tested on a live session's meetings: check each one's LOOK
count ("hearing videos for ... bills") after the first runs, and in January.

## Not built

- **New Jersey's floor sessions, Massachusetts's floor, Louisiana's multi-part floor days:** no way to say which part
  has the bill.
- **The Minnesota House:** video by room only.
- **The rest of the earlier "next" list is built above,** South Dakota's SDPB audio too.

## Maybe (matching by committee and date, or an extra page per meeting)

Built from this list on 2026-12-03: Texas, California, Oregon, South Carolina (table above). Looked at the same day and
left:
- **Florida:** flsenate.gov/Media/Videos lists only the current session's recordings by GET (now the November
  organization sessions; its committee choices fill once committees meet); earlier sessions need its POSTed filter form
  (a request token). Bill pages' "On Committee agenda-- Criminal Justice, 03/11/25, 1:30 pm" lines give committee, day and
  time, so in January 2027 look at the list with committee meetings in it (crawl-delay 10). The House's (Florida
  Channel) not looked at.
- **Iowa:** the Sliq links on meetingsListChamber are the rooms' (a menu), not a meeting's: room only.
- **Arizona:** /standing-committee has no video column; /archivedmeetings at the 120-second crawl delay, not tried.
- **Connecticut:** www.cga.ct.gov didn't answer here (TLS drops; the workflow reaches it): CT-N links untested.
- **Virginia:** the committee video is on Sliq Harmony (sg001-harmony.sliq.net, robots.txt bars all), and the House's
  site lists meetings without it: no list we may read.
- Montana (bill statuses carry `scheduledBillHearingId`; the hearing's video would need the committees API's meeting
  records), Idaho (committee pages' mp4s), Arkansas, West Virginia, North Carolina (audio by room), Rhode Island (Capitol
  TV), the New York Senate (Cloudflare challenge): not looked at again.

## No

Channel or room only: Alabama, Colorado (per-committee Sliq category), Georgia (per-committee Vimeo/archive), Hawaii,
Indiana (API has no video), Kentucky (KET), Maine, Michigan, Mississippi, Missouri (House 403), New Mexico, Ohio (Ohio
Channel), Pennsylvania (caucus sites, partisan), Wisconsin (WisconsinEye, account), New Hampshire, Vermont, Washington
(TVW: no id in the web services; app.leg.wa.gov disallows). Blocked: Illinois (ilga.gov), Tennessee (capitol.tn.gov),
Oklahoma Senate (script challenge). The New York Assembly has no committee video.
