// One year in an issue page's All years view (2026-12-05, the owner: one page per issue, not a page per year, to stay
// under Cloudflare Pages' 20,000 files). Put inside each issue page by issues_site.py, after the page's own script
// (apply()) and before issueviews.js. The year is in the address, #all-2025 (#all: every year), so Back and Forward step
// through the years chosen; the old addresses, /issues/<id>/2025.html, come here through _redirects (build_site.sh).
// Each bill row carries its years (data-a: introduced, last year alive, year it became law or 0), so one year's bills,
// counts and map are the ones issues_site.py's year_view() gives that year; #iyears holds the rest (year_data(): the
// states that met, those with no data here, titles-only years, the table's sessions, the notes, the key's words).
// Without scripts the page shows every year.
const IY = (() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const el = $("#iyears");
  if (!el) return null;
  let D;
  try { D = JSON.parse(el.textContent); } catch (e) { return null; }
  let NAMES = {};
  try { NAMES = JSON.parse($("#idata").dataset.names || "{}"); } catch (e) {}
  const TITLE = document.title, sel = $("#yearSel");
  const rows = $$("#v-all section.st li[data-stage]");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // The parts a year changes, as All years drew them (saved before the first change, put back for every year).
  let saved = null;
  const parts = () => [$(".tiles"), $("#legend .mk"), $("#ylab"), $("#wPre"), $("#ynotes"), $("#thB"), $("#thY"), $("#tnote"), $("#tsess"),
    $("details.table tbody"), ...$$("#v-all section.st h3 .fl"), ...rows.map((li) => li.querySelector(".stg"))].filter(Boolean);
  function restore() {
    if (!saved) saved = parts().map((n) => [n, n.innerHTML]);
    else for (const [n, h] of saved) n.innerHTML = h;
    const wl = $("#wLaws");
    if (wl) wl.hidden = false;
  }
  let cur = "all", ytitle = TITLE;
  const fromHash = () => { const m = /^#all-(\d{4})/.exec(location.hash); return m && D.y[m[1]] ? m[1] : "all"; };
  // Shows a year ("all": every year); false when it's already shown.
  function set(y) {
    if (y === cur) return false;
    cur = y;
    restore();
    YSEL = y;
    if (sel) sel.value = y;
    if (y === "all") {
      for (const li of rows) { delete li.dataset.out; if (li.dataset.l0 !== undefined) li.dataset.l = li.dataset.l0; }
      UPCOMING = false;
      YIN = `since ${sel?.options[sel.options.length - 1]?.value || "2015"}`;
      document.title = ytitle = TITLE;
      return true;
    }
    const Y = +y, d = D.y[y], up = !!d.up, has = {};
    UPCOMING = up;
    YIN = `in ${y}`;
    document.title = ytitle = `${D.name}: bills in every state, ${y} · State Bill Tracker`;
    // The bills: those alive that year or that became law in it (year_view()).
    for (const li of rows) {
      const [intro, last, law] = (li.dataset.a || "0 0 0").split(" ").map(Number);
      if (li.dataset.l0 === undefined) li.dataset.l0 = li.dataset.l;
      const passed = law === Y;
      if (!(passed || (intro <= Y && Y <= last))) { li.dataset.out = "1"; continue; }
      delete li.dataset.out;
      li.dataset.l = passed ? "1" : "0";
      has[li.dataset.st] = 1;
      // (A law from another year says which: "Became law in 2026", unless its chapter number after it says the year,
      // "Became law · Chapter 412, 2026": only the status words (.sw beside a number) change.)
      const s = li.querySelector(".stg"), t = s && (s.querySelector(".sw") || s), chn = s?.querySelector(".chn");
      if (t && li.dataset.stage === "5" && law && !(chn && chn.textContent.includes(String(law)))) {
        const base = t.textContent.replace(new RegExp(` in ${law}$`), "");
        t.textContent = passed ? base : `${base} in ${law}`;
      }
    }
    // The map: a state with no bills that year whose legislature didn't meet, or has no data here, or (next year) hasn't
    // prefiled any, as a plain tile (tile_map()).
    const states = Object.keys(NAMES).filter((st) => st !== "us");
    const quiet = states.filter((st) => !d.open.includes(st) && !has[st]), nd = d.nd || [];
    for (const a of $$(".tiles a[data-st]")) {
      const st = a.dataset.st;
      if (d.open.includes(st) || has[st]) continue;
      const gap = !up && nd.includes(st), code = st.toUpperCase(), name = a.dataset.name;
      const label = up ? `${name}: no bills filed yet for ${y}` : gap ? `${name}: no data on this site for ${y}` : `${name}: no regular session in ${y}`;
      a.outerHTML = `<span class="off ${gap ? "nodata" : "wait"}" style="${esc(a.getAttribute("style") || "")}" title="${esc(label)}" aria-label="${esc(`${code}, ${label}`)}">${code}</span>`;
    }
    const gaps = quiet.filter((st) => !up && nd.includes(st)), nosession = quiet.filter((st) => !nd.includes(st));
    const K = D.keys, mk = $("#legend .mk");
    if (mk) mk.innerHTML = K.base + (up ? "" : K.law) + (up && quiet.length ? K.up : "") + (!up && nosession.length ? K.wait : "")
      + (gaps.length ? K.nd : "") + (D.unbuilt ? K.off : "");
    // The counts line and the notes under it.
    if ($("#ylab")) $("#ylab").textContent = `In ${y}`;
    if ($("#wPre")) $("#wPre").textContent = up ? " prefiled" : "";
    if ($("#wLaws")) $("#wLaws").hidden = up;
    const gapNames = gaps.map((st) => NAMES[st] || st).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
    const notes = [up ? D.upn : "", gapNames.length ? `No data on this site for ${y}${D.thin.includes(Y) ? "" : " (the legislature met; this site&rsquo;s data for it begins later)"}: ${esc(gapNames.join(", "))}.` : "", d.ln || ""];
    if ($("#ynotes")) $("#ynotes").innerHTML = notes.filter(Boolean).map((x) => `<p class="note">${x}</p>`).join("");
    // The table: that year's sessions and their bill totals; a state with only titles that year marked.
    if ($("#thB")) $("#thB").textContent = up ? "Prefiled" : "Bills";
    if ($("#thY")) $("#thY").textContent = "Session";
    if ($("#tnote")) $("#tnote").innerHTML = D.tnote;
    if ($("#tsess")) $("#tsess").textContent = "session";
    const T = d.t || [];
    for (const tr of $$("details.table tr[data-st]")) {
      const st = tr.dataset.st, [label, total] = d.s[st] || ["", 0], td = tr.querySelectorAll("td.n");
      if (td[3]) td[3].textContent = total ? total.toLocaleString("en-US") : "";
      const ss = tr.querySelector("td.sess");
      if (ss) ss.textContent = label;
      if (T.includes(st)) tr.querySelector(".fl").innerHTML = `&nbsp;${D.lflag}`;
    }
    for (const h of $$("#v-all section.st h3[id]")) if (T.includes(h.id)) h.querySelector(".fl").innerHTML = D.lflag;
    return true;
  }
  // A state after the year (#all-2025-ca: the front page's map) scrolls to its bills, as the year's own page did.
  const toState = () => {
    const m = /^#all-\d{4}-([a-z]{2})$/.exec(location.hash), h = m && document.getElementById(m[1]);
    const go = () => h.scrollIntoView({ block: "start" });
    if (h) { if (document.readyState === "loading") addEventListener("DOMContentLoaded", go); else setTimeout(go, 0); }
  };
  // The address's year when the page opens, and on Back, Forward or the menu (which sets the address).
  if (set(fromHash())) apply();
  toState();
  addEventListener("hashchange", () => { if (set(fromHash())) apply(); toState(); });
  addEventListener("pageshow", () => { if (sel) sel.value = cur; });
  return { title: () => ytitle, year: () => cur };
})();
