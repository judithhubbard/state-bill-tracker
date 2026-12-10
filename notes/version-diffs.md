# What changed in this version: amended bills (exploration, 2026-12-02)

The owner asked (2026-12-02): when a bill is amended (S1234 -> S1234A -> S1234B), show what the amendment changed, added
and removed text, plainly. Exploration and a mock only; nothing on the site changed.

Prototype: `tools/version_diff.py` (not used by the build). Mock: a script laid over the live /ny/ page through a local
proxy (analytics stripped), behind `?diff=b`; screenshots listed at the end.

## 1. New York: what the Senate API gives

- **One request per bill returns every print's full text.** `/api/3/bills/2025/S2047` (any print number, S2047A too)
  answers with `amendments.items` = {"": original, "A": ..., "B": ...}, each with `fullText` and its `publishDate`.
  Checked on 10 bills of 2025-26 and one of 2023-24 (S209A): every print is there, not only the active one.
- **Use `fullTextFormat=TEMPLATE`.** The default (PLAIN) shows new law in CAPITALS and old law in [brackets], so the
  real wording's case is lost. TEMPLATE gives the printed lines in their own case with explicit marks:
  `<span class="ol-changed ol-added">` for new law (underlined in print) and `[<span class="ol-changed ol-removed">…</span>]`
  for old law the bill deletes, plus `ol-header` and `ol-page-break`. (`fullTextFormat=HTML` came back shorter and no
  more useful.) Works for 2023 too.
- **Cost:** the answer is 25-270 KB per bill (mean about 100 KB with TEMPLATE; a print's template averages 21,000
  characters). One request per amended bill gives all its diffs; after that, one request when a bill gets a new print.
- **The site stores none of it.** fetch_bills.py asks with `view=no_fulltext`; data/texts_<session>.json holds the
  sponsors' memos ("What it does"), not bill text; budget_prints.py keeps only each Article VII print's day and act
  clause. A record's `vers` (S1234 / A617 ...) is the bill's numbers in each house, not its prints; `activeVersion` is
  the only print-level fact kept.

## 2. How often, and what it would cost

From the saved bill lists (resolutions left out):

| session | bills | amended (A or later) | prints after the first | laws | laws amended |
|---|---|---|---|---|---|
| 2025-26 (copy of 2026-10-28) | 21,527 | 3,517 (16.3%; Senate 16.6%, Assembly 16.1%) | 4,732 | 1,077 | 318 (30%) |
| 2023-24 | 19,982 | 3,580 (17.9%) | | 1,456 | 529 (36%) |

Active prints 2025-26: A 2,606, B 663, C 201, D 41, E-G 6. So about one bill in six, and a third of laws, have at least
one "what changed" to show.

Sizes, from 18 diffs of the 10 sample bills (compact JSON, gzipped):

