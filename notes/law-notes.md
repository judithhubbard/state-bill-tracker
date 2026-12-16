# What happened to a law after it passed

Started 2026-12-15, when the owner asked "Do all these laws still stand?" about Ohio's abortion laws. Some laws on the site
were later struck down, blocked or repealed. The site still says "Became law" (they did pass), and a red line under the
title says what happened since: "Struck down by an Ohio court, Oct 2024". The opened bill shows the same line first, with
its source ("· AP ↗").

## The files

`states/<st>/law_notes.json`, by hand, keyed "<session>:<number>" (the number as the record has it, no spaces; a
special session's as the record numbers it, Indiana's SBXA1):

    "2019:SB23": {"status": "struck down", "since": "2024-10-24",
                  "words": "Struck down by an Ohio court, Oct 2024",
                  "source": "https://...", "source_name": "AP",
                  "checked": "2026-12-15", "note": "why we believe it, for people"}

- `words`: under about 12 words, plain, month and year ("Jun 2026"). Say what part when only part was struck ("Its
  complication-plan rule struck down by a court"); say "blocked" while a case goes on, "struck down" when a court has
  ruled on the merits, "(state appealing)" while an appeal is pending.
- `source`: a court's own page or order where one can be linked, else a neutral news report (AP, public radio, state
  news sites). Not advocacy groups' trackers. A site that blocks automated readers stays out (KELO's own pages: its
  article is linked through its republished copy).
- `status`: struck down, blocked, partly blocked, partly struck down, repealed, superseded, and for a law in force all the
  same (its line grey, not a veto's red: tracker.html's IN_FORCE_NOTE, issues_site.py's): challenged (a suit pending, no
  ruling against it), upheld, in effect again, "struck down, stayed" (enforced during an appeal). Firearms from
  2026-12-15 (53 notes; the owner: upheld and challenged notes are useful).
- `recheck` (2026-12-15, the owner): "weekly" when a ruling is expected soon (argued and awaiting decision), a hearing or
  argument is within about six weeks, a short-term order (a TRO) is in place, or the law takes effect within a month
  (most suits are filed just before: July 1 for many states' new laws); "monthly" while a case is open with no near
  date (the default); "quarterly" when settled (struck down with no appeal, a permanent or consent order, repealed).
- `waiting_for`: what the next check looks for ("Montana Supreme Court ruling on the state's appeal"); `next_date`, a
  known hearing or argument day, makes the note due that day.

`python3 states/law_notes_due.py` lists the notes due today, soonest first (`--all` for every note).

build_data.py's `law_notes()` reads them (`note_key()` matches "S.B.174" and "SB 174A" to "SB174") into each session's
data as `afterLaw` and each issue file as `afterLaw`; tracker.html's `laterNote()` and issues_site.py's `later_note()` draw
them; lists_pages/rows.css's `.afterlaw` styles them. test/data_check.py's `check_law_notes()` FAILs on an entry that
names no law (a typo would otherwise show nowhere).

The first 56 (abortion laws in 21 states) came from a search of every abortion law on the issue pages, each checked
against a second source by a separate pass; 2 of 58 were dropped as not shown by the sources.

## The monthly check

Once a month, a research pass (and in between, whatever `states/law_notes_due.py` lists as due):

1. Rechecks every entry: an appeal decided, an injunction lifted, a law repealed or replaced. Pending appeals first
   (Montana HB 544 and 862, Indiana SB 1 of 2022, Tennessee SB 1971, Missouri HB 126, Florida SB 404, Wyoming HB 42/64 and
   HB 126, Kansas).
2. Searches for new lawsuits against laws on the issue pages, one issue at a time, in the order the owner agreed
   (2026-12-16): abortion (done), transgender people (being approved), children online and social media, firearms,
   climate and clean energy with state investing and boycott rules (ESG), voting and elections with redistricting,
   immigration, religion in public schools and book bans; then DEI, protest laws, bail, death penalty, oil and gas,
   plastics and packaging, carbon capture, fluoride, school vouchers.
3. Writes the proposed changes, each with its source, to a list. Nothing goes on the site until Claude has checked each
   one against its source and the owner has said yes, one state at a time if there are many.

A suit filed with nothing decided gets "Challenged in court, Mar 2027" (Virginia's HJ 1 already has its own line), so
readers see it early and the next month's check follows it.
