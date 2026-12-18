// A shared list as both pages show it (2026-12-08, the owner: a list inside Your bills should look and work the same as its
// own page, /list/<slug>): its top (title, introduction, "A list by ... · 61 bills · updated Dec 8"), Sort by (Sections ·
// State · How far along), "Only bills still moving", groups that fold to their headings with "Collapse all", and the order
// inside each group. list.html and yourbills.html (its lists' tabs) both draw a list with this, after common.js (stepOf(),
// progress(), parted(), sectionGroups()) and onelist.js; build_site.sh puts it inside both pages. Each page keeps its own
// actions (Follow on the list's page; Unfollow, news and Edit on Your bills).
const ListView = (() => {
  // ---- The top ----
  // The introduction: whole when short; a long one (more than one paragraph, or over INTRO_MAX characters) shows the start
  // of its first paragraph and "More", which shows it all, then "Less" (2026-12-08, the owner: a collapsed "About this
  // list" took nearly as much room as a one-sentence introduction). The page answers data-intro with introClick().
  const INTRO_MAX = 280;
  // A web address in an introduction as a link, in a new tab (2026-12-16, the owner: a news story for the Tompkins County
  // list), as in a bill's note (watchrows.js's noteLinks()): words just before it and ending in a colon become the link
  // ("Ithaca Voice: https://…" shows "Ithaca Voice"); else its site and the start of its path ("ithacavoice.org/2026/07/…").
  // http and https only; html: already escaped.
  const linked = (html) => {
    const parts = html.split(/(https?:\/\/[^\s<]+)/);
    let out = "";
    for (let i = 0; i < parts.length; i++) {
      if (i % 2 === 0) { out += parts[i]; continue; }
      let u = parts[i];
      const tail = (u.match(/[.,;:!?)\]]+$/) || [""])[0];
      if (tail) u = u.slice(0, -tail.length);
      let label = "";
      const m = out.match(/(^|[.!?)]\s+|<p>|<br>)([^.!?:<>]{1,48}):\s*$/);
      if (m) { label = m[2].trim(); out = out.slice(0, m.index + m[1].length); }
      if (!label) {
        label = u;
        try { const x = new URL(u.replace(/&amp;/g, "&")); const path = x.pathname.replace(/\/$/, ""); label = esc(x.host.replace(/^www\./, "") + (path.length > 18 ? `${path.slice(0, 18)}…` : path)); } catch (e) {}
      }
      out += `<a href="${u}" target="_blank" rel="noopener nofollow">${label}</a>${tail}`;
    }
    return out;
  };
  function introHtml(slug, text, open) {
    const t = String(text || "").trim();
    if (!t) return "";
    const ps = t.split(/\n\s*\n/);
    if (ps.length === 1 && t.length <= INTRO_MAX) return linked(paras(t));
    const btn = (more) => ` <button type="button" class="linkish" data-intro="${esc(slug)}" data-open="${more ? 1 : 0}" aria-expanded="${!more}">${more ? "More" : "Less"}</button>`;
    if (open) return linked(paras(t)).replace(/<\/p>$/, `${btn(false)}</p>`);
    // (The first paragraph, cut at a word to about 200 characters.)
    const first = ps[0].trim().replace(/\s+/g, " "), n = Math.round(INTRO_MAX * 0.72);
    // (Not through a web address: the cut ends before it.)
    let cut = first.length > n ? first.slice(0, n).replace(/\s+\S*$/, "").replace(/[\s,;:.–—-]+$/, "") : first;
    const at = cut.search(/https?:\/\//);
    if (at > 0 && first.length > n) cut = cut.slice(0, at).replace(/[\s,;:.–—(-]+$/, "");
    // ("…" only where the paragraph was cut: a whole first paragraph ends with its own period.)
    return `<p>${esc(cut)}${cut === first ? "" : "&hellip;"}${btn(true)}</p>`;
  }
  // More or Less clicked: the introduction drawn again in its box (textOf(slug): the list's introduction).
  function introClick(e, textOf) {
    const b = e.target.closest("button[data-intro]"), box = b?.parentElement?.closest(".intro");
    if (!box) return false;
    box.innerHTML = introHtml(b.dataset.intro, textOf(b.dataset.intro), b.dataset.open === "1");
    box.querySelector("button[data-intro]")?.focus();
    return true;
  }
  // "A list by Judith Hubbard · 107 bills · updated Dec 8" (n: its bills).
  const shortDay = (d) => { const t = new Date(`${d}T12:00`); return t.toLocaleDateString("en-US", { month: "short", day: "numeric", ...(t.getFullYear() !== THIS_YEAR ? { year: "numeric" } : {}) }); };
  const factsHtml = (l, n) => [l.group ? `<span>A list by ${l.gslug ? `<a href="/by/${esc(l.gslug)}">${esc(l.group)}</a>` : esc(l.group)}</span>` : "",
    `<span>${n} bill${n === 1 ? "" : "s"}</span>`, l.updated ? `<span>updated ${shortDay(l.updated.slice(0, 10))}</span>` : ""].filter(Boolean).join("");

  // ---- Sort by (2026-12-06, the owner): Sections (the author's headings) · State (a list of several states' bills) · How
  // far along. (2026-12-09, the owner: every list opens in its author's Sections, else State, else How far along; a choice
  // lasts while the page is open, not kept in the browser (abt:listsort, kept per list until then, is cleared); "Coming
  // up", the watchlist's groups, is no longer a list's sort: the watchlist keeps them.) ----
  const hasSections = (l) => Array.isArray(l?.sections) && l.sections.some((s) => s && s.title);
  // (2026-12-12, the owner: "Latest action" too, after How far along, as on Starred: newest first, under Today, This week and
  // Earlier, watchrows.js's latestGroupOf(). Not Deadline or Your side: those are the watchlist's.)
  // (State only where the bills come from two states or more: 2026-12-16, the owner, on a list of New York's bills alone.)
  const manyStates = (l) => l.state === "all" && new Set((l.bills || []).map((c) => String(c).replace(/^[-+]/, "").split(":")[0])).size > 1;
  const ways = (l) => [...(hasSections(l) ? [["sections", "Sections"]] : []), ...(manyStates(l) ? [["state", "State"]] : []), ["stage", "How far along"], ["latest", "Latest action"]];
  try { localStorage.removeItem("abt:listsort"); } catch (e) {}
  const SORT_NOW = new Map();
  // (The folds kept, the last 200 lists, newest last.)
  function keep(key, k, v) {
    try {
      const o = JSON.parse(localStorage.getItem(key) || "{}") || {};
      delete o[k];
      o[k] = v;
      const ks = Object.keys(o);
      for (const x of ks.slice(0, Math.max(0, ks.length - 200))) delete o[x];
      localStorage.setItem(key, JSON.stringify(o));
    } catch (e) {}
  }
  function sortWay(l) {
    const v = SORT_NOW.get(l.slug), ws = ways(l);
    return ws.some(([k]) => k === v) ? v : ws[0][0];
  }
  const setSortWay = (l, v) => SORT_NOW.set(l.slug, v);
  // What the groups are called, for the column's heading (the same on both pages) and "Jump to a …".
  const heading = (way) => ({ sections: "Sections", state: "States", stage: "Stages", latest: "Latest action" })[way] || "";
  const what = (way) => ({ sections: "section", state: "state" })[way] || "group";
  // ---- "Only bills still moving (N)" (2026-12-09, mock): a box beside Sort by that leaves out the laws and the bills that
  // didn't pass, in every sort; a section with no moving bills goes too, and the column's groups follow. "Still moving" is
  // common.js's KINDS[0], the same as the groups' small "Still moving" label and How far along's moving steps (stepOf():
  // not law; not died, vetoed or out of time). Shown only where it changes something: some bills moving, not all. Off at
  // first; kept for this browser, every list: abt:listmoving ("1" when ticked). ----
  const MOVING_KEY = "abt:listmoving";
  const isMoving = (x) => KINDS[0][1].includes(stepOf(x));
  const movingN = (rows) => rows.filter(isMoving).length;
  function movingOn() { try { return localStorage.getItem(MOVING_KEY) === "1"; } catch (e) { return false; } }
  function setMoving(on) { try { if (on) localStorage.setItem(MOVING_KEY, "1"); else localStorage.removeItem(MOVING_KEY); } catch (e) {} }
  // (The box only means something where some bills are moving and some aren't.)
  const movingBox = (rows) => { const n = movingN(rows); return n > 0 && n < rows.length ? n : 0; };
  // The bills to draw: the moving ones when the box is shown and ticked, else all.
  const shownRows = (rows) => (movingOn() && movingBox(rows) ? rows.filter(isMoving) : rows);
  // The bar: "Sort by: Sections · State · How far along" (rows: the list's bills; no sort for one bill), then
  // "Only bills still moving (N)", then `extra` (Your bills' Edit). "Collapse all" is added by drawFoldAll() once the bills
  // are drawn.
  function sortBarHtml(l, rows, extra = "") {
    const n = rows.length, m = movingBox(rows);
    if (n < 2 && !extra) return "";
    // (One menu, not four links: 2026-12-15, the owner, "a lot to look at all at once".)
    const sort = n > 1 ? `<label class="wr-gby sb-sel"><span class="sb-l">Sort by</span> <select data-sort>${ways(l).map(([k, w]) => `<option value="${k}"${sortWay(l) === k ? " selected" : ""}>${w}</option>`).join("")}</select></label>` : "";
    const box = m ? `<label class="sb-mov"><input type="checkbox" data-moving${movingOn() ? " checked" : ""}> Only bills still moving (${m})</label>` : "";
    return `<div class="wr-bar-top">${sort}${box}${extra}</div>`;
  }
  // The list's "Add ... to my watchlist" (2026-12-09, the owner, mock): only the bills still moving go on the watchlist, the
  // ones not on it yet, the box ticked or not. "Add all 90 to my watchlist" where every bill is moving, else "Add the 27
  // still moving to my watchlist"; nothing where no moving bill is left to add. {xs: the bills it adds, label} or null.
  function addMoving(rows) {
    const mv = rows.filter(isMoving), xs = mv.filter((x) => !(`${x.session}:${x.num}` in readWatch(x.st)));
    if (!xs.length) return null;
    return { xs, label: mv.length === rows.length ? `Add all ${xs.length} to my watchlist` : `Add the ${xs.length} still moving to my watchlist` };
  }

  // ---- The groups (2026-12-06, the owner). Inside every group: bills still moving first, the furthest along at the top;
  // then the laws, newest first; then those that didn't pass (common.js's progress(), parted()). A list its author
  // arranged by hand (order: "author") keeps the author's order inside its sections. ----
  const deskName = (xs) => `Sent to ${[...new Set(xs.map((x) => (x.st === "us" ? "the President" : x.st === "dc" ? "the Mayor" : "the governor")))].sort().reverse().join(" or ")}`;
  // How far along's groups: the moving steps, Became law, Didn't pass (died and vetoed together, died first).
  const STEP_GROUPS = [["desk", ["desk"], deskName], ["both", ["both"], () => "Passed both houses"], ["one", ["one"], () => "Passed one house"],
    ["comm", ["comm"], () => "Not yet through either house"], ["law", ["law"], () => "Became law"], ["no", ["died", "vetoed"], () => "Didn't pass"]];
  // A group's bills by state: Congress first, then the states A to Z, each state's bills in progress order.
  function byStates(xs) {
    const by = new Map();
    for (const x of xs) (by.get(x.st) || by.set(x.st, []).get(x.st)).push(x);
    return [...by.keys()].sort((a, b) => (a === "us" ? -1 : b === "us" ? 1 : stName(a).localeCompare(stName(b)))).map((st) => parted({ name: stName(st), href: `/${st}/`, xs: by.get(st).sort(progress) }));
  }
  // The list's bills in a way's groups: [{name, xs, parts?}].
  function groupsOf(l, rows, way) {
    if (way === "sections") return sectionGroups(l, rows);
    // (State groups by state alone, sections or not: under a list's sections it looked the same as Sections.)
    if (way === "state") return byStates(rows);
    // (Latest action: the newest first in each group, the day of the step the row names, as on Starred.)
    if (way === "latest") return WatchRows.LATEST_GROUPS.map(([k, name]) => ({ name,
      xs: rows.filter((x) => WatchRows.latestGroupOf(x) === k).sort((a, b) => WatchRows.lastOf(b).localeCompare(WatchRows.lastOf(a)) || progress(a, b)) })).filter((g) => g.xs.length);
    return STEP_GROUPS.map(([, steps, name]) => {
      const xs = rows.filter((x) => steps.includes(stepOf(x))).sort(progress);
      return { name: xs.length ? name(xs) : "", xs };
    }).filter((g) => g.xs.length);
  }

  // ---- Folded groups (2026-12-06, the owner): a group's heading folds it to its name and count. Kept per list and sort in
  // this browser: abt:listfold {slug: [section names], "slug|state": [...], "slug|stage": [...]} ([] once every group is
  // open). A sort this browser hasn't folded yet opens with every group closed when it has 3 or more, like a table of
  // contents; fewer stay open. Since 2026-12-16: only on lists of more than 30 bills, and by How far along only the
  // groups whose bills are all done (foldedNow()). ----
  const FOLD_KEY = "abt:listfold";
  const foldKey = (l, way) => (way === "sections" ? l.slug : `${l.slug}|${way}`);
  function foldedNow(l, groups, way) {
    try {
      const kept = (JSON.parse(localStorage.getItem(FOLD_KEY) || "{}") || {})[foldKey(l, way)];
      if (Array.isArray(kept)) return new Set(kept);
    } catch (e) {}
    // (Latest action opens with its groups open: its point is the newest at the top. A list of 30 bills or fewer opens
    // whole, and a longer one by How far along folds only the groups whose bills are all done: 2026-12-16, the owner, on
    // a 24-bill list opening as three closed headings.)
    const named = (groups || []).filter((g) => g.name);
    if (named.length < 3 || way === "latest" || named.reduce((n, g) => n + g.xs.length, 0) <= 30) return new Set();
    if (way === "stage") return new Set(named.filter((g) => !g.xs.some(isMoving)).map((g) => g.name));
    return new Set(named.map((g) => g.name));
  }
  const setFolded = (l, set) => keep(FOLD_KEY, foldKey(l, sortWay(l)), [...set]);
  // The groups folded as the box shows them now.
  const foldedShown = (box) => new Set([...box.querySelectorAll("button[data-fold]")].filter((b) => b.getAttribute("aria-expanded") === "false").map((b) => b.dataset.fold));
  // One heading's button: fold or open its group in place (no redraw: an open bill stays open).
  function foldOne(b, shut) {
    b.setAttribute("aria-expanded", String(!shut));
    const body = b.closest("section")?.querySelector(":scope > .wr-body");
    if (body) body.hidden = shut;
  }
  // "Collapse all" / "Expand all", at the end of the bar, where two groups or more fold.
  function drawFoldAll(box, bar) {
    const bs = [...box.querySelectorAll("button[data-fold]")], el = bar?.querySelector(".wr-bar-top");
    el?.querySelector("[data-foldall]")?.remove();
    if (!el || bs.length < 2) return;
    const anyOpen = bs.some((b) => b.getAttribute("aria-expanded") === "true");
    const html = `<button type="button" class="linkish sb-all" data-foldall="${anyOpen ? "shut" : "open"}">${anyOpen ? "Collapse all" : "Expand all"}</button>`;
    el.insertAdjacentHTML("beforeend", html);
  }
  // A folded group opened (going to it from the column).
  function unfold(l, head, box, bar) {
    const b = head?.querySelector("button[data-fold]");
    if (!b || b.getAttribute("aria-expanded") !== "false") return;
    const set = foldedShown(box);
    set.delete(b.dataset.fold);
    setFolded(l, set);
    foldOne(b, false);
    drawFoldAll(box, bar);
  }

  // The rows' options for onelist.js's draw() in the list's chosen way: its groups, which of them are folded, and the
  // state's name on each row (fullState; none on a list of one state's bills).
  // (only: the rows to draw, when "Only bills still moving" is ticked; onelist.js's draw() leaves the others out.)
  function rowOpt(l, all, way = sortWay(l)) {
    const rows = shownRows(all), cut = rows.length < all.length;
    // (Sections are found from all the bills, each heading placed at its first bill, then emptied of the others: a
    // section whose first bill has ended keeps its own moving bills.)
    const groups = cut && way === "sections" ? sectionGroups(l, all).map((g) => { const xs = g.xs.filter(isMoving); return l.order === "author" ? { ...g, xs } : parted({ name: g.name, xs }); })
      : groupsOf(l, rows, way);
    // (allActs: the last action's words beside its day on every row, a new one too, the same on both pages; 2026-12-09.)
    return { via: l.slug || "", only: cut ? isMoving : undefined, allActs: true, fullState: true, oneState: l.state !== "all", byState: way === "state", groupBy: "deadline", groups, folded: foldedNow(l, groups, way) };
  }
  // A click on the bar or the bills: a fold, Collapse all, or a sort. ctx: {l, box (the bills), bar, redraw(), count
  // (the visit counter's prefix: "list", "your-bills/list")}. True when it was one.
  function click(e, ctx) {
    const { l, box, bar } = ctx;
    // (A heading whose name is a link, State: a click on it outside the link folds it too.)
    const f = e.target.closest("button[data-fold]") || (!e.target.closest("a") && e.target.closest("h2.wr-sec-a")?.querySelector("button[data-fold]")) || null;
    if (f && box.contains(f)) {
      const set = foldedShown(box), shut = f.getAttribute("aria-expanded") === "true";
      if (shut) set.add(f.dataset.fold); else set.delete(f.dataset.fold);
      setFolded(l, set);
      foldOne(f, shut);
      drawFoldAll(box, bar);
      return true;
    }
    const all = e.target.closest("button[data-foldall]");
    if (all && bar?.contains(all)) {
      const shut = all.dataset.foldall === "shut", set = foldedShown(box);
      for (const b of box.querySelectorAll("button[data-fold]")) { foldOne(b, shut); if (shut) set.add(b.dataset.fold); else set.delete(b.dataset.fold); }
      setFolded(l, set);
      countUse(`${ctx.count}/${shut ? "collapsed" : "expanded"} all`);
      drawFoldAll(box, bar);
      bar.querySelector("[data-foldall]")?.focus();
      return true;
    }
    const mv = e.target.closest("input[data-moving]");
    if (mv && bar?.contains(mv)) {
      setMoving(mv.checked);
      countUse(`${ctx.count}/only moving ${mv.checked ? "on" : "off"}`);
      ctx.redraw();
      bar.querySelector("[data-moving]")?.focus();
      return true;
    }
    return false;
  }
  // Sort by chosen (its menu's change event). True when it was one.
  function change(e, ctx) {
    const s = e.target.closest?.("select[data-sort]");
    if (!s || !ctx.bar?.contains(s)) return false;
    if (s.value !== sortWay(ctx.l)) {
      setSortWay(ctx.l, s.value);
      countUse(`${ctx.count}/sorted by ${s.value}`);
      ctx.redraw();
      ctx.bar.querySelector("select[data-sort]")?.focus();
    }
    return true;
  }
  return { introHtml, introClick, factsHtml, sortWay, sortBarHtml, addMoving, heading, what, groupsOf, rowOpt, drawFoldAll, unfold, click, change };
})();