| | median | mean | max |
|---|---|---|---|
| one diff (this prototype's record) | 550 B | 880 B | 3.1 KB |
| the print's own words, for comparison | 1.5 KB | 3.1 KB | 11.7 KB |

The 18 together gzip to 11.3 KB against 15.9 KB separately (a piece of many diffs compresses about 30% better).

- **Keeping every print's full text** in the page: 26,259 prints x about 3 KB = about 80 MB gzipped a session. Out of
  the question; even the build's cache shouldn't hold it.
- **Diffs computed at build time** (or better, at download time, kept like budget_prints): 4,732 x 880 B x 0.7 = about
  **3 MB gzipped for 2025-26.** NY's 101 shards are about 4 MB (SHARD_GZ 40 KB each), so putting the diffs in the shards
  would make every opened bill's download about 75% bigger, for a fold most people won't open.
- **Recommended split:**
  - In the shard (what the fold's line needs): per print after the first [letter, day, words added, words taken out,
    flags: title / effective date / sections added]. About 25 B gzipped each: about 120 KB in all, 1.2 KB a shard (3%).
  - The changes themselves in diff pieces, `data/v/<session>.<hash>.d<k>.json`, grouped by `shard_of()` as the bill
    shards and sized to about 40 KB gzipped: about 75 files for NY's current session (the site is at 17,269 of 20,000
    files). Fetched when the fold opens (and on hover with the bill's shard, as `prefetchBill()` does). Current and
    upcoming sessions only at first; past sessions could carry them in their single `more` file later.
  - On the download side: data/ny/version_diffs_<session>.json.gz (the compact records, about 3 MB a session, in the
    Actions cache, not git), filled by a states/ny step one request per bill whose `activeVersion` is newer than the
    saved one; the first fill (3,517 bills, 2 s apart, about 2 hours) spread over runs with a time limit as other slow
    fills are. Only the diffs are kept, never the texts.

## 3. A diff that reads well

What the prototype does (tools/version_diff.py):

- **Leaves out what isn't the bill:** the header (its procedural history changes with every print: "amended and
  ordered reprinted, retaining its place..."), line numbers, page heads ("S. 2047--A 2"), the "EXPLANATION--Matter in
  italics..." footer and the LBD drafting code. Words broken at line ends ("relation-" / "ship") are joined; the hyphen
  is kept when the text writes the word with one elsewhere, after number words (sixty-six) and between capitals.
- **Keeps the bill-vs-law marks apart from the version-vs-version change.** Every word carries its own mark: text, new
  law (underlined) or old law the bill deletes (brackets). Words are compared with their marks, so a print that now also
  deletes a word of current law is a change, and the display writes that old law in [brackets] with one line of
  explanation ("Words in [brackets] are current law the bill would delete"). The underline marks aren't shown (the
  diff's own highlight is the "added" mark; showing both confused).
- **Matches sections, not positions.** The bill's sections (Section 1., § 2., § 3. ..., in order, so quoted law
  sections like "§ 6612." aren't taken for them) are paired between prints by their words, best match first (0.5 or
  better), their numbers ignored. An added section shows whole as "Section 3 (new)"; a dropped one struck as "(taken
  out)"; renumbering alone is no change; sections reordered get one line ("Puts its sections in a different order":
  A1364B swapped its sections and changed no words, which a plain diff showed as 400 words out and 400 in). The
  effective-date sections are paired even when the sentence changed entirely.
- **Word level, with little context.** Changes fewer than 6 equal words apart are joined; 12 words of context each side;
  long unchanged stretches between changes collapse to "…"; a run over 70 words shows 60 and "Show all 159 words".
- **Says where.** Each change is labelled with its bill section and that section's opening ("Section 1 · Subdivision (w)
  of section 1-c of the legislative law ... is amended to read as follows"), and inside a long section with the law
  section it falls in ("In § 239-o. Self-certification and turnover certification."). A10727's 18,000-word article
  reads by section this way.
- **Facts first:** "Now takes effect 180 days after it becomes law (was: right away)." "Its title now reads ..." "Adds
  a section." "No words changed."

Read over on the 10 bills (all 18 diffs): every one reads as what the amendment did. Notes:

- Small real changes stand out well: S620B moves a deadline from 2028 to 2029; S8267B fixes "town of Fishkill" to "town
  of Rochester" in a Rochester housing-fund bill; A5709A moves a report from 2025 to 2026.
- Substantive rewrites read as a marked-up paragraph (A1029B adds "if medically necessary", narrows the offences and adds
  a hearing; S4722A replaces "a variety of names" with a list of ten rivers; S2047A rewrites the SUNY/CUNY exclusion).
- Noise left: punctuation-only changes (S5769B drops quotation marks; S4722A "Effective" -> "Effectively"), and a new
  article's table of contents repeating a renamed heading (A10727B). Both could be folded ("punctuation only") later.
- The "…" for a skipped stretch inside a joined change ("the victim of or a … or is alleged") reads a little oddly;
  a line break there would be better.
- A bill that moved its new law from one chapter to another (A1364A: education law -> public health law) is honestly a
  rewrite; the diff is long but true. Over 120% of the text changed would say "Most of the text was rewritten" instead.

Example (S2047A, May 19, 2025, compared with the bill as introduced):

