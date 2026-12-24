// Following an issue (2026-12-01, the owner): "Follow this issue in [place]" beside each issue page's title
// (/issues/<id>/), and the Issues tab on Your bills (/your-bills/#issues), which lists, for each issue followed, the bills
// new on it since it was last opened there, then any of its bills that became law since (always: laws are few and are the
// news people most want; no setting, and no "Not for me": the list empties itself each time it's looked at).
// build_site.sh puts this file in Your bills and the front page; issues_site.py in each issue page (with
// lists_pages/issuefollow.css, which Your bills has too: the place checklist).
// Kept in this browser, like the watchlist, under abt:issuefollows (abt:follows is the shared lists followed from /list/,
// keyed by slug: a different thing):
//   {<issue id>: {name, st ("" for every state, a state's code or "us" for one place, or a list of codes for several:
//                 2026-12-14, the owner), since (day followed), seen (day last looked), known: [keys "st:session:num" on
//                 the issue then], laws: [those of them that were law]}}
// (One place stays a string, so a follow made before lists still reads the same; places() reads all three.)
// "New" is newly on the issue: a key not in `known` (a bill introduced since, a bill amended into the issue, or one a
// state's late download brought in), not a date, so nothing is missed when a download runs late.
// Data: /issues/<id>/recent.json (issues_site.py's write_recent()): {st: [[session, number, introduced, became law, last
// action, stage, where in a long "What it does" in parts it matched when known: "offset|words", and the passage that
// matched where the title doesn't name the issue]]}, the
// bills of each state's current and next sessions; the rows Your bills draws come from the status pieces (onelist.js).
const IssueFollow = (() => {
  const KEY = "abt:issuefollows";
  const read = () => { try { const o = JSON.parse(localStorage.getItem(KEY) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } };
  const write = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} };
  const day = () => new Date().toISOString().slice(0, 10);
  // A follow's places: [] for every state, else the codes.
  const places = (st) => (Array.isArray(st) ? st.filter((s) => typeof s === "string" && s) : st ? [st] : []);
  // As stored: "" for none (every state), the code for one, the sorted list for several.
  const norm = (list) => { const u = [...new Set(list)].sort(); return !u.length ? "" : u.length === 1 ? u[0] : u; };
  // Its name: "Every state", "New York", "New York, California", "4 states" (with full, all the names, for a title).
  // (Congress last; "places" when Congress is one of them.)
  function label(st, nameOf) {
    const p = places(st).map((s) => [s, nameOf(s)]).sort((a, b) => (a[0] === "us") - (b[0] === "us") || a[1].localeCompare(b[1]));
    const full = p.map((x) => x[1]).join(", ");
    return { short: !p.length ? "Every state" : p.length <= 2 ? full : `${p.length} ${p.some((x) => x[0] === "us") ? "places" : "states"}`, full };
  }
  // The issue's bills in the follow's scope: [{st, session, num, key, first, law, lawDay, last, stage, at, why}].
  function current(data, st) {
    const out = [], only = new Set(places(st));
    for (const [s, rows] of Object.entries(data || {})) {
      if (only.size && !only.has(s)) continue;
      for (const [session, num, first, law, last, stage, at, why] of rows) out.push({ st: s, session, num, key: `${s}:${session}:${num}`, first, law: !!law, lawDay: typeof law === "string" ? law : "", last: last || "", stage, at: at || "", why: why || "" });
    }
    return out;
  }
  // How many bills each place has on the issue now (its current and next sessions): {st: n}.
  const counts = (data) => Object.fromEntries(Object.entries(data || {}).map(([s, rows]) => [s, rows.length]));
  const CACHE = {};
  const recent = (id) => (CACHE[id] ||= fetch(`/issues/${id}/recent.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  // What's new on a followed issue: {fresh (bills new on it), laws (bills that became law since), all (how many there are
  // now), bills (all of them: Your bills lists them in place)}, or null when the file can't be read.
  async function news(id) {
    const f = read()[id], data = f && (await recent(id));
    if (!data) return null;
    // (Followed while the file couldn't be read: what's there now is where it starts.)
    if (!Array.isArray(f.known)) { await see(id); const now = current(data, f.st); return { fresh: [], laws: [], all: now.length, bills: now }; }
    const now = current(data, f.st), known = new Set(f.known), laws = new Set(f.laws || []);
    return { fresh: now.filter((b) => !known.has(b.key)), laws: now.filter((b) => known.has(b.key) && b.law && !laws.has(b.key)), all: now.length, bills: now };
  }
  // Looked at: everything there now is known (unless the file can't be read: then nothing changes).
  async function see(id) {
    const data = await recent(id), o = read(), f = o[id];
    if (!f || !data) return;
    const now = current(data, f.st);
    o[id] = { ...f, seen: day(), known: now.map((b) => b.key), laws: now.filter((b) => b.law).map((b) => b.key) };
    write(o);
  }
  // Follows it: what's there now is known.
  async function follow(id, name, st) {
    const o = read(), had = o[id];
    o[id] = { name, st: norm(places(st)), since: had?.since || day(), seen: day(), known: null, laws: [] };
    write(o);
    // (Which issue, for the readership page's Issues table: every way of following comes here. As memberfollow.js's
    // followed-person/<st>/<slug>, 2026-12-20.)
    if (!had) try { window.countUse?.(`followed-issue/${id}`); } catch (e) {}
    await see(id);
  }
  // Other places for a follow: the bills already in the places added are known (not news), and what was new in the places
  // kept stays new.
  async function place(id, st) {
    const data = await recent(id), o = read(), f = o[id];
    if (!f) return;
    const was = new Set(places(f.st)), next = norm(places(st));
    if (!data || !Array.isArray(f.known)) { o[id] = { ...f, st: next }; write(o); if (data) await see(id); return; }
    const added = current(data, next).filter((b) => was.size && !was.has(b.st));
    o[id] = { ...f, st: next, known: [...new Set([...f.known, ...added.map((b) => b.key)])], laws: [...new Set([...(f.laws || []), ...added.filter((b) => b.law).map((b) => b.key)])] };
    write(o);
  }
  function unfollow(id) { const o = read(); delete o[id]; write(o); }

  // ---- The place checklist (2026-12-14, the owner: a follow can cover several states): "Every state", then each place
  // with its bills on the issue now. Drawn in place under what opened it; each tick applies at once (pick()). Its styles:
  // issuefollow.css's .ipk.
  const escH = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // list: [[code, name]] in the order shown; n: {code: bills} (or null while recent.json loads).
  function pickerHtml(st, list, n) {
    const on = new Set(places(st));
    const row = ([v, t]) => `<label><input type="checkbox" value="${escH(v)}"${on.has(v) ? " checked" : ""}><span>${escH(t)}</span>${n && n[v] ? `<small>${n[v]}</small>` : ""}</label>`;
    return `<label class="ipk-all"><input type="checkbox" value=""${on.size ? "" : " checked"}><span>Every state</span></label>`
      + `<div class="ipk-list">${list.map(row).join("")}</div>`
      + `<p class="ipk-foot"><span class="ipk-key">${n ? "Numbers: bills in current sessions" : ""}</span><button type="button" class="ipk-done">Done</button></p>`;
  }
  // A box ticked or unticked: the boxes made consistent (Every state, or the places; never none), and the follow's st.
  function pick(box, input) {
    const all = box.querySelector('.ipk-all input'), each = [...box.querySelectorAll(".ipk-list input")];
    if (input === all) { all.checked = true; each.forEach((x) => { x.checked = false; }); return ""; }
    const chosen = each.filter((x) => x.checked).map((x) => x.value);
    all.checked = !chosen.length;
    return norm(chosen);
  }
  return { KEY, read, follow, place, unfollow, news, see, recent, counts, places, label, pickerHtml, pick };
})();

// ---- On an issue page: "Follow this issue in [New Jersey ▾]" beside the title (its styles: issuefollow.css) ----
(() => {
  const box = document.getElementById("ifollow");
  if (!box) return;
  const id = box.dataset.issue, name = box.dataset.name;
  const count = (what) => { try { countUse(what); } catch (e) {} };
  // The places on the issue's map (the tiles of states on the site), Congress when the issue has its bills.
  // (A state's own page, /issues/<id>/<st>/, has no map to read: every place's name is in #idata's data-names, and the
  // page's place, data-st, is where to follow it.)
  const own = box.dataset.st || "";
  let places = [...document.querySelectorAll(".tiles a[data-st]")].map((a) => [a.dataset.st, a.dataset.name]);
  if (own) { try { places = Object.entries(JSON.parse(document.getElementById("idata")?.dataset.names || "{}")).filter(([st]) => st !== "us"); } catch (e) {} }
  places.sort((a, b) => a[1].localeCompare(b[1]));
  const congress = !!document.getElementById("us") || own === "us";
  if (congress) places.push(["us", "Congress"]);
  const nameOf = (st) => places.find((p) => p[0] === st)?.[1] || st.toUpperCase();
  // Where to follow it, before following: the places picked here, else the page's own state, the state picked on the map,
  // else every state. (Not the state last visited: 2026-12-14, the owner found "in New York" already chosen on the
  // national page without having picked it, which read as if the page were New York's alone.)
  let chosen = null, open = false, n = null;
  // (2026-12-14, the owner: the box and the list's "in" menu said different places. They are one choice now: the list's
  // place is where it would be followed, and one place picked here shows that place's bills below.)
  const stsel = document.getElementById("stsel");
  const guess = () => (chosen !== null ? chosen : own || stsel?.value || "");
  const where = () => { const f = IssueFollow.read()[id]; return f ? f.st : guess(); };
  function draw() {
    const f = IssueFollow.read()[id], st = where(), lab = IssueFollow.label(st, nameOf);
    const short = lab.short === "Every state" ? "every state" : lab.short;
    // (data-all: a page for every state, the National Popular Vote compact's, follows it everywhere, with no place menu.)
    if (box.dataset.all !== undefined) {
      box.innerHTML = `<button type="button" class="fb" aria-pressed="${!!f}">${f ? "✓ Following" : "Follow this issue"}</button>`
        + `<p class="where"${f ? "" : ' style="visibility:hidden"'}>New bills show in <a href="/your-bills/#issues">Your bills</a></p>`;
      return;
    }
    box.innerHTML = `<button type="button" class="fb" aria-pressed="${!!f}">${f ? "✓ Following" : "Follow this issue"}</button>`
      + `<span class="in">in <button type="button" class="ipl" aria-expanded="${open}" aria-controls="ipk-page"${lab.full.includes(",") ? ` title="${lab.full.replace(/"/g, "&quot;")}"` : ""}>${short}</button></span>`
      + `<div class="ipk pop" id="ipk-page" role="group" aria-label="Where to follow it"${open ? "" : " hidden"}>${open ? IssueFollow.pickerHtml(st, places, n) : ""}</div>`
      // (The line's room is kept before following, so the page doesn't move when it appears.)
      + `<p class="where"${f ? "" : ' style="visibility:hidden"'}>New bills show in <a href="/your-bills/#issues">Your bills</a></p>`;
  }
  async function toggle(on) {
    open = on;
    draw();
    if (on && !n) { n = IssueFollow.counts(await IssueFollow.recent(id)); if (open) draw(); }
    if (on) box.querySelector(".ipk input:checked")?.focus();
    else box.querySelector(".ipl")?.focus();
  }
  box.addEventListener("click", async (e) => {
    if (e.target.closest(".ipl")) { toggle(!open); return; }
    if (e.target.closest(".ipk-done")) { toggle(false); return; }
    const b = e.target.closest("button.fb");
    if (!b) return;
    if (IssueFollow.read()[id]) { IssueFollow.unfollow(id); count("issue/unfollowed"); }
    else { const st = guess(), k = IssueFollow.places(st).length; await IssueFollow.follow(id, name, st); count(`issue/followed/${!k ? "every state" : k === 1 ? "one place" : "several places"}`); }
    draw();
    if (e.detail === 0) box.querySelector("button.fb").focus();   // (from the keyboard: the button is drawn anew)
  });
  box.addEventListener("change", async (e) => {
    const input = e.target.closest(".ipk input");
    if (!input) return;
    const st = IssueFollow.pick(box.querySelector(".ipk"), input), lab = IssueFollow.label(st, nameOf);
    // (The words on the button change at once; the list stays as it is, so the box ticked keeps its focus.)
    const pl = box.querySelector(".ipl");
    pl.textContent = lab.short === "Every state" ? "every state" : lab.short;
    if (lab.full.includes(",")) pl.title = lab.full; else pl.removeAttribute("title");
    if (IssueFollow.read()[id]) { await IssueFollow.place(id, st); count("issue/places changed"); }   // (what's there now in the places added is known)
    else chosen = st;
    // (Every state, or one place the list can show: the list below follows.)
    const ps = IssueFollow.places(st);
    if (!own && stsel && ps.length <= 1 && [...stsel.options].some((o) => o.value === (ps[0] || ""))) {
      stsel.value = ps[0] || "";
      stsel.dispatchEvent(new Event("change"));
    }
  });
  // Closed by Escape or a click elsewhere.
  box.addEventListener("keydown", (e) => { if (e.key === "Escape" && open) { e.preventDefault(); toggle(false); } });
  document.addEventListener("click", (e) => { if (open && e.target.isConnected && !box.contains(e.target)) { open = false; draw(); } });
  // Picking a place on the map or in the list's "in" menu changes where it would be followed (not a follow already made).
  const fromList = () => setTimeout(() => { if (!IssueFollow.read()[id] && !open) { chosen = null; draw(); } }, 0);
  document.querySelector(".tiles")?.addEventListener("click", fromList);
  stsel?.addEventListener("change", fromList);
  // Followed or unfollowed in another tab.
  addEventListener("storage", (e) => { if (e.key === IssueFollow.KEY) draw(); });
  draw();
  // Beside the title when it fits there, else flush left under it ("under", issuefollow.css).
  const h1 = document.querySelector(".titlerow h1");
  const place = () => {
    if (!h1) return;
    box.classList.remove("under");
    box.classList.toggle("under", box.getBoundingClientRect().top > h1.getBoundingClientRect().top + h1.offsetHeight / 2);
  };
  place();
  addEventListener("resize", place);
})();
