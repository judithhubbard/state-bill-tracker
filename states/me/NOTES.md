# Maine

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.
This state's data came from LegiScan until 2026-12-17, from Open States until 2026-12-30, and now comes from the
Legislature's own data services (next paragraph); the shared LegiScan design (legiscan.py, the budget,
states/legiscan_convert.py, still the converter) is in states/LEGISCAN.md.

- **The Legislature's own data services (2026-12-30, the owner's ok of the build order that day):**
  `states/me/official_source.py`, in Maine's own job in place of openstates_source.py (whose daily Open States API
  request stopped). Why: Plural said on 2026-12-29 that commercial use of Open States needs its paid subscription and
  its bulk files face "near-future changes"; Open States' file is also a day behind, and the services are the same day.
  Two keyless services on legislature.maine.gov, from the Legislature's API document (~/Downloads/"Legislature API
  backend breeze.pdf": "It's all public data"; "subject to change without notice"): LawMakerWeb's
  (/backendLM/breeze/data/: LegislativeItem with Stamps, Sponsors, Subjects; Rollcall with RollcallDetails; Member;
  LegislativeSession, SessionID 16 the 132nd, 17 the 133rd) and the drafting system's (/backend/breeze/data/: Request
  with RequestAction, the committee's "C" lines, and RequestItem, the documents; LawMakerMemberDomain, members with
  district numbers; /api/QRY-META-ACTION, the actions' names). Plain OData: `$filter`, `$orderby`, `$top`/`$skip`,
  `$expand`; a paper with no LD has LDNum 0, not null (`LDNum gt 0`). Each Legislature from 2025 is downloaded whole the
  first time (the 132nd: 2,245 LDs, 1,541 of their roll calls, about 3 minutes and 45 requests, 4.6 MB kept), then weekly
  while it sits and monthly after; between those each run asks only what changed since the last, less 2 hours (papers
  with a stamp since, new papers and roll calls by id, requests whose actions or record were edited: about 6 small
  requests, 16 s). Kept in data/me/official/raw_<session>.json.gz; tables_of() turns it into Open States' table shape and
  openstates_source.build(official=True) writes data/me/official/<session>/. profile.py's SOURCE = "official";
  ME_SOURCE=openstates or legiscan builds from the kept fallbacks (build_data.py's cache key includes ME_SOURCE).
  Checked against Open States' copy of 2025-26 (2026-12-30): the same 2,245 bills and stage counts; the history the same
  in 2,243 (the other two: Open States' raw "Voted: ANT, DIV. REP." written "Voted: Divided Report" as on its other 963);
  the same sponsors, in the Legislature's order (the presenter, then the first cosponsor, L, then the rest as numbered;
  Open States' and LegiScan's are alphabetical); the same amendments and texts, plus one chaptered law Open States
  lacked (LD 1514) and the citizens' initiatives (IB papers: LD 1149, 1378, 2239), which no longer come from LegiScan's
  copy; one more roll call (LD 1263's H-RC 341); every roll call's members the same except HD 108, where Open States
  had Maureen Terry, the member before Parnell Terry (795 roll calls, the services right); titles as the Legislature
  writes them ("Fort McClary", "MaineCare", "RESOLUTION, Proposing ...", 117 bills), which also fixed texts.py calling
  constitutional resolutions bills. The 133rd: 36 LDs printed by 2026-12-30, where Open States had 1. Details:
  - lines: each stamp split at "^^", markup ([B]) removed; "Unfinished Business" lines left out, as Open States and
    LegiScan leave them (1,090 in 2025-26); the committee's "C" actions as "Work Session Held - TABLED" (history()
    writes "Work Session Held: TABLED"); the governor's latest action (LatestGovernorActionId 21/22 "Signed by Governor",
    the governor's line; 23/24 "Became Law without Governor's Signature", filed under the house the bill started in);
    vetoes and holds come from the floor's stamps, as before;
  - texts: RequestItem 1 is the bill as printed ("O", or "K" for 124 bills a committee or commission submitted), "A"
    each filed amendment ("Amendment S-A to C-A (S-705)" when AffectedRequestItemId is another amendment), "C" the
    chaptered law ("Chapter 766"; "ACTPS  Chapter 12" for a private and special law); links with the zero-padded paper
    (getPDF.asp?paper=SP0029&item=1&snum=132);
  - sponsors: Sponsors P/L/O by SeqNbr; a bill a committee or commission submitted has none, but its `Introducer`
    (the chair) is listed as the primary sponsor, as Open States and LegiScan do (90 bills of 2025-26);
  - members: each member code matched to the Open States people repository's person (data/me/openstates/people.json,
    public domain; its listing on GitHub weekly, plus anyone on the current members' list, contacts.py's copy) by house,
    district and last name, then first initial, then the longer service in the Legislature, then the same first name,
    then the id on the current list (an older copy gave Mike Perkins and Doug Thomas two ids); else a made-up
    "me:CODE" with the services' name, party and district (the 133rd: Adrienne Volpe, code PAULAD, whom the repository
    doesn't have under that name yet). The roll calls name a few codes LawMakerMemberDomain lacks (MITCCR Christina
    Mitchell, BEEBE-CA Pinny Beebe-Center under her legal name Anne, RAYDMI Mike Ray): more_members() reads them from
    LawMakerWeb's Member table;
  - roll calls: "H-RC 713"; PREVAILS passed; Y, N, else Absent; "Z" rows left out (Laurel Libby's 138 House roll calls
    while censured in 2025, which the roll call's own count leaves out, as Open States did);
  - not used yet: CommitteeVote and CommitteeVoteDetail (each committee member's vote on each report, by PersonId),
    CommitteeStaffing (chairs), RequestEvent; committee votes by member are the next addition.
  rollcalls.py and docket.py stay in the job as a backstop (their known()/committee_lines() read the official records);
  data_check FAILs when the sitting Legislature's copy wasn't read for two days. Open States' folders
  (data/me/openstates/, last downloaded 2026-12-27) stay as the fallback for a session the services haven't given.

- **Open States as the source (2026-12-17, the owner's decision; the fallback since 2026-12-30, above):** `states/me/openstates_source.py`, in Maine's own job
  (`.github/states.json` "me", cache me-data-v1). Once a day one API request (Open States' jurisdiction with its sessions,
  OPENSTATES_API_KEY, through openstates_actions.py) gives the bulk files' names; each Legislature in the window whose
  file changed is downloaded from data.openstates.org/csv/latest/ (public domain, no API request), kept compactly as
  data/me/openstates/tables_<session>.json.gz, and made into LegiScan's folder shape in data/me/openstates/<session>/
  (bill/, vote/, people/, meta.json), so convert.py, laws.py, texts.py, reports.py, vetoes.py and contacts.py read it as
  they read LegiScan's (`Maine.session_folders()`). Members' party and seats: Open States' people repository on GitHub
  (data/me/openstates/people.json, listed weekly, each YAML read again only when its sha changes) and the current members'
  CSV. The adapter, each part checked against LegiScan's copy of 2023-24 and 2025-26:
  - history lines as LegiScan writes them: committee ("J") lines with "Committee: text", the governor's ("G"), a roll
    call's number and count joined into one line, same-day committee lines first. Open States has "Signed by Governor"
    and "Became Law without Governor's Signature" lines LegiScan lacks: `decode_bill()` reads them as the governor's act
    (no step of their own), so laws.py's page dates still win.
  - cosponsors in the Legislature's order (Open States' file lists them reversed: 1,159 of 1,159 and 850 of 850 bills);
    a voter or sponsor with no person id matched by house and last name (then first initial); a member's seat from the
    role in the house they voted in (Scott Cyrway has a House and a Senate role for 2023-24 in the repository).
  - titles: Open States capitalizes every word and keeps the title a bill was printed with; `title_case()` writes the
    small words lower case, and laws.py now reads each bill's current title from its page (`<h2 class="ldTitle">`,
    "title"/"title_day" in laws.json; every bill that passed a house, again after a new history line; a one-time read of
    pages read before titles were kept), which `prepare()` puts on Open States' records. About 400 bills a Legislature
    were retitled by amendment.
  - texts: the 132nd's version notes name each document ("LD 2116 HP 1431", "Amendment C-A (H-917)", "Chapter 699");
    the 131st's name only the page's tabs, so an adopted amendment's number comes from the history's ADOPTED lines in
    order when the counts agree (853 bills, all right against LegiScan; 192 left unnumbered).
  - the citizens' initiatives, which Open States leaves out (2023-24: LD 1610, 1611, 1677, 1772, 2232; 2025-26: LD
    1149, 1378, 2239), are copied from LegiScan's kept copy with their roll calls. **A later Legislature's initiatives
    will be missing** until another source is found (their bill pages, as laws.py reads, are one).
  Compared 2026-12-17 (records, stages): the same counts in 2023-24 (2,291; 892 laws, 47 vetoes); 2025-26 the same but
  for LD 1221 (Open States still had the constitutional-amendment title the amendment replaced: stage 3 "amendment"
  until laws.py reads its page; LegiScan: a law, Resolve) and LD 35 (stage 0, not 1: Open States orders the committee's
  report before its re-referral that day, which is right). LD 1223 of 2025-26 is a House paper in Open States, a Senate
  record with no history in LegiScan's. Other differences, each read: LegiScan's routine "Unfinished Business" lines
  (2,600) are not in Open States', which has committee lines LegiScan lacks (work sessions, some carry-overs: earlier
  "first action" dates on a few bills); same-day order of roll calls; four 2023-24 House tallies differ by one to three
  votes; sponsors' names are Open States' common names ("Jan Dodge" for Janice Dodge, "Tiffany Roberts" for
  Roberts-Lovell); **Open States' 2023-24 file lacks the sponsor of 84 bills (shown "—", not a cosponsor promoted:
  `lead_from_cosponsors = False`) and one or more cosponsors of about 420.** Topics and earlier-session links that
  differ follow from titles.
  Freshness: Open States rebuilds Maine's file about once a day (its scraper runs every two hours), so the site is up to
  a day behind, except roll calls, read from the Legislature's PDFs the same evening ("Floor roll calls from the Legislature's PDFs"),
  the committee's lines and the governor's action ("Same-day committee steps and signings", below); Open
  States has no calendars for Maine (committee meetings: "Committee meetings from the Legislature's calendar"). The fallback: `SOURCE` in profile.py
  ("legiscan", or ME_SOURCE=legiscan): LegiScan's 2023-26 copy in data/me/legiscan (kept, never deleted) and legiscan.py's
  download of 2027 on into data/legiscan/me/ (states/LEGISCAN.md); openstates_actions.py's merge then adds Open States'
  lines as before. In the fallback the Maine job's scripts see only data/me (2023-26); the build sees both.