> **Section 1** · Subdivision (w) of section 1-c of the legislative law ... is amended to read as follows
> … an established securities exchange). Provided, however, that such term shall not include ~~an individual whose~~
> **a relationship between an individual and a college or university, as such terms are defined in section two of the
> education law, when such individual is employed by such college or university as a teaching professor, adjunct
> professor, ... or similar teaching role, when such individual's** only state employment is through the state
> university of New York or the city university of New York as a **teaching** professor, ... that does not ~~supervise
> other state employees or manage~~ **include the supervision of other state employees or the management of**
> grant-funded projects or research.

Example (S620C, Jan 21, 2026, compared with S620B):

> • Now takes effect 180 days after it becomes law (was: right away).
> **Section 3** · When it takes effect: This act shall take effect ~~immediately.~~ **on the one hundred eightieth day
> after it shall have become a law.**

## 4. The mock (second version, 2026-12-02, the owner's design)

The first mock (a marked-up diff per print, gold highlight) was replaced by the owner's design. Still a mock: a script
laid over the live /ny/ page through a local proxy, behind `?diff=b`; nothing on the site changed.

A fold right under History: **"What changed since it was introduced · 3 amendments, the last Jan 21, 2026"** (with
"· Largely rewritten in S8852B" when one amendment was). Inside, in this order:

1. **A short plain list** of everything changed between the bill as introduced and its current print (the prototype's
   `plain()`), no marked-up text: "Now takes effect 180 days after it becomes law (was: right away)." "New title: ..."
   "Section 1 changed (subdivision (w) of section 1-c of the legislative law): 63 words added, 9 words taken out."
   "Section 7 changed (...): “2025” is now “2026”." "Section 4 added (adds a new subdivision 21 to section 378 of the
   executive law)." "2 sections taken out: ...". Each changed section is named by what it amends (the section's own
   opening, "Subdivision ... of the X law is amended", cut to its subject) or by the headings of the law sections the
   changes fall in ("the part on definitions (§ 239-m), self-certification and turnover certification (§ 239-o)");
   small swaps (5 words or fewer a side, 3 at most) are quoted as “old” is now “new”. A rewrite says "4 new sections
   replace 3 original ones." instead of a line per section.
