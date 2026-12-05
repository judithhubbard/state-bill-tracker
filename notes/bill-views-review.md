# How a bill is shown across the site: a review (2026-12-05)

The owner: "a bill can now be viewed from multiple different sites, and the views/options may have diverged." And: "I
can find bills that match a topic by choosing a topic, but I can't see the topics matched to a bill from the bill page."

Read-only audit. Checked against main at b70493b2 and the live site (statebilltracker.org, Dec 5 afternoon) with headless
Chrome: NY S822 (a law, starred, one logged action), NY A7620 (on the governor's desk, starred, no side), the shared list
/list/muaby8j34g, /issues/earthquakes/ (Congress S 320, and an older Alaska bill), and /us/bill/HR1. The two branches
waiting to merge were read from their worktrees' files. Neither has commits yet. af7a9 is based on an older main, so a
plain diff also shows main's later changes:
- **af7a9** (worktree-agent-af7a9be7f7ef04c8c): list icon beside every star, no Support/Oppose on rows, Edit → Remove,
  "N with news", Group by, one "new" per bill.
- **a2b51** (worktree-agent-a2b51bff14fee9cea): how different the two houses' versions are, and "What the Senate
  changed".

Screenshots are in the session scratchpad (`shots/{bills_tab,bill_page,watch_tab,yourbills,shared_list,issue_page}.png`).
The probe script is `views.js` beside them.

## The short answer

The content below the action area is already one renderer. `fillDetail()` draws What it does, What it costs, Laws it
changes, History (votes, videos), Who sponsors it, other sessions, Similar bills and Every action, the same way in every
view. The differences are all at the top and bottom of the bill: the road and "Next:", the side, whom to write to, your
actions, and the links. That part has **two renderers**:
- `fillDetail()` + `nextSteps(b)` for the state's Bills list and the bill's own page.
- `watchCard(x, bodyOnly)` + `nextSteps(b, true)` for the Watchlist tab and every frame (Your bills, /list/, issue
  pages).

The second one has three ownership modes (`SHARED`, `EMBED.mine`, `EMBED.own`), and each mode grew its own exceptions.
Most of the drift visitors can see comes from that split:
- The odds line is missing in every frame.
- There's no side picker for bills you haven't starred.
- "+ Log an action" is on cards only.
- The legislature's link sits at the top only in frames.
- The new "What the Senate changed" (branch a2b51) would show only on the Bills tab.

Recommendation: fix the drifts now (about a day, low risk). Then merge the two action areas into one `actionArea(b,
ctx)` with declared modes, guarded by a parity test (2–3 days, moderate risk). Add an "Issues:" line inside What it does,
fed by a few bytes per bill in its shard.

## 1. Every way a bill is shown

| # | View | Where | How it's built |
|---|---|---|---|
| A | **Bills tab row + opened panel** (also legislator pages, the governor's page, "Showing one bill" from a plain `#S822`) | tracker.html | Row: `billRow()` (nums, `starSpace()`/`watchButton()`, title + `newsTags()`, sponsors, one tag, `track()` + `statusText()`). Panel: `fillDetail(el)` with `inCard` false: `ownpage` link, `issueBox()`, `linkSideLine()`, `nextSteps(b)` (road, Next, odds, `sideLine()`, `taList()`, `billActs()`), then the shared content, then `.billfoot` (`copyLinks()` + `repsLine()`) and `officialMore()`. `pinBill()` pins number · title · status while scrolling. |
| B | **The bill's own page** `/<st>/bill/<num>` and share links `#NUM&share`, `&side=`, `&issue=` | bill_worker.js (preview, SSR shell, `html.solo`) → tracker.html `openFromHash()`, `soloOn()`, `soloAddress()` | Same as A with header, tabs and filters hidden, "See all New York bills ›" under it. The own-page link is hidden by CSS. `&side=` adds "The person who shared this opposes it." and a suggested side (stage < 5 only). `&issue=` (from the front page's issue panel and issue-page links) reads `issues/<id>/parts.json` → `issueBox()` "On school vouchers: Sec. 70411 …". |
| C | **Watchlist tab** row + card | tracker.html `renderWatchView()` → watchrows.js `WatchRows.draw()`; card `toggleRow()` → `watchCard(x, true)` | Row: watchrows.js `rowHtml()` (nums, New, news line, odds when new: `oddsOf`, "✓ You wrote …", pips/label/last action/deadline, side tag, star). Card: `nextSteps(b, true)` (**bare**: road + Next only), then `.wcan`: `wside` ("Your side:" `sideButtons()` + "Lists" `listButton()`, only if starred and stage < 5), `ta-wrote`, `taList()`, group note editor, `logBlock()` (Your actions, "+ Log an action", `copyLinks(b, true)`, `repsLine()`), then `details.morebill.inplace` → `fillDetail()` with `inCard` true. |
| D | **Your bills: Starred, and followed issues' lists** | yourbills.html → onelist.js `OneList.draw()` → watchrows.js rows; card via embed.js `Opener` frame `#embed=<session>`, `{sbtShow, mine: true[, issue]}` → tracker `embedShow()` → `embedCard()` → `watchCard(x, true)` | Same as C, inside a frame, plus `.offl` "The bill on the Legislature's site ↗" at the top (`embedCard()`, added 2026-12-04) and embed.js's footer "Open on this site's New York page". Rows have no odds (`oddsOf` is the state page's only). |
| E | **Your bills: own lists and followed lists; /list/<slug>** | yourbills.html `drawList()`/`drawFollow()`, list.html → onelist.js; frame without `mine` → `SHARED` = the list's sides | Same frame card, but in **SHARED** mode: no "Your side" (the list's side drives the drafts), no Your actions, no "+ Log an action", no "Your legislators" line; `copyLinks()` alone in the footer (since 2026-12-05). "I did this" is still offered and does log. |
| F | **Issue pages** `/issues/<id>/`: rows, opened in place | issues_site.py `bill_items()`, `num_button()`; issueopen.js → `Opener.row(…, {mine: true, issue: {id, name, at}})` | Row: number, party tag, mini pips, label, date, title or the "would …" line, "One part of a larger bill", the line that matched. Card: as D (`mine`), with the issue's part of a long "What it does" first (`ISSUE_AT` → `digestHtml()` "On Earthquakes"). The map panel's bills scroll to the row and open it. |
| G | **Issue pages: older bills (2015–2022)** | issueopen.js `litePanel()` from `light.json` | A short panel: summary, official title, Sponsor (party, others), Committees, Steps with days, Law: Chapter, "From the older records…", "The bill on the legislature's site ↗". No road, no actions, no star. |
| H | **Front page**: issue map panel rows, "Your bills" panel, search results | home.html `showPanel()`, `drawMine()`, `searchView()`/`run()` | Rows only (number, title, why, party, mini pips, label, star `starBtn()`). **They link out** to the state page (`#S822`, `#HR1&issue=…`), so the bill opens as A, not in place. |
| I | **List editor** `/lists/edit/` | edit.html `drawBills()` | Rows with the list's Support/Oppose, ↑/↓, remove; number links out. An editing tool, not a bill view. |
| J | **Congress** `/us/…` | the same tracker.html with states/us/profile.js | As A–F, plus: "The President's page", vehicle bills, `STATE.summaryLink` ("Every version's summary, on congress.gov ↗"), and on big bills "Its main parts" with each issue **linked to its issue page** (`whatItDoesHtml()`'s `mainparts`). That is the only place a bill already lists its issues. |
| K | **Link previews** (`/<st>/bill/<num>`, `/list/<slug>`) | bill_worker.js `trackerPage()`/`billPage()`, `?issue=` preview of the section | Title "S822: Relates to … · New York", description "On the governor's desk · last action Dec 4, 2026. See where it is, who decides next, and what to ask them." `?side=` is left out of the cache key. |

Not separate views: the front page's "Back in 2025–26 as A 1234" links and the Your actions list (`actionList()`,
`toggleRow()`) open C's card.

