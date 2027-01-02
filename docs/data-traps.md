# Data traps found so far

Moved from CLAUDE.md (2026-12-02), word for word. `python3 test/data_check.py` runs every check a program can make; add a check for each new trap and run it on every state.

- **Data traps found so far.** `python3 test/data_check.py` checks every state for all of these that a program can
  check (FAIL), and prints what a person should read over (LOOK: totals to compare with the official ones, odd wording);
  the daily run runs it too. Run it after any change to a state's data code, and when a new trap goes on this list,
  add its check there and run it against every state, not just the one where it turned up:
  - Status flags that disagree with the history (VA's Approved/Vetoed: both set, or neither). Decide stages from the
    history, and count bills by stage against the Legislature's own totals (e.g. vetoes per year).
  - "Passed" flags that mean one house (a VA bill that died in conference is still "Passed").
  - Formats that change between years: dates ("3/14/2026" vs "2024-03-02T00:00:00"), and tables missing from an
    older year's download (NJ 2022–23 lacked four; filled once by fill2022.py). Columns too: AR's 2023-24 members file
    has one column fewer than 2025-26's, and a reader requiring 22 fields dropped every member, leaving that session's
    sponsors as "L. Johnson" with no party. The check flags a session whose sponsors mostly have no party.
  - Characters lost in the export: VA's summaries have "?" for §, dashes and apostrophes. Grep the text for
    " ? " and a letter, "?", then a letter. WA's bill reports (a few) have "?" for an "fi"/"ff" ligature ("speci?c")
    and for non-breaking spaces ("establish?rate", ".??"): put back what makes words the other texts use.
  - Labels that mean a different procedure in different states: "Constitutional amendments" in NY are resolutions
    that never go to the governor (they pass two separately elected Legislatures, then the voters); in VA they're
    bills that set up the ballot question, which the governor signs. Rules that follow from a tag belong in a state
    setting (`STATE.amendments`), not in shared code; the check fails if a tagged NY amendment reaches the governor.
  - Codes written two ways across files: committee "S2" vs "S02", member "S0100" vs "S100". Join on a normalized key
    and count rows that fail to join.
  - Empty columns that look filled in the documentation (NJ ROSTER.TXT's Email); vacant seats (VA House District 20).
  - History wording in mixed case or plain English: match case-insensitively, and keep text the rules don't need as written.
  - Settings left out fall back to New York's silently (above); grep the built pages for "Assembly", "Albany", "Hochul".
  - A website that blocks automated requests (governor.virginia.gov): drop that data and tell the owner. Don't work
    around the block.
  - Every wording of a floor vote: list each history line that mentions "passed" but isn't read as a passage, and
    look at the most common. CA writes "Read third time. Urgency clause adopted. Passed." (about 700 votes missed at
    first). And votes the house undid: CA "Action rescinded whereby the bill was read third time, passed",
    VA "Reconsideration of passage agreed to by Senate" (a bill then showed as passed by a house that undid it).
  - Votes missing from the record: a bill that passed both houses passed each one, whatever its history says
    (CA AB876 of 2023 has no Senate vote). Count bills at stage 3-6 without both passage flags; it should be 0.
  - Steps that look like committee votes but aren't: CA "From committee chair, with author's amendments: Amend, and
    re-refer" is the sponsor's amendment. Check committee pass rates look plausible.
  - Summary text: the files' own line breaks aren't paragraph breaks (collapse whitespace before turning </p> into
    a break); count paragraphs that end without punctuation (CA and VA had about 15% cut mid-sentence; NJ's are
    real headings and list items). Lead with what the bill does when the text opens with background (CA's digests
    start "Existing law ...").
  - Ids padded in one file and not another (CA's text files write "AB__001698" for AB1698: every bill under 1000
    failed to match at first). When a fixed share fails, suspect the matching, not the data.
  - Two file formats from one server: MI's status files come in an older and a newer layout; reading only the newer one
    left 3,088 of 3,494 bills of 2023-24 with no history ("In committee"). Count bills with no history lines.
  - Tallies that disagree within the source: WI's history line for SB 541 of 2023 says "Noes 8"; its roll call lists nine
    noes by name. Prefer the roll call's own totals; the check counts vote lists with more noes than their tally.
  - Members who change house or name mid-session: OR's "Rep Neron" became "Sen Neron Misslin", and a session's member
    list shows only the end state; look the old code up in other years' lists.
  - Names: degrees and titles ("Dr.", "M.D.", "Ph.D.", "Esq.") aren't part of a name; "Jr."/"III" are, but aren't the
    last name (`shortName()`). Check each contacts file for duplicate phone numbers.
  - Placeholder bills (CA "spot bills": technical, nonsubstantive changes; "intent" bills) and stock sentences
    ("no reimbursement is required by this act") make unrelated bills look alike; keep them out of matching.
  - The other state's settings in shared slots: each `keyDates` entry means the same thing in every state (the 4th
    is a passage undone between a two-year session's years: New York's January return to committee, Washington's
    "By resolution, returned to Senate Rules Committee for third reading" at the end of the first year's session (not the
    second's, when bills just die); only a state with `STATE.resetNote` fills it in).
  - Agreeing to the other house's changes "as amended" is a new change, not the end (GA's "House Agreed Senate Amend or
    Sub As Amended": HB 196 of 2023-24 then died in conference).
  - A conference report passes only when both houses adopt it (TX HB3104 of 2023: the House adopted it, the Senate never
    did, and it showed as passed both houses). Same for any step one house can take alone.
  - Passing each house isn't passing both: when the second house amends a bill, the first has to agree (WA's "Final
    Passage as Amended by the House", OH's "Passed - Amended" or a substitute: 19 OH bills of 2023-24 and 5 WA bills of
    2021-22 showed as passed both houses). Use enrollment, or the roll calls' motions; count bills "passed both houses
    but not sent" in a finished session, which should be about 0.
  - Histories where some lines carry a time and some only a date (MA's S2913: sorting by the full time put "Read second"
    after "Laid before the Governor"). Sort by day and keep the file's order within a day; the check counts out-of-order lines.
  - Dates that aren't the event's: PA's "(Remarks see House Journal ...)" lines carry the day the remarks were filed,
    months after the vote their wording names. The out-of-order check catches these.
  - Dates missing from a few records: OH's HB 110 of the 134th (the budget) has no signing date; WA's HB 2134 of
    2023-24 has a history that stops in committee. Fall back to what else the record says (enrolled and not vetoed in a
    finished session; a "C 310 L 24" status), and compare totals with the legislature's own lists.
  - Numbers that look final but aren't: CT gives a Public Act number when a bill passes both houses, before the
    governor signs or vetoes it (HB 7004 of 2025 got one, then a veto). Decide "law" from the signature, not the number.
  - A record the server fails on every time (OH's HB 178 of the 134th: its actions answer 500): keep the last copy or
    what loads, mark it, and don't let one record hold the whole download "incomplete".
  - A file's encoding: read UTF-8 first ("bedï¿½a" in TX analyses read as Windows text). Grep built texts for "ï¿½" and "\ufffd".
  - Summaries of the bill as filed when an amendment rewrote it: IL laws summarized as shell bills ("Makes a technical
    change"). Read every amendment's summary the files carry; the check counts laws summarized as placeholders.
  - A first house's vote shown as a vote on a text it never saw ("gut and amend"): NC's H565 of 2025 passed the House 110-1
    as "Check Yes, Save Lives" and the Senate committee made it the AI-in-insurance bill; California's AB 604 (voter
    registration, then the congressional maps) and Illinois's SB 1950 (Sanitary Food Preparation, then End-of-Life
    Options). Compare the name at the first house's vote with the name now (states/rewrites.py) and mark `rewrite`; the
    check FAILs on a `rewrite` below stage 2 or on a law with no floor vote on the new text, and LOOKs at changes of
    subject the converter didn't mark (`subjectWas`). Topics read from every version's keywords or committees keep the old
    subject's: read the new text's only.
  - Summaries that only repeat the title (TX "C.S.H.B. 2 amends current law relating to ...") say nothing: drop them, or
    use an earlier version's.
  - Look at every part of a bill panel at phone width (375px iframe): the similar-bills list once collapsed its number
    column in every state. Class names shared by unrelated parts: chart legends' `.key` (nowrap) also styled the
    contact card's `li.key` and pushed IL and NJ panels sideways; the co-sponsor list's `more` took the "Show more"
    button's box. Check `document.documentElement.scrollWidth` with a bill open.
  - A field that names the wrong house: a few of WY's roll calls say "H" for a Senate vote ("S Introduced and Referred to
    S04 ..."); senators then looked like House voters who didn't match a seat. Take the house from the action's text.
  - A member a roll-call page counts but never names: AR's 2023-24 pages leave out Sen. Alan Clark in every group (29
    votes listed fewer noes than their tally). When the unnamed are exactly the house's members missing from all groups
    and one group is short, they belong there; the "fewer noes than their tally" check catches it.
  - Lists split on commas when names contain commas: WY's "Brown, G, Larson, JT, Burkhart, Jr" (initials, suffixes and
    first names belong to the name before). Count each vote list against its tally.
  - Folder listings whose dates are on the server's local clock (TX, IL, MI): when daylight saving time ends or starts
    every file's time moves an hour, so every file looked changed and runs downloaded everything again (2026-11-01:
    Texas took 41 minutes, Illinois ran out of time). `listing_dates.same()` treats the same size an hour apart as
    unchanged; use it for any download that compares listing dates.
  - A roll call that lists a member twice: CO's Senate President by name and as "President" (drop the title line when the
    list is longer than the tally), and members who changed their vote, listed "Yes" and "No" (f21664 of 2025: leave them
    out; which came last isn't shown). The "more noes than their tally" check catches both.
  - A past year's member list showing today's positions and houses (CO: Lisa Frizell, a representative in 2024, listed as
    a senator; James Coleman as 2024's Senate President). Don't take past leaders from it; match votes within the vote's
    house and leave the rest as names.
  - Stray records from links cut short: CO's site answers "HB25-104" with a jumbled page instead of an error. Check
    numbers against the state's numbering (House bills from 1001).
  - Bills the Legislature sends to the voters instead of the governor (CO's SB26-135, a TABOR question: status "Adopted",
    no governor's action) looked like bills waiting on the governor. The converter marks them `ballot`; the page says
    "Sent to the voters, not the governor" and leaves them out of the governor's count. (Arizona sends statutes to the
    voters by concurrent resolution, dropped with the ordinary ones until 2026-12-10; and one filed as an amendment, SCR 1021
    of 2024, became a statute on the floor. data_check LOOKs at a ballot result whose measure isn't shown, and FAILs on a
    measure for the voters at the governor's stages.) The "passed both houses but not
    sent" LOOK line finds them.
  - Failed motions worded like the step: IN's "Referred to Committee on Ways and Means pursuant to House Rule 84; Failed,
    Roll Call 185: yeas 28, nays 59" is a motion that lost, not a referral. The check fails on committee names carrying a
    motion's wording ("Failed", "Roll Call", "pursuant to").
  - Steps that undo "passed both houses" (2026-11-08, one bill each, found by the "passed both houses but not sent" LOOK
    line): a house asking for a passed bill back (MI SB 6 of 2023: "House requests return", "ENROLLMENT VACATED"); a
    concurrence "as amended by the House" (PA HB 27 of 2023: the other house must agree again); a concurrence reconsidered
    and refused (TX SB 155 of 2021, codes S706 then S605/S711); a conference report one house rejects (GA SB 13 of 2023-24:
    a later report needs both houses again). And a pocket veto is a veto (MI HB 5190 of 2023-24: "pocket veto 1/22/2025").
  - An official file that's out of date: NH's HouseDistricts.txt still has the 2012 map (Belknap has 9 districts there, 8
    in the law and the member list); the districts come from the law (RSA 662:5). The check fails when a legislator's
    district isn't in any place's list in "Find your legislators". And NH Members.txt's electedStatus "Former" is on 18 members
    still sitting and voting.
  - Typos in a line's year: NH's HB 425 of 2025 "03/06/2035", HB 49 of 2023 "04/13/2022" (the entry time is used when
    they're more than 180 days apart). The check fails on history dates years from the session.
  - The same number written twice, differently: NH's history lines give SB 62 and HB 511 of 2025 both "Chapter 39" (the
    LSRs file's column says 38 and 39). Prefer the structured column; the check LOOKs at law numbers given to two bills.
  - Lists carried onto the next history line: AK's "CROSS SPONSOR(S): TOBIN, ..., GRAY-JACKSON," then "KIEHL, ..." (and its
    committee reports' "DP: ..." lists). Join them before reading; the check LOOKs at history lines ending in a comma.
  - Land shares that drop small districts: a municipality as big as Anchorage holds whole urban districts under 0.5% of its
    land. Keep a district the place holds most of; the check that every legislator's district is in some place's list caught it.
  - A failed refresh marking a state "incomplete" takes it off the site (Utah on 2026-11-08, its API answering 504;
    Georgia the same day, 2 of 2,288 bills failing). Only data never downloaded may mark a state incomplete; a failed
    refresh keeps the last copy, and votes still to read fill in on later runs. (2026-12-01) Nor does a new session that
    has opened with no bills listed yet while the last one's copy is saved (states/window.py's `opening()`/`not_yet()`,
    in `settle()` and each fetch.py's marker; legiscan.py's `holds_back()`); build_data.py leaves a current or upcoming
    session with no bills out (`empty_new()`), so the last session stays the main page until the new one has bills.
  - Law numbers on bills that aren't laws: ND's Session Laws give vetoed measures chapter numbers ("Measure Vetoed": HB 1273
    of 2023, chapter 586). Decide laws from the history; the check fails on a law number on a bill that isn't stage 5.
  - History lines that don't say which house acted (ID): the converter follows the bill from house to house, and a slip
    puts a vote in the wrong house. The check fails on floor votes with more ayes and noes than the house has seats.
  - Substitutes written with both names in a different order in each house (ID: House "Hill(Brown)", member first; Senate
    "Coho(Lenney)", substitute first). The check fails on unresolved vote names with parentheses.
  - A procedural vote recorded on a line that reads like the bill's step: AL's "Third Reading in House of Origin" carries the
    roll call on the bill's Budget Isolation Resolution, taken just before the passage (and 2024's passage lines sometimes
    carry the BIR's number in their roll-call field; the line's text has the right one). The check LOOKs when more than half
    the bills with floor votes have two in one house on one day (CO and VA reach about a third legitimately).
  - A passage held by a motion to reconsider and never released (MS: "Motion to Reconsider Entered" after "Passed", then
    "Died On Calendar" in the same house: HB 1602 of 2026). The vote never took effect; the check fails on bills shown as
    passed by one house that then died in that house's committee or calendar.
  - A history that copies another record's lines under the day they were copied: DE's bills carry their substitutes' lines
    ("HS 2 for HB 168 - Signed by Governor" 10/2/24; the substitute's own page says 9/30/24). The check fails (LOOK under
    1%) on bills with the governor's action on two different days.
  - Records that look like votes but aren't (found by the "passages whose floor votes all failed" check, 2026-11-13): AZ's
    Open States records list the Committee of the Whole's voice vote as "PASSED" on the day the third-reading vote
    failed (HB 2044 of 2024, failed 18-40; about a hundred bills a year showed as passing the House); AR served an empty
    roll-call page (SB 16 of 2026's House vote: no counts, no names) that read as a 0-0 vote.
  - When editing code with a script, check the file's size afterwards. A bad Python edit once emptied convert.py.
  - A result field that says passed on a lost vote: MT's current system marks some failed third readings "BILL_CONCURRED"
    (HB 93 of 2025: 24-26; ties too), after a second reading that passed, so not every vote in that house lost. Decide from
    the roll call; the check counts "PASSED" lines whose same-day floor votes in that house all had no more ayes than noes.
  - A line laws and vetoed bills share: KY's "delivered to Secretary of State" follows a veto override ("(Acts Ch. 175)")
    and also a veto after the session (SB 70 of 2026, no chapter): read as an override at first. The check lists laws with a
    veto date and no override line (LOOK: on 2026-11-08 it also lists 43 NC laws of 2023-26, WA SB 5017 and SB 5810 of 2021,
    NJ A4975 of 2020, not yet looked into; none of these on 2026-12-03). Since 2026-12-03 it leaves out laws signed the day
    of their veto, line-item vetoes (WY's HB 195, SF 96, SF 146 and SF 151 of 2023: "VETOED" and "SIGNED" on March 17).
    The "bills that never left committee have floor votes" LOOK likewise leaves out WY's votes to introduce a bill in a
    budget session (two-thirds needed; HB 18 of 2024, HB 15 of 2026).
  - A roll call's result field that's the same for every vote: NV's records call each final passage "Passed", lost ones
    too (AB 500 of 2025: 25-17, short of the two-thirds it needed). Decide from the history line ("Lost."), and match roll
    calls to it by house, day and tally; the check LOOKs at houses shown as passing a bill where every floor vote there had
    more noes than ayes (the 25-17 kind only the history shows; in NH and ME a vote on a motion against the bill, "Inexpedient
    to Legislate" or "Ought Not to Pass", loses that way when the bill survives).
  - An official list and history that miss a veto: NV's SB 99 of 2025 was vetoed June 2, 2025 (with a message to the
    Senate), but NELIS shows it delivered and then "(No further action taken.)", and its vetoed list leaves it out (86;
    the press counted 87). Don't infer an outcome from the constitution's default (law without signature): keep a
    documented correction (`VETO_FIX`) and say "no decision recorded" otherwise. The check's "on the governor's desk"
    count for a finished session should be 0, and vetoes per year should be compared with the press's count.
  - A concurrence that isn't the repassage: MN's "Senate concurred" (agreeing to the House's amendments) is followed by a
    separate repassage vote, which can fail to happen (SF 4225 of 2023-24: "due to the constitutional deadline the bill was
    not passed"). And a second house that amends a bill to match its own (MN's Rule 45) and then passes it "plainly" still
    needs the first house's agreement. The "passed both houses but not sent" LOOK line found both.
  - A roll-call surname that names different members over a session: NE's "Meyer" was Glen Meyer (District 17) until Fred
    Meyer joined in January 2026, after which the lists write "Meyer, F." and "Meyer, G." Matching plain "Meyer" by surname
    alone fails or picks one; check who else is on the list (McKeon, the seat's earlier holder) and keep a documented fix
    (`VOTE_NAME_FIX`). The check fails (LOOK under 0.5%) on roll calls naming one seat twice.
  - Fonts whose ligatures come out as U+FFFD in PDF text (MN's Senate summaries: "Ar\ufffdcle", "par\ufffdcipa\ufffdon"): put
    back the letters that make words the other texts use. The "wrongly decoded characters" check caught it.
  - The same record written twice, disagreeing: NM's spelled-out action line says "Chapter 6" for SB 5 of 2025 and "Chapter
    138" for SB 45, while the coded ActionText says 9 and 139 (which run 1-160 with none repeated). Prefer the code; the
    "law numbers given to two bills" LOOK line caught it.
  - A record from an earlier session filed under a new one: MO's House exports put the previous year's budget bills (same
    numbers, HB 1-20 or HB 2002-2020) in each new year's folder with only the governor's spending restrictions ("Message
    Received from the Governor, pursuant to Article IV, Section 27", dated before the session); read as bills they'd be a
    dozen stray records, or vetoes. The check LOOKs at bills in a finished session whose whole history comes before the
    session's first year. Looked into 2026-12-03, all expected and now left out of the line: bills prefiled before the
    session (the first line says "Prefiled" or "Filed for introduction") and never introduced or withdrawn (MO's dozen a
    year, TN SB 6 of 2023, GA HB 2 and HB 10 of 2023, whose official records hold only "House Prefiled", SC 2023's 500
    prefiled and referred in December 2022 that never moved), and bills carried over ("Continued to 2025", VA 2025's 354;
    "Retained in Committee", NH HB 333 of 2024, whose official docket ends with the committee's report of November 2023).
    What's left was a real slip: WV's SB 746 of 2023, "S To Finance 03/01/03" in the Legislature's own history between
    rows dated 03/01/23 (`parse()` now gives a row years from its session the session's year).
  - A law number on the wrong bill: WV's HB 4756 of 2026, never out of committee, carries HB 4755's "Chapter 104, Acts" line,
    and the completed list's chapter column has its own slips (SB 75 of 2025: 226 there, 220 in its history). A chapter
    never makes a law by itself: decide laws from the governor's actions and lists, and keep a chapter only on a law. The
    "law numbers given to two bills" LOOK and the "law number on a bill that isn't a law" FAIL catch both.
  - A record's kind that disagrees with its title: SC's bill search lists S 729 of 2025-26, "A CONCURRENT RESOLUTION TO
    REQUEST ...", as a General Bill (it showed as passed both houses and never ratified). Decide what's kept by the title;
    the check fails on records whose title says they're resolutions (other than constitutional amendments).
  - A member list that gives each member's district in the office they hold now: SC's 2023-24 House list puts members since
    elected to the Senate in their Senate districts (Russell Ott "26", shared with Raye Felder), and Wes Climer, now in
    Congress, in Senate District "5" (his U.S. House district), shared with Tom Corbin, so Senate 15 looked vacant. Correct
    with the member's home county and the districts the list leaves empty (`DISTRICT_FIX`); the check LOOKs at names voting
    in the last four months of the newest session's roll calls that aren't tied to a seat.
  - A roll call filed under the wrong bill: KS's vote records carry their own bill number, and two 2026 Senate line-item
    override votes on the budget (HB 2513) say HB 2315, a bill that never left committee (another has none). NY's Senate API does it too (S2347 of 2025, in committee, with a June 2026
    floor vote; S810 of 2025, signed in March, with one in June): a Senate floor vote with no action of the bill's within
    three days is dropped (`DROPPED` in states/ny/convert.py lists them: about one to three a session). Tie votes to
    the history line they belong to (action, house, time); the check LOOKs at bills that never left committee but have
    floor votes (on 2026-11-13: WY's budget-session votes to introduce a bill, expected; MI HB 4195 and "HJRU" of 2025, NH
    HB 565 and HB 620 of 2023, NY S2347 of 2025, not looked into).
  - A summary of a version another bill's contents replaced: KS conference reports often carry other bills' contents, and
    the supplemental note describes the bill before (HB 2043 of 2025-26: insurance as passed, property tax as law). The check
    LOOKs at laws whose summary shares almost no words with their title.
  - (2026-11-16, found when 2023 was added) A roll call listed twice under one id, its name lists doubled: WY's SF 22
    of 2023 (voteID 345 twice; "Biteman, ..., Steinmetz, Biteman, ..., Steinmetz") and SF 71's veto override (voteID
    5600, first labelled "Amendment Reconsideration Motion"). `roll_calls()` in states/wy/convert.py keeps a floor
    voteID's last copy and reads a list that is the same list twice once. The "more noes than their tally" check caught it.
  - A history tally that can't be right: NM's SB 142 of 2023, "Passed in the Senate - Y:26 N:19" in a 42-seat Senate;
    the roll call lists 22-19 by name (and HB 165 of 2026 "30-0" for 30-10). `floor_votes()` in states/nm/convert.py
    takes the house's only roll call that day, when its names add up to its totals, and the history line says what the
    record wrote. The "more ayes and noes than seats" check caught it.
  - Stray bytes in pages that say UTF-8: NY Assembly memos carry single 0x95 bytes where a space belongs ("to be
    known\x95as"; 518 of 2025's), decoded with "replace" as U+FFFD; `states/ny/memos.py` reads them as spaces and reads
    those memos again. And PDFs whose own text is mojibake (NE's committee statement for LB 94 of 2023: "Commissionâ€™s",
    "â€œminorâ€•"): `unmangle()` in states/ne/texts.py. The "wrongly decoded characters" check caught both.
  - A finished session's bulk file that stops before a later override: MD's 2025 bill list (saved 2025-12-01) still says
    "Vetoed" for the 19 bills (of 29 vetoed) that became law over the veto in the special session of 2025-12-16, and it
    has no dates for the governor's actions (each law and veto showed on the bill's last legislative day). Read each
    passed bill's page (states/md/NOTES.md); the check LOOKs at laws and vetoes with no date for the governor's action.
  - A refusal worded like the agreement: MA's "House NON-concurred in the Senate amendment" matched "concurred in the Senate
    amendment", so 13 bills of 2025-26 in conference (H5576, S2619) showed as passed both houses; a second house's "Read
    second, amended" was missed too (H1999 of 2023-24). The check fails on bills passed both houses whose last step is a
    refusal to concur or a conference committee.
  - A line read by its opening words when it ends in another step: WA's "Rules Committee relieved of further consideration.
    On motion, referred to Ways & Means." read as placed on the floor (17 Senate bills of 2025-26, SB 5659); the referral wins.
    And a referral to a committee the session's list no longer names (renamed) was kept as text (9 WA bills of 2023-24).
    The check LOOKs (FAIL over 0.5%) at bills on the floor whose last line refers them to a committee.
  - A change marker that doesn't change: OH's legislation list keeps a bill's `revno` when it's enrolled or sent to the
    governor (HB 13 of the 136th, sent 2026-11-17), so versions read only on a new revno missed every delivery. fetch.py
    reads versions again when the actions change or the bill waits on the governor (`waiting()`). No data check can see
    it; the accuracy check against the API found it. And OH laws of a running session with no signing date (SB 152, HB 479
    of the 136th): a "Line item veto receipt" or the enrolled version's effective date is the law, while it runs too.
  - (2026-11-19) One house's override sorted after the other's sustaining vote: NH's SB 434 of 2026 (Senate overrode, House
    sustained) showed "VETO OVERRIDDEN" as its last action though the veto stood. `decode()` in states/nh/convert.py reads
    "Veto Sustained" as its own step, placed last in the day; the check fails on vetoed bills whose last action reads as an
    override when the history has a sustaining vote.
  - (2026-11-19) A last action's day taken from lines the history leaves out: IA's and HI's converters dated bills by
    paperwork they hide ("Subcommittee: ...", floor amendments filed; IA's HF 29 of 2025), so status rows on /your-bills/,
    /list/ and the front page had a date and no wording (523 IA, 257 HI bills). "last" is now the latest shown line's day;
    the check counts bills whose last action's day has no history line.
  - (2026-11-21) An official bill page silent on the outcome: Maine's pages for LD 25, 2205 and 2210 of 2023-24 name no
    governor's action, chapter or final disposition; the Law and Legislative Reference Library's legislative history says
    "Enacted, Held by Governor 05/22/24" (pocket vetoes). When the legislature's own page is silent, look for a second
    official source (a state law library, the session laws, the journal) before showing "no outcome recorded"; states/me/laws.py
    now reads the Law Library's history for such bills itself. The "on the governor's desk in a finished session" count finds them.
  - (2026-11-19) An aggregator's "Passed" on bills the governor held until the Legislature ended: LegiScan calls 36 of Maine's
    2023-24 veto-day bills passed; their official pages say "Held by Governor" and "Died Upon Conclusion of the 131st" (32,
    pocket vetoes) or nothing (3). Read the official page (states/me/laws.py) and re-read robots.txt rather than trusting an
    old note that it bars everything. The check LOOKs at laws whose history ends with the governor holding them.
  - (2026-11-21) Messages that arrive after the action: NY's veto messages reach the Senate API days or weeks after the
    veto (S1239 of 2025, "VETOED MEMO.19" on 2026-11-20, had none that day). fetch_bills.py --if-changed still downloads
    them (the updates list counts "Bill Veto" updates). The check LOOKs at vetoes 2 weeks to a year old with no message,
    in any state whose vetoes carry them (pocket vetoes left out: NY's say "no veto message issued").
  - (2026-11-21) A year the window added back, in an older wording the converter was never written for: ALISON's 2023
    history ("Introduced and Referred", "Read a Third Time and Pass", "Assigned Act No. 2023-291.") was read as other
    lines, so 46 bills that passed one house showed as on its floor; its "Pass" lines include lost votes (SB 181, 11-20).
    `old_wording()` in states/al/convert.py. When the window adds a year, list its history wordings against the newest
    year's. The "on the floor but referred to a committee" check caught it.
  - (2026-11-21) A record's fallback date in the future: a bill listed but with no history yet (NV's prefiled bills whose
    pages a run didn't reach, AB 69-80 of 2027; MT's SB 32 of 2027, numbered with only drafting steps) was dated the
    session's first day, months ahead. Every converter's load_session() now ends with `settle()` (states/undated.py): a bill
    with no dated history line and a future "first"/"last" takes the UTC day its own file (bills/AB69.html) or else the
    session's bill list was last written, today only when no file is found. Not today itself: that moved the bill's date
    every day (sorts, status files, shards). A new converter must call it too. (A fetcher that rewrites its list every run,
    as NV's does, moves such a bill's day with each run until its own page is read.) And a source's typo a month ahead:
    MA's histories sign H4716, H4721, H5685 and S3097 "2026-11-30" (the session laws say October 30): a line dated after
    its file was read takes the law's date, else the read day. The "in the future" check catches both.
  - (2026-12-21) A matter introduced on a meeting day still to come: Chicago's Clerk lists ordinances submitted for the next
    Council meeting with that meeting's day as their introduction (O2026-0030791, introduced 2026-12-22, read the 21st).
    states/chi/convert.py leaves them out until the day. The wording check's "dated after today" caught it.
  - (2026-12-21) A term's leftovers filed as failures: Chicago's Clerk records every matter left from the old term as
    "Failed to Pass", without a roll call, at the new Council's first meetings (617 in May 2023). Read as votes, they'd
    be "voted down"; states/chi/convert.py reads a failure with no roll call dated after the term's end as the term
    ending. data_check's LOOK "first committee ... voted down" and the endings count show it.
  - (2026-11-22, a coverage audit of the live site) A copy on the owner's computer that GitHub's doesn't match: CO's local
    data had every floor vote, GitHub's none, because pages a download can't save (about 900 committee voice votes) were
    read again first every run until time ran out. Save what a page says even when it's "nothing to record", read the most
    important records first, and compare a state's live pages with a local build (`copy-data.yml` hands GitHub's copy over).
    The check fails when under a fifth of the bills that passed a house have a floor vote.
  - File names that collide: PA's House and Senate roll calls are both numbered from 1 (`rcNum`), and files named by the
    number alone kept one house's out; the Senate's votes showed tallies without names. The check fails when one house's
    split floor votes name members far less often than the other's. And files downloaded but never read: MO's House
    Journals were fetched all along while the converter said they weren't.
  - Contacts emptied after an election: SD's API cleared the outgoing session's emails and phones; Open States' "current"
    file (NV's emails) moved to the members-elect. A refreshed list keeps the last copy's fields; the check fails when the
    current session's contacts have email (or form), phone or page for under half the members (`CONTACT_GAPS` lists what a
    state's sources never had). Smaller losses (SC's 17 phones, 2026-11-30) are the daily contacts audit's
    (tools/contacts_audit.py: member by member against the last audit).
  - Page wording built from written-out lines: billfacts.js's `plainAction()` turned Congress's "Referred to the Committee
    on ..." into "Referred to the The Committee On ... Committee" in every status row; Maine's own lines say "the The
    Majority ... Report". The check fails on "the the" in history lines.
  - (2026-11-22) An aggregator's hearing list that keeps canceled hearings and names the wrong committee: LegiScan's
    Tennessee `calendar` field kept 218 hearings of 2025-26 after the bill was taken off notice or the meeting canceled, and
    named the wrong committee on 1,021 of 6,985 (mostly "Senate Revenue Subcommittee of Finance, Ways & Means"); Rhode
    Island's kept hearings the history postpones. The bill's own history ("Placed on s/c cal ... for 3/18/2026", "Taken off
    notice") decides (states/legiscan_convert.py's `history_meetings()` hook). Look in histories for announced meetings when a
    state's agenda source is missing or weak (Tennessee's House hearings were only there).
  - (2026-11-22, when roll-call PDFs were read in MS, KY, MD, MA, MI and TX's HRO reports) A total that disagrees with its
    own names: MS's override vote on HB 1924 of 2026 lists seven absent members under "Total--5" (110 + 0 + 5 + 7 = 122, the
    whole House). Keep names only when every group adds up, or the yeas and nays do and every seat is named once. And the
    names must add up to the house: the check FAILs when a floor vote's ayes plus the members it names are more than the
    house's seats, and when a floor vote falls on a day the bill's history has no line for.
  - A watermark read as a name: MD's reposted roll calls are stamped "- COPY -" under the names (2026 Senate SEQ 6-8, 15).
    And roll calls dated by a legislative day weeks behind the calendar (MD: a Senate vote of April 10, 2026 is legislative
    day March 24): match and date by the day the history uses.
  - A bill's vote file holds every roll call on it: KY's vote_history.pdf lists amendment votes ("HB 1 HFA 6"), "Table",
    "Suspend the Rules" and "Previous Question" the same day as the passage, and two passages can have one tally on one day
    (HB 2 of 2026, Senate, April 1). Match on the bill's own number, the motion and the tally; give each roll call to one line.
  - A name with a comma in a comma-separated list: TX's HRO VOTE lines write "Curry, Garcia, Linda, Olcott" (CSHB 149 of 2025).
    Join a pair that is a member's name; drop a group whose names don't number its count.
  - A roll call whose column runs past its heading: the Michigan Senate Journal's Roll Call 217 of 2026 prints two yeas under
    "Nays—0". When a group has more names than its count and the group before is short by as many, they belong there
    (states/mi/journals.py). And MI House roll calls name only yeas and nays: the others come from that day's opening roll,
    kept only when it leaves exactly the right number of members.
  - A member list the legislature stopped updating: MS's ss_membs.xml (Last-Modified 2025-07-01) and member files still have
    members the November 2025 special elections replaced, while 2026's author lists and roll calls have the new ones (DuPree,
    Hartness, Crosby ...). The "names voting in the last four months aren't tied to a seat" LOOK found it.
  - (2026-11-23, an audit of every line the site writes in its own words; test/wording_check.js runs tracker.html's own
    wording code on every state's bills from data_check.py, "wording:" lines) Words that claim more than the record:
    - The second-year reset: "Sent back to committee for the new year" for every New York bill, while Assembly bills go back
      to the floor calendar (A836 of 2025) and some to a committee (A5577B: Ways and Means). Each state that resets
      passages says where from the record (`STATE.resetLine(b, short)`: NY reads the day's lines; WA's Rules Committee);
      the check fails on a state with resets and no resetLine, and on a line naming a committee or calendar the day's
      lines don't.
    - A committee vote's count isn't its result: a committee needs a majority of its members (CA's 8-0 with 11 not voting
      failed, AB 273 of 2021; TN's 4-3), a vote to reconsider isn't a vote on the bill (CA's "Reconsideration granted"),
      and a motion against the bill carries with its yeas (SD's "Deferred to the 41st legislative day" and "Tabled", 571
      votes in 2024-26; UT's "Held"; CO's "Postpone Indefinitely"): all read "Approved by". Votes on amendments in
      committee read as the bill's (PA's "Adopt Amendment", 9-12 "Voted down" the day it was reported). Converters keep
      only votes on the bill, turn round votes against it (as ND's), and give the result where the count says otherwise
      (vote[7]: "P"/"F", "RP"/"RF" reconsideration; CA, SD, LegiScan's `passed`). The check fails on committee votes
      read as carried on a day the record says the bill failed there.
    - "Signed into law" for laws the record doesn't show signed: AL's laws carry only "Became law: Act 2025-403"; NC's
      local acts aren't presented to the governor; UT's "Became Law w/o Governor Signature" was mapped to SIGNED; VA's
      "Enacted, Chapter N" (the governor's amendments accepted) was "SIGNED CHAP."; and
      stage 5's name "Signed into law" counted laws over a veto or without the signature. The page says "Signed" only
      with a signature line (`signedLaw()`); the check fails when a profile names stage 5 "Signed ..." and a law isn't.
    - "Approved by committee and sent to the floor" for bills taken out of committee (NY's Senate "COMMITTEE DISCHARGED"),
      reported without a recommendation (NV, NM, MN, WV), placed on the calendar "without going to a committee" (SC, a
      fifth of its floor dates) or with no committee step at all (Congress's Senate calendar, MA's "Rules suspended"), and
      UT's "Substitute Recommendation" followed by a failed motion to recommend read as a report (HB 109 of 2024 died in
      committee). `floorLine()` reads the record: an approval that day or in the two weeks before, else what it shows.
  - (2026-11-26) A column a year's bulk file stops filling: VA's 2025 BILLS.CSV has no Approved flag or Chapter_id on any
    bill (721 laws without a chapter), and parties read for the current session only (VA 2023-25 and 2027: 0%). Fall back to
    the history's line, and ids shared across sessions. The check FAILs when a recent session's chapters, sponsor parties or
    named split floor votes fall far below another session's. (A falling share of floor votes naming anyone isn't one: DC
    lists only members not voting yes, so unanimous votes name nobody.)
  - (2026-11-26) A first passage read as alive after the next Legislature let it die: NV's AJR 6 of 2023 (the National
    Popular Vote Compact) showed "Passed the first of two rounds", the road's "Voters" next, though the 2025 session let it
    die in committee. A state's own record of the second round decides (NV: the next session's "All Previous Session
    Bills", read into the first passage's record: `lapsed`, `passedAgain`), else the first passage's linked version in the
    next Legislature that didn't pass, once that Legislature's time is up (`STATE.amendmentNext`, billfacts.js's
    `lapsedOf()`: "Died: not passed again in 2025"). Never the calendar alone: second passages aren't always linked (NY's
    S517 and S360 of 2021 and S2414 of 2017, VA's SJ 231 of 2023, IA's flat tax of 2024 were passed again, unlinked). The
    wording check FAILs on a two-round state without `amendmentNext` or a first passage whose linked version didn't pass
    shown alive, and LOOKs at first passages still alive after the next Legislature with no record of it there.
  - (2026-11-29) A line in one house's journal noting the other's passage, read as this house's: MI's Senate journal
    writes "PASSED BY HOUSE WITH IMMEDIATE EFFECT" when a House bill arrives, and convert.py's `startswith("PASSED")`
    counted it as the Senate's passage (192 House bills of 2023-24 and 472 of 2025-26, HB 4001 of 2025, showed "Passed the
    Senate"; its "conference report adopted by Senate", in the House journal, was the House's too). Count only the
    converter's own passage words (`PASSAGES`) and take the house a line names. The check FAILs when over a fifth of the
    bills shown as last passed by a house have no floor vote there and one that carried in the other house (LOOK below:
    Maine's Senate passes most bills without a roll call).
  - (2026-11-29) A flag read by a word inside another value: NC's converter took a bill as local when its attributes
    contained "Local", so "Public; Contains Local Appropriations" (about 700 bills a session, the budget among them)
    were local bills: narrow, out of the statistics, and hidden by "Hide bills about other places". Split the list and
    compare whole items; the check FAILs on a session (200 bills or more) where most bills are about one place.
  - (2026-11-29) An aggregator's old histories with lines missing: LegiScan's Maine datasets of 2015-22 lack Senate
    enactments (40 laws of 2015-16 showed as passed one house), overrides, whole records (LD 198 of 2015, a law, "in
    committee"), and count pocket vetoes as laws (four of March 2020). Compare a light file's laws with the session laws'
    own statistics, per series, and settle each bill from its official page (states/me/light_fix.py; the light LOOK line
    gives the counts to compare).
  - (2026-11-30) A file holding two measures with one number: Washington's web service answers a number with every
    measure that has it, so bills/HB2081.json of 2023-24 held Initiative 2081 ("HI 2081", "SI 2081", parental rights,
    Chapter 4 of 2024) beside HB 2081 (home equity sharing, dead in Rules): the record showed the initiative's title and
    law (six files: HB 2081, 2109, 2111, 2113, 2117, 2124). `read_bill()` in states/wa/convert.py drops initiatives. Found by
    pairing companions: check_twins' converter line LOOKs at paired bills whose titles and summaries share almost no words
    ("unlike").
  - (2026-12-02) A clerk's test entry kept as a bill: LegiScan's Rhode Island copy has H 9999 of 2023-25 ("Test Test
    Test", "Test Bill", "JUST A TEST") and H 6534 of 2025 ("TEST 2222222"), all shown on the site; Open States' Oklahoma
    2019 has "Test HB9000" to "Test HB9009" in its light file. states/legiscan_convert.py's `test_bill()` and
    build_data.py's `TEST_TITLE` (light records) leave out a record whose title is only "test" (with "bill", a number or
    more "test"); data_check FAILs on one in a full session and LOOKs at one in a light file.

- **A failed command stops the rest of a GitHub step (2026-12-03).** Steps run under `bash -e`, so a job line written
  `python3 states/al/fetch.py; al=$?; python3 states/al/contacts.py && exit $al` stopped at fetch.py's failure (alaleg.gov
  refusing since 2026-12-02) and contacts.py never wrote Alabama's newly seated members; New Jersey's line skipped
  Virginia's download the same way whenever New Jersey's failed. Write `x=0; a.py || x=$?; b.py && exit $x`.
  test/check.sh fails on the old form in .github/states.json and the workflows.

- **A section a bill adds reuses a number (New York, 2026-12-03).** A bill's law code says "Add §837-y, Exec L", but the
  Senate's copy of the Executive Law already has a § 837-y (the Office of Gun Violence Prevention, from another law; A5736's
  is on police officers fired for misconduct): drafters pick the next free number when they write a bill, and whichever
  passes first takes it (the other is renumbered when it passes). In 2025-26, 1,519 of the 9,754 sections unsigned bills
  add (15.6%) had a number already taken. Looking the number up would show the other section's heading and link. Rule
  (states/ny/law_refs.py's `compact()`): a section a bill adds gets no heading or link unless the bill is law.
  test/data_check.py FAILs on an added section of a bill not yet law shown with a heading, and LOOKs at how many reuse a
  number, how many law codes read whole (FAIL under 80%) and how many amended sections have a heading (FAIL under 95%
  once the headings are downloaded).

- **An amendment the Governor signs (Maryland, 2026-12-03).** A constitutional amendment that also changes statutes is
  signed like a law, its status "Approved by the Governor, assigned a chapter number, enactment subject to constitutional
  referendum": HB 604 / SB 28 (state employees' arbitration) and HB 2100 (election districts) of 2026, Questions 1 and 3
  of November 2026, read as laws because states/md/convert.py took any signed bill for a law. Rule: a ConstitutionalAmendment
  bill whose status says "subject to constitutional referendum" goes to the voters (stage 3, "const"). The converter's
  `source_checks()` (run by test/data_check.py) FAILs on a chaptered amendment shown otherwise. Other states' sources
  carry no such flag; where an amendment is a bill (Pennsylvania, Maryland) the converter decides it.
- **Fiscal notes whose tables say more (or less) than they mean (2026-12-03, notes/fiscal-notes-survey.md).** A note's
  table can read plainly and still mislead: Louisiana's HB 593 of 2026 shows $1.54 million a year, but its explanation
  calls the cost indeterminable; Virginia's SB 757 of 2026 totals $62,709 a year, but one agency's cell is "$14,600 /mtg"
  (per meeting, not counted); Utah's SB 187 of 2025 costs the General Fund $7,500 and other funds $51 million; North
  Carolina's "No Fiscal Impact" is the General Fund's (HB 1123 is paid from university receipts); Texas's HTML has a soft
  hyphen in "Two-year". Rules (each states/<st>/fiscal.py): the words around the table are read too (indeterminate,
  unknown, could, up to, "/" cells: no headline), the fund is named where it isn't the whole state, Louisiana's figure must
  match the note's own code line, Utah's link stands alone when most of the money is in other funds. test/data_check.py
  (`check_fiscal()`) LOOKs at each session's linked notes and headlines and FAILs on a headline not in the panel's words
  (fiscal_common.py's), a non-https address, or a newest session that links none when earlier ones did.
- **"What it does" says a paragraph twice (Utah, 2026-12-03).** Utah's text is the General Description, then the
  Highlighted Provisions' bullets, and a one-item bill's bullet is often the description again ("This bill amends the
  formula for necessarily existent small schools funding." / "Amends the formula for ...", HB 396 of 2025; about 4% of
  each year's bills); the description is also the record's summary, which the panel shows just above the text, so
  HB 11 of 2026's first sentence showed twice. South Carolina's texts made from the official title said a clause once
  for each section amended ("Removes obsolete provisions." twice, H 3021 of 2025; about 2.5%). Two paragraphs are the
  same when they match ignoring case, punctuation and a leading "This bill" (states/lead_first.py's `para_key()`). Fixes:
  Utah's `what_it_does()` and South Carolina's `purpose()` leave out the repeats; build_data.py's `bill_texts()` says a
  paragraph said twice in a row once, for every state (`drop_repeats()`: only sentences, not under a heading, and not a
  repeat further down, which long analyses rightly have: Kansas's "No other testimony was provided." for each committee,
  Louisiana's "New law retains existing law."); the panel leaves out a paragraph that only says the summary again
  (tracker.html's `paraKey()`). test/data_check.py FAILs when over 1% of a session's texts say a paragraph twice in a row
  and LOOKs with examples below that (Missouri's SB 1116 of 2026 and New
  Jersey's A5327 of 2026 in their sources).
- **A typo in an official address (2026-12-03):** Rhode Island's House Small Business committee page gives its clerk's
  address as "HouseSmallBusiness@rillegislature.gov" (the Legislature's domain is rilegislature.gov): a testimony draft to
  it would bounce. states/committee_emails.py takes only the Legislature's own domain (that committee gets no email row
  until the page is fixed), and test/data_check.py FAILs on any agenda testimony address whose domain is a letter or two
  off the domain the state's legislators' addresses use.
- **A veto overridden later, still shown as a veto (2026-12-03, states/overrides.py).** Massachusetts 2021-22's older-years
  records showed 22 vetoes; 17 had been overridden or re-enacted and were chapters of the session laws (H4005-H4018 and
  others), 103 laws were missing and 27 bills the governor returned with amendments counted as vetoes. The same trap,
  found by reading every vetoed record's history after its last whole-bill veto, in every state and session shown:
  Idaho 2023's H 292 (the full site: 2023's pages put the override's tally on the vote line itself, "House vote to
  override veto - PASSED - 58-12-0", and states/id/convert.py read the tally only from the next line; chapter 200);
  Kansas 2015-16's SB 117 and SB 280 and Hawaii 2015-16's SB 2077 (LegiScan's datasets: no "veto overridden" progress
  event, only the history's "Motion to override veto prevailed" in each house); Kansas 2021-22's SB 355 and HB 2448,
  Maryland 2017's HB 978 (chapter 29) and Utah's HB 198 and SB 171 of 2018 and HB 11 of 2022 (Open States' files: the
  override lines unclassified, Utah's naming no house); Hawaii 2021's HB 54, HB 1299 and SB 589 (vetoed, passed again
  in the special session and signed as its Acts 6, 9 and 8: states/hi/convert.py let a veto stand over any Act without
  two override votes). Also found on the way: Massachusetts's full converter dropped three chapters' bills whose
  document-list titles lack "An Act" (H4649, "An authorizing the city of Somerville ...", chapter 106 of 2024; H5077,
  chapter 248 of 2024; H5601, chapter 271 of 2026). Fixes at the cause: legiscan_records.py and openstates_records.py
  call `overridden()` on the history (both houses' override lines after the last veto; lines naming no house count one
  house each when none names one); light files already written are checked with `python3 states/light.py --overrides
  ST [SESSION]` (the source read again: LegiScan's kept zips, never a query from the owner's computer; Open States' file
  downloaded; the converter's LegiScan states, Maine, Tennessee, Rhode Island, Oklahoma, Vermont and the District, on
  GitHub: `gh workflow run light-history.yml -f state=ok -f overrides=true`), which notes each session it checked in
  states/<st>/light_overrides.json. test/data_check.py FAILs on a vetoed record whose history, after its last whole-bill
  veto, names a chapter or act, a signing, or override votes in two houses (`after_veto()`; a later day only: Minnesota
  numbers vetoed bills' chapters on the veto's day); a light record keeps no history (and its keyDates[5] isn't a law's
  date everywhere: North Carolina's is one house's override), so it LOOKs at light files from LegiScan or Open States
  whose vetoes were never checked (not in that file). Not changed, on purpose:
  Illinois's amendatory vetoes and New Jersey's conditional vetoes the Legislature didn't accept are vetoes (each
  constitution treats them so); Massachusetts's governor's amendments never taken up are stage 3 (its governor's
  amendment returns the bill to the Legislature, it isn't a veto).
- **A LegiScan copy behind the legislature (2026-12-14).** Rhode Island overrode the veto of H 7183 / S 2260 of 2026
  (building energy benchmarking) on 2026-12-01; LegiScan's copy still ended "Vetoed by Governor" (2026-06-24), and the site
  showed a veto for two weeks. LegiScan reads a finished session's bills rarely, and a bill's master-list line alone (the
  change between full reads) can miss a later step. Also found: Oklahoma's HB 4126 of 2026, whose LegiScan record stops at
  its committee report (2026-02-26, the same change_hash in the master list) though it passed the House 91-5 on 03-25 and
  went to the Senate; Maine's LD 1223 of 2025-26 with no history lines at all in LegiScan's copy. Since 2026-12-14
  Tennessee, Oklahoma, Maine and Rhode Island add Open States' lines LegiScan lacks (states/openstates_actions.py,
  states/LEGISCAN.md). test/data_check.py's `check_openstates()` LOOKs at how many lines and bills Open States added and how
  many bills were over 7 days behind in LegiScan's copy (and how many of those still are on the page), and FAILs on a bill whose Open States lines say it became law
  (signed, without signature, "Effective Notwithstanding Governor's veto") that isn't stage 5 after the merge.
- **A lead from a bill's text that is only a definition or a tie-bar (2026-12-03).** Texas's 'In this section,
  "homeless individual":' then "(1) means an individual who: ... (i) a supervised ..." (HB 440 and five more, 2025 and
  2027) was quoted as the bill's lead: the definitions skip took "(i)" for the next lettered subsection, and the
  boilerplate pattern wanted "means" right after the term, not a colon. Michigan's "This act is subject to the electronic
  smoking device recycling act." (SB 1243-1245 of 2025) is a tie-bar. states/billtext_lead.py now skips a one-term
  definitions list (a roman "(i)" after a "(B)" is a list item; a letter only after an "(h)"), takes 'term": (1) means' as
  boilerplate and the tie-bar too. Measured on the kept sections: TX 18 leads changed (12 bills that had none now have
  one), MI 14 (list items like "Is used for ..." replaced by the section's rule), MN 1, GA, NC, AR none. Massachusetts's
  "Section 17E:- (a) As used in this section ..." kept its "- (a)" (`unnumber()` took the dashes off only before the
  section number), so the definitions weren't seen (S 717 and S 2883 of 2025); with the definitions list skipped too,
  141 of its 8,146 leads changed (74 bills that had none have one, 2 lost a list item). Alaska's "(j) In this section,"
  with the list on the next lines (HB 233, SB 144, SB 6 of 2023) is a definitions heading too: 3 leads gone, 3 better. The data check's "leads from
  bill texts: boilerplate" / "repeats the title" lines caught them.
- **A member source that switches to the members-elect inside the session's own file (2026-12-03).** Pennsylvania's
  feeds list the members-elect from December 1, and contacts_2025.json was rewritten with them: 2025-26's roll calls
  lost 29 members' seats (12.4% of named votes untied, 9.7% by names still voting, near the FAIL). The session's file
  must keep the members who sat in it; the members-elect go in the next session's file (states/pa/NOTES.md). The data
  check's "named votes aren't tied to a seat" and "names voting in the last four months" lines caught it.
- **A download that reads only what changed, and a source that fills a meeting in over days (2026-12-03).** The
  District's LIMS list (BulkData) gave the December 1, 2026 legislative meeting's readings, amendments and
  postponements on the 1st, 2nd and 3rd (B26-0100's "Final Reading" reached it between 17:00 and 19:00 UTC on the 3rd);
  fetch_lims.py re-read each bill as its list entry changed, but the checked publish of 18:59 UTC was built from the
  16:55 run's copy, and the accuracy check (20:23) found six bills "stale". No read was missed; fetch_lims.py now also
  re-reads, once a day, the details of every bill whose newest line is under 10 days old (a vote or document can reach
  the details without a new list line), runs even when legiscan.py fails (`&&` had made it skip
  then), and re-reads every bill's details once (REREAD_ALL_BEFORE). The data check's new `freshness()` hook (a
  converter's own list of what's behind; the District's in lims_source.py) FAILs when the list was last read hours
  before the job last succeeded, when over 10 bills' list entries changed with their details unread, or when bills'
  details hold a meeting action newer than the list's last line (the list lagging), and LOOKs at a running period with
  no new line for three weeks. Another "changed only" download (Vermont's API) can add a freshness() the same way.
- **A lettered number that is its own record (2026-12-03).** Agendas and videos are looked up by a version's number
  without its letter ("S1234A" -> "S1234"), so Nebraska's A bills ("LB13A", the money for LB13) took LB13's hearings,
  and the data check called the A bills' video lists strays. Nebraska's get_video.php answers an A bill with its bill's
  own list, card for card (all 16 of 2025-26): states/ne/convert.py's videos() leaves those out, build_data.py's
  `named()` keeps the letter where the lettered number is a record and the unlettered one another record, and the data
  check FAILs a lettered bill holding its bill's whole video list. The same lists are wider than the bill (LB13's had
  five committees' hearings; 789 of 1,195 committee cards were in committees the bill wasn't referred to): videos()
  keeps a committee card only on the bill's hearing day in a committee it was referred to, and a floor session only on a
  day of floor action (states/ne/NOTES.md). The data check FAILs when over a tenth of a state's bills with videos have
  hearings in four or more committees of one house (Nebraska's old lists: 64 of 300; Alaska's and Nevada's bills see
  three across two houses).
- **Titles written in capitals (2026-12-04).** Some sources and years write titles in capitals (Illinois's short titles
  before 2021, Arkansas's before 2023, South Carolina's 2017 light titles and 2019-21 summaries, Mississippi's long
  titles with one lower-case "and"): the build shows them in sentence case (states/allcaps.py, docs/features.md). The
  data check runs each session's titles through the same Fixer and FAILs when one would still be shown in capitals; the
  original is kept as `titleCaps`. Known and left for now (2026-12-04): names with no mixed-case source anywhere stay in
  lower case: Rhode Island's "roger williams medical center", "our lady of fatima", "claiborne pell elementary school";
  Arkansas's "aspire scholarship program", "compact of free association islands"; South Carolina's "supplemental
  nutrition assistance program"; partial names from another bill's phrase ("the alcoholic beverage Control Board",
  "an all Terrain Vehicle").
- **A committee's vote to report, before its written report (2026-12-04).** Congress's House committees mark up a bill
  and vote it "Ordered to be Reported"; the written report (code 5000/14000) can come months later or never. The
  converter treated the bill as still in committee until the report, so 163 bills of the 119th that their committee had
  approved read "In committee" on the issue pages (H.R. 3168, ordered reported Jul 21, 2026) while their status said
  "Committee voted to approve it". states/us/convert.py now takes the bill out of that committee at the order (the floor
  once no other committee has it; `commFate` "passed"). test/data_check.py FAILs on a bill whose history has an
  "Ordered to be Reported" line and whose record still says it never left committee. (Its first run caught the fix's
  own miss: the Senate writes "Committee on Indian Affairs. Ordered to be reported without amendment favorably.", the
  order mid-line; 37, 6 and 62 bills in the 117th-119th. The converter now finds the order anywhere in the line.)
- **A row's latest step naming the bill itself, or a procedural note (2026-12-05, the owner).** (a) New York's twins as
  one record: A9349B of 2025 took S8623B's place in the Senate, and S8623B's own "SUBSTITUTED BY A9349B" (a day later
  than A9349B's "SUBSTITUTED FOR S8623B") was the latest action, worded "Replaced by the other house's version, A9349B"
  on the row A9349B leads. billfacts.js's plainAction() now words it from the record's "SUBSTITUTED FOR" line: "Took the
  place of the other house's version, S8623B". (b) Congress's House floor notes are actions: HR 1849 of 2025's row read
  "ASSUMING FIRST SPONSORSHIP - Mr. Murphy asked unanimous consent ..."; they're in states/us/profile.js's `routine` now
  (ASSUMING FIRST SPONSORSHIP, UNANIMOUS CONSENT REQUEST, ORDER OF PROCEDURE, CORRECTION TO ENGROSSMENT, CHAIR
  ANNOUNCEMENT, ...), so the row names the step before, and the status rows' news is cut to a row's line (newsWhat()'s
  cutStep(), as tracker.html's shortStep()). test/wording_check.js (in data_check) FAILs on a record whose line names its
  own number as the one that replaced it, on a row's latest step or news that is such a note, and on news over 81
  characters.
- **Congress: a discharge by petition read as committee approval, and a rejected motion to proceed read as "Awaiting a
  floor vote" (2026-12-05, the owner).** S.J.Res. 204 of the 119th, a Congressional Review Act resolution: "Senate
  Committee on Environment and Public Works discharged, by petition, pursuant to 5 U.S.C. 802(c)" (Sep 15) put it on the
  calendar, and the road showed "✓ Committee"; then "Motion to proceed to consideration of measure rejected in Senate by
  Yea-Nay Vote. 36 - 51" (Dec 3), and it still read "Awaiting a floor vote" with "63% of bills that reach the Senate
  floor pass it". Now the line reads "Discharged from the Senate ... Committee by petition", the road marks that
  committee "Committee skipped" ( tracker.html's dischargedByPetition()), and states/us/profile.js's endedNote() stops
  a bill whose motion to proceed was rejected with nothing after it on the floor: "The Senate voted not to take it up"
  ("The Senate voted 36–51 not to take it up, Dec 3, 2026."), no floor odds, with a line on the Review Act's fast track
  for those resolutions. test/wording_check.js FAILs on a bill at stage 0-1 whose last floor step is such a rejected
  motion and that no endedNote stops.
- **Meeting names that name no house, history lines dated by a journal still to come, videos for measures that aren't
  records (2026-12-04's checked publish).** Arkansas's bill pages write some meetings as its meeting list does ("JBC -
  Special Language", "Public Retirement - Social Security Programs - Joint", "CITY, COUNTY - LOCAL AFFAIRS COMMITTEE-
  HOUSE", "Education Committee House and Senate", "Advanced Communications - Information Technology Commitee"): 144 video
  entries of 2023-26 failed the video check's "House Committee" form. states/ar/convert.py's `meeting_label()` puts the
  house first, takes a missing one from that day's meeting of the same committee in ScheduledMeetings.txt, and leaves
  out the two it can't place ("Members Own", a bare "House Committee Meeting"). Michigan's `historydate` is the day of
  the journal that prints the line, so a line written between session days carries the next one: 26 bills of 2025-26
  had "bill electronically reproduced 12/03/2026" dated 2026-12-15; states/mi/convert.py's `day_of()` gives a line
  dated after today the day it names. North Dakota's fetch reads every measure's video page, so 51 of 2025's 1,071
  video lists were concurrent resolutions that aren't records (HCR3001 ...); states/nd/convert.py's videos() keeps only
  the records' numbers. All three were caught by existing checks (the video form, future dates, video strays).
  - A re-referral written a second way (2026-12-05): Tennessee's House writes "Re-ref. Finance, Ways, and Means
    Committee" (about 60 lines in 2023-26), which states/tn/convert.py didn't read as a referral, so HB 16 of 2025 showed
    "now in Calendar and Rules" while it waited behind the budget in Finance, Ways and Means. Now read; 17 records
    changed. Caught by reading bills for the money step; data_check's existing referral checks don't see it (a missed
    line leaves a plausible step), so read a few bills that went back to committee when a state's wording is new.
- **A change log read as a list (Arizona's web service, 2026-12-05).** The service's documents answers
  (DocumentsByDocType, DocumentsFromDate) are a log: a re-posted file is a "D" row then an "A" row, updates are "U" rows,
  and the same document appears several times (2026: 5,468 rows for 4,774 documents). Read as a list, a bill would show
  each document twice and deleted ones would stay. states/az/summaries.py keeps the latest row per bill and address (by
  Item) and drops deletions; data_check fails on an address twice in a bill or under two bills, a document whose latest
  row is a deletion or that isn't in the log, an undated note or an address off /legtext/. The notes also vary ("2/24/2026"
  with one digit, a few with no date): padded, or given the day posted.
- **A scheduled date in History (New York, 2026-12-05).** History's last line, for a bill on the governor's desk, was
  the estimated due date (`STATE.dueLabel`, in gold), and the fold counted it as a step: A563A, sent Dec 4, read "9 steps,
  last Dec 16, 2026" on Dec 5, as did all 123 New York bills on the desk (and every current desk bill in states with a
  `govDeadline`). History now holds only what happened; the due date is in the Next block's head ("the governor decides ·
  by about Dec 16", its estimate a dotted word: `dueTip()`). test/wording_check.js (via data_check) fails when
  historyBlock() reads `b.due` or `dueLabel`, and when a record has a step, key date or vote dated after today.
- **Two copies counted as one bill passed both houses (Washington, 2026-12-05).** A joined record (twins, same-as bills,
  companions) took each house's passage from either bill: states/twins.py's merge_twins() OR'd the passage flags, New
  York's and New Jersey's groups, LegiScan's companions (Tennessee, Rhode Island ...) the same, so a House bill the House
  passed and its Senate twin the Senate passed, neither taken up by the other house, read as passed both houses (WA HB
  2120 of 2025-26; light totals: Washington 2017-18 722 past both houses, 686 by one bill). The owner's rule: passed both
  houses only where one bill did. Each version now keeps its own passages ("passes": "S", "A", "SA"), such a pair keeps
  the lead's own and is marked `stalledPair` (twins.py's `stalled()`; the panel's line under the road: "Each house passed
  its own copy; neither passed the other house."). The light files written before were repaired from each file's last
  version before its pairs were made (Washington, Mississippi, Alabama), else from the versions' own status words (Rhode
  Island, New Jersey, Florida 2016; a house with two passages left as it was: RI H 7099 of 2024 passed both in different
  versions). data_check's `check_stalled_pairs()`, on every state and light file, fails on such a record counted as
  passed both, or not marked, or marked when one bill did pass both.
- **A stalled pair's panel telling the other copy's steps as the lead's (2026-12-06, the owner: NY A6448 / S4417).**
  The road drew the record's passage dates, both copies' together, and the version's committee: NY A6448's Senate lane
  read "✕ Committee ✓ Floor" (the Senate's passage was S4417's, in June 2025, reset in January 2026), WA HB 2120's Senate
  committee "✕" though Ways & Means reported it on March 2, 2026; the line didn't say the other copy's vote had been
  reset. Each copy's own facts now come from its own history (states/roadfacts.py), the line and road read only those,
  and data_check's `check_stalled_panels()` runs tracker.html's stalledNote() and stalledLanes() on every pair
  (test/stalled_check.js) and fails on a passage, reset, referral or report the copy's history doesn't show, Floor ✓
  without the lead's counting passage there, or Committee ✓ in the other house without its report there. The same two
  faults were in every bill's road: a first-year passage reset in January still "Floor ✓" (New York, about 150-700
  bills a session; Washington, 40-80), and a one-number bill reported out of the second house's committee shown still in
  it while its committee reads "Rules" or the like (2021-26: UT 148, WA 146, TX 76, IL 52, NC 41, AK 33, KY 17, MD 9,
  CA 5, PA 4, OH 3, GA 2, MO 2, MI, MT and WV 1). A report counts only after a referral in that house and before any
  later hearing or referral to another committee there (states/roadfacts.py's second_report(): Maryland's second-house
  "REPORTED" dates come before the hearing; Texas's "Reported engrossed", New Hampshire's "Committee Report: Rereferred",
  West Virginia's "... and sent it on to Judiciary" and Louisiana's "RECOMMITTED TO FINANCE" aren't reports out).
  check_stalled_panels() on every pair (2026-12-06): 81 stalled pairs in 2017-26 (NY 38, US 10, TX 8,
  MD 6, HI, RI, WA 3, IL, VA 2, AL, GA, MS, NM, SC, WY 1), none with a claim its history doesn't back.
- **The road and status words against the bill's own record (2026-12-06, test/panel_check.js's checks 4 and 6, the
  owner's decisions).** `roadOf()` drew a house's committee ✓ whenever that house passed the bill, a committee that
  approved a bill as ✕ once it sat in Rules, and Maine's second house ✕ after both engrossed it. Now:
  - **Held in Rules:** a bill its committee approved and sent toward the floor (`dates.floor`), then sent to or held in a
    Rules committee (Illinois's Rule 19 re-referrals and Assignments, New York's end-of-session "COMMITTED TO RULES",
    Washington's X file) or with nothing after it, shows Committee ✓, Floor ✕ ("Held in the Rules Committee; never got
    a floor vote."), its status "Held in the Rules Committee; never got a floor vote" and its Next line the same
    (BillFacts' `heldOf()`). Sent from Rules to another policy committee, it's back in committee; approved by Rules
    since (Missouri's "The Rules - Legislative Committee voted do pass"), "Approved by committee; never got a floor
    vote"; a policy committee named for rules too (Idaho's "Judiciary, Rules and Administration") isn't a Rules
    committee. One that passed before the end-of-year reset, or whose passage was reconsidered (New York's S4408A of
    2025-26), did get a vote: "Held in the Rules Committee", without "never got a floor vote". A passage that still
    counts isn't held (Utah's HJR 25 of 2026, stage 0 though the House passed it). The other house's own copy of a
    joined pair, reported and then held in Rules (Wisconsin's AB 229 beside SB 227 of 2025-26, New York's same-as
    bills), shows the same in that house's lane (`heldVer()`).
  - **Maine:** both houses' engrossment drawn as both floors ✓ and "Enactment" as the step not taken; status "Engrossed
    by both houses; never enacted" (`STATE.engrossedBoth`). A bill killed before the Legislature ended ("Placed in
    Legislative Files (DEAD)" on another day) says when and how (`endedNote()`: HLD532 of 2025-26, Jun 18, 2025).
  - **A committee that didn't act:** a house that passed the bill with its committee discharged, under suspension of the
    rules with no report, never referred, or referred only for printing shows "Committee skipped", not ✓
    (states/roadfacts.py's `committee_skips()`: Congress's S195, HR1011, HR1721; Idaho's H931; Michigan's SB596).
  - **The second house:** referred and not reported, in committee; reported against it ("Inexpedient to Legislate":
    New Hampshire's SB211), stopped in committee; Kentucky's last-day "taken from the Orders of the Day; recommitted"
    isn't a new referral (SB124). A record whose companion stopped before the passage (Minnesota's "Replaced by HF
    3131") reads the other house's steps from the passed bill's own history (HF3131 of 2025-26: referred to the Senate
    Transportation Committee, not reported). Wyoming's failed introductions read "Failed introduction" (HB110); Vermont's
    "relieved ... and committed to" names the new committee (S46); Massachusetts's refusal of the other branch's
    amendment ("NON-concurred") leads to a conference, not the refusing branch's vote. Congress's "Received in the
    Senate. Read twice. Placed on Senate Legislative Calendar under General Orders." was shortened to "Received in the
    Senate and read twice", so 29 bills of the 119th (H.R. 755) read as held at the desk ("Next: the Senate sends it to
    a committee") instead of on the Senate's calendar; the line now keeps "; placed on the calendar" (2026-12-07). A
    one-number bill only referred to the second house's committee names that committee in its ✕ tip, not the version's
    own, which may be back in the first house's (Washington's SB 5081 of 2025-26 read "the House Rules Committee").
- **Roll calls and floor actions as change logs (Arizona's web service, 2026-12-05).** The vote answers
  (StandingVote*, FloorVotes*) and FloorActionsByBill are logs too: each roll call is an "A" row, then a "U" row each time
  it is rewritten (2026: 13,974 committee roll-call rows for about 2,700 roll calls; 1,720 floor rows, 47 repeats; HB 2949
  of 2025's Senate third reading is in FloorActionsByBill six times), "D" then "A" when re-posted (SB 1763 of 2026), and
  "FromDate" is the day a row was written, not the vote's. Read as lists, a bill would show the same passage several times.
  states/az/fetch_service.py's `reduce()` keeps the newest row (highest ID) of each bill, committee, referral and action
  time and drops one whose newest row is a deletion; data_check fails when a built record holds a roll call from a
  replaced or deleted row, or two floor roll calls of the same minute and votes.
- **A change of sponsors as a bill's latest action, dated by the last line (2026-12-06).** The status rows (Your bills,
  the front page's Your bills, /list/), the issue pages and the bill pages took a bill's news from the state's `routine`
  alone, and its day from the last action whatever it was. So a change of sponsors was the news ("Sponsor Removed Sen.
  ..." on Illinois's HB3428 of 2025, a law since August 2025, dated 2026-02-18; Michigan's "SENATE CO-SPONSOR(S) NAMED:
  ..." and "Rep. ... removed as cosponsor"; Oklahoma's "Remove Representative ... as principal House author and
  substitute with ..."; Vermont's "Request to withdraw as cosponsor"), and a row named one step with another line's day
  (Congress's HR 1849 of 2025: "Referred to the Ways and Means Committee · Feb 4, 2026", the day a new first sponsor was
  named; the referral was March 5, 2025). billfacts.js's `AUTHORS` (the one list; tracker.html's AUTHORSHIP is it) now
  has every state's sponsorship wording found in the published data (IL's "Added Co-Sponsor"/"Chief Sponsor Changed to",
  MI's, OK's, TN's "Sponsor change.", TX's "Co-author authorized", WI's "withdrawn as a coauthor", Congress's ASSUMING
  FIRST SPONSORSHIP and a line that is only "Sponsor introductory remarks", not a referral carrying them), and
  `newsDay()` and `latestNews()` skip it as realStep() did. The day each view shows is the news's (the status row's
  13th column; issue rows' day from bill_labels()), as the state's Bills list already did: 41,809 bills of 454,767 in
  the published 2023-26 data changed day, 41,798 of them to the day their state's Bills list row showed. Not skipped:
  the bill withdrawn, deferred or a hearing canceled at its sponsor's request, "Amended by the sponsor". Louisiana's
  `routine` read "The House vote" as a prefix and hid "The House voted it down, 68-30" (77 bills): it is "vote:" now.
  test/wording_check.js (via data_check) FAILs when a row's step or a status line is a change of sponsors, found by its
  words (a sponsor or author word with added, removed, named, changed, withdrawn, substituted ...), not by AUTHORS, so
  new wording is caught.
- **Hearings skipped as paperwork (2026-12-06, the owner's decision).** States' `routine` lists (the lines that aren't
  news) held hearings and committee meetings: Alaska's "Heard and held", Maryland's "Hearing (...)", Connecticut's and
  Missouri's public hearings, Iowa's subcommittee meetings, recommendations and "Tabled until future meeting",
  California's hearings set, postponed and canceled, and the like in DC, DE, FL, HI, IL, LA, MA, ME, MT, ND, NE, NH, OR,
  RI, SD, TN, TX, Congress (hearings, mark-ups), VA, WA and WV. So a bill heard and held read "Referred to the Finance
  Committee" with the referral's day. The owner: hearings scheduled, held, postponed or canceled are news ("someone who
  saw 'Hearing Feb 14' needs to know it moved"); only paperwork stays skipped (sponsor changes, reprints, clerical
  corrections). They're out of every `routine` now; billfacts.js's weightOf() ranks a hearing below any other step of
  the same day (Missouri's hearing and "voted do pass" of one day name the vote). California's "In committee: Set,
  first hearing. Hearing canceled at the request of author." was cut to its first sentence in a row; its profile's
  actionWords() words it "Hearing canceled at the request of author". About 10,400 rows changed (MD 3,278, TX 1,715,
  CT 917, MO 846, NE 296, IA 695, MA 638, TN 384, AK 375, CA 373, US 398 ...).
- **A joined record's step shown as the lead's (2026-12-06).** A record holding more than one bill (Maryland's
  cross-files, New York's same-as bills, Virginia's, Texas's and Tennessee's identical bills, Congress's companions)
  shows the first number; its latest step can be another's. MD HB 394's row read "Hearing (Education, Energy, and the
  Environment)", its cross-file SB 158's Senate hearing of Feb 18 (HB 0394's own, HearingDateTimePrimaryHouseOfOrigin,
  was Feb 12 in Government, Labor, and Elections), as if HB 394 had had it. billfacts.js's `copyOf()` finds whose step it
  is and `withCopy()` names it, "SB 158: Hearing in the Education, Energy, and the Environment Committee", in
  the rows, the Watchlist and the status lines (newsWhat()); History's "Every action" already lists each bill's actions
  under its number. 18,908 rows in the published 2023-26 data (NJ 4,657, NY 4,491, MN 3,373, US 1,898, TN 1,349, RI 857,
  TX 562, MD 384 ...). test/wording_check.js FAILs on a row whose step is another bill's and doesn't name it.
  The owner's rules (2026-12-07): the house follows the number only where the number doesn't name it (Maine's "LD");
  the governor's and the law's steps (signed, vetoed, became law, chaptered) take no number, being the record's
  (`lawStep()`; wording_check FAILs on either); of one day's steps, a house's passage, then a committee's report or vote,
  then a hearing, then a referral, and of two alike the bill's own over its twin's (weightOf(), realStep(),
  latestNews()). (Found with it: Connecticut's "PUBLIC HEARING" line is dated the day it was posted, its hearing day in
  the next column, "0218": convert.py dates a hearing held on its own day, "Public hearing", and words one still to come
  "Public hearing set for Feb 18", on the day it was posted. Nebraska's "Public hearing set for ...", Rhode Island's
  "Scheduled for hearing and/or consideration (03/04/2025)" and DC's "Notice of Public Hearing Published" are notices
  of the same kind, dated the day posted, with the hearing's day in their words.)
- **Roll calls read from a journal's printed page (South Carolina, 2026-12-06).** Once robots.txt barred /votehistory,
  South Carolina's roll calls come from the House and Senate Journals (states/sc/journals.py). Traps there: (a) the day
  list: the bills' histories don't link every day (the House's 2026-03-10, the budget's 62 roll calls, had no link), so
  every day with a history line is asked for; (b) which bill a roll call is on: the last item taken up, but the budget
  has only a heading, vetoes and Senate items come in other forms, and a bill's link inside other text (a proviso, a
  member's statement) isn't an item; (c) layout: two lines in one `<center>` ("Ayes 44; Nays 0<br>AYES"), a `<pre>`
  with a `<p>` in every row, names with no label, the printed page's anchors splitting a paragraph; (d) names: surnames
  with initials only where two share one, the Senate's "Johnson, Kevin", a new member printed as a blank; (e) the
  members who didn't vote aren't named: they're the members sitting that day, "E" only where the journal grants a leave;
  (f) a sitting past midnight is the day before's journal; (g) a Joint Assembly's elections printed in both journals.
  data_check (convert.py's `source_checks()`) fails when a roll call's names don't add up to its tally (apart from the
  journal's own blanks, journals.SHORT_OK), when a name fits no member or two, when a journal roll call and the same one
  saved from /votehistory disagree on a yea or nay (journals.KNOWN lists the 19 explained) or a saved one has no journal
  match (journals.UNMATCHED_OK, 14 of 4,207), and when more than 8 linked days a month old aren't read; it LOOKs at the
  counts.
- **Roll calls read from a printed Journal (Utah, 2026-12-06).** states/ut/journals.py reads floor roll calls from the
  daily House and Senate Journal PDFs (the vote pages are barred by robots.txt). Reading traps: page headers fall inside
  name lists (four layouts); "Representatives" on its own line, "Senators" on the label line or before the first name
  ("Senators Blouin N."); a short list after its label ("Absent was: Representative Mauga V."); columns one space apart
  ("Brammer B. Buss E."); names as "Adams", "Adams J.", "Hayes, S." or "Acton, C.K."; U+2212 hyphens; the Senate's consent
  to appointments, a roll call with no bill; members gone before the vote pages were read have no district there, so
  seats also come from the first day's certification of membership. The Journals' own slips: a tally printed after the
  lists before; a roll call not introduced; a member listed twice, or in two lists; an initial without its surname; the
  nays labeled "Absent"; headers with the wrong month; a tally that isn't the API's or the vote page's (13 in 2026, 8 in
  2025); two members swapped between lists with the tally right (1 in 2026, 14 in 2025, all in the Senate); and the last
  day's House Journal of 2025 never posted. test/data_check.py (journals.py's `checks()`): FAIL when a used name has no
  seat, when over 3% of a session's matched roll calls don't add up to their own tally (a reader gone wrong; fewer are the
  Journals' slips, LOOK, names not used), when over 1% disagree with a saved vote page (fewer, LOOK), and when over 5% of
  a session's recorded floor votes name no members though its Journals are read; LOOK for roll calls not matched to an
  API vote and those whose tally isn't the API's.
- **A date written day first in some files and month first in others (Utah, 2026-12-06).** The API's
  floorDebateList[].sessionDate of 2025 is "2/27/2025" in some bills' files and "27/2/2025" in others, for the same floor
  day (dayOfSession 37). Read month first, a day over 12 made 2025-27-02, which the page rolled over to "Mar 2, 2027"
  (HB 513; HB 478's "Jan 2, 2027"), and a day of 12 or under a wrong past day ("Jul 3, 2025" for Mar 7): 1,663 floor-video
  lines in 585 bills. The earlier future-date checks compared strings, and "2025-27-02" sorts before today. Fixed in
  states/ut/convert.py's `floor_days()` (each entry dated by its dayOfSession). test/data_check.py's
  `check_history_dates()` fails, in every state, on any History date (steps, key dates, votes, committee reports and a
  converter's `videos()`) that isn't a real day or is after the build day, and when under 80% of a session's floor-debate
  recordings fall on a day with one of the bill's steps (LOOK with the share otherwise); build_data.py leaves such
  videos out.
- **Readings dated by the legislative day, reports and votes by the calendar (Maryland, 2026-12-06).** The bill list's
  First/Second/ThirdReadingDate fields are each house's legislative day, which falls up to weeks behind the calendar late
  in the session (HB 1296 of 2025: third reading on calendar day 3/17/2025 was legislative day 3/09; the Senate's first
  reading 3/02 was also 3/17), while ReportDate, the hearing and the committee voting records are calendar days. History
  read "passed the House of Delegates Mar 9" above "Approved by the ... Committee Mar 14". Live on 2026-12-06, of 990 / 847 / 896
  records with votes in 2024 / 2025 / 2026, 931 / 774 / 860 showed a committee approval after a passage in the same house
  (304 / 266 / 317 by the check's strict rule below); in 2025, 2,004 second readings came before their committee's report
  and 673 second-house referrals before the first house's passage (2 and 0 after the fix, on sampled roll calls). states/md/convert.py now dates each reading by the calendar: a third reading by its own roll
  call's "Calendar Date", other readings by the calendar days the house's roll calls show that legislative day was held
  on (`calendar_day()`), never before the bill's step before. test/data_check.py's `check_committee_order()` counts, in
  every state, records with a committee approval dated after their every passage in that house (in a record of
  cross-filed bills, only a house each bill passed; not once the other house has passed it, a bill come back, nor after
  a reset): FAIL above 1% of a session's records with committee votes and at least 5, else LOOK.
- **A law dated by the day its line was written, or by its chapter (2026-12-06, the site check).** The law's date on
  the page is the governor's action (signed, law without signature, or signed with items vetoed), or the last house's
  override vote; never the day the line was entered, nor a later chapter, Act, filing or publication line. (a) Lines
  that write the governor's day in their words and carry another: Wisconsin "Report approved by the Governor on
  12-9-2025. 2025 Wisconsin Act 51" in a line of 12-10 (AB 271 of 2025-26; 148 records of 2025-26); Oklahoma "Approved
  by Governor 05/07/2026" on 05-11, and after the session "Approved by Governor 06/14/2024" on the last day, 05-30
  (HB 2035; 470 records of 2025-26); Michigan "APPROVED BY GOVERNOR 11/18/2025 1:32 PM" and "PRESENTED TO GOVERNOR
  11/17/2025" dated by the journal, 2025-12-02, sometimes before the event (SB 596; HB 4006 of 2023 "approved ...
  04/05/2023" on 03-23); Louisiana's "Sent to the Governor by the Secretary of the Senate on 6/5/2025." in the Journal of
  June 8; New Hampshire's "... without the signature of the governor June 26 2025" entered June 27. The converters date
  such a line by the day it names (`states/named_day.py` `named_day()`: a day from 120 before to 60 after the line's,
  else the line's). (b) The law's day taken from a later line: Florida's "Chapter No. 2026-91" (May 26 for SB 296's May
  22 approval: nearly every law), Oregon's "Chapter 65, (2026 Laws)" read as a second signing (every law) and its "Filed
  without Governor's signature." read as neither, Alabama's "Enacted" (the Act number's line), Alaska's "ASSIGNED
  CHAPTER 23 SLA 26" for a Jun 19 override (HB 314), North Dakota's filing and Kentucky's delivery to the Secretary of
  State for an override or a line-item veto, New Hampshire's "Enacted in accordance with Article 44 ... Chapter 338"
  entered the day after an override. (c) Oklahoma's laws over a veto (LegiScan) had no date at all. test/data_check.py
  (`check_governor_days()`): FAIL when a law's day isn't a day one of its signing lines names (the lines of the versions
  with a line that day: a record joining two laws, Virginia's HB 1595 and SB 882 of 2023, has two signings), when a
  veto's isn't its veto line's, and for the bills read by hand (`LAW_DAYS`); LOOK when a law over a veto with no signing
  line isn't dated on the last override vote. Its limit: a converter that rewrites the governor's line ("SIGNED") leaves
  the check only the step's day, so a converter must read the line's own day where its words give one.
- **A re-referral line read as no step (Tennessee's House, 2026-12-05).** The House's "Re-ref. Finance, Ways, and Means
  Committee" / "Re-ref. to Calendar & Rules Committee" (about 50 lines in 2023-26) matched none of the referral patterns,
  so HB 16 of 2025, re-referred to Finance, Ways and Means and placed behind the budget there, still showed "now in
  Calendar and Rules" (states/tn/convert.py's fix is on the money-step branch, worktree-agent-a0c7732245791e0e3, until it
  merges). data_check's `check_rereferrals()`, on every state (only the abbreviated "Re-ref."; other states' "re-referred" lines mean other things), fails on such a line to a committee (not a
  subcommittee) that the record never names in that house, or a bill shown in another committee while that re-referral is
  its latest referral: Tennessee 2023 HB 942, 1376, 1875, 520; 2025 HB 16, 62, 110, 562, 378 before the fix, none
  after.
- **A vote's yeas that weren't for the bill (2026-12-06).** A committee's roll call on a motion that held the bill reads
  "Approved by the ... Committee · 15-0" unless the record of the vote says what it did: Virginia's "Continued to next
  session in Education and Health (15-Y 0-N)" and "Passed by indefinitely" (506 bills), California's "Placed on suspense
  file" (motion 147718, about 1,700 a session), Tennessee's "Def. to Summer Study", Montana's tabling, New Jersey's
  "Not rep./Aca" (BillAction in the committee vote files), Oklahoma's "DO NOT PASS", North Dakota's and South Dakota's
  "do not pass" and "without recommendation" reports, Utah's "Held"/"Tabled". Such a vote carries result "H" (the
  motion carried; not an approval) and its words, vote[8] ("Continued to next year", "Placed on the suspense file",
  "The {c} recommended it not pass"): tracker.html's `voteDid()`, "Continued to next year by the Senate Education and
  Health Committee · 15–0". Its tally stays the record's: ND, SD and UT once turned such tallies round ("Voted down ·
  0–5" for "do not pass 5 0 0"), which the record never says. A motion to recommend that failed while the bill went on
  (Wisconsin's "Report concurrence ..., Ayes 2, Noes 3", then "Available for scheduling") says so: "The ... Committee
  voted not to recommend it". data_check FAILs a committee vote that carried with no result on a day whose lines say the
  committee held the bill and none says it approved it; wording_check.js's FAILED list has the same words.
- **Voice votes recorded as 0-0 (Utah, 2026-12-06).** Utah's "House/ refuse to concur with Senate amendment 0-0-75" is a
  voice vote (every member "absent"), shown as "House floor: 0–0". A voice vote's result is "VP"/"VF" (tracker.html's
  `voteVoice()`: "by voice vote", never counted as a roll call anyone missed: build_data.py's profiles, `floorVote()`).
  Virginia's committee votes with no one on the roll call ("Continued to 2025 in Rules", 211 in 2024) are voice votes
  too ("VH": held, by voice vote). data_check FAILs votes of 0-0 not so marked.
- **Committee report signatures counted as votes (Delaware, 2026-12-06).** "Reported Out of Committee (Judiciary) in
  House with 9 On Its Merits" is nine members signing the report, not a 9-0 vote; "on its merits" is neither for nor
  against. Reports are kind "R" (reportLine()), each group a count ("H#8 members (favorable)") where the record names no
  one, with the state's explanation (`STATE.reportTip`). data_check FAILs a committee vote on a day with an "On Its
  Merits" line, and counted signers that don't add up to the report.
- **A result the record states, dropped (Wyoming, 2026-12-06).** "H Failed Introduction 41-21-0-0-0" (an introduction
  needs two-thirds) read "House vote to introduce it: 41–21"; "S Concur:Failed 1-30"; and conference reports adopted as
  "S Adopted SF0088JC001: 29-2-0-0-0" weren't read at all, so SF 88 seemed to go to the governor after the Senate refused
  the House's changes. The same in other states, found by the check: Alaska's "Failed to pass the House, 22-18" (HJR 7 of
  2024, two-thirds), Delaware's "Defeated By House. Votes: 22 YES 18 NO" (three-fifths bills, 10 in 2023-26), Idaho's
  joint resolutions "46-23 (it needed two-thirds)" and failed veto overrides (S 1023 of 2025 read "Senate overrode the
  veto · 20–14"), Nebraska's cloture ("Cloture failed ..., 31-18 (33 votes needed)") and final readings with the
  emergency clause, Nevada's two-thirds bills, Wyoming's veto overrides, Congress's override votes (H.J.Res. 27 of the
  118th, 227-196), North Dakota's sustained vetoes ("the override failed, 58-34"), Montana's, Tennessee's and Alabama's
  "Failed ..." lines. states/vote_result.py's `mark()` gives such a vote "F" from the record's own line (Nebraska, Nevada,
  Wyoming, Congress, North Dakota, Montana, Alabama and the LegiScan states call it; Alaska, Delaware and Idaho read it
  from their own history). data_check FAILs a vote shown as
  carried whose day has a line with its tally that says it failed (the same test, `says_failed()`).
- **Two former members with one surname became one (Georgia 2023, 2026-12-06).** A roll call's member with no seat in the
  session's contacts is "H?Jones"; on the GitHub runner 2023 had no contacts file (fetch.py made only the current
  session's), so "JONES, 47TH" and "JONES, 60TH" were one name and a vote naming both lost one: 126 votes of 2023 named
  one or two noes fewer than their tally. fetch.py now writes each earlier session's contacts once, and a surname two
  members share keeps the district ("H?Jones (47th)"). Vacant seats, which Georgia's roll calls count as "NotVoting"
  ("VACANT, 68TH"), are code "vacant": "(13 not voting, 3 seats empty)". data_check FAILs a vote naming one "?" name twice.
- **A final roll call on a line read for its words only (Missouri, 2026-12-06).** HB 1696 of 2026: "House Adopts (H)" with
  no tally, then "Truly Agreed To and Finally Passed" with the House's 139-3 roll call: the converter took the tally only
  when no passage or concurrence was that day, so the House's final vote was nowhere. convert.py's `source_checks()`
  FAILs a House roll call in the export on a bill's own question with no floor vote that day in the record.
- **A joined record's votes of its other bill (2026-12-06).** A record joining two bills (identical House and Senate bills,
  states/twins.py; New Jersey's identical bills; Congress's companions) shows both bills' votes in one History: Virginia's
  HB 11 of 2026 showed "Continued to next year by the Senate Education and Health Committee · 15–0", SB 534's vote, as its
  own. A vote of the bill that isn't the lead carries its number (vote[9], twins.py's `of_bill()`) and History says so:
  "SB 534: Continued to next year by ...", "SB 52 passed the Senate · 21–19". Congress's floor votes said it in their
  motion ("on passage of S 123") and its committee votes not at all. data_check FAILs a vote on a day only the other
  bill's history has a line for that doesn't name that bill.
- **Committee actions by voice vote left out of History (Virginia, 2026-12-06).** A vote was read only from a line with a
  roll call's id, so "H Continued to next session in Health and Human Services (Voice Vote)" (HB 11 of 2026; 400 to 800
  lines a session) was in no vote and so not in History. Such a line is a voice vote of that committee ("VH" held it,
  "VP" reported it): "Continued to next year by the House Health and Human Services Committee · by voice vote".
  Congress's full-committee markups by voice ("Ordered to be Reported (Amended) by Voice Vote.", about 230 a Congress)
  were left out the same way and are voice votes now. A scan of every other state's live History found no such lines
  left out (subcommittees' "Forwarded ... by Voice Vote" stay history lines).
- **Sponsors listed from both houses, their party keyed by their own (South Dakota, 2026-12-06).** A version's sponsor
  list can name members of the other house (South Dakota's prime sponsors in both houses, Colorado's and California's
  joint authors), while each converter's parties() keys a member by their own house. The sponsors' party badge and the
  [D, R] counts looked each name up under the version's house only, so 39% of South Dakota's bills had no badge.
  build_data.py's `party_in()` now falls back to the one other house that has the name. data_check LOOKs when more than
  10% of a recent session's bills by members (not committees, the governor's requests, or members who are neither D nor
  R in the contacts files) have no D or R prime sponsor that way, and FAILs above 25%.
- **A veto explanation under a misnumbered heading (Virginia, 2026-12-07).** The Division of Legislative Services'
  "Governor's Amendments and Vetoes" of 2025 heads HB 1736's entry "HB 1726." and SB 1348's "SB1348." (no space), so
  states/va/vetoes.py filed one letter under a bill that wasn't vetoed and missed the other: both vetoes showed no
  message. `read_pdf()` now takes the bill the letter itself names ("I veto House Bill 1736") and allows the missing space,
  and reads each year's publication once more (`DLS_READER`). data_check FAILs on an explanation kept for a bill that
  wasn't vetoed.
- **A committee hearing hidden behind an older "latest step" (Alaska, 2026-12-07).** The owner found SB 124 of 2025
  (joined with HB 131) "Heard and held in the Labor and Commerce Committee" on Mar 27, 2026 in "Every action", while its
  row and status said "Referred to the Labor and Commerce Committee · Mar 10, 2025" and History "1 step, last Mar 10,
  2025". Many profiles list hearings in `routine` (so they aren't "New" in the Watchlist), and billfacts.js's
  `realStep()`, the latest step a row, the status and the "Latest step" sort name, skipped every routine line; History
  showed no action lines at all, only key dates, votes and videos. On main's code, bills whose shown step was older than a
  hearing that took place: Alaska 211 (2023-24) and 227 (2025-26), Maryland 779, 882 and 944 (2024-2026, "Hearing
  (Judiciary)", dated the hearing's day), Connecticut 114-264 a year ("Public hearing"), Missouri 247, 190, 166 ("Public
  hearing held by the ... Committee"), Congress 101, 43, 81 (the Senate's "Committee on ... Hearings held."), California
  19-33 a session (a hearing's result, "In committee: Set, first hearing. Referred to Appropriations suspense file."),
  Rhode Island 22 ("Committee heard"), Maine 8 ("Work Session Held: TABLED"), West Virginia 81 and 75 (2025, 2026, "The
  Judiciary Committee discussed it", its markups). billfacts.js's `HEARD` (a state can set
  `heard`) names these lines; `realStep()` counts them when dated on or before today, even if a profile lists them as
  routine (the same day, "Hearings are news", 56abbf40, took them out of every routine list, so the counts above are
  as of before both), `WRITTEN` puts Congress's, Rhode Island's, Oregon's and Maine's in plain words ("Committee work
  session; tabled"; California's and Maryland's are the profiles' actionWords()), and History adds each as a line
  (`heardLines()`, in a row's words, the other bill's named on a joined record: "HB 131: Heard and held ..."), with its
  video, unless that committee's vote or report is already on that day. Scheduled, moved or cancelled hearings (Massachusetts, Hawaii,
  Texas, Nebraska, New Hampshire) stay routine. test/wording_check.js FAILs a bill whose latest step shown is older than
  such a hearing, or historyBlock() not showing them, and LOOKs at other committee lines newer than the step shown, by
  wording, so a new way of writing a hearing is seen.
- **Traps from the 2026-12-08 checked publish (each caught by an existing check).** North Carolina's bill pages now say
  "Became Law Without Signature" (bills read since late November: H926 of 2025, S177), not "Became Law W/o Signature":
  the converter matched only the old words, so those laws were dated by their ratification (states/nc/convert.py takes
  both; data_check's governor-days check). Idaho's H 292 of 2023, a law over the veto, was dated by its last history line
  (the President's signature two days after the Senate's override): states/id/convert.py dates it by the last override
  vote. Wyoming's 2023 API lists some roll calls' names three times, not twice (HB 1's conference report in the Senate,
  20-10 with 30 noes listed): roll_calls() reads a list repeated two to four times once ("votes list more noes than their
  tally"). South Carolina's Senate named a meeting for its bill, "S. 933 Special Subcommittee", which stripping the bill
  numbers left as "Senate" (convert.py's videos(): "Senate Special Subcommittee on S. 933"). Arizona's Senate fact sheets
  for one-point bills repeat the Purpose as the first provision (13 of 2026's): states/az/summaries.py's what() says it
  once, as the page already did ("say a paragraph twice"). Two checks, not data: the accuracy check compared LegiScan's
  Oklahoma lines by the day they were entered ("Approved by Governor 05/03/2025" on 2025-05-05) while the site dates
  them by the day the words name (states/named_day.py), 231 stale FAILs: tools/accuracy/__init__.py's newest() now takes
  the named day for a governor's line; and the Open States cross-check counted a missing prefiled bill from our newest
  day (Florida's 2027 SB 76, filed that day, "122 days later"): now no more than the days since its first action.
- **A second house's committee step read as the first house's (2026-12-08, the owner).** North Carolina's H 565 of
  2025 showed "Passed the House" over "Approved by committee · Jun 23, 2026": the Senate's committee, but beside "Passed
  the House" it read as a House committee. billfacts.js's `stepHouse()` takes a step dated after the first house's
  passage and before the second's as the second house's (not on a passage's own day, not after both, one-house
  legislatures never), and `inHouse()` names it where the words say only "committee" or "the floor": "Approved by a
  Senate committee", "Died in a Senate committee", "Senate committee report: Ought Not to Pass", "Placed on the Senate
  floor", and the states' own lines found by the check below: Michigan's "Discharge committee approved" ("Taken out of a
  Senate committee"), Pennsylvania's discharge resolutions, Delaware's "On a Senate committee's agenda, but not taken
  up", Wyoming's "No Senate committee report by the deadline". Words that already name a house or a committee are kept ("Referred to the Rules Committee", Virginia's "Left in
  Committee Rules"). Through `withCopy()`, so the state's rows, the Watchlist, /your-bills/, shared lists and "New:" all
  agree; the build passes each house's passage days to lists_pages/billlabels.js for it (label_inputs()). History's
  "Every action" is unchanged (it lists the passages in order). test/wording_check.js FAILs on such a row whose words
  still say "committee" or "the floor" naming neither.
- **Traps from the 2026-12-08 checked publish, second set (each caught by an existing check).** (a) Iowa: a renumbering
  chain (a study bill or member's bill a committee reported under a new number, one record under the newest) showed the
  committee vote taken on the old number as the new one's: HF 189 of 2025's "Approved by the House Education Committee
  · 15–8" was HF 1's (renumbered as HF 189 the next day); 109 votes of 2023-24 (study bills, HF 2101's SSB 1097) and
  940 of 2025-26. states/ia/convert.py's record() keeps the number each vote's line is under and names it (vote[9],
  twins.py's `of_bill()`): "HF 1: Approved by ...". Massachusetts's committee votes filed under an earlier draft (H4010,
  whose new draft is H4227) likewise. (b) Massachusetts: the history's "Signed by the Governor, Chapter N" line is the
  clerk's entry, sometimes a day or more off the session laws' "Approved by the Governor, <day>": H2258 of 2025-26
  (chapter 47) says March 16 at 15:17 where chapters 44-46 say March 25 at 15:17; H1024 (chapter 62) the 19th for the
  18th; S23 (chapter 63) a day before its enactment; 17 of 2023-24, 14 of 2025-26. The law's date already came from the
  session laws; the signing line in History now does too (states/ma/convert.py). (c) New Jersey's history file words
  some substitutions wrong: both sides "SUB BY" (A4046 of 2024 "SUB BY S3303", then passed the Senate and became chapter
  40; A4860 / S2160), the other bill's number mistyped (S466 of 2018 "SUB FOR S2430" for A2430, A4882 "SUB FOR A3474"
  for S3474, S3581 of 2022 "SUB BY A5156" for A5165: the bill named, an unrelated one, was joined into the record), or
  the bill that took the other's place silent (A6123 of 2018, S4347 "SUB BY A6123"). History read "Replaced by the other
  house's version, A4046" on A4046's own record. states/nj/convert.py reads a "SUB BY" followed by that bill's own
  passage in that house as "SUB FOR", takes a number whose substitution doesn't name the bill back as the one bill whose
  substitution that day does, and adds the silent side's "SUBSTITUTED FOR" (test/wording_check.js's "replaced by their
  own bill"). (d) New Jersey's document list mistypes a reprint's year: S2438 of 2024's "SJU 5/16/20 1R" (its statement
  "SJU 5/16/24") dated the first reprint 2020, before the bill's introduction ("versions' days go backwards"):
  states/nj/version_diffs.py's `year_fixed()` reads a Comment's day before the introduction in the first year from it
  that fits.
- **Housekeeping after a veto as a vetoed bill's latest action (2026-12-08, the owner).** California's AB 1064 of 2025,
  vetoed Oct 13, 2025, read "Consideration of Governor's veto stricken from file. · Jan 22, 2026": the Legislature
  dropping the veto from its file without a vote. The owner: when lawmakers didn't try to override, the row says the veto;
  an override vote that fell short stays the latest action, "Override failed, 30–40" (the vote where the line or the
  roll call has it); one that carried makes a law. Found in the local data of every state (2023-26 and older kept years):
  CA 347 of 823 vetoes ("... stricken from file.", and "Stricken from file." with "Veto sustained." the same day, no
  vote), NV 64 ("No further action taken", "The governor's veto message was read"), WI 168 ("Failed to pass
  notwithstanding the objections of the Governor pursuant to Joint Rule 82": no vote, the deadline passed; it read "Veto
  override failed"), OR 9 ("Veto sustained in accordance with Art. V, sec. 15b" after a motion to table), NC 6, KS 13 ("No
  override vote in the House: the veto stands"), MS 6 (the veto referred to a committee, "Died in House committee"), VT 6
  (referred to a committee), AR, ID, KY, LA, NY ("TABLED"), SC, SD, US (the veto message referred to a committee) a few
  each. Failed override votes worded a dozen ways (AK, ID, KS, ME, MT's poll, ND, NE, NH "VETO SUSTAINED", OK, SC, SD,
  US, VA "House sustained Governor's veto (23-Y 70-N)", VT, WY) now all read "Override failed[, yes–no]"; History says
  the house ("Override failed in the Senate, 15–20 (it needed two-thirds)"). lists_pages/billfacts.js: `vetoPaper()`
  (VETO_PAPER, AFTER_VETO: skipped by `realStep()`, `newsDay()` and `latestNews()`, never on the veto's own day),
  `overrideFailed()`/`overrideWords()`; an override vote outranks the veto and other lines of its day (`weightOf()`);
  build_data.py's `label_inputs()` gives vetoed bills their floor votes for the status rows' count. test/wording_check.js
  (via data_check, check 12) FAILs on a vetoed bill whose row step or news day comes after the veto with no override line
  or floor vote that day (found by its own words, so new wording is caught), and on a failed override not worded
  "Override failed". Left as they are: New Jersey's conditional-veto steps (the governor's changes).
  Decided later that day (the owner): three more ways an override fails, all "Override failed". (1) Montana's mail poll
  after the session that falls short: its tally is in the Secretary of State's poll PDF, not the bill's record
  (states/mt/NOTES.md "Veto polls"); the row reads "Override failed: House 44–44, Senate 16–23" (HB 182 of 2025; 45 polls
  in 2023 and 2025, 39 failed). (2) A motion to override tabled the same day: NJ A4296 of 2024 ("MOTION: TO OVERRIDE
  VETO (KANITRA)", then "MOTION: TO TABLE (GREENWALD) (44-21-1)"), no tally (the 44-21 is the vote to table). (3) One
  house's override the other house never voted on, once the session is over (while it goes on, the other house may
  still vote, and the first house's override is news): MS HB 1648 of 2026 ("The House overrode the veto"), CO SB 86 of
  2025 ("OVERRIDDEN", the Senate's; the House let it go), KS SB 79 of 2025 (the House's "No override vote" is paperwork),
  NM HB 65 of 2025, NC H171 and S50 of 2025, OK 24 (2023-26, either house's, e.g. SB 123 of 2023, 45-0 in the Senate on
  May 25, 2023); no tally (the first house's would read as a failed vote's). History keeps each line as it is.
  lists_pages/billfacts.js: `overrideStopped()` (OVERRIDE_MOTION, OVERRIDE_TABLED, OVERRIDE_CARRIED; the session over:
  not the current one, or `floorVotesOver()`) through `withCopy()`; `overrideWords()` names both houses' totals when the
  line has two. test/wording_check.js check 12 (c) FAILs, by the lines' own words, on a tabled override motion or a past
  session's one-house override whose row doesn't read "Override failed", and (d) on a Montana poll with its tally whose
  row doesn't show it, and (e) on a law whose row or news reads "Override failed" (before: VT H 72 of 2023-24, the
  Senate's 19-10 then 20-9 the same day; KS HB 2184 of 2023 and HB 2513 of 2025, line-item override votes; OK HB 1543
  and HB 1819 of 2025; MT HB 5 of 2023's line-item poll): on a law a failed override vote ranks last among its day's
  lines (`lawWeight()`), and `withCopy()` never says "Override failed" on one. Oklahoma's 24 checked against its
  journals (oklegislature.gov's robots.txt bars all agents, not read; the House's journals at former.okhouse.gov, no
  robots.txt, and the Senate's at accessible.oksenate.gov/sites/default/files/, allowed): in each the second house
  received the bill with the veto message and never voted before sine die (2023: House Journal May 25-26 and from April;
  2024: House Journal April 24-May 30; 2025: House Journal May 29-30, Senate Journal May 29; 2026: Senate Journal May 6
  and 14, its last day). The governor's veto index marks none of them "(overridden)".
  Added the same day: Maryland's motions on a veto in the next session, "Motion Special Order vote on veto until next
  session (Delegate Moon) Adopted" (a delay) and "Motion to Postpone Indefinitely (Senator King) Adopted" (the veto left
  to stand without a vote): MD 2023 SB 217, 2024 SB 60, 2025 HB 481 and 9 others, 2026 HB 1151, SB 448, SB 459 (AFTER_VETO).
- **Georgia's "Date Signed by Governor" on a veto (2026-12-08).** GA's status history gives every bill the governor acted
  on an HDSG/SDSG line ("House Date Signed by Governor"), vetoes too, beside "Signed Gov" "Veto V6" the same day (all 45
  vetoes of 2023-26). states/ga/convert.py read it as "SIGNED", so every vetoed bill's History read "Signed" then
  "Vetoed" and its latest action "Signed"; tools/accuracy/ga.py read it as a law (HB 1192 of 2025-26, "theirs 5, ours
  6"). Now the line is left out on a veto's day, and the accuracy reader looks for the veto first.
- **Sent to the governor without one house's passage (2026-12-08).** New York's A8392 of 2025 was "DELIVERED TO GOVERNOR"
  on 2026-12-08 while both the Senate's API and the Assembly's page show it last referred to the Senate's Mental Health
  committee (no Senate passage; its Senate twin S10421 in committee). The milestone made it stage 4 with no Senate
  passage (data_check's "past both houses without both houses' passage" FAIL). states/ny/convert.py's `bill_stage()`
  now counts the delivery only with both passages (every other bill delivered in 2017-25 has them); data_check LOOKs at
  any record with a delivery date below stage 3.
- **Future-dated steps in a prefiled bill (2026-12-08).** Maryland's bill list dates a prefiled bill's first reading
  by the opening day (2027's HB 2000, listed on 2026-12-08: 2027-01-13) and a hearing by its scheduled day; History
  showed them as done. states/md/convert.py drops steps dated after today (the committee is kept). That HB 2000 was the
  IT office's test record ("ITO Testing for 2027 Legislative Session Bill 1"): convert.py's TEST_BILL leaves such
  records out, and fetch.py doesn't count them as a prefiled bill.
- **Congress's amendment texts lag the vote (2026-12-08).** HR 4931 of the 119th passed the Senate with an amendment on
  2026-12-07; GovInfo hadn't posted the engrossed amendment the next day, so it had no level of difference. data_check
  LOOKs (not FAILs) at such a bill for 30 days after its last passage.
- **Congress's Senate cloture lines shown raw (2026-12-08, the owner).** A row on her watchlist read "Cloture on the
  motion to proceed to the measure not invoked in Senate by... · Sep 30, 2026" (HR 7008 of the 119th, the Stop Insider
  Trading Act, 53-47; HR 9340 that day, 57-43): Congress's own words, cut to a row's line, and she couldn't tell what
  they meant. 52 rows of 2021-26 showed such lines (cloture votes, rejected motions to proceed by voice vote, a tabled
  motion to proceed, "Motion to proceed ... withdrawn", "Motion to proceed to consideration of the motion to
  reconsider ..."). states/us/profile.js's actionWords() now words every variant found in the 117th-119th Congresses'
  records: a cloture vote on the motion to proceed is "Senate voted to take it up, 61–38" or "Senate vote to take it up
  failed, 52–47 (60 needed)" ("failed again" for a second to eighth try or "Upon reconsideration"); on the bill itself
  "Senate voted to end debate" / "Senate vote to end debate failed"; on the House's amendment, a conference report or an
  amendment "... on the House's changes", "... on the compromise version", "... on amendment SA 1234". "(60 needed)" only
  where three-fifths is the rule (not on suspending a Senate rule, nor where the yeas reached 60) and the line fits 80
  characters. A motion to proceed: "Senate voted to take it up, 51–49" / "Senate agreed to take it up" (voice vote,
  consent) / "Senate vote to take it up failed, 36–51" / "Senate voted not to take it up" (voice vote, or tabled). The
  paperwork around them (cloture motions filed, withdrawn or moot, motions to hold a vote again, motions that fell when
  debate ended) is in the profile's routine, never a row's latest step, and reads plainly in "Every action".
  test/wording_check.js (check 13) FAILs on a row's latest step or news that shows "cloture ... invoked", "cloture
  motion", "motion to proceed" or "Record Vote Number".
- **A veto the API's milestones forgot (New York, 2026-12-09).** S700B of 2017 (full-day kindergarten) was delivered on
  2018-04-06 and vetoed on 04-18 (memo 263); on 06-05 the Senate alone repassed it over the veto. Its milestones and
  status went back to "Passed Senate", and `bill_stage()` read them: shown at passed one house. states/ny/convert.py's
  `governor_steps()` adds the governor's steps (and, with them, both houses' passages) from the bill's own history. The
  only such bill in 2017-25. data_check FAILs (LOOK for 3 or fewer) on bills short of the governor's desk whose history
  has a veto line, in every state.
- **A passage reconsidered and failed, still counted (Maine, 2026-12-09).** SD 771 of 2025-26 was engrossed by the Senate
  on 2025-05-14; on 05-20 "Subsequently, the motion to RECONSIDER PASSAGE TO BE ENGROSSED PREVAILS" and "PASSAGE TO BE
  ENGROSSED FAILED", and on 05-28 "the Senate INSISTED to FAILING OF PASSAGE TO BE ENGROSSED". None of the three lines was
  read (the reconsideration only as "RECONSIDERED ...", a failure only as "FAILED PASSAGE ..."), so it showed "Passed the
  Senate" with both houses' flags. states/me/convert.py reads all three; states/legiscan_convert.py's `work_out()` also
  drops an undone passage's day from the key dates (every LegiScan state). data_check FAILs on a bill at one house or less
  with both houses' passage flags and a passage reconsidered and failed in its history.
- **A new session's first bills switch the members back to the last Legislature's (Maine, 2026-12-09).** When LegiScan
  opened the 133rd's session in December, states/me/contacts.py took 2027 for the newest session and built its members
  from Open States, which still listed the 132nd: 70 wrong members on the site, 104 without a phone. Until January the
  Legislature's own lists alone say who sits (main()). The contacts audit caught it ("members lost contact details",
  "members changed seats"): read those lines as a wrong list first. check_site.py now checks the file of the members in
  office, not the last session's.
- **A committee's report dated the next session day (Michigan, 2026-12-10).** "REPORTED FAVORABLY WITHOUT AMENDMENT
  12/9/2026" and the referral after it were filed under December 15; day_of() read only two-digit days. The "in the
  future" check caught it. **A suffix read as a first name (Texas):** "Romero, Jr." became "Jr. Romero" for members no
  longer listed; check_name_suffix caught it.
- **Titles ending in a period (California, 2026-12-09).** The subject California's database gives each bill ends in one
  ("California AI Transparency Act."), every one of them. states/ca/convert.py drops it (not an abbreviation's),
  and since New Jersey, Pennsylvania (2023-24), Texas and Virginia write one too, build_data.py's compute() drops it for
  every state. data_check LOOKs at them (Alabama writes some titles as
  sentences: "State holidays; to add Juneteenth as a state holiday."; an abbreviation's, and Congress's "To amend ...",
  aside).
- **A line-item veto's poll without its tally (Montana, 2026-12-09).** HB 5 of 2023's status "Line-item Veto Override
  Failed" wasn't among fetch.py's POLL_DONE words, so its poll (House 33-47, Senate 19-24) was never read and the line
  said only that the poll failed. Added; convert.py writes the tally on the line-item line as on the others.
  **Still not read (live check, 2026-12-11):** HB 5 has no "VetoPoll" file but one poll per vetoed item, 11 files named
  "HB0005-<item>-Section-56-VetoResults.pdf" (27 to 48 House members for, 18 to 28 senators: all short of two-thirds), so
  `poll_of()` found nothing and the bill was set aside a week ("0 of 1 read now"); 33-47/19-24 was only the first
  item's tally. `poll_of()` now lists every poll file (also "VetoResults"), `veto_polls()` keeps one poll as before and
  several as `items`, and convert.py says "failed to override any of the 11 line-item vetoes (each fell short of
  two-thirds)" (billfacts.js: "Override failed on all 11 line-item vetoes"). Bills set aside before 2026-12-11 are
  asked again (`POLL_ASKED_SINCE`). The check: the download's "veto polls: N of M" line, M left above 0 run after run.
- **"What it does" from the bill as filed when an amendment replaced it with changes (Illinois, 2026-12-09).** HB 3773 of
  2023 (Public Act 103-0804) led with its synopsis as filed (predictive analytics in hiring and credit) and only then
  "Then changed by Senate Floor Amendment No. 3: Reinserts the provisions of the engrossed bill with the following
  changes ..." (the AI rules the law has, the credit part removed): the page shows the first paragraph and folds the rest.
  states/il/convert.py's `synopsis()` now leads with the last such amendment ("As changed by ..."), then later ones, then
  "Before that, as filed: ..." (359 bills of 2023-24 have one).
- **An issue named only in the bill as introduced (Arizona, 2026-12-09).** HB 2175 of 2025 as introduced barred insurers
  from using artificial intelligence to deny claims; the law (the Senate's version) requires a medical director's own
  review "not rely[ing] solely on recommendations from any other source", and the Summary of Legislation and the title
  don't name AI, so the AI issue's rules missed it. Put on the issue in issues.py's OVERRIDES with the reason.
- **A site starts hiding its emails (North Dakota, 2026-12-10).** Its members' pages began giving programs "[email protected]"
  for each address, and that text went out as the address. data_check's "contact emails" check failed on it; states/nd
  now takes only a real address and keeps the ones read before (emails.json). Decoding hidden addresses needs the owner's
  leave, as Nevada's had.
- **One candidate counted as two (Alabama, 2026-12-10).** The Secretary of State's precinct files spell a name differently
  by county ('J.T. "Jabo" Waggoner', 'J. T. "Jabo" Waggoner'), so summing votes by name split Waggoner's and showed his
  opponent as Senate District 16's senator (23-11-1 instead of 24-10-1). Check: states/al/elected.py adds up by the
  name's letters and stops when a party has two candidates in one contest. The other states' elected.py files read one
  winner a seat, so can't do this. When a tally of our own disagrees with news reports on a seat, look the seat up.
- **A source's lines change form mid-session (Kansas, 2026-12-10).** KLISS began ending a roll call's history line with its
  tally ("Final Action - Passed as amended; Yea 90, Nay 29, Absent 6"), which the patterns, ending in `$`, didn't match:
  139 bills that passed a house read as never out of committee, and 34 overridden vetoes as vetoed. The only sign was a
  LOOK line. `load()` in states/ks/convert.py drops the tally; data_check's "never left committee have floor votes" is
  now a FAIL over 2% of the bills voted on.
- **A lost vote that isn't the bill's, or a passage that isn't one (2026-12-10).** Every "passed a house where every floor
  vote had more noes" line was read. Errors: Open States' Arizona "PASSED" with no roll call that day (a motion to
  reconsider, or the Committee of the Whole; 20 bills of 2023-24); Maine's vote on one Ought to Pass report when the house
  then accepted another (`keeps_vote()`), and its "Reconsideration - Veto" votes, marked as reconsiderations; Vermont's
  motions to commit or amend; NH's SB 46 of 2023, "Inexpedient to Legislate" labeled "Ought to Pass", and overrides
  short of two-thirds (194-159, "VETO SUSTAINED"); Oklahoma's passages with no roll call in LegiScan (the history's tally
  now makes the vote, without names). The rest are explained by data_check's `lost_why()`: vetoes, concurrences,
  conference reports, cloture, reconsidered votes.
- **A committee vote for a motion against the bill, or one that failed (2026-12-10).** Hawaii's "The votes were as follows: 2
  Aye(s), 3 Noes", then "The recommendation was not adopted." (28 bills read "approved it, 2-3"); Wyoming's "Recommend Do
  Not Pass 7-0" (read "Approved by"); Tennessee's companion records, where the Senate committee's report counted as the
  House committee's (about 60); Montana's "Bill Passed as Amended" with 4 yes and 7 no; Oklahoma's "committee" votes of
  40 to 48 senators (floor votes of another bill).
- **A floor amendment's roll call shown as the bill's (Massachusetts, 2026-12-10).** "Amendment #26 (Lewis) adopted -see
  Roll Call #51 (Yeas 33 to Nays 5)" read "Senate vote, 33-5" on 66 bills, the yearly budgets among them (found through
  the new-draft numbers that "never left committee" yet had floor votes). Left out now; rejected ones always were.
- **The list isn't in date order (Pennsylvania's committee votes, 2026-12-10).** The last roll call listed wasn't the latest,
  so a bill showed an older description, or a proposed amendment's ("See amendment language"). About 70 bills showed an
  amendment's. Now the latest vote to report the bill (`latest_description()`); data_check lists summaries that start
  "This amendment".
- **A husband or wife in the same seat (photos, 2026-12-10).** Brenden Kelley was elected to Ann Kelley's Missouri seat, and
  the photo match (surname and district) would have shown hers; Jane Sauter and Mark Sauter (Idaho), Joe and Jill Cohenour
  (Montana) the same. photos.py's `NOT_SAME` names them: look for others after each election.
- **"Set aside" after a later committee vote (Tennessee, live check 2026-12-11).** HB 308 of 2025 was taken off notice in
  its subcommittee on February 12, came back, was approved there and voted down in the full committee on April 8 (7-13),
  yet its label read "Set aside, Feb 12, 2025": billfacts.js's `endedOf()` took the last `heldAction` line whatever came
  after. A profile's `heldUndone` (Tennessee's: back on a calendar, voted on, reported) now drops the label when such a
  line follows in either version: 40 bills of 2025-26 and 36 of 2023-24 (also a Senate version sent to the general
  subcommittee whose House twin was then voted down). data_check's LOOK "set aside and then voted on in committee" lists
  such bills in every state and says whether the profile has `heldUndone`.
- **Passed both houses, read only when enrolled (Mississippi, live check 2026-12-11).** JR 201 and JR 1 of the third
  2026 special session (the redistricting resolutions) were adopted by both houses on Dec 10-11, yet read "Passed the
  Senate" with "Next: a vote of the full Senate": convert.py counted both houses only from "Returned For Enrolling",
  a concurrence, a conference report or a signature, and the enrolling line comes a day or more later. The second house's
  plain "Passed"/"Adopted" (not "As Amended", no motion to reconsider pending) now counts (2024-26: every such passage was
  then enrolled, none returned for concurrence; no regular-session record changed). data_check's LOOK "at one house with
  both houses' passage and nothing saying the versions differ" lists such records in every state.
- **Voted down on the floor, labeled "Died awaiting a floor vote" (Arizona, live check 2026-12-11).** HB 2096 of 2024
  failed 29-28 and 27-31 (31 needed); its road said so, its label didn't. billfacts.js's `factsOf()` sets `floorDown` on
  an ended stage-1 bill whose last passage line is the converters' shared "FAILED", and `words()` says "Voted down on the
  floor".
- **Empty seats as "not voting", and a reconsideration read as a passage (Arizona, live check 2026-12-11).** Open States'
  Arizona roll calls list a vacant seat under its last member's name, option "other", outside the counts (HB 2096 of 2024,
  February 13: "3 not voting" for Lydia Hernandez and the empty seats of Leezah Sun and Amish Shah; apps.azleg.gov's own
  roll call says NV 1, Vacant 2, and codes them "V"). convert.py's `empty_seats()` makes the names beyond the counts code
  "vacant" when exactly that many weren't seated that day (447 of 2024's 1,320 floor votes), and azleg_source.py maps "V" to
  it. And HCR 2038 of 2024 read "Passed the Senate" between its 14-15 and 15-14 failures (16 needed): Open States marks 38
  of 2024's lost votes "pass" (motion "failed to pass"), so the 15-14 vote counted as a passage, and the "PASSED" line
  between them was the motion to reconsider ("RECON_3RD PASSED"). `lost()` now takes the motion's word; a "PASSED" with
  no roll call after a failure that day reads "Senate reconsidered the third reading" (or "the final vote"), and one
  before a failed final vote "House concurred in the Senate's amendments" (were "Committee of the Whole: passed" or a
  passage: 50 bills of 2024; HB 2686 and SB 1290 no longer passed both houses, the Legislature's "Held in Senate" and
  "Held in House"). data_check: a LOOK for unmatched empty seats and for floor votes shown as passed short of a majority
  of members (Arizona's source checks), and, for every state, "passages on a day when every floor vote in that house
  failed".
- **Next year's bills on this year's hearing schedule (2026-12-11, Maryland).** The General Assembly's Meetings page,
  asked for 2026's session, listed December's meetings with 2027's bills (links "?ys=2027rs"), among them the IT
  office's test bills (HB 2001, SB 2000, SB 2001: "ITO Testing for 2027 Legislative Session"); their videos were filed
  as 2026's. states/md/fetch.py's `parse_meetings()` now keeps a session's own bills (each link's ys) and no test bill.
  The data check's existing FAIL caught it: "bills with hearing videos aren't records' numbers".
- **Pages read in the wrong character set (2026-12-11, South Carolina).** scstatehouse.gov's pages are UTF-8 and were
  read as cp1252, unseen while every title was ASCII; the 2027 prefiled titles' curly quotes and non-breaking hyphens
  became "â€œ" and "â€‘" in 78 texts. states/sc/fetch.py's `request()` reads UTF-8 first. Caught by the existing "wrongly
  decoded characters" FAIL.
- **Photo addresses linked before they were checked (2026-12-11, New Hampshire).** Linked while gc.nh.gov didn't answer
  GitHub ("net"), then checked a day later: members the General Court has no photo of (their pages show nophoto.jpg) lose
  the link, a few dozen over several runs, and the contacts audit reports them as lost photos. Expected; nothing to restore.

- **A file's encoding changes without notice (2026-12-15):** New Hampshire's Members.txt switched to UTF-16; the check that
  it starts with "LastName\t" kept the last copy and counted a failure each run, which the site check's Freshness caught.
  fetch.py decodes by the byte order mark. A download that decodes text should look for a byte order mark first.

- **An outcome entered ahead of its day (2026-12-17, District of Columbia).** When the Mayor returns an act unsigned, LIMS
  enters "Enacted without Mayor's Signature with Act Number ..." dated the day the Mayor's ten days run out (a week ahead)
  and sets the status to "Enacted". The converter's own history lines already skipped future dates, but the line it adds
  for an emergency version's outcome didn't (B26-0602 showed B26-0890's enactment dated 2026-12-23), and the accuracy
  check read the "Enacted" status as stage 5 against our 4 (B26-0594). Every line a converter adds from another record
  (a companion, a law library, a second source) needs the same date check as the history's own; the data check's
  "step after today" FAIL catches it. states/dc/NOTES.md.
- **Indiana's planned first readings (2026-12-17).** The API lists a prefiled bill's first reading and referral ahead of
  time, dated the session's second day ("First reading: referred to Committee on Elections", 2027-01-19, on all 42 bills
  prefiled for 2027 by 2026-12-17; the "Authored by" lines too). History showed them as done. states/in/convert.py drops
  steps dated after today, as Maryland's does, and keeps the committee in the bill's committees list and topics. The
  data check's "in the future" FAIL caught it; any state whose source lists the opening days' steps early will trip it.
- **Wingdings bullets in Ohio's older analyses (2026-12-17).** The Legislative Service Commission's analyses of the 134th
  and 135th General Assemblies (2021-24) mark their items with private-use Wingdings characters, not the "▪" of the
  136th's: U+F0A7 for the first level, U+F076 (❖), U+F0B7, U+F0F0, U+F07F and "□" below it, and U+F0E0 as an arrow
  inside a sentence. read() in states/oh/analyses.py knew only "▪", so 702 of 2021's and 451 of 2023's summaries ran
  every bullet into one line with the marks in it. read() now maps them to its own marks first (the arrow to "→");
  data_check's "bullet marks inside a line" FAIL now also looks for U+F076, U+F06F, U+F0F0, U+F07F, U+F0E0 and "□".
- **An official list's dates wrong, the document's right (Maine's Senate roll calls, 2026-12-18).** The Senate's
  /132nd-roll-calls page dates some 2026 roll calls 2025 ("#746 (3-10-25)" for March 10, 2026; 2 of 25 sampled, and #707
  to #710 read first because "2025" sorted them early); the PDFs' own "DATE: March 10, 2026" is right, and LegiScan's
  copy agrees with it. states/me/rollcalls.py takes the date from the PDF, the list's only where the PDF gives none. The
  page also isn't uniform HTML (entries #909 on are `<p style=...>` with spans, which a `<p>` reader skipped: 18 roll
  calls) and the words of a PDF line can come in another order through pdftotext ("ABSENT: 0 Yea Nay Abs Exc EXCUSED:
  2"), so each total is read on its own. Every PDF read must have members' marks adding up to its own totals, else it
  isn't kept. data_check FAILs on a roll call from these PDFs whose voter isn't matched to a member, and on a
  Legislature's calendar (data/me/meetings.json) not read for three days (cancelled meetings would still show).
- **An official list of laws typed by hand (2026-12-18).** Rhode Island's Law Revision Office lists (states/ri/laws.py)
  agree with LegiScan's laws bill for bill once their slips are read past: rows with another bill's number (2025's
  chapter 334 "S0983aa" is S 893; 2026's chapters 75 and 76 both "H8230"), dates of another year ("06/19/27", "04/20/16"),
  no date, a link to another chapter's page, a chapter left out (2024's 81). laws.py reads the chapter's own page for
  every row in doubt (its bill listed twice, its date missing or of another year, a number missing, or a bill LegiScan's
  copy never sent to the governor) and the page's bill and day win; the converter holds back any doubtful row whose page
  isn't read yet. The pages also showed LegiScan's copy missing a law's whole passage (2024's H 7044 and H 7154 end at
  "held for further study" in January; both are chapters, Sub A). data_check's check_law_list() compares the list with
  the laws here bill by bill (FAIL: a listed bill that isn't a law here, a law of a finished year not in the list, a
  listed chapter missing from its record), for any state whose converter has `law_list()`.
- **A two-word surname run onto its neighbor in a roll call (Iowa, 2026-12-18).** Open States' 2023-24 Iowa Senate roll
  calls write "Dawson De Witt" as one voter; states/ia/convert.py's `rejoin()` kept "Dawson" and dropped Rocky De Witt, so
  45 roll calls (De Witt absent) named one member too few. Found by comparing with the Senate Journal's roll calls (now
  the source of passages: states/ia/journals.py `passages()`); `rejoin()` keeps both. The check: Iowa's journals.py
  `checks()` (data_check's check_journals) FAILs a journal roll call whose groups don't add up to the house (100, 50, up
  to 3 fewer for vacancies) and LOOKs when more than 1 in 50 name other members than Open States' copy of the same vote.
- **An official list with its own mistakes (Oklahoma's Secretary of State, 2026-12-18).** The office's file of enrolled
  measures (states/ok/sos.py) agrees with the records' laws and vetoes in every Legislature from 2015-16 to 2025-26
  (2025-26: 941 laws, 63 vetoes standing; one 2018 veto, HB 1608, isn't in it), so it gives each law's chapter. But its
  notes and dates aren't the governor's: five laws of 2025-26 it calls "LWOS" (without signature) LegiScan shows
  "Approved by Governor", and SB 480 of 2025's signed copy carries the signature; its "date signed" is often the day the
  office received the bill (HB 1122 of 2025: signed May 3, a Saturday, "05/05/2025"), and some are mistyped
  ("05/06/205"). So it settles only what the history lacks, and disagreements are listed, not applied: data_check's
  `official_counts()` LOOK names them, and FAILs when a finished Legislature's laws or vetoes differ from the file's by
  more than 2.
- **A year typed with a digit too many (2026-12-18, Arizona).** Eleven Senate fact sheets of 2024 are described "SENATE
  FACT SHEET: 01/23/20224 NREW" in the Legislature's documents index (and in Open States' copy of it); the note pattern
  read the year as 2022, so the document sorted as the oldest. summaries.py's `service_note()` reads a five-digit year as
  its first two and last two digits ("2024"); data_check's documents-index check fails on a note dated outside the
  session's year, the one before and the one after. states/az/NOTES.md. Other typos followed the same day ("SENATE FACT
  SHEET: 03/07/2032 HHS As Vetoed" for SB 1248 of 2023, "06/19/2022 APPROP As Passed COW" for SB 1740 of 2025):
  `service_note()` now gives a note dated outside those years the day the service posted it (Transaction_Date), when
  that day is inside them, and reads the log's saved notes again each run; the check is a LOOK for up to three notes
  still outside (a typo posted outside the years too), a FAIL for more.
- **A member list that keeps members whose term ended (2026-12-18, Hawaii).** The Legislature's list of legislators
  keeps a member who left beside the successor, with "Term of Office Ended: 02/13/2026" (House 28: Daniel Holt and Cov
  Ratcliffe), and a seat whose new member isn't entered yet shows only the one who left (Senate 18, Michelle Kidani,
  ended June 30). capitol.py keeps the end date; the contacts and the vote names use only members serving, and a seat
  with none keeps the last contacts' member. data_check (hi) fails when two members listed as serving share a seat.
- **A hyphen one source writes and another doesn't (2026-12-18, Arizona).** apps.azleg.gov's roll calls write "Stephanie
  Stahl-Hamilton", Open States' people data (which convert.py matches roll-call names to) "Stahl Hamilton": in the
  2023-24 records read from apps.azleg.gov her votes stayed a name, not her seat (House 21), so they'd have been missing
  from her page and record. `_key()` now reads a hyphen as a space. data_check's `check_sitting_names()` fails, in every
  state, when a floor vote names a member the session's contacts file seats in that house without
  tying it to the seat. Run on every state, it found one more: North Carolina's 2025 roll calls write "Charles Smith" and
  "Carson Smith" in full (two Smiths in the House), and states/nc/convert.py keyed the full names only of members with
  three words or more, so 162 votes stayed names; it now keys every full name.
- **A newer session's first bills untie the older session's votes (2026-12-18, Tennessee, Oklahoma, Maine; the
  District).** The converters on states/legiscan_convert.py tied voters to seats only in the newest session they had
  ("earlier sessions' seats were held by others"); when LegiScan listed 2027's prefiled bills, the 2025-26 votes, still
  the main page's, became names (Oklahoma's 41,840, Tennessee's 11,186, Maine's 32,988), missing from members' pages and
  records. check_sitting_names() found them. Now an earlier session ties its voters by its own contacts file when that
  file was written within the session's years (`L.own_contacts()`, `of_its_time()`: TN, OK, ME, RI, VT, DC). A file
  written later (Tennessee's, Maine's and the District's 2023 files, made in November 2026) lists the members of its
  writing, whose seats then may not be theirs, so that session keeps names, and check_sitting_names() skips a session
  whose file isn't of its time when none of its voters is tied to a seat (a session with any seated voter is still
  checked).
- **A journal's roll call printed its own way (Vermont, 2026-12-18; states/vt/journals.py).** Reading each member's vote
  from the House and Senate Journals, the lists' lengths must equal the tally, and five printings broke that on the first
  biennium read: a town too long for its column runs onto the next line, and pdftotext can put the rest at the top of the
  next column ("Krasnow of South" ... "Burlington", H.955 of 2026: the list stopped at 90 of 125 yeas); "St. Albans" /
  "Town*" with no space before the star; the Senate's singular "The Senator who voted in the negative was: Vyhovsky."
  (S.193, 29-1); a typo, "Yes 11, Nays 19" (H.931); and a tie the Lieutenant Governor broke ("the casting vote of the
  President, who voted “Nay”", H.772, 15-16 with 15 senators each way). The whole biennium added six more: tallies
  printed "Yeas 16 , Nays 13 (3/4ths ...", "Yeas, 29 Nays 0 (" and "Yeas 28, Nays. 0."; a list with no closing period
  ("The Senator absent and not voting was: Morley" then "Adjournment"); a page break stranding a list's last names after
  its period ("..., Williams." and "Brock, Hardy," at the next page's top); a lone "*" line (a vote explanation's mark
  wrapped from "Houghton of Essex Junction"); and "*Chittenden" and "Baruth (presiding)" in the Senate's lists. With
  them all 141 of 2025-26's roll calls read. A roll call whose names don't add up is never
  used (its record keeps LegiScan's names or the tally), and data_check's check_journals() (the journals' `checks()`)
  fails when more than 2% of the roll calls in saved journals don't read, or more than 2% of names match no member.
- **An override counted the wrong way round (Congress, 2026-12-18).** H.R. 185's House override, 415-5, reached the site
  as "The House failed to override the veto: ... notwithstanding. Passed by the Yeas and Nays: (2/3 required): 415 - 5",
  and the bill read "Veto stands" though both houses overrode it (Public Law 119-164). The words were read for "Passed"
  right after "notwithstanding", which Congress.gov writes after a period. states/us/convert.py now decides an override
  from the vote's own count (two-thirds of those voting); data_check FAILs an override line whose count says the
  opposite of its words.
- **Override votes read by more yeas than nays (every state, 2026-12-18).** The page's override road (tracker.html's
  overrideSteps()) reads each house's last floor vote after the veto and calls it carried when its result says so, else
  when it has more yeas than nays; few converters gave override votes a result, and states/vote_result.py's `mark()`
  trusted a line's words ("failed") over its count. So Kansas's Senate overrides of 26-14 (27 of 40 needed: 22 votes in
  2023-26), Virginia's House overrides of 50-46 (two-thirds of those present: 16), South Dakota's House 36-27 (HB 1138 of
  2026) and Alaska's joint sessions (SB 140 of 2023-24: 39-20, 40 of 60 needed, kept as each house's part, 16-4 and 23-16)
  were shown as overrides that carried. Now states/legislatures.json gives each state's share and what it is of
  (`overrideOf`: seats, those present, those voting, Alaska's joint session; `overrideMore` where some bills need more),
  and `vote_result.settle()` (build_data.py and data_check, every state) gives each override vote its result from its
  count: one meeting the share by any reading of the rule is never marked failed, one short of it by any reading is,
  whatever the words; only a count in between is left to the record's words. data_check's check_overrides() FAILs an
  override vote whose result says the opposite of its count and an override line whose own tally says the opposite of
  its words, in every state. Vermont's veto day was the last "Governor vetoed bill" line, the heading of the veto's item
  on a house's calendar (H.158 of 2023-24: January 23, 2024, after the House's override of January 4, which the road
  then left out); vt/convert.py now reads only the first veto as the veto.
- **A prefiled bill's referral dated the session's first day (New York, 2026-12-19).** The Senate's 2027 prefiled bills
  (S11, S12 ...) carry "REFERRED TO <committee>" dated 2027-01-06, weeks ahead, so History showed a step not yet taken
  (data_check and test/wording_check.js: 23 bills with a step after today). states/ny/convert.py's load_session() now
  leaves out actions dated after today (BUILD_TODAY in tests) until the day comes; the bill's last date falls back to its
  publish date. Caught by the existing "step after today" checks.
- **A roll call's number without its votes (Alabama, 2026-12-21).** alaleg.gov's REST API gives each voting line its roll
  call's number ("R 223") but no tally and no members, so members' votes come from Open States' copy of each roll call,
  put on the official number (openstates_source.official_votes()). Open States names some roll calls without their
  number ("Third Reading in House of Origin", a budget isolation resolution); matched against all of a day's lines, 670
  of 2026's 2,508 BIR tallies landed on the wrong bill, so an unnumbered one is matched only within its own bill's lines
  (then every tally and member's vote equal to the Legislature's own copy). data_check's check_al_votes() FAILs a year
  whose votes are Open States' with over 5% of its roll calls left without members, and LOOKs at the count otherwise.
- **Committees named mostly for the bills that got out (Chicago, 2026-12-22).** The Clerk's older records (the 2019-23
  term) say "Referred" with no committee for most ordinances that died in committee (498 of 561) but name one for nearly
  all that got out (1,213 of 1,413). Each committee's figures count only the bills naming it, so every committee looked
  far more open than it was: the bill panel's "92% of bills get out of this committee" for a committee whose ordinances
  got out about 71% of the time, and the Committees table likewise. The profile's `COMM_UNNAMED` now leaves such a term
  out of every committee's figures (build_data.py's `cpast`; the Committees table shows this term so far, with the
  profile's sentence saying why), and Chicago's bill panels give the odds by group over every ordinance (`steps.group`:
  the Mayor's or Alderpersons', general or about one place). data_check's check_named_committees() FAILs, in every
  state, a session where under half as many bills that died at introduction name a committee as of the others, unless
  COMM_UNNAMED lists it (then LOOK). Only dead bills with an action a month or more after their introduction count: bills
  that stopped before any committee are no trap (Wyoming's budget-session bills that failed the introduction vote,
  Kentucky's left in the Committee on Committees, both caught by the first version of the check).
- **A carried-over bill listed twice (Virginia, 2026-12-22).** Virginia files a bill its committee continues to next year
  again in the next year's folder under the same number, so the issue pages listed 2026's SB 717 under 2026 and 2027 (111
  of 2027's 143 issue rows; 86 of 2025's from 2024; New Hampshire's HB 333, retained into 2024). issues_site.py's
  `carried_once()` keeps the earlier copy when the next session's has the same number and title, nothing dated in its own
  session, and either no news after the earlier copy's or an earlier status saying "Carried over"/"Continued". Not by
  number and title alone: that hid new bills reusing them (Texas's prefiled SJR 6 and 8 of 2027, constitutional
  amendments filed again, Connecticut's reserved numbers). Check: issues_site.py's main() prints `issues: LOOK` for any
  bill left in two sessions with the same number, title and last news.

## Legistar's bill pages aren't at the API's id (2026-12-24)

New York City's and Seattle's bills linked `LegislationDetail.aspx?ID=<MatterId>&GUID=<MatterGuid>`, which answers only
"Invalid parameters!": the web page's ID (7927451) isn't the API's MatterId (78213). The owner found it by clicking one.
`gateway.aspx?M=L&ID=<MatterId>` forwards to the right page (states/nyc/convert.py, states/sea/convert.py). Check:
data_check.py's `check_legistar_links()`.

## Bill pages that say only "An act relating to ..." (2026-12-24)

A bill's own page (the one search engines read, build_data.py's `seo_record()`) took "What it does" from the record's
summary first. Where the summary is the bill's enacting title, "A BILL FOR AN ACT to amend the Indiana Code concerning
utilities." or "AN ACT relating to correctional facilities.", that was all the page said, though the bill's panel shows the
legislature's statement under it: 3,968 of Indiana's 4,000 bill pages, about 31,000 in 14 states (Tennessee, Kentucky,
Indiana, Mississippi, Vermont, South Dakota, Montana, Delaware, Pennsylvania ...). `seo_record()` now takes the statement
when the summary is only the enacting title (`ENACTING_ONLY`). Check: data_check.py LOOKs when over 20% of a session's
bills have only the enacting title and no statement (a second source is worth a look).

## Scheduled hearings shown as done; a committee named "None" (2026-12-24)

North Dakota's 2027 prefiled bills carry January hearings in their Hearings list; the converter put every hearing in the
history, so 24 bills showed steps dated after today, and the API names the committee of the Senate's 56 budget hearings
"None" (the string), which went onto agendas as a committee. Now a hearing still to come goes only on the agenda, and a
"None" committee is taken from the room (`hearing_committee()`, states/nd/NOTES.md). Checks: data_check.py's
future-dated history lines and agenda entry format (both caught it in the publish checks).

## A roster page that loads but lists no one (2026-12-25)

New Hampshire's Senate roster added "?v=76e9856" after each photo's address; nh_senate()'s pattern, ending ".jpg'",
found no one, and rosters() kept nothing (no error, so not the last copy): all 24 senators' photos went (20 lost, the
contacts audit). Now a roster function that finds no one raises, so the last copy's seats stay and the log says why, and
the pattern allows a query after the address. Check: the contacts audit's "lost photo" lines.


## A Legistar vote flagged "Pass" that failed (2026-12-25)

Milwaukee's File 211024 (a charter ordinance on the Council's special counsel): the override vote of 2021-12-14, 8-7, has
`MatterHistoryPassedFlagName` "Pass" beside its own text "This motion FAILED by the following vote", and 10 of 15 were
needed. Read as the flag, the veto was overridden and the ordinance law. states/mke/convert.py now takes the text's
"PREVAILED"/"FAILED" over the flag, and an override counts only with two-thirds of the members in office on the roll call.
The same file family also has a stray copy of the Council's "PASSED" row with no body (File 211137, 2021-11-23), now
skipped, and a "PUBLISHED" row before passage (a notice, not the act in effect). Check: data_check.py's override checks
(states/vote_result.py: "override votes shown carried or failed against their count", "override lines whose own count
says the opposite of their words"), which caught it; they run on every place.

## A record renumbered, its vote on the new copy only (2026-12-25)

Chicago: in June 2023 the City Clerk's eLMS gave
items new zero-padded numbers ("O2023-1609" became "O2023-0001684"), each new record naming the old in
`legacyRecordNumber`, and recorded the Council's June 21 vote on the new record only. The old copies stayed "Recommended
to Pass": 51 ordinances shown as waiting for the Council for three years, though the Journal of the Proceedings of June
21, 2023 has every one passed 50-0. Eleven new records are routine (honorary street names), so the download's list
leaves them out. Now convert.py's all_matters() drops a record another names as its legacy number, and carries a
routine new record's outcome (fetch.py's routine_twins_2023.json) to the old copy. Check: data_check.py's
check_stale_floor(), on every place: bills a committee approved with no step for 18 months (LOOK).

## A step dated for some bills only, and a check that read the wrong name (2026-12-26)

Timing averages each step by month over the past sessions. Nebraska's 2015-21 records date no committee approvals
(2026-12-25: build_data.py's `month_dated()` leaves a session out of a step it doesn't date); Vermont's 2015-21 records
date the House's passage for some bills only, so Timing read 92 House passages a session against 247 in the Senate and
the Odds chart's 230. Now a step dated for fewer than half the bills that reached it counts as undated in that session,
and `month_counts()` leaves that session out of its totals (Vermont: 249 a session, from 2023-24, said in a note).

tools/stats_check.py's Timing comparison read the laws as `months.all.law`, a name the build never wrote (it's
`signed`), so it had never run. Read right, with laws passed over a veto added back (Timing counts them as vetoes:
Maine's 270), four places differ, each explained in its KNOWN: laws with no date (Nebraska's 21 settled from the
Clerk's worksheets, Kansas's 6) or dated past the six months after a session (Ohio's 4, Seattle's 5).
**Check:** stats_check.py, daily; a check that can't find its number should say so, not pass.

## A record closed as passed whose actions stop at the committee (2026-12-26)

Chicago: eLMS closes a record with `status` "90-Final", `subStatus` "Passed" and `finalActionDate` (a Council meeting
day), yet 11 records of 2023-26 list no Council vote among their actions: their last step is the committee's
"Recommended to Pass". The landmark designation of The Warehouse (O2023-0001746) read that way for three years; the
Journal of the Proceedings of June 21, 2023 has it passed by roll call. Now convert.py's all_matters() adds the Council's
passage on finalActionDate when no passing action is there and none comes after that day. "Failed to Pass" records with
the same gap aren't touched: the two found contradict their own actions. **Check:** data_check.py's check_stale_floor()
(LOOK), which found it, now skips bills whose status says they failed.

## Last year's dead bills shown as the new session's prefiled bills (2026-12-30)

Virginia: LIS's 2027 BILLS.CSV lists every bill 2026's committees continued to 2027 ("Continued from last session",
`Carried_over` "Y"), and on 2026-11-17 the committees left all 443 of them in committee (`Failed` "Y", "Left in Finance
and Appropriations"). The 2027 page showed them beside the 118 bills really prefiled for 2027, 79% of its list, under
"prefiled bills" (the owner asked about HB 591, "Data centers; policy of the Commonwealth"). 2026's BILLS.CSV has the same
last action, so 2026's page already had their whole story. Now convert.py's `_load_session()` leaves out a carried-over
bill that failed with every step before the session's year (`DIED_BEFORE`). **Check:** data_check.py, for a session not
yet finished: a bill introduced before July of the year before, every step before the session's year, its last a death
("Left in", died, failed, tabled, stricken, indefinitely, inexpedient), FAILs above 5 (it found 407 in Virginia's 2027).
Finished sessions too: Virginia's 2023 file listed 2022's continued bills that died before 2023 opened, so the change
took 155 of them off 2023's page (2022 is outside the window, `states/window.py`); laws unchanged. The statistics check
FAILed on the drop (2026-12-31) and was accepted (`stats_accept=va`).

## A page re-read by the age of a file written on every run (2026-12-31)

North Carolina: fetch.py re-read members' biography pages only when members.json was a week old, but members.json is
saved on every run, so after the first read no page was ever read again. The emails decoded from those pages since
2026-12-30 (`own_email()`) therefore reached no one; Open States' filled in until the owner's email rule of 2026-12-30
stopped showing an address from Open States alone, and North Carolina's page showed an email for 0 of 168 members. Now
each biography carries the day it was read (`"read"`), and one without it or without `"email"` is read again.
**Check:** data_check.py's contacts check ("email or form for only 0 of 168 legislators"), which found it.

## Two members of one last name in a journal, and reports without a roll call (2026-12-31)

Oklahoma's Senate Journal of 2023 writes its two Thompsons "Thompson (Roger)", "Thompson (R)" and "Thompson (Kristen)",
and once "Halls" for Senator Hall; convert.py's `senate_names()` matched bare last names only, so 599 votes were tied to
no seat. It now reads a first name in parentheses as `house_names()` does, and a trailing "s" no senator has. Some 2023
committee reports print no roll call; `senate_roll_calls()` added them as votes of 0-0 (32). A report with no names is
now skipped. **Check:** data_check.py's "votes by names with parentheses not tied to a seat", "votes of 0-0 not marked as
voice votes" and convert.py's "names in the Senate Journal match no member", which found them.

## A page's running head read as a rule's deadline (2026-12-31)

The State Register's pages open with "NYS Register/December 30, 2026" or "Rule Making Activities". states/registers/ny.py
dropped a head on a line of its own after a line break, but a head right after a page's form feed stayed in the text,
inside the field it fell in: "Public comment will be received until: 60 days after publication of this notice. NYS
Register/December 30, 2026" was read as a deadline of Dec 30, so two open rules were shown as closed (Unauthorized prize
games at licensed lottery sales locations, due Feb 28, 2027) and a third, read correctly a week later, stayed on the
closed list as well as the open one; 17 other fields carried a head in mid-sentence ("regula- NYS Register/November 4,
2026 tions"). The head after a form feed is now dropped, a rule read again as open leaves the closed list, and a word a
line's end split ("Commis- sion") is joined again (`unbreak()`, which keeps "low- or no-cost"). **Check:**
data_check.py's `check_rules()`: a running head in any notice field, a rule both open and closed, a deadline on or before
the notice's day.

## A new year's member list written before the source has one (2027-01-01)

Connecticut's and Oregon's contacts.py write contacts_<this year>.json on every run. On January 1 (by UTC for Oregon)
neither legislature's files had 2027 yet, so each wrote a list of 0 legislators; balance.contacts_path() took it as the
legislature in office, and build_data.py stopped both builds ("No legislators in the contacts file; not building"). Each
kept its last pages. Now an empty list isn't written (an empty one already saved is removed), and contacts_path() passes
over one in any state. **Check:** data_check.py fails on a contacts file with nobody in it.

## A new session's member list, half switched on January 1 (2027-01-01)

Utah's API took off the members who left and hadn't put on the new ones (73 of 104), so contacts.py kept "the last
contacts", and 2027 had none: the page listed nobody. Michigan's did the same for its House (76 of 110) and still listed
the old Senate. Texas's parties come from the Legislative Reference Library's page for the new Legislature, empty until
it's sworn in: 146 representatives had no party. check_site.py's contacts() says nothing of a new session until February
15. Now states/seated.py's `fill_elected()` fills such seats and parties from November's winners
(states/elected_members_2026.json) until the official list has them, and a session with no list of its own shows the last one's
(build_data.py's `seated()`). **Check:** check_site.py's `members_listed()`, every day and with no grace: who the site lists, against
the seats (under 93% fails) and with parties.
Six states' converters (AZ, CO, NC, SD, UT, WY) read a session with no member list of its own against the newest list, so 2027's
took the party and seat from 2025's sponsors who had left; now the list nearest the session (`seated.nearest_contacts()`).
**Check:** data_check.py's "have no D or R prime sponsor in parties()", which found it in Utah.

## A prefiled bill with no action yet (2027-01-01)

New York's prefiled bills carry one action, dated the session's first day, which the converter holds back until then. The
emails' list of bills filed again took a bill's filing date from its actions, so New York's came out empty. It now reads
the record's own `first`. **Check:** data_check.py's `check_refiled()` fails on a bill filed again with no filing date.

## Last session's votes untied from their members at midnight on January 1 (2027-01-01)

Eight converters (CA, HI, MI, NC, NH, PA, TX, VA) tied votes to seats only for the calendar's session, so on January 1 every
2025-26 vote became a bare name, though those bills were still the main page's. Now a session with a member list written
in its time keeps its seats (`seated.own_time()`). New Jersey's converter still ties only the calendar's session (its next
is January 2028). **Check:** data_check.py's "left as names, not seats" and "aren't tied to a seat", which found it; they
had failed on the owner's computer that morning and were taken for old data: read them.

Hawaii's stayed untied after that: its contacts.py wrote every session's list again on each run, from today's
legislators, so the 2025-26 list was dated 2027. An ended Legislature's list is now kept as it stood (`ended()`), and a
2025 list written since is put back from states/hi/members_2025.json.

Washington's service listed 121 of 146 members' emails and phones on January 1: a returning member keeps last session's
(states/wa/contacts.py). **Check:** the contacts audit.

## The old Congress taken for over on January 1 (2027-01-01)

states/us/convert.py's CONGRESSES went by the year, but a Congress runs to January 3: members who had resigned (Boebert,
Gonzales, Cherfilus-McCormick, Gomez) were listed as in office again and the committees dropped. It now turns on January 3.
**Check:** tools/office_check.py, daily January 1 to February 15, which found it.

## Signed bills left on the President's desk (2027-01-02)

On December 30-31, 2026 the White House announced 178 signings and vetoes in three statements whose titles give only a
count ("President Trump Signed 65 Congressional Bills Into Law"). states/us/whitehouse.py read bill numbers from titles, so
it passed them over, and 72 (H.R. 2306 among them) still showed "On the President's desk". Another 106 did too, though
Congress's record had "Signed by President.": convert.py waited for the law number, which comes days to weeks later. A
signature alone now makes it a law. It now reads such a statement's page (`batch_of()`), and prints LOOK when a page gives a different number
of bills than its title, or a title looks like a signing it can't read. Most of these pages don't say the day signed, so the
step says "announced by the White House this day". **Checks:** data_check.py's `check_desk()`, which also fails for a week
on a statement that looks like a signing or veto and couldn't be read (whitehouse.json's `_read.unread`); and
`tools/law_check.py`, daily in publish.yml: every law on Congress.gov's own list must be a law here, with its number.

Also: H.R. 2280 of the 119th, never out of committee, had "Presented to President" in GovInfo's file (a clerk's slip,
since taken off Congress.gov). A bill neither house passed isn't taken as presented. When scanning BILLSTATUS files for a
line, read the bill's own `<actions>`: related bills' latest actions are in the same file.

## Congress's newest actions refused for a day (2027-01-02)

states/us/fetch.py's recent() saves where the next run should start; when a run's time ran out it saved the last bill's
updateDate, which is often a day alone ("2026-12-26"), and the Congress.gov API refuses a start without a time (HTTP 400).
Every run from 2027-01-01 21:30 UTC failed the same way and said only "the bill list failed", so Congress's actions came a
day or more late, from GovInfo alone. The start now always has a time, and a refused request prints the API's reason. The
same day D.C.'s law reader crashed on the new Council Period's first day (no folder yet), and Texas's calendars said
"failed (TypeError)" after saving correctly. **Check:** tools/log_warnings.py, daily in publish.yml.
