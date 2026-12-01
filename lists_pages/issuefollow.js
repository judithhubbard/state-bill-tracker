// Following an issue (MOCK, 2026-12-01; not merged): "Follow this issue" on each issue page (/issues/<id>/), and the
// Following tab on Your bills (/your-bills/), which lists, for each issue followed, the bills new on it since it was last
// looked at there. Kept in this browser, like the watchlist, under abt:issuefollows (abt:follows is the lists followed
// from /list/: a different thing, keyed by list slug):
//   {<issue id>: {name, st ("" for everywhere, else a state's code or "us"), since (day followed), seen (day last looked),
//                 known: [keys "st:session:num" on the issue then, this year's bills], laws: [those of them that were law]}}
// "New" is newly on the issue: a key not in `known` (a bill introduced since, a bill amended into the issue, or one a
// state's late download brought in), not a date, so nothing is missed when a download runs late. A bill that became law
// since is shown too, in its own short group: laws are few and are the news people most want.
// Data: /issues/<id>/bills.json ({st: [rows]}, issues_site.py's panel_row()): [shown number, title, why, stage, link,
// kind, number for the star, session, last action's day, party, [first year, last year], law year, status words, part].
const IssueFollow = (() => {
  const KEY = "abt:issuefollows";
  const read = () => { try { const o = JSON.parse(localStorage.getItem(KEY) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } };
  const write = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} };
  const day = () => new Date().toISOString().slice(0, 10);
  const YEAR = new Date().getFullYear();
  // This year's bills on the issue, in the follow's scope (each with a star number: bills with a page on this site).
  function current(data, st) {
    const out = [];
    for (const [s, rows] of Object.entries(data || {})) {
      if (st && s !== st) continue;
      for (const r of rows) if (r[6] && r[10] && r[10][1] >= YEAR) out.push({ st: s, session: r[7], num: r[6], stage: r[3], key: `${s}:${r[7]}:${r[6]}`, row: r });
    }
    return out;
  }
  const CACHE = {};
  const bills = (id) => (CACHE[id] ||= fetch(`/issues/${id}/bills.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  // What's new on a followed issue: {fresh (bills new on it), laws (bills that became law since), all (this year's count)}.
  async function news(id) {
    const f = read()[id];
    if (!f) return null;
    const now = current(await bills(id), f.st), known = new Set(f.known || []), laws = new Set(f.laws || []);
    return { fresh: now.filter((b) => !known.has(b.key)), laws: now.filter((b) => known.has(b.key) && b.stage === 5 && !laws.has(b.key)), all: now.length };
  }
  // Looked at: everything there now is known.
  async function see(id) {
    const o = read(), f = o[id];
    if (!f) return;
    const now = current(await bills(id), f.st);
    o[id] = { ...f, seen: day(), known: now.map((b) => b.key), laws: now.filter((b) => b.stage === 5).map((b) => b.key) };
    write(o);
  }
  async function follow(id, name, st) {
    const o = read(), had = o[id];
    o[id] = { name, st: st || "", since: had?.since || day(), seen: day(), known: [], laws: [] };
    write(o);
    await see(id);
  }
  function unfollow(id) { const o = read(); delete o[id]; write(o); }
  return { KEY, read, write, follow, unfollow, news, see, current, bills };
})();

// ---- On an issue page: "Follow this issue in [everywhere ▾]" beside the title ----
(() => {
  const box = document.getElementById("ifollow");
  if (!box) return;
  const id = box.dataset.issue, name = box.dataset.name;
  const css = document.createElement("style");
  css.textContent = `
.titlerow { display: flex; align-items: baseline; justify-content: space-between; gap: 8px 24px; flex-wrap: wrap; }
.titlerow h1 { margin-bottom: 10px; }
#ifollow { display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: 6px 8px; font-size: 15px; color: var(--ink-2); }
#ifollow .fb { font: 600 15px/1 var(--body); color: var(--navy); background: var(--sheet); border: 1.5px solid var(--navy); border-radius: 999px; padding: 8px 16px; cursor: pointer; }
#ifollow .fb:hover { background: var(--navy); color: var(--sheet); }
#ifollow .fb[aria-pressed="true"] { background: var(--navy); color: var(--sheet); }
#ifollow .fb[aria-pressed="true"]:hover { background: var(--sheet); color: var(--navy); }
#ifollow .in { white-space: nowrap; }
#ifollow select { font: 600 15px/1.2 var(--body); color: var(--ink); background: transparent; border: 0; border-bottom: 1.5px dotted var(--ink-2); padding: 2px 2px; cursor: pointer; max-width: 12em; }
#ifollow .where { flex-basis: 100%; text-align: right; font-size: 13.5px; margin: 0; }
@media (max-width: 640px) { .titlerow { display: block; } #ifollow { margin: 0 0 16px; justify-content: flex-start; } #ifollow .where { text-align: left; } }`;
  document.head.append(css);
  // The places on the issue's map (the tiles of states on the site) and Congress.
  const places = [...document.querySelectorAll(".tiles a[data-st]")].map((a) => [a.dataset.st, a.dataset.name]).sort((a, b) => a[1].localeCompare(b[1]));
  const nameOf = (st) => (st === "us" ? "Congress" : (places.find((p) => p[0] === st) || [st, st.toUpperCase()])[1]);
  // Where to follow it, before following: the state picked on the map, else the state last visited, else everywhere.
  let last = "";
  try { last = localStorage.getItem("abt:laststate") || ""; } catch (e) {}
  const guess = () => (typeof pinned === "string" && pinned) || (places.some((p) => p[0] === last) ? last : "");
  function draw() {
    const f = IssueFollow.read()[id], st = f ? f.st : guess();
    const opts = [["", "every state"], ["us", "Congress"], ...places].map(([v, t]) => `<option value="${v}"${v === st ? " selected" : ""}>${t}</option>`).join("");
    box.innerHTML = `<button type="button" class="fb" aria-pressed="${!!f}">${f ? "✓ Following" : "Follow this issue"}</button>`
      + `<span class="in">in <select aria-label="Where to follow it">${opts}</select></span>`
      // (The line's room is kept before following, so the page doesn't move when it appears.)
      + `<p class="where"${f ? "" : ' style="visibility:hidden"'}>New bills show in <a href="/your-bills/#following">Your bills</a></p>`;
  }
  box.addEventListener("click", async (e) => {
    const b = e.target.closest("button.fb");
    if (!b) return;
    if (IssueFollow.read()[id]) IssueFollow.unfollow(id);
    else await IssueFollow.follow(id, name, box.querySelector("select").value);
    draw();
  });
  box.addEventListener("change", async (e) => {
    if (!e.target.matches("select")) return;
    const f = IssueFollow.read()[id];
    if (f) await IssueFollow.follow(id, name, e.target.value);   // (a new place: what's there now is known)
  });
  // Picking a state on the map changes where it would be followed (not a follow already made).
  document.querySelector(".tiles")?.addEventListener("click", () => setTimeout(() => { if (!IssueFollow.read()[id]) draw(); }, 0));
  draw();
})();