- **Same-day committee steps and signings (2026-12-27, the owner: Pro's alerts within hours).** The bill page's
  "Committee Docket" (display_ps.asp, allowed) has the joint committee's lines exactly as Open States' file writes them a
  day later ("Work Session Held", "Voted: OTP-AM", "Reported Out: OTP-AM"; 8 bills of 2025-26 compared, every line the
  same). states/me/docket.py reads the pages of bills on a work session of the last three days (meetings.json) once the
  meeting is two hours old, and again every 12 hours until a line of that day shows; and bills voted out but not yet
  reported, daily; data/me/docket_<session>.json. openstates_source.py's build() adds each line the file lacks
  (`docket.merge()`). laws.py reads the sitting Legislature's bills enacted by both houses every 4 hours until the page
  names the governor's action (`desk_lacking()`, at most 120 a run). **Not same-day:** the floor's lines without a roll
  call (passed to be engrossed, enacted under the hammer): the bill page's "Chamber Status" is LawMakerWeb, barred by
  robots.txt, and the House's Legislative Record is posted days later. The House's Advance Calendar (/house/HouseActivities/
  HouseCalendar) may list the last day's floor actions: look at it once the 133rd meets (January 5, 2027; notes/todo.md).

- **Maine (built 2026-11-08 from LegiScan):** `states/me/convert.py` (the `Maine` rules), `contacts.py` (run after
  legiscan.py), `towns.py` (run once). A page is a two-year Legislature (the 132nd is 2025-26; `YEARS = 2`): LD numbers
  and carried-over bills run through both sessions (long first, short second, so every page has one of each and needs no
  `session_kind()`). Only LDs are shown (bills, resolves, and "RESOLUTION, Proposing an Amendment to the Constitution of
  Maine", tagged "const": two-thirds of each house once, then the voters, `amendmentOnce`); LegiScan's HP/SP records
  (joint orders) are left out. The page reads a bill's house from its number, so records are the LD with the paper's house
  in front: "HLD1328" is LD 1328, a House paper (`Rules.number()`, a hook added to legiscan_convert.py for this; the summary
  says "LD 1328 (House Paper 870)", and searching "LD 1328" finds it). History lines are read together
  (`decode_line()` over `decode_bill()`): committees are joint (the referral is the origin house's; "...in concurrence" isn't
  a second one); the committee's own "J" lines ("Reported Out: OTP-AM", "ONTP", "LTW", "OTP-AM/ONTP" divided, majority
  first) go to the house that referred it; LTW is `heldAction` ("Withdrawn"). A house passes a bill when it first passes it
  "to be engrossed" (later "RECEDED and CONCURRED"/"INSISTED" lines only settle the text), and again when it enacts it
  ("PASSED TO BE ENACTED", "FINALLY PASSED", "RECEDED and CONCURRED to PASSAGE TO BE ENACTED"); every pass is marked amended,
  so "passed both houses" comes only from both houses' enactments standing ("enrolled"; undone by a reconsideration, a failed
  enactment or "RECALLED From Governor's Desk"). Bills that cost money mostly die on the Senate's Special Appropriations
  Table after the House enacts them (stage 2; `passedIn` is the house that passed it last). LegiScan's history never records
  the governor's signature, the presentment or the chapter number: a bill enacted by both houses is a law when LegiScan
  holds its "Chaptered" text or its status is "Passed" (36 bills enacted on 2024's veto day have no chaptered text in
  LegiScan's 2023-24 copy). **Signing dates and chapters (2026-11-19, found by the pre-launch accuracy check: LD 2116 of
  2025-26 showed 4/13/26 and no chapter; its page says signed April 15, 2026, Public Law chapter 699):** `laws.py` reads
  each law's bill page (display_ps.asp?LD=2116&snum=132, which robots.txt allows; it bars only the search pages and
  LawMakerWeb), 1.5 s apart, only laws whose page hasn't given both facts (a page missing one is read again once a day), at
  most 8 minutes a run in the LegiScan job, into data/me/laws.json. Its "Final Disposition" box: "Governor's Action:
  Signed, Apr 15, 2026" ("Emergency Signed"; "Veto" on vetoed bills, whose history the converter already reads), and
  "Chaptered Law": ACTPUB (Public Law), ACTPS (Private and Special Law), RESLV (Resolve), "Chapter 699", each series numbered
  from 1 through a Legislature. `decode_bill()` adds "Signed by the governor" on that day and "Public Law, chapter 699";
  only a Public Law's number is the record's chapter (the page shows "Chapter N" with no series, and a resolve's chapter 10
  isn't Public Law chapter 10). A law not read yet keeps the old line, dated the final enactment. The first copy (1,899
  laws of 2023-26) was read locally on 2026-11-19 (the site slowed to half a minute a page for a while, so `laws.py` waits
  as long as a slow answer took and stops a run after ten slow answers or three errors); on GitHub it fills in over several
  runs. **The pages corrected 2023-24's totals:** 32 of the 36 veto-day bills LegiScan calls "Passed" (LD 1152, 1177, 444
  ...) were "Held by Governor, May 22, 2024" and "Died Upon Conclusion of the 131st, Dec 4, 2024", pocket vetoes, not laws
  (`died` in `decode_bill()`: a hold and a veto, the veto dated the Legislature's end); 3 (LD 25, 2205, 2210) have pages
  with no governor's action and no chapter; the Law and Legislative Reference Library's legislative histories
  (lldc.mainelegislature.org/Open/Meta/LegHist/131/lh131-LD-0025.pdf) say "Enacted, Held by Governor 05/22/24", so they're
  pocket vetoes too (`HELD_FIX` in convert.py, 2026-11-21). Any other bill like them still shows "No governor's action or
  chapter is recorded on the Legislature's page" (`silent`). LD 2015 of 2023 (Resolve chapter 86, "Emergency Finally Passed") has a
  chapter and no governor's action: a law dated its final passage. LD 1610 of 2023 (the Pine Tree Power initiative, "IB,
  Chapter 2", veto sustained) no longer carries a "Became law" line. Vetoes: "having been returned by
  the Governor, together with objections" (the reconsideration day), "...become a law notwithstanding" an override; "HELD BY
  THE GOVERNOR" is `sent` (bills enacted at a session's end that the governor holds until the Legislature returns; still
  held, unchaptered, when the Legislature ends: a pocket veto). Votes: each roll call has its own history line ("ROLL CALL
  NO. 424 (Yeas 75 - Nays 65 ...)", "Roll Call Ordered Roll Call Number 457 Yeas 19 - Nays 14", "ROLL CALL NO. 828V 72
  having voted in the affirmative ..."), a step of kind "rollcall" (`vote_kinds`) with that tally; members' votes count only
  on the bill's own questions (`floor_vote()`: accepting an Ought to Pass report, engrossment, enactment, final passage,
  "Reconsideration-veto"), never accepting an Ought Not to Pass report, indefinite postponement, amendments or "Recede And
  Concur" (either house's position). Committee names come from the uppercase referrals, completed from `KNOWN` when cut at a
  comma. No committee votes, members or chairs. Totals (each law's page read
  2026-11-19/20; official totals weren't read): 2023-24, 892 laws and 44 vetoes (4 in 2023, 8 in 2024, and the 32 pocket
  vetoes; LegiScan's statuses say 927 laws and 12 vetoes); 2025-26 (LegiScan's statuses agree), 971 laws (680 and 291) and 8 vetoes (5 and 3: news reports count 5 in
  June 2025, LD 1228 among the 61 held bills in January 2026, and LD 307 and LD 1911 sustained on April 29, 2026); HLD949 of
  2023-24 is "Passed" in LegiScan but was carried over to a special session that never met (not a law here). Seats "S:12",
  "H:75" (separate Senate 35 and House 151 districts); the two tribal representatives (Passamaquoddy, Houlton Band of
  Maliseet; the Penobscot seat is empty) have no district and no floor vote, so they aren't seats (their bills show their
  names). Senators' phones are often their caucus office's line (labelled so). "Where you live" lists cities, towns,
  plantations, unorganized territories and counties (Census county-subdivision files). Leaders: President Mattie Daughtry,
  Speaker Ryan Fecteau (the 133rd Legislature convenes December 2, 2026 and elects new ones: change `LEADERS`). Governor
  Janet Mills is term-limited: add the new governor (January 2027) to `GOVERNORS` and states/legislatures.json. Each session's
  last day is `STATE.dated`, the veto day `STATE.vetoDays` (add each year's). Governor's deadline (`govDeadline()`, 2026-11-21): 10 days,
  Sundays excepted; a bill whose 10 days pass the first session's end is held until 3 days after the second session opens;
  one whose 10 days pass veto day has no deadline (it dies unless signed); the break before veto day doesn't hold bills
  (Opinion of the Justices, 2015 ME 107). The governor's contact page and phone haven't
  been checked by the owner.
- **Committee meetings from the Legislature's calendar (2026-12-18, the owner's approval; robots.txt allows /backend):**
  `states/me/meetings.py`, in Maine's job after openstates_source.py, two requests a run to the JSON the Legislature's
  calendar page reads: `backend/breeze/data/getCalendarEventsRawByDayLocation?startDate=2026-03-09&endDate=2026-03-14&OnlyPHWS=true`
  (each meeting: EventType "PH" public hearing or "WS" work session, Host/CommitteeName the joint committee,
  FromDateTime in Maine time, Location, Cancelled, Postponed) and `getCalendarEventsBills?startDate=&endDate=` (EventId,
  LD, PaperNumber "HP1492", Legislature; nominations are SC papers with LD 0, left out). Dates are YYYY-MM-DD and endDate
  is exclusive (03-09 to 03-13 asks for endDate 03-14; probed on 2026-03-09..13: 40 meetings, 8 hearings and 32 work
  sessions, one cancelled). The window: three days back to four weeks ahead, kept whole in data/me/meetings.json (a
  failed read keeps the last). `convert.agendas()` reads it at build time (`meetings.agendas()`): from today on, cancelled
  and postponed meetings left out, only bills of the Legislature the page is (its "Legislature" number), as "HLD2213"
  (the paper's house and the LD), each entry ["Joint Transportation", "2026-03-10T13:00:00"(, "hearing" for a public
  hearing), {"room": "State House, Room 126"}]; a work session has no kind ("On the committee's agenda"). Without the file
  it falls back to LegiScan's calendars (the fallback source). Compared with LegiScan's saved calendars of 2026-02-17 to
  03-13: 288 of LegiScan's 296 bill-days are on the Legislature's calendar; the other 8 are meetings the calendar shows
  cancelled (AFA, Feb 23 and Mar 10) or LegiScan's older days for meetings the calendar has moved (LD 307: LegiScan Feb 24,
  the calendar Feb 19, Mar 4 and 5). data_check FAILs when the file wasn't read for three days. The first meeting of the
  133rd: Appropriations' public hearing on LD 1 (SP 8), Dec 21, 2026.
