# Laws it changes: linking a New York bill to the law sections it amends (exploration and mock 2026-12-02; on the site 2026-12-03)

From the review of New York's LRS (notes/todo.md, item 15 (3)): LRS links a bill to the sections of the consolidated
laws it changes; the Senate's API serves those laws free. The owner asked for a mock first: in an opened New York bill,
"Laws it changes", each section the bill amends, adds or repeals named in words and linked to the Senate's page for it.
The mock (behind `?laws=b`) was approved on 2026-12-03 ("yes") and is now on for every New York bill with a section;
docs/features.md and states/ny/NOTES.md describe it as built. Sections 2-4 below are the mock's record.

## 1. Where the sections come from: the bill's law code

Every bill in the Senate's API has a `lawCode`, written by the Legislative Bill Drafting Commission, already in our
download (data/bills_<session>.json; the records' `lawCode`, which the public pages leave out except for chapter
amendments). A short, regular grammar:

    Amd §§510.10, 530.20 & 530.40, CP L; amd §642-a, Exec L
    Add Art 25 §§2560 - 2563, Pub Health L        (a new article, a range of new sections)
    Rpld §3216 sub§ (i) ¶12-b, amd §§3221 & 4303, Ins L   (repeals part of a section: a change, not a repeal)
    Ren §§1320 & 1321 to be §§1321 & 1322, amd ..., add §1320, Pub Health L
    Amd Work Comp L, generally                    (many sections)
    Amd §3, Chap 108 of 2016                      (a session law: no section page)
    Amd §4, Chap of 2025 (as proposed in S.6895-A & A.5367-A)   (a chapter amendment)

