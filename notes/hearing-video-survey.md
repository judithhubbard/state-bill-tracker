# Hearing video: survey and readers (2026-12-03)

The owner approved (2026-12-03) video links on hearings: "Livestream ↗", the legislature's own video page for an upcoming
meeting (on the bill panel's meeting line), and "Video ↗", the recording of a past hearing or floor debate (in the bill's
History). (First called "Watch", which the owner read as "add to the watchlist": no "watch" in this feature's words.) Only where the
legislature's own data ties one meeting to its video (a meeting id, or a link in the same row as the bill's hearing), never
a channel or a guess by committee name. Shown only with `?video=b` until the owner decides (tracker.html's `VIDEO_B`).

How it's carried: a converter's `videos(session)` gives past recordings, {bill: [["2025-04-09", "Senate Judiciary",
"https://..."], ...]} (column 33 of the record rows, in the rows part and the shards, build_data.py's `videos_of()`);
a committee name ending in " floor" ("House floor") is a floor debate. An upcoming meeting's page is the `live` key of the
dict an agenda entry may end with ({"room": ..., "live": ...}). test/data_check.py checks both and LOOKs at the counts.

We only link to video hosts; we never fetch them. Several (sg001-harmony.sliq.net, dc.granicus.com, lims.dccouncil.gov)
bar robots entirely, which is no obstacle to a visitor's link.

## Built (behind ?video=b)

| State | Source (already downloaded) | What | Count |
|---|---|---|---|
| NV | NELIS bill pages' hearings table: each row's "View" button (Harmony, `.../PowerBrowserV2/<yyyymmdd>/-1/?fk=<id>`) | past hearings that took the bill up (row's recommendation "Heard", "Do pass", "Amend ..."; not "Mentioned no jurisdiction", "Not heard", "Discussed as BDR"); an upcoming row's button as the meeting's `live` page (not yet seen in session) | 2025: 3,039 for 861 bills; 2023: 2,919 |
| UT | glen API bill records: `agendaList[].markerID`, `floorDebateList[].markerID` (the links le.utah.gov's bill page builds) | committee meetings (`utleg.gov/event-streaming/committee/timeline/<id>`, from the meeting's start) and floor debates (`.../floor/marker/<id>`, at the bill) | 2026: 3,522 for 768 bills; 2025: 3,537 |
| AK | BASIS bill JSON `AllMeetings`: `HasVideo` + the meeting's `Url` | the meeting's BASIS page, for meetings that took the bill up ("Heard & Held", "Moved ... Out of Committee", testimony). **Unverified:** akleg.gov answers us with a Cloudflare challenge, so the page's video is the flag's word | 2025-26: 2,308 for 509 bills; 2023-24: 2,128 |

Also: Alaska's and Utah's agenda entries now carry the room (BASIS `Location`, Utah `mtgPlace`) for calendar files.

## Next to build, by value (each needs a fetch.py change; none testable until sessions start)

1. **Congress:** congress.gov API committee-meeting detail (meetings.py already calls it) has `videos[]` (YouTube for
   the House, senate.gov isvp for the Senate) and the event page `congress.gov/event/119th-Congress/house-event/<id>`, a
   meeting page before and after. Keep `videos` in meetings.json.
2. **Louisiana:** the BillInfo pages fetch.py reads link a video on each history row (committee and floor:
   `house.louisiana.gov/H_Video/VideoArchivePlayer.aspx?v=house/2026/apr/0413_26_ap`,
   `senate.la.gov/s_video/VideoArchivePlayer.aspx?v=...`). The parser keeps only the text; keep the hrefs.
3. **Maryland:** the Meetings/Day page we read has each past meeting's clip
   (`/mgawebsite/Committees/Media/false?cmte=ent&clip=ENV_1_28_2026_meeting_2&ys=2026rs`; read the link, the clip prefix
   isn't the committee code). Live link for upcoming meetings not seen.
4. **Minnesota Senate:** /api/schedule/range (already read) gives per hearing `live_video_link`
   (`senate.mn/schedule/live/<id>/<yyyymmdd>`) and a YouTube id (`streaming[].pivot.url`). Not `video_link` (a generic
   Granicus search). The House: by room only (no).
5. **New Jersey:** `njleg.gov/api/videoRetrieval/getCommitteeParams/<CommHouse>/<year>` lists each meeting
   (`Agenda_Date_Parameter` "2026-10-05-10:00:00", type, audio or video), the same keys as BAGENDA.TXT; player page
   `njleg.gov/archived-media/<year>/<comm>-meeting-list/media-player?committee=...&agendaDate=...&agendaType=M&av=V`. One
   request per committee per run.
6. **DC:** LIMS LegislationDetails (fetch_lims.py) has `committeeHearing[].videoLink` and `committeeMarkup[].videoLink`
   (Granicus). Values to check in the GitHub copy of data/dc.
7. **Massachusetts:** the API has no video field, but `malegislature.gov/Events/Hearings/Detail/<EventId>` (the id we
   already read) embeds the hearing's mp4: link the page.
8. **Wyoming:** api.wyoleg.gov Calendar/Events (already called) has `meetingMedias[]` "Video Stream" `filePath` (YouTube
   live, then the recording): all 164 meetings on 2026-02-12. fetch.py drops it; keep it.
9. **Kansas:** the hearings API's `streaming` (a Sliq room link, live only): upcoming meetings' `live`, no archive.
10. **Nebraska:** `nebraskalegislature.gov/bills/get_video.php?docnum=LB150&leg=109` per bill (hearing and floor, date,
    committee, `video.legislature.ne.gov/<token>`), from 2025; one fetch per changed bill, Crawl-delay 3.
11. **North Dakota:** the per-bill page `ndlegis.gov/assembly/69-2025/regular/bill-video/bv1001.html` (the API's
    `video_url`, missing a "/" after .gov) has a clip per hearing and floor item starting at the bill; one fetch per
    changed bill.
12. **Delaware:** `legis.delaware.gov/MeetingNotice/<CommitteeMeetingId>` has "Meeting Livestream" (Sliq); one page per
    meeting.
13. **South Dakota (audio):** `AudioLink.Url` (SDPB mp3) in the committee documents list fetch.py requests.

## Maybe (matching by committee and date, or an extra page per meeting)

Texas (House `house.texas.gov/api/GetVideoEvents/<leg>/<R>/published/committee`; Senate `senate.texas.gov/av-archive.php`),
California (Assembly /events, Senate /media-archive: /media/<slug>-YYYYMMDD), Florida (flsenate.gov/Media/VideoPlayer/<n>,
crawl-delay 10), Iowa (meetingsListComm pages: Sliq event id beside minutes?meetingID), Arizona (/archivedmeetings/
eventID, 120 s crawl delay), Oregon (each meeting's RecordingLog page), South Carolina (video RSS feeds), Idaho
(committee pages' mp4s), Arkansas (Calendars/Meetings rows once video exists), Connecticut (CT-N links on committee
pages; check the calendar feed), Montana (committee pages' uuids), the New York Senate (meeting pages, behind a Cloudflare
challenge: link only, unverified), Virginia, West Virginia, North Carolina (audio by room), Rhode Island (Capitol TV).

## No

Channel or room only: Alabama, Colorado (per-committee Sliq category), Georgia (per-committee Vimeo/archive), Hawaii,
Indiana (API has no video), Kentucky (KET), Maine, Michigan, Mississippi, Missouri (House 403), New Mexico, Ohio (Ohio
Channel), Pennsylvania (caucus sites, partisan), Wisconsin (WisconsinEye, account), New Hampshire, Vermont, Washington
(TVW: no id in the web services; app.leg.wa.gov disallows). Blocked: Illinois (ilga.gov), Tennessee (capitol.tn.gov),
Oklahoma Senate (script challenge). The New York Assembly has no committee video.