## 2. The matrix

✓ present · — absent · ≠ present but different · (af7a) / (a2b5) the pending branch changes it. A = Bills tab panel,
B = bill page / share link, C = Watchlist tab card, D = Your bills Starred / followed issue, E = own/followed list on Your
bills and /list/, F = issue page (current), G = issue page older bill, H = front page rows.

| Element | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| Number + twin on the row | ✓ stacked | ✓ | ✓ | ✓ | ✓ (+state tag) | ✓ | ✓ | ≠ one number |
| Status label + pips | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ mini | ✓ mini | ✓ mini |
| Grey line under the status | ≠ stage words · chapter · date (a2b5: "Senate's substantial changes Dec 3") | ≠ same | ≠ latest action · date · deadline | ≠ same as C | ≠ same as C | ≠ date only | ≠ date | — |
| Party badge on the row | — (in Who sponsors it) | — | — | — | — | ✓ | ✓ | ✓ |
| Sponsors on the row | ✓ | ✓ | — | — | — | — | — | — |
| Road picture | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — (steps as text) | — |
| "Next:" / outcome head | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | — |
| **Odds of the next step** | ✓ | ✓ | ≠ on the row, only when New | **—** | **—** | **—** | — | — |
| **What the Senate changed (a2b5)** | ✓ | ✓ | **—** (bare) | **—** | **—** | **—** | — | — |
| **Your side** | ✓ "Your side [Support│Oppose]" always; laws too (for thanks) | ✓ + the sharer's side suggested | ≠ "Your side:" buttons, starred and not a law only | ≠ as C | — the list's side, fixed | ≠ only if starred | — | — |
| Side on the row | ✓ buttons under the star (af7a: one coloured word) | — | ✓ tag (af7a: word + bar) | ✓ | ✓ when the list uses sides | — | — | — |
| Star | ✓ | ✓ | ✓ (af7a: none, Edit → Remove) | ✓ (af7a: none) | ✓ | — on rows (af7a ✓) | — | ✓ wording differs |
| List icon | — on rows; "Lists" in C/D's card (af7a: every row, gone from card) | — | ≠ in card | ≠ in card | — | — (af7a ✓) | — | — (af7a: issue panel ✓, home rows —) |
| Remove | — | — | — (af7a: Edit → Remove · Undo; card "Remove from your watchlist") | — (af7a: "Remove from Starred" / "from this list") | ≠ legacy `lremove` in old `whead` cards only | — | — | — |
| Whom to write to (rows, "Draft ›") | ✓ | ✓ | ✓ | ✓ | ✓ (with the list's side) | ✓ (support assumed unless starred) | — | — |
| "I did this" | ✓ | ✓ | ✓ | ✓ | **≠ logs, but the card never shows the log** | ✓ | — | — |
| Your actions (n) | ✓ | ✓ | ✓ | ✓ | **—** | ✓ | — | — |
| **+ Log an action** | **—** | **—** | ✓ | ✓ | — | ✓ | — | — |
| Copy link to share (+ "with 'I oppose'") | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | — |
| Your legislators: county | ✓ | ✓ | ✓ | ✓ | — | ✓ | — | — |
| **The legislature's page** | **≠ buried: History → Every action → "S822 ↗"** | ≠ same | ≠ same | ✓ top "The bill on the Legislature's site ↗" | ✓ top | ✓ top | ✓ bottom, lower-case "legislature's" | — |
| This site's page | ✓ "Open on its own page ↗" | hidden | — | ≠ footer "Open on this site's New York page" | ≠ same | ≠ same | — (no page) | ≠ the row is the link |
| What it does | ✓ | ✓ | ✓ | ✓ | ✓ | ≠ the issue's part first, "On Earthquakes" | ≠ summary only | — |
| Section on an issue ("On vouchers: Sec. …") | ✓ via `&issue=` | ✓ | — | — | — | — (uses the part-first order instead) | — | ≠ "One part of a larger bill" tag |
| What it costs, Laws it changes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | — |
| History (votes, video, reports) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ≠ Steps line | — |
| Who sponsors it (+ the 14 topic tags inside it) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ≠ Sponsor line | — |
| **Issues the bill is on** | **—** (big Congress bills: "Its main parts" links) | **—** | **—** | **—** | **—** | ≠ only this issue | ≠ only this issue | ≠ issue panel: this issue |
| Fiscal note, hearings, testimony row | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — | — |
| Chapter / law number | ✓ head | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ "Law: Chapter 14" | — |
| "One part of a larger bill" | ✓ `partHead()` | ✓ | ✓ | ✓ | ✓ | ✓ row tag + card | — | ✓ row tag |
| Pinned "number · title · status" bar | ✓ | ✓ | — | — | — | — | — | — |
| Group's note on the bill | — | — | ✓ editor if you publish as a group | — | ✓ on the row | — | — | — |

What the probes saw (live, Dec 5):
- S822 on the Bills tab: "Your side Support Oppose", "Thank the governor", Your actions, no "+ Log an action", "Open on
  its own page ↗", no legislature link outside History.
- The same bill on the Watchlist tab and Your bills: no side, "+ Log an action". The Your bills frame adds "The bill on
  the Legislature's site ↗"; the Watchlist tab doesn't.
- A9349B on /list/muaby8j34g: Draft, I did this, Find yours, Copy link to share; nothing else in the footer.
- S 320 on /issues/earthquakes/: "Next: a vote of the full House" with no odds, no side, drafts assume support, "+ Log
  an action".
- A7620's row says "91% of bills about one place… become law." on the Watchlist tab but not on Your bills.

## 3. The divergences that matter, why, and what to do

Ranked by how much a visitor notices. "Drift" means nobody chose it. "Deliberate" means a decision in docs/features.md
or the code's comments.

1. **No side picker on cards for bills you haven't starred** (issue pages F, followed issues D, and laws in C/D). Drift.
   - `watchCard()` shows `sideButtons()` only when `showStance(b, e)`, i.e. starred and stage < 5. `nextSteps(b, true)`
     leaves out the panel's `sideLine()`. So on an issue page someone who opposes a bill gets "Ask the Speaker to bring
     it to a vote" drafts with no way to say otherwise.
   - af7a makes it worse: a star "never picks a side" and the rows lose their buttons, so the card is the only place to
     choose. But the card shows the side only for starred bills.
   - **Fix:** in cards use `sideLine(b, panelStance(b), …)`, the panel's widget. It already stores sides for unstarred
     bills in `abt:<st>:stance`. Laws keep it where there are thanks rows, as on the panel. Make this **one widget**: the
     card's `data-stance` buttons and the panel's `data-panelstance` segment do the same thing with different words
     ("Your side:" vs "Your side").
2. **The step's odds vanish in frames** (D, E, F). Drift.
   - `nextSteps(b, true)`'s comment says "the row above gives the odds". That's true only on the state's Watchlist tab,
     and there only for a row marked New (watchrows.js `oddsOf` is passed by tracker.html only).
   - **Fix:** bare mode keeps the odds line. Drop it from the C row's news line, or keep both; the owner can choose.
3. **"What the Senate changed" (a2b5) is left out of every card.** It will drift on merge. `differNote()` is called only
   in the non-bare returns of `nextSteps()`, so the Watchlist tab, Your bills, lists and issue pages won't show it. The
   row's new wording ("Senate's substantial changes") also reaches only A's `statusParts()`, not watchrows.js rows,
   which read the build's status rows. **Fix before merging a2b5:** add `differNote(b)` to the two bare returns, and put
   the level in the status rows (billlabels/`BillFacts.words()`), so C–F say it too.
4. **The legislature's own page is hard to find on the main views.** Drift: the 2026-12-04 fix went into `embedCard()`
   only.
   - In A/B/C the only link is inside History → Every action → the version heading "S822 ↗".
   - Frames have it at the top. G has it at the bottom with a lower-case "legislature's".
   - **Fix:** one `officialLine(b)` at the same spot in every view: the footer row beside Copy link, or the top right
     where "Open on its own page ↗" sits in A. Same words everywhere: "The bill on the Legislature's site ↗" (Congress:
     "Congress's site").
5. **Logging differs.**
   - "+ Log an action" is on cards (C, D, F) but not on the panel (A, B). The panel offers only "I did this" per row,
     so a call to someone not listed can't be logged there.
   - On someone else's list (E), "I did this" logs but the card hides Your actions. Your bills' Starred row does show
     "✓ You wrote …".
   - Drift on A. On E, hiding the log was deliberate (`SHARED ? 0 : logOf(b)`), but that dates from when shared cards
     had no "I did this".
   - **Fix:** one footer everywhere: "+ Log an action · Copy link to share · Your legislators". On E, show the
     visitor's own Your actions too: it's their log, not the list maker's.
6. **Star wording.**
   - tracker.html and onelist.js say "Add to / Remove from your watchlist".
   - home.html `starBtn()` and issues_site.py's panel say "Star: follow it in Your bills" / "Remove from your bills".
   - af7a changes tracker, onelist and issues_site to "On your watchlist" / "Add to your watchlist" but **not
     home.html**: front-page rows and search results will be the odd ones out.
   - **Fix:** one helper, `BillFacts.starLabel(on, name)` in billfacts.js, which every page already loads.
7. **Where the bill opens.** The front page's rows and search results (H) send people to the state's page. Every other
   list opens bills in place (the owner's rule, "Bills open in place"). Possibly deliberate: the front page is a map with
   a small panel, and the Your bills panel has "Open as a page ›". **Ask the owner.** If wanted, issueopen.js's
   `Opener` already does this on the issue pages' panel beside the map.
8. **Two "this site's page" links with different words and spots.** A has "Open on its own page ↗" (top right; the bill
   page). Frames have "Open on this site's New York page" (bottom; the state's page at `#NUM`, not the bill page). **Fix:**
   frames link to `billLink(b)` with A's words.
9. **The issue a bill was opened from is handled twice.**
   - `ISSUE_CTX` (`&issue=` links): "On vouchers: Sec. …" box at the top, panel only.
   - `ISSUE_AT` (issue-page frames): the part on the issue goes first inside What it does, "On Earthquakes".
   - Both are deliberate and both useful, but a bill opened from the front page's issue panel and the same bill opened
     on the issue page look different.
   - **Fix:** one `issueCtx` passed in the context. Show the box when there's a section sentence, reorder the parts
     when there's an anchor.
10. **Small ones.**
    - `soloAddress()` rewrites the address without `?side=`, so reloading a shared "I oppose" link loses the side
      (`billLink(b)` without the side).
    - The topics (the 14 shared topics) are tags hidden inside "Who sponsors it" (`panelTags()`) and aren't links.
    - The row's grey line says different things per view (A: stage words · chapter · date; C–E: latest action · date
      · deadline; F: date only). af7a's row work is the moment to pick one; watchrows.js's version is the richer one.

**Deliberate, keep as is:**
- Someone else's list (E) shows the maker's side on the row, uses it for drafts until the visitor picks their own (with
  fix 1, the visitor can pick their own), and has no Remove.
- B hides tabs and filters and says "See all New York bills".
- The pinned bar only where a long list scrolls (A/B).
- G's short panel for older bills, which have no page here.
- The group-note editor only for a list published as a group.
- The state's Watchlist tab shares one state, Your bills all states (one-watchlist rule).
- Frames open unhandled links in the whole window.

## 4. Keeping them in sync: one card, declared modes

The content half is already shared (`fillDetail()`), so this is about the action half and the wrappers.

**Proposal.** Replace the two paths with one function that draws everything inside an opened bill:

```js
// ctx: where it's drawn and whose it is. Every difference between views lives here, nowhere else.
billBody(b, {
  host: "panel" | "solo" | "card" | "frame",   // panel/solo: own-page link, pinned bar; frame: posts its height
  owner: "me" | "list",                         // list: the maker's side seeds drafts; the visitor's own side and log still show
  list: { slug, stance, notes, own } | null,    // own: Remove from this list
  issue: { id, name, at, section } | null,      // ISSUE_CTX and ISSUE_AT as one
  linkSide: "support" | "oppose" | null,        // ?side= from a shared link
})
```

- Its order is fixed:
  1. `officialLine` and the own-page link.
  2. Road, Next, odds, `differNote`.
  3. `sideLine`.
  4. `taList` rows.
  5. Your actions.
  6. The footer row: Log · Copy link · Your legislators · (Remove).
  7. `fillDetail()`'s content.
- Each part reads `ctx`, never globals like `SHARED`, `EMBED.mine`, `ONE_CARD()`. `watchCard(x, true)` becomes
  `billBody(b, ctxFromEmbed())`. The non-bodyOnly `watchCard` (heading `whead`, folded "More about this bill") is used
  only by old `#w=` snapshot links and list frames with `EMBED.list`. Check its callers; it can probably go, and with it
  the legacy `lremove` and the second set of side buttons.
- A table at the top of the function lists what each mode leaves out, e.g.
  `HIDE = { list: ["remove-star"], solo: ["ownpage"] }`. A deliberate difference is then one line someone can read.
- **Parity test:** `test/card_parity.js` (puppeteer, like site_check.js). Build one state locally, open the same three
  bills (live in committee, on the governor's desk, a law) in A, B, C, a /your-bills/ frame, a /list/ frame and an
  issue frame. Run the probes from the scratchpad's `views.js`: road, odds, side, rows, actions, log, footer, legislature
  link, folds. Fail when a difference isn't in `HIDE`. Run it in check.sh.
- **Rows:** watchrows.js already draws C–E. issues_site.py's rows and home.html's rows are separate HTML. af7a brings
  them closer (same star + list buttons). A shared `rowParts` (pips/label/date, star, list icon) in rows.css + billfacts.js
  is enough. The rows can stay different in what they lead with (the issue's "why" line), which is deliberate.

**Effort and risk.**

| Step | What | Effort | Risk |
|---|---|---|---|
| 1. Drift fixes | 1 (one side widget in cards), 2 (odds in bare), 3 (differNote in bare, before a2b5 merges), 4 (`officialLine`), 5 (one footer; E shows own log), 6 (`starLabel` incl. home.html), 8, the `?side=` address | ~1 day | Low. Each is local, but check.sh and site_check must pass, and the frames' height messages must still settle (`embedSend` `done`). |
| 2. One `billBody(b, ctx)` | Fold `watchCard` bodyOnly + `nextSteps` bare/non-bare + `embedCard` into it; delete the folded `whead` path if unused; `test/same.sh` to show A unchanged | 2–3 days | Moderate. tracker.html is one shared namespace, and the watchlist, frames, multi-drafts (`embedMulti`) and `taRedraw()`/`refreshCopyLinks()` redraw parts of the card by selector. Do it after af7a and a2b5 merge, not alongside. |
| 3. Parity test | `test/card_parity.js` in check.sh | ~0.5 day | Low. It needs a local build with frames (`SITE_URL=http://localhost:8765/`). |
| 4. Front page in place (optional) | home.html rows open with issueopen.js's `Opener` | ~1 day | Low–moderate (the front page's own loading budget). Owner's call. |

## 5. The issues and topics on a bill

**What exists.**
- **Topics** (the 14 shared ones): `b.topics` is in the list part (`DATA`). The panel shows them as plain tags inside
  the "Who sponsors it" fold (`panelTags()`). They aren't links, though the Bills tab can filter by them (`#v&topics=env`).
- **Issues** (79 national issues, issues.py):
  - Matched per record at build time by `write_issues()` (memoized per bill in `cached_json("issues_<session>")`), into
    `data/<st>/data/issues_<session>.json`: `[issue ids, filters, number, title, stage, …, other numbers (10), party,
    label, part-issues (13)]`.
  - NY 2025–26: 266 KB, 3,231 of its bills on at least one issue (3,000 on one, 231 on two or more).
  - The state page fetches it only for the Issue filter (`loadIssues()`), and the issue names come from
    `issues/summary.json` (306 KB).
  - search/<st>.json also carries each bill's issues (`r.iss`).
  - Local one-place bills and shells are left out of matching, as in the statistics, so they'd show no issues: correct.
  - Big bills (Congress's, some omnibus bills) already list their issues: `bill_parts()` → the text piece's 7th entry →
    "Its main parts: Prescription drug costs · Abortion · …", each linked to `/issues/<id>/`. That's the precedent.
- A card opened **from** an issue knows that one issue (`ISSUE_AT`, `ISSUE_CTX`), but not the others.

**Data: put the ids in the bill, the names in the stats part.**
- **Per bill:** add the bill's issue ids to its shard record, e.g. `iss: ["ai", "privacy"]`, with part-issues marked
  `"~vouchers"` so the line can say "(one section)". About 10–20 bytes a bill on an issue, nothing otherwise.
  - Today `write_issues()` runs after the shards are written (build_data.py ~line 4133, shards hashed ~4103). The
    matching is memoized, so run `match()` for each record before the shards and keep `write_issues()` as is.
  - Changing issues.py's rules then changes the shards of the bills whose matches change. That's correct, and those
    pages need rebuilding anyway.
  - Cheaper alternative with no build-order change: a per-session `iss` piece `{number: [ids]}` (NY about 15 KB
    gzipped), fetched with the stats part. But a frame opening one bill shouldn't fetch a whole state's map, so the
    shard is better.
- **Names:** a small `issueNames` map `{id: [name, short]}` (79 issues, about 3 KB) in the stats part, which every opened
  bill already waits for (`need("stats")`), or in /assets with the script. Don't fetch summary.json (306 KB) for it.
- data_check: a LOOK line when a record's `iss` and the issues file disagree.

**Where to show it.** One line at the foot of the "What it does" box (`whatBox()`), so it's in every view at once (A–F
all draw `whatBox()` via `fillDetail()`), above the folds and below the action area. That respects layout B, the action
rows first:

> **Issues:** Artificial intelligence · Data privacy  
> **Topics:** Labor · Technology

- Each issue name links to its page at the state's part: `/issues/ai/#ny`. In a frame the link opens in the whole
  window, as frames already do.
- Each topic links to this state's Bills list filtered by it (`#v&topics=labor`). Moving the topic tags out of "Who
  sponsors it" puts them where people look for "what is this about".
- Opened from an issue, that issue comes first and isn't a link ("Earthquakes (this page) · Insurance"). The section
  sentence stays in `issueBox()` / the part-first order.
- A big bill with "Its main parts" already shows its issues there: the line then lists only issues not in its main parts
  ("Also on: …"), or nothing.
- A bill on no issue shows only Topics. A bill with neither shows nothing; no empty heading.
- G (older bills): `light.json` could carry the same ids. Low value: the visitor is already on an issue page.
- The bill's own page and link preview (B, K): the SSR shell (`trackerPage()`) could show the same line from the shard.
  Optional.
- Wording: "Issues" and "Topics" are the words the site already uses (the Issue menu, "Topic" chips). Plain, no tip
  needed; if one is wanted, `TERM("Issues", "Subjects followed in every state; each has its own page")` on the label.

Effort: build + shard field + names map ~0.5 day, the line + links ~0.5 day, data_check + wording_check ~0.5 day. Low
risk (additive; shards change hash once).

## Before merging the two branches

- **a2b51:** add `differNote(b)` to `nextSteps()`'s two `bare` returns (lines ~5914 and ~5923 in its tracker.html), and
  carry the level into the status rows so watchrows.js rows say it too (divergence 3).
- **af7a9:**
  - With side buttons gone from rows and stars no longer picking a side, the card must offer "Your side" for every bill
    (divergence 1). Otherwise starred bills on Your bills have no way to pick a side except the state's Bills tab.
  - home.html's `starBtn()` keeps the old "Star: follow it in Your bills" wording (divergence 6).
  - Check the Remove wording matches across the three card cases ("Remove from your watchlist" / "Remove from Starred"
    / "Remove from this list"); "Starred" and "watchlist" name the same thing.
