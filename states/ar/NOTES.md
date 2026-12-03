# Arkansas

Moved from CLAUDE.md (2026-11-19). Shared conventions, the data traps list and the site's code notes stay there.

- **Arkansas (built 2026-11-08):** `python3 states/ar/fetch.py` reads
  the Bureau of Legislative Research's pipe files (webftp.blr.arkansas.gov) into data/ar/<biennium>/, and, for sessions with
  no kept copy of the files (2024F, 2024S2), arkleg.state.ar.us's bill pages in the files' shape (see its docstring);
  `--votes` reads members' votes from the roll-call pages (votes/), each once. A page a year: the regular session
  in odd years ("2025R"), the fiscal session in even years ("2026F": 30 days of appropriations; another bill needs two-thirds
  of each house to be introduced). Extraordinary sessions (2023S1, 2024S2, 2026S1: numbered from HB1001 again) are left
  out, as Texas's are. `session_kind()` is "regular"/"fiscal" and `session_label()` "2025 regular", so statistics compare
  like with like (each page compares with past sessions of its own kind: build_data.py's `insight_of`). `states/ar/convert.py`
  reads the history as written (each house has its own stamp wording: "Read the first time, rules suspended, read the
  second time and referred to the Committee on X- HOUSE" vs "Read first time, ... referred to X - SENATE"): "Returned by
  the Committee ... Do Pass" approved, "... do not pass" voted down, "Recommended for study in the Interim" (`heldAction`
  "INTERIM STUDY"); "Read the third time and passed" the passage (joint resolutions "adopted"/"concurred in"); "The vote by
  which HB1001 Passed was expunged" undoes it; "TO BE ENROLLED"/"ORDERED ENROLLED" passed both houses; "Correctly enrolled
  and ordered transmitted to the Governor's Office"/"DELIVERED TO GOVERNOR." sent; "Returned from the Governor as
  requested" takes it back; a law is its Act number (`STATE.lawWord` "Act"; signed, without signature or over a veto);
  "Governor Vetoed"/"Returned to House from Governor Having Been Vetoed" a veto; "line-item vetoed" stays a law. The
  history's ids aren't in date order: sorted by time. Sponsors are the members' Sponsor Names ("L. Johnson"), turned into
  full names from the members files (this General Assembly's, then the one before or after for members who left; the
  2023-24 file has one column fewer than 2025-26's). Members' votes: each roll call's Yeas, Nays, Non Voting (A), Present
  (B), Excused (E) by Sponsor Name, matched within the vote's house to that General Assembly's members ("H:12"); members
  who left are "H?McCollum". The 2023-24 roll-call pages never list Sen. Alan Clark, though their counts include him
  (HB1024's Senate vote: "Nays: 2", one name); `fill_missing()` puts back the house's members missing from every group
  when exactly one group is short by that many. Roll calls not yet read aren't shown (the files have no tallies). The title is
  the subtitle, sentence-cased (`titled()`); acts have a "What it does" from the BLR's Summary of General Legislation (below). Appropriation bills (most of a fiscal session)
  are `budget` ("Budget bill"). Joint resolutions proposing amendments (not Article V applications) are tagged "const":
  one passage by a majority of each house's members, then the voters at the next general election (`amendmentOnce`; up
  to three per election); the records show them enrolled and "Approved by the Governor", a formality, so they stop at
  stage 3. Topics from committees (`COMMITTEE_TOPICS`) and title words. Committee agendas from CommitteeAgendas.txt
  (`agendas()`). Legislators (`states/ar/contacts.py`, from the members, committees and chairs files, no web pages; run
  for each year): phones and emails from the members file (32 representatives have no phone there, nor on their arkleg.state.ar.us
  pages, checked 2026-11-30; the House's own site, arkansashouse.org, answers scripts with Cloudflare's 403 challenge, so
  it isn't read; on 2026-12-01 the owner allowed reading it for these phones, but it refuses every script, a headless browser
  and a fetcher included, so those 32 get the House's own lines from its contact page, (501) 682-6211 in session and
  (501) 682-7771 out of session, labelled "House main line" (on the card, and in the draft's "or call"), the one for the time of year first;
  since 2026-12-01 25 of them have their own number from their arkansashouse.org page, read through a search engine
  limited to that site (states/ar/house_phones.json, with its source; the owner's choice over her browser), the 6 whose
  page lists none keep the House lines; refresh it in January for the new House); standing committees of each house and
  the joint committees bills go to (Joint Budget, Public Retirement, Energy, Military and Veterans Affairs), each listed
  for both houses with that house's members. Leaders from the members file's 2025 lines (`LEADERS`, `POSITIONS`); the
  96th General Assembly chooses new ones in January 2027. Governor 5 days (Sundays excepted) in session, 20 after
  adjournment; a veto is overridden by a majority of each house's members (legislatures.json "majority"). Each year's sine
  die day is in `STATE.dated` (add each year's). Totals, matching the Act numbering (Acts 1-N, none missing) and the news:
  2023 890 Acts and 3 vetoes (HB1189, HB1622, SB509; HB1176 line-item); 2024 176 Acts; 2025 1,026 Acts and 3 vetoes
  (HB1889, HB1961, SB451; HB1265 line-item: "four vetoes" in the news); 2026 174 Acts. Separate Senate (35) and House (100)
  districts by city, town or county (`states/ar/towns.py`).
- Next session's prefiled bills (2026-11-22: 15 bills of 2027R in the live folder, prefiled from mid-November) are shown as
  an upcoming session from the first one: `sessions()` in convert.py asks more than 100 bills only of sessions before
  this year (it hid 2027 at first).
- **What it does (2026-11-22):** the Bureau of Legislative Research's Summary of General Legislation, a book after each
  regular session summarizing every general act by subject ("ACT 28 (HB1204) limits the recovery of damages for ...").
  It's linked from the session's Session Documents page (arkleg.state.ar.us/Bills/SessionDocuments?a=1&
  ddBienniumSession=2025%2F2025R: "Summary of General Legislation"; 2023's "2023 Regular Session - General Legislative
  Summary") as a /Home/FTPDocument PDF (3-4 MB). robots.txt allows all but ChatGPT's agents. states/ar/summaries.py,
  called by fetch.py: the page, then the book when its address is new or the copy is 60 days old; read with pdftohtml
  -xml (poppler-utils), which keeps fonts: headings are bold or italic, or capitals; an act's text is the plain lines
  after its "ACT n (HB1234)" line at the same margin, carried over a page break. Proposed amendments (HJR 1018 of 2025)
  are a bold title, then "If approved by voters at the 2026 general election, the amendment would ...". Kept in
  <biennium>/general_summary_<year>.json, written to texts_<year>.json. Label: "From the Bureau of Legislative
  Research's summary of the act." Coverage: 2023 689 of 890 laws plus 1 amendment, 2025 845 of 1,026 plus 3; the rest
  are appropriations, whose fiscal summaries are tables of amounts (not used), as are the fiscal sessions' (2024, 2026:
  none). An act listed under several subjects has each different summary as a paragraph (SB 294 of 2023, the LEARNS Act,
  has 22). Traps: pdftohtml splits a line where the font changes ("... malpractice ac" + "tion."), so pieces with the
  same top are joined; the table of contents and index repeat headings and "ACT 986 ....... 18" lines, skipped.
- **Floor calendars (2026-11-22):** FloorCalendars.txt (already downloaded) lists each bill on each day's House or Senate
  calendar by its drafting id ("JLL443"), which LegislativeMeasures.txt turns into a bill and session (special sessions'
  bills aren't on the site). Its section codes aren't documented: `FLOOR_SECTIONS` keeps the ones where 77-100% of the
  bills listed in 2025-26 had a passage or concurrence vote that day or the next (third reading, concurrence, the
  appropriation calendars); amendments on second reading, bills just filed or withdrawn and resolutions are left out.
  Each is "listed" ("On the House calendar Wed, Apr 22"). Tested with FLOOR_TODAY: 2025, 1,176 bills; 2026 (fiscal), 175;
  all matched to records.
- **Passed both houses in different versions (2026-11-29, the shared `differ`/`conf`):** the second house passed it with amendments ("Returned to the House as passed as amended # 1 .", "Returned from Senate as passed, as amended # 1") and the first hasn't concurred ("Senate amendment # 1 read and concurred in."); `conf` from a conference committee (none). 3 in 2025 (HB 1290, HB 1614, HB 1695, each died in House committee). HB 1934 of 2025 was shown as passed by the Senate, but "Upon Sounding of the Ballot HB1934 failed" (the roll call checked by a show of hands, then "Returned to the House as Failed to Pass") undid the vote: since 2026-11-30 a later failed vote in a house undoes its passage, as an expunged one does (the only bill it changes in 2023-26; HB 1878 and HB 1797 of 2025 failed a sounding and then passed again). data_check fails on bills shown as passed by both houses whose history then says a vote failed to pass.

- **Older years left at the governor's desk, settled (2026-11-30):** 2015-21's 15 bills from each bill's page, the Acts list and the governor's veto book (arkleg.state.ar.us). states/ar/light.py's settle(), kept in states/ar/light_outcomes_<session>.json (states/light_settle.py; states/LIGHT.md).
- **Veto letters (2026-12-02):** states/ar/vetoes.py reads the governor's newsroom (governor.arkansas.gov, robots.txt
  allows all): its news_post-sitemap.xml (once a day) lists each letter as a post, /news_post/sanders-veto-letter-for-hb1189/
  (a line-item veto: sanders-line-item-veto-letter-for-hb1265/; HB 1176 of 2023's is titled a plain "Veto Letter"), each
  read once into data/ar/vetoes/<slug>.json. convert.py's veto_messages() puts the letter (salutation and "Sincerely"
  left out) on the bill of the letter's year: 2023 3 of 3 vetoes plus HB 1176's line item, 2025 3 of 3 plus HB 1265's.
  Governor Hutchinson's letters (to 2022) aren't on the site.
- **What it does from the bill's text (2026-12-02, the owner: "What it does" for bills with no summary).** No one
  summarizes an Arkansas bill before it's an act: the bill pages carry the text, amendments, votes and, for a few tax
  bills, DFA's fiscal impact tables; the BLR's book (above) covers general acts only. So states/ar/billtext.py quotes the
  bill (states/billtext_lead.py, no AI) for House and Senate bills the book doesn't cover, appropriations left out: 2025,
  615 bills (of 1,652; 848 have the book's summary); 2023, 542; the fiscal sessions 5 and 3. The text is each bill's
  current PDF (Bills/<2025R>/Public/<HB1500>.pdf, the file the bill page links), from the BLR's file server fetch.py
  already reads, re-read only when the folder listing's time or size for it changes; at the end of each run, at most 12
  minutes (about 70-250 PDFs: the server sometimes stalls a request; a first copy of about 1,150 takes a few runs).
  The PDFs' text layer has no underlining or strike-through (drawn as lines: HB 1500 of 2025 reads "(a) The the
  property", one struck, one added), so an amended section's text is never quoted: only sections that add law ("is
  amended to add an additional section ...", each statute it adds on its own, catchlines and definitions left out) and
  uncodified ones ("DO NOT CODIFY. Legislative findings and intent.": "The General Assembly intends to ..."); a lead that
  only repeats the subtitle, rules boilerplate and "This section does not ..." are left out. Label "From the bill's text
  as introduced" (or "as amended" for an engrossed text): "its statement of intent and the opening of its new sections".
  Read locally 2026-12-02 (387 of 2025's 615): 230 leads, 59%, so about 365 of 615 in 2025 and "What it does" on about
  73% of 2025's bills (from 51%). The rest only amend existing sections. A sample of 15 (scratchpad arsample.py, seed
  77) read: all the bill's own words; 13 say what the bill does (HB 1535: "a person who commits rape, § 5-14-103, upon
  conviction is subject to an enhanced sentence of chemical castration by medroxyprogesterone acetate treatment ...";
  HB 1822: "Compensation for overtime is exempt from the income tax levied under this chapter."), SB 395's "This section
  does not restrict ..." (now left out) and HB 1722's catchline run into its text (now taken off) didn't. Kept in
  data/ar/<biennium>/<session>/leads.json (sections, not leads) and bills_listing.json; texts_<year>.json is written
  by summaries.write_texts() (book first, then leads) from the download and the converter.
- **Identical House and Senate bills: measured, not yet paired (2026-12-02).** The files name no companion
  (LegislativeMeasures.txt, BillCodeCrossReference.txt and the rest have no such field; no history line says so). One
  House and one Senate bill of one kind whose subtitles (the record's title) are the only two alike: 30 in 2023, 2 in
  2024, 31 in 2025, 4 in 2026. Many are plainly the same bill filed in each house the same day (HB 1427 / SB 213 of 2025,
  the Healthy Moms, Healthy Babies Act; HB 2003 / SB 637, the revenue stabilization law), but the generic appropriation
  titles are shared by different bills ("Institutions of Higher Education reappropriation", HB 1393 / SB 196 of 2025, both
  acts), and 20 of the 67 pairs both became law, so titles can't decide: only the texts as introduced could (the first
  file in the bill's folder on webftp.blr.arkansas.gov, which billtext.py already reads). Not measured: from this computer
  the server answered nothing (connection timed out, webftp and arkleg alike) after one folder listing of 2026-12-02, so no
  sample of texts was read. Next: hash the introduced texts of the possible twins on GitHub's runs (as Ohio's
  twintext.py), read a sample, and pair only the same texts.