- **Floor roll calls from the Legislature's PDFs, the same evening (2026-12-18):** `states/me/rollcalls.py`, in Maine's job
  before openstates_source.py, whose build() adds each saved roll call Open States' file doesn't have yet
  (`rollcalls.merge()`): a vote file ("source": "legislature", the PDF's address as `state_link`), the bill's "votes"
  entry and, when the history lacks it, the roll call's history line as the Legislature writes it ("ROLL CALL NO. 699
  (Yeas 73 - Nays 66 - Absent 11 - Excused 0 - Vacant 1)"; the Senate's "Roll Call Ordered Roll Call Number 955 Yeas 21 -
  Nays 13 - Excused 1 - Absent 0"), so convert.py ties the vote to its "rollcall" step as before. The bill's stage still
  waits for Open States' lines (the motion's own line isn't written). Once Open States' file has the roll call (the same
  house and number, or the same day, LD and tally), its copy is the only one. Sources: the House's list,
  /house/Documents/RollCalls?Legislature=133 (number, date, paper, motion; its detail links go to LawMakerWeb, never
  opened), and its PDFs' list, /house/Documents/RollCallPDF?Legislature=133 (020.699.132R2.pdf: legislative day, roll
  call, Legislature and session; the 132nd's list also holds the 133rd's first; read only when a House PDF is wanted); the
  Senate's /133rd-roll-calls page ("# 955 (4-14-26) LD 307 - "title" (Motion: ENACTMENT)" linking
  /uploads/visual_edit/roll-call-955-ld-307.pdf; a corrected copy preferred). House PDFs list "Abdi, M.H." with Y, N, X
  (absent) or E (excused) and "Mr. Speaker" (pdftotext -raw); Senate PDFs are a table of last names with an X under Yea,
  Nay, Abs or Exc (pdftotext -bbox, each X to the nearest heading; the totals share the last row). A PDF is kept only when
  its members' marks add up to its own totals; the date is the PDF's (the Senate's list misdates some 2026 roll calls
  2025: docs/data-traps.md). Members are matched by house and last name, then first initial (Boyer D.W./M.N., the
  Whites, the Woods), to the Open States person ids of people.json with a seat in that house during the Legislature; "Mr.
  Speaker" is `LEADERS["H"]` (**change it when the 133rd's Speaker is known, or the Speaker's votes show unmatched**:
  data_check FAILs on an unmatched voter). Only the sitting Legislature (the 133rd from December 2026), only roll calls on
  LDs, only PDFs not read before (data/me/rollcalls_<session>.json; one that can't be read is kept by its address and
  not read again), at most 4 minutes a run, 2 s apart; the lists are read each run January to June or while roll calls are
  recent, else once a day. If Open States' file holds fewer than half the listed roll calls before its newest day (its
  numbers read wrong), nothing is read. Tested 2026-12-18 on 50 random roll calls of 2025-26 (25 House, 25 Senate) against
  LegiScan's copy: 49 of 50 tallies and 4,639 of 4,640 member votes agree; the other is Senate #238 (May 28, 2025), whose
  PDF says 20-14 with Senator Bennett voting no, LegiScan 21-13 with him voting yes (the PDF is what the Senate posted).
  Every name matched (the Speaker included); the 132nd's list has 811 House and 1,006 Senate roll calls (1,542 on LDs).
