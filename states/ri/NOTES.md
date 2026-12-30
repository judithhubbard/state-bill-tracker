# Rhode Island

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.
This state's data comes from LegiScan: the shared design (legiscan.py, the budget, states/legiscan_convert.py) is in states/LEGISCAN.md.

- **Rhode Island (built 2026-11-08 from LegiScan):** `states/ri/convert.py` (the `RhodeIsland` rules), `contacts.py` (run
  after legiscan.py), `towns.py` (run once: the 39 cities and towns, Census county subdivisions). One session a year from the
  first Tuesday of January to June (`STATE.dated`: add each year's last floor day); bills don't carry over. Bills (H/S) and
  the joint resolutions proposing constitutional amendments (a majority of each house's members, then the voters at the
  next general election: `amendmentOnce`, `ballotEvenYears`); other resolutions left out, including joint resolutions with
  the force of law (grants, study commissions: 6-14 a year sent to the governor). Companions: most bills are filed in both
  houses with the same text and, unlike Tennessee's, both versions pass and both become separate public laws. LegiScan has
  no link between them (no sasts): a House and a Senate bill with exactly the same description, when no other bill shares
  it, are one record (`group()`), so laws here are records, about 60% of the official count of bills signed. History:
  "in concurrence" means agreeing to the version the other house passed (the second house passing it unchanged is a
  passage; the first house accepting the second's substitute is `concur`, shown "Agreed to the Senate's version"); a
  second house's passage without it changed the bill (an added line says so). "Committee recommended measure be held for
  further study" is `held` (`heldAction`, "Held for further study"): the usual end, though a held bill can come back;
  "indefinite postponement" is voted down. The text's house beats the line's chamber field (some are wrong). No Rules or
  Calendar committee (`gates` empty): the Speaker and the Senate President schedule. History lines have no tallies, so
  floor roll calls go to that day's passage in the bill they're filed under (`votes_by_version`, a shared-module option;
  when there are more roll calls than passages that day, the earlier ones were floor amendments, also labeled "Passage");
  Senate committees' votes to hold or postpone aren't shown (the page reads committee votes as approvals). Law numbers
  aren't in LegiScan; since 2026-12-18 they come from the Law Revision Office (below). Totals by bill number, matching LegiScan's statuses and the
  news (Rhode Island Current: 513 bills sent in 2025, two pairs vetoed; five pairs in 2024; one pair in 2026): sent to the
  governor 509 / 507 / 480 bills (2024/25/26), laws 499 / 503 / 478 (signed 398/382/349, without signature
  101/121/129), vetoed 10 / 4 / 2; as records 307 / 318 / 280 laws and 5 / 2 / 1 vetoes. Governor 6 days, Sundays excepted
  (the data's "Effective without Governor's signature" lines come 7 non-Sunday days after transmittal); 10 days after an
  adjournment, but the General Assembly recesses in June. Override three-fifths of the members present in each house.
  Local acts (bonds, charters, fire districts) are narrow "place" (`place_act()`), marriage-solemnization bills "person".
  Leaders: Speaker Chris Blazejewski (since May 7, 2026, after Joe Shekarchi stepped down) and Senate President Val Lawson
  (check both when the General Assembly elected in November 2026 meets in January 2027). Governor Dan McKee; add a new
  governor (January 2027) to `GOVERNORS` and states/legislatures.json. The governor's contact page and phone (401-222-2080)
  haven't been checked by the owner. www.rilegislature.gov's robots.txt ("Updated: August 2026") bars only committee testimony and agenda PDFs,
  but bill status, sponsors and agendas are on status.rilegislature.gov, whose robots.txt bars everything (re-read
  2026-11-24; the short-lived note that the site was open looked only at www): see "Official agendas looked into" below.
- **Emails (2026-12-30, the owner's rule: docs/features.md, "Which emails are shown"):** only where Open States' and
  LegiScan's agree (seated.agreed(), seated.legiscan_emails()): 111 of 112 in 2026; Stefano Famiglietti (S:4) gets his
  page. The Legislature's own roster spreadsheets (after Jan 5) replace both.
- **Committee agendas (2026-11-22):** from each bill's LegiScan `calendar` (its hearings: date, time, room, description), read with the bill (no queries of their own): `agendas()` calls legiscan_convert.agendas() (states/LEGISCAN.md). Today's and later meetings only. LegiScan's calendar has no cancellations; an entry dropped from a notice goes when the bill is next read, which within the daily getBill allowance can be hours after the change. "Consideration" entries (a committee vote after the hearing) count as meetings. Times are often 00:00 ("Rise of the House/Senate"). Tested against 2026's saved calendars (2,144 bills, all matched).
  The history (2026-11-22): every dated "Scheduled for hearing and/or consideration (04/02/2025)" line of 2024-26 is
  also in the calendar (2,852, 2,909 and 3,221 of them; posted 2-6 days ahead), so the history adds no meetings. But the
  calendar keeps hearings the history says were called off: "Meeting postponed (04/22/2025)" (270 still listed),
  "Committee postponed at request of sponsor (05/15/2025)" (143), "Withdrawn at sponsor's request (04/09/2025)" (29).
  `history_meetings()` in convert.py leaves out the calendar's meetings on those days (unless a later line schedules the
  bill for that day again): as of 2026-03-01, 2,828 entries instead of 2,914.
- **Official agendas looked into (2026-11-24; not built):** the General Assembly's own agendas can't be read within its robots
  rules. Its committee calendars and agendas are on status.rilegislature.gov (agendas.aspx, legislative_committee_calendar.aspx,
  calendars.aspx), whose robots.txt is "User-agent: * / Disallow: /". On www.rilegislature.gov the agendas themselves are PDFs
  in the committee document libraries, /Special/comdoc/<Committee> <year>/ (House) and /senators/SenateComDocs/ (Senate), which
  robots.txt bars ("Blocks all testimony and agenda PDFs"). What is allowed is each library's HTML index (Forms/AllItems.aspx,
  30 files a page, 5 s apart): file names, posting time, "Agenda Date" and one "Bill Number" per file, e.g.
  "01-22-2026---Agenda--enr" posted 1/21 9:59 AM, and testimony files "01-22-2026--H7071--Adam_Yorks(...)--enr". That gives a
  committee's agenda days and the bills someone sent testimony on, not the bills on an agenda, times, rooms or cancellations,
  and it's incomplete: House Environment and Natural Resources 2026 (23 pages, 663 files) lists 11 agendas; LegiScan's
  calendar has 11 meeting days; 10 agree. 3/31 has no agenda file but testimony on exactly the 10 bills LegiScan lists that
  day (the hearing was held); 1/29 has an agenda file (posted 1/24) but no LegiScan entries, no testimony and no history line
  for that committee and day. So LegiScan's calendar stays the source; the index could at most add a check, at about 400
  requests a year for all committees, which isn't worth it. A request to Legislative Data Systems (Nicholas Budano,
  Director, 401-222-3580) for permission to read status.rilegislature.gov's agendas, or an agenda feed, is the way to
  official agendas.
- **Could the Legislature's own sites replace LegiScan (surveyed 2026-11-24)?** Not for status: bill histories, sponsors and
  agendas are on status.rilegislature.gov (barred, above). Allowed: floor roll calls by session day at
  votes.rilegislature.gov (no robots.txt; /Votes/House/Session/20260106 ..., one page a session day: about 60 a year per
  house, 2003 on), bill text at webserver.rilegislature.gov/BillText<yy>/ (no robots.txt; one PDF a bill and version), and
  the House and Senate Journals on www (/journals/). LegiScan already has member-by-member roll calls and texts, so these
  would replace only what works; replacing LegiScan needs status.rilegislature.gov.
- **Older bills' links (2026-11-29):** the issue pages' earlier years (2015-22) link each bill to its text as introduced on
  webserver.rilegislature.gov, `STATE.oldBillUrl()` (lists_pages/billurls.js prefers it to `billUrl`, LegiScan's, which it
  leaves out): BillText/BillText15/HouseText15/H5008.pdf, SenateText15/S0022.pdf (Senate numbers four digits). Checked on
  those two (2015, the right bills) and 2022's H 7001 (filed 2022-01-06); the server has no robots.txt. The status
  site has no page per bill, so the text is the General Assembly's own page for an old bill.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** states/legiscan_convert.py's `work_out()` (states/LEGISCAN.md). 1 in 2024 (H 7099: "Changed by the Senate (Sub A): back to the House to agree", both passages the same day), 0 in 2025 and 2026; the unmarked H 7053, H 5500, H 7873 are companions each passed by its own house. Checked 2026-12-03: 2 in 2023 (S 148, S 1061: "Changed by the House (Sub A)" on the last day, never agreed to); 0 in 2025 and 2026 is right: all 49 and 33 bills the second house changed ("back to the Senate to agree") were agreed to and became law (S 2036, S 2047, S 2123, S 3059, S 3060, S 3080, S 3184, S 3316 of 2026 checked).
- **Older years' "What it does" (2026-11-29, the owner's approval for every title-only state):** the light history (2015-22,
  LegiScan datasets, titles only, many cut off with "…") gains each bill's Legislative Council explanation as its `what`,
  from the bill's text as introduced on webserver.rilegislature.gov (no robots.txt; the same PDFs `STATE.oldBillUrl()`
  links): the "EXPLANATION BY THE LEGISLATIVE COUNCIL OF AN ACT ... ***" paragraph, line numbers out, its stock "This act
  would take effect upon passage." dropped (states/ri/light.py's `what()`, `explanation()`). One request a record (the
  companion's number only when the first has no explanation), a second apart, no LegiScan queries; about 1,500 a session,
  25-30 minutes. Local acts and solemnization bills have none (12 of 400 sampled in 2019). Measured on 400 random 2019
  records and 250 of 2021 (states/LIGHT.md): 95-97% got one (median 225 characters; 5% over the 600 kept); issue
  matches rose from 97 to 113 (2019 54 -> 65, 2021 43 -> 48), none lost; 13 of the 16 new were right (wrong: H 6105 of
  2019, prisoners paid the federal minimum wage, as Minimum wage; H 5068 of 2021, school electronics' energy use, as
  Phones in schools; H 5775 of 2021, parking lots that exempt multifamily residences, as Housing supply). Many light
  titles are LegiScan's descriptions cut at about 200 characters with "…"; the explanation has the whole sentence. Run on GitHub:
  `gh workflow run light-history.yml -f state=ri -f what=true` (all eight sessions, about 4 hours; a run stopped by
  the time limit keeps the explanations read in its LIGHT_KEEP cache and commits each session as it's done: run it again).
  The full sessions (2023-26) could take the same explanations instead of LegiScan's one-line description (todo).


## A second look at the official sites (2026-12-30)
robots.txt re-read: status.rilegislature.gov still "User-agent: * / Disallow: /"; www.rilegislature.gov (Updated: August
2026) bars only testimony and agenda PDFs; votes.rilegislature.gov and webserver.rilegislature.gov have none. Allowed and
not counted in the 2026-11-24 survey:
- **The House and Senate Journals** (www.rilegislature.gov/journals/, one PDF a session day, a SharePoint library a year:
  "/journals/housejournals/2026 House Journals/03-05-2026.pdf"), posted 2-5 days after the day (Last-Modified: Jan 6 on
  Jan 8, Mar 5 on Mar 10, May 5 on May 7, 2026). Each prints the day's introductions with their committee ("03/06/2026
  Introduced, referred to House Corporations"), committee reports (passage, transfer to another committee, indefinite
  postponement), floor passage with the roll call, and the measures sent to the governor. Not in them: hearings and
  agendas, "held for further study", committee votes.
