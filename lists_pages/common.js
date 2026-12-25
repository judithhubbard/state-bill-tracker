// Shared by /your-bills/, /list/ and the list editor (lists_pages/; build_site.sh puts it inside each page, after
// billfacts.js and status.js, which hold the starred bills in this browser and where each bill is, as on the front page).
// Shared lists live in the lists Worker (lists_worker/): a list across states writes each bill "nj:2026:A1234" ("-" in
// front: opposed).
const LISTS_API = (document.querySelector('meta[name="lists-api"]')?.content || "").replace(/\/$/, "");
const SUPPORT = document.querySelector('meta[name="support"]')?.content || "";
const NAMES = { al: "Alabama", ak: "Alaska", az: "Arizona", ar: "Arkansas", ca: "California", co: "Colorado", ct: "Connecticut",
  dc: "District of Columbia", de: "Delaware", fl: "Florida", ga: "Georgia", hi: "Hawaii", id: "Idaho", il: "Illinois", in: "Indiana", ia: "Iowa",
  ks: "Kansas", ky: "Kentucky", la: "Louisiana", me: "Maine", md: "Maryland", ma: "Massachusetts", mi: "Michigan",
  mn: "Minnesota", ms: "Mississippi", mo: "Missouri", mt: "Montana", ne: "Nebraska", nv: "Nevada", nh: "New Hampshire",
  nj: "New Jersey", nm: "New Mexico", ny: "New York", nc: "North Carolina", nd: "North Dakota", oh: "Ohio", ok: "Oklahoma",
  or: "Oregon", pa: "Pennsylvania", ri: "Rhode Island", sc: "South Carolina", sd: "South Dakota", tn: "Tennessee",
  tx: "Texas", ut: "Utah", vt: "Vermont", va: "Virginia", wa: "Washington", wv: "West Virginia", wi: "Wisconsin", wy: "Wyoming",
  us: "Congress", nyc: "New York City", chi: "Chicago", sea: "Seattle", mke: "Milwaukee" };
const stName = (st) => NAMES[st] || st.toUpperCase();
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const $ = (id) => document.getElementById(id);
// Visit counting (GoatCounter, once the site is launched): anonymous events by name, never which bills or lists.
function countUse(name, tries = 0) {
  if (window.goatcounter?.count) { try { window.goatcounter.count({ path: name, title: name, event: true }); } catch (e) {} return; }
  if (document.querySelector("script[data-goatcounter]") && tries < 6) setTimeout(() => countUse(name, tries + 1), 2000);
}
// An ⓘ whose explanation shows on hover or focus (a tap focuses it on a phone): common.css's .info.
const infoTip = (text) => `<span class="info" tabindex="0" role="note" aria-label="${String(text).replace(/"/g, "&quot;")}"><span aria-hidden="true">i</span><span class="info-t" aria-hidden="true">${String(text).replace(/</g, "&lt;")}</span></span>`;
// The same with links in it (html is markup; the ⓘ stays open while a link in it has focus). "wide": the explanation spans
// its positioned parent, not centred on the ⓘ, so it can't run off a phone's screen.
const infoTipHtml = (html, cls = "") => `<span class="info${cls ? ` ${cls}` : ""}" tabindex="0" role="note" aria-label="${esc(html.replace(/<[^>]+>/g, "").replace(/&rsquo;/g, "’").replace(/&ldquo;/g, "“").replace(/&rdquo;/g, "”"))}"><span aria-hidden="true">i</span><span class="info-t">${html}</span></span>`;
// Words that explain themselves (2026-11-28, the owner: no ⓘ): html is the words (escaped), text the explanation;
// textHtml, when given, is the explanation as markup (with links: it stays open while a link in it has focus).
const infoTerm = (html, text, cls = "", textHtml = "") => `<span class="iterm${cls ? ` ${cls}` : ""}" tabindex="0" aria-description="${esc(text)}">${html}<span class="info-t" aria-hidden="${textHtml ? "false" : "true"}">${textHtml || esc(text)}</span></span>`;
const COUNTED = new Set();
function countOnce(name) { if (!COUNTED.has(name)) { COUNTED.add(name); countUse(name); } }