- **Committee agendas from LegiScan (2026-11-22, the fallback since 2026-12-18):** from each bill's LegiScan `calendar` (its hearings: date, time, room, description), read with the bill (no queries of their own): `agendas()` calls legiscan_convert.agendas() (states/LEGISCAN.md). Today's and later meetings only. LegiScan's calendar has no cancellations; an entry dropped from a notice goes when the bill is next read, which within the daily getBill allowance can be hours after the change. Maine's entries say only "Hearing": the committee is the one the bill was last referred to by that day (`Maine.hearing_committee()`: its history's referral lines, else LegiScan's referrals), named "Joint ...". Tested against 2026's saved calendars (128 bills, all matched). January check: work sessions appear too, not only public hearings.
- **Veto messages (2026-12-02):** the governor's Veto Messages page (www.maine.gov) answers 403 to programs and isn't read
  (nor its www3.maine.gov mirror). `states/me/vetoes.py` reads the letters from the Legislature's own records instead
  (legislature.maine.gov; robots.txt bars only the bill search pages and LawMakerWeb): the house where a bill started reads
  the letter into its record the day it reconsiders the veto (the first "having been returned by the Governor" line in that
  house). House bills: the House's Legislative Record of that day (a two-column PDF a day, listed on
  /house/Documents/LegislativeRecord?Legislature=132; July 25, 2023's is misnamed "_20240725", read through the other year's
  date). Senate bills: that day's Advance Calendar and supplements (/132nd-senate-calendars, s-20250625*.pdf). Each file is
  read once; every governor's letter in it ("OFFICE OF THE GOVERNOR" ... "Dear ...:" ... "Sincerely,", the LD from "I am
  hereby vetoing LD 958" / "I return L.D. 958") is kept by LD in data/me/vetoes/<session>/LD958.json; the run (the LegiScan
  job, at most 4 minutes) re-reads the index pages weekly while a veto's day isn't listed. Kept: the reasons, without the
  opening formula and title and the sentence returning the bill. The House record sets letters block-style with no
  paragraph marks: a paragraph ends where a sentence ends on a line the next word would have fitted on. Read on GitHub
  2026-12-02: 19 of the 20 vetoes that have a letter (2023-24: 12 of 12; 2025-26: 7 of 8); HLD 307 of 2026 waits for the
  House's record of April 29, 2026, not posted yet. The 32 pocket vetoes of 2023-24 have none.
