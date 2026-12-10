// One opened bill, the same in every view (notes/bill-views-review.md, step 3's safety net). Opens the same few bills in
// each place a bill opens on a local public build and lists what each opened bill holds: the status and road, "Next:" and
// its odds, "Your side", the rows of people to write to with "Draft ›", the legislature's link and the bill's own page,
// "+ Log an action", "Your actions", "What it does" with its Issues and Topics lines, "What changed", the sponsors, the
// history and its votes, "Copy link to share", and the row's star and list button. Every view is compared with the state
// page's Bills tab panel; a difference FAILs unless DELIBERATE below names it (with why).
//
// The views:
//   panel   the state page's Bills tab, the bill opened in place (/ny/#A7620)
//   solo    the bill's own page as a share link shows it (/ny/#A7620&share; /ny/bill/A7620 is the same page through the
//           site's Function, which a local server doesn't have)
//   watch   the state page's Watchlist tab, the bill's card opened below its row
//   yours   /your-bills/ (Starred), the card in the state page's frame
//   list    /list/#parity: someone else's list (the lists Worker's answer is made up here: a local build has no Worker)
//   issue   an issue page the bill is on, its card in the frame (bills not on any issue skip this view)
//
// Usage (about 12 minutes for the five bills, 2-3 a bill: each view loads the state page; needs puppeteer-core on NODE_PATH
// and Chrome; --only and --views for a quicker look):
//   ONLY="ny us wa" SITE_BASE=http://localhost:8765/ ./build_site.sh /tmp/site
//   NODE_PATH=<node_modules> node test/card_parity.js /tmp/site [--port 8765] [--verbose] [--only ny:A7620] [--views panel,watch]
// The build's own address (SITE_BASE) is answered from the folder inside the browser, so nothing needs serving and a port
// in use elsewhere doesn't matter (--port: the build's port, 8765 by default). Prints each bill's inventory with --verbose, FAIL lines for undeclared differences, and exits 1 on any.
"use strict";
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const arg = (name, dflt) => { const i = process.argv.indexOf("--" + name); return i > 0 ? process.argv[i + 1] : dflt; };
const DIR = path.resolve(process.argv[2] && !process.argv[2].startsWith("--") ? process.argv[2] : "_site");
const PORT = +arg("port", 8765);
const BASE = `http://localhost:${PORT}/`;
const VERBOSE = process.argv.includes("--verbose");
const CHROME = process.env.CHROME || ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable", "/usr/bin/chromium"].find((p) => fs.existsSync(p));
const t0 = Date.now();
const log = (...a) => console.error(`[${((Date.now() - t0) / 1000).toFixed(0)}s]`, ...a);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The bills: a New York bill on the governor's desk and one still in the Legislature, Congress's bill and joint
// resolution, and a Washington law. Each is starred in this browser; side and log differ so "Your side" and "Your
// actions" are read both ways.
const BILLS = [
  { st: "ny", session: 2025, num: "A7620", stance: "support", log: true },
  { st: "ny", session: 2025, num: "S10685", stance: null },
  { st: "us", session: 2025, num: "HR2317", stance: "oppose", log: true },
  { st: "us", session: 2025, num: "SJRES204", stance: null },
  { st: "wa", session: 2025, num: "HB1003", stance: "support" },
].filter((b) => !arg("only") || arg("only").split(",").includes(`${b.st}:${b.num}`));
const VIEWS = (arg("views") || "panel,solo,watch,yours,list,issue").split(",");