2. **A two-way switch, "Changes marked" / "Clean"** (the site's `.seg` control). Marked: old words struck through in
   grey, new ones on a light blue highlight with a blue underline (not gold: gold now means "passed both houses"; the
   blue is lighter and greener than the parties' muted blue). Clean: the same changed passages as they read now, no
   marks, sections taken out reduced to one line ("Sections 1, 2 and 3 of the original were taken out."). Unchanged
   text collapsed to "…" as before; one grey line under the switch says what the view shows ("Struck: taken out.
   Blue: added." / "The changed passages as they read now."). Then "Compared with S620 as introduced (Jan 3, 2025).
   Unchanged text is left out. Full text of S620C ›" (the Senate's page for the current print).
3. **"Each amendment"**: one fold per print, newest first, one line each from the prototype's `line()`: "S620C, Jan
   21, 2026: takes effect in 180 days instead of right away", "S620B, Jan 15, 2026: “twenty-eight” is now
   “twenty-nine”", "S8852B, May 26, 2026: largely rewritten". Opened, each shows its own plain list and passages, in the
   switch's mode. (A bill amended once has no such list: the whole view is that amendment.)
4. **Largely rewritten:** when one amendment changed more than half the words (`REWRITE = 0.5`: words taken out plus
   words added over both prints' words), the list opens with "Largely rewritten in S8852B (May 26, 2026)." in bold and
   the switch starts on Clean. In the 20 bills read, 2 passed the threshold, both clearly rewrites (S8852B: 0.91, a
   parkland lease redone section by section; A2439A and C: 0.93 and 0.95, a grant program moved from one law to
   another); the highest below was 0.39 (A1029, the whole history; its largest single step 0.29).

Checked at 1100px (light and dark) and 375px: no sideways scroll. Wording rough edges left: a section that doesn't
amend a law is named by its opening words in quotes; "changes section 1 (the education law)" is vague for a big
change; resolutions' sections ("Resolved (if the Assembly concur), That ...") are cut to the section of the
constitution they change.

## 4b. Built for New York (2026-12-02, the owner: "say WHAT changed, not where")

Now on the site's own code (docs/features.md, states/ny/NOTES.md), on by default where a bill has a record:

- **The sponsor's memo first.** Senate and Assembly memos have a "DIFFERENCE BETWEEN ORIGINAL AND AMENDED VERSION (IF
  APPLICABLE):" section. Of 2025-26's 3,535 amended bills (memos for 3,488 current prints), 464 memos have the heading
  and 402 say something there (11.4% of amended bills: Senate 85, Assembly 317); the rest are "N/A", "None", "This is a
  new bill", a template's "Click here to enter text." or empty. Read (A2629A): "The A print would remove provisions
  requiring District Attorneys to notify the Office of Professional Misconduct following a conviction." (A7828A): "The
  amended version of the bill clarifies that "commercial insurance" includes property, general liability, and umbrella
  coverage ... It Increases the per-unit cap from $250 to $3,000 ..." Shown
  up to two sentences, "From the sponsor's memo.", with the effective-date line.
- **Otherwise rules, never a summary of its own:** the effective date; a number, sum, date or year as its whole phrase
  ("“December thirty-first, two thousand twenty-eight” is now “December thirty-first, two thousand twenty-nine”", not
  "“twenty-eight”"); a definition added, dropped or changed ("Changes the definition of “reportable business
  relationship”": S2047A, now said in words); a clean list addition ("Now also covers “X”"); a one- or two-word swap of
  content words when it's the section's whole change ("“Fishkill” is now “Rochester”"); cross-references counted, never
  quoted ("5 cross-references changed": the old "“section” is now “sections two and”" fragment is gone); paragraph
  renumbering and plurals said nothing about. Else "Section 1 changed (the education law)" or "(customer privacy, in the
  public authorities law)", the law sections' headings in words. At most six lines ("And 3 more changes, below.").
- **Shares measured:** memo 11.4% of the 2025-26 amended bills (all of them, from the saved memos). For the rest, on the
  20 bills read here: every line from the rules 5, rules plus a "Section N changed" line 14, only "Section N changed" 1.
  The full count comes from the first fill on GitHub: the download prints it ("top list from: fallback N, memo N,
  mixed N, rule N").

## 5. Other states

What each legislature publishes of a bill's versions, and what our downloads already hold (from each state's NOTES.md
and fetch code; "not checked" where the source wasn't opened today):

| state | each version's text published | what we hold | notes |
|---|---|---|---|
| NY | yes, every print, one API request a bill | none (memos only) | this note |
| CA | yes, pubinfo zip: every version (BILL_VERSION_TBL + text files) | introduced, latest and chaptered versions, parsed (fulltext.json.gz); amended versions in between pass through the daily zip unkept | CA's amended prints mark the change from the previous version themselves (italic added, struck deleted): the diff may need no computing. Verify on the text files' markup. Cheapest second state. |
| TX | yes, FTP billtext/HTML per version (I introduced, H/S committee reports, E engrossed, F enrolled) | introduced only (billtext.py) | one more file per version on the same FTP host |
| WA | yes, web services' documents by class (original, substitute, engrossed, enrolled) | introduced only (billtext.py, leads.json) | same host, no robots.txt |
| OH | yes, SOLAR API, each version's HTML (`download_html`) | introduced only, for possible twins (twintext.py) | LSC also writes an analysis of each version |
| MI | yes, documents/<session>/billintroduced, engrossed, enrolled, substitutes (not checked) | introduced only (billtext.py) | Word HTML marks new/struck law like NY's |
| MN | yes, Revisor's page per engrossment (TEXT_VERSION_LIST) | version 0 only (billtext.py) | the Revisor shows amended text marked |
| NC | yes, editions v0, v1, ... (PDF and HTML) | v0 only (billtext.py) | 2-second crawl delay |
| WI | introduced and enrolled text; each amendment its own document ("Page 3, line 4: delete ...") | LRB analysis as introduced | the amendment documents are the changes, written as instructions; a diff of introduced vs enrolled is possible |
| IL | current version's text, each amendment as its own document | the LRB synopsis of each amendment (read for laws' summaries) | IL's amendment synopses already say in words what each amendment does: maybe better than a diff |
| FL | yes, each version on flsenate.gov (filed, committee substitutes c1, c2, engrossed, enrolled) | none | 10-second pace already spent on bill pages |
| NJ | each version's text on pub.njleg.gov | introduced text's statement; the committee statement, which describes the committee's amendments in words | show the committee statement's amendment paragraph first |
| MA, VA, PA, others | not checked | | |

## Recommendation

1. Build it for New York first, as above: diffs computed at download time from TEMPLATE text, kept as compact records
   (not texts), a small summary per print in the shard and the changes in about 75 diff pieces fetched when the fold
   opens. About 3 MB gzipped a session in files, about 3% on each shard, and one API request per new print.
2. Then California, whose amended prints may carry the change marks themselves, and whose versions already pass
   through the daily download.
3. For NJ and IL, show what the legislature already wrote about each amendment (committee statements, amendment
   synopses) before computing diffs.
4. Before building: fold punctuation-only changes and break lines at "…" gaps. The design is the owner's (section 4):
   the record per bill is then the whole-history diff plus each print's, with the plain lists: for 14 bills, 21.3 KB
   gzipped in one piece against 19.3 KB for the per-print diffs alone (the whole-history diff repeats words the
   per-print ones have, which gzip mostly absorbs): about 10% more than the sizes above.

## 6. Built for California (2026-12-03)

The same fold and page code as New York's (states/ca/version_diff.py, version_diffs.py; states/ca/NOTES.md has the
measurements and the 20 bills read). What section 5 guessed, checked:

- **The marks are there, but not everywhere against the previous version.** Each amended version marks what the
  amendment added and struck, whole bill sections included, and for text that was in the previous version the marks
  reproduce it exactly (459 of 474 paired sections on 40 random bills; 116 of 124 amendments wholly from the marks). A
  code section an amendment first brings into the bill is printed with its changes to existing law instead, and a few
  changes go unmarked, so each section's marks are used only when they reproduce the previous version's text, else
  the words are compared as New York's. Where both apply the marks read better: they strike and add whole phrases.
- **The top line** comes from the other house's floor analysis (49% of amended bills have one on their latest
  version: the Senate's "Assembly Amendments", the Assembly's concurrence "Senate Amendments"), labelled with whose
  amendments and whose analysis. Committee analyses' "author's amendments" (proposed, not always taken) and the
  Legislative Counsel's Digest (it describes the bill, not the change) aren't used.
- **Rules of its own:** urgency clause, vote needed, appropriation, subject, end dates added or dropped, merged-with-
  another-bill sections as one line; a bare number swap without a unit is left to the section's line.
- **Size:** 81% of California's bills are amended (New York 16%) and they are longer: about 2.2 KB of details a bill,
  7.6 MB for 2025-26, so its diff pieces are 80 KB (`DIFF_GZ` in its profile): about 95 files.
- **Names:** versions have no letters; the records call them "A98"/"S96" (house and version number) and the profile's
  `vdNames()` says "Amended in the Senate", "Largely rewritten in the Assembly, Mar 19, 2026".

## 7. The next states (2026-12-03): measured, then Texas, Washington and New Jersey built

The order the task gave: value = population x how often bills are amended x whether each version's text can be read
from an allowed source. Measured from this computer with small samples (a folder listing or a few files each; the full
copies are read on GitHub):

| state | each version's text | marks against the version before | official account of an amendment | amended bills | verdict |
|---|---|---|---|---|---|
| TX (31M) | yes: FTP billtext/HTML, one file a version (I, H, E, S, F), no limit stated (billtext.py reads 4 at a time) | no: only new law underlined, current law struck and bracketed | **yes:** the House committee's bill analysis of a committee substitute, "COMPARISON OF INTRODUCED AND SUBSTITUTE" (or "OF SENATE ENGROSSED AND SUBSTITUTE"); Senate Research Center analyses have none | 89R: 2,981 bills with more than one version file (10,849 files; 2,672 House committee analyses); in 31 sampled, 21 had a version that differed (an unamended committee report repeats the text) | **built** |
| FL (23M) | flsenate.gov bill pages link each version as PDF only (BillText/c1/PDF; no HTML link on the page) | struck/underlined against current law (lost in pdftotext) | staff analyses (PDF) have a committee-substitute section (not opened today) | committee substitutes are common | not now: PDFs only, Crawl-delay 10 already spent on the bill pages (about 6,000 requests = 17 hours a session) |
| PA (13M) | palegis.us, each printer's number | against current law | no nonpartisan account found (the Appropriations Committees' fiscal notes) | not measured | not now: palegis.us answers 403 to this computer (robots.txt itself 403), so nothing could be sampled here; GitHub's runs reach it |
| IL (12.5M) | ftp.ilga.gov/legislation/104/HB/: introduced (5,846 HB), engrossed (792), enrolled (481) and each amendment (1,262 House, 410 Senate) as its own file | against current law; an amendment file is instructions or "replaces everything after the enacting clause" | **yes:** the LRB's synopsis of each amendment, already in the BillStatus XML we read | about 1,900 House bills have an amendment file | next: about 2,500 files a session at the 10-second crawl delay = 7 hours over runs; the synopses can lead at no cost |
| OH (11.8M) | SOLAR API, each version's HTML (already read 2 s apart for twins) | not checked | LSC writes an analysis of each version (PDF; already read for "What it does") | not measured | candidate: versions cheap; the LSC analyses describe versions, not changes |
| NC (11M) | ncleg.gov editions v0, v1 ... (HTML), Crawl-delay 2 | not checked | staff summaries per edition, a PCS summary "makes the following changes" (not checked) | proposed committee substitutes common | candidate |
| MI (10M) | documents server, introduced, substitutes (S-1), engrossed, enrolled | Word HTML, new/struck law | HFA/SFA analyses of substitutes ("summary as reported") | not measured | candidate |
| NJ (9.3M) | pub.njleg.gov, each reprint (_R1, _R2 ...) and committee substitute (_U1); robots.txt allows all | **yes:** each amendment's words between superscript numbers, what it took out in bold brackets | **yes:** the committee statement's "COMMITTEE AMENDMENTS:" (and floor statements) | 2024-25: 1,177 bills reprinted (1,595 reprints); 2026-27 so far 494 bills; 513 of 519 have the statement made with their reprint | **built** |
| WA (7.9M) | web services list every version (original, -S, -S2, .E, .PL), pages on lawfilesext (no robots.txt) | no: against current law (struck in (( )), underlined) | **yes:** House bill reports' "Compared to Original Bill:", Senate's "EFFECT OF CHANGES MADE BY ... COMMITTEE (First Substitute):" | 2025-26: 1,322 bills with more than their original (38% of House 1000s, 41% of Senate 5000s) | **built** |
| MN (5.8M) | Revisor engrossments (already read for version 0) | not checked | House Research summaries | not measured | later |

