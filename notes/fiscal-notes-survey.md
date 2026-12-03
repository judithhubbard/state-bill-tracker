# Fiscal notes in the bill panel: survey and first build

2026-12-03, the owner's approval of the same day (notes/todo.md 18(b)): in a bill's panel, the official fiscal note (a
link labelled with who wrote it) and, where the note states it plainly, its headline in one short line, never guessed.
Built behind `?fiscal=b` (tracker.html's `fiscalNote()`, a "What it costs" box under "What it does") for the owner to
see; nothing shows without the switch.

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
| **VA** | Department of Planning and Budget | 1,579 of 2,366 (2026) | not yet (link "Fiscal impact statement ›") | - |
| **NC** | Fiscal Research Division | 180 of 2,338 (2025; 55 of 158 laws) | not yet (incarceration and actuarial notes say so in the link) | - |
| **FL** | Senate or House committee staff | 878 of 1,758 (2026) | none (link "Staff analysis ›": Florida has no separate fiscal note) | - |
| **MO** | Oversight Division | 774 of 2,037 House bills (2026) | not yet | - |
| **LA** | Legislative Fiscal Office | 716 (2026) | not yet | - |
| **US** | Congressional Budget Office | 1,159 bills (119th) | none: cbo.gov answers scripts with a bot check, even /robots.txt; link "Cost estimate ›" with "(as ordered reported by the House Judiciary Committee)" | - |

Utah's money step: a bill not yet held whose newest note shows a cost of $20,000 or more to those funds (`fn.big`) gets
one grey line in `moneyAhead()` saying the other house *can* hold it (Joint Rule 4-4-101), not that it will: of 2025's
bills that reached the other house, about 4 in 10 with such a note were held (77% of the held bills had one; several
others passed "under suspension"). Measured on a stratified sample of 80 bills (30 held, 50 not).

## Next, ranked (population, then reliability); each needs the notes' text read on GitHub

1. **Virginia's headline** (8.8 M): fis.py already reads each DPB statement; keep its "Fiscal Summary" and the tables'
   TOTAL rows too. Rules found: a flat TOTAL ("Costs about $X a year from FY2027 (general fund)"), one year ("$X once, in
   FY2027"), no-cost sentences (`there is no anticipated (state )?fiscal impact|...`), "Minimal fiscal impact", "absorbed
   within existing resources"; reject any table with a "/mtg"-style cell or an empty TOTAL. 20 by hand: 11 of 11 right
   with that fix; about 55% get a line.
2. **North Carolina's headline** (11 M): the SUMMARY TABLE's NET STATE IMPACT row (units from "($ in millions)"); "No
   Fiscal Impact" -> "No net effect on the state budget" (General Fund only: say "budget", not "no cost at all"); no line
   for PARTIAL / No Estimate Available / local-only notes. 9 of 9 right; about 45%. About 200 PDFs a session.
3. **Missouri** (6 M): FISCAL SUMMARY's "Total Estimated Net Effect" rows; all $0 or one flat state row; no line on
   Unknown / could / exceed / up to. 13 of 13; about 50%. documents.house.mo.gov asks 20 s between requests.
4. **Louisiana** (4.6 M): the fund × year table; all $0 with the "no anticipated direct material effect" sentence, or one
   flat row; "SEE BELOW", blanks or "indetermin" -> link. 10 of 10; about 25%.
5. **Washington** (7.8 M): OFM's multi-agency summaries (fnspublic.ofm.wa.gov, no robots.txt; search JSON then PDF):
   "Estimated Operating Expenditures ... Total $" for 2025-27; "indeterminate" wording -> link only. 13 of 20 sampled bills
   had a final note; 10 of those the multi-agency form.
6. **Michigan** (10 M): the Fiscal Agencies' analyses already downloaded, but texts.py drops FISCAL IMPACT: keep it apart.
   Only "would have no fiscal impact on the state" (first sentence) and appropriation bills' totals. 6 of 6; about 30%.
7. **South Carolina** (5.4 M): RFA's statements (a new small download; the saved flag undercounts): "No cost" when every
   section but State Expenditure is N/A, or one "increase in General Funds expenditures of $X annually". 9 of 9; ~30%.
8. **North Dakota, Delaware, Nevada, Alaska** (small): ND section 1's table by column (12 of 12 with the sign rule; 60%);
   DE's "Cost:" block (6 of 6, 9 of 9 with a Total column; "Not Required" is not "No cost"); NV's "Effect on the State:
   No" printed on the bill -> "No effect on the state budget" (6 of 6; 31% of bills; link the bill's Fiscal Notes tab);
   AK's FiscalImpact flags, every department "N" -> "No cost to the state" (about 40%; the PDFs at akleg.gov /PDF/ block
   this computer though robots.txt allows them: GitHub only, and check first).
9. **Maryland** (6 M): DLS's Fiscal and Policy Note (mgaleg.maryland.gov/<year>RS/fnotes/bil_000<last digit>/hb0484.pdf,
   no robots.txt): only "State Effect: None." and "does not materially affect State finances"; no plain dollar figures.
10. **Link only:** California (Appropriations analyses; leginfo's billAnalysisClient page), Ohio (LSC, the documents page
    analyses.py reads), Kansas (Division of the Budget: agency-by-agency prose, 1 of 2 tables read right; Cloudflare
    challenge for scripts here), Indiana (LSA, 98% linked in the bill JSON, but iga.in.gov answered with error pages:
    check one link by hand first), Kentucky (LRC; FN notes only 2-6%), Arkansas (three kinds of writer; DFA's "None" can
    sit beside costs), Iowa (8-10%, prose), Montana (OBPP scans: OCR reads the summary table, 12 of 12, but about 4 hours
    of requests a session at the 10 s crawl delay), Nebraska (most notes don't show on view_fiscal.php; 2026 notes are
    image-only).
11. **Skip:** New York's memo "FISCAL IMPLICATIONS" (the sponsor's, not an office's: 43% "None", 31% "to be determined",
    2 of 80 a figure); Idaho's "Statement of Purpose / Fiscal Note" (the sponsor's; already linked); Colorado
    (robots.txt bars /bill_files/*/download) and Minnesota House (/Fiscal2/): blocked.

## Rules every reader follows

- The newest note only (a note is rewritten as the bill changes; the line names its version: "as introduced").
- Any of indeterminate, unknown, could, up to, at least, range, partial, "see below" -> the link alone (WY and OR, whose
  notes say "indeterminate" as their finding, say so).
- A figure only from one stated total (TX's net line, UT's first table, WY's one appropriation), named by its fund where
  it isn't the whole state; two significant figures ("$1.1 million", "$193 million"); "about".
- No headline from a flag that only says a note is or isn't required (DE's "Not Required", NH's FN, WI's (FE)).