- **Each session's bill-text index** (webserver.rilegislature.gov/BillText26/HouseText26/HouseText26.html, the Senate's
  likewise): every bill and version as PDF and HTML (2026 House: 1,642 bills and 158 later versions, A/aa/Aaa/B). Each
  text names its sponsors, the day introduced and the committee.
So the bill record could be built officially (texts and index, journals, votes.rilegislature.gov's roll calls, Law
Revision's lists), a few days behind LegiScan on floor steps, without hearings, agendas or committee holds, which only
status.rilegislature.gov has.
**A public-records request** is the formal route to the rest: the General Assembly takes requests under the Access to
Public Records Act (its guidelines, www.rilegislature.gov/SiteAssets/PublicRecordsRequest.pdf: the JCLS Executive
Director, publicinfo@rilegislature.gov, 401-222-6533, on its form; 10 business days to answer, 20 more for good cause;
first hour free, then $15 an hour). R.I. Gen. Laws 38-2-2(1) covers "any executive, legislative, judicial ... body",
38-2-2(4) "computer stored data", 38-2-3(h) data in electronic form unless unduly burdensome, and 38-2-3(j): "No public
records shall be withheld based on the purpose for which the records are sought." The 2026-11-30 email asked permission
and started no clock.

## Data access request (2026-11-30)
The owner emailed publicinfo@rilegislature.gov (for Nicholas Budano, Legislative Data Systems; rilegislature.gov has no
contact page) asking to read status.rilegislature.gov's bill status and committee agendas (barred by robots.txt). No answer
yet; record any answer's terms here and in notes/data-requests.md before changing the download.
- **"What it does" from the Legislative Council (2026-11-30):** current sessions' bills now show the Council's explanation
  at the end of each bill's text as introduced ("This act would ..."), read by states/ri/texts.py from
  webserver.rilegislature.gov (no robots.txt; a request a second; the older years' reader, states/ri/light.py) in the
  LegiScan job, at most 5 minutes a run (about 240 bills); 4,621 bills of 2023-26 to read at first, about 20 runs. Kept in
  data/ri/texts_raw.json; a bill with no explanation (local acts, solemnizations) is "" and not asked again. Label "From the
  Legislative Council's explanation of the bill as introduced."; LegiScan's one-line description where there's none.
  **Finished 2026-12-02** (about 10 runs, 0 failed): 2023 1,520 of 1,566 bills with an explanation, 2024 1,389 of 1,431,
  2025 1,477 of 1,491, 2026 1,681 of 1,732 (the rest have none: solemnizations, local acts). Asked again weekly: 2026's
  H 4942 (no text in LegiScan's copy yet) and the test entries below.
- **Test entries (2026-12-02):** LegiScan's copy has the clerk's test bills as bills: H 9999 of 2023 ("Test Test Test"),
  2024 ("Test Bill") and 2025 ("JUST A TEST"), and H 6534 of 2025 ("TEST 2222222"); they were on the site. states/
  legiscan_convert.py's `test_bill()` leaves out a bill whose title and description are only "test" (with "bill", a
  number or more "test"), for every LegiScan state (Oklahoma's SCR/SJR/SR 9999 of 2025 too, not shown anyway); data_check
  fails on one.

- **Bills about one place (2026-12-01, states/places.py):** "the Union Fire District of South Kingstown", "the Warwick schools district", the Chariho Regional School District (Charlestown, Richmond, Hopkinton: Washington County): 4 more, all read. Left 13: districts named for villages (Harrisville, Bonnet Shores, Kingston), the casino contracts.
- **Veto messages (2026-12-02): no allowed source with the text.** About 11 vetoes in 2023-26 (House and Senate pairs). The
  governor's press releases (governor.ri.gov, allowed) link the "transmittal with disapproval" letters on
  files.constantcontact.com, whose robots.txt refuses; governor.ri.gov's own "Legislative Transmittal Messages" page hosts
  PDFs for 2021 only. The House and Senate Journals (www.rilegislature.gov/journals/, allowed) print a veto message only when
  an override is taken up (none since 2023); Law Revision's lists (webserver.rilegislature.gov/lawrevision/veto2023.htm ...)
  give numbers and dates only. Options: the owner copies the letters by hand, or asks the Governor's Office to post them on
  governor.ri.gov as in 2021 (draft in notes/data-requests.md).
- **Floor calendars (2026-12-02; convert.py's `floor_read()` through legiscan_convert's `floor_lines()` and
  states/floorcal.py's `named()`).** The LegiScan histories already saved name the floor day: "Placed on House Calendar
  (03/17/2026)", "Placed on the Senate Consent Calendar (...)", 1-7 days ahead (mostly 1-2 or 4). Votes set for that day,
  the house from the line's words, unless a later line in that house takes the bill off. Measured on every line (a hit:
  any step in that house other than calendar lines), that day (within 2 days): 2026 100% (100%) of 1,214; 2025 94.5%
  (99.9%) of 1,257 (regular calendars 91-96%, consent 99-100%). Replayed with FLOOR_TODAY=2026-06-10: 197 bills. The lines
  arrive when LegiScan's copy of the bill is refreshed (legiscan.py's allowance), which can be a run or two late; the
  official calendars (status.rilegislature.gov, "Disallow: /") aren't read.

- **Laws referred to the voters (2026-12-03; states/referred.py, docs/features.md):** the bond questions of 2024 (Questions 2-5) and 2026 (Questions 1-5; 3 and 4 rejected) are authorized in Article 5 of the budget bills (H 7225 of 2024, H 7127 of 2026): not marked, since the budget is law whatever the vote; their results aren't shown on any bill.

## Speaking up at a hearing (2026-12-03)

The owner's "yes" (2026-12-03): each committee's address from its own official page. states/committee_emails.py reads
www.rilegislature.gov/Pages/CommitteeListView.aspx and each committee's CommitteeMembers.aspx (House) or
SenateCommitteeMembers.aspx (Senate) page once a week from GitHub, 5 s apart (robots.txt bars only testimony and agenda
PDFs), taking the "Clerk: ... | Email: ..." address, only @rilegislature.gov, into data/ri/committee_emails.json;
convert.py's `agendas()` puts `{"email"}` on each committee meeting (names matched to LegiScan's, which differ: "House
Innovation, Internet, & Technology" for "Innovation and Technology", "Senate Artificial Intelligence & Emerging Technol").
House committees each have their own (HouseJudiciary@rilegislature.gov); the Senate's share slegislation@ (Finance has
SenateFinance@). House Small Business's page printed "HouseSmallBusiness@rillegislature.gov" on 2026-12-03 (a typo that
would bounce): left out until the page is fixed. The bill panel's "Or email the committee" row drafts "Testimony on
<bill>". Source for the tip: "Important information on written testimony" (www.rilegislature.gov/SiteAssets/
WrittenTestimony.pdf): include your name or organization, the bill number and your viewpoint (for, against or neither);
testimony "is posted to the General Assembly website", so leave out your email, home address and phone. No deadline
stated.

