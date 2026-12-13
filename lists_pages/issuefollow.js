// Following an issue (2026-12-01, the owner): "Follow this issue in [place]" beside each issue page's title
// (/issues/<id>/), and the Issues tab on Your bills (/your-bills/#issues), which lists, for each issue followed, the bills
// new on it since it was last opened there, then any of its bills that became law since (always: laws are few and are the
// news people most want; no setting, and no "Not for me": the list empties itself each time it's looked at).
// build_site.sh puts this file in Your bills; issues_site.py in each issue page (with lists_pages/issuefollow.css).
// Kept in this browser, like the watchlist, under abt:issuefollows (abt:follows is the shared lists followed from /list/,
// keyed by slug: a different thing):
//   {<issue id>: {name, st ("" for every state, else a state's code or "us"), since (day followed), seen (day last
//                 looked), known: [keys "st:session:num" on the issue then], laws: [those of them that were law]}}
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
  // The issue's bills in the follow's scope: [{st, session, num, key, first, law, lawDay, last, stage, at, why}].
  function current(data, st) {
    const out = [];
    for (const [s, rows] of Object.entries(data || {})) {
      if (st && s !== st) continue;
      for (const [session, num, first, law, last, stage, at, why] of rows) out.push({ st: s, session, num, key: `${s}:${session}:${num}`, first, law: !!law, lawDay: typeof law === "string" ? law : "", last: last || "", stage, at: at || "", why: why || "" });
    }
    return out;
  }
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
  // Follows it, or moves it to another place: what's there now is known.
  async function follow(id, name, st) {
    const o = read(), had = o[id];
    o[id] = { name, st: st || "", since: had?.since || day(), seen: day(), known: null, laws: [] };
    write(o);
    await see(id);
  }
  function unfollow(id) { const o = read(); delete o[id]; write(o); }
  return { KEY, read, follow, unfollow, news, see };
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
  // Where to follow it, before following: the page's own state, the state picked on the map, else the state last
  // visited, else every state.
  let last = "";
  try { last = localStorage.getItem("abt:laststate") || ""; } catch (e) {}
  const guess = () => own || (typeof pinned === "string" && pinned) || (places.some((p) => p[0] === last) ? last : "");
  function draw() {
    const f = IssueFollow.read()[id], st = f ? f.st : guess();
    const opts = [["", "every state"], ...(congress ? [["us", "Congress"]] : []), ...places].map(([v, t]) => `<option value="${v}"${v === st ? " selected" : ""}>${t}</option>`).join("");
    box.innerHTML = `<button type="button" class="fb" aria-pressed="${!!f}">${f ? "✓ Following" : "Follow this issue"}</button>`
      + `<span class="in">in <select aria-label="Where to follow it">${opts}</select></span>`
      // (The line's room is kept before following, so the page doesn't move when it appears.)
      + `<p class="where"${f ? "" : ' style="visibility:hidden"'}>New bills show in <a href="/your-bills/#issues">Your bills</a></p>`;
  }
  box.addEventListener("click", async (e) => {
    const b = e.target.closest("button.fb");
    if (!b) return;
    if (IssueFollow.read()[id]) { IssueFollow.unfollow(id); count("issue/unfollowed"); }
    else { await IssueFollow.follow(id, name, box.querySelector("select").value); count(`issue/followed/${box.querySelector("select").value ? "one place" : "every state"}`); }
    draw();
    if (e.detail === 0) box.querySelector("button.fb").focus();   // (from the keyboard: the button is drawn anew)
  });
  box.addEventListener("change", async (e) => {
    if (!e.target.matches("select")) return;
    if (IssueFollow.read()[id]) await IssueFollow.follow(id, name, e.target.value);   // (a new place: what's there now is known)
  });
  // Picking a state on the map changes where it would be followed (not a follow already made).
  document.querySelector(".tiles")?.addEventListener("click", () => setTimeout(() => { if (!IssueFollow.read()[id]) draw(); }, 0));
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