- **"What it does" (2026-11-22):** the SUMMARY the drafters print at the end of each bill and amendment, from the printed
  PDFs (legislature.maine.gov/legis/bills/getPDF.asp?paper=HP0207&item=1&snum=132; item 1 is the bill as printed, later
  items its amendments). robots.txt (re-read 2026-11-22) bars only default_ps.asp, search_ps.asp and LawMakerWeb.
  `states/me/texts.py` reads them, 1.5 s apart, at most 8 minutes a run in the LegiScan job, into data/me/summaries.json
  ({PDF address: {"h": LegiScan's hash, "s": summary, "d": day read}}; read again only when LegiScan's hash changes);
  convert.py's `what()` reads that file (legiscan_convert.py rewrites texts_<session>.json on every conversion, so the
  summaries can't live there). The addresses and hashes come from LegiScan's `texts` ("Introduced") and `amendments`.
  Which one: the committee amendment named in the bill's last "PASSED TO BE ENGROSSED" line (its summary describes the
  bill as amended: "This amendment replaces the bill, which is a concept draft, ..."), else a floor amendment the bill was
  engrossed with alone when its summary says it replaces the bill, else the bill as printed. LegiScan marks every
  amendment "adopted" (LD 307's minority report C-B too), so the history decides. Labels: "From the drafters' summary
  printed with the bill as introduced." and 'From the drafters' summary of Committee Amendment "A" (H-881), which
  describes the bill as amended.' ("resolve", "resolution" where they are). Order: laws, then bills that passed a house,
  then bills reported out, newest session first. Of 2023-24's 2,291 LDs, 1,038 use a committee amendment, 18 a floor
  amendment, 1,235 the bill; 2025-26: 1,097, 10, 1,138. About 4,550 PDFs for a first copy (the 2023 budget's committee
  amendment is 11 MB, its summary 55,000 characters in 267 paragraphs with "PART A" headings). Coverage: 0 before; every
  sampled document (8: both Legislatures, bills, resolves, a constitutional resolution, committee and floor amendments)
  had a SUMMARY, so all LDs once the first copy is read (a few days of runs); 6 were read locally for testing. Parsing
  (pdftotext -layout): the margin's line numbers are dropped, a paragraph starts where a line is indented further, page
  footers ("Page 4 - 132LR1521(02)") and running heads ("COMMITTEE AMENDMENT") are skipped, a line ending in a hyphen is
  joined without a space ("2022-" "2023"), and it stops at "FISCAL NOTE REQUIRED" or a floor amendment's "SPONSORED BY:"
  block. Bills are drafted by the Office of the Revisor of Statutes, committee amendments with the Office of Policy and
  Legal Analysis (both nonpartisan); the label says only "the drafters'".
- **Light history, 2015-2022 (checked 2026-11-29 against the Laws of Maine's "Legislative Statistics" and each bill's
  page).** The four light files (states/me/light.py: the 127th-130th Legislatures from LegiScan datasets, read by convert.py)
  had outcomes wrong where LegiScan's old histories miss lines: 40 laws of 2015-16 with no Senate enactment (most the bills
  Governor LePage held in July 2015, which became law without his signature: LD 78, P.L. 2015 c. 310, "Unsigned 07/04/15"),
  shown as passed by one house; records with no history at all (LD 198 of 2015, LD 213, LD 279, LD 1647 and 1665 of 2017-18,
  LD 1841 of 2019, LD 2037 of 2022); overrides missing (LD 365, LD 1675 of 2016); LePage's returns of July 16, 2015 read as
  vetoes (LD 260, LD 1185; 2015 ME 107 held those bills already law); and pocket vetoes shown as laws (LD 1613 of 2016; LD 136,
  232, 774, 1860 of 2020, enacted before the March 2020 adjournment). `states/me/light_fix.py` reads the bill page
  (display_ps.asp, laws.py's parse() and pacing) for every bill past committee or with no committee or history (4,278 pages,
  read locally 2026-11-29), keeps the facts in data/me/light_pages.json.gz (committed), and corrects the light records:
  a Public Law, P&S Law or Resolve chapter is a law (with its chapter and the governor's action's day), "Veto Sustained" and
  "Pocket Veto" are vetoes. states/light.py applies it again when a session is reconverted (`correct()` in light.py).
  Laws (and Public Laws) against the Laws of Maine's statistics, all sessions of each Legislature: 2015-16 621 (513) of
  621 (513); 2017-18 552 (477) of 554 (478); 2019-20 833 (677) of 834 (678); 2021-22 972 (761) of 972 (761). The three
  missing (LD 461 and 1643 of 2017, LD 1791 of 2019) have no LegiScan record. Vetoes on the pages (sustained + overridden):
  2015-16 237 (72 sustained; the statistics: 237, 72) plus LD 1613's pocket veto; 2017-18 222 (116 sustained; the
  statistics say 222 with 98 sustained and 124 overridden, but every one of the 116 pages says "Veto Sustained" and none is
  in the session laws); 2019-20 11 plus the 4 pocket vetoes; 2021-22 27. passedOne falling from ~135 to ~33 after 2018 is
  real: the 127th and 128th had a Republican Senate and a Democratic House (bills died between houses); passedBoth counts
  engrossment by both houses, so it includes the bills that died on the Special Appropriations Table (about 150-200 a
  Legislature).
