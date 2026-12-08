// The closed rows' odds against the page's own (2026-12-08). The build writes each live bill's step odds into its status
// row (lists_pages/billlabels.js: billfacts.js's stepNow() and oddsLine()), which /list/ and Your bills show in grey under
// a closed row. The state's page works the same sentence out from its own road (tracker.html's stepOdds(b, roadOf(b).now),
// gated as its Watchlist rows are). For every bill of each state's current session on a local public build, this opens
// the state's page, works out the page's sentence and compares it with the status row's:
//   same      the row says what the page says
//   silent    the row says nothing where the page has a sentence (a case stepNow() leaves to the page: fine)
//   FAIL      the row says something the page doesn't (another sentence, or one where the page has none)
// Usage (needs puppeteer-core on NODE_PATH and Chrome; the build answered from the folder, as test/card_parity.js):
//   SITE_BASE=http://localhost:8765/ ./build_site.sh /tmp/site     (ONLY="ny us" for a few states)
//   NODE_PATH=<node_modules> node test/row_odds.js /tmp/site [--states ny,us] [--port 8765] [--show 5]
"use strict";
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const arg = (name, dflt) => { const i = process.argv.indexOf("--" + name); return i > 0 ? process.argv[i + 1] : dflt; };
const DIR = path.resolve(process.argv[2] && !process.argv[2].startsWith("--") ? process.argv[2] : "_site");
const BASE = `http://localhost:${+arg("port", 8765)}/`;
const SHOW = +arg("show", 5);
const CHROME = process.env.CHROME || ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => fs.existsSync(p));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".gz": "application/gzip", ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".txt": "text/plain" };
function fileFor(url) {
  const p = decodeURIComponent(new URL(url).pathname);
  let f = path.join(DIR, p);
  if (!f.startsWith(DIR)) return null;
  if (p.endsWith("/") || (fs.existsSync(f) && fs.statSync(f).isDirectory())) f = path.join(f, "index.html");
  else if (!fs.existsSync(f) && fs.existsSync(f + ".html")) f += ".html";
  return fs.existsSync(f) && fs.statSync(f).isFile() ? f : null;
}
// The status rows' odds of a session: {lead number: sentence}, from its pieces on disk.
function rowOdds(st, session, e) {
  const hs = Array.isArray(e.h) ? e.h : e.h.match(/.{8}/g) || [];
  const out = {};
  hs.forEach((h, k) => {
    const f = path.join(DIR, st, "data", "v", `${session}.${h}.t${k}.json`);
    if (!fs.existsSync(f)) return;
    for (const [n, r] of Object.entries(JSON.parse(fs.readFileSync(f, "utf8")).bills || {})) out[n] = r[16] || "";
  });
  return out;
}

(async () => {
  const index = JSON.parse(fs.readFileSync(path.join(DIR, "status.json"), "utf8"));
  const states = (arg("states") || Object.keys(index).join(",")).split(",").filter((s) => index[s]);
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox", "--disable-gpu", "--lang=en-US"] });
  let fails = 0, totals = { same: 0, silent: 0, fail: 0, none: 0 };
  try {
    for (const st of states) {
      const cur = Object.entries(index[st]).find(([, e]) => e.f?.c && !e.f?.u);
      if (!cur) continue;
      const [session, e] = cur;
      const rows = rowOdds(st, session, e);
      const page = await browser.newPage();
      await page.setRequestInterception(true);
      page.on("request", (rq) => {
        const u = rq.url();
        if (u.startsWith("data:") || u.startsWith("blob:")) return rq.continue();
        if (!u.startsWith(BASE)) return rq.abort();
        const f = fileFor(u);
        if (!f) return rq.respond({ status: 404, contentType: "text/plain", body: "not found" });
        rq.respond({ status: 200, contentType: TYPES[path.extname(f)] || "application/octet-stream", body: fs.readFileSync(f) });
      });
      await page.goto(`${BASE}${st}/${e.p && e.p !== "./" ? e.p : ""}`, { waitUntil: "domcontentloaded", timeout: 60000 });
      await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && Array.isArray(BILLS) && BILLS.length > 0, { timeout: 90000 });
      // (The page's sentence for each bill, as its Watchlist rows gate it: none for a law, a bill folded into another, or one
      // that ended before the session did.)
      const page_ = await page.evaluate(async () => {
        await need("stats");
        await needBills(BILLS);
        const out = {};
        for (const b of BILLS) {
          let t = "";
          try { t = b.stage >= 5 || BF.foldOf(b) || (b.stage <= 2 && endedOf(b)) ? "" : stepOdds(b, roadOf(b, false).now); } catch (err) { t = `ERROR ${err.message}`; }
          out[baseNum(b.nums[0])] = t;
        }
        return out;
      });
      await page.close();
      const c = { same: 0, silent: 0, fail: 0, none: 0 }, bad = [];
      for (const [n, row] of Object.entries(rows)) {
        const pg = page_[n] ?? null;
        if (!row) { if (pg) c.silent++; else c.none++; continue; }
        if (pg === row) c.same++;
        else { c.fail++; if (bad.length < SHOW) bad.push(`${n}: row "${row}" · page "${pg ?? "(not on the page)"}"`); }
      }
      for (const k in c) totals[k] += c[k];
      fails += c.fail;
      console.log(`${c.fail ? "FAIL" : "ok  "} ${st} ${session}: ${c.same} same, ${c.silent} silent where the page has a sentence, ${c.fail} different, ${c.none} with none on either`);
      for (const x of bad) console.log(`      ${x}`);
    }
  } finally {
    await browser.close();
  }
  console.log(`${states.length} states: ${totals.same} same, ${totals.silent} silent, ${totals.fail} different.`);
  process.exit(fails ? 1 : 0);
})();
