// A shared list as both pages show it (2026-12-08, the owner: a list inside Your bills should look and work the same as its
// own page, /list/<slug>): its top (title, introduction, "A list by ... · 61 bills · updated Dec 8"), Sort by (Sections ·
// State · How far along · Coming up, kept per list), groups that fold to their headings with "Collapse all", and the order
// inside each group. list.html and yourbills.html (its lists' tabs) both draw a list with this, after common.js (stepOf(),
// progress(), parted(), sectionGroups()) and onelist.js; build_site.sh puts it inside both pages. Each page keeps its own
// actions (Follow on the list's page; Unfollow, news and Edit on Your bills).
const ListView = (() => {
  // ---- The top ----
  // The introduction: whole when short; a long one (more than one paragraph, or over INTRO_MAX characters) shows the start
  // of its first paragraph and "More", which shows it all, then "Less" (2026-12-08, the owner: a collapsed "About this
  // list" took nearly as much room as a one-sentence introduction). The page answers data-intro with introClick().
  const INTRO_MAX = 280;
  function introHtml(slug, text, open) {
    const t = String(text || "").trim();
    if (!t) return "";
    const ps = t.split(/\n\s*\n/);
    if (ps.length === 1 && t.length <= INTRO_MAX) return paras(t);
    const btn = (more) => ` <button type="button" class="linkish" data-intro="${esc(slug)}" data-open="${more ? 1 : 0}" aria-expanded="${!more}">${more ? "More" : "Less"}</button>`;
    if (open) return paras(t).replace(/<\/p>$/, `${btn(false)}</p>`);
    // (The first paragraph, cut at a word to about 200 characters.)
    const first = ps[0].trim().replace(/\s+/g, " "), n = Math.round(INTRO_MAX * 0.72);
    const cut = first.length > n ? first.slice(0, n).replace(/\s+\S*$/, "").replace(/[\s,;:.–—-]+$/, "") : first;
    return `<p>${esc(cut)}&hellip;${btn(true)}</p>`;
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

  // ---- Sort by (2026-12-06, the owner): Sections (the author's headings, the first choice when the list has them) · State
  // · How far along · Coming up (the watchlist's groups). Kept per list in this browser, the same on both pages:
  // abt:listsort {slug: way}. ----
  const SORT_KEY = "abt:listsort";
  const hasSections = (l) => Array.isArray(l?.sections) && l.sections.some((s) => s && s.title);
  const ways = (l) => [...(hasSections(l) ? [["sections", "Sections"]] : []), ...(l.state === "all" ? [["state", "State"]] : []), ["stage", "How far along"], ["due", "Coming up"]];
  // (The kept choices, the last 200 lists, newest last.)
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
    let v = "";
    try { v = (JSON.parse(localStorage.getItem(SORT_KEY) || "{}") || {})[l.slug] || ""; } catch (e) {}
    return ways(l).some(([k]) => k === v) ? v : hasSections(l) ? "sections" : "due";
  }
  const setSortWay = (l, v) => keep(SORT_KEY, l.slug, v);
  // What the groups are called, for the column's heading and "Jump to a …".
  const heading = (way) => ({ sections: "Sections", state: "States", stage: "Stages", due: "Coming up" })[way] || "";
  const what = (way) => ({ sections: "section", state: "state" })[way] || "group";
  // The bar: "Sort by: Sections · State · How far along · Coming up" (n: the bills; none for one bill), then `extra` (Your
  // bills' Edit). "Collapse all" is added by drawFoldAll() once the bills are drawn.
  const sortBarHtml = (l, n, extra = "") => (n > 1 || extra ? `<div class="wr-bar-top">${n > 1 ? `<span class="wr-gby" role="group" aria-label="Sort by"><span class="sb-l">Sort by: </span>${ways(l).map(([k, w]) => `<button type="button" class="linkish" data-sort="${k}" aria-pressed="${sortWay(l) === k}">${w}</button>`).join('<span class="wr-dot" aria-hidden="true">·</span>')}</span>` : ""}${extra}</div>` : "");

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
    return [...by.keys()].sort((a, b) => (a === "us" ? -1 : b === "us" ? 1 : stName(a).localeCompare(stName(b)))).map((st) => parted({ name: stName(st), xs: by.get(st).sort(progress) }));
  }
  // The list's bills in a way's groups: [{name, xs, parts?}] (Coming up: none, the watchlist's own groups).
  function groupsOf(l, rows, way) {
    if (way === "sections") return sectionGroups(l, rows);
    // (State groups by state alone, sections or not: under a list's sections it looked the same as Sections.)
    if (way === "state") return byStates(rows);
    if (way !== "stage") return null;
    return STEP_GROUPS.map(([, steps, name]) => {
      const xs = rows.filter((x) => steps.includes(stepOf(x))).sort(progress);
      return { name: xs.length ? name(xs) : "", xs };
    }).filter((g) => g.xs.length);
  }

  // ---- Folded groups (2026-12-06, the owner): a group's heading folds it to its name and count. Kept per list and sort in
  // this browser: abt:listfold {slug: [section names], "slug|state": [...], "slug|stage": [...]} ([] once every group is
  // open). A sort this browser hasn't folded yet opens with every group closed when it has 3 or more, like a table of
  // contents; fewer stay open. (Coming up is one list by date: no folds.) ----
  const FOLD_KEY = "abt:listfold";
  const foldKey = (l, way) => (way === "sections" ? l.slug : `${l.slug}|${way}`);
  function foldedNow(l, groups, way) {
    try {
      const kept = (JSON.parse(localStorage.getItem(FOLD_KEY) || "{}") || {})[foldKey(l, way)];
      if (Array.isArray(kept)) return new Set(kept);
    } catch (e) {}
    const named = (groups || []).filter((g) => g.name);
    return new Set(named.length >= 3 ? named.map((g) => g.name) : []);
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
    const before = el.querySelector(":scope > .wr-edit");
    if (before) before.insertAdjacentHTML("beforebegin", html); else el.insertAdjacentHTML("beforeend", html);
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
  function rowOpt(l, rows, way = sortWay(l)) {
    const groups = groupsOf(l, rows, way);
    return { fullState: true, oneState: l.state !== "all", byState: way === "state", groupBy: "deadline", groups: groups || undefined, folded: groups ? foldedNow(l, groups, way) : undefined };
  }
  // A click on the bar or the bills: a fold, Collapse all, or a sort. ctx: {l, box (the bills), bar, redraw(), count
  // (the visit counter's prefix: "list", "your-bills/list")}. True when it was one.
  function click(e, ctx) {
    const { l, box, bar } = ctx;
    const f = e.target.closest("button[data-fold]");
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
    const s = e.target.closest("button[data-sort]");
    if (s && bar?.contains(s)) {
      if (s.getAttribute("aria-pressed") !== "true") {
        setSortWay(l, s.dataset.sort);
        countUse(`${ctx.count}/sorted by ${s.dataset.sort}`);
        ctx.redraw();
        bar.querySelector(`[data-sort="${CSS.escape(s.dataset.sort)}"]`)?.focus();
      }
      return true;
    }
    return false;
  }
  return { introHtml, introClick, factsHtml, sortWay, sortBarHtml, heading, what, groupsOf, rowOpt, drawFoldAll, unfold, click };
})();
