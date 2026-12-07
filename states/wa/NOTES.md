# Washington

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Washington (started 2026-10-30):** `python3 states/wa/fetch.py` reads the Legislature's web services
  (https://wslwebservices.leg.wa.gov/, plain GET, XML; see the wa-data-sources memory: their robots.txt says
  `Disallow: /`, but their documentation invites applications, and the owner decided to use them, politely). Each bill
  goes into data/wa/<session>/bills/<HB1003>.json: its versions (substitutes like "E2SHB 1003" are versions of HB1003),
  history, sponsors in order (with member ids) and, when the history shows a vote, its roll calls (every member, by id).
  A finished biennium is read once; the current one asks the change feed (GetLegislativeStatusChangesByDateRange) which
  bills changed since the last run. The first full copy (about 9,000 bills, three requests at a time) takes about 2½
  hours, so on GitHub it builds up over several runs (`began` in state.json). `states/wa/convert.py` reads the
  plain-English history. The lines don't say which house acted: committee steps carry the committee's acronym
  ("HSG - Majority; do pass."), passages match a roll call (which names its house), and otherwise the bill is in its
  house of origin until it passes. A bill a committee approves goes to that house's Rules Committee, which decides which
  reach the floor (shown in the Rules Committee, like Texas's Calendars; its "X file" is "held"). Two-year bienniums
  with a 105-day and a 60-day session (`opens()`, `adjourns()` in profile.js); the governor has 5 days, Sundays
  excepted, during a session and 20 after it (`govDeadline()`). `states/wa/contacts.py`: leg.wa.gov's legislator list
  (147 cards with the member ids the roll calls use) and committee pages (chairs, members matched by name and
  district); phones and emails from the web services' member list. Seat ids "S:21", "H:21a"/"H:21b" (New Jersey's
  scheme); the same districts for both houses. "What it does": the House or Senate staff's bill report
  (`states/wa/texts.py`: the Final Bill Report, else the latest report or analysis; its summary, not the background).
  Committee agendas for three weeks ahead (CommitteeMeetingService). Places from the Census relationship files
  (`states/wa/towns.py`; one district list per place, since both houses use the same districts). Earlier bienniums
  linked by short description and description words (`earlier()`). The history repeats lines (once per version) and
  isn't in date order: sorted and deduplicated. "Passed both houses" comes from the passage roll calls' motions
  (`both_agreed()`: "as Amended by the House" needs the Senate's agreement; a conference report needs both houses; the
  first house passing it again on third reading is starting over). At the end of the biennium's first session a bill that passed only its first house
  is "By resolution, returned to House Rules Committee for third reading": its passage is undone (`is_reset()`, keyDates[3],
  `STATE.resetNote()`, as New York's January reset); the same line at the end of the second session isn't. A few histories stop early (HB 2134 of 2023-24):
  a version's newer current status is added, "C 310 L 24" meaning chapter 310 of 2024. Laws include ones without the
  governor's signature, overridden vetoes and initiatives to the Legislature, so the governor's "signed" lists are a
  few short. Until the first full copy is complete, fetch.py writes data/wa/incomplete and build_site.sh and the
  checks skip Washington. GitHub downloaded the first full copy in one run (2026-10-31), and Washington is on the front page.
- **Sent back to committee from Rules (fixed 2026-11-19):** "Rules Committee relieved of further consideration.  On motion,
  referred to Ways & Means." (or "...; referred to ...") is a referral, not a floor placement: 17 Senate bills of 2025-26
  (SB 5659, SB 5085, SB 5797 ...) showed "On the floor" from the 2026 session's first day. And "Passed to Rules Committee
  for third reading." (a committee sending such a bill back, SB 5234) goes to Rules like "for second reading".
  And a referral to a committee the biennium's committees.json doesn't name (renamed since: 2023-24's "Community Safety,
  Justice, & Reentry", "Human Services, Youth, & Early Learning"; 2025-26's "Business, Financial Services & Trade") was
  kept as text, so 9 House bills of 2023-24 (HB 1098, HB 1108) sent back to committee in January 2024 showed on the floor:
  it's now a referral under the name as written ("and" matches "&").
- **Next biennium's prefiled bills (2026-11-22):** from November of a biennium's second year, fetch.py also asks
  GetPreFiledLegislationInfo (bills prefiled from the first Monday of December: 2026-12-07 for 2027-28; empty on
  2026-11-22) and reads the next biennium's bills into data/wa/<next>/ once one is listed (no folder before), shown as an
  upcoming session; until it convenes (second Monday of January) it never marks Washington incomplete.
- **Committee reports' signatures (2026-11-22, approved by the owner):** a committee doesn't take roll calls; its members
  sign the report with their recommendation ("Majority Report: Do pass. Signed by 7 members: Representatives Berry, Chair;
  ..."; "Minority Report: Without recommendation. Signed by ..."). `states/wa/texts.py`'s `signatures()` reads each
  committee's own report ("1002 HBR LAWS 25", the Senate's "1796 SBR EDU OC 25"; not the "as passed", "SA", "PL", "FBR" or
  "TA" reports, which repeat sections) into data/wa/<session>/signatures.json, by name and date (`SIGNED_V` re-reads all
  when the parser changes). A report holds a section for each of that house's committees as of its last executive action;
  the action's day is the last date before a "[" on its "Committee Activity" line ("Ways & Means: 4/08/25 [DPA (EDU),
  DNP]; 2/27/26, 3/02/26 [DPA, DNP, w/oRec]"), so a committee reporting again the next year is a second report. The
  wording is shortened (`wording()`: "do pass", "do pass as amended", "do pass the substitute", "do not pass", "without
  recommendation"; the referral after it is left out); titles ("Vice Chair, Operating") are dropped and initials kept
  ("Wilson, C."). A few reports put the recommendations before the committee's heading (1795 HBR ED 25). fetch.py reads
  them for ten minutes a run (`all_signatures()`: the current biennium, then the earlier ones, read once); about 3,000
  reports a biennium. `states/wa/convert.py` (`report_signatures()`, `signer()`) adds each as a vote of kind "R" shown in
  History beside the votes (tracker.html's `reportLine()`, with an ⓘ) and never counted as a vote; signers are matched by
  last name (and initial) within the committee's house, in the biennium's member list (one record per house: Alvarado
  and Hunt sat in the House in 2025, the Senate since), else the other bienniums' (Caldier, who left in 2025): "H:21a|Name",
  "H|Name" with no seat in that house now, "H?Name" for none. data_check.py counts the unmatched (FAIL over 1%). Local
  check 2026-11-22: 2025-26 has 2,855 reports with 43,944 signatures, none unmatched; 18 are dated on a day whose history
  has no "Majority; do pass" line (probably a majority without recommendation, which `REPORT` doesn't read as a report;
  not looked into). The earlier bienniums' reports weren't read locally: GitHub reads them over the next runs.
- **Floor calendars (2026-11-22):** `floor_calendars()` in states/wa/fetch.py lists two Workroom Reports folders on
  lawfilesext.leg.wa.gov (no robots.txt; folder listings on): the House Floor Calendar ("FLR CAL 2026-052.pdf", by session
  day, posted the evening before, supplements "SUP 1" during the day) and the Senate Flash Calendar ("FLASH CALENDAR
  2026-03-11.pdf", posted the morning of the day). Two listing requests a run; a PDF (pdftotext) only when posted since
  yesterday and new or changed (`listing_dates.same()`). Into data/wa/<session>/floor.json, `{file: {"stamp", "house",
  "day", "bills"}}` (the day from the PDF's "FLOOR CALENDAR March 4, 2026" / "CALENDAR FOR March 11, 2026"; a month
  kept). Bills and joint resolutions only (gubernatorial appointments and resolutions don't match). Shown as "listed": the
  House calendar carries a bill for weeks ("Added 2/14/2026"), and of the 2026 calendars from February 24 to March 12
  (23 PDFs, 324 bills, all records) 41% (House) and 43% (Senate) of the bills had a floor step that day or the next.
- **Bills with no bill report (2026-11-22):** staff write a report only once a committee hears a bill, so 941 of 2025-26's
  3,138 bills had no "What it does" (HB 1810). `states/wa/billtext.py` reads each one's text as introduced (the web
  services' "Bills" documents, GetDocumentsByClass; the page at lawfilesext.leg.wa.gov, no robots.txt) and keeps its
  sections in data/wa/<session>/leads.json (once per document date; about 3 MB a biennium); `states/billtext_lead.py`
  quotes its statement of intent and the opening sentence of each "NEW SECTION" (skipping definitions, effective dates,
  severability, tax-preference paperwork ...), or for a bill that only amends RCW sections the whole sentences it adds
  (underlined); a lead that would only be "Amends RCW 59.12.040." is left out (2026-11-30). texts.py adds them to texts_<session>.json for bills with no report, with the
  label "From the bill's text as introduced: its statement of intent and the opening of its new sections." (worded for
  what's there); a report, when one comes, replaces it. fetch.py reads five minutes a run (a page a second), the bills
  acted on latest first, then the next biennium's prefiled bills. Earlier bienniums have no reports read, so no leads
  either (left as they were).
- **The end-of-year return in the History (2026-11-23):** "By resolution, returned to Senate Rules Committee for third
  reading" (keyDates[3]) reads "Returned to the Senate Rules Committee when the 2025 session ended (has to pass again)"
  (profile.js's `resetLine()`), not the shared "Sent back to committee for the new year".
- **Passed both houses in different versions (2026-12-03, the shared `differ`/`conf`):** both houses passed it since any
  first-year return and the passage roll calls don't show one text (`both_agreed()` false: the last passage was "Final
  Passage as Amended by the Senate/House" or a conference report only one house adopted); "differ" is the house that passed
  it last; `conf` from a conference line since ("Asks Senate for Conference thereon", "Conference committee appointed").
  The history's "House refuses to concur in Senate amendments. Asks Senate to recede", "Senate insists on its position"
  show the standoff. Joint resolutions left out. 5 in 2021-22 (1 in conference: HB 1099, the Senate passed the conference
  report on the last day, the House never did), 8 in 2023-24 (1), 5 in 2025-26 (0); the unmarked HB 1804, SB 6166 and
  HB 2120 are companions each passed by its own house (passed one house since 2026-12-05: `stalledPair`). Checked against the bills' roll calls and history: HB 1923, HB 2168,
  HB 2510, HB 2675, SB 5181 of 2025-26; HB 1044, HB 1510, HB 1915, SB 5174 of 2023-24; HB 1099 of 2021-22.

- **Older years' "What it does" (2026-11-30):** states/wa/light.py's `what()` reads 2017-18's and 2019-20's bill reports
  through texts.py (the web services' list, the report pages, `summary()`, `statements()`). Reports before 2021 put a
  space before each heading's colon ("Summary of Bill :", "Appropriation :"), so `summary()` ran on through the fiscal
  note and the testimony; `lines_of()` now closes it up (2021-22's reports read before keep their old text until read
  again). Sample (450 reports of 2019-20): issue matches 80 -> 128, but only 15 of 24 new matches right: the reports are
  long and name other things in passing ("Liquor and Cannabis Board" in liquor bills, homeless persons in lists, tenants
  of data centers). The weakest of the five states.
- **Companions are one record (2026-11-30, as Virginia's; states/twins.py's `pair_up()`).** Each version's `Companions`
  names the other house's bill ({"BillId": "SB 5303", "Status": "Ssubst for"}: where the companion stands), always both
  ways and one each: 203 links of 2021-22, 501 of 2023-24, 578 of 2025-26 (most bills name none). The one that passes
  usually replaces the other on the second house's floor ("Ssubst for"), so most pairs are a law and a bill that stopped
  in committee. Bills 2,153 -> 1,951, 2,851 -> 2,350, 3,138 -> 2,560; laws 630 + 1 pair that both became law (HB 1196
  and SB 5325 of 2021, audio-only telemedicine, chapters 157 and 100: "twinLaws"), 846, 690; vetoes unchanged; left apart
  because the governor decided differently: HB 1648 (vetoed) and SB 5519 (law) of 2022. The share that became law rises
  (2023-24: 29.7% -> 36.0%). The end-of-year return to Rules (keyDates[3]) is the lead's own. The light history (2015-20)
  is paired too since 2026-12-05 (states/wa/light.py's `twins()`, light-history.yml with `twins=true`): its records
  (LegiScan's, Open States') have no companion field, and long titles alike find the field's pairs at only 78-88%
  precision, so the web services' GetLegislation is read again for each bill (about 3,700 requests a biennium, three at
  a time, on GitHub only; about 6½ minutes a biennium) and paired by the same `pair_up()`. Pairs: 2015-16 690 (bills 3,716 ->
  3,026; HB 1450 and SB 5649 both law, chapters 250 and 269), 2017-18 694 (3,666 -> 2,972), 2019-20 749 (3,704 -> 2,955;
  HB 2576 and SB 6442 both law, chapters 284 and 318); no one-way or multiple links; 1, 3 and 0 left apart (outcomes
  differ). A sample of 20 read: 20 of 20 the same title and proposal. A pair where each bill passed only its own house
  counts as passed one house, the lead's own (the owner, 2026-12-05; `stalledPair`, docs/data-traps.md): light
  "passedBoth" 649 -> 644, 722 -> 686, 894 -> 849 (5, 36 and 45 such pairs, repaired from each file's version before
  pairing); full sessions one each (HB 1804 of 2021-22, SB 6166 of 2023-24, HB 2120 of 2025-26).
- **Initiatives in a bill's file (2026-11-30):** the web service answers a number with every measure that has it, so
  bills/HB2081.json of 2023-24 also held Initiative 2081 ("HI 2081", "SI 2081": parental rights, passed by the Legislature,
  Chapter 4 of 2024), and the record showed the initiative's title, history and law as HB 2081's (home equity sharing,
  which died in Rules). Six files: HB 2081, 2109, 2111, 2113, 2117, 2124 of 2023-24. `read_bill()` drops the initiatives'
  versions, history lines and roll calls: 2023-24's laws 848 -> 846 (I-2081 and I-2113 were counted as HB laws).
  Found when HB 2081 paired with its companion SB 5968 and shared no words with it.
- **Veto messages (2026-12-02):** `states/wa/vetoes.py` (run by fetch.py after main(), never holding it back): the
  governor's veto archive (governor.wa.gov/official-actions/bill-actions/veto-archive; robots.txt allows it), read at
  most once a day, lists each year's letters by bill number ("*" = signed with a partial veto); each letter of 2021 on is
  read once (text PDFs, one request a second) into data/wa/vetoes/<year>/<file>.txt, with index.json. Kept: from after
  the quoted title ("entitled: "AN ACT Relating to ..."", older letters' quotes come out as "³...´") to "Respectfully
  submitted,", page headings and the letterhead left out, each partial veto's "Section 114(11), page 11, ..." heading a
  paragraph. A letter counts only when its own "House Bill No. 1590" is the listed number; whole or partial is the
  letter's words ("without my approval as to Sections ..." vs "in its entirety"; the archive stars SB 5017 of 2022, a
  whole veto). convert.py's `veto_memo()` looks in the biennium's two years: whole vetoes on the vetoed bill (and on SB
  5017 and SB 5810 of 2021-22, overridden), partial vetoes on the law (kind "line-item", as Connecticut's). Listed for
  2021-26: 2021 2 whole + 17 partial, 2022 12 + 6, 2023 2 + 21, 2024 0 + 6, 2025 1 + 4, 2026 0 + 7 (the site's vetoes
  that stand: 6, 2 and 1 a biennium; partial-veto laws 29, 27 and 16). Read on GitHub's next run; tested locally on 5
  letters (HB 1127 of 2021, SB 5017 of 2022, HB 1590 of 2023, SB 5167 of 2025, SB 6113 of 2026).
  **Checked on GitHub's copy (2026-12-02):** all 78 letters read. The "12 + 6" for 2022 was the archive's stars, which
  are wrong for 2022: by the letters' own words 2022 has 6 whole vetoes (HB 1623, 1648, 1704, 2075, SB 5017, 5810) and
  12 partial, so 2021-22 has 8 whole vetoes, as the Legislature's histories say ("Governor vetoed." on the same 8; SB
  5017 and SB 5810 became law over the veto in 2023: 6 standing plus 2 overridden, the site's count) and 29 partial
  vetoes ("Governor partially vetoed", the same 29 laws). One letter had no text: the 2022 supplemental budget's (ESSB
  5693), a scan; fetch() now reads such a letter by OCR (states/letters.py's ocr_pdf(); tesseract installed for
  Washington in .github/states.json), its .txt starting "[read from a scan by OCR]", and the record says so (`ocr`,
  `url`). `_BILL` allows a line break inside "Senate\nBill No." (the OCR'd letter had one).
- **Fiscal notes (2026-12-03):** `states/wa/fiscal.py`: "What it costs" from the Office of Financial Management's Fiscal
  Note System (fnspublic.ofm.wa.gov; no robots.txt, /robots.txt is a 404). The Legislature's records only flag that a
  note was asked for (StateFiscalNote), so the list comes from the public search's own data request: one POST a biennium
  to /fnspublicsearch/dosearch (SessionYear = the Legislature's number, 69 for 2025-26; BillNumber empty) returns every
  note package (2025-26: 5,728; packageId, BillId, BillType Final/Partial/Revised, AmendmentName, ProposedFlag,
  PublishedDate), kept in data/wa/<session>/fiscal_list.json (refreshed each run through the year after the biennium).
  The bill's newest note on the bill itself (not on an amendment or a proposed substitute) is linked,
  https://fnspublic.ofm.wa.gov/FNSPublicSearch/GetPDF?packageID=74044: 2,334 of 3,138 bill files of 2025-26 and 2,066
  of 2,851 of 2023-24 (about 73%), 1,470 of 2021-22. The PDF's first page is one of four forms: OFM's "Multiple
  Agency Fiscal Note Summary", an "Individual State Agency Fiscal Note" (credited to the agency), a "Judicial Impact
  Fiscal Note" or a "Department of Revenue Fiscal Note" (the last two: the link alone). The headline is from the Total $
  rows (all funds, the Total column) of cash receipts, operating expenditures and capital, for the first biennium:
  "No cost to the state" (all 0 in every biennium), "Costs the state about $750,000 over two years (2023–25)", "... and
  brings in about $560,000 ...", "... and lowers its revenue by about $137 million ...", "Raises/Lowers the state's
  revenue by about ...", "Saves the state about ...". The link alone for a Partial note, any state agency's line
  "indeterminate" (local governments' lines don't count: the line is about the state), capital costs, a first biennium
  of 0 with costs later, or a row whose sign changes between bienniums (SB 6129 of 2026's cigarette tax: -$523,000, then
  +$106 million). The PDFs are read on GitHub only (fetch.py's end, 2 s apart, ten minutes a run, each package once,
  current biennium first) into data/wa/<session>/fiscalnotes.json ({packageId: the totals}); about 2,300 notes a biennium,
  so the first copy takes a few days of runs (a branch run, 2026-12-03: the three lists, then 77 notes in six minutes, the
  PDFs being about 1 MB; the whole job 12 minutes). Hand-checked against 48 notes read from here (3 s apart, 2026-12-03: bills' newest notes
  at random, 32 of 2025-26 and 8 of 2023-24, and 8 of 2025-26's tax or fee bills): 24 headlines, all 24 right
  (the cigarette tax's line, wrong before the sign rule, now the link alone); and the branch run's first 22 headlines
  against the words it kept (BRANCH_RUN saves each note's first-page text in the cache): 22 of 22 right. About 60% of
  notes get a headline (48 of the run's 77; 24 of the 48 sampled).

- **What changed since it was introduced (2026-12-03; states/wa/version_diffs.py, version_diff.py, states/version_common.py;
  notes/version-diffs.md section 7):** the web services' "Bills" documents list every version (1015, 1015-S, 1015-S2,
  1015-S.E, 1015-S.PL; session laws ".SL" left out: the same words); each read once from lawfilesext (addresses with
  their spaces escaped: unescaped, urllib fails each one after three retries), three at a time, 8 minutes a run, laws
  first. Compared word by word (Washington marks only new law and struck current law, "((...))"). Titles compared by
  their subject only ("Relating to ..."; the RCW list after it changes with every section). No effective-date sentence
  means 90 days after the session ends; an emergency clause, right away. The bill's own house's committee reports say
  what a substitute changed: the House's "Compared to Original Bill:" ("Compared to Substitute Bill:" is the second
  substitute's), the Senate's "EFFECT OF CHANGES MADE BY ... COMMITTEE (First Substitute):" (older: "(Recommended
  Substitute)"); kept as text from that heading on, so a change in the rules needs no reading. 2025-26: 1,322 bills with
  more than their original; 21 read by hand, 20 with a report's account. The lists are kept with the texts
  (`list`), so `--recompute` asks nothing.