// ---- Deliberate differences: [view, key, why]. A difference between a view and the panel on a key listed here for that
// view (or "*" for every view but the panel) is expected; anything else FAILs. Keep each line's reason. ----
const DELIBERATE = [
  ["solo", "ownpage", "the bill's own page doesn't link to itself (html.solo hides .ownpage)"],
  ["*", "pinbar", "the pinned number · title · status bar is the panel's own on the Bills list and solo; on the Watchlist tab, Your bills and lists the row draws it (watchrows.js's .wr-pin, outside the card's frame); issue pages have none"],
  ["*", "row.sponsors", "only the Bills list's rows name the sponsors; the others lead with the status and the latest action"],
  ["*", "row.status", "each list's row words its status line its own way (the row isn't the opened bill)"],
  ["watch", "row.star", "the Watchlist tab's rows have no star (every bill there is starred): Edit → Remove, and the card's Remove"],
  ["yours", "row.star", "Your bills' Starred rows have no star either (yourbills.html's noStar): Edit → Remove, and the card's Remove"],
  ["*", "remove", "a card's top line has \"Remove from your watchlist\" (\"from Starred\", \"from this list\"; 2026-12-05, the owner); the panel's row has the star"],
  ["list", "side.seed", "someone else's list suggests its own side until the visitor picks one"],
  ["list", "side.pressed", "(only for a bill the visitor has no side on: the list's side, suggested)"],
  ["list", "people", "the list's suggested side words the rows' asks (\"Ask Sen. … to reintroduce it\"): the list's purpose (2026-12-05, decided)"],
  ["list", "wrote", "someone else's list shows no follow-up row (fuOf() is null under SHARED: its asks are worded for the list's side), so the card keeps \"✓ You wrote to … · Dec 1\" where the panel's follow-up row (\"You wrote to … Dec 1; it was sent to the governor Dec 4.\") stands in for it (2026-12-09)"],
  ["issue", "issues.here", "on an issue's page that issue comes first, '(this page)', not a link"],
];
function deliberate(view, key) {
  return DELIBERATE.find(([v, k]) => (v === view || (v === "*" && view !== "panel")) && (k === key || (key === "row.starred" && k === "row.star")));
}