`states/ny/law_refs.py` reads it (`parse()`): the action (amend, add, repeal, repeal and add, renumber), the law (its
abbreviation mapped to the Senate's law id: "Ed L" -> EDN; 114 spellings for 101 laws), the section (the Senate's location id:
"7208-a" -> "7208-A"; the constitution's "Art 7 §3" -> "A7S3"; CPLR rules "R2219" -> "2219"), ranges, articles,
"generally", subdivisions (not sections) and "as proposed in". version_diff.py's parsing reads the bill's own text
("Section 7209 of the education law is amended ..."), which we keep only for amended bills (about one in six); the law
code covers every bill and says the same at the section level (the hand check below), so the law code is the source.

### How many bills (2025-26, the copy of 2026-10-28; Senate and Assembly bills, resolutions left out)

| | bills | share |
|---|---|---|
| bills | 21,527 | |
| with a law code | 20,071 | 93.2% |
| **naming at least one section we can link** | **19,248** | **89.4%** |
| every part of the law code readable and linkable | 18,600 | 86.4% |
| no law code (local retirement and parkland bills, commissions, budget appropriation bills) | 1,456 | 6.8% |
| only session laws ("Chap 108 of 2016": no Senate page) | 547 | 2.5% |
| only the New York City Administrative Code or Charter (the city's, not on the Senate's site) | 249 | 1.2% |
| a part the reader can't place ("Amd Various Laws, generally" on the budget bills; a few typos) | 39 | 0.2% |

References: 34,035 single sections, 1,254 ranges of new sections, 187 articles, 263 "generally"; acts: 24,473
amendments, 10,401 added sections, 566 repeals, 77 "repealed and added", 222 renumberings. A bill names a median of 1
section (most: 87). 8,958 distinct sections; 5,917 distinct sections changed (not added), 427 of them by 10 or more
bills (Tax Law § 606, credits against tax: 374 bills; Insurance Law §§ 3221, 4303 and 3216, the mandated-benefit
sections: about 255 each; CPL § 510.10, bail: 110). (Senate and Assembly copies of the same bill count twice here; the
site's records join them: 12,451 records of 2025-26 have at least one section.)

### Headings: the Senate's law trees

One request per law, `/api/3/laws/<law id>` (no text, every article and section with its heading; Education Law 850
KB, 2,120 entries). `states/ny/law_heads.py` keeps {law: {location: heading}} in data/ny/law_heads.json.gz. Fetched
here for the 50 laws most named (95% of references; 50 requests): 35,727 headings, 479 KB gzipped. All laws: about
100 requests.

Of the sections amended or repealed in those 50 laws (25,233), **25,102 have a heading (99.5%)**. The 131 without:
- sections the tree leaves out though the Senate has them: Education Law § 3602-ee (universal pre-kindergarten) is at
  `/api/3/laws/EDN/3602-EE/` and on nysenate.gov but in no tree (it has no parent; these are sections printed with a
  "*", two versions in force). The fill asks for each of these directly (about 100 requests, once).
- sections a renumbering or another law has moved, or a typo in the law code (a handful).

**A trap, and its rule: added sections.** 1,519 of the 9,754 sections that 2025-26's unsigned bills add (15.6%) have a
number an existing section already has in the Senate's copy: A5736 adds § 837-y of the Executive Law, on police
officers fired for misconduct, but § 837-y is now the Office of Gun Violence Prevention (another law took the number
first; the drafters renumber when it passes). So a section a bill adds gets no heading and no link unless the bill is
law (then the Senate's copy has the bill's own section: 188 of 199). It reads "§ 837-y  new section". (Its own heading is in
the bill's text, "§ 837-Y. PEACE OFFICERS AND POLICE OFFICERS TERMINATED FOR MISCONDUCT.": a later step could read it
from the text for the amended bills whose texts we keep, or ask for each new bill's text once: about 10,000 requests a
session, not worth it for a mock.)

### Hand check: 20 bills (random, seed 20261202), law code against the bill's own text

Each bill's current print from the API, its sections' openings read against the parsed law code:

| bill | law code | parsed | the text says | right? |
|---|---|---|---|---|
| S3095 | Add §§145.75 & 145.80, Pen L; amd §8-400, add §17-172, El L; amd §§2018-a & 2018-b, Ed L | 6 sections, 3 laws | the same 6 | yes |
| A11693 | Add §3039, Ed L | § 3039 new | adds § 3039 (humanoid robots in classrooms) | yes |
| S5486 | Amd §2313, add §2304-a, Ins L | § 2313 (rate service organization; defined), § 2304-a new | the same | yes |
| A178 | Add §4519-b, CPLR; amd §60.47, CP L; amd §841, Exec L | 3 sections, 3 laws | the same | yes |
| A2334 | Amd §404-i, V & T L | § 404-i (distinctive plates for gold star mothers) | the same | yes |
| S8783 | Amd §1, Chap of 2025 (as proposed in S.4043 & A.46) | nothing (a session law) | a chapter amendment | yes (nothing to link) |
| A4408 | Add Art 24 §460, Ec Dev L | § 460 new | adds article 24, § 460 | yes |
| A10609 | Amd R2219, CPLR | CPLR 2219 (time and form of order) | rule 2219 | yes |
| S4334 | Add §215-c, Eld L | § 215-c new | the same | yes |
| S202 | Amd §§230.34 & 230.34-a, Pen L | sex trafficking; sex trafficking of a child | the same | yes |
| A5736 | Add §837-y, Exec L | § 837-y new | the same; **the Senate's § 837-y is another section** (the trap above) | yes, with the rule |
| S8376 | Add §11-d, Vol Ffs Ben L | § 11-d new | the same | yes |
| A10783 | Add Art 18-C §§723 & 723-a, amd §722, County L; amd §1303, RPAP L | 4 sections | the same | yes |
| S812 | Amd §28-b, rpld §28-b sub 3 ¶(a) sub¶ 10-a, Bank L (as proposed ...) | § 28-b, changed | changes subparagraphs of § 28-b | yes (first read as a repeal of § 28-b and of sections "3" and "10-a": fixed) |
| S5838 | Amd §7, Rel Corp L | § 7 | the same | yes (no heading here: the law wasn't among the 50 fetched) |
| S2536A | Amd §220, Lab L | § 220 (hours, wages and supplements) | the same | yes |
| A2736A | Amd §66, Pub Serv L | § 66 | the same | yes |
| A1265 | Add Art 49-B §§4999 - 4999-o, Pub Health L | §§ 4999 to 4999-o, new | adds article 49-B | yes |
| S9773 | Amd §§519 & 750, Judy L; amd §215, Lab L | 3 sections | the same | yes |
| S1220 | Amd §§750 & 752, Cor L; amd §296, Exec L | 3 sections | the same | yes |

20 of 20 at the section level once the subdivision and added-section rules were in. The law code names sections, not
subdivisions: "Amd §220" when the bill adds paragraph (f) to subdivision 3. That's the right level for a link.

Requests from the owner's computer for all of this: 74 (the laws list, 50 trees, the Alcoholic Beverage Control Law's
full text once for the sizes below, two single sections, the 20 bills of the hand check).

## 2. The mock (behind ?laws=b)

A fold under "What changed since it was introduced": **"Laws it changes · Education Law § 7209"** (or "· Insurance
Law, 3 sections", "· Penal Law and Election Law", "· Tax Law and 3 other laws"). Opened: the sections grouped under
each law's name, one line each: the section number, linked to the Senate's page for it
(nysenate.gov/legislation/laws/EDN/7209: the section's current text, one click away), then its heading in words, with
a quiet "new section", "repealed", "replaced" or "renumbered" where the bill doesn't just amend it. A section the bill adds
has no link (it isn't law yet) unless the bill is law. Up to ten lines show whole; more: eight, then "Show all 23". One grey line at the end:
"Links open the Senate's copy of each law as it reads now." (and "As the bill it amends would leave them." for a
chapter amendment).

The current text in place was considered: sections average 6.8 KB of text (median 2 KB; the Alcoholic Beverage Control
Law's 191 sections), about 1.5 KB gzipped, so the 5,900 sections 2025-26's bills change would be about 9 MB gzipped in
pieces, stale within a week. The Senate's page is better and always current. (If the owner wants the text in the panel
later: a small Worker asking the Senate's API with the key server-side, one section at a time, cached a week.)

Code (all public-page only, current session): `states/ny/law_refs.py` (parse, compact, for_page), `states/ny/law_heads.py`
(the trees), build_data.py (`lawRefs` in each bill's shard as its 14th field, `lawNames` in the stats part),
state_hash.py (data/ny/law_heads.json.gz in the build's key), tracker.html (`lawsFold()`, `lawRow()`, `LAWS_MOCK`; the
`.lawsec` styles). To look at it: build New York's public pages (`SITE_URL=http://localhost:8765/ python3 build_data.py
--state ny --github DIR`, with data/ny/law_heads.json.gz from law_heads.py), serve DIR as /ny/ and open
/ny/?laws=b#A11406. Without the heading file the fold still shows, sections without headings.

What the screenshots showed: A11406 (prosthetics coverage) reads "Laws it changes · Insurance Law and 2 other laws",
five Insurance Law sections by name, § 364-j of the Social Services Law (managed care programs), § 4406-j of the Public
Health Law "new section". S10360 (suicide as a line-of-duty death): six laws, nine sections; the Volunteer Firefighters'
and Ambulance Workers' Benefit Laws show bare "§ 7" here because only 50 laws' headings were fetched from this
computer, and its New York City Administrative Code sections aren't listed (no Senate page). No sideways scroll at
375px; light and dark.

## 3. Data placement and size

The fold's line and rows are read only by an opened bill: the shards, not the list part (docs/tracker-map.md).
Per bill: [[act, law id, location, heading, range end, flags]] with empty trailing fields dropped; the laws' names
(101, 4 KB) once in the stats part, which an opened bill already waits for.

Measured on the public build of 2025-26 (12,451 records with a section; 114 shards, 4.34 MB gzipped without the field):

| what the shard carries | added, gzipped | on each opened bill |
|---|---|---|
| refs with headings (the mock) | 415 KB (+9.6%) | +3.6 KB a shard (most +5.6 KB) |
| refs without headings | 190 KB (+4.4%) | +1.7 KB |
| headings alone, as a separate table | 102 KB (5,473 headings) | |
| law codes as written (for comparison, all prints) | 169 KB | |

+9.6% on every opened bill is too much for a fold most people won't open. **Recommended for going live:** the shard
carries only what the fold's line needs (the number of sections and the first law: a few bytes), and the rows with
their headings go in law pieces, "l0", "l1" ... in data-parts by the number's hash, about 40 KB gzipped each (about 6
for 2025-26), fetched when the fold opens, exactly as the diff pieces are (`vdiffPiece()`). About +0.3% on shards, 6
more files. The mock keeps everything in the shard for simplicity.

## 4. Gone live (2026-12-03)

1. `states/ny/law_heads.py <session>` is step 2d of states/ny/fetch.py (3 minutes a run): each named law's tree, again
   after a week; the sections the trees leave out, one request each, again after a week (a section never found is
   kept as "" and asked again after a week). data/ny/law_heads.json.gz in the New York job's Actions cache (data/ny),
   written only when something changed, with gzip's time stamp zeroed, so the cache isn't saved for nothing.
2. The `?laws=b` gate is gone. The shard carries only the fold's line (`b.lawSecs`, the 14th field: [sections, [law
   ids], location, flags], the last two for one section); the rows with their headings are in law pieces "law0" ...
   (`law_pieces()`, LAW_GZ 40 KB), fetched when the fold opens (`lawsPiece()`, `lawsFill()`). Measured on the public
   build of 2025-26: **106 shards, +117 KB gzipped (+2.7%), +1.1 KB a shard (most +1.3 KB)**, against +9.6% for the
   mock's rows in the shard; 9 law pieces of 38-42 KB (about 360 KB). The page's file count grows by 9.
   (The record's own `laws` field, the law names the list's law filter reads, is a different thing: the first build
   named the shard's field `b.laws` and overwrote it; caught by the click test.)
3. test/data_check.py (law_refs.py's `checks()`, the newest session): LOOK, how many law codes read whole (FAIL under
   80%) and how many amended or repealed sections have a heading (FAIL under 95% once 50 laws are downloaded); LOOK, how
   many added sections reuse a number; FAIL, an added section of a bill not yet law shown with a heading
   (docs/data-traps.md). 2025-26 here: 99.8% of law codes read whole; 99.5% with a heading (50 laws); 880 added sections
   reuse a number.
4. Past sessions: not planned (their pages have no shards; the "more" file could carry the rows).

## 5. The reverse, for later: "bills that would change this law"

The same parse gives, for each law section, the current bills that change it: 5,917 sections changed by 2025-26's
bills (427 by ten or more; counts are per print). An index {"EDN/7209": [record indexes]} is about 77 KB gzipped for
a session (215 KB raw), small enough for one lazily-fetched part. Ways to use it, simplest first:

- **In the fold itself:** "Also changed by 12 other bills ›" on a section's line, opening the list filtered to them
  (the list's own filter, like a topic). Bills competing for the same section are often the real alternatives (the 255
  Insurance Law § 3221 bills are the mandated-coverage bills), so this is the most useful and cheapest piece.
- **Find a bill by law:** typing "Education Law 3602-ee" or "Tax Law § 606" in Find a bill lists the bills changing it.
- **A law section's own page** (/ny/law/EDN/3602-ee): 5,900 pages is too many files for the site's 20,000 (17,269
  used); one page per law (100 pages) listing its sections and their bills would fit.
- **Watch a law section:** be told when a new bill names it (the watchlist's "new bills" rules).

Other states: the same idea needs each state's own list of the sections a bill affects, where its records have one;
not surveyed here.