- **2023-26 checked against the Laws of Maine (2026-11-29).** The "Legislative Statistics" pages of the session-law
  volumes (legislature.maine.gov/doc/10330, 11071 for the 131st; 11985, 12627 for the 132nd, from the Revisor's "PDF
  Editions of Published Session Laws") and the bill pages. 131st (2023-24): 684 Public Laws, 24 P&S, 184 Resolves (892),
  12 vetoes sustained (4 + 8), none overridden, 4 constitutional resolutions, 2,291 LDs; here 892 laws, every chapter of
  each series on one record, none missing or doubled, 12 vetoes plus the 35 pocket vetoes (the statistics don't count
  those), 4 amendments, 2,291 records. 132nd (2025-26): 775 PL (17 + 482 + 276), 20 P&S, 176 Resolves (971), 8 vetoes
  sustained (5 + 3), 2,245 LDs; here the same, every chapter once, and the 40 Public Laws and 13 Resolves the governor held
  in June 2025 that "became law without the Governor's signature on January 11, 2026" (the volume's footnote) are 53
  laws unsigned that day. So LegiScan's current records don't miss laws, vetoes or overrides as its 2015-22 ones did.
  What they do miss: LD 1223 of 2025-26 has no history at all (its page: reported out divided, "Died On Adjournment, Apr
  29, 2026"; LegiScan also has its old title and the wrong house), and a few dozen finished bills' histories stop before
  their last line ("Reported Out: ONTP", "ORDERED SENT FORTHWITH." where the page says "Died Between Houses"; their stage
  is right). The guard, so a miss like 2015's is caught on the next run: `laws.py`'s `others_lacking()` also reads, once,
  the page of every bill of a finished Legislature that reached the floor and isn't a law or veto here (617 for 2023-26),
  and of any record with no history (weekly until its page names a final disposition), into laws.json; `page_lines()`
  in convert.py (through legiscan_convert's `Rules.prepare()` hook) adds what the page settles and the record lacks: the
  missing enactments of a law, a veto or a held bill, a sustained veto's return, a law's overrides, an empty record's final
  disposition, each line saying it's from the bill's page. The 618 pages read locally 2026-11-29 changed one record: LD 1223
  now shows "Died On Adjournment"; every other page agrees with the record's stage (2023-24's stage-2 bills: "Died Upon
  Conclusion of the 131st" 203 (carried over to a special session that never met), "Died On Adjournment" 48, "Died
  Between Houses" 42, ONTP reports and failed enactments 9, 14 carried-over bills with no disposition (the Law Library:
  "Carried Over 05/10/24"); 2025-26's: 228, 66 and 6). A trap found doing it: a page's "Governor's Action" can be stale.
  LD 1955 of 2025-26 says "Held by Governor, Jul 8, 2025" because it was held in 2025. It was then back before the
  Legislature, and in 2026 it died on the Special Appropriations Table ("Died On Adjournment"). So a hold makes a pocket veto
  only with "Died Upon Conclusion" (in `page_lines()` and the `died` rule in `decode_bill()`). On GitHub the 618 pages fill
  laws.json over two or three runs inside laws.py's 8 minutes.
- **Committee reports' signers (2026-11-22):** Maine's joint committees report unanimously (the report names no one, and
  the committees' rosters aren't in the data: left out) or in a divided report, whose signers the bill page's "Divided
  Reports" box lists (display_ps.asp?LD=307&snum=132, #sec9: "A - Ought To Pass As Amended", "Senator Mark Lawrence of
  York, Chair", ...; MAJ/MIN for two reports, A, B, C ... for more; "Referred" is a report sending it to another
  committee). robots.txt, re-read 2026-11-22: "User-agent: * / Disallow: /bills/default_ps.asp / Disallow:
  /legis/bills/default_ps.asp / Disallow: /bills/search_ps.asp / Disallow: /legis/bills/search_ps.asp / Disallow:
  /LawMakerWeb / Disallow: /legis/LawMakerWeb" (no crawl delay). `states/me/reports.py` (after laws.py in the LegiScan
  job, at most 6 minutes a run, 1.5 s apart, laws.py's slow-site rules) reads only bills whose latest LegiScan "Reported
  Out:" line has a slash ("OTP-AM/ONTP": 849 of 2025-26, 844 of 2023-24), each once for that report's day (again once a
  day for a month while the page shows no division yet), into data/me/reports.json; the first copy, about 1,700 pages, fills
  in over about ten runs. The page shows only the latest report's division ("Latest Committee Report: Feb 27, 2026; IFW,
  MAJ: ..."; LD 1343 of 2025-26 was divided in May 2025 and again in February 2026; LD 1745 of 2023-24's divided referral
  report is gone once the second committee reported unanimously), so signers are kept only when the page's latest report
  is LegiScan's divided one. `add_reports()` in convert.py adds each as a vote of kind "R" ([house, "R", committee, day,
  signed Ought to Pass (as amended), signed Ought Not to Pass, [[signer, "Ought to Pass as Amended (majority)"], ...]],
  wording with "(majority)", "(minority)" or "(report B)", since two reports can both be "Ought to Pass as Amended" with
  different amendments), shown in History as the committee's report and never counted as votes. The record's house is
  the one the report goes back to (the house that referred the bill, as the "Reported Out" step), so the line reads
  "House Judiciary Committee report"; each signer is matched within the house the page names (Senator / Representative)
  among LegiScan's people of the session: seats ("S:29|Carney") in the current session, "H|Name" in earlier ones. Traps:
  names written shorter than LegiScan's (the page's "Tiffany Roberts" is "Roberts-Lovell": the last word of the name and
  the first name); a last name two members of a house share (2023-24's Anne and Joseph Perry, Rebecca and Sawin Millett;
  2025-26's Boyer, White, Wood: told apart by first name, shown "A. Perry"); a tribal representative LegiScan's people
  lack (Brian Reynolds of the Houlton Band of Maliseet Indians, 2025-26: "H|Reynolds"). Tested on 31 pages (12 of
  2023-24, 19 of 2025-26; 374 signatures, all matched); data_check.py counts unmatched signers, signers named twice on one
  report, and reports dated a day the history has no line on.
- **Referrals the houses argued over (2026-11-23).** "The Senate RECEDED From REFERENCE to the Committee on ..." takes a
  referral back (it was read as one: LD 383 of 2025 looked like Housing and Economic Development's); "REFERENCED to" is a
  referral (LD 383's Senate line to Agriculture); "RECEDED and CONCURRED to REFERENCE to the Committee on X" sends the bill
  to X, where it ends up (it was skipped, so 5 reports of 2023-26 named the committee one house first chose: LD 1116 of
  2023 Housing for Labor and Housing, LD 1942 of 2025 Veterans and Legal Affairs for Taxation). A report goes to the house
  that reads it first, the next line's (37 reports had the other house). A committee's own bill (LD 1982 of 2025, LD 2012
  of 2023) has no referral: its report's committee is the one its co-chairs' other reports that session name, when they
  name only one (`add_reports()`). Found by the data check's "committee reports with no committee".
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** only when the last word on the other house's action is "in NON-CONCURRENCE" on engrossment (`Maine.differs()`): LegiScan marks most passages amended, and about 240 engrossed bills a session that died on the Appropriations Table passed both alike. 51 in 2023-24 (mostly the Senate's end-of-session amendments, S-747 to S-755, "PASSED TO BE ENGROSSED AS AMENDED BY ... Senate Amendment ... in NON-CONCURRENCE"), 0 in 2025-26; enactment in non-concurrence, failures and indefinite postponements aren't counted. Since 2026-12-03 a house that "INSISTED on PASSAGE TO BE ENGROSSED AS AMENDED BY ..." without the words counts too, unless a house holds to a failed engrossment: SD 1908 of 2025-26 (the Senate engrossed it with Committee Amendment "A" as amended, the House insisted on "B", the Senate insisted, and it died) is the 132nd's only one (marked as the House's, the later passage, though the Senate had the last word). Checked 2026-12-03: of 2025-26's 237 other stage-2 bills both houses passed, 207 died on the Appropriations or Study Table (LD 1009, LD 1017, LD 1021 "pending ENACTMENT in NON-CONCURRENCE" after both engrossed it alike, LD 1297) and the rest failed enactment or an engrossment (LD 209, LD 1928, LD 771: the Senate reconsidered and failed its engrossment, then insisted; still shown as passed by the Senate, a separate fault not fixed here).

- **Bills about one place (2026-12-01, states/places.py):** Maine is in `LOOSE_STATES`: "Webster Plantation", "the Kennebunk Sewer District", "the Vassalboro Sanitary District": 9 more of 2023-26, all read.

- **Identical House and Senate bills (measured 2026-12-02; none to pair):** Maine numbers each bill once, as an LD that
  both houses act on (the House or Senate paper number only says where it started), so there are no companion bills.
  LegiScan's `sasts` (same as / similar to) is empty on every saved Maine bill (2023-24 and 2025-26). LDs of the other house with the same title: 1 pair in 2023-24 (LD 1164 / LD 873,
  the COVID-19 diploma program: one enacted, one not) and 2 in 2025-26 (LD 169 / LD 591, LD 1609 / LD 1717), separate
  bills with separate fates. Nothing to pair.
- **The 133rd Legislature's members (2026-12-02):** sworn in December 2 (balance.py's TAKE_OFFICE_EARLY), while Open
  States and LegiScan still listed the 132nd's. contacts.py's `sitting()` writes contacts_2027.json (build_data.py's
  seated() makes it the members in office) from the Legislature's own lists (robots.txt bars only LawMakerWeb and the bill
  search): the House's "active members" export (/house/Home/ExportActiveMembers?format=csv: name, party, district, email,
  phone, post; 87 D, 61 R, 3 I, as states/elected_2026.json) with each member's page from /house/MemberProfiles/List; the
  Senate from the "Senator Email List" (/uploads/visual_edit/senator-email-list-1.xlsx, updated December 2: the 133rd's 35
  senators) placed in districts by the names each district's page (/District1 ... /District35) and the municipality list
  ("Find your State Senator") give: both were still part 132nd on December 2 (District 15's page named Richard
  Bradstreet, the email list Amanda Heath), so a district takes the name on the email list, and a district neither names
  one for (21 and 30 on December 2: Shanna Cox and Sophie Warren are on the email list, not yet on a page) is left out
  until one does. 22 D and 11 R placed. The House lists legal names ("William Tuell", "H. Landry"): a returning member
  keeps the last file's name, LegiScan id and phones (states/seated.py's `merge()`, same seat and last name). No leaders
  until the lists name a Speaker or President (the House export gave Ryan Fecteau "Ex Officio"). Through 2027 the
  Legislature's lists say who sits; build() (Open States and LegiScan) takes over in 2028 or when they fail.
  (2026-12-05) The email list is read from the link on /senate/senators/9536: it moved to senator-email-list-1-1.xlsx (34
  senators: Anne Carney gone, "Sophie.Warrn" corrected, so District 30 now places Sophie Warren), while the old address
  still answers with the December 2 list. The district pages now give each senator only the caucus office's line (State
  House 287-1515 / 287-1505); the home and cell numbers they showed until December 3 are gone, so the contacts audit of
  December 4 saw five senators lose their own phone (Carney, Haggan, Tepler, Pierce, Nangle): the source's change, to be
  accepted (`contacts_accept=me`), not a fault here.
  (2026-12-17) The House's member list (/house/MemberProfiles/List) became a table, "Bouchard, Anthony" with the
  link's class before its href: the name-keyed reading matched no one, and the 60 members new in December lost their page
  links for a run (returning members kept the 2025 file's). `official()` now takes each link by district (the row's
  data-order cell), and `sitting()` keeps a member's page, email and phones from the session file's last copy when a
  read loses them.