- **Veto letters, checked again (2026-12-07): still no allowed source.** governor.ri.gov's releases of 2023-26 link every
  "transmittal with disapproval" on files.constantcontact.com (robots refuses); its Legislative Transmittal Messages page
  (/newsroom/legislative-transmittal-messages) still has 2021 only and /newsroom/legislation 2016-19; the releases'
  text names the bills only. status.rilegislature.gov is "Disallow: /"; the journals print a message only when an override
  is taken up. That happened: the General Assembly overrode H 7183 / S 2260 of 2026 (reported 2026-12-01), so that day's
  journal should print the letter once posted (allowed: a reader could be wired then). The 11 are listed for copying by
  hand in notes/vetoes-by-hand.md; convert.py's `veto_memo()` reads states/ri/vetoes_by_hand.json.
- **Veto letters from Rhode Island Current's copies (2026-12-07; the owner's decision of that day allows published copies
  for the by-hand letters):** states/ri/vetoes_by_hand.json has S 830 and S 833 of 2025 (the PDF of McKee's letters
  Rhode Island Current published Jul 7, 2025, read by OCR, each its own Senate letter) and H 7183 of 2026 (its PDF of the
  letter, Jun 25, 2026; the House Journal of 2026-12-01 prints only page 1). Each shows "From the copy published by
  Rhode Island Current, <date>" under it, linked. The 2023 and 2024 letters: no full copy found (notes/vetoes-by-hand.md).
