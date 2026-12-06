// Named lists from any bill row (public site only): a small list button beside every bill's star, for everyone, opens a
// menu of the lists made in this browser, checked where the bill is on them, and "New list…", which asks for a name and
// makes the list with the bill on it, right there (the list editor, /lists/edit/, does the rest). Shared by
// the states' pages (build_data.py puts it in each public page), the front page and the list editor (build_site.sh), so
// the list format and the saving rules live in one place. One global name, NamedLists.
// The lists are common.js's NAMED: localStorage "abt:lists" = {slug: {slug, editKey, title, group, intro, notes, bills
// (codes "nj:2026:A1234", "-" in front to oppose, "+" to support, nothing for no side, in the list's order), sides (1: the
// signs mean that; lists from before 2026-12-06 wrote support with no sign and are rewritten so when read: upgrade()),
// sections ([{title, first}]: a heading before the bill `first`), order ("author": arranged by hand), saved (the signature last saved), savedAt, updated}}.
// A change is kept in this browser at once and sent to the lists Worker a few seconds later, at least 10 seconds after the
// list's last save (the Worker refuses saves closer together); a save not sent yet goes out the next time a page with this
// script opens.
window.NamedLists = (() => {
  const KEY = "abt:lists", MAX = 500, GAP = 10500;
  const CROSS = /^([-+]?)([a-z]{2}):(\d{4}):([A-Z]{1,7}\d{1,6})$/;
  let API = "";
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // A list from before 2026-12-06 (no `sides`) wrote support with no sign: support where the list showed sides (a group's
  // list, or one with a bill opposed), else no side (common.js's sideOf()). Rewritten here with "+" for support, so it is
  // saved in the new form the next time it's sent.
  function upgrade(l) {
    if (!l || typeof l !== "object" || l.sides || !Array.isArray(l.bills)) return l;
    const sup = !!l.group || l.bills.some((c) => String(c).startsWith("-"));
    l.bills = l.bills.map((c) => (sup && /^[a-z]/.test(c) ? "+" + c : c));
    l.sides = 1;
    return l;
  }
  function read() {
    try {
      const o = JSON.parse(localStorage.getItem(KEY) || "{}");
      if (!o || typeof o !== "object" || Array.isArray(o)) return {};
      for (const l of Object.values(o)) upgrade(l);
      return o;
    } catch (e) { return {}; }
  }
  function write(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} }
  const bare = (c) => c.replace(/^[-+]/, "");
  // What the Worker keeps, and its signature (the editor's too). Headings only before bills still on the list, one each.
  function payload(l) {
    const bills = (l.bills || []).filter((c) => CROSS.test(c)).slice(0, MAX);
    const keep = new Set(bills.map(bare)), notes = {};
    if (l.group) for (const [k, v] of Object.entries(l.notes || {})) if (keep.has(k) && String(v).trim()) notes[k] = String(v).trim();
    const at = new Set(), sections = [];
    for (const s of Array.isArray(l.sections) ? l.sections : []) {
      const title = String(s?.title || "").trim().replace(/\s+/g, " ");
      if (title && keep.has(s.first) && !at.has(s.first)) { at.add(s.first); sections.push({ title, first: s.first }); }
    }
    return { state: "all", sides: 1, title: (l.title || "").trim(), bills, intro: l.group ? (l.intro || "").trim() : "", notes, sections, order: l.order === "author" ? "author" : "" };
  }
  const sig = (p) => JSON.stringify([p.title, p.bills, p.intro, p.notes, p.sections, p.order || ""]);
  // A bill's code: state, session, number without its version letter.
  const code = (st, session, num) => `${st}:${session}:${String(num).replace(/(\d)[A-Z]$/, "$1")}`;
  // A bill taken off a list (at index i, before it's spliced out): a heading on it moves to the next bill, unless that one
  // has its own heading or there is none (then the heading goes too).
  function unhead(l, i) {
    const c = bare(l.bills[i] || ""), next = l.bills[i + 1] && bare(l.bills[i + 1]);
    const ss = Array.isArray(l.sections) ? l.sections : [], s = ss.find((x) => x.first === c);
    if (!s) return;
    if (next && !ss.some((x) => x.first === next)) s.first = next; else l.sections = ss.filter((x) => x !== s);
  }
  // The order the person gave their lists (made here or followed) by dragging them on Your bills: localStorage
  // "abt:yourbills:order" = [slug, ...]. Everywhere lists are named (Your bills' column, this menu, a state's "Your lists
  // with ... bills" line) they come in this order; a list not placed yet comes after, in the order given.
  const ORDER = "abt:yourbills:order";
  function order() { try { const a = JSON.parse(localStorage.getItem(ORDER) || "[]"); return Array.isArray(a) ? a.filter((x) => typeof x === "string") : []; } catch (e) { return []; } }
  function setOrder(slugs) { try { localStorage.setItem(ORDER, JSON.stringify(slugs)); } catch (e) {} }
  function ordered(slugs) {
    const at = new Map(order().map((s, i) => [s, i])), pos = (s, i) => (at.has(s) ? at.get(s) : 1e6 + i);
    return slugs.map((s, i) => [s, pos(s, i)]).sort((a, b) => a[1] - b[1]).map((x) => x[0]);
  }
  // The lists this browser can change, in the person's order (newest change first among those not placed yet).
  const lists = () => {
    const all = Object.values(read()).filter((l) => l && l.slug && l.editKey && Array.isArray(l.bills))
      .sort((a, b) => String(b.updated || "").localeCompare(String(a.updated || "")));
    const by = new Map(all.map((l) => [l.slug, l]));
    return ordered(all.map((l) => l.slug)).map((s) => by.get(s));
  };
  const onLists = (c) => lists().filter((l) => l.bills.some((x) => bare(x) === c));
  const ready = () => !!API;

  // ---- Saving ----
  const TIMERS = {};
  function schedule(slug, soon = 2500) {
    const l = read()[slug];
    if (!l || !API) return;
    clearTimeout(TIMERS[slug]); delete TIMERS[slug];
    if (sig(payload(l)) === l.saved) return;
    TIMERS[slug] = setTimeout(() => save(slug), Math.max(soon, (l.savedAt || 0) + GAP - Date.now()));
  }
  async function save(slug) {
    delete TIMERS[slug];
    const l = read()[slug];
    if (!l) return;
    const p = payload(l), s = sig(p);
    if (s === l.saved) return;
    let r;
    try {
      r = await fetch(`${API}/lists/${encodeURIComponent(slug)}`, { method: "PUT", headers: { "Content-Type": "application/json", "X-Edit-Key": l.editKey }, body: JSON.stringify(p) });
    } catch (e) { return void setTimeout(() => schedule(slug), 30e3); }
    const all = read(), now = all[slug];
    if (!now) return;
    if (r.ok) { now.saved = s; now.savedAt = Date.now(); write(all); schedule(slug); return; }
    // Saved a moment ago (from another page): again after the gap. Gone (deleted elsewhere): forgotten here.
    if (r.status === 429) { now.savedAt = Date.now(); write(all); return schedule(slug); }
    if (r.status === 404) { delete all[slug]; write(all); return refresh(); }
    setTimeout(() => schedule(slug), 60e3);
  }
  // Leaving with a save waiting: send it now (it stays marked unsaved if the Worker turns it away).
  function flush() {
    for (const slug of Object.keys(TIMERS)) {
      clearTimeout(TIMERS[slug]); delete TIMERS[slug];
      const l = read()[slug];
      if (!l || !API || Date.now() - (l.savedAt || 0) < GAP) continue;
      try { fetch(`${API}/lists/${encodeURIComponent(slug)}`, { method: "PUT", keepalive: true, headers: { "Content-Type": "application/json", "X-Edit-Key": l.editKey }, body: JSON.stringify(payload(l)) }); } catch (e) {}
    }
  }
  // Adds the bill to the list or takes it off; false when the list is full.
  function toggle(slug, c) {
    const all = read(), l = all[slug];
    if (!l) return false;
    const i = l.bills.findIndex((x) => bare(x) === c);
    if (i >= 0) { unhead(l, i); l.bills.splice(i, 1); }
    else if (l.bills.length >= MAX) return false;
    else l.bills.push(c);
    l.updated = new Date().toISOString();
    write(all);
    schedule(slug);
    return true;
  }

  // A bill on a list (c: its code without its sign): its side ("support", "oppose", "none"), or off the list (null); false if it isn't on it.
  function edit(slug, c, stance) {
    const all = read(), l = all[slug];
    if (!l) return false;
    const i = l.bills.findIndex((x) => bare(x) === c);
    if (i < 0) return false;
    if (stance) l.bills[i] = (stance === "oppose" ? "-" : stance === "support" ? "+" : "") + c; else { unhead(l, i); l.bills.splice(i, 1); }
    l.updated = new Date().toISOString();
    write(all);
    schedule(slug);
    refresh(c);
    return true;
  }

  // A bill put back on a list where it was (Undo after Remove, on Your bills): c with "-" in front to oppose, at index i.
  function insert(slug, c, i) {
    const all = read(), l = all[slug];
    if (!l || l.bills.some((x) => bare(x) === bare(c)) || l.bills.length >= MAX) return false;
    l.bills.splice(Math.max(0, Math.min(i, l.bills.length)), 0, c);
    l.updated = new Date().toISOString();
    write(all);
    schedule(slug);
    refresh(bare(c));
    return true;
  }

  // ---- The button and its menu ----
  const ICON = '<svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true" focusable="false"><rect class="nlbg" x="2" y="2.5" width="16" height="15" rx="3"/>'
    + '<path class="nlln" d="M6 7h8M6 10h8M6 13h5"/></svg>';
  // The button's tip and spoken name: "Add to a list", "On one of your lists", "On 2 of your lists".
  const tip = (n) => (n ? `On ${n === 1 ? "one" : n} of your lists` : "Add to a list");
  function label(c, name, n) { return `${tip(n)}: ${name}`; }
  // name: the bill as people read it ("NJ A 1234"), for the button's spoken name.
  function button(c, name) {
    if (!ready() || !CROSS.test(c)) return "";
    const n = onLists(c).length;
    return `<button type="button" class="nlbtn${n ? " on" : ""}" data-nl="${esc(c)}" data-nlname="${esc(name)}" aria-haspopup="true" aria-expanded="false"`
      + ` aria-label="${esc(label(c, name, n))}" title="${tip(n)}">${ICON}</button>`;
  }
  // Every button for a bill (or every bill) shown again with what the lists hold now.
  function refresh(c) {
    for (const b of document.querySelectorAll(c ? `.nlbtn[data-nl="${CSS.escape(c)}"]` : ".nlbtn[data-nl]")) {
      const n = onLists(b.dataset.nl).length;
      b.classList.toggle("on", n > 0);
      b.setAttribute("aria-label", label(b.dataset.nl, b.dataset.nlname, n));
      b.title = tip(n);
    }
  }
  let MENU = null, FROM = null;
  function close(refocus) {
    if (!MENU) return;
    MENU.remove(); MENU = null;
    if (FROM) { FROM.setAttribute("aria-expanded", "false"); if (refocus && FROM.isConnected) FROM.focus(); }
    FROM = null;
  }
  function items() { return [...MENU.querySelectorAll('[role^="menuitem"]')]; }
  function draw(c) {
    const ls = lists();
    MENU.innerHTML = (ls.length ? `<p class="nlhead">Your lists</p>` : "") + ls.map((l) => {
      const on = l.bills.some((x) => bare(x) === c);
      return `<button type="button" role="menuitemcheckbox" aria-checked="${on}" data-nlslug="${esc(l.slug)}" tabindex="-1"><span class="nlck" aria-hidden="true">${on ? "✓" : ""}</span><span class="nlt">${esc((l.title || "").trim() || "Untitled list")}</span><span class="nln">${l.bills.length}</span></button>`;
    }).join("") + `<button type="button" role="menuitem" tabindex="-1" class="nlnew${ls.length ? "" : " first"}" data-nlnew>New list…</button>`;
  }
  // "New list…": a name, then the list is made with the bill on it (as the editor makes one: POST /lists).
  function ask() {
    const it = MENU.querySelector("[data-nlnew]");
    if (!it) return;
    const f = document.createElement("form");
    f.className = "nlform" + (it.classList.contains("first") ? " first" : "");
    f.innerHTML = `<input type="text" maxlength="100" placeholder="Name the list" aria-label="New list's name" autocomplete="off"><button type="submit">Make</button><p class="nlmsg" role="status"></p>`;
    it.replaceWith(f);
    f.querySelector("input").focus();
    place();
  }
  async function make(f) {
    const title = f.querySelector("input").value.trim().replace(/\s+/g, " "), c = FROM?.dataset.nl, msg = f.querySelector(".nlmsg");
    if (!title) return void f.querySelector("input").focus();
    if (!c || f.dataset.busy) return;
    f.dataset.busy = "1"; msg.textContent = "Making the list…";
    const l = { title, group: "", intro: "", notes: {}, bills: [c], sides: 1, sections: [] }, p = payload(l);
    try {
      const r = await fetch(`${API}/lists`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(p) });
      const body = await r.json().catch(() => ({}));
      if (!r.ok || !body.slug) throw new Error(body.error || "The list couldn't be made. Try again in a moment.");
      const all = read(), now = new Date().toISOString();
      all[body.slug] = { ...l, slug: body.slug, editKey: body.editKey, group: body.group || "", saved: sig(p), savedAt: Date.now(), updated: now };
      write(all);
      try { window.countUse?.("lists/new list from a bill row"); } catch (e) {}
      refresh(c);
      if (MENU && FROM?.dataset.nl === c) { draw(c); place(); MENU.querySelector(`[data-nlslug="${CSS.escape(body.slug)}"]`)?.focus(); }
    } catch (e) {
      delete f.dataset.busy;
      msg.textContent = e.message || "The list couldn't be made.";
    }
  }
  function place() {
    const r = FROM.getBoundingClientRect(), w = MENU.offsetWidth, h = MENU.offsetHeight, vw = document.documentElement.clientWidth;
    // (Under the button, opening toward the middle of the page: rightward from a row's left edge, leftward from its right.)
    let x = Math.min(Math.max(8, r.left + r.width / 2 < vw / 2 ? r.left : r.right - w), vw - w - 8), y = r.bottom + 4;
    if (y + h > innerHeight - 8 && r.top - h - 4 > 8) y = r.top - h - 4;
    MENU.style.left = `${Math.max(8, x)}px`; MENU.style.top = `${Math.max(8, y)}px`;
  }
  function open(btn) {
    close(false);
    FROM = btn;
    MENU = document.createElement("div");
    MENU.className = "nlmenu"; MENU.setAttribute("role", "menu"); MENU.setAttribute("aria-label", `Lists for ${btn.dataset.nlname}`);
    draw(btn.dataset.nl);
    document.body.appendChild(MENU);
    place();
    btn.setAttribute("aria-expanded", "true");
    items()[0]?.focus();
  }
  function onClick(e) {
    const btn = e.target.closest?.(".nlbtn[data-nl]");
    if (btn) { e.preventDefault(); e.stopPropagation(); return MENU && FROM === btn ? close(true) : open(btn); }
    if (!MENU) return;
    if (e.target.closest?.("[data-nlnew]") && MENU.contains(e.target)) { e.preventDefault(); return ask(); }
    const it = e.target.closest?.("[data-nlslug]");
    if (it && MENU.contains(it)) {
      const c = FROM.dataset.nl;
      if (!toggle(it.dataset.nlslug, c)) return;
      const on = it.getAttribute("aria-checked") !== "true";
      it.setAttribute("aria-checked", String(on));
      it.querySelector(".nlck").textContent = on ? "✓" : "";
      const l = read()[it.dataset.nlslug];
      it.querySelector(".nln").textContent = l ? l.bills.length : "";
      refresh(c);
      return;
    }
    if (!MENU.contains(e.target)) close(false);
  }
  function onKey(e) {
    if (!MENU) return;
    const all = items(), i = all.indexOf(document.activeElement);
    if (e.key === "Escape") { e.preventDefault(); close(true); }
    else if (e.target.closest?.(".nlform")) { if (e.key === "ArrowUp" && e.target.tagName === "INPUT") { e.preventDefault(); all[all.length - 1]?.focus(); } }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); all[(i + (e.key === "ArrowDown" ? 1 : all.length - 1)) % all.length]?.focus(); }
    else if (e.key === "Home" || e.key === "End") { e.preventDefault(); all[e.key === "Home" ? 0 : all.length - 1]?.focus(); }
    else if (e.key === "Tab") close(false);
  }
  const STYLE = `.nlbtn { appearance: none; border: 0; background: none; padding: 2px; margin: 0; width: 26px; height: 26px; border-radius: 5px;
  color: var(--ink-2); cursor: pointer; display: inline-grid; place-items: center; line-height: 1; vertical-align: middle; }
.nlbtn svg .nlbg { fill: none; stroke: currentColor; stroke-width: 1.6; }
.nlbtn svg .nlln { fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linecap: round; }
.nlbtn.on { color: var(--navy); }
/* (On a list: a teal outline with a light teal fill, quieter than the gold star.) */
.nlbtn.on svg .nlbg { fill: color-mix(in srgb, currentColor 22%, transparent); }
.nlbtn:hover { color: var(--navy); background: var(--paper); }
.nlbtn:focus-visible { outline: 3px solid var(--hover, var(--focus, #3a6fd8)); outline-offset: 0; }
.nlmenu { position: fixed; z-index: 50; min-width: 200px; max-width: min(320px, calc(100vw - 16px)); max-height: min(360px, calc(100vh - 16px)); overflow-y: auto;
  background: var(--sheet); color: var(--ink); border: 1px solid var(--rule); border-radius: 8px; box-shadow: 0 6px 24px rgba(20, 33, 61, .18); padding: 4px 0; font: 14px/1.35 var(--body); }
.nlmenu .nlhead { margin: 0; padding: 6px 12px 4px; font-size: 12px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--ink-2); }
.nlmenu > button { display: grid; grid-template-columns: 16px minmax(0, 1fr) auto; gap: 8px; align-items: baseline; width: 100%; padding: 7px 12px;
  border: 0; background: none; color: var(--ink); font: inherit; text-align: left; text-decoration: none; cursor: pointer; }
.nlmenu > .nlnew, .nlmenu > .nlform { display: block; padding-left: 36px; color: var(--navy); font-weight: 600; border-top: 1px solid var(--rule); margin-top: 4px; }
.nlmenu > .nlnew.first, .nlmenu > .nlform.first { border-top: 0; margin-top: 0; }
.nlmenu > button:hover, .nlmenu > button:focus-visible { background: var(--paper); outline: none; }
.nlmenu .nlform { display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 12px; }
.nlmenu .nlform input { flex: 1 1 140px; min-width: 0; font: 14px var(--body); color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 5px; padding: 6px 8px; }
.nlmenu .nlform button { font: 600 14px var(--body); color: var(--sheet); background: var(--navy); border: 0; border-radius: 5px; padding: 6px 12px; cursor: pointer; }
.nlmenu .nlform .nlmsg { flex-basis: 100%; margin: 0; font: 400 12.5px/1.35 var(--body); color: var(--ink-2); }
.nlmenu .nlform .nlmsg:empty { display: none; }
.nlmenu .nlck { color: var(--navy); font-weight: 700; }
.nlmenu .nlt { overflow-wrap: anywhere; }
.nlmenu .nln { color: var(--ink-2); font-size: 12.5px; font-variant-numeric: tabular-nums; }`;
  let WIRED = false;
  // api: the lists Worker's address. Unsaved lists from an earlier page go out now.
  function setApi(api) {
    API = String(api || "").replace(/\/$/, "");
    if (API) for (const l of lists()) if (sig(payload(l)) !== l.saved) schedule(l.slug, 4000);
  }
  function wire() {
    if (WIRED) return;
    WIRED = true;
    const st = document.createElement("style");
    st.textContent = STYLE;
    document.head.appendChild(st);
    document.addEventListener("click", onClick, true);
    document.addEventListener("keydown", onKey);
    document.addEventListener("submit", (e) => { const f = e.target.closest?.(".nlform"); if (f && MENU?.contains(f)) { e.preventDefault(); make(f); } }, true);
    addEventListener("resize", () => close(false));
    addEventListener("scroll", (e) => { if (MENU && !MENU.contains(e.target)) close(false); }, true);
    addEventListener("pagehide", flush);
    // Another tab changed the lists.
    addEventListener("storage", (e) => { if (e.key === KEY) refresh(); });
  }
  return { setApi, wire, ready, button, refresh, code, payload, sig, upgrade, read, write, lists, edit, insert, ORDER, order, setOrder, ordered };
})();