- **Photos (2026-12-03):** the House's member list (legislature.maine.gov/house/MemberProfiles, one page, already the
  133rd's) shows each member's photo with the name as its alt and the district: photos.py's `me_house()`, used only for
  the member of that name. 80 of 184 before, 165 after; the rest are mostly senators (14: the Senate's district pages
  still show the 132nd's senators) and a few House members with no photo yet. **2026-12-10:** the senators from the two
  caucuses' sites (www.mainesenate.org, mesenategop.com): 179 of 185; Chad Perkins's address there answers 404.

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** the 2024 bond questions LD 416 (Question 2), LD 912 (3), LD 1156 (4) and LD 86 (Question 5, the former flag, rejected: law without signature with a referendum clause) are marked, from the Secretary of State's final tabulation as kept by the Law Library; the 132nd Legislature sent no bond (the agriculture bond failed the House's two-thirds on 2026-03-31).

**Budget bills (2026-12-03, states/omnibus.py's `STATE["me"]`):** the General Fund budgets are marked "Omnibus bill": the
biennial "Making Unified Appropriations and Allocations from the General Fund ..." (LD 258 of 2023, LD 210 of 2025), its
supplementals (LD 206, LD 2214 of 2023-24; LD 209, LD 2212 of 2025-26) and the baseline budget "Making Certain
Appropriations and Allocations and Changing Certain Provisions of Law Necessary to the Proper Operations of State
Government" (LD 424, LD 609; their "Certain Supplemental" twins LD 423, LD 608 died); not the Highway Fund's (LD 2229).
Bills that became law inside them: Maine's records don't say (no line, no summary names one), so none are marked.
- **Open States' lines (2026-12-14, states/LEGISCAN.md "Open States as a second source"):** history lines LegiScan's copy
  lacks or has late come from Open States' bulk file (data/me/openstates/; the 132nd Legislature is 2025). On the copy of
  2026-11-01: 33 lines on one bill, LD 1223 of 2025-26 (no history at all in LegiScan's copy). Open States' "Signed by
  Governor" lines (969 bills) aren't added: laws.py already gives the signing from the law's page (`forget()` drops
  decode_bill()'s kept lines when the history changes).

**Senators' own phones gone (2026-12-25).** The 133rd Legislature's Senate district pages, and both caucuses' sites
(mainesenate.org, mesenategop.com), list only the caucus offices' lines (Democrats 287-1515, Republicans 287-1505) for
seven senators whose own numbers (some personal cells) they listed until 2026-12-18. The owner accepted the caucus lines
(contacts_accept=me): numbers a legislature takes down aren't restored from old copies.
