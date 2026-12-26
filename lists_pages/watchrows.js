// The watchlist's rows and groups, in one copy: each state's Watchlist tab (build_data.py puts this file in the page beside
// watchrules.js) and /your-bills/ (onelist.js; build_site.sh puts it inside the page) draw starred bills with it, so a bill
// shows in the same group, with the same deadline, in the same order, in both. The groups: Coming up, Before the session
// ends, the state's year-end group (S.passedBothGroup), Later, Out of time this session, Decided or ended; within a
// group, the soonest deadline first, then the bill furthest along, then the most recent action. Every class name starts
// with "wr-" (lists_pages/rows.css), since the state's page has its own .num, .where and .todo.
// WatchRows.place(b, ctx): a bill's group and deadline (b: stage, due, agenda and what the state's originDeadline() reads;
//   ctx: {S (the state's profile), WR (watchrules.js's rules), current, upcoming, act (WR.canAct()), exec, law (its contents
//   became law inside a larger bill: decided)}). A bill now part of an omnibus bill still moving is placed as that bill
//   (tracker.html's followOf(); onelist.js reads that bill's own status row), and its row carries via: {num, label, stage,
//   last} of that bill: the row says "Now part of SF1740", then "SF1740: Passed the House" and its day, and sorts by it.
// WatchRows.draw(box, items, opt): the rows (items: {key, st, session, num, full, title, stage, label, last, action,
//   stepDay (that action's day, shown and sorted by: not a later line of paperwork or a change of sponsors), group, date, due, out, later, sessionLabel, old, found, gone, stance, rules, yearGroup, other (the second number, New York's
//   same-as bill, shown under the first as on the state's Bills list)}; label: the status words, from
//   billfacts.js: the state's page works them out, the other pages read them from the status rows).
// WatchRows.newsHtml(entries): "3 with news since you last looked · Mark all as seen", above the list; the count folds open
//   to one line per bill (2026-12-05).
// opt.groupBy: "deadline" (the groups above), "state" (opt.byState too), "side" (Support, Oppose, No side yet; 2026-12-05)
//   or "latest" (newest action first, under Today, This week, Earlier; 2026-12-08);
//   WatchRows.groupBy()/setGroupBy() keep the person's choice, the same on Your bills and every state's Watchlist tab.
// opt.isOff(x): a bill taken off the list this visit (the row's Remove, opt.rm, or the card's): greyed; the page's buttons(x) says
//   "Removed · Undo".
// WatchRows.news: one record of what's new, per bill, whichever list it's seen in (2026-12-05, the owner): news.isNew(x),
//   news.see(x); see below.
const WatchRows = (() => {
  const ORDER = ["soon", "session", "year", "later", "idle", "done"];
  const NAMES = { soon: "Coming up", session: "In the legislature", later: "Waiting for the next session", idle: "Out of time this session", done: "Decided or ended" };
  // (No general note under a heading: the headings say it. A state's own note on a group, with its dates, still shows.)
  const NOTES = {};
  const h = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // A list's note with its web addresses as links, in a new tab (2026-12-16, the owner: each Tompkins County bill's note
  // links to its resolution). Words just before an address and ending in a colon become its link ("Resolution 2026-57:
  // https://…" shows "Resolution 2026-57"); else the address is shown short ("ithacavoice.org/2026/07/county-le…").
  // http and https only.
  // Returns { html: the note, each link a span (a row is one button, and a link inside a button doesn't work: a click on
  // the span opens the address, NOTE_CLICK), links: the same as real links, after the button }.
  function noteLinks(text) {
    const parts = String(text).split(/(https?:\/\/[^\s<>"]+)/);
    let out = "", links = "";
    for (let i = 0; i < parts.length; i++) {
      if (i % 2 === 0) { out += h(parts[i]); continue; }
      let u = parts[i];
      const tail = (u.match(/[.,;:!?)\]]+$/) || [""])[0];
      if (tail) u = u.slice(0, -tail.length);
      let label = "";
      const m = out.match(/(^|[.!?)]\s+|\n)([^.!?:\n<>]{1,48}):\s*$/);
      // (out is already escaped, so a label taken from it is too.)
      if (m) { label = m[2].trim(); out = out.slice(0, m.index + m[1].length); }
      if (!label) {
        try { const x = new URL(u); const path = x.pathname.replace(/\/$/, ""); label = h(x.host.replace(/^www\./, "") + (path.length > 18 ? `${path.slice(0, 18)}…` : path)); } catch (e) { label = h(u); }
      }
      out += `<span class="wr-nl" data-href="${h(u)}">${label}</span>${h(tail)}`;
      links += `<a class="wr-nl-a" href="${h(u)}" target="_blank" rel="noopener nofollow">${label}</a>`;
    }
    return { html: out, links };
  }
  // A click on a note's link opens its address in a new tab, not the bill (before the row's own listener: capture).
  if (!window.NOTE_CLICK) {
    window.NOTE_CLICK = true;
    document.addEventListener("click", (e) => {
      const s = e.target.closest?.(".wr-nl[data-href]");
      if (!s || !/^https?:\/\//.test(s.dataset.href)) return;
      e.preventDefault(); e.stopPropagation();
      window.open(s.dataset.href, "_blank", "noopener");
    }, true);
  }
  const today = () => WatchRules.localToday();
  // A bill number as shown (Maine's "HLD307" is "LD 307").
  const numText = BillFacts.numText;  // (billfacts.js, put before this file in every page that has it)
  // A day as a row shows it: "Dec 1", with the year when it isn't this one.
  const day = (d) => { const t = new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)); return t.toLocaleDateString("en-US", { month: "short", day: "numeric", ...(d.slice(0, 4) === today().slice(0, 4) ? {} : { year: "numeric" }) }); };
  const fullDay = (d) => (d ? new Date(`${d.slice(0, 10)}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "");
  // A bill's group and deadline: {group, date (its deadline, for sorting), due (the deadline in words), out (it can't move
  // this session), yearGroup (the state's name for the year-end group)}.
  function place(b, c) {
    if (b.stage >= 5 || !c.current || c.law) return { group: "done" };
    if (c.upcoming) {
      let opens = "";
      try { opens = c.S.opens && c.session ? c.S.opens(c.session) : ""; } catch (e) {}
      return { group: "later", due: opens ? `Session opens ${day(opens)}` : "Prefiled" };
    }
    if (!c.act) return { group: "idle", out: true };
    const dl = c.WR.deadlineOf(b), x = { group: dl.g, date: dl.d || "" };
    const meet = WatchRules.nextMeeting(b.agenda, true, b.stage);
    if (dl.d) {
      if (b.stage === 4) x.due = `Deadline: about ${day(dl.d).replace(/ /g, "\u00a0")}`;  // (one wording everywhere: 2026-12-06, the owner)
      else if (dl.origin) x.due = `Must pass its house by ${day(dl.d)}`;
      else if (dl.g === "year") x.due = `Due by ${day(dl.d)}`;
      // (A floor calendar, kind "floor": "Floor vote Mar 2", or "On the Senate calendar Mar 2" for a list of bills that
      // can come up that day, note "listed"; "Likely floor vote Mar 2" for a day guessed from the bill's history, note
      // "likely".)
      else if (meet && dl.d === meet.when.slice(0, 10)) x.due = meet.kind === "meets" ? `Committee meets ${day(dl.d)}` : meet.kind !== "floor" ? `On the committee's agenda ${day(dl.d)}`
        : meet.note === "likely" ? `Likely floor vote ${day(dl.d).replace(" ", "\u00a0")}`
        : meet.note === "listed" ? `On the ${meet.committee.replace(/ floor$/i, "")} calendar ${day(dl.d).replace(" ", "\u00a0")}` : `Floor vote ${day(dl.d).replace(" ", "\u00a0")}`;
      else if (dl.d === c.WR.sessionEnd().date) x.due = c.WR.daysUntil(dl.d) >= 0 ? `Session ends ${day(dl.d)}` : "Session could end any day";
    }
    if (dl.g === "year") x.yearGroup = c.S.passedBothGroup?.[0] || "";
    if (x.group === "later") {
      const k = (b.topics || []).includes("const");
      x.due = c.next?.(b) || ((b.ballot && b.stage >= 3) || (k && c.S.amendmentOnce) ? "Goes to the voters" : k ? "Next step after this session" : "");
    }
    return x;
  }
  const rank = (g) => { const i = ORDER.indexOf(g); return i < 0 ? 3 : i; };
  const groupOf = (x) => (ORDER.includes(x.group) ? x.group : "later");
  // Within a group: the soonest deadline, then furthest along, then the most recent action (decided bills: the most recent).
  // (A bill now part of a moving omnibus bill sorts as that bill: x.via.)
  function sortIn(a, b, name = (s) => s) {
    const stg = (x) => (x.via ? x.via.stage : x.stage), lst = (x) => (x.via ? x.via.last : x.stepDay || x.last);
    const tail = () => name(a.st).localeCompare(name(b.st)) || String(a.full || a.num).localeCompare(String(b.full || b.num), "en", { numeric: true });
    if (a.group === "done" && b.group === "done") return String(lst(b) || "").localeCompare(String(lst(a) || "")) || tail();
    return (a.date || "9999").localeCompare(b.date || "9999") || (stg(b) ?? -1) - (stg(a) ?? -1) || String(lst(b) || "").localeCompare(String(lst(a) || "")) || tail();
  }
  // The groups' order for these bills: Coming up, then the dated groups by their soonest date (with several states, New
  // York's December 31 can come before New Jersey's session end two years off), then Later, Can't move, Decided.
  function orderOf(list) {
    const first = {};
    for (const x of list) { const g = groupOf(x); if (x.date && !(first[g] <= x.date)) first[g] = x.date; }
    return ["soon", ...["session", "year"].sort((a, b) => (first[a] || "9999").localeCompare(first[b] || "9999")), "later", "idle", "done"];
  }
  // The bills in the order the list shows them (a shared list's bills are saved in it too).
  const ordered = (list, name) => { const o = orderOf(list); return [...list].sort((a, b) => o.indexOf(groupOf(a)) - o.indexOf(groupOf(b)) || sortIn(a, b, name)); };
  const idOf = (opt, x) => `${opt.tab}-${x.key.replace(/[^\w]/g, "_")}`;
  // The side in words under the number (2026-12-06, the owner: the coloured strip down a row's edge and its key were
  // unclear; both are gone): the reader's own, "You support", "You oppose", "You supported · now law", "You opposed · now
  // law"; a list's (opt.sideWho "list": a shared list, a list on Your bills), "This list supports", "This list opposes",
  // "This list supported · now law" ("List supports" before 2026-12-09: the owner read it with the "+ My list" button
  // above it, which is about the visitor's own lists). Nothing when there's no side.
  function sideWords(x, who) {
    if (x.stance !== "support" && x.stance !== "oppose") return "";
    const sup = x.stance === "support", law = x.found && x.stage === 5;
    if (who === "list") return law ? `This list ${sup ? "supported" : "opposed"} · now law` : `This list ${sup ? "supports" : "opposes"}`;
    return law ? `You ${sup ? "supported" : "opposed"} · now law` : `You ${sup ? "support" : "oppose"}`;
  }
  // Grouped by the side taken: Support, Oppose, No side yet, each in the list's usual order (what's due first).
  const SIDE_GROUPS = [["support", "Support"], ["oppose", "Oppose"], ["", "No side yet"]];
  const sideGroupOf = (x) => (x.stance === "oppose" || x.stance === "support" ? x.stance : "");
  // How the lists are grouped, kept in this browser for Your bills and every state's Watchlist tab alike ("Group by
  // state" before: abt:yourbills:bystate).
  const GROUP_KEY = "abt:groupby";
  function groupBy() {
    try {
      const v = localStorage.getItem(GROUP_KEY);
      if (v === "deadline" || v === "state" || v === "side" || v === "latest") return v;
      return localStorage.getItem("abt:yourbills:bystate") === "1" ? "state" : "deadline";
    } catch (e) { return "deadline"; }
  }
  function setGroupBy(v) { try { localStorage.setItem(GROUP_KEY, v); } catch (e) {} }
  // "Sort by: Deadline · State · Your side · Latest action" on the right, with the list's count on the left (count: "40
  // bills in 2 states"). states: whether State is offered (not on one state's page, nor a list of one state's bills).
  // (sections: the list in view has its author's sections, Your bills' "Sections", first; 2026-12-08.) (No Edit since
  // 2026-12-09: the person's own rows always have Remove, opt.rm.)
  // (2026-12-08, the owner: "Sort by", as the shared /list/ page says it, not "Group by"; on the count's line, at the
  // right, not stacked over the "Write to ..." lines; and "Latest action", newest first, beside the news box.)
  function groupBar(cur, { states = true, sections = false, count = "" } = {}) {
    const opts = [...(sections ? [["sections", "Sections"]] : []), ["deadline", "Deadline"], ...(states ? [["state", "State"]] : []), ["side", "Your side"], ["latest", "Latest action"]];
    const now = !states && cur === "state" ? "deadline" : cur;
    return `<div class="wr-bar-top">${count ? `<span class="wr-cnt">${count}</span>` : ""}<span class="wr-sortr"><span class="wr-gby" role="group" aria-label="Sort by"><span class="wr-sbl">Sort by: </span>${opts.map(([k, w], i) => `<span class="wr-opt">${i ? '<span class="wr-dot" aria-hidden="true">·</span>' : ""}<button type="button" class="linkish" data-groupby="${k}" aria-pressed="${now === k}">${w}</button></span>`).join(" ")}</span>`
      + "</span></div>";
  }
  // "Latest action": the newest first, under Today, This week and Earlier (the day of the step the row names, as sortIn()).
  const LATEST_GROUPS = [["today", "Today"], ["week", "This week"], ["earlier", "Earlier"]];
  const lastOf = (x) => String((x.via ? x.via.last : x.stepDay || x.last) || "").slice(0, 10);
  function latestGroupOf(x) {
    const d = lastOf(x), t = today();
    if (!d) return "earlier";
    if (d >= t) return "today";
    const wk = new Date(`${t}T12:00`); wk.setDate(wk.getDate() - 6);
    return d >= `${wk.getFullYear()}-${String(wk.getMonth() + 1).padStart(2, "0")}-${String(wk.getDate()).padStart(2, "0")}` ? "week" : "earlier";
  }
  // The sponsors' party badge (2026-12-06, the owner): "D", "R" or "D+R", in the issue pages' muted party colours, its
  // meaning in its tip and spoken name, dotted as an explained word. It sits inside the row's button, so it can't be a
  // button of its own: the tip shows on pointing, and the words are read with the row. "" for no class (committee bills,
  // by request, unknown parties, Nebraska) or a status row from before the class.
  const PARTY_TAGS = { D: ["D", "Sponsors' party: every main sponsor is a Democrat"], R: ["R", "Sponsors' party: every main sponsor is a Republican"],
    B: ["D+R", "Sponsors' party: sponsors from both parties"] };
  const partyTag = (c) => (PARTY_TAGS[c] ? `<span class="wr-pty ${c}" role="img" title="${h(PARTY_TAGS[c][1])}" aria-label="${h(PARTY_TAGS[c][1])}">${PARTY_TAGS[c][0]}</span>` : "");
  // One row. opt: {tab (an id for the rows' ids), byState, oneState (no state badge), stance (show Support too), stName,
  // isNew(x), newText(x), noteOf(x), remove (a Remove button on bills from sessions no longer on the site), buttons(x) (the
  // star and the list button), card(x) (an open bill's card, drawn by the page itself; else the box is filled by someone
  // else: embed.js's Opener), onRow(id, x), why(x) (why the bill is in the list, a quiet line under the row: Your bills'
  // followed issues, the passage that put it on the issue where its title doesn't say; HTML, escaped by the caller)}.
  // A state's "How a bill becomes law" (its page's How tab, /<st>/#how; Congress's /us/#how), in a new tab: the state's name
  // on a shared list's rows, and once at the top of a one-state list (list.html). 2026-12-08, the owner.
  function howLink(st, name) {
    const what = `How a bill becomes law ${st === "us" ? "in Congress" : `in ${name}`}`;
    return `<a class="wr-stn wr-stlink" href="/${h(st)}/#how" target="_blank" rel="noopener" title="${h(what)} (opens in a new tab)">${h(name)}<span aria-hidden="true">\u00a0↗</span><span class="wr-vh">: ${h(what.replace(/^How/, "how"))} (opens in a new tab)</span></a>`;
  }
  // The step's odds in a few words for the status column (billfacts.js's oddsLine() sentences): "5% get out of committee",
  // "51% get out of Senate committee", "69% pass the floor vote", "60% become law" (on the governor's desk, or still
  // waiting for the governor), "Nearly all become law". Any other sentence (an omnibus bill's line, a committee's odds
  // with more after them) is kept whole.
  function shortOdds(s) {
    s = (s || "").replace(/ Nearly every bill a committee approves becomes law, so .*$/, "");  // (billfacts.js's "decided": the whole sentence stays in the title)
    if (/^Nearly every bill like this one .* becomes law once/.test(s || "")) return "Nearly all become law";
    const m = /(\d+%) of (?:bills|(?:the )?[A-Z][^ ]*?’s? ordinances (?:like this one|about one place, person or group)) (.+?)\.?$/.exec(s || "");
    if (!m) return s || "";
    const r = m[2].replace(/^(?:that passed the .+? )?get out of (?:this )?committee$/, "get out of committee")
      .replace(/^(?:that passed the .+? )?get out of (?:(.+?) )?committees$/, (a, h) => `get out of ${h ? `${h} ` : ""}committee`)
      .replace(/^that reach the (?:.+? )?floor pass it$/, "pass the floor vote")
      .replace(/^(?:about one place, person or group )?(?:that pass .+? become law|still waiting for .+? became law)$/, "become law");
    return r === m[2] ? s : `${m[1]} ${r}`;
  }
  function rowHtml(x, opt) {
    const id = idOf(opt, x), name = opt.stName || ((s) => s.toUpperCase());
    // (opt.fullState, a shared list: the state's full name on its own line above the number, "New Jersey", "Congress";
    // 2026-12-06, the owner found the grey "NJ" badge easy to miss.)
    // (2026-12-08, the owner: the name is a quiet link to that state's "How a bill becomes law", in a new tab. A link can't
    // sit inside the row's button: the name in the button keeps its place, unseen (wr-ghost, its words for screen readers in
    // wr-vh), and the link is laid over it from outside the button, stLink.)
    const stLink = opt.fullState && !opt.byState && !opt.oneState ? howLink(x.st, name(x.st)) : "";
    const st = opt.byState || opt.oneState ? "" : opt.fullState ? `<span class="wr-stn wr-ghost" aria-hidden="true">${h(name(x.st))}\u00a0↗</span><span class="wr-vh">${h(name(x.st))} </span>`
      : `<span class="wr-st" title="${h(name(x.st))}">${x.st === "us" ? "US" : x.st.toUpperCase()}</span>`;
    // (Where the row isn't a button, the link itself.)
    const stPlain = stLink ? stLink.replace('class="wr-stn wr-stlink"', 'class="wr-stn wr-stlink wr-inl"') : st;
    const yr = x.old || x.upcoming ? ` <small>${h(x.sessionLabel || x.session)}</small>` : "";
    if (x.gone) {
      return `<li class="wr-row wr-gone" data-key="${h(x.key)}"><div class="wr-grow"><span class="wr-num">${stPlain}${h(numText(x.st, x.num))}</span>`
        + `<span class="wr-tt">${h(x.sessionLabel || x.session)}: no longer on this site</span>`
        + (opt.remove ? `<button type="button" class="btn quiet small" data-remove="${h(`${x.st}|${x.session}|${x.num}`)}">Remove</button>` : "") + "</div></li>";
    }
    const two = x.other ? `<small class="wr-other">${h(numText(x.st, x.other))}</small>` : "";
    // (2026-12-09, the owner: the number links the bill's own page on this site, /us/bill/HR8031 (x.billHref, else
    // opt.billHref(x)), as the state's name above it links that state's How. The same way: the button keeps the number's
    // place unseen (its words for screen readers in wr-vh), and the links are laid over the number column from outside
    // the button (wr-nlinks: the state's link, or its badge's place, then the number), line for line. Same tab: it's a
    // page to go to, where the state's How is a side trip; the row itself still opens the bill in place.)
    // (A special session's bill, "HB 1001 (1st special)": the session on a quieter line under the number, as New York's
    // same-as bill is; on one line it ran into the title, 2026-12-26.)
    const numFull = numText(x.st, x.full || x.num), spcl = /^(.+?) \((\d+(?:st|nd|rd|th) special)\)$/.exec(numFull);
    const numTxt = spcl ? spcl[1] : numFull, spclLine = spcl ? `<small class="wr-other">${h(spcl[2])}</small>` : "", billHref = x.found ? x.billHref || opt.billHref?.(x) || "" : "";
    // The sponsors under the title, as the state's Bills list names them, "Anna Kelles (D) / Brian Kavanagh (D)" (x.sp:
    // [[name, party letter, their page here or ""]]; 2026-12-09, the owner: the same line in every row), each name a link to
    // their page: laid over its place from outside the button, as the number is (wr-spov: the title unseen, then the line).
    // (No "· D+R" after it: the party badge beside the status says it. The title and the line are one grid item, wr-head,
    // so the row's other columns can't space them apart and the laid-over copy stays line for line.)
    const spOf = (link) => (x.sp || []).filter((s) => s && s[0]).map(([n, p, pg]) => `${link && pg ? `<a href="${h(pg)}">${h(n)}</a>` : h(n)}${p ? `\u00a0(${h(p)})` : ""}`).join(" / ");
    const spLine = spOf(false), spLinked = (x.sp || []).some((s) => s && s[2]);
    const spov = spLinked ? `<span class="wr-spov"><span class="wr-tt wr-ghost" aria-hidden="true">${h(x.title)}</span><span class="wr-sp">${spOf(true)}</span></span>` : "";
    // (Numbers of 12 letters or more, Chicago's O2026-0029650: smaller type, so the number and its link laid over it stay on one line.)
    const longN = numTxt.length >= 12 ? " wr-long" : "";
    const shown = billHref ? `<span class="wr-n1${longN} wr-ghost" aria-hidden="true">${h(numTxt)}</span><span class="wr-vh">${h(numFull)} </span>${spclLine}${two}`
      : `<span class="wr-n1${longN}">${h(numTxt)}</span>${spclLine}${two}`, note = opt.noteOf?.(x);
    // A note's web addresses (noteLinks()): shown as links in the note, in its place in the button, and as real links
    // after the button for the keyboard (hidden until focused).
    const nl = note && /https?:\/\//.test(note) ? noteLinks(note) : null;
    const numLinks = !billHref ? "" : `<span class="wr-nlinks">${stLink ? stPlain : st ? st.replace('class="wr-st"', 'class="wr-st wr-ghost" aria-hidden="true"') : ""}`
      + `<a class="wr-n1${longN} wr-nlink" href="${h(billHref)}" title="${h(`${numFull} on its own page`)}">${h(numTxt)}<span class="wr-vh"> on its own page</span></a></span>`;
    // The side, when one is chosen (stars start with none, so a missing tag means none chosen, not "support").
    // (An older list's support with no sign shows only where the list uses sides, opt.stance.) In words, small and quiet
    // under the star and list button (sideWords()); the side is chosen in the opened card.
    const sw = x.stance === "oppose" || (x.stance === "support" && opt.stance !== false) ? sideWords(x, opt.sideWho) : "";
    const stance = sw ? `<span class="wr-stance ${x.stance}${sw.length > 14 ? " wr-long" : ""}">${h(sw)}</span>` : "";
    // (opt.rm(x): the person's own rows' "Remove", always there under the list button, 2026-12-09, the owner: "Why should I
    // have to click Edit to edit my own watchlist?"; no star on those rows, the owner's 2026-12-05 choice.)
    const btns = `<span class="wr-btns"><span class="wr-icons">${opt.buttons ? opt.buttons(x) : ""}</span>${opt.rm ? opt.rm(x) : ""}${stance}${opt.after ? opt.after(x) : ""}</span>`;
    // What's new, inside the row (2026-11-24, the owner's design): the "New" badge under the number, then the step's odds in
    // grey under the title (oddsOf(x), the state's page only). (Not what happened and its day in bold, newText(x), since
    // 2026-12-08: the status column beside it says the same, and the news box above names it.) And what the person did
    // about it ("✓ You wrote to Sens. Amato and Schepisi · Nov 26": wroteOf(x)).
    // (A follow-up: wroteOf(x) answers {text, fu: true}, "You wrote to Sen. Diegnan Nov 26; it was approved by
    // committee Dec 10. Say thank you?", in the news color.)
    const fresh = !!opt.isNew?.(x), odds = fresh ? opt.oddsOf?.(x) || "" : "", wr = opt.wroteOf?.(x) || "", wrote = typeof wr === "string" ? wr : wr.text;
    const news = fresh && odds ? `<span class="wr-news"><span class="wr-odds">${h(odds)}</span></span>` : "";
    const did = wrote ? `<span class="wr-wrote${wr.fu ? " wr-fu" : ""}">${h(wrote)}</span>` : "";
    // (opt.rowOdds, a shared list's rows on /list/ and Your bills: the step's odds in grey under the title and note, as the
    // opened bill's "Next:" block says them (x.odds: the status row's, billfacts.js's oddsLine(); 2026-12-08, the owner);
    // not when the "New" line above already gives them, nor once the bill is open, rows.css.)
    // (In the status column under the stage, in a few words, "5% get out of committee", the whole sentence as its title; the
    // middle column keeps the title and note alone. 2026-12-08, the owner chose this of three mocks: the row felt crammed.
    // rows.css's .wr-rodds.)
    const rodds = opt.rowOdds && x.odds && !odds ? `<span class="wr-odds wr-rodds" title="${h(x.odds)}">${h(shortOdds(x.odds))}</span>` : "";
    // (No "Take action ›" on the row, 2026-11-26, the owner: the row itself opens its card, whose rows each have Draft ›.)
    // The status column, as on the state's Bills list: the pips, the status label, then the date of the latest action
    // and the deadline (lists_pages/rows.css). A bill out of time this session is greyed, as there.
    // (x.lapsed: a first passage the next Legislature let die, billfacts.js's lapsedOf(): grey, as a bill that died.)
    const over = ((x.out || x.group === "done") && x.stage <= 2) || x.lapsed ? " over" : "", uni = opt.uni ? opt.uni(x) : BillFacts.oneHouse(x.st);
    // (A deadline the group's heading already gives isn't repeated on each row: opt.groupDay.)
    const due = x.due && !(opt.groupDay && x.date === opt.groupDay && (x.group === "session" || x.group === "year")) ? x.due : "";
    // (The last action's day is left out when it's the deadline's own day: "Oct 22, 2026 · Floor vote Oct 22" read twice.)
    // (A bill now part of a moving omnibus bill: that bill's status and its latest day, "SF1740: Passed the House · Apr
    // 20, 2026", as the state's Bills list says it under "Now part of SF1740".)
    // (The day of the action the row names, x.stepDay, not a later line that isn't news: Congress's HR 1849 of 2025 read
    // "Referred to the Ways and Means Committee · Feb 4, 2026", the day a new first sponsor was named, 2026-12-06.)
    const lastDay = x.via ? x.via.last : x.stepDay || x.last;
    const sameDay = due && lastDay && x.date && String(lastDay).slice(0, 10) === String(x.date).slice(0, 10);
    // (With a deadline beside it, the last action's day says what it is: "Last action Oct 22, 2026 · Floor vote Oct 29".)
    // The latest action in the state's words, then its day, as the state's Bills list shows it ("Referred to the Health
    // Committee · Oct 22, 2026"); a "New:" line already says it when the action is new.
    // (Not when it says what the status label beside it says: "Passed both houses · Passed both houses · Jun 4, 2026".)
    const plain = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
    // (Nor words that only say what the label says, "Sent to the Energy and Commerce Committee" under "In the Energy and
    // Commerce Committee": then a short verb and the day, "Sent there Mar 20, 2026", "Passed Mar 18, 2026"; where there's
    // no short verb for it, the action's own words; 2026-12-09, the owner, BillFacts.restates() and restateVerb().)
    const said = plain(x.action) && (plain(x.label).includes(plain(x.action)) || BillFacts.restates(x.action, x.label));
    const verb = said && x.stage <= 4 && !x.via ? BillFacts.restateVerb(x.action, x.label) : "";
    const told = said && (!!verb || !(x.stage <= 4) || !!x.via);
    const since = verb ? `${verb}\u00a0` : "";
    // (opt.allActs, a shared list's rows on both pages: the words on a new action too; 2026-12-09, the owner.)
    const act = x.via ? `${h(x.via.num)}: ${h(x.via.label)} · ` : x.action && !told && (!fresh || opt.allActs) ? `${h(x.action)} · ` : "";
    const when = [x.found && lastDay && !sameDay ? `<span>${act}${since}${fullDay(lastDay).replace(/ /g, "\u00a0")}</span>` : "",
      due ? `<span class="wr-dl">${h(due).replace(/\b([A-Z][a-z]{2}) (\d)/g, "$1 $2")}</span>` : x.out && (opt.byState || opt.groupBy === "side" || opt.groupBy === "latest") && !/ · floor votes over$/.test(x.label || "") ? '<span class="wr-dl">Out of time this session</span>' : ""].filter(Boolean).join("");
    // The sponsors' party before the status words, "D", "R" or "D+R" (x.party: build_data.py's sponsor_class(), as on the
    // issue pages; none for committee bills; 2026-12-06), its meaning on the dotted word itself (partyTag()).
    const pty = partyTag(x.party), stg = `<span class="stg s${BillFacts.shade(x.stage, x.label)}${over}">${h(x.label)}</span>`;
    const where = `<span class="wr-where bstat">${x.found ? BillFacts.pips(x.stage, uni, over.trim(), x.label, x.st, x.full || x.num) + (pty ? `<span class="wr-stl">${pty}${stg}</span>` : stg) + rodds : ""}`
      + `${when ? `<span class="stw">${when}</span>` : ""}</span>`;
    // (Outside the row's button, as "Filed again".)
    const why = opt.why ? opt.why(x) : "", whyLine = why ? `<p class="wr-why">${why}</p>` : "";
    // (Filed again, 2026-12-07, the owner's: a bill that died with its session, introduced again in a later one; x.later is
    // the status row's, build_data.py's refiled_links(); its fifth item, who filed it when another member did: "Filed
    // again by Rep. McClain as HB 395", 2026-12-08. "Back in 2025–26 as A 1234" before. x.laterStar: what the page
    // offers beside it, Your bills' "Watch the new one" or the new bill's star.)
    const back = x.later && x.later[0] > x.session ? `<p class="wr-again">Filed again${x.later[4] ? ` by ${h(x.later[4])}` : ""} as <a href="${h(x.later[3])}#${h(x.later[1])}">${h(numText(x.st, x.later[1]))} (${h(x.later[2])}) ›</a>${x.laterStar || ""}</p>` : "";
    // A bill the session's data doesn't have: said plainly, with the legislature's own page for the number when it has
    // the shape of the session's numbers (onelist.js's ext). Nothing on this site to open.
    if (!x.found) {
      let ext = "";
      try { ext = x.ext ? `<a href="${h(x.ext)}" target="_blank" rel="noopener">${h(numText(x.st, x.num))} on ${h(new URL(x.ext).hostname.replace(/^www\./, ""))} ↗</a>` : ""; } catch (e) { ext = ""; }
      return `<li class="wr-row${yr ? " wr-yr" : ""}${two ? " wr-two" : ""}" data-key="${h(x.key)}"><div class="wr-btn wr-miss"><span class="wr-num">${stPlain}${shown}${yr}</span>`
        + `<span class="wr-tt">Not found in ${h(name(x.st))}'s ${h(x.sessionLabel || x.session)} bills. It may have been renumbered or withdrawn.</span>`
        + `<span class="wr-where bstat">${ext}</span></div>${btns}</li>`;
    }
    opt.onRow?.(id, x);
    const card = opt.card ? opt.card(x) : null;
    const off = opt.isOff?.(x) ? " wr-off" : "";
    // The open bill's number, title and status, pinned at the top of the window (under its section's heading, which stays
    // there too) once the row has scrolled away, as on the state's Bills list (tracker.html's pinBill(); 2026-12-08, the
    // owner missed it on shared lists): clicking it closes the bill (pinScroll(), draw()'s listener). Shown by pinScroll().
    const pinName = `${opt.byState || opt.oneState || x.st === "us" ? "" : `${name(x.st)} `}${numText(x.st, x.full || x.num)}`;
    const pin = `<div class="wr-pin" aria-hidden="true"><div class="wr-pin-in" data-pin="${h(id)}" title="Close this bill"><span class="wr-pn">${h(pinName)}</span><span class="wr-pt">${h(x.title)}</span><span class="wr-ps">${h(x.label)}</span><span class="wr-pc">Close ▴</span></div></div>`;
    return `<li class="wr-row${yr ? " wr-yr" : ""}${two ? " wr-two" : ""}${off}${fresh ? " wr-fresh" : ""}" data-key="${h(x.key)}"><button type="button" class="wr-btn rowbtn" data-open="${h(id)}" aria-controls="emb-${h(id)}" aria-expanded="${card != null}">`
      + `<span class="wr-num">${st}${shown}${yr}${fresh ? '<span class="wr-newmark">New</span>' : ""}</span>${spLine ? `<span class="wr-head"><span class="wr-tt">${h(x.title)}</span><span class="wr-sp${spLinked ? " wr-ghost" : ""}"${spLinked ? ' aria-hidden="true"' : ""}>${spLine}</span></span>` : `<span class="wr-tt">${h(x.title)}</span>`}${note ? `<span class="wr-note">${nl ? nl.html : h(note)}</span>` : ""}${news}${did}${where}</button>`
      + `${nl ? nl.links : ""}${numLinks || stLink}${spov}${btns}${whyLine}${back}<div class="wr-emb" id="emb-${h(id)}"${card != null ? "" : " hidden"}>${pin}${card || ""}</div></li>`;
  }
  // A group's heading: its name and note (when the group is one state's, that state's note on it), and anything the page
  // adds under it (opt.groupExtra(g, xs): the state's "Copy one email about all 3").
  function groupHead(g, xs, opt) {
    const one = xs.every((x) => x.rules && x.rules === xs[0].rules) ? xs[0].rules : null;
    let name = NAMES[g], sub = "";
    // The dated groups say where the bills are, then the date when the group's bills share one: "In the legislature:
    // session ends January 11, 2028", "Passed both houses: deadline December 31, 2026" (else each row shows its own date).
    const days = new Set(xs.map((x) => x.date || ""));
    const oneDay = days.size === 1 && [...days][0];
    const long = (d) => new Date(`${d}T12:00`).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
    // (Congress, 2026-12-06: "In Congress: ends January 3, 2027", the body's own name where it has no "the"; and its
    // passed-both group says the President's 10 days, the profile's passedBothHead, not the end of the Congress.)
    // (Every body by its name since the review of 2026-12-22: "In the Council: ends ..." for New York City, Chicago and the
    // District, "In the General Assembly", "In the General Court", which had all said "In the legislature".)
    const body = one?.S?.bodyName || "";
    if (g === "session") name = body ? `In ${body}${oneDay ? `: ends ${long(oneDay)}` : ""}` : `In the legislature${oneDay ? `: session ends ${long(oneDay)}` : ""}`;
    if (g === "year") name = one?.S?.passedBothHead || `Passed both houses${oneDay ? `: deadline ${long(oneDay)}` : ""}`;
    try { if (one && one.WR.groups[g]) sub = one.WR.groups[g][1]() || ""; } catch (e) {}
    // In a list with several states (Your bills), a state's note says which state ("The New Jersey session ends ...").
    if (sub && !opt.oneState && one) { const nm = (opt.stName || ((x) => x.toUpperCase()))(xs[0].st); sub = /^The session/.test(sub) ? sub.replace(/^The session/, `The ${nm} session`) : `${nm}: ${sub}`; }
    if (!sub) sub = NOTES[g] || "";
    // (The heading gives the date: the note doesn't say it again.)
    if (oneDay && (g === "session" || g === "year")) sub = sub.replace(/^The (?:[A-Z][\w.]*(?: [A-Z][\w.]*)* )?session (?:is scheduled to )?ends? [A-Z][a-z]+ \d+(?:, \d{4})?\. /, "");
    // The note opens from the heading's own words, dotted (data-wtip: draw()'s listener; 2026-11-28, the owner: no ⓘ).
    const head = sub ? `<button type="button" class="wr-term" data-wtip aria-expanded="false" title="${h(sub)}">${h(name)}</button>` : h(name);
    return `<h2 class="wr-ghd">${head} <span class="wr-n">· ${xs.length} bill${xs.length === 1 ? "" : "s"}</span></h2>${sub ? `<p class="wr-gsub" hidden>${h(sub)}</p>` : ""}${opt.groupExtra?.(g, xs) || ""}`;
  }
  // The group's single deadline, when its bills share one (the heading gives it).
  const groupDay = (g, xs) => { const ds = new Set(xs.map((x) => x.date || "")); return ds.size === 1 && (g === "session" || g === "year") ? [...ds][0] : ""; };
  function draw(box, list, opt) {
    box.classList.add("wrows");
    // (A shared list's rows, with their odds (opt.rowOdds): a little more room between the lines and calmer dates, rows.css's
    // .wr-roomy; 2026-12-08, the owner.)
    box.classList.toggle("wr-roomy", !!opt.rowOdds);
    // A group heading's ⓘ shows its note (once per box).
    if (!box.dataset.wrTips) {
      box.dataset.wrTips = "1";
      box.addEventListener("click", (e) => {
        const b = e.target.closest?.("[data-wtip]");
        if (!b) return;
        e.preventDefault(); e.stopPropagation();
        const p = b.closest("h2")?.nextElementSibling;
        if (p?.classList.contains("wr-gsub")) { p.hidden = !p.hidden; b.setAttribute("aria-expanded", String(!p.hidden)); }
      });
      // The pinned bar: closes its bill (the row's own button, so the page closes it its own way) and goes back to its row.
      box.addEventListener("click", (e) => {
        const p = e.target.closest?.("[data-pin]");
        if (!p) return;
        const li = p.closest(".wr-row"), btn = li?.querySelector(":scope > button.rowbtn");
        if (!btn) return;
        const top = pinTop(li);
        btn.click();
        if (li.getBoundingClientRect().top < top) scrollTo({ top: li.getBoundingClientRect().top + scrollY - top - 8 });
        btn.focus({ preventScroll: true });
        pinScroll();
      });
    }
    let html = "";
    // Groups the page made (a shared list's Sort by: its sections, states, how far along; 2026-12-06): [{name, xs}], drawn
    // in the order given, each bill in its group's order; a group with no name has no heading (bills before a list's first
    // heading).
    if (opt.groups) {
      // (A group's subs, [{name, xs}]: small headings inside it, a list's states inside one of its sections.)
      // (And parts, [{label, xs}]: small grey labels inside a group or sub, "Still moving · 3", 2026-12-06.)
      const ol = (xs) => `<ol class="wr-list">${xs.map((x) => rowHtml(x, opt)).join("")}</ol>`;
      const body = (g) => (g.parts ? g.parts.map((p) => `<p class="wr-lab">${h(p.label)} · ${p.xs.length}</p>${ol(p.xs)}`).join("") : ol(g.xs));
      // (opt.folded, a Set of group names: the page lets each named group fold to its heading, a button with a chevron,
      // data-fold its name; the page answers the click. 2026-12-06, the owner.)
      const n = (g) => `<span class="wr-n">· ${g.xs.length} bill${g.xs.length === 1 ? "" : "s"}</span>`;
      html = opt.groups.filter((g) => g.xs.length).map((g) => {
        const shut = !!opt.folded && !!g.name && opt.folded.has(g.name);
        // (The list's name in the heading, shown while it's stuck at the top of the window on a phone, so a reader scrolled deep
        // into a list knows which list it is: opt.listName; rows.css's .wr-secof. 2026-12-08, the owner.)
        const of = opt.listName ? `<span class="wr-secof" aria-hidden="true"><span>${h(opt.listName)}</span></span>` : "";
        // (g.href: the group's name links there, a list sorted by State: the state's tracker; 2026-12-09, mock. A link can't
        // sit inside the fold button, so the button holds the chevron and the rest of the heading folds it too, by a click
        // on the heading outside the link: listview.js's click().)
        const head = !g.name ? "" : g.href ? `<h2 class="wr-sec wr-sec-a" data-sec="${h(g.name)}">${opt.folded ? `<button type="button" class="wr-fold" data-fold="${h(g.name)}" aria-expanded="${!shut}" aria-label="${h(`${g.name}, ${g.xs.length} bill${g.xs.length === 1 ? "" : "s"}`)}"><span class="wr-chev" aria-hidden="true"></span></button>` : ""}<span class="wr-sect">${of}<a class="wr-sech" href="${h(g.href)}">${h(g.name)}</a> ${n(g)}</span></h2>`
          : opt.folded ? `<h2 class="wr-sec" data-sec="${h(g.name)}"><button type="button" class="wr-fold" data-fold="${h(g.name)}" aria-expanded="${!shut}"><span class="wr-chev" aria-hidden="true"></span><span class="wr-sect">${of}${h(g.name)} ${n(g)}</span></button></h2>`
          : `<h2 class="wr-sec" data-sec="${h(g.name)}"><span class="wr-sect">${of}${h(g.name)} ${n(g)}</span></h2>`;
        return `<section class="wr-grp wr-cus">${head}<div class="wr-body"${shut ? " hidden" : ""}>`
          + (g.subs ? g.subs.map((s) => `<h3 class="wr-sub">${h(s.name)}</h3>${body(s)}`).join("") : body(g)) + "</div></section>";
      }).join("");
    } else if (opt.groupBy === "latest") {
      const byDay = (a, b) => lastOf(b).localeCompare(lastOf(a)) || sortIn(a, b, opt.stName);
      html = LATEST_GROUPS.map(([k, name]) => {
        const xs = list.filter((x) => latestGroupOf(x) === k).sort(byDay);
        return xs.length ? `<section class="wr-grp wr-latest" data-latest="${k}"><h2 class="wr-ghd">${name} <span class="wr-n">· ${xs.length} bill${xs.length === 1 ? "" : "s"}</span></h2><ol class="wr-list">${xs.map((x) => rowHtml(x, opt)).join("")}</ol></section>` : "";
      }).join("");
    } else if (opt.groupBy === "side") {
      html = SIDE_GROUPS.map(([k, name]) => {
        const xs = ordered(list.filter((x) => sideGroupOf(x) === k), opt.stName);
        return xs.length ? `<section class="wr-grp wr-side" data-side="${k || "none"}"><h2 class="wr-ghd">${name} <span class="wr-n">· ${xs.length} bill${xs.length === 1 ? "" : "s"}</span></h2><ol class="wr-list">${xs.map((x) => rowHtml(x, opt)).join("")}</ol></section>` : "";
      }).join("");
    } else if (opt.byState) {
      const name = opt.stName || ((s) => s), by = new Map();
      for (const x of list) (by.get(x.st) || by.set(x.st, []).get(x.st)).push(x);
      html = [...by.keys()].sort((a, b) => name(a).localeCompare(name(b))).map((st) => {
        const xs = ordered(by.get(st), name);
        return `<section class="wr-state"><h3><a href="/${st}/">${h(name(st))}</a><a class="wr-wl" href="/${st}/watchlist/">Watchlist ›</a></h3><ol class="wr-list">${xs.map((x) => rowHtml(x, { ...opt, byState: true })).join("")}</ol></section>`;
      }).join("");
    } else {
      html = orderOf(list).map((g) => {
        const xs = list.filter((x) => groupOf(x) === g).sort((a, b) => sortIn(a, b, opt.stName));
        const gd = groupDay(g, xs);
        return xs.length ? `<section class="wr-grp" data-g="${g}">${groupHead(g, xs, opt)}<ol class="wr-list">${xs.map((x) => rowHtml(x, { ...opt, groupDay: gd })).join("")}</ol></section>` : "";
      }).join("");
    }
    box.innerHTML = html;
    for (const n of box.querySelectorAll(".wr-num")) { RO?.observe(n); placeBtns(n); }
    pinScroll();
  }
  // ---- Kept in sight while scrolling (2026-12-08, the owner): a shared list's section heading (h2.wr-sec, position:
  // sticky in rows.css) until the next one takes its place, and under it the open bill's pinned bar (.wr-pin). ----
  // Where a row's pinned bar sticks: under its section's heading (its height), else at the top of the window.
  // (Starred's group and state headings stick too on Your bills, 2026-12-18, the owner: yourbills.html's CSS.)
  const HEADS = ".wrows h2.wr-sec, .wrows .wr-grp > h2.wr-ghd, .wrows .wr-state > h3";
  function pinTop(li) {
    const sec = li?.closest(".wr-cus, .wr-grp, .wr-state"), hd = sec?.querySelector(":scope > h2.wr-sec, :scope > h2.wr-ghd, :scope > h3");
    return hd && getComputedStyle(hd).position === "sticky" ? hd.offsetHeight : 0;
  }
  // Each open bill's bar, shown once its row has scrolled up under the heading, and until the end of its card; each heading
  // marked while it's stuck (a rule under it).
  let PIN_RAF = 0;
  function pinNow() {
    PIN_RAF = 0;
    for (const hd of document.querySelectorAll(HEADS)) {
      const sec = hd.parentElement, r = sec.getBoundingClientRect();
      hd.classList.toggle("wr-stuck", r.top < 0 && r.bottom > hd.offsetHeight + 4 && !sec.querySelector(":scope > .wr-body[hidden]"));
    }
    for (const box of document.querySelectorAll(".wrows .wr-emb:not([hidden]) > .wr-pin")) {
      const li = box.closest(".wr-row"), btn = li.querySelector(":scope > .rowbtn"), emb = box.parentElement;
      const top = pinTop(li), inner = box.firstElementChild;
      box.style.top = `${top}px`;
      const on = !!btn && btn.getBoundingClientRect().bottom < top + 2 && emb.getBoundingClientRect().bottom > top + inner.offsetHeight + 24;
      emb.classList.toggle("wr-pin-on", on);
    }
  }
  function pinScroll() { if (!PIN_RAF && typeof requestAnimationFrame === "function") PIN_RAF = requestAnimationFrame(pinNow); }
  if (typeof addEventListener === "function") { addEventListener("scroll", pinScroll, { passive: true }); addEventListener("resize", pinScroll); }
  // The star and list button sit under the number, however many lines it takes (a state's badge on its own line at phone
  // width, a second number, a session): placed when the number's column is drawn or changes size.
  function placeBtns(num) {
    const li = num.closest(".wr-row"), b = li?.querySelector(":scope > .wr-btns");
    if (!b || !num.offsetParent) return;
    const pad = parseFloat(getComputedStyle(num).paddingBottom) || 0;
    b.style.top = `${Math.round(num.getBoundingClientRect().bottom - pad - li.getBoundingClientRect().top + 2)}px`;
    // (The room kept under the number is at least the buttons' height: the list button in words takes a line of its own
    // under the star, 2026-12-09.)
    const need = Math.ceil(b.offsetHeight) + 6;
    if (need > pad) num.style.paddingBottom = `${need}px`;
  }
  const RO = typeof ResizeObserver === "function" ? new ResizeObserver((es) => { for (const e of es) placeBtns(e.target); }) : null;
  // Above the list, one line: "3 with news since you last looked · Mark all as seen" (the news itself is in the rows,
  // 2026-11-24; this was a box listing it). entries: the bills with news. "Mark all as seen" is data-wseenall.
  // The count folds open (closed at first, 2026-12-05, the owner) to the news grouped by what happened and when, "Sent to
  // the governor · Dec 4" once, then the bills it happened to by their titles, the number small after each (2026-12-08,
  // the owner: one line per bill repeated "S 4574B Sent to the governor · Dec 8, 2026" nine times, and she doesn't know
  // bills by number). On a wide screen the heading sits on the left and the titles in one column on the right; on a phone,
  // the titles under it. A title (data-wnews, its row's key) opens the bill's row and goes to it (the page's own listener).
  // It stays open or closed as it was when drawn again (box: where it goes). entries: [{key, what, date, num, title}], in
  // the order the groups should come (each group where its first bill is).
  // A title cut cleanly for a line or two: at a word, before about 90 letters, without a dangling "and" or "of".
  function cutTitle(t, n = 90) {
    t = String(t || "").trim();
    if (t.length <= n) return t;
    let s = t.slice(0, n).replace(/\s+\S*$/, "");
    for (let i = 0; i < 3; i++) s = s.replace(/[\s,;:(-]+$/, "").replace(/\s+(?:and|or|of|the|to|for|in|on|at|by|with|from|a|an|re|relating|certain|its|their)$/i, "");
    return `${s}…`;
  }
  function newsHtml(entries, box) {
    if (!entries.length) return "";
    const open = !!box?.querySelector?.("details.wnews-d")?.open;
    const yr = `, ${today().slice(0, 4)}`, groups = new Map();
    for (let e of entries) {
      // (A step on its matching bill, "A 11669: Referred to ...": that number goes with the bill's own, so every row reads
      // the same way, what happened, its day, the title, the number; 2026-12-11, the owner.)
      const m = /^([A-Z]{1,4} ?\d+[A-Z]?)(?: \([A-Za-z]+\))?: (?=\S)/.exec(e.what || "");
      const what = String(m ? e.what.slice(m[0].length) : e.what || "").replace(/([^.]{3})\.$/, "$1");
      e = { ...e, what, num: m && !String(e.num).includes(m[1]) ? `${e.num} / ${m[1]}` : e.num };
      const when = String(e.date || "").replace(yr, "");
      const k = `${e.what}\n${when}`;
      if (!groups.has(k)) groups.set(k, { what: e.what, when, xs: [] });
      groups.get(k).xs.push(e);
    }
    const item = (e) => `<li><button type="button" class="wnews-it" data-wnews="${h(e.key)}"${e.title && cutTitle(e.title) !== e.title ? ` title="${h(e.title)}"` : ""}>`
      + `<span class="wnews-tt">${h(cutTitle(e.title || e.num))}</span>${e.title ? `<small class="wnews-n">${h(e.num).replace(/ /g, " ")}</small>` : ""}</button></li>`;
    const list = [...groups.values()].map((g) => `<div class="wnews-g"><p class="wnews-h">${h(g.what)}${g.when ? ` <span class="wnews-day">${h(g.when).replace(/ /g, " ")}</span>` : ""}</p>`
      + `<ul class="wnews-bills">${g.xs.map(item).join("")}</ul></div>`).join("");
    return `<div class="wnews-line"><details class="wnews-d"${open ? " open" : ""}><summary>${entries.length} with news since you last looked</summary><div class="wnews-list">${list}</div></details>`
      + `<button type="button" class="linkish" data-wseenall>Mark all as seen</button></div>`;
  }
  // ---- What's new, one record per bill (2026-12-05, the owner: a bill new on Starred was not new on her own list) ----
  // A bill is new when it has an action (not paperwork) after the day this browser last saw it, wherever that was: opened
  // on its state's page, on Your bills in any list, or "Mark all as seen". A starred bill's day seen is its star's own
  // (abt:<st>:watch, `seen`, which the state's pages keep); any other bill's, abt:billseen ({"ny:2025:A7620": "2026-12-04"},
  // for the bills on Your bills' lists; see() writes both). A bill shown for the first time, not starred, starts as seen
  // where it is now.
  const BSEEN = "abt:billseen";
  const readJ = (k) => { try { const o = JSON.parse(localStorage.getItem(k) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } };
  const writeJ = (k, o) => { try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} };
  const bnum = (x) => String(x.num).replace(/(\d)[A-Z]$/, "$1");
  const starOf = (x) => { const e = readJ(`abt:${x.st}:watch`)[`${x.session}:${bnum(x)}`]; return e == null ? null : typeof e === "object" ? e : { seen: typeof e === "string" ? e : "" }; };
  const dayOf = (x) => x.news ?? x.last ?? "";
  const news = {
    seenDay(x) {
      const s = starOf(x), b = readJ(BSEEN)[x.key];
      if (s) return s.seen || "";
      return b == null ? null : b;
    },
    isNew(x) {
      if (!x || !x.found || x.gone) return false;
      let d = news.seenDay(x);
      if (d == null) { const o = readJ(BSEEN); o[x.key] = dayOf(x) || ""; writeJ(BSEEN, o); return false; }
      return !!dayOf(x) && dayOf(x) > d;
    },
    // Seen now: the day of its latest action, in both records (a star's too, so its state's pages agree).
    see(x) {
      const d = x.last || dayOf(x) || "";
      const o = readJ(BSEEN);
      if ((o[x.key] || "") < d) { o[x.key] = d; writeJ(BSEEN, o); }
      const k = `abt:${x.st}:watch`, w = readJ(k), wk = `${x.session}:${bnum(x)}`;
      if (w[wk] != null) { const e = typeof w[wk] === "object" ? w[wk] : { seen: "" }; if ((e.seen || "") < d) { w[wk] = { ...e, seen: d }; writeJ(k, w); } }
    },
    KEY: BSEEN,
  };
  // ---- Your actions, and a nudge when a bill moved after you acted (2026-12-03, the owner;
  // live the same day after three looks at a mock-up) ----
  // The action log is each state's, kept in this browser (abt:<st>:log, tracker.html's LOG: "2025:S1234" -> [{id, d, who,
  // how, note}]). follow(e, ev, words, stance, seen): a nudge when the bill's latest news (its day and words, as the status
  // rows and the state's page say it: billfacts.js's latestNews()) came after e, the newest action logged on it, and moved
  // the bill on ("up": approved, passed, signed) or stopped it ("down": held, vetoed, died). glad: the way the person
  // wanted (up for a bill they support, down for one they oppose): a thank-you; else a next step. Answered per state
  // (abt:<st>:followups, seenOf()/setSeen(): {"2025:S1234": {ev: the news day, until: when "Not now" shows it again}}), so
  // each new event shows once.
  const DID = { Email: ["Emailed", "wrote to"], Letter: ["Wrote to", "wrote to"], "Phone call": ["Called", "called"], Meeting: ["Met with", "met with"],
    Testimony: ["Testified to", "testified to"], "Social media": ["Messaged", "messaged"],
    // (A comment on a rule open for comment: the rules pages, rulespage.js, 2026-12-23.)
    Comment: ["Commented to", "commented to"] };
  const didOf = (e, i) => (DID[e.how] || ["Contacted", "contacted"])[i];
  const UP = /^(?:Approved|Passed|Signed|Became law|Enacted|Reported|Sent on by committee|Placed on the floor|On the floor calendar|Taken out of committee|Sent to the floor|Sent to (?:the )?(?:governor|mayor|president)\b|Delivered to (?:the )?governor|(?:First|Second) report)/i;
  // (Checked first: Virginia's "Passed by indefinitely" is a defeat; its "Left in Finance", "Continued to next session".)
  const DOWN = /^(?:Vetoed|Held|Died|Withdrawn|Failed|Defeated|Tabled|Rejected|Indefinitely postponed|Postponed indefinitely|Passed by indefinitely|Left in|Continued to next session|Laid on the table|Killed)/i;
  const moveOf = (w) => (DOWN.test(w || "") ? "down" : UP.test(w || "") ? "up" : "");
  // "Approved by committee" -> "it was approved by committee"; "Passed the Senate" -> "it passed the Senate".
  const itDid = (w) => { const s = w.replace(/ \(not advanced\)$/, ""), l = s.charAt(0).toLowerCase() + s.slice(1); return /^(?:Passed|Died|Became|Failed)\b/.test(s) ? `it ${l}` : `it was ${l}`; };
  // (label: the bill's status words. A bill stopped is said in them, the site's plain words, where they say it ended:
  // "it died in the Transportation Committee", not Virginia's "it was left in Committee Transportation".)
  const ENDED = /^(?:Died|Vetoed|Withdrawn|Failed|Defeated|Ended)\b/;
  function follow(e, ev, words, stance, seen, label) {
    if (!e || !ev || !words || ev <= e.d) return null;
    const m = moveOf(words);
    if (!m) return null;
    if (seen && seen.ev === ev && (!seen.until || seen.until > today())) return null;
    const glad = (m === "up") !== (stance === "oppose"), said = m === "down" && ENDED.test(label || "") ? label : words.split(";")[0];
    return { e, ev, words: said, m, glad, ended: m === "down" && ENDED.test(label || ""), line: `You ${didOf(e, 1)} ${e.who} ${day(e.d)}; ${itDid(said)} ${day(ev)}.` };
  }
  const seenKey = (st) => `abt:${st}:followups`;
  function seenOf(st) { try { const o = JSON.parse(localStorage.getItem(seenKey(st)) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } }
  function setSeen(st, k, ev, later) {
    const o = seenOf(st), t = new Date(`${today()}T12:00`);
    t.setDate(t.getDate() + 3);
    o[k] = later ? { ev, until: `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}` } : { ev };
    try { localStorage.setItem(seenKey(st), JSON.stringify(o)); } catch (e) {}
  }
  // Every action logged, newest first, as one list (/your-bills/: every state's; a state's Watchlist tab: its own). rows:
  // [{id, st, bill (a key for the bill), d, how, who, note, num (as shown), title, now (its status words)}]; each line opens
  // its bill in place (a button.rowbtn[data-open] and its box, emb-<id>: embed.js's Opener, or the state's page's own).
  // opt: {oneState, stName, only (one state's code: the filter)}. The page answers the filter (select[data-actst]) and
  // "Copy as text" (button[data-actcopy]: actionsText()).
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const lc = (s) => s.charAt(0).toLowerCase() + s.slice(1);
  // (The day column: month and day only, the year in its tip and in "Earlier"'s session headings.)
  const md = (d) => new Date(`${d}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  function actionsHtml(all, opt = {}) {
    // (None yet: one line saying where they come from.)
    if (!all.length) return `<section class="wacts"><h2 class="wa-h">Your actions</h2><p class="wa-none">Actions you mark with “I did this” show up here.</p></section>`;
    const rows = opt.only ? all.filter((r) => r.st === opt.only) : all;
    // (Rules commented on are counted apart: "on 2 bills and 1 rule".)
    const month = today().slice(0, 7), mo = rows.filter((r) => r.d.startsWith(month));
    const on = (xs) => { const b = new Set(xs.filter((r) => !r.rule).map((r) => r.bill)).size, u = new Set(xs.filter((r) => r.rule).map((r) => r.bill)).size;
      return [b && plural(b, "bill"), u && plural(u, "rule")].filter(Boolean).join(" and "); };
    const sum = mo.length ? `You've taken ${plural(mo.length, "action")} on ${on(mo)} this month${mo.length < rows.length ? ` (${rows.length} in all)` : ""}.`
      : `You've taken ${plural(rows.length, "action")} on ${on(rows)}.`;
    const sts = [...new Set(all.map((r) => r.st))], name = opt.stName || ((s) => s.toUpperCase());
    const filter = !opt.oneState && sts.length > 1 ? `<select class="wa-pick" data-actst aria-label="Which state"><option value="">All states</option>${sts.sort((a, b) => name(a).localeCompare(name(b)))
      .map((s) => `<option value="${h(s)}"${s === opt.only ? " selected" : ""}>${h(name(s))}</option>`).join("")}</select>` : "";
    const line = (r) => {
      // (A rule: a link to its issue's rules page, not a bill's card.)
      if (r.rule) return `<li class="wa-row"><a class="wa-btn" href="${h(r.href)}"><span class="wa-d" title="${h(fullDay(r.d))}">${h(md(r.d))}</span><span class="wa-t"><span class="wa-did">${h(didOf(r, 0))} ${h(r.who)}</span>`
        + `<span class="wa-bill">${opt.oneState ? "" : `<span class="wr-st">RULE</span>`}${h(r.title)}${r.now ? `<span class="wa-now"> — ${h(r.now)}</span>` : ""}</span></span></a></li>`;
      const badge = opt.oneState ? "" : `<span class="wr-st">${h(r.st.toUpperCase())}</span>`;
      return `<li class="wa-row"><button type="button" class="wa-btn rowbtn" data-open="${h(r.id)}" aria-controls="emb-${h(r.id)}" aria-expanded="false">`
        + `<span class="wa-d" title="${h(fullDay(r.d))}">${h(md(r.d))}</span><span class="wa-t"><span class="wa-did">${h(didOf(r, 0))} ${h(r.who)}${r.note ? `<span class="wa-note"> · ${h(r.note)}</span>` : ""}</span>`
        + `<span class="wa-bill">${badge}<b class="wa-num">${h(r.num)}</b> ${h(r.title)}${r.now ? `<span class="wa-now"> — now: ${h(lc(r.now))}</span>` : ""}</span></span></button>`
        + `<div class="wa-emb" id="emb-${h(r.id)}" hidden></div></li>`;
    };
    // The current session's and the last three months' in view; older ones under "Earlier (N) ›", by session (r.cur: its
    // session is the state's current one; r.sess: the session's name).
    const t = new Date(`${today()}T12:00`);
    t.setMonth(t.getMonth() - 3);
    const since = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const now = rows.filter((r) => r.cur || r.d >= since), old = rows.filter((r) => !now.includes(r));
    const groups = [];
    for (const r of old) { const k = `${r.st}:${r.sess || ""}`; let g = groups.find((x) => x.k === k); if (!g) groups.push((g = { k, r, xs: [] })); g.xs.push(r); }
    const earlier = old.length ? `<details class="wa-earlier"${opt.earlier ? " open" : ""}><summary>Earlier (${old.length}) ›</summary>${groups.map((g) => `<h3 class="wa-sess">${h(`${opt.oneState ? "" : `${name(g.r.st)} `}${g.r.sess || ""}`.trim())}</h3><ol class="wa-list">${g.xs.map(line).join("")}</ol>`).join("")}</details>` : "";
    // (With the emails' text too, only when they ask: the box beside "Copy as text", when any has it.)
    const msgs = rows.some((r) => r.msg) ? `<label class="wa-msgs"><input type="checkbox" data-actmsgs${opt.msgs ? " checked" : ""}> with messages</label>` : "";
    return `<section class="wacts"><h2 class="wa-h">Your actions</h2><p class="wa-sum"><span>${h(sum)}</span>${filter}<span class="wa-copy"><button type="button" class="linkish" data-actcopy>Copy as text</button>${msgs}</span></p>`
      + `${now.length ? `<ol class="wa-list">${now.map(line).join("")}</ol>` : ""}${earlier}</section>`;
  }
  // The same as plain text, to pass on to a group: "Dec 3, 2026 · Emailed Sen. Diegnan · NJ S2431, Defibrillators on
  // trains (now: in committee)".
  const actionsText = (rows, opt = {}) => rows.filter((r) => !opt.only || r.st === opt.only)
    .map((r) => r.rule ? `${fullDay(r.d)} · ${didOf(r, 0)} ${r.who} · Federal rule: ${r.title}${r.now ? ` (${r.now})` : ""}`
      : `${fullDay(r.d)} · ${didOf(r, 0)} ${r.who}${r.note ? ` (${r.note})` : ""} · ${opt.oneState ? "" : `${r.st.toUpperCase()} `}${r.num}, ${r.title}${r.now ? ` (now: ${lc(r.now)})` : ""}`
      + (opt.msgs && r.msg ? `\n\n${r.msg.replace(/^/gm, "    ")}\n` : "")).join("\n");
  // ---- One message to your own legislators (2026-12-06, the owner, in place of "2 of these need Sen. Thune. Copy one
  // message about all 2" above each group, which named leaders and chairs who aren't the reader's, mixed sides and
  // cluttered the list; leaders and chairs stay in each bill's card) ----
  // One quiet row at the top of a list: "Write one message to: [New Jersey legislators · 3] [New York legislators · 5]
  // [Governor Hochul · 12]", a small pill for each draft; a pill opens its draft below the row (To, the text, and "Email
  // them" and "Copy", or the governor's contact links beside Copy), one at a time. (2026-12-12, the owner: the stack of long
  // outlined buttons, one per state, was heavy and obtrusive, and the governors were left out. Pills still read as an
  // action, not a link like Sort by's (2026-12-09), and sit apart from Sort by.) ws: the drafts, in order (tracker.html's
  // writeMine(), each state's): [{k, label, n, gov, who: [names], to: [emails], subject, text, reach (the governor's
  // links)}]; open: the key of the draft to show open. The page's own click listener calls writeClick(e).
  let WID = 0;
  function writeHtml(ws, open = "") {
    ws = (ws || []).filter((w) => w && w.n);
    if (!ws.length) return "";
    const id = `wbox${++WID}`;
    // (Drafts from more than one state: a line for each state, its name then its pills, "New Jersey [Legislators · 2]
    // [Governor Sherrill · 1]", Congress first, then A to Z; 2026-12-19, the owner: one row of mixed states wrapped
    // awkwardly. The pills keep their order in ws, so the boxes' ids stay.)
    const stOf = (w) => w.k.split(":")[0], placeOf = (w) => w.place || stOf(w).toUpperCase();
    const sts = [...new Set(ws.map(stOf))];
    const grouped = sts.length > 1;
    const short = (w) => {
      if (!grouped || w.gov) return w.label;
      const p = placeOf(w), l = w.label.startsWith(p + " ") ? w.label.slice(p.length + 1) : w.label;
      return l.charAt(0).toUpperCase() + l.slice(1);
    };
    const pill = (w, i) => `<button type="button" class="wr-wpill" data-wwrite="${h(w.k)}" aria-expanded="${w.k === open}" aria-controls="${id}-${i}">${h(short(w))}<span class="wr-wn"> · ${w.n}</span></button>`;
    const box = (w, i) => {
      const href = w.to?.length ? `mailto:${w.to.map(encodeURIComponent).join(",")}?subject=${encodeURIComponent(w.subject || "")}&body=${encodeURIComponent(w.text)}` : "";
      return `<div class="wr-wbox" id="${id}-${i}" data-wk="${h(w.k)}"${w.k === open ? "" : " hidden"}><p class="wr-wto">To ${h((w.who || []).join(", "))}</p><textarea class="draft" rows="9" readonly aria-label="${h(`The message to ${w.label}`)}">${h(w.text)}</textarea>`
        + `<p class="wr-wgo">${href ? `<a class="btn small" href="${h(href)}">Email them</a>` : ""}<button type="button" class="btn small quiet" data-wcopy>Copy</button>${w.gov && w.reach ? `<span class="wr-wreach">${w.reach}</span>` : ""}</p></div>`;
    };
    if (!grouped) return `<div class="wr-write"><p class="wr-wrow"><span class="wr-wlab">Write one message to:</span> ${ws.map(pill).join(" ")}</p>${ws.map(box).join("")}</div>`;
    const ix = new Map(ws.map((w, i) => [w, i]));
    const order = sts.sort((a, b) => (a === "us" ? -1 : b === "us" ? 1 : placeOf(ws.find((w) => stOf(w) === a)).localeCompare(placeOf(ws.find((w) => stOf(w) === b)))));
    const rows = order.map((st) => {
      const mine = ws.filter((w) => stOf(w) === st);
      return `<p class="wr-wrow wr-wst"><span class="wr-wplace">${h(placeOf(mine[0]))}</span> ${mine.map((w) => pill(w, ix.get(w))).join(" ")}</p>`;
    }).join("");
    return `<div class="wr-write"><p class="wr-wlab wr-whead">Write one message to:</p>${rows}${ws.map(box).join("")}</div>`;
  }
  // The key of the draft open in a box of drafts ("" for none), to draw it open again.
  const writeOpen = (el) => el?.querySelector(".wr-wpill[aria-expanded=true]")?.dataset.wwrite || "";
  function writeClick(e) {
    const b = e.target.closest?.("[data-wwrite], [data-wcopy]");
    if (!b) return false;
    const box = b.closest(".wr-write");
    if (b.matches("[data-wwrite]")) {
      const on = b.getAttribute("aria-expanded") !== "true";
      for (const p of box.querySelectorAll("[data-wwrite]")) p.setAttribute("aria-expanded", String(on && p === b));
      for (const d of box.querySelectorAll(".wr-wbox")) d.hidden = !(on && d.dataset.wk === b.dataset.wwrite);
      return true;
    }
    const t = b.closest(".wr-wbox").querySelector("textarea").value;
    (navigator.clipboard?.writeText(t) || Promise.reject()).then(() => { const w = b.textContent; b.textContent = "Copied"; setTimeout(() => { b.textContent = w; }, 2000); }, () => b.closest(".wr-wbox").querySelector("textarea").select());
    return true;
  }
  return { writeHtml, writeClick, writeOpen, LATEST_GROUPS, latestGroupOf, lastOf, ORDER, NAMES, place, ordered, sortIn, rowHtml, draw, howLink, pinScroll, newsHtml, numText, day, fullDay, idOf, follow, seenOf, setSeen, actionsHtml, actionsText,
    groupBy, setGroupBy, groupBar, news };
})();