// ---- Watchlists in this browser ----
// Every starred bill in this browser: [{st, session, num, entry}].
function allStarred() {
  const out = [];
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const m = (localStorage.key(i) || "").match(/^abt:([a-z]{2,3}):watch$/);
      if (!m) continue;
      const st = m[1];
      if (!NAMES[st]) continue;
      for (const [k, v] of Object.entries(readWatch(st))) {
        const [session, num] = k.split(":");
        if (/^\d{4}$/.test(session) && num) out.push({ st, session: +session, num, entry: entryOf(v) });
      }
    }
  } catch (e) {}
  return out;
}
// A bill in a list across states: "nj:2026:A1234"; "-" in front means oppose, "+" support (lists with `sides`, below).
const CROSS_RE = /^([-+]?)([a-z]{2,3}):(\d{4}):([A-Z]{1,7}\d{1,11})$/;
const crossKey = (st, session, num) => `${st}:${session}:${baseNum(num)}`;
// A bill's side on a list (2026-12-06, the owner: no side unless the list's author chose one). Lists saved since then
// carry `sides: 1` and write "+" for support, "-" for oppose, nothing for no side. Older lists wrote support with no
// sign; they read as they showed before: support on a group's list or one with a bill opposed, else no side.
const oldSupport = (l) => !l.sides && (!!l.group || (l.bills || []).some((b) => String(b).startsWith("-")));
const sideOf = (l, sign) => (sign === "-" ? "oppose" : sign === "+" || (!sign && oldSupport(l)) ? "support" : null);
// One code's bill (its stance from its sign alone: listBills() reads it as its list says).
function parseCross(code) {
  const m = CROSS_RE.exec(code);
  return m ? { st: m[2], session: +m[3], num: m[4], stance: m[1] === "-" ? "oppose" : m[1] === "+" ? "support" : null, sign: m[1], key: `${m[2]}:${m[3]}:${m[4]}` } : null;
}
// A list's bills in one shape, whether the list is one state's ({state, session, bills: ["A1234"]}) or across states.
function listBills(l) {
  if (l.state === "all") return l.bills.map((c) => parseCross(c)).filter(Boolean).map((b) => ({ ...b, stance: sideOf(l, b.sign) }));
  return l.bills.map((b) => {
    const m = /^([-+]?)(.+)$/.exec(b);
    return { st: l.state, session: l.session, num: m[2], stance: sideOf(l, m[1]), key: `${l.state}:${l.session}:${m[2]}` };
  });
}
// Support and oppose are shown when they tell something: on a list that states sides (every list saved since 2026-12-06,
// where a bill without one shows none), an older group's list, or a list that opposes any bill.
const showStance = (l) => !!l.sides || oldSupport(l);
// The side a bill brings into this browser's watchlist from a list ("Add all to my watchlist", another device's list): only
// one the list states, "-" oppose, or "+" support on a list with sides; an older list's support with no sign was its
// editor's default, not a choice, so it brings none (2026-12-06).
const explicitSide = (l, x) => (x.stance === "oppose" ? "oppose" : l.sides && x.stance === "support" ? "support" : null);
// A list's section headings (2026-12-06): [{title, first}], each placed before the bill `first` (a key, no sign). The
// list's bills (with .key) under their headings, in the list's order: [{title, xs}]; bills before the first heading come
// first, with title "".
function sectionsOf(l, xs) {
  const heads = new Map((Array.isArray(l.sections) ? l.sections : []).filter((s) => s && s.first).map((s) => [s.first, String(s.title || "")]));
  const out = [];
  for (const x of xs) {
    // (x.heads: entries just before it that joined another row, the same bill; onelist.js's merge().)
    const at = [x.key, ...(x.heads || [])].find((k) => heads.has(k));
    if (at || !out.length) out.push({ title: heads.get(at) || "", xs: [] });
    out[out.length - 1].xs.push(x);
  }
  return out;
}
// ---- The order inside a shared list's groups (list.html's, since 2026-12-08 here too: Your bills draws a list's
// sections the same way). Bills still moving first, the furthest along at the top; then the laws, newest first; then those
// that didn't pass (died, then vetoed), newest first. ----
const VETOED = (x) => x.stage >= 6 || /^Vetoed/i.test(x.label || "");
const ENDED = (x) => !x.found || x.gone || x.lapsed || VETOED(x) || ((x.group === "done" || x.group === "idle" || x.out) && x.stage !== 5);
function stepOf(x) {
  if (x.found && x.stage === 5) return "law";
  if (ENDED(x)) return VETOED(x) ? "vetoed" : "died";
  return x.stage === 4 ? "desk" : x.stage === 3 ? "both" : x.stage === 2 ? "one" : "comm";
}
const STEPS = ["desk", "both", "one", "comm", "law", "died", "vetoed"];
const newest = (a, b) => String(b.last || "").localeCompare(String(a.last || ""));
const progress = (a, b) => STEPS.indexOf(stepOf(a)) - STEPS.indexOf(stepOf(b)) || newest(a, b);
// Small labels inside a group whose bills are of two kinds or more, in the order's three kinds (2026-12-06, the owner):
// "Still moving · 3", "Became law · 2", "Didn't pass · 1" (died, ran out of time, vetoed or voted down: one honest name).
const KINDS = [["Still moving", ["desk", "both", "one", "comm"]], ["Became law", ["law"]], ["Didn't pass", ["died", "vetoed"]]];
function parted(g) {
  const parts = KINDS.map(([label, steps]) => ({ label, xs: g.xs.filter((x) => steps.includes(stepOf(x))) })).filter((p) => p.xs.length);
  return parts.length > 1 ? { ...g, parts } : g;
}
// A list's sections as Sort by's groups draw them ([{name, xs, parts?}]): the author's order where they arranged the
// bills by hand (order: "author"), else the order above, with the small grey labels.
const sectionGroups = (l, rows) => sectionsOf(l, rows).map((s) => (l.order === "author" ? { name: s.title, xs: s.xs } : parted({ name: s.title, xs: [...s.xs].sort(progress) })));
const noteOf = (l, b) => [b, ...(b.twins || [])].map((x) => (l.notes || {})[l.state === "all" ? x.key : x.num]).find(Boolean) || "";

