# Fiscal notes in the bill panel: survey and first build

2026-12-03, the owner's approval of the same day (notes/todo.md 18(b)): in a bill's panel, the official fiscal note (a
link labelled with who wrote it) and, where the note states it plainly, its headline in one short line, never guessed.
Built behind `?fiscal=b` for the owner to see, then (the same day, her approval) live for everyone, with Virginia's, North
Carolina's, Missouri's and Louisiana's headlines added and Texas's held back until 20 from the first GitHub run are read
(states/tx/profile.py's `FISCAL_HEADLINES`; notes/todo.md has the commands). tracker.html's `fiscalNote()`, a "What it
costs" box under "What it does".

**How it was measured.** Each state's data already on this computer (and, for KS, ND, WY, DE, NV and AK, the download
jobs' GitHub artifacts), plus small samples of notes fetched slowly where robots.txt allows (about 500 documents in all,
2-10 s apart). Three helper agents read the states in parallel; their scripts and samples are in the session's scratchpad
(not kept). "Precision" = of the headlines a rule wrote on hand-checked notes, the share that said what the note says.
"Line" = share of notes the rule gives a headline (the rest get the link alone).

## Built (states/<st>/fiscal.py, `notes(session)`; shared wording in states/fiscal_common.py)

| State | Who writes it | Linked (session) | Headline | Checked |
|---|---|---|---|---|
| **TX** | Legislative Budget Board | 3,774 of 9,014 (89R; all 3,441 bills heard in committee, all 1,230 enrolled) | from the note's text, read on GitHub (fiscal.py `main()`, FTP): "No significant cost to the state", "Costs the state about $193 million over two years" (net to general revenue, in the tip), "Adds about $13 million to the state's budget over two years" | link built and seen; the headline's wording checked against about 20 real notes seen through search results; **read 20 on the first GitHub run before turning it on** |
| **OR** | Legislative Fiscal Office | 1,189 (2025), 200 (2026) | Measures.json's FiscalImpact: "No cost to the state" / "Minimal cost to the state" (the statement's own heading); cost tables link only | 20 statements by hand: the field agreed with all 19 that had a heading |
| **UT** | Legislative Fiscal Analyst | 947 of 959 (2025) | the note's first table (General, Income Tax and Uniform School Funds): "Costs the state's general and education funds about $1.1 million a year", "... $500,000 once", "No cost to the state" (only when all funds are $0); link only when most of the money is in other funds | 190 notes of 2025 parsed (189 read, every cell matching a second reader), 22 headlines read by hand, all right; read on GitHub (pf.utleg.gov, 2 s apart) |
| **WY** | Legislative Service Office | every bill (539 in 2025) | the note's first line: "No cost to the state", "No significant cost to the state", "Its cost couldn't be estimated", one appropriation "Appropriates about $3.8 million from the legislative stabilization reserve account" | 20 + 20 by hand (two readers), all right; 67% of notes get a line |
| **NM** | Legislative Finance Committee | 1,083 (2025), 474 (2026) | only tables that say "No fiscal impact" in words with no figure: "No cost to the state" (9-10%) | 20 by hand, all right |
| **VA** | Department of Planning and Budget | 1,579 of 2,366 (2026) | fis.py's `headline()` on GitHub: one table's flat or one-year TOTAL ("Costs the state's general fund about $50,000 once, in FY2027"; ", outside the general fund" for other funds), "No cost to the state", "Minimal cost to the state", "Its costs can be covered within existing budgets"; no line for several tables, "/mtg" cells, varying years, indeterminate | 20 statements by hand (two readers): 12 lines, all right |
| **NC** | Fiscal Research Division | 180 of 2,338 (2025; 55 of 158 laws) | NET STATE IMPACT row, on GitHub (2 s apart): "No net effect on the state budget", "Costs the state about $6.2 million a year", "Adds to the state budget about $2.2 million in 2025–26 and $3.4 million in 2029–30" | 20 notes by hand: 9 lines, all right |
| **FL** | Senate or House committee staff | 878 of 1,758 (2026) | none (link "Staff analysis ›": Florida has no separate fiscal note) | - |
| **MO** | Oversight Division | 774 of 2,037 House bills (2026) | FISCAL SUMMARY's three net-effect rows, on GitHub (20 s apart: robots.txt): "No cost to the state", "Costs the state about $120,000 a year from general revenue" | 26 notes by hand: 13 lines, all right |
| **LA** | Legislative Fiscal Office | 716 (2026) | the fund × year table, checked against the note's own code line, on GitHub: "No cost to the state", "Raises the state's revenue by about $140,000 a year (agency fees)" | 40 notes by hand: 10 lines, all right |
| **US** | Congressional Budget Office | 1,159 bills (119th) | none: cbo.gov answers scripts with a bot check, even /robots.txt; link "Cost estimate ›" with "(as ordered reported by the House Judiciary Committee)" | - |
| **WA** | Office of Financial Management (multi-agency summary; a single agency's note credited to it) | 1,921 of 2,560 (2025), 1,753 of 2,350 (2023), 1,367 of 1,951 (2021): one search a biennium on fnspublic.ofm.wa.gov (no robots.txt), the newest note on the bill itself | the first page's "Total $" rows, the first biennium: "Costs the state about $750,000 over two years (2023–25)", "... and brings in about $560,000 ...", "Raises the state's revenue by about $4.6 million over two years (2025–27)", "No cost to the state"; the link alone for Partial, a state agency's indeterminate line, capital costs, a cost starting later, or a sign that changes between biennia; Revenue's and judicial notes link only; about 60% | 46 of 46 (24 PDFs read here, 22 from a branch run); about 130 notes a run, 10 min, 2 s apart: about 4 days to read all |
| **SC** | Revenue and Fiscal Affairs Office | about a third of bills (filling in: each bill's /fiscalimpact.php list read, the saved flag missing most; 2025 178 and 2023 86 after two branch runs) | the newest version's "Explanation of Fiscal Impact": "No cost to the state" (State Revenue and local N/A, State Expenditure N/A or no impact, no hedge); one recurring General Fund figure -> "Costs the state's general fund about $X a year" (none seen yet: H 3529's is held by "may not begin until funding ... is appropriated"); 12-24% | 23 by hand, all right (all "No cost") |
| **ND** | the agency the note names ("ND Game and Fish"; "State agency" when none) | 246 of 1,051 (2025), 239 of 959 (2023) | section 1's table read by position (pdftotext -bbox: layout text put HB 1176's $473 million in the wrong column), the session's biennium: "Costs the state's general fund about $6.3 million over two years", "Lowers the state's revenue by about $650,000 over two years", "No cost to the state" (empty table and no impact stated), "No significant cost to the state" ("minimal"); about half | 25 notes by hand: 22 lines, all right (after fixing 4 of the first rule's 20) |
| **DE** | Office of the Controller General (a fee impact statement when there's no note) | 187 of 833 (2025), 185 of 785 (2023) | the note's "Cost:" table when its columns are plain costs: "Costs the state about $400,000 a year", "... about $5.5 million over three years (fiscal 2025–2027)", "No cost to the state"; revenue, named funds, ranges, "Indeterminable" -> link; "Not Required" links nothing; about 35-40% | 24 of 24 (61 notes read here, 3 s apart) |
| **NV** | State agencies and local governments (the bill's Fiscal Notes tab on NELIS) | 1,119 of 1,119 (2025), 1,049 of 1,049 (2023) | the line printed on the bill (NRS 218D.415), already downloaded: "Effect on the State: No." -> "No effect on the state budget" (347 in 2025, 31%); "Yes", "May have Fiscal Impact" and appropriations -> link | 20 of 20 against the newest printed texts |
| **AK** | State agencies (the bill's BASIS Fiscal Notes tab) | 420 of 707 (2025-26), 402 of 684 (2023-24) | "No cost to the state" only when every note the bill has had is "N" and each one's analysis (read on GitHub, shared with analysis.py) doesn't call the cost uncertain (HB 324 of 2025: "N" but "indeterminate") | 30 of 30 (a probe run's 54 notes and a branch run's 91) |
| **OH** | Legislative Service Commission | 113 of the first 117 bills read on GitHub (136th; all within about 3 days of runs: analyses.py keeps the documents page's Fiscal Notes list) | none (the newest note, its version: "final", "as passed by the Senate") | branch run; 2 notes opened |
| **KY** | Legislative Research Commission | 37 of 1,230 (2026), 79 of 1,032 (2025), 75 of 1,181 (2024) | none (the newest FN note on a version the bill took: "as introduced", "with the House committee substitute (1)") | 4 bills by hand |
| **AR** | the Joint Committee on Public Retirement's actuary, else the retirement system's | 35 (2025), 35 (2023): retirement bills only | none (link "Actuarial cost study ›"; DFA's fiscal impact statements aren't listed in bulk) | branch run; 3 studies opened |
| **IA** | Legislative Services Agency | 22 of 2,322 here (2025; up to 255 as fetch.py reads the official bill histories) | none | 1 note opened |
| **NE** | Legislative Fiscal Office | 1,246 of 1,366 (2025), 1,398 of 1,553 (2023) | none (view_fiscal.php: the PDF, or a list newest first; 2026 notes are images) | 11 links opened, all a note or a list |
| **MI** | House or Senate Fiscal Agency (its bill analysis's FISCAL IMPACT section, kept apart from "What it does") | 1,580 of 3,646 (2025-26), 1,632 of 3,299 (2023-24): every bill with an analysis, all read (2026-12-10) | "No cost to the state" only from the section's first sentence ("would have no fiscal impact on the state"); 14% | 28 of 28 |
| **MD** | Department of Legislative Services (Fiscal and Policy Note) | 1,768 of 1,881 (2026), 94-95% each year since 2023 (each HB and SB's note asked for on GitHub, 2 s apart; a revised note re-read with If-Modified-Since) | "State Effect: None." -> "No cost to the state"; "does not materially affect State finances" -> "No significant cost to the state"; no dollar figures; 25% | 20 of 20 |

Utah's money step: a bill not yet held whose newest note shows a cost of $20,000 or more to those funds (`fn.big`) gets
one grey line in `moneyAhead()` saying the other house *can* hold it (Joint Rule 4-4-101), not that it will: of 2025's
bills that reached the other house, about 4 in 10 with such a note were held (77% of the held bills had one; several
others passed "under suspension"). Measured on a stratified sample of 80 bills (30 held, 50 not).

## Second round (2026-12-03, built the same day; in the table above)

Five helpers, one per group, each reading its own notes on GitHub (each state's download job, paced, each note once) and
hand-checking 20 or more headlines. Washington, Michigan, Maryland, South Carolina, North Dakota, Delaware, Nevada and Alaska with headlines;
Ohio, Kentucky, Arkansas, Iowa and Nebraska links only.
Not built:
- **California:** its Appropriations Committee analyses open only from the bill's leginfo Bill Analysis page, which
  "Committee analyses" under What it does already links; a "What it costs" link would show the same page twice, so it
  was dropped (leginfo answers scripts with a Cloudflare challenge: no headline possible).
- **Kansas:** the fiscal note PDFs answer this computer with a Cloudflare challenge (403): skipped, not worked around
  (the addresses are in bill_status.json, associated_documents.fiscal_note, 1,012 of 1,484 bills, if access changes).
- **Indiana:** iga.in.gov answers every path with its app's empty page, so no address could be confirmed to open the note.
- **Montana:** the data has only a yes/no flag; each note's address would cost a request a bill at the 10 s crawl delay.
- **Skip (as before):** New York's memo "FISCAL IMPLICATIONS" (the sponsor's, not an office's: 43% "None", 31% "to be
  determined", 2 of 80 a figure); Idaho's "Statement of Purpose / Fiscal Note" (the sponsor's; already linked); Colorado
  (robots.txt bars /bill_files/*/download) and Minnesota House (/Fiscal2/): blocked.

## Checked again (2026-12-10)

Live headlines against the official notes, stratified by kind. What was wrong, all fixed (the state's fiscal.py or
fis.py says how; the notes are read again on GitHub over the next runs, with the link alone until then in Utah and
Virginia):
- **Utah:** the note of a substitute that was filed but never adopted (88 of 2026's 1,006 bills; SB 60, a tax cut, read
  as adding $53 million a year); money moved between funds (SB 65's "$887 million a year" nets to $45,000); budget bills;
  "No cost" where the table is $0 but the words aren't (HB 537: "may forgo ... $58 million").
- **North Carolina:** "($135.0)" read as a gain (H 48); a note's own wrong unit (H 1138: "$148 billion"); licensing
  boards' fees called the state budget's; notes on an edition since replaced (headline dropped, the link says which).
- **Virginia:** cents ("$89,778.65" read as $65); the $50,000 a bill must carry when its prison cost can't be worked
  out, called its cost; "no impact if ..."; a cost that ends called "a year". The line now names the version.
- **Louisiana:** two figures the note calls "up to" or temporary; local notes are the Legislative Auditor's. Version named.
- **South Carolina:** the one serious error: "No cost to the state" where one agency's part said no impact and another's
  gave a cost (S 717 of 2025, $126,353 a year; H 3437, $73 million added to the pension system's liability; 9 of 184
  headlines). A dollar figure anywhere now means no "No cost"; "minimal" reads "No significant cost". The cost line had
  never appeared: "may not begin until funding ... is appropriated" counted as a hedge, so H 3529 and H 3521 (new judges)
  now have one, and those two are all it finds.
- **North Dakota:** of 199 headlines, 22 dropped: "no fiscal impact for" one agency only (HB 1274 of 2023), forms left
  blank or "Bill withdrawn" (SB 2162, SB 2318 of 2025), a cost only "if it is intended for the court system" (HB 1138),
  costs already in the budget (HB 1110), a range's midpoint, boards' own fees, two notes on replaced versions. "By": 57
  notes named a telephone number (the form's agency line was blank); abbreviations are spelled out (`agency_name()`).
- **Michigan:** the reading is done and the low share (14%) is real: of 3,359 bills with an analysis, about 1,980 have a cost or an unknown,
  most of the rest name one department or give "no direct" impact. "No fiscal impact on revenue" and a cost given a
  sentence later ("the Department of State may incur ...") no longer read as no cost (12 bills); "no impact on the state
  but costs for school districts" now does (24 bills).
- **Delaware:** the table's figures all right; a note that calls part of its cost unknown (HB 387) now gets the link
  alone (its 135 notes with a headline are read again on GitHub).
- **Maryland:** all right (11 notes, and every distinct State Effect wording with a headline read).
- **Missouri:** nothing wrong in the headlines; three bills of 2026 linked a Senate committee's note, not the final one.

## Rules every reader follows

- The newest note only (a note is rewritten as the bill changes; the line names its version: "as introduced").
- Any of indeterminate, unknown, could, up to, at least, range, partial, "see below" -> the link alone (WY and OR, whose
  notes say "indeterminate" as their finding, say so).
- A figure only from one stated total (TX's net line, UT's first table, WY's one appropriation), named by its fund where
  it isn't the whole state; two significant figures ("$1.1 million", "$193 million"); "about".
- No headline from a flag that only says a note is or isn't required (DE's "Not Required", NH's FN, WI's (FE)).
