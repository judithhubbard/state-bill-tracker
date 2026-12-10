# Illinois

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Illinois (started 2026-10-30):** `python3 states/il/fetch.py` downloads each bill's status XML from the General
  Assembly's public file repository, https://ftp.ilga.gov/ (see the il-data-sources memory: www.ilga.gov turns automated
  requests away and points to it), only files whose listing date changed; plus each General Assembly's member and
  committee XML, from which `states/il/contacts.py` builds the contacts (no web pages). Both servers omit an
  intermediate certificate: `ca_bundle()` adds Sectigo's to a copy of the system's (data/il/ca.pem); verification
  stays on. Sessions are General Assemblies (`assembly_of()`: 2025 -> 104). `states/il/convert.py` reads the plain-English
  actions: every bill starts in the House Rules or Senate Assignments Committee (the gatekeepers: `committeeNext` and
  `chairAsks` word their asks), "Assigned to X Committee" is the real referral, "Rule 19(a) / Re-referred to Rules" is
  "held"; amendments' own referrals aren't the bill's. Sponsor lists join the chief sponsors with hyphens
  (`split_sponsors()` splits them against that Assembly's members). Votes are tallies only (no roll calls in the
  repository). An amendatory veto is "passed both houses" until both houses accept it. "What it does" is the
  synopsis of the last amendment that rewrote the bill ("Replaces everything after the enacting clause"; more than half
  the laws), else of the bill as filed, then each later adopted amendment's; a later amendment that replaced the text
  and put it back with changes ("Reinserts the provisions of the engrossed bill with the following changes") leads,
  "As changed by ...", with the earlier versions after it (2026-12-09, HB 3773 of 2023) (`synopsis()` in convert.py; the file's
  synopsis block also holds fiscal notes and veto messages, left out). About 30% of bills are shells ("Makes a technical
  change", $2 appropriations; `is_shell()`), which the House Executive Committee approves in bulk: decided 2026-10-30,
  the statistics and legislators' numbers (profiles, history, networks) leave out shells never rewritten
  (`without_shells()` in build_data.py, `outcomes()`, and `b.shell` in `netData()`/`whoData()`; the Speaker "sponsored"
  883 bills with them, 15 without), each Statistics
  note says so (`shellsOut()`), the list tags them "Shell bill" with a tip (`SHELL_TIP`), and they get no odds line. An
  amendment that "Reinserts the provisions of the introduced bill" is a change, not a rewrite. Rules and Assignments are `STATE.gates`: no New York
  "got as far as Rules" line, and a bill waiting there says the leader controls it; `STATE.commIntro` words the How
  tab's Committees points. "Where you live" lists cities, villages and counties from the Census Bureau's 2024 district relationship
  files (`states/il/towns.py`, run once; no key needed; works for any state). Bill links go to the repository's
  status pages and texts.
- **Veto messages (2026-11-22):** the repository keeps the governor's message on each vetoed bill in the bill's folder:
  /Legislation/104/HB/10400HB2682gms.htm ("gms", a Word page in Windows-1252), for total, amendatory and item/reduction
  vetoes alike (an earlier survey thought total vetoes had none). fetch.py's `veto_messages()` asks for it for each status
  file whose actions say "Governor Vetoed", "Governor Amendatory Veto" or "Governor Item/Reduction Veto", one request
  every 10 seconds (robots.txt's Crawl-delay), once, into data/il/<GA>/vetoes/HB2682.htm; a 404 is asked again a week
  later (vetoes/missing.json). An amendatory veto's letter says "return", not "veto": a saved page only has to be a letter
  ("General Assembly"). `veto_message()` in convert.py keeps the paragraphs between the salutation ("... General
  Assembly:") and "Sincerely," (they name the bill: "I veto House Bill 2682 of the 104th General Assembly"), kind
  "conditional" for an amendatory veto (the page's New Jersey wording: sent back with changes; signed after both houses
  accepted them; or not accepted in time), "line-item" for an item/reduction veto, and a total veto overridden shows
  "Became law over Governor Pritzker's veto" (HB 684 of 2021). Before: no veto messages. After (2026-11-22): 21, every
  bill with a governor's veto action in 2021-26 (102nd: 8, 103rd: 8, 104th: 5), all 12 vetoes that stood among them.
- **Committee agendas (2026-11-22):** the repository has no hearing schedules (folders: Committees, ILCS, JCAR,
  Legislation, Members, Public Acts) and www.ilga.gov, which has them, turns automated requests away (not fetched). But
  each bill's status file names the hearings it's posted for, `<committeehearing>`: "Judiciary - Criminal Committee
  Hearing Apr 17 2026 10:30AM Capitol Building Room 114 Springfield, IL", "Transportation: Vehicles & Safety Hearing ..."
  for a subcommittee, a red "** Canceled **" once called off, " - House Floor Amendment 2" for a hearing on an amendment.
  `agendas()` in states/il/convert.py reads them from the files fetch.py already downloads (no new requests): canceled and
  amendment hearings left out, the house from the bill's last "Assigned to <that committee>" action ("House Judiciary -
  Criminal"). The files are synchronized nightly, so a hearing appears the day after it's posted. Tested on what the files
  hold between sessions: HB 5598 of 2021-22 ("House Health Care Availability & Accessibility", 2022-03-31T09:00:00, with
  the date set back) and the 48 canceled 2026 hearings (all parse; each names a committee the bill was assigned to).
  Untested in session: Senate hearings' wording, and whether a hearing stays in the file after it's held (the date
  filter drops it either way).
- **Contacts: emails and page links from Open States (the owner's decision 2026-11-22, as for Pennsylvania):** the file
  repository's member files (ftp.ilga.gov/Members/ and each GA's folder) have names, parties, districts, Capitol and
  district addresses and phones, and nothing else: no email, no member id to build a page address from. So fetch.py's
  `people()` downloads Open States' public-domain file (data.openstates.org/people/current/il.csv, to
  data/il/openstates_people.csv; a failed or odd answer keeps the last copy), and contacts.py's `add_open_states()` takes
  each member's email and the address of their page on ilga.gov (the "https://www.ilga.gov/House/Members/Details/3358"
  form among the record's links), matched by house and district and a shared part of the last name (Open States' "Mike
  Simmons-Gessesse" is the files' "Mike Simmons"; a seat filled since gets neither). The ilga.gov pages are only linked,
  never read: ilga.gov asks programs to use the file repository. "About this data" names Open States. On 2026-11-22:
  before, 0 of 177 with an email or page; after, 174 emails (Faraci, Hills and Preston have none in Open States; a few
  addresses are personal ones, e.g. Simmons's gmail.com, as Open States lists them) and 177 pages. Illinois is no longer
  in data_check.py's `CONTACT_GAPS`. Open States' file also has photos (cdn.ilga.gov) not used yet.
  **Offices (2026-12-02, the contacts audit):** all 177 had no office, though the member files give each member's
  Springfield office (CapitolAddress: "208 Capitol Building", "Stratton Office Building, Section A, Office E");
  contacts.py's `people_of()` now writes it ("..., Springfield, IL 62706"). No office: 177 -> 0. (The to-do's "177
  with no email, page or office" was a stale local copy of October 30; GitHub's had emails and pages already.)
- **The next General Assembly (2026-11-22):** members prefile bills from early December (1,081 of the 104th's were "Prefiled with Clerk" on 2024-12-02); fetch.py asks for the next Assembly's BillStatus folder every run (`main()`: up to `CURRENT + 2`; /Legislation/105/ answered 404 on 2026-11-22) and reads it as soon as it's listed, so the 105th shows as an upcoming session from its first prefiled bills. Its member and committee lists come later: until both member lists are on file, `contacts_session()` keeps refreshing the 104th's contacts (contacts.py couldn't read lists that aren't there), and a missing committee list reads as none.
- **"What it does" left as written (2026-11-23):** 78% of the LRB synopses open with the law they amend ("Amends the School
  Code.") and the next sentence says what the bill does ("Provides ...", "Requires ...", "Makes a technical change ...").
  Not reordered: the line is short, names the law changed, and in 952 of 2025-26's synopses each "Amends ..." heads its own
  part ("Amends the A Act. Provides ... Also amends the B Act. ..."), which moving the first would break.
- **Crawl-delay obeyed (2026-11-24):** ftp.ilga.gov's robots.txt asks every program for 10 seconds between requests
  ("User-agent: *  Crawl-delay: 10"); the bill status files had been read six at a time. fetch.py now makes one request
  every 10 seconds (`pace()`, for listings, files, member lists and veto messages), the most recently changed bills first,
  and stops 12 minutes before the step's limit (`FETCH_MINUTES`, 110 in .github/states.json); what's left comes next run.
  What that costs, measured from 2023's and 2025's histories (bills with an action that day, each a changed file): a
  typical session day (about 200) takes about 35 minutes; the busiest days (1,500-3,000, at the deadlines) take 4-8 hours,
  so on those days the last bills to change reach the site a few hours late. Illinois moves to the slow lane on its own
  when its runs are long.
- **The General Assembly's answer (2026-11-24, its Webmaster, to the owner's request for roll calls and a faster rate):**
  "We provide legislation data through our FTP site located at http://ftp.ilga.gov ... Please use the FTP site as your
  source for accessing the information. The data refreshes once every 24 hours, and this frequency will need to meet your
  requirements, as we're unable at this time to accommodate more frequent or real-time access when using automated
  processes." So: no faster rate, no reading www.ilga.gov's vote pages (votes stay tallies only), and once a day. The
  repository's files are rewritten around 11 PM to midnight Illinois time (the listing's dates): fetch.py makes no request
  after a run that read everything (data/il/done_at) until 1 AM Illinois time, then reads that night's changes, carrying on
  over later runs when they don't fit in one (one request every 10 seconds, as before).
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** after the last passage the bill is on the first house's concurrence calendar ("Placed on Calendar Order of Concurrence Senate Amendment(s) 1", "Secretary's Desk - Concurrence House Amendment(s) 2", the "Non-Concurrence" forms too) with no "House Concurs"/"Senate Concurs" since; or, when the session ended first, the second house adopted an amendment of its own after the first passed it ("House Floor Amendment No. 1 Adopted", SB 2364 of 2021-22). `conf` from "Conference Committee" or "Refuses to Recede" lines (none in 2021-26). 32 in 2021-22, 26 in 2023-24, 34 in 2025-26; HB 3005 of 2025 ("House Concurs" 81-25 on 2025-10-30, then the sponsor's "Motion Filed To Reconsider the Vote on Motion", still pending) is left unmarked on purpose (2026-11-30): the House agreed to the Senate's version, so it isn't two versions; the pending motion holds the concurrence from taking effect (the bill isn't enrolled), so it isn't passed both houses either. Revisit if the motion is decided. Checked from the files (ilga.gov bars robots): HB 2521, HB 3356 and HB 2783 of 2025.
- **Identical House and Senate bills as one record (2026-12-01, the owner approved):** members often file the same bill in
  both houses, and the status files name no companion (no field, no action line; the only cross-house lines are "Substitute
  House Sponsorship Request" filings). `twins()` in convert.py: states/twins.py's `same_words()` on the short title (the
  catchline, "DCFS-LUGGAGE FOR FOSTER KIDS"): one House and one Senate bill of one kind, the only two with that title,
  introduced within 60 days; refused (`same()`) unless their Legislative Reference Bureau synopses as filed are the same word
  for word (spacing, punctuation and the bill's own number aside), and unless neither was rewritten by an amendment
  ("Replaces everything after the enacting clause": of 165 same-synopsis pairs with a rewrite in 2023-26, about half became
  other bills, SB 2412 of 2023 a DCFS bill made an Election Code bill, HB 1697 of 2025 9-1-1 CPR training made the
  Prescription Drug Affordability Act) or both now read the same (5). Placeholders never pair (`placeholder()`): shells
  (`is_shell()`), "-TECH" bills and those that "Contain only a short title provision" (HB 3167 / SB 2438 of 2023, not caught
  by is_shell()), and appropriations naming no amount ("$FY25 SUPPLEMENTAL": "Makes appropriations for the ordinary and
  contingent expenses."; "$FY26 CAP"), the budget's vehicles. Agency budget bills filed in both houses with the same amounts
  ($FY27 EIU OCE, HB 5685 / SB 4147) do pair. A bill amended without a rewrite stays paired; the one that got further leads.
  Same-title pairs within 60 days: 689 of 2023-24 and 973 of 2025-26; same filed synopsis 572 and 861; paired 493 of 2021-22,
  488 of 2023-24, 749 of 2025-26 (refused 160/181/199, other times 58/62/78). Three pairs of 2021-22 both became law
  (HB 3798 / SB 1771, SB 1624 / HB 3218, SB 2290 / HB 1855: two Public Acts each, "twinLaws"); none reached the governor with
  different results. Read 50 fresh pairs (25 per session, against both synopses, sponsors and status): 50 the same proposal.
  data_check: laws, vetoes and "passed both houses but not sent" unchanged (2021's 1,141 laws + 3 twice = 1,144 Public Acts);
  two merged records show both passages, each house its own bill, at stage 2 (SB 1826 / HB 2860 of 2023, SB 3352 / HB 4891
  of 2025; the LOOK line "at stage 2 with both houses' passage"); two "unlike" pairs (HB 3940 / SB 326, HB 4875 / SB 3325 of
  2023: the law's synopsis grew with its amendments). The light history (2015-20) isn't paired: its files keep 600-character
  summaries and no filed synopsis.
- **Bills rewritten onto another subject (2026-12-09; states/rewrites.py, convert.py's `rewrite_of()`, docs/features.md):**
  the synopsis of the version the first house passed (as filed, or its own last everything-replacing amendment adopted
  before the passage; not one that "Reinserts the provisions") against each later amendment of the other house that
  "Replaces everything after the enacting clause": no Act in common (a part of a code counts as its code: "the Educator
  Licensure Article of the School Code"), under a fifth of their words shared, and none of the earlier Acts in the synopsis
  now. Not marked: an amendment that empties the bill into a shell ("Makes a technical change", 28 of the 104th), or a
  placeholder passed to be filled ($2 appropriations, "-TECH" shells: none passed one house in the 104th). 110 in the 102nd,
  64 in the 103rd, 64 in the 104th (47 laws), e.g. SB 1950 (Sanitary Food Preparation Act, Senate 54-1 -> End-of-Life
  Options Act, House Floor Amendment No. 2, PA 104-0441), SB 3222 (Public Utilities Act streaming ad volume -> Illinois Hemp
  Act), HB 3374 (coal resources law -> Bond Authorization Act), SB 2008 (Grocery Initiative Act -> Statewide Innovation
  Development and Economy Act), SB 3496 (Nurse Practice Act -> Prescription Drug Affordability Board). The committee is
  named for a committee amendment ("Adopted in Executive Committee"); a floor amendment's is "". Topics from the committees
  from the rewrite on and the synopsis, not the short description. **Title (2026-12-09, the owner):** the files' short
  description is the bill's as filed and never changes (SB 1950 read "Sanitary Food Preparation"), so a rewritten bill's
  title is its new subject from the synopsis now (`new_title()`: the Act its lead sentence creates or says it may be
  referred to as, else the Act it amends when it amends one or two: "End-of-Life Options for Terminally Ill Patients Act",
  SB 3222 "Illinois Hemp Act"). A bill about several things (three Acts or more amended, no lead Act; or a "-VARIOUS" or
  "OMNIBUS" short title) keeps its short title: HB 2755 of 2025, "Revenue-Various", had read "American Hostage Tax
  Liability Postponement Act", the fourth Act its synopsis named. 47 of the 104th's 64 rewritten bills take a new title
  (39 of 64 in the 103rd, 80 of 110 in the 102nd); one Act amended can be a broad code ("Property Tax Code", "Illinois
  Insurance Code"), accurate but general;
  the short title is the rewrite's sixth field, searched, and said in "More about the rewrite" ("Its official short title
  is still “Sanitary Food Preparation.”").

- **The money step (2026-12-03, notes/todo.md item 19(a); states/il/money.py, tracker.html's moneyAhead() and
  fundStep()):** the rules (ilga.gov bars robots; read in FindLaw's copies): the governor's budget the third Wednesday in
  February (15 ILCS 20/50-5(a)); a bill passed after May 31 can't take effect before the next June 1 unless three-fifths of
  each house vote for an earlier date (Ill. Const. art. IV, sec. 10); the Fiscal Note Act (25 ILCS 50/1): a bill that
  changes state or local spending or revenue needs a note before second reading in its first house. Measured on 2021-22
  and 2023-24 (budget bills and shells left out): appropriation bills, whose short title starts with "$": 917, 6 became
  law (mostly the budget vehicles themselves); bills sent to an appropriations committee: House 621, 45 laws; Senate 422,
  18; bills with a fiscal note requested: 113, 40 laws. Lines: "It's an appropriation bill ⓘ. Of appropriation bills in
  2021–24, almost none became law on their own." (the May 31 rule in the tip), or for a bill in an appropriations
  committee "Of bills sent to the Senate's appropriations committees in 2021–24, almost none became law ⓘ." (House: "1 in
  10"); for other bills, a fiscal note requested and not withdrawn or ruled inapplicable: "A fiscal note on its cost was
  requested Mar 12, 2025; none has been filed yet ⓘ." (or "and filed Apr 2, 2025"; money.py's `fiscal_note()`). Asks
  (`STATE.fundCal`): the governor until the budget address (`govDue`), then your legislators and, in each house, the chair
  of the appropriations committee the bill was sent to (moneyAhead()'s `comms`, from the bill's referrals: "House
  Appropriations-Health and Human Services Committee", `STATE.moneyName`); a bill sent to none asks the Senate
  Appropriations chair, and in the House the Speaker (`fundCal.chairNamed`: the House has six appropriations committees and
  no main one; its budget is negotiated by the leaders). (Until 2026-12-03 every House ask went to the Speaker and Senate
  subcommittee bills to the Appropriations chair: contacts' committee names didn't match, below.) With the last budgets' days (money.py's `budget()`: the last house's
  vote on a "$" bill whose history says "Passed Both Houses" between April and June: May 31, 2021; April 9, 2022; May 27,
  2023; May 29, 2024; May 31, 2025; June 1, 2026); none about a budget proposed after this General Assembly ends
  (`withinSession`).
- **Committee names in contacts (2026-12-03, notes/todo.md item 19(a)):** the committee files (ftp.ilga.gov/Committees/
  <GA>HouseCommitteeMembers.xml; the folder holds nothing else) shorten names to about 36 characters ("Approp-Health and
  Human Services", "Elem Sec Ed: Adm., Lic. & Charter", "Trans: Regulation, Roads & Bridges", "Police & Fire
  Committee"), and their codes ("HAPH") appear nowhere in the bill files, so a bill's committee ("Assigned to
  Appropriations-Health and Human Services Committee") found no chair or members. contacts.py's `record_names()` reads
  each house's committee names from the bills' own "Assigned to" actions (this Assembly's files, then the two before for
  committees no bill has gone to yet; the newest spelling wins: the 103rd's "Transportation: Regulations, ..."), and
  `full_name()` gives each listed committee the records' name it shortens (each word the start of the next full word, in
  order, "and" skippable, the rest cut off; unique, never a name another listed committee has as its own), keeping the
  list's own as `listed`. 19 renamed (10 appropriations committees). Measured on GitHub's copy of 2025-26: bills waiting in
  a committee other than Rules or Assignments with the chair row: 25 of 93 -> 93 of 93; committees the records name that
  contacts didn't have: 18 of 76 (882 referrals) -> 0. The funding asks, checked with the page's date set to March 16,
  2026: HB 1101 asks the House Appropriations-Higher Education chair (Rep. La Shawn Ford), HB 1541 (no House
  appropriations committee) the Speaker, SB 64 (waiting in Senate Appropriations- Health and Human Services) its chair,
  Sen. Omar Aquino, once, under "To pass it" (before: no chair row at all).
- **What changed since it was introduced (2026-12-05; notes/version-diffs.md section 7; states/il/version_diff.py,
  version_diffs.py, the shared states/version_common.py):** the repository keeps each bill's texts in
  /Legislation/<GA>/<HB|SB>/: as introduced (10400HB1697.htm), engrossed ("eng", as the first house passed it), enrolled
  ("enr", as both houses passed it) and every amendment ("ham001" House Amendment No. 1, "sam002" Senate No. 2; the number
  is the one in "House Committee Amendment No. 1"), Word-made pages with one row per printed line, new law underlined and
  deleted law struck (no marks against the version before, so the versions are compared word by word, as Texas's). The 2025-26
  folders on 2026-12-05: HB 5,847 introduced, 792 engrossed, 484 enrolled, 1,263 House and 412 Senate amendments (SB
  similar). Which amendments were adopted, and when, comes from the status files ("House Committee Amendment No. 1
  Adopted ..."; their synopses are in the synopsis block), so only what's needed is read: for a bill with an adopted
  amendment, the introduced text; the engrossed text if the first house amended it, the enrolled one if the second did;
  and before a bill passes (or before both houses agree), the last adopted amendment when it "replaces everything after the
  enacting clause" (its quoted text is the whole bill; codes "HC1", "SF2"). An amendment of instructions ("on page 3, line
  7, by replacing ...") isn't a text: a bill whose only later version would be one has no record yet. Each step is led by the
  Legislative Reference Bureau's synopses of the amendments it took in (from the last one that replaced everything; their
  stock opening "Replaces everything after the enacting clause. Reinserts the provisions of the introduced bill with the
  following changes." left out), labelled "From the Legislative Reference Bureau's synopsis of House Committee Amendment
  No. 1."; the effective date's line stays ("Now takes effect on January 1, 2026, with exceptions (was: on the usual date,
  most often the January 1 after it passes)": a bill with no date takes effect on the Effective Date of Laws Act's, 5 ILCS
  75/1). Sections are named by their opening ("section 6.11 of the State Employees Group Insurance Act of 1971", "adds
  section 5.1030 to the State Finance Act", a new Act's sections by their heading), law sections inside by their "Sec."
  heading. Read on GitHub only, by fetch.py, at robots.txt's 10 seconds a request like everything else, at most
  `VD_MINUTES` (40) a run, laws first; what's left keeps the next runs asking (fetch.py's LEFT, so data/il/done_at waits).
  The folder listings (two requests, about 1 MB each) are read on a first copy and again when a status file calls for a
  version they don't list (at most every 20 hours). Planned from the status files of 2026-10-30 and the listings of
  2026-12-05: 980 bills with an adopted amendment and a later text (I+E 599, I+E+F 184, I+amendment 96, I+F 76,
  I+E+amendment 25), 2,169 files, 307 MB; 12 bills over 3 MB (the budget and its implementation bills: HB 111, HB 1075,
  HB 2949 ...) aren't compared (`MAX_BYTES`). First copy: about 6 hours of requests, so about 10 runs (about a day) at 40
  minutes a run; Illinois sits in the slow lane meanwhile. The 2023-24 session isn't read (FIRST = 2025, as Texas): it
  leaves the site's fold in January 2027, when 2025-26 becomes the session before. Kept in the Actions cache:
  data/il/104/version_texts.json.gz, version_listing.json, data/il/version_diffs_2025.json.gz (state_hash.py leaves the
  texts and listings out of the build's key: the build reads only the records). The profile names the versions ("As the
  House passed it", "As both houses passed it", "Senate Floor Amendment 2"; `vdNames()`) and links each to its file
  (`versionUrl()`). Read here on 8 bills (14 files fetched by hand, 10 seconds apart): HB 1697 (a 9-1-1 CPR bill rewritten in
  the Senate into the Prescription Drug Affordability Act: "Largely rewritten in the Senate, May 31, 2025"), HB 1611 (a
  committee amendment that replaced everything: adds the act's name, changes two definitions), HB 4242, HB 3663, HB 3300.
  differ_level.py now reads Illinois's records too (how different the two houses' versions are). After the coordinator's
  review of the screenshots (2026-12-05): each version is compared as the law would read with it, the struck current law
  left out and the underline not kept (before, a word a version changed read "Maintains maintains [Maintains]" and an
  underlined period "justified. justified."), so Illinois's passages have no [brackets] and no bracket footer; an amending
  clause the amendment itself changed ("... amended by changing Section 7 and by adding Section 9.45 as follows: (110 ILCS
  205/7)") is left out of the passage (version_common's `clause_changed()`), and a law section with no heading is named by
  its number ("In § 7."), not by its first words cut mid-name.


## Speaking up at a hearing (2026-12-03)

**The owner's decision (2026-12-03): "yes"** — read www.ilga.gov's committee hearing pages for posted upcoming hearings
only (each once), at robots.txt's 10-second crawl delay, from GitHub, for each hearing's id (the "Create Witness Slip"
link); stop at the first refusal or block, keep what was read, never work around one. **Result: blocked at the first
request.** On 2026-12-03 www.ilga.gov answered https://www.ilga.gov/robots.txt itself (with our User-Agent,
"statebilltracker.org ...") with 403 and an "Access Denied ... Automated Request Blocked" page: "Automated systems should
retrieve files from the repository rather than scraping ILGA.gov." So nothing was built and nothing more was asked; the
witness slip row stays off for Illinois. The way forward is the owner's: ask the webmaster (who answered on 2026-11-24)
whether the repository could carry hearing ids, or for permission to read the hearing pages.

Earlier note: witness slips are made from ilga.gov/{House|Senate}/hearings/details/{committeeId}/{hearingId}, and those ids are only on www.ilga.gov's committee pages (/House/Committees, /House/Committees/Hearings/<id>: robots.txt allows them, Crawl-delay 10; /api barred), not on ftp.ilga.gov. www.ilga.gov answered 200 to a few requests on 2026-12-03, against the note that it turns automated requests away: the owner's call.

**Wired from Open States (2026-12-03, the owner's request):** Open States' events API lists Illinois's upcoming
committee hearings, each with its source, the hearing's page on www.ilga.gov
(https://ilga.gov/Senate/hearings/details/3071/23239: committee id 3071, hearing id 23239). So the hearing ids come
from Open States, never from www.ilga.gov: www.ilga.gov turns programs away and the webmaster asked us (2026-11-24) to
use only the file repository, which has no hearings. **If the webmaster later adds hearings (with their ids) to
ftp.ilga.gov, switch to the repository.** fetch.py's `hearings()`: every run, at most once every 4 hours, one request
(`/events?jurisdiction=il&after=<today>&include=sources&include=agenda&include=participants`, 20 a page, up to 5 pages 6
seconds apart; OPENSTATES_API_KEY, the download step's secret), into data/il/hearings.json (house, committee id,
hearing id, committee, local time, bills); a failed answer keeps the last copy, and it runs before the once-a-day
repository check, so it never waits for the repository. convert.py's `with_hearing_ids()` gives a status file's
hearing `{"hid", "cid"}` when an event has the same house, day and committee name (and time, when the file gives one),
or the same house and day and lists the bill; a bill an event lists that no status file posts yet (they're synchronized
nightly) gets the event's own entry. profile.js's `testify`: "Or file a witness slip for the <day> hearing", the button
going to https://ilga.gov/<House|Senate>/hearings/details/<cid>/<hid>/createwitnessslip, only for hearings with ids,
until the hearing starts. That URL pattern is the Legislature's own Create Witness Slip page as search engines list it
(e.g. ".../Senate/hearings/details/3072/22865/createwitnessslip", "Executive Create Witness Slip - 104th General
Assembly"), not read by us. Facts in the tip from the General Assembly's witness slip tutorials and FAQ (proponent,
opponent or no position on merits; account optional) and advocacy guides (slips are public record). On 2026-12-03 Open
States had one upcoming Illinois event (Senate Executive Appointments, Dec 3, no bills) and none past (its API keeps
only upcoming ones, so the agenda's bill list for Illinois couldn't be seen yet: other states' events carry bills as
agenda items' related_entities, "HB 815"); recheck when hearings resume in January 2027 that Illinois's events list
their bills and that names match (a LOOK in the build log isn't added; count entries with ids in the built data).