// ---- Where each bill is (status.js) ----
statusIndex();  // at once: the pages preload it
// The status files cut long titles short (about 140 characters): mark the cut.
const cut = (t) => (t.length >= 120 && !/[.!?)"”']$/.test(t) ? t.replace(/[\s,;:]+$/, "") + "…" : t);
// One bill's status: {found, full, title, stage, last, action, label, href, page} (href: its card on the state's page;
// page: the session's page, where /list/ opens a bill's card from).
async function lookUp(st, session, num) {
  const s = await statusOf(st, session, num);
  const lead = s ? (s.bills[num] ? num : s.alias?.[num]) : null, b = lead && s.bills[lead];
  if (!b) return { found: false, full: num, title: `${session} session`, href: `/${st}/` };
  const { full, title, stage, last, action, label, later } = rowOf(b), page = s.page && s.page !== "./" ? s.page : "";
  // (Filed again, the status row's later version: [session, number, its session's label ("2027–28"), its page], as
  // onelist.js's x.later; the list editor's "Switch to the new bill".)
  let again = null;
  if (later && +later[0] > +session) {
    const ix = (await statusIndex())?.[st]?.[later[0]], lp = ix?.p;
    again = [+later[0], later[1], ix?.y || String(later[0]), `/${st}/${lp && lp !== "./" ? lp : ""}`, later[2] || ""];
  }
  return { found: true, full, title: cut(title), stage, last, action, label, later: again, href: `/${st}/${page}#${full}`, page: `/${st}/${page}` };
}
const THIS_YEAR = new Date().getFullYear();
// A bill its state's data doesn't have (the state's page shows the rest, embed.js): number, title, where it is, a link to
// the state's page. x: lookUp()'s answer plus {st, session, stance, note, star (the star's HTML), seen (data-seen value)}.
function billRow(x) {
  const yr = x.session < THIS_YEAR - 1 || x.session > THIS_YEAR ? ` <small>(${x.session})</small>` : "";
  // (Not in the session's bills: said plainly, with the legislature's own page for it when onelist.js found one (ext);
  // no link to the state's page, where it isn't either. 2026-12-05, the owner.)
  if (!x.found) {
    const ext = x.ext ? ` <a href="${esc(x.ext)}" target="_blank" rel="noopener">${esc(numText(x.st, x.full))} on ${esc(x.ext.replace(/^https?:\/\/(?:www\.)?([^/]+).*$/, "$1"))} ↗</a>` : "";
    return `<li${x.star ? "" : ' class="nostar"'}><span class="num">${esc(numText(x.st, x.full))}${yr}</span>`
      + `<span class="tt">Not found in ${esc(stName(x.st))}'s ${esc(x.sessionLabel || String(x.session))} bills. It may have been renumbered or withdrawn.${ext}</span>`
      + `${x.star || ""}</li>`;
  }
  return `<li${x.star ? "" : ' class="nostar"'}><a href="${esc(x.href)}"${x.seen ? ` data-seen="${esc(x.seen)}"` : ""}>`
    + `<span class="num">${esc(numText(x.st, x.full))}${yr}</span><span class="tt">${esc(x.title)}</span>`
    + (x.note ? `<span class="note">${esc(x.note)}</span>` : "")
    + `<span class="where">${x.stance ? `<span class="stance ${x.stance}">${x.stance === "oppose" ? "Oppose" : "Support"}</span>` : ""}`
    + (x.found ? `${BillFacts.pips(x.stage, BillFacts.oneHouse(x.st), "mini", x.label, x.st, x.full || x.num)}<span class="stg s${BillFacts.shade(x.stage, x.label)}">${esc(x.label)}</span>${x.last ? `<span>${fmtDay(x.last)}</span>` : ""}` : "")
    + `<span class="todo">Open on ${x.st === "us" ? "the Congress page" : `${esc(stName(x.st))}'s page`} ›</span></span></a>${x.star || ""}</li>`;
}

// ---- The lists Worker ----
async function api(path, opts = {}) {
  if (!LISTS_API) throw new Error("Sharing isn't available here.");
  const r = await fetch(LISTS_API + path, { ...opts, headers: { "Content-Type": "application/json", ...(opts.headers || {}) } });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(body.error || `The list service answered ${r.status}.`); e.status = r.status; throw e; }
  return body;
}
// The list made from "Your bills" in this browser: {slug, editKey, title, group, intro, notes, saved (what was last saved)}.
const PUB = "abt:all:published";
function myList() { try { return JSON.parse(localStorage.getItem(PUB) || "null"); } catch (e) { return null; } }
function setMyList(v) { try { v ? localStorage.setItem(PUB, JSON.stringify(v)) : localStorage.removeItem(PUB); } catch (e) {} }
// Lists followed in this browser: {slug: {title, known: [bill keys seen so far], since}}.
const FOLLOWS = "abt:follows";
function readFollows() { try { const o = JSON.parse(localStorage.getItem(FOLLOWS) || "{}"); return o && typeof o === "object" ? o : {}; } catch (e) { return {}; } }
function writeFollows(o) { try { localStorage.setItem(FOLLOWS, JSON.stringify(o)); } catch (e) {} }
// A list's address: /list/<slug>, whose link previews show the list (the site's Function, lists_pages/bill_worker.js's
// listPage(), 2026-12-05); /list/#<slug> (still read) on a copy served without the Function (a local server).
const LIST_PATHS = !/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname) && location.protocol === "https:";
// (by: a group's list's own address, "by/<group>/<short>" (the lists Worker's "by"; 2026-12-08, a mock), where the public
// site forwards /list/<slug> anyway.)
const listPath = (slug, by) => (LIST_PATHS && by ? `/${by}` : `/list/${LIST_PATHS ? "" : "#"}${slug}`);
const listLink = (slug, by) => `${location.origin}${listPath(slug, by)}`;
// The public address shown for a group's short name, even on a local copy.
const siteOrigin = () => (LIST_PATHS ? location.origin : "https://statebilltracker.org");
// Paragraphs from plain text (a group's introduction).
const paras = (t) => String(t || "").split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean).map((p) => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("");

// ---- Sharing a list: the icons and the copy button (/your-bills/ and the list editor) ----
const PHONE = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
const ICONS = {
  email: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Zm1 2.4V17h16V7.4l-8 5.3-8-5.3ZM5.6 7 12 11.2 18.4 7H5.6Z"/></svg>',
  text: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm0 2v11h2v2l2.5-2H20V5H4Zm3 4h10v2H7V9Z"/></svg>',
  facebook: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M24 12.07C24 5.41 18.63 0 12 0S0 5.4 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.04V9.41c0-3.02 1.8-4.7 4.54-4.7 1.31 0 2.68.24 2.68.24v2.97h-1.5c-1.5 0-1.96.93-1.96 1.89v2.26h3.32l-.53 3.5h-2.8V24C19.62 23.1 24 18.1 24 12.07Z"/></svg>',
  x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.65l-5.21-6.82-5.97 6.82H1.68l7.73-8.84L1.25 2.25h6.83l4.71 6.23 5.45-6.23Zm-1.16 17.52h1.83L7.08 4.13H5.12l11.96 15.64Z"/></svg>',
  bluesky: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 10.8C10.9 8.7 7.95 4.75 5.2 2.8 2.57.95 1.56 1.27.9 1.57.14 1.9 0 3.08 0 3.77c0 .69.38 5.65.62 6.48.82 2.74 3.71 3.66 6.38 3.36-3.91.58-7.39 2-2.83 7.08 5.01 5.19 6.87-1.11 7.83-4.31.95 3.2 2.05 9.27 7.73 4.31 4.27-4.31 1.17-6.5-2.74-7.08 2.67.3 5.57-.62 6.38-3.36.25-.83.63-5.79.63-6.48 0-.69-.14-1.86-.9-2.2-.66-.3-1.67-.62-4.3 1.24C16.05 4.75 13.09 8.69 12 10.8Z"/></svg>',
};
function shareIcons(url, title) {
  const u = encodeURIComponent(url), t = encodeURIComponent(title), both = encodeURIComponent(`${title}\n${url}`);
  const links = [["Email", `mailto:?subject=${t}&body=${both}`, "email"]];
  if (PHONE) links.push(["Text message", `sms:?&body=${both}`, "text"]);
  links.push(["Facebook", `https://www.facebook.com/sharer/sharer.php?u=${u}`, "facebook"],
    ["X", `https://x.com/intent/post?text=${t}&url=${u}`, "x"],
    ["Bluesky", `https://bsky.app/intent/compose?text=${encodeURIComponent(`${title} ${url}`)}`, "bluesky"]);
  return `<div class="icons">${links.map(([name, href, icon]) => `<a href="${esc(href)}"${/^https/.test(href) ? ' target="_blank" rel="noopener"' : ""} data-share="${icon}" title="${name}" aria-label="Share by ${name}">${ICONS[icon]}</a>`).join("")}</div>`;
}
// A contribution line after the first share, at most once in 90 days in this browser (the state pages' note shares the date).
function thanksOnce() {
  if (!/^https?:/.test(SUPPORT)) return "";
  try {
    const last = localStorage.getItem("abt:supportnote");
    if (last && Date.now() - +last < 90 * 864e5) return "";
    localStorage.setItem("abt:supportnote", String(Date.now()));
  } catch (e) { return ""; }
  return `Thanks for sharing! State Bill Tracker is free and run by one person. If you can, please <a href="${esc(SUPPORT)}" target="_blank" rel="noopener">chip in</a>.`;
}
// "Share ▾" in a list's summary line: a small menu with Copy link, Preview and the share icons (sharePop()); one open at a
// time, closed by Escape or a click outside it. here: shown on the list's own page (list.html), where Preview would only
// open the page the visitor is on (2026-12-09): left out.
function sharePop(slug, title, by, here) {
  const url = listLink(slug, by);
  return `<span class="spop"><button type="button" class="linkish" data-sharepop aria-expanded="false" aria-haspopup="true">Share ▾</button>`
    + `<span class="spopbox" hidden><span class="row"><button type="button" class="btn" data-copylink="${esc(slug)}"${by ? ` data-by="${esc(by)}"` : ""}>Copy link</button>${here ? "" : `<a href="${esc(listPath(slug, by))}">Preview</a>`}</span>`
    + `${shareIcons(url, title)}</span></span>`;
}
// A shared list's feed (RSS: lists_worker/src/feed.js), for a group's newsletter or Slack (2026-11-25, the owner): one
// labelled line under a list's link, with Copy (data-copyfeed).
const feedLink = (slug) => `${LISTS_API}/lists/${encodeURIComponent(slug)}/feed`;
// Only in the list editor, folded (the owner, 2026-11-25: feeds are specialized; the share boxes stay as they were).
function feedLine(slug) {
  if (!LISTS_API) return "";
  return `<details class="feedline"><summary class="fl-h">Send this list's updates in your newsletter</summary>`
    + `<p>Your list's address for newsletters and Slack. In Mailchimp, Substack or Buttondown, choose “RSS to email” and paste it; Slack's RSS app posts it to a channel. Each time one of the list's bills moves, it adds an item.</p>`
    + `<div class="row"><input type="text" readonly value="${esc(feedLink(slug))}" aria-label="The list's address for newsletters"><button type="button" class="btn" data-copyfeed="${esc(slug)}">Copy</button></div></details>`;
}
function closePops(but) {
  for (const b of document.querySelectorAll("[data-sharepop][aria-expanded=\"true\"]")) if (b !== but) { b.setAttribute("aria-expanded", "false"); b.nextElementSibling.hidden = true; }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest?.("[data-sharepop]");
  if (b) { const on = b.getAttribute("aria-expanded") !== "true"; closePops(b); b.setAttribute("aria-expanded", String(on)); b.nextElementSibling.hidden = !on; return; }
  const c = e.target.closest?.("[data-copylink]");
  if (c) { countUse("list/link copied"); return copy(c, listLink(c.dataset.copylink, c.dataset.by)); }
  const f = e.target.closest?.("[data-copyfeed]");
  if (f) { countUse("list/feed copied"); return copy(f, feedLink(f.dataset.copyfeed)); }
  if (!e.target.closest?.(".spopbox")) closePops();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const open = document.querySelector("[data-sharepop][aria-expanded=\"true\"]");
  if (open) { closePops(); open.focus(); }
});
async function copy(btn, text) {
  try { await navigator.clipboard.writeText(text); (()=>{const w=btn.textContent;btn.textContent="Copied";setTimeout(()=>{btn.textContent=w;},2000);})(); } catch (e) { btn.previousElementSibling?.select?.(); btn.textContent = "Select and copy it"; }
}