// ---- What an opened bill holds (runs in the page or frame that drew it) ----
// root: the opened bill (the panel's details.bill, or the card's .wcard). Each key is present (true), absent (false), or
// the words it shows, normalized; lists keep their order.
function inventory(rootSel) {
  const root = typeof rootSel === "string" ? document.querySelector(rootSel) : rootSel;
  if (!root) return { missing: true };
  const norm = (s) => String(s || "").replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim();
  const q = (s) => root.querySelector(s), qa = (s) => [...root.querySelectorAll(s)];
  // (Shown unless it or a parent is display: none; a frame that hasn't been laid out yet still counts as shown.)
  const vis = (el) => { for (let e = el; e && e !== document.documentElement; e = e.parentElement) if (e.hidden || getComputedStyle(e).display === "none") return false; return !!el; };
  const txt = (el) => norm(el?.innerText || el?.textContent || "");
  // (The panel's row is the details' own summary; a card's is drawn by the page around it: rowInventory().)
  const next = q(".next .nxb"), road = q(".next .road");
  const sideEl = q(".ta2-side");
  const pressed = sideEl ? [...sideEl.querySelectorAll("button[aria-pressed=true]")].map((b) => txt(b)) : [];
  const folds = qa(".pfold > summary .pfn").map(txt);
  const pfold = (name) => qa(".pfold").find((d) => txt(d.querySelector("summary .pfn")).startsWith(name));
  const hist = pfold("History"), spons = pfold("Who sponsors it");
  const foot = q(".billfoot");
  const tags = q(".wb-tags");
  const issueLine = tags ? [...tags.querySelectorAll("p")].find((p) => /^(Other )?Issues?:/.test(txt(p))) : null;
  const topicLine = tags ? [...tags.querySelectorAll("p")].find((p) => /^Topics?:/.test(txt(p))) : null;
  const oddsRe = /\d+%|\bodds\b|\blikely\b|\bmost bills\b|\bfew bills\b/i;
  return {
    road: !!road,
    "next.head": txt(next?.querySelector(".t")),
    "next.odds": next ? [...next.querySelectorAll("p.m")].map(txt).filter((t) => oddsRe.test(t)).join(" | ") : "",
    "next.text": next ? norm([...next.childNodes].filter((n) => !n.classList?.contains("ta-wrote")).map((n) => n.innerText || n.textContent).join(" ")) : "",
    remove: !!q(".wcardrm"),
    differ: txt(q(".next .dfl")),
    side: !!sideEl,
    "side.pressed": pressed.join(","),
    "side.seed": txt(sideEl?.querySelector(".sugnote")),
    // (textContent: a frame's narrower card wraps the rows' words differently, and innerText follows the wrapping.)
    people: qa(".ta2-row").map((r) => norm(r.querySelector(".ta2-w, .w")?.textContent || r.textContent).slice(0, 120)).join(" | "),
    drafts: qa(".ta2-row [data-draft], .ta2-row .ta2-draft, .ta2-draft").length,
    wrote: txt(q(".ta-wrote")),
    legislature: !!q('.toplinks a[data-out="bill-page"]'),
    "legislature.href": q('.toplinks a[data-out="bill-page"]')?.getAttribute("href") || "",
    ownpage: vis(q(".toplinks .ownpage")),
    log: !!q("[data-logopen]"),
    actions: txt(q(".billacts > summary")),
    copylink: txt(q(".copylinks")),
    reps: !!foot && /legislator|representative|member|find yours/i.test(txt(foot).replace(txt(q(".copylinks")), "")),
    whatdoes: !!q(".whatbox:not(.fnbox)"),
    issues: txt(issueLine).replace(/ \(this page\)/, ""),
    "issues.here": issueLine ? [...issueLine.childNodes].filter((n) => n.nodeType === 3 && /this page/.test(n.textContent)).length > 0 : false,
    topics: txt(topicLine),
    issuectx: txt(q(".issuectx")),
    fiscal: !!q(".fnbox"),
    folds: folds.join(" | "),
    whatchanged: !!pfold("What changed"),
    sponsors: spons ? txt(spons.querySelector(".pfh")) : "",
    history: hist ? txt(hist.querySelector(".pfh")) : "",
    votes: hist ? hist.querySelectorAll(".vote, .votes, .rollcall, .vt, [data-vote]").length : 0,
    officialMore: txt(q(".offmore, .official")),
    pinbar: !!q(".pinhead"),
  };
}
// The row the bill opened from (the panel's summary, a watchlist row, an issue page's row): its star and list button.
function rowInventory(row) {
  const r = typeof row === "string" ? document.querySelector(row) : row;
  if (!r) return { "row.missing": true };
  const norm = (s) => String(s || "").replace(/\s+/g, " ").trim();
  const star = r.querySelector("button.watchbtn, button[data-watch], button[data-star], button.star");
  return {
    "row.star": !!star,
    "row.starred": star ? star.getAttribute("aria-pressed") === "true" : false,
    "row.list": !!r.querySelector("button.nlbtn"),
    "row.status": norm(r.querySelector(".stg")?.textContent),
    "row.sponsors": !!r.querySelector(".meta, .wspons"),
  };
}

// ---- Getting around ----
async function waitFor(ctx, fn, a, ms = 30000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    const v = await ctx.evaluate(fn, a).catch(() => null);
    if (v) return v;
    await sleep(150);
  }
  return null;
}
// The frame (of the page's frames) whose card has been drawn, for the bill.
async function frameCard(page, num, ms = 40000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    for (const f of page.frames()) {
      if (f === page.mainFrame()) continue;
      const ok = await f.evaluate((num) => {
        const c = document.querySelector("#wlList .wcard");
        const d = c?.querySelector(".morebill .detail");
        if (!c || !d?.dataset.done) return false;
        const b = BILLS[+c.dataset.idx];
        return !!b && b.nums.some((n) => n.replace(/(\d)[A-Z]$/, "$1") === num);
      }, num).catch(() => false);
      if (ok) return f;
    }
    await sleep(250);
  }
  return null;
}
// The build's files, answered from the folder inside the browser (no server, so a port another copy holds doesn't matter):
// a folder's index.html, "name" as "name.html" when there's no such file, as a static host does.
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".txt": "text/plain", ".xml": "application/xml",
  ".webp": "image/webp", ".woff2": "font/woff2" };
