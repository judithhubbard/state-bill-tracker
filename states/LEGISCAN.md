# LegiScan states

Moved from CLAUDE.md (2026-11-19). Each state's own notes: states/tn, ok, me, ri, vt/NOTES.md, and the District of Columbia's (a LegiScan state 2026-11-22 to 2026-11-30, now from the Council's own LIMS API; its last LegiScan copy is the fallback: its periods counted as running until June 30 after they end, and a finished period's master list was read once: `AFTER_END`, `catch_up()` in legiscan.py), states/dc/NOTES.md.

- **LegiScan states (2026-11-08): Tennessee, then Oklahoma, Maine, Rhode Island, Vermont.** Their legislatures' sites bar
  automated readers in robots.txt, so `legiscan.py` downloads LegiScan's data (CC BY 4.0; monthly query budget shared and
  counted on GitHub) into data/<st>/legiscan/<session_id>/. Converters read only those files, never the API.
  (Maine's robots.txt, read again 2026-11-19, bars only its search pages and LawMakerWeb: its laws' signing dates and
  chapters, which LegiScan lacks, come from their bill pages, states/me/laws.py; see states/me/NOTES.md.)
  The budget is monthly (the free tier's 10,000 queries, MONTHLY_STOP 9,000; unused queries don't carry over), so a quiet
  month's spare queries (about 8,000 in December 2026) can go to one-time work such as the older years, paced inside that month (the owner, 2026-11-29).
  The budget (reworked 2026-11-13, before the January sessions): every run reads each running session's getMasterList
  (at most every 110 minutes since 2026-11-29, so hourly runs in busy hours read it every other run: 13 a day at most;
  status and last action for every bill, kept as the bill's "ml" in meta.json; `bills()` in legiscan_convert.py adds
  that last action to an older saved copy's history, so stages stay current; checked by cutting every bill's history
  mid-way: all stages matched); getBill only within a daily allowance (`allowance()`: the month's remainder less a
  300 margin, a Sunday reserve and the master lists still to come, over the days left), status changes and major
  actions first, then new bills, then minor changes paced through the day; Sunday's dataset fills in the rest (Vermont's bills, from the Legislature's
  own API since 2026-11-30, wait with the minor changes unless the API shows a roll call LegiScan's copy lacks:
  `own_copy()`, states/vt/NOTES.md). In
  session: ~2,000 a month of master lists, the rest for full records, ending near 8,700 at most. Supplements
  (2026-11-22): getSupplement only for Oklahoma's staff summaries of its laws and vetoed bills (`read_supplements()`,
  `SUPPLEMENTS`, states/ok/summaries.py: each document once, kept for good), after the bills, only when no status change,
  major action or new bill waits, within the paced allowance and counted in it, at most `SUPPLEMENT_DAY` (60) a day and a
  third of the allowance: about 1,900 documents for 2023-26, so about a month; new laws' summaries after each session.
  Since 2026-12-02 (the owner: "What it does" for every bill), Oklahoma's other bills' staff summaries come after the laws'
  and vetoes' (about 4,850 documents for 2023-26, shells left out: at 60 a day about three months more, the newest
  Legislature first; states/ok/NOTES.md). A session that
  hasn't opened (`OPENS`, `begun()`) never marks a state incomplete, nor (2026-12-01) one that has opened while an earlier
  session's dataset is saved (`holds_back()`, states/window.py's `opening()`): its dataset may not be readable for weeks,
  and the earlier session stays the main page until the new one has bills. OPENS was checked on 2026-12-01 against each
  constitution or statute (sources in its comments; Maine's second-session rule corrected to "the first Wednesday after
  the first Tuesday of January"; 2027: TN Jan 12, OK Feb 1, ME Dec 2, 2026, RI Jan 5, VT Jan 6, DC Jan 2). The next Legislature's session (2026-11-22) is
  read as soon as LegiScan lists it (`wanted()`: starting no later than next year), its master list once a day until it
  opens (`MASTERLIST_BEFORE`), and `folders()` shows a session starting this year or later with any bills (older ones
  need 100); Oklahoma's even-year folder replaces the odd year's only once it has as many bills. `python3 legiscan.py --dry-run [--today=DATE]
  tn ok me ri vt` prints what a run would request, without queries.
  `states/legiscan_convert.py` holds everything shared: `folders()` (regular sessions, keyed by first year), `people()`,
  `person_house()` (from the district "SD-028": LegiScan's `role` is sometimes stale), `load_session(Rules, session)` and
  `link_earlier()`. A state subclasses `Rules` and sets `data_dir`, `include()` (bill / amendment / None), `decode()` (each
  history line -> steps in the shared vocabulary in the module's `KINDS`: refer, report, subreport, held, commfail, floor,
  pass, fail, reconsider, concur, ccr, enrolled, sent, unsent, signed, nosign, veto, override, chapter, replaced ...),
  `committee_vote()`/`floor_vote()` (which roll calls are committee votes and which floor ones can be the bill's own),
  `group()` (companion bills as one record), `title()`/`summary()`/`what()`, `topics()`, `narrow()`, `seat()`,
  `earlier_key()`, `gates` (committees that schedule floor votes). Stages come from the steps, each house's location kept
  apart; "passed both houses" needs one version passed by both (unamended by the second, or agreed to), a conference
  report adopted by both, or enrollment; a reconsidered passage doesn't count. A stage-2 record with one version both
  houses passed, the later passage amended and no concurrence since, carries the shared `differ` (that house, or the
  house whose concurrence "with proposal of amendment" came after it, Vermont) and `conf` (a line naming a conference
  or conferees since) (2026-11-29, `work_out()`); `Rules.differs(after)` can ask for more (Maine: "in NON-CONCURRENCE"
  on engrossment). Floor roll calls are tied to a passage or
  concurrence step of the same day and house with a tally within 5 votes (the history's tally is the journal's; the roll
  call's own totals are kept), committee roll calls to a committee step that day: LegiScan attaches some roll calls to the
  wrong bill (TN SB 5 of 2025 carries another bill's House votes). LegiScan's `status` is only checked against
  (`python3 states/<st>/convert.py` prints `Rules.checks`): Tennessee's two vetoes of 2025-26 are "Enrolled" there. Each
  state's how.html credits LegiScan with links (the license requires it), and `textLinks` links each bill's LegiScan page.
  Contacts: Open States' current list says who holds each seat (party, email), LegiScan's person records give ids (the roll
  calls'), phones and offices. LegiScan has no committee members or chairs.
- **Alabama's fallback (prepared 2026-12-03, OFF):** if the owner switches it on (states/al/profile.py's `SOURCE =
  "legiscan"`), every run of this job adds Alabama by itself (`SWITCHED`, `active()`): its 2026 dataset once (for
  `states/al/legiscan_source.py --compare 2026` against the official copy) and 2027 on as running sessions, in
  data/legiscan/al/<session_id>/ (`OWN_FOLDER`: inside this job's saved copy, so its paths and cache don't change),
  getBill only for House and Senate bills (`WANT_BILL`), getRollCall only for votes on the bill (`SKIP_ROLLCALL`), 2026
  counted as over 10 days after its last day (`_al_over()`). It isn't a Rules converter: legiscan_source.py turns the
  files into ALISON's shape and states/al/convert.py reads them. Cost about 1,500 queries a month in session
  (March-June 2027), 300-450 in January-February, about 35 otherwise, out of the shared 9,000; the details, what LegiScan's
  copy lacks and the check before trusting it: states/al/NOTES.md, "LegiScan as a fallback".
- **Committee agendas (2026-11-22):** `agendas(R, session)` reads each saved bill's `calendar` (LegiScan's hearings for it:
  date, time, room, description), so it costs no queries. The committee comes from the description (`hearing_name()`:
  "Senate Education 2ND REVISED Hearing" -> "Senate Education"; floor sessions left out), else `Rules.hearing_committee()`
  (Maine's say only "Hearing"). Only the latest revision of a committee's agenda for a day is kept. How fresh it is depends
  on when each bill's full record is next read (the getBill allowance above): a newly posted hearing changes the bill's
  change_hash, so it is read as a minor change, paced through the day. Tennessee's House hearings are missing from LegiScan
  after January 2026.
  The bill histories as a second source (2026-11-22): `Rules.history_meetings(b)` gives (standing, dropped, named), from
  the history: meetings the bill is set for that nothing later undid, added where the calendar has none (with the time
  another bill's calendar gives that meeting, else the day alone); meetings the history says it was taken off, dropped
  from the calendar's entries (LegiScan's calendar keeps postponed and canceled hearings); and every committee the
  history ever set it for on each day, so a calendar entry that day naming another committee is left out (LegiScan
  mislabels some). `Rules.agenda_name()` gives both sources one spelling. Tennessee uses all three (its histories carry
  every placement, "Placed on s/c cal Cities & Counties Subcommittee for 3/18/2026", which fills in the missing House
  hearings), Rhode Island the second ("Meeting postponed (04/22/2025)"). Oklahoma, Maine and Vermont have nothing to add:
  their histories name no upcoming committee meetings (Oklahoma's and Vermont's calendar lines are floor calendars, "Direct
  to Calendar", "Entered on Notice Calendar"; Maine's "Work Session Held" is after the fact).
- **Roll calls' results (2026-11-23):** LegiScan's `passed` is kept where the tally says otherwise (vote[7]): a
  committee needs a majority of its members (Tennessee's Senate Judiciary 4-3 on SB 1044 of 2023, "Failed in Senate Judiciary
  Committee", read "Approved by"), and a vote to reconsider isn't one on the bill.
- **The "updated" time (2026-11-23):** `fetched()` gives the newest bill's read time in the state's own time zone (each
  converter's `timezone = P.TIMEZONE`; the District's passes it), as every other state's stamp and build_data.py's
  `last_checked()`. It was UTC, so the pages' "updated" time ran four to six hours ahead (the site check: "DC: 'updated'
  time 2026-11-23 12:48 is in the future"; it was 7:48 a.m. Eastern).
- **Old bill texts, December 2026 only (2026-11-29, the owner: December's queries are spare and don't carry over):**
  `read_old_texts()` in legiscan.py, after the bills and supplements, reads Oklahoma's light-history long titles
  (states/ok/light_texts.py, states/ok/NOTES.md): getMasterList once per old session, then getBill + getBillText a bill,
  laws first, within the day's paced allowance and counted in it, only while the month is `OLD_TEXT_MONTH` ("2026-12")
  and under `OLD_TEXT_TOTAL` (20,000) in all (usage.json's "oldTexts"). January's budget is untouched. Rhode Island's
  older years need none: their explanations come from webserver.rilegislature.gov (states/ri/NOTES.md).
- **Light history for other states (2026-11-30):** `states/legiscan_records.py` reads finished sessions' datasets for the
  states whose own sources lack 2015-16 (and TX 2017, AR 2017-18, FL 2017, WV 2017, VA 2022): one getDataset a session
  through states/legiscan_light.py (kept zips, taken.json), no master lists or single bills; 53 queries in all, run once
  on the owner's computer (states/LIGHT.md, "2015-16 from LegiScan").
- **Committee motions against the bill (2026-12-06; legiscan_convert.py's `committee_did()`).** Tennessee's "Def. to Summer
  Study in ..." and "Action Def. in s/c ... to 3/18/2026", Oklahoma's "DO NOT PASS" carried with their yeas, which aren't
  for the bill: vote[7] "H" and their words ("Sent to summer study by the ...", "Put off to a later meeting by the ...",
  "The ... Committee recommended it not pass"). "Failed in ..." is "F" whatever LegiScan's passed flag says.
- **Companions' votes (2026-12-06).** A record's roll calls of its companion bill name it in History ("SB 26: Approved by
  ..."; vote[9], `votes(bs, steps, lead)`): Tennessee's 640 to 1,760 a session, Rhode Island's 150 to 290.
- **Datasets never asked for twice (2026-12-09; `may_take()` in legiscan.py, test/legiscan_datasets_check.py).** LegiScan
  suspended the key's dataset downloads three times for "excessive downloads of unchanged datasets, same session_id +
  dataset_hash", each time longer: 2026-11-28 (Maine's older years taken twice from the owner's computer), 2026-12-01 to
  12-02 21:28 UTC (light-history.yml `--partof dc`, run 46747487734, took the District's 1155, 1434, 1657 and 1822 again,
  first taken on 2026-11-24) and 2026-12-03 to 12-11 20:03 UTC (light-history.yml `--overrides`, runs 47191693530 and
  47191704716, took Tennessee's 1113 and Oklahoma's 1109, 1171, 1260 again). The first downloads, on 2026-11-24, had left
  no record: zips and taken.json were kept only from 2026-11-28, in a per-state Actions cache that `--overrides` runs for
  TN, OK and VT didn't have, so their `fetch()` downloaded again. The download job itself took only 3 datasets from
  2026-11-25 to 12-09 (each a new hash), but from 2026-12-07 05:02 UTC its every run asked for Tennessee's new 2027-28
  dataset, was refused, and the refusal (a `Stop`) ended the run before any master list or bill: TN, OK, ME, RI and VT got
  no LegiScan updates from then until this fix (35 runs; the month's count stood at 1,572 to 1,605).
  Now every getDataset goes through `may_take()`, which reads every record of datasets taken: states/legiscan_taken/*.json
  in git (2026-12-09-rebuilt.json: the owner's computer's taken.json and the downloads found in light-history.yml's logs;
  each light run writes its own run-<id>.json and pushes it right after a download, and its last step commits it again),
  data/legiscan/taken.json in the download job's saved copy (started from its sessions' meta.json hashes; with no saved
  copy at all, only datasets made after that day are taken), and the light workflow's old taken.json. A dataset already
  recorded (same hash, or for log-rebuilt entries a dataset_date not newer) is never asked for; one session at most every
  6 days; 6 a run, 24 in 7 days; one asked for without a dataset back (not readable yet, or a failure) again only a day
  later; getDataset is never retried. A refusal stops datasets for the rest of the run (master lists and bills go on, the
  last copy stays) and records `paused_until` (LegiScan's "lift at" time plus 12 hours, else a week); every later run
  obeys it. The current pause is recorded to 2026-12-12 08:03 UTC.