// Lists made in this browser with the list editor (/lists/edit/#<slug>), apart from the one "Your bills" shares:
// {slug: {slug, editKey, title, group, intro, notes, bills (codes in the list's order), saved (what was last saved), updated}}.
const NAMED = "abt:lists";
function readNamed() { try { const o = JSON.parse(localStorage.getItem(NAMED) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } }
function writeNamed(o) { try { localStorage.setItem(NAMED, JSON.stringify(o)); } catch (e) {} }
// The edit key this browser holds for a list, if any.
const editKeyFor = (slug) => (myList()?.slug === slug ? myList().editKey : readNamed()[slug]?.editKey || "");

// ---- A list's groups beside its bills (Your bills' column, 2026-12-08; the shared list's page, 2026-12-08): under the
// list's name, its groups as the bills are shown now (its sections, its states, how far along, coming up ...), each with
// its count and a link to it (common.css's .yl-secs); "Jump to …" above the bills narrower than 900px; the group at the
// top of the window marked as the page scrolls. Read from the bills as drawn (watchrows.js: each group a section with its
// heading), so every way of showing them works alike. ----
const SecNav = {
  // The groups drawn in a box of rows: [{title, n, head}], when there are two or more ([] otherwise).
  groups(box) {
    const out = [];
    for (const sec of box ? box.querySelectorAll(":scope > section") : []) {
      const head = sec.querySelector(":scope > h2, :scope > h3");
      if (!head) continue;
      const c = head.cloneNode(true);
      for (const x of c.querySelectorAll(".wr-n, .wr-wl, .wr-secof, .vh, .wr-vh")) x.remove();
      const title = c.textContent.replace(/\s+/g, " ").trim(), count = /(\d+)/.exec(head.querySelector(".wr-n")?.textContent || "");
      if (title) out.push({ title, n: count ? +count[1] : sec.querySelectorAll(".wr-row").length, head });
    }
    return out.length > 1 ? out : [];
  },
  // Same groups, same counts: nothing to draw again.
  sig: (xs) => xs.map((x) => `${x.title}|${x.n}`).join("\n"),
  // (head: what the groups are, "Sections", "States", "Stages", above them: a list's, on its page and on Your bills alike,
  // 2026-12-09, the owner.)
  links: (xs, head = "") => (xs.length ? `<div class="yl-secs" role="none">${head ? `<p class="yl-sh">${esc(head)}</p>` : ""}<div class="yl-secl" role="none">${xs.map((x, i) => `<button type="button" class="yl-sec" data-jump="${i}"><span class="yl-st">${esc(x.title)}</span>${x.n != null ? `<span class="yl-sn">${x.n}</span>` : ""}</button>`).join("")}</div></div>` : ""),
  // The phone's menu, named for what the groups are: "section", "state" or "group".
  options: (xs, what = "section") => (xs.length ? `<option value="">Jump to a ${what}…</option>${xs.map((x, i) => `<option value="${i}">${esc(x.title)}${x.n != null ? ` (${x.n})` : ""}</option>`).join("")}` : ""),
  // A group's heading at the top of the window.
  go(h) { if (h) scrollTo({ top: h.parentElement.getBoundingClientRect().top + scrollY - 4 }); },
  // The last group whose heading has reached the top of the window, marked among the links.
  mark(heads, links) {
    let at = -1;
    heads.forEach((h, i) => { if (h.parentElement.getBoundingClientRect().top <= 24) at = i; });
    for (const b of links) {
      const on = +b.dataset.jump === at;
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    }
  },
};
// ---- "Add all to my watchlist", and taking a list's bills off again (2026-12-08, the owner: an accidental Add all put 98
// bills on her watchlist, with no way back). What the last such step did for a list is kept in this browser for 7 days
// (30 until 2026-12-09, the owner: too long, with no way to put it away; its × forgets it now), so its Undo is offered on the list's page and on its tab in Your bills, after a reload too: abt:bulkwatch (site-wide)
// {slug: {kind: "add" | "off", at: ISO time, entries: {st: {"2025:SB12": the watch entry}}}}. Undo takes off only the
// bills still on the watchlist ("add"), or puts back only those not on it again ("off").
const BulkWatch = (() => {
  const KEY = "abt:bulkwatch", DAYS = 7;
  const wkey = (x) => `${x.session}:${baseNum(x.full || x.num)}`;
  function read() {
    let o = {};
    try { o = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; }
    const old = Date.now() - DAYS * 864e5;
    for (const k of Object.keys(o)) if (!o[k] || !(Date.parse(o[k].at) > old)) delete o[k];
    return o;
  }
  function write(o) { try { Object.keys(o).length ? localStorage.setItem(KEY, JSON.stringify(o)) : localStorage.removeItem(KEY); } catch (e) {} }
  const count = (entries) => Object.values(entries).reduce((n, es) => n + Object.keys(es).length, 0);
  function remember(slug, kind, entries) {
    const o = read();
    if (count(entries)) o[slug] = { kind, at: new Date().toISOString(), entries }; else delete o[slug];
    write(o);
  }
  // Every bill of the list not on the watchlist yet, with the list's own side where it states one (as before: only the
  // side its author chose, 2026-12-06). Answers how many.
  function addAll(l, rows, day) {
    const entries = {};
    for (const x of rows) {
      const w = readWatch(x.st), k = `${x.session}:${x.num}`;
      if (k in w) continue;
      w[k] = { seen: day || new Date().toISOString().slice(0, 10), stance: explicitSide(l, x) };  // (A new star is seen now, 2026-12-18, the owner: a bill just starred showed as news on Your bills, the page it was starred on knowing an older last step.)
      writeWatch(x.st, w);
      (entries[x.st] ||= {})[k] = w[k];
    }
    remember(l.slug, "add", entries);
    return count(entries);
  }
  // The Undo still open for a list: {kind, at, n} (n: the bills an Undo would still change), or null.
  function pending(slug) {
    const o = read(), rec = o[slug];
    if (!rec) return null;
    let n = 0;
    for (const [st, es] of Object.entries(rec.entries || {})) { const w = readWatch(st); for (const k of Object.keys(es)) if ((k in w) === (rec.kind === "add")) n++; }
    if (!n) { delete o[slug]; write(o); return null; }
    return { kind: rec.kind, at: rec.at, n };
  }
  function undo(slug) {
    const o = read(), rec = o[slug];
    if (!rec) return 0;
    let n = 0;
    for (const [st, es] of Object.entries(rec.entries || {})) {
      const w = readWatch(st);
      for (const [k, v] of Object.entries(es)) {
        if (rec.kind === "add" && k in w) { delete w[k]; n++; }
        if (rec.kind === "off" && !(k in w)) { w[k] = v; n++; }
      }
      writeWatch(st, w);
    }
    delete o[slug];
    write(o);
    return n;
  }
  // For an Add all made before it was kept: which of the list's bills on the watchlist could go, and which stay because the
  // reader did something with them. A bill stays when they wrote about it (abt:<st>:log), noted why it matters to them
  // (abt:<st>:why, or a note on the list they shared from that state, abt:<st>:pubtext:<session>), picked a side other
  // than this list's, starred it before sides were kept (an entry that is only a day), or it's on another list they made
  // or follow. Answers {go: [rows], stay: {wrote, noted, side, old, lists}}, each bill counted once, under its first reason.
  function plan(l, rows) {
    const readJ = (k) => { try { return JSON.parse(localStorage.getItem(k) || "null") || {}; } catch (e) { return {}; } };
    const others = new Set(), add = (st, session, num) => others.add(`${st}:${session}:${baseNum(num)}`);
    for (const [slug, n] of Object.entries(readNamed())) {
      if (slug === l.slug || !n) continue;
      for (const c of n.bills || []) { const b = parseCross(String(c).replace(/^~/, "")); if (b) add(b.st, b.session, b.num); }
    }
    for (const [slug, f] of Object.entries(readFollows())) {
      if (slug === l.slug || !f) continue;
      for (const key of f.known || []) { const m = /^([a-z]{2,3}):(\d{4}):([A-Z]{1,7}\d{1,11}[A-Z]?)$/.exec(key); if (m) add(m[1], m[2], m[3]); }
    }
    const go = [], stay = { wrote: 0, noted: 0, side: 0, old: 0, lists: 0 };
    for (const x of rows) {
      const k = wkey(x), v = readWatch(x.st)[k], num = baseNum(x.full || x.num);
      if (v === undefined) continue;
      const pub = readJ(`abt:${x.st}:pubtext:${x.session}`).notes || {};
      const noted = String(readJ(`abt:${x.st}:why`)[k] || pub[num] || "").trim();
      const reason = (readJ(`abt:${x.st}:log`)[k] || []).length ? "wrote" : noted ? "noted" : typeof v === "string" ? "old"
        : ((v && v.stance) || null) !== explicitSide(l, x) ? "side" : others.has(`${x.st}:${x.session}:${num}`) ? "lists" : "";
      if (reason) stay[reason]++; else go.push(x);
    }
    return { go, stay };
  }
  // Takes those bills off, kept so it can be undone. Answers how many.
  function takeOff(l, rows) {
    const entries = {};
    for (const x of rows) {
      const w = readWatch(x.st), k = wkey(x);
      if (!(k in w)) continue;
      (entries[x.st] ||= {})[k] = w[k];
      delete w[k];
      writeWatch(x.st, w);
    }
    remember(l.slug, "off", entries);
    return count(entries);
  }
  // Why the others stay, in words: "2 you wrote about, 7 on your other lists".
  const WHY = { wrote: "you wrote about", noted: "you noted", side: "with your own side", old: "starred long ago", lists: "on your other lists" };
  const stayWords = (stay) => Object.entries(stay).filter(([, n]) => n).map(([k, n]) => `${n} ${WHY[k]}`).join(", ");
  const bills = (n) => `${n} bill${n === 1 ? "" : "s"}`;
  // The line under the list's name: the Undo of what this browser did last, the one-off take-off for an Add all made before
  // this was kept (every bill of the list on the watchlist, nothing to undo), or its confirm step.
  // ask: the plan being confirmed (from plan()), or null; just: the step was taken just now.
  function line(l, rows, ask, just, to = '<a href="/your-bills/">Your bills</a>') {
    if (ask) {
      const stays = Object.values(ask.stay).reduce((a, b) => a + b, 0);
      if (!ask.go.length) return `<span>Nothing to take off: ${stays === 1 ? "the 1 bill here stays" : `all ${stays} stay`} (${esc(stayWords(ask.stay))}).</span> <button type="button" class="linkish" data-bulk="cancel">OK</button>`;
      return `<span>Take ${bills(ask.go.length)} off your watchlist?${stays ? ` ${stays} stay${stays === 1 ? "s" : ""}: ${esc(stayWords(ask.stay))}.` : ""}</span> `
        + `<button type="button" class="linkish" data-bulk="off">Take ${ask.go.length === 1 ? "it" : "them"} off</button> <button type="button" class="linkish" data-bulk="cancel">Cancel</button>`;
    }
    const p = pending(l.slug);
    if (p) {
      const what = p.kind === "add" ? (just ? `Added ${bills(p.n)} to ${to}.` : `You added ${bills(p.n)} from this list to your watchlist on ${day(p.at)}.`)
        : just ? `Took ${bills(p.n)} off your watchlist.` : `You took ${bills(p.n)} from this list off your watchlist on ${day(p.at)}.`;
      return `<span>${what}</span> <button type="button" class="linkish" data-bulk="undo">Undo</button><button type="button" class="linkish bulk-x" data-bulk="forget" aria-label="Dismiss" title="Dismiss">×</button>`;
    }
    return "";
  }
  // The line's ×: the step forgotten, its Undo no longer offered (the bills stay as they are).
  function forget(slug) { const o = read(); delete o[slug]; write(o); }
  // Add all asks first (2026-12-09, the owner: every bulk add, so the Undo matters less), in the line's place:
  // "Add 61 bills to your watchlist? Add · Cancel" (data-bulk "add" and "cancel").
  const askAdd = (n) => `<span>Add ${bills(n)} to your watchlist?</span> <button type="button" class="linkish" data-bulk="add">Add</button> <button type="button" class="linkish" data-bulk="cancel">Cancel</button>`;
  // Every bill of the list on the watchlist and nothing to undo: the take-off is offered.
  const offerOff = (rows) => rows.length > 1 && rows.every((x) => wkey(x) in readWatch(x.st));
  const day = (at) => new Date(at).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  return { addAll, pending, undo, plan, takeOff, line, offerOff, forget, askAdd };
})();