function fileFor(url) {
  let p = decodeURIComponent(new URL(url).pathname);
  let f = path.join(DIR, p);
  if (!f.startsWith(DIR)) return null;
  if (p.endsWith("/") || (fs.existsSync(f) && fs.statSync(f).isDirectory())) f = path.join(f, "index.html");
  else if (!fs.existsSync(f) && fs.existsSync(f + ".html")) f += ".html";
  return fs.existsSync(f) && fs.statSync(f).isFile() ? f : null;
}

async function main() {
  for (const st of new Set(BILLS.map((b) => b.st))) if (!fs.existsSync(path.join(DIR, st, "index.html"))) { console.log(`FAIL ${DIR} has no ${st}/ (build it: ONLY="ny us wa" SITE_BASE=${BASE} ./build_site.sh ${DIR})`); process.exit(1); }
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox", "--disable-gpu", "--lang=en-US", "--window-size=1100,1400"] });
  const fails = [], errors = [];
  const R = {};   // "st:num" -> view -> inventory
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1100, height: 1400 });
    // Nothing leaves the machine; the lists Worker's answer for /list/#parity is made up here.
    const LIST = { slug: "parity", title: "Parity test", state: "all", updated: "2026-12-01T00:00:00Z", intro: "", notes: {},
      // (The list takes the other side from the visitor's, so their own must win; with none of their own, the list's
      // "support" is suggested.)
      bills: BILLS.map((b) => `${b.stance === "support" ? "-" : ""}${b.st}:${b.session}:${b.num}`) };
    await page.setRequestInterception(true);
    page.on("request", (rq) => {
      const u = rq.url();
      if (u.startsWith("data:") || u.startsWith("blob:")) return rq.continue();
      if (u.startsWith(BASE)) {
        const f = fileFor(u);
        if (!f) return rq.respond({ status: 404, contentType: "text/plain", body: "not found" });
        return rq.respond({ status: 200, contentType: TYPES[path.extname(f)] || "application/octet-stream", body: fs.readFileSync(f) });
      }
      if (rq.method() === "OPTIONS") return rq.respond({ status: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE" } });
      if (/\/lists\/parity(\?|$)/.test(u)) return rq.respond({ status: 200, contentType: "application/json", headers: { "Access-Control-Allow-Origin": "*" }, body: JSON.stringify(LIST) });
      rq.abort();
    });
    page.on("pageerror", (e) => errors.push(`${page.url()}: ${e.message}`));
    const go = (url) => page.goto(BASE + url, { waitUntil: "domcontentloaded", timeout: 60000 }).catch((e) => log("load", url, e.message));
    // (A new load each time: going from one #bill to another on the same page only changes the address.)
    const fresh = async (url) => { await page.goto("about:blank").catch(() => {}); await go(url); };

    // This browser's watchlists, sides and log.
    const seed = {};
    for (const b of BILLS) {
      const s = (seed[b.st] ||= { watch: {}, stance: {}, log: {} });
      s.watch[`${b.session}:${b.num}`] = { seen: "2026-12-04", stance: b.stance };
      if (b.log) s.log[`${b.session}:${b.num}`] = [{ id: 1, d: "2026-12-01", how: "Email", who: "Someone else", note: "parity test" }];
    }
    const reseed = async () => { if (!page.url().startsWith(BASE)) await go("robots.txt"); await page.evaluate((seed) => {
      localStorage.clear();
      for (const [st, s] of Object.entries(seed)) {
        localStorage.setItem(`abt:${st}:watch`, JSON.stringify(s.watch));
        localStorage.setItem(`abt:${st}:log`, JSON.stringify(s.log));
      }
    }, seed); };
    await go("robots.txt");
    await reseed();

    // Each bill's issue page, from the issues' bills.json ({state: [[num, title, why, stage, link, kind, raw, session, …]]}).
    const issueOf = {};
    if (VIEWS.includes("issue")) {
      const summ = await page.evaluate(() => fetch("/issues/summary.json").then((r) => (r.ok ? r.json() : null)).catch(() => null));
      for (const id of (summ?.issues || []).map((i) => i.id)) {
        const bj = await page.evaluate((id) => fetch(`/issues/${id}/bills.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null), id);
        for (const b of BILLS) {
          const k = `${b.st}:${b.num}`;
          if (issueOf[k] || !Array.isArray(bj?.[b.st])) continue;
          if (bj[b.st].some((r) => r[6] && String(r[6]).replace(/(\d)[A-Z]$/, "$1") === b.num && +r[7] === b.session)) issueOf[k] = id;
        }
      }
    }

    const sessPage = async (b) => {
      const ix = await page.evaluate(() => fetch("/status.json").then((r) => r.json()).catch(() => ({})));
      const p = ix?.[b.st]?.[b.session]?.p;
      return `${b.st}/${p && p !== "./" ? p : ""}`;
    };

    for (const b of BILLS) {
      const k = `${b.st}:${b.num}`, V = (R[k] = {});
      const url = await sessPage(b);
      log(k);
      let tv = Date.now();
      const took = (view) => { log(`  ${view} ${((Date.now() - tv) / 1000).toFixed(0)} s`); tv = Date.now(); };
      // The Bills tab's panel, and the share link's solo view.
      for (const [view, hash] of [["panel", `#${b.num}`], ["solo", `#${b.num}&share`]]) {
        if (!VIEWS.includes(view)) continue;
        await reseed();
        await fresh(url + hash);
        const ok = await waitFor(page, (num) => {
          const d = [...document.querySelectorAll("#list details.bill")].find((d) => BILLS[+d.dataset.idx]?.nums.some((n) => n.replace(/(\d)[A-Z]$/, "$1") === num));
          if (d && !d.open) d.querySelector("summary").click();
          return !!d?.querySelector(".detail")?.dataset.done;
        }, b.num, 40000);
        if (!ok) { V[view] = { missing: true }; continue; }
        await sleep(400);
        const sel = await page.evaluate((num) => { const d = [...document.querySelectorAll("#list details.bill")].find((d) => BILLS[+d.dataset.idx]?.nums.some((n) => n.replace(/(\d)[A-Z]$/, "$1") === num)); d.id = "parityBill"; d.parentElement.id = "parityRow"; return "#parityBill"; }, b.num);
        V[view] = { ...(await page.evaluate(rowInventory, "#parityRow")), ...(await page.evaluate(inventory, sel)) };
        took(view);
      }
      // The Watchlist tab's card.
      if (VIEWS.includes("watch")) {
        await reseed();
        await fresh(url + "#watch");
        const opened = await waitFor(page, (num) => {
          const r = [...document.querySelectorAll("#wlList .wr-row")].find((r) => (r.dataset.key || "").endsWith(`:${num}`));
          if (!r) return false;
          const btn = r.querySelector("button.rowbtn");
          if (btn.getAttribute("aria-expanded") !== "true") btn.click();
          return !!r.querySelector(".wr-emb:not([hidden]) .wcard .morebill .detail[data-done]");
        }, b.num, 40000);
        if (!opened) V.watch = { missing: true };
        else {
          await sleep(400);
          V.watch = await page.evaluate((num) => {
            const r = [...document.querySelectorAll("#wlList .wr-row")].find((r) => (r.dataset.key || "").endsWith(`:${num}`));
            r.id = "parityRow"; r.querySelector(".wcard").id = "parityCard";
            return null;
          }, b.num);
          V.watch = { ...(await page.evaluate(rowInventory, "#parityRow")), ...(await page.evaluate(inventory, "#parityCard")) };
          took("watch");
        }
      }
      // A frame's card: Your bills, /list/, an issue page. rowSel finds the bill's row on the page around the frame.
      const framed = async (view, where, rowFind) => {
        await reseed();
        await fresh(where);
        const clicked = await waitFor(page, rowFind, b, 40000);
        if (!clicked) { V[view] = { missing: true, why: "no row" }; return; }
        const f = await frameCard(page, b.num);
        if (!f) { V[view] = { missing: true, why: "no card" }; return; }
        await sleep(600);
        // (The page draws its rows again once it knows more, so the row is found by its key, not an id set before.)
        const rowSel = view === "issue" ? "#parityRow" : `.wr-row[data-key="${b.st}:${b.session}:${b.num}"]`;
        V[view] = { ...(await page.evaluate(rowInventory, rowSel)), ...(await f.evaluate(inventory, "#wlList .wcard")) };
        took(view);
      };
      const wrRow = (b) => {
        const r = [...document.querySelectorAll(".wr-row")].find((r) => r.dataset.key === `${b.st}:${b.session}:${b.num}`);
        if (!r) return false;
        r.id = "parityRow";
        const btn = r.querySelector("button.rowbtn");
        if (btn && btn.getAttribute("aria-expanded") !== "true") btn.click();
        return true;
      };
      if (VIEWS.includes("yours")) await framed("yours", "your-bills/", wrRow);
      if (VIEWS.includes("list")) await framed("list", "list/#parity", wrRow);
      if (VIEWS.includes("issue") && issueOf[k]) {
        await framed("issue", `issues/${issueOf[k]}/`, (b) => {
          const li = [...document.querySelectorAll("ul.bills li")].find((li) => {
            const btn = li.querySelector("button.rowbtn");
            return btn && new RegExp(`(^|\\b)${b.num.replace(/^([A-Z]+)(\d+)$/, "$1\\s?$2")}\\b`).test(btn.innerText) && !li.dataset.x;
          });
          if (!li) return false;
          li.id = "parityRow";
          const btn = li.querySelector("button.rowbtn");
          if (btn.getAttribute("aria-expanded") !== "true") btn.click();
          return true;
        });
      }
    }
  } finally {
    await browser.close();
  }

  // ---- Compare each view with the panel ----
  const looks = [];
  for (const [k, V] of Object.entries(R)) {
    const ref = V.panel;
    if (VERBOSE) console.log(`\n== ${k}\n${JSON.stringify(V, null, 1)}`);
    if (!ref || ref.missing) { fails.push(`${k}: the Bills tab panel didn't open`); continue; }
    for (const [view, inv] of Object.entries(V)) {
      if (view === "panel") continue;
      if (inv.missing) { fails.push(`${k} ${view}: didn't open (${inv.why || "timed out"})`); continue; }
      for (const key of new Set([...Object.keys(ref), ...Object.keys(inv)])) {
        const a = ref[key], c = inv[key];
        if (JSON.stringify(a) === JSON.stringify(c)) continue;
        const d = deliberate(view, key);
        const line = `${k} ${view} ${key}: panel ${JSON.stringify(a)} · ${view} ${JSON.stringify(c)}`;
        if (d) looks.push(`${line}  (deliberate: ${d[2]})`); else fails.push(line);
      }
    }
  }
  if (VERBOSE) for (const l of looks) console.log("OK   " + l);
  for (const e of errors) console.log("ERROR " + e);
  for (const f of fails) console.log("FAIL " + f);
  console.log(`${Object.keys(R).length} bills, ${VIEWS.length} views: ${fails.length} undeclared difference${fails.length === 1 ? "" : "s"}, ${looks.length} deliberate (${((Date.now() - t0) / 1000).toFixed(0)} s).`);
  process.exit(fails.length || errors.length ? 1 : 0);
}
main().catch((e) => { console.error(e); process.exit(2); });