- **Open States' lines (2026-12-14, states/LEGISCAN.md "Open States as a second source"):** history lines LegiScan's copy
  lacks or has late come from Open States' bulk file (data/ri/openstates/). The trigger was here: H 7183 / S 2260 of 2026
  (building energy benchmarking), vetoed 2026-06-24, made law over the veto on 2026-12-01 ("Governor's veto overridden by
  House", "Senate sustains the action of the House", "Effective Notwithstanding Governor's veto"), shown as vetoed until
  then; now stage 5, "Became law over the governor's veto", with the governor's letter (vetoes_by_hand.json). `decode()`
  and `decode_line()` read the override lines; the House and Senate need three-fifths of those present.

## Law numbers from the Law Revision Office (2026-12-18, the owner's approval)

states/ri/laws.py reads the Law Revision Office's lists on webserver.rilegislature.gov (no robots.txt) in the LegiScan job,
after contacts.py: public laws, /Lawrevision/plshort/pl<yyyy>bil.htm ("CHAPTER NUMBER", "BILL NUMBER" with its version,
"TITLE", "ENACTMENT DATE"), and local acts, /Lawrevision/localact/act<yyyy>bil.htm ("ACT NUMBER", numbered on their own:
charters, town bonds, fire districts, charters restored, solemnizations). Each year of the window: this calendar year's
lists once a day, an earlier year's once more after its year ended, then never (two requests a year, 2 s apart). The
chapter's own page (/PublicLaws/law25/law25297.htm: "Chapter 297 2025 -- H 5017 SUBSTITUTE A Enacted 06/26/2025"; local
acts /PublicLaws/law25/acts25/act25030.htm, "LA 030 2025 -- H 6086") is read once for each row in doubt, and wins: its
bill listed twice, its date missing or of another year, a number missing between 1 and the highest, or its bill never
reaching the governor in LegiScan's copy. 28 pages for 2023-26 on the first run (2023's rows not sent to the governor
are checked on GitHub, where its LegiScan copy
is). A page not there is asked again a week later. Kept in data/ri/laws_raw.json (cached with data/ri). The veto lists (/Lawrevision/veto<yyyy>.htm) aren't read:
2025's is an empty form. The per-year pages pl<yyyy>nu.htm (by number) and sub.htm (by subject) hold the same rows.