### What was built

States/version_common.py holds what the three share: New York's diff() and plain list (states/ny/version_diff.py, given
each state's `eff_of` and `about_of`), a version's compact copy (pack()), record() (a version with the same text as the
one before isn't an amendment and is left out; an amendment the legislature described gets its words as `memo`/`mf`,
and the whole history's list gets them too, as `memos` when several amendments have one), work_out() (records
recomputed only when a bill's versions or accounts change, or RULES), for_page(). Each state's own reader is its
version_diff.py, and its fetching its version_diffs.py, run by its fetch.py with a time budget. The page (tracker.html's
version-diff block) shows each amendment's account above its lines (`vdMemos()`), and the profile names the versions
(`vdNames()`). Pieces of 80 KB (`DIFF_GZ`).

Hand-checked (records printed and read against the texts): Texas 31 bills (21 with records), Washington 21, New Jersey
20. Accounts: TX 12 of 21 (a House committee substitute in each; floor amendments have none), WA 20 of 21, NJ 14 of 20
(substitutes have a statement that describes the bill, not the change). Fixed on the way: struck words joined to the
next word ("addressed to" + "by" read "by"); a number's phrase taking the paragraph label ("(2) six months"); "Section
3 of this act shall take effect" read as the act's date; the same line from two sections said twice; WA's "(First
Substitute)" wording; enrolled bills' certificates read as text.

Sizes (Cloudflare's 20,000 files: the last publish built 18,397): TX about 2,000 records at about 2.5 KB, WA about
1,100 at 2 KB, NJ about 1,600 over two pages at 1.5 KB: about 60 + 30 + 30 pieces at 80 KB, about 120 files. NY's and
CA's from section 6 (about 170) plus these: about 18,700 when all are full, under 19,500; January 2027's new sessions
add their pieces while 2025-26's stay a session longer.

After the coordinator's review of the screenshots (2026-12-03), for every state: the bill's own marks against current
law ("[words it deletes]") are muted when marked and left out of Clean; passages over about 90 words show about eight
lines and "Show more"; the amending clause ("RCW 49.12.390 and 2017 c 303 s 3 are each amended to read as follows:") is
left out of the passages; a section added to the bill that amends existing law says "Section 1 added (amends RCW
39.04.350)" (Texas the same: "amends section 51.014(a) of the Civil Practice and Remedies Code"); a paragraph label
renumbered beside a number ("one thousand dollars. (5)" -> "(6)") is no longer a line.

## 8. Illinois (2026-12-05)

Built as Texas's (states/il/version_diff.py, version_diffs.py; states/il/NOTES.md has the detail). Section 5 and 7 guessed
right that the Legislative Reference Bureau's synopsis of each amendment is the best top line: it stays, one per amendment
the step took in ("From the Legislative Reference Bureau's synopsis of House Committee Amendment No. 1."), its stock opening
("Replaces everything after the enacting clause. Reinserts the provisions of the introduced bill with the following
changes.") left out. The texts compared: introduced, engrossed (the first house's amendments), enrolled (the second
house's), and, before a bill passes, the last adopted amendment when it replaces the whole bill (its quoted text is the
new bill). Amendments of instructions aren't texts, so a bill amended only that way and not yet passed has no record. Only
the files a bill needs are read (which amendments were adopted comes from the status files), at robots.txt's 10 seconds,
at most 40 minutes a run, on GitHub: 2025-26 is about 980 bills and 2,170 files (307 MB), about 6 hours of requests, so
about a day of runs; 12 budget-sized bills (over 3 MB a file) aren't compared. 2023-24 isn't read (it leaves the fold in
January). Records are about 3 KB gzipped (Illinois's bills are long): about 35 diff pieces at 80 KB. data_check.py's
check_version_diffs() (every state built on version_common.py) LOOKs "version diffs: N bills with records, M of K amended
bills read" and FAILs records naming no bill, steps with no day or line, days going backwards and accounts with no label.

After the coordinator's review (2026-12-05): Illinois's versions are compared as the law would read with each (struck
current law left out, underlines not kept), so a word a version changes shows once, struck or added, and its passages
carry no [brackets]; for every state on version_common.py, an amending clause the amendment changed is left out of the
passage (`clause_changed()`), and a law section's name cut mid-sentence (no heading) is shortened to its number.

## 9. North Carolina (2026-12-10)

Built as Illinois's (states/nc/version_diff.py, version_diffs.py; states/nc/NOTES.md has the sources, counts and the
bills read). Section 7's guess that a staff summary "makes the following changes" doesn't hold: the summaries describe
each version (they read "would make various changes"), so the rules' own lines lead. A law section is named with its
heading where the bill prints one ("G.S. 14-52, punishment for burglary").

**Michigan (2026-12-10)**: the same (states/mi/NOTES.md). The fiscal agencies' analyses describe a version, not the change,
so they aren't used as the official account.

**Ohio (2026-12-10)**: the same (states/oh/NOTES.md), with one addition, in Michigan too: an added or removed section that
prints a whole section of current law counts only the words it changes toward "largely rewritten" (`marked()`).