The converter (`law_lines()`) adds a line "Chapter 297 of the Public Laws of 2025" ("Local Act 30 of 2025") to each listed
bill's history on its enactment day: a law LegiScan's copy doesn't show becomes one, dated by the list where no signing
line says. `finish()` puts the public-law chapters on the record, both of a pair ("Chapters 297 and 298": "chapter",
"chapter2"), and marks the pairs as states/twins.py's are ("twinLaws": 1 when both became law, "twinVetoes"), so
Statistics and /compare/ say how many laws passed twice. A local act's number isn't shown (the page would call it a
chapter). `lawWord` is now "Chapter" (the pages' own word; cited "P.L. 2025, ch. 297"), not "Public Law".

Matched 2026-12-18 (data_check's check_law_list(), on the main checkout's LegiScan copy, which has 2024-26):
- 2024: 457 chapters + 44 local acts = 501; here 308 laws + 193 pairs both law = 501, every bill the same. Two laws are
  laws only through the list: H 7044 (defibrillators, chapter 388) and H 7154 (youth camps, chapter 348, with S 2174's
  349), whose LegiScan histories end "held for further study" in January 2024 (chapter 388's page says "H 7044 SUBSTITUTE A": it moved again later). Chapter
  81 (H 7427) is missing from the list; its page filled it in.
- 2025: 473 + 30 = 503; here 318 + 185 = 503, every bill the same.
- 2026: 429 + 51 = 480; here 280 + 198 = 478: the two left are H 7183 / S 2260 (chapters 428 and 429, 2026-12-01, the
  veto override), which this copy shows vetoed because it lacks Open States' lines; on GitHub they're laws.
- Days: the list's enactment day equals the history's signing or law-without-signature day for 499 of 499 (2024), 502
  of 503 (2025: S 188, signed 07-02, listed 07-03) and 477 of 478 (2026: H 8527, signed 06-26, listed 06-18); the history's
  day stays where it has one.
- The lists' slips (each settled by the page): 2023 chapter 272 (S 401) no date; 2024 chapters 35 and 392 no date, local
  act 39 "H8261" is H 8264; 2025 chapter 237 "H6086A" is H 6066, 334 "S0983aa" is S 893, 336 "S1143" is S 1142, 272 and
  224 no date, 220 dated 2026 and linked to chapter 230's page, 235 dated 2026, 191 dated 2024, local act 9 dated 2024;
  2026 chapter 378 "H2632Aaa" is S 2632, 152 "S3832" is S 2832, 75 "H8230" is S 2994, 84 (the budget) no date, 389 dated
  2027, 14 dated 2016, local act 9 "H8505" is H 8507, local act 20 dated 2025.

## Open States as the source (built 2026-12-27; the switch cancelled 2026-12-30)

**Cancelled 2026-12-30 (the owner):** LegiScan stays the source. Plural (Open States) wrote 2026-12-29 that commercial use means a paid subscription and that its bulk files will change for cost, so the switch gained nothing for Pro. The side-by-side build left the LegiScan job's run; the code below and its last build are kept, ready if LegiScan's copy ever fails. Its history-lines file (data/ri/openstates/<year>.json.gz, the lines that caught the 2026 veto override) comes from states/openstates_actions.py again, as before 2026-12-27. What follows is the plan as built.

The owner's plan of 2026-12-27 to leave LegiScan (its terms bar reselling its data; notes/todo.md, "Before Pro"):
Rhode Island from Open States' public-domain CSV bulk files plus the General Assembly's own roll calls, run side by side
with LegiScan's copy and switched when the 2027 session opens (profile.py's `SOURCE`, `RI_SOURCE=openstates` for a test
build). Finished sessions stay on LegiScan's copy (`LEGISCAN_KEPT` = 2023-26: already downloaded, CC BY, whole, with
its committee roll calls and Open States' lines merged in), so the switch changes the 2027 session on. The LegiScan job
runs both: `states/ri/openstates_source.py` (once a day, data/ri/openstates/<year>/ in LegiScan's
folder shape, as Maine's; it also writes the history-lines file states/openstates_actions.py used to write for Rhode
Island) and `states/ri/rollcalls.py` (data/ri/rollcalls.json, 10 minutes a run; its first copy of 2023-26 takes about
three days of runs). The shared table and people reading is states/openstates_tables.py (Maine's too).

- **Compared with LegiScan's build, 2023-26 (2026-12-27, the same data_check):** bills the same but for 1-2 a year (H 4942
  of 2026, a stray number in LegiScan's copy; S 3561 of 2026, filed late, only in Open States'). Stages the same but for
  2-3 records a year, each from companions joined differently. Titles and descriptions as LegiScan writes them for 99%
  of records (the rest: spacing, a summary Open States has newer; 2023-24's files have no abstracts, the summary is in the
  title's brackets). Histories line for line the same, with the General Assembly's own wording; the governor's lines filed
  under the house of origin as LegiScan does. Sponsors: the same people (Open States lists them reversed, all marked
  primary: reversed here, the first primary). Hearings: made from the "Scheduled for hearing" lines (Open States has no
  Rhode Island events), so agendas come from the same lines.
- **Companions joined by the summary (2026-12-27, both sources):** the General Assembly sometimes words a pair's
  headings differently ("WATER AND NAVIGATION" / "WATERS AND NAVIGATION", H 5087 / S 60 of 2023): pairs are now found by
  the summary, and among bills whose summary three or more share, by the whole description. 3-6 more pairs a year in
  LegiScan's build, each checked (the assault weapons ban, just-cause evictions, ...).
- **Open States' traps:** (1) a bill turned into a resolution by a substitute is two records under one number ("HB 5502"
  with the lines up to "Proposed Substitute", "HR 5502" with all of them; 4-7 a year): the record with more lines is kept,
  with both records' roll calls. (2) Some House votes on Senate bills are filed under the Senate (S 1145 of 2025's 60-0):
  the house is taken from who voted. (3) Floor roll calls are incomplete: about a fifth of 2026's are missing, and 2024's
  House votes have impossible tallies (more votes than seats, data_check). (4) No committee roll calls at all.
- **Floor roll calls from the General Assembly (states/ri/rollcalls.py):** webserver.rilegislature.gov has no robots.txt.
  Each house's index lists its session days; each day's list (votes.asp) gives the reports; each report the caption
  (bill number, motion), the tally and every member's vote. On each day read whole these replace Open States' roll calls
  (`merge()`). The consent calendar is one roll call for every bill on it and its report names none: tied to the bills the
  histories place on that day's consent calendar and pass that day. Presiding officers are listed by title ("Mr.
  Speaker", "Madam President").
- **Lost at the switch:** Senate committee roll calls (only on status.rilegislature.gov, robots-barred; in the pending
  data request); LegiScan's hearing times (its calendar's times were mostly 00:00 anyway). **Members:** contacts.py takes
  ids from the source the bills are built from; phones still from LegiScan's kept people (Open States' list has only
  the chambers' main lines, 401-222-3580 for many); a member new in 2027 has no phone until the members' own pages on
  www.rilegislature.gov (allowed by its robots.txt) are read.
