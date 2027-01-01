// A daily check of the published site (statebilltracker.org; statebilltracker.pages.dev before launch), run by
// .github/workflows/site-check.yml. It looks at the live pages the way a visitor's browser does and prints one list of
// problems: FAIL lines fail the run (so GitHub emails the owner), LOOK lines are for a person to read over.
//
//   1. Freshness: every state on the front page loads; its current session's "updated" time (DATA.fetched, the same
//      stamp as the header's "updated ...", in the state's own time zone) is under 30 hours old, and under 8 for
//      states in download.yml's quick lane; its number of bills isn't more than 10% below the last day's count (kept
//      in --counts, which the workflow keeps in an Actions cache; the first run only records).
//   2. Every page works, in headless Chrome: no script errors; three bills opened at different stages (in committee,
//      passed one or both houses, signed or vetoed), each tab visited and back, and at 375px no sideways scroll with a
//      bill open.
//   2b. The pages beyond the states (nationalPages(): issues, the compact, rules, compare, how, Congress's members, Your
//      legislators, Your bills, and Your bills with an issue followed): drawn, no errors, no sideways scroll, axe-core.
//   3. Accessibility: axe-core on the front page, and on each state's Bills view (a bill open) and Statistics view, in
//      light and dark themes (serious and critical violations FAIL, moderate and minor are LOOK); a keyboard test on
//      the front page and one state page; the map's dots, supermajority rings and "changes in January" outlines have
//      words too.
//
// Needs puppeteer-core and axe-core (found through NODE_PATH; the workflow installs them pinned) and Chrome (CHROME,
// else the usual place on macOS or Linux). Usage:
//   node test/site_check.js [--base URL] [--states wy,nj] [--counts FILE] [--keyboard-state nj] [--no-axe] [--quick wy,sd]
// Without --quick, the quick lane is worked out as download.yml does (`gh api`; skipped, with a LOOK, if gh can't).
"use strict";
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const puppeteer = require("puppeteer-core");
const AXE = fs.readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");

const REPO = path.resolve(__dirname, "..");
const arg = (name, dflt) => { const i = process.argv.indexOf("--" + name); return i > 0 ? process.argv[i + 1] : dflt; };
const flag = (name) => process.argv.includes("--" + name);
const BASE = (arg("base", "https://statebilltracker.org/")).replace(/\/?$/, "/");
const ONLY = arg("states") ? arg("states").split(",").map((s) => s.trim()).filter(Boolean) : null;
const COUNTS = arg("counts", path.join(REPO, ".site-check", "counts.json"));
const KEY_STATE = arg("keyboard-state", "nj");
const AXE_ON = !flag("no-axe");
const PAUSE = +arg("pause", 3000);            // between states, to be polite
const DEADLINE = Date.now() + +arg("minutes", 70) * 60000;  // stop starting new states after this
const AXE_UNTIL = Date.now() + +arg("axe-minutes", 40) * 60000; // and stop running axe after this, so every state is still checked
const QUICK_HOURS = 8, ALL_HOURS = 30, DROP = 0.10;
// States whose source refuses us while a request for access is pending: stale is a LOOK, not a FAIL, through the day
// given (then it fails again, so it can't be forgotten). Read from states/<st>/waiting.json, the owner's known waits, which
// check_site.py and the page's notice also read (Alabama: alaleg.gov's API answers 403 since 2026-12-02; request sent
// 2026-12-02, notes/data-requests.md). This check sees only the live pages; check_site.py also asks that the download's
// refusal note be recent.
const KNOWN_OUT = {};
for (const st of fs.readdirSync(path.join(__dirname, "..", "states"))) {
  try {
    const w = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "states", st, "waiting.json"), "utf8"));
    if (w.until) KNOWN_OUT[st] = { until: `${w.until}T23:59:59`, why: w.notice || "a known wait" };
  } catch (e) {}
}
// A quiet state's "updated" mark is saved only every 12 hours (download.yml), so its page may lag that much behind its
// last successful download; CHECKED (from download.yml's runs) holds those times.
const MARK_HOURS = 12, CHECKED = {};
// The last time each state's download failed (in the same runs), for the message when none succeeded.
const FAILED = {};
const CHROME = process.env.CHROME || [
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium", "/usr/bin/chromium-browser"].find((p) => fs.existsSync(p));

// ---- the report ----
const fails = [], looks = [];
const FAIL = (group, msg) => fails.push([group, msg, Date.now()]);  // (when: raced() compares it with deploys)
const LOOK = (group, msg) => looks.push([group, msg]);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
const log = (...a) => console.error(`[${((Date.now() - t0) / 1000).toFixed(0)}s]`, ...a);

// ---- time zones: "2026-11-14 01:52" in America/Denver -> a Date ----
const TZ = {};
for (const code of fs.readdirSync(path.join(REPO, "states"))) {
  const p = path.join(REPO, "states", code, "profile.py");
  if (!fs.existsSync(p)) continue;
  const m = fs.readFileSync(p, "utf8").match(/^TIMEZONE = "([^"]+)"/m);
  if (m) TZ[code] = m[1];
}
function offsetMs(ms, tz) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric",
    month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" })
    .formatToParts(new Date(ms)).map((p) => [p.type, p.value]));
  return Date.UTC(+parts.year, parts.month - 1, +parts.day, +parts.hour, +parts.minute, +parts.second) - ms;
}
function zoned(stamp, tz) {
  const m = String(stamp || "").match(/^(\d{4})-(\d\d)-(\d\d)[ T](\d\d):(\d\d)/);
  if (!m) return null;
  const wall = Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5]);
  let t = wall - offsetMs(wall, tz);
  t = wall - offsetMs(t, tz);
  return new Date(t);
}

// ---- the quick lane, as download.yml's plan job decides it: the longest of each state's last three finished
// download jobs is 30 minutes or less ----
function ghRepo() {
  let repo = process.env.GITHUB_REPOSITORY;
  if (!repo) try { repo = execFileSync("git", ["-C", REPO, "remote", "get-url", "origin"], { encoding: "utf8" }).trim().replace(/^.*github\.com[:/]/, "").replace(/\.git$/, ""); } catch (e) {}
  return repo;
}
const api = (p) => JSON.parse(execFileSync("gh", ["api", p], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }));
// When publish.yml's uploads went live between two times (ms): its "Put it on Cloudflare Pages" steps that finished then.
function deploysBetween(from, to) {
  const repo = ghRepo(), when = [];
  for (const r of api(`repos/${repo}/actions/workflows/publish.yml/runs?per_page=10`).workflow_runs) {
    if (Date.parse(r.updated_at) < from) continue;
    for (const j of api(`repos/${repo}/actions/runs/${r.id}/jobs?per_page=100`).jobs)
      for (const st of j.steps || [])
        if (st.name === "Put it on Cloudflare Pages" && st.conclusion === "success" && st.completed_at) {
          const t = Date.parse(st.completed_at);
          if (t >= from && t <= to) when.push(t);
        }
  }
  return when.sort();
}
function quickLane() {
  if (arg("quick") != null) return { codes: new Set(arg("quick").split(",").filter(Boolean)), note: "given" };
  const states = JSON.parse(fs.readFileSync(path.join(REPO, ".github", "states.json"), "utf8")).states;
  const codesOf = {};
  for (const s of states) codesOf[s.name] = s.paths.map((p) => p.replace(/^data\//, "")).filter((c) => c !== "legiscan");
  const repo = ghRepo();
  try {
    const runs = api(`repos/${repo}/actions/workflows/download.yml/runs?status=completed&per_page=8`).workflow_runs;
    const times = {};
    for (const r of runs) {
      for (const j of api(`repos/${repo}/actions/runs/${r.id}/jobs?per_page=100`).jobs) {
        if (!["success", "failure"].includes(j.conclusion) || !j.completed_at) continue;
        // The last time the state's download succeeded: download.yml then writes data/<state>/last_checked, but saves it
        // (and so shows it as "updated") only when something changed or the saved mark is 12 hours old.
        const mark = (j.steps || []).find((st) => st.name === "Mark the copy as checked" && st.conclusion === "success");
        if (mark && codesOf[j.name]) for (const c of codesOf[j.name]) CHECKED[c] = Math.max(CHECKED[c] || 0, Date.parse(mark.completed_at));
        // A download that failed: the Download step is continue-on-error (so the job is green), and the mark is skipped.
        else if (codesOf[j.name] && (j.steps || []).some((st) => st.name === "Mark the copy as checked" && st.conclusion === "skipped"))
          for (const c of codesOf[j.name]) FAILED[c] = Math.max(FAILED[c] || 0, Date.parse(j.completed_at));
        const list = (times[j.name] ||= []);
        if (list.length < 3) list.push((Date.parse(j.completed_at) - Date.parse(j.started_at)) / 60000);
      }
    }
    const codes = new Set();
    for (const [name, ts] of Object.entries(times)) if (codesOf[name] && Math.max(...ts) <= 30) codesOf[name].forEach((c) => codes.add(c));
    return { codes, note: "from download.yml's last runs" };
  } catch (e) {
    LOOK("Freshness", `couldn't read download.yml's runs with gh (${String(e.message).split("\n")[0]}); every state held to ${ALL_HOURS} hours`);
    return { codes: new Set(), note: "unknown" };
  }
}

// ---- the pages beyond the states (the owner, 2026-12-23: only the state pages and the front page were checked live) ----
// Each loads with no script errors and no failed requests, has what it must show once drawn (a count of elements, or
// words), and doesn't scroll sideways at 375px; axe-core in light mode. Your bills is also checked with an issue followed
// (its Issues tab drawn, with that issue's row).
const NATIONAL = [
  ["Issues", "issues/", "a[href*='#all-']", 40],
  ["A state's issues", "va/issues/", "#sg li", 20],
  ["An issue page", "issues/popularvote/", "#ifollow button", 1],
  ["The compact page", "issues/popularvote/compact/", ".jl li", 15],
  ["The rules page", "rules/", "#rplaces li", 2],
  ["New York's rules", "ny/rules/", ".rcard [data-write]", 10],
  ["Federal rules", "us/rules/", ".rcard .rmorebtn", 1],
  ["An issue's rules page", "issues/immigration/rules/", "h1", 1],
  ["Compare", "compare/", "#rows > *", 10],
  ["How laws are made", "how/", "a[href$='/how/']", 40],
  ["Members of Congress", "us/legislators/", "td a[href^='../']", 400],
  ["Your legislators", "your-legislators/", "input", 1],
  ["Your bills", "your-bills/", "#tablist", 1],
];
async function nationalPages() {
  const errors = [];
  for (const [name, rel, sel, least] of NATIONAL) {
    const page = await newPage(errors);
    try {
      const resp = await page.goto(BASE + rel, { waitUntil: "networkidle2" });
      if (!resp || resp.status() !== 200) { FAIL("Pages load", `${name} (/${rel}): HTTP ${resp && resp.status()}`); continue; }
      await sleep(1500);
      const n = await page.evaluate((s) => document.querySelectorAll(s).length, sel);
      if (n < least) FAIL("National pages", `${name} (/${rel}): ${n} of "${sel}", expected at least ${least}`);
      await page.setViewport({ width: 375, height: 800 });
      await sleep(400);
      const w = await page.evaluate(() => document.documentElement.scrollWidth);
      if (w > 376) FAIL("Phone width", `${name} (/${rel}): ${w}px wide at 375px`);
      await page.setViewport({ width: 1200, height: 900 });
      if (AXE_ON) await runAxe(page, `${name} (/${rel})`, false);
    } catch (e) {
      FAIL("National pages", `${name} (/${rel}): ${String(e.message || e).split("\n")[0]}`);
    } finally {
      report("Script errors", `${name} (/${rel})`, errors);
      await page.close().catch(() => {});
    }
    await sleep(1000);
  }
  // The issues pages' tiles as built (the year they open on, for search engines: issues_site.py's by_issue_tiles()) and as
  // the script draws that year again (BY_ISSUE_JS's tiles()) must be the same, and another year must draw. (New York's has
  // the Rules column: by_issue_rules(), 2026-12-31.)
  for (const rel of ["issues/", "va/issues/", "ny/issues/"]) {
    const pg = await newPage(errors);
    try {
      await pg.goto(BASE + rel, { waitUntil: "networkidle2" });
      const got = await pg.evaluate(() => {
        const built = document.getElementById("sg").innerHTML, on = document.querySelector('.yrs [aria-pressed="true"]');
        on.click();
        const again = document.getElementById("sg").innerHTML;
        document.querySelector('.yrs [data-y="all"]').click();
        return { same: built === again, all: document.querySelectorAll("#sg li").length, hash: location.hash };
      });
      if (!got.same) FAIL("National pages", `/${rel}: the tiles the script draws differ from the page as built (by_issue_tiles() and BY_ISSUE_JS's tiles())`);
      if (got.all < 20 || got.hash !== "#all") FAIL("National pages", `/${rel}: All years drew ${got.all} issues (address ${got.hash})`);
    } catch (e) {
      FAIL("National pages", `/${rel}, the year picker: ${String(e.message || e).split("\n")[0]}`);
    } finally {
      report("Script errors", `/${rel} (the year picker)`, errors);
      await pg.close().catch(() => {});
    }
  }
  // Your bills with an issue followed: the Issues tab, its row, and its rules line when it has rules open.
  const page = await newPage(errors);
  try {
    await page.goto(BASE + "your-bills/", { waitUntil: "networkidle2" });
    await page.evaluate(() => localStorage.setItem("abt:issuefollows", JSON.stringify({ immigration: { name: "Immigration", st: "", since: "2026-12-01", seen: "2026-12-01" } })));
    // (A new #hash alone doesn't load the page again, so the follow just saved wouldn't be read: reload.)
    await page.goto(BASE + "your-bills/#issues", { waitUntil: "networkidle2" });
    await page.reload({ waitUntil: "networkidle2" });
    await sleep(2500);
    const got = await page.evaluate(async () => {
      const rules = await fetch("/rules/by-issue.json").then((r) => r.json()).catch(() => null);
      return { row: !!document.querySelector('#fiList .fi[data-fi="immigration"]'), line: !!document.querySelector("#fiList .fi-rl"), rules: rules ? (rules.immigration || []).length : -1 };
    });
    if (!got.row) FAIL("National pages", "Your bills: an issue followed doesn't show in its Issues tab");
    if (got.rules < 0) FAIL("National pages", "Your bills: /rules/by-issue.json couldn't be read");
    else if (got.rules > 0 && !got.line) FAIL("National pages", `Your bills: Immigration has ${got.rules} rules open but its row has no rules line`);
  } catch (e) {
    FAIL("National pages", `Your bills with an issue followed: ${String(e.message || e).split("\n")[0]}`);
  } finally {
    report("Script errors", "Your bills (an issue followed)", errors);
    await page.close().catch(() => {});
  }
}

// Each kind of page counts its visit under its own address (the counting audit, 2026-12-30: another session's bill was
// counted as its session's page, and the bills index, How and legislators-list pages, /how/ and /feedback/ sent no count).
// GoatCounter's requests are answered here and never reach it. The last page view sent is the one compared: a bill's
// stored page may count itself before it sends the visitor on.
const COUNTED = [
  ["The front page", "", "/"],
  ["A state's page", "va/", "/va/"],
  ["Another session's page", "va/2025", "/va/2025"],
  ["Another session's bill", "ny/bill/2023/S1000", "/ny/bill/2023/S1000"],
  ["The governor's page", "ny/governor/", "/ny/governor/"],
  ["Every legislator", "va/legislators/", "/va/legislators/"],
  ["Every bill", "va/bills/", "/va/bills/"],
  ["A state's How laws are made", "va/how/", "/va/how/"],
  ["How laws are made", "how/", "/how/"],
  ["A state's issues", "va/issues/", "/va/issues/"],
  ["Issues", "issues/", "/issues/"],
  ["An issue page", "issues/popularvote/", "/issues/popularvote/"],
  ["The rules page", "rules/", "/rules/"],
  ["New York's rules", "ny/rules/", "/ny/rules/"],
  ["Compare", "compare/", "/compare/"],
  ["Your bills", "your-bills/", "/your-bills/"],
  ["Your legislators", "your-legislators/", "/your-legislators/"],
  ["Feedback", "feedback/", "/feedback/"],
  ["About", "about/", "/about/"],
];
async function countedPages() {
  const errors = [];
  for (const [name, rel, want] of COUNTED) {
    const page = await newPage(errors), views = [];
    let lastAt = 0;
    try {
      await page.setRequestInterception(true);
      page.on("request", (r) => {
        if (!/\.goatcounter\.com\/count/.test(r.url())) return r.continue();
        const q = new URL(r.url()).searchParams;
        if (q.get("e") !== "true") { views.push(q.get("p") || ""); lastAt = Date.now(); }
        r.respond({ status: 204, body: "" });
      });
      // (Not networkidle2: with requests intercepted nothing is cached, and a state's page passed 30 seconds.)
      await page.goto(BASE + rel, { waitUntil: "domcontentloaded", timeout: 60000 });
      // (Until no page view has come for 5 seconds: a bill's stored page counts itself, then sends the visitor on.)
      const t0 = Date.now();
      while (Date.now() - t0 < 25000 && !(views.length && Date.now() - lastAt > 5000)) await sleep(500);
      const got = views[views.length - 1];
      if (!views.length) FAIL("Visit counts", `${name} (/${rel}): no visit counted (no counter on the page?)`);
      else if (got !== want) FAIL("Visit counts", `${name} (/${rel}): counted as ${got}, not ${want} (the page's canonical address?)`);
    } catch (e) {
      FAIL("Visit counts", `${name} (/${rel}): ${String(e.message || e).split("\n")[0]}`);
    } finally {
      errors.length = 0;   // (script errors: the national pages' own check)
      await page.close().catch(() => {});
    }
  }
}

// ---- the browser ----
let browser;
async function newPage(errors) {
  // A new context each time: nothing saved by one page (filters, watchlists) carries into the next.
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  // (Not "X11; Linux x86_64": the owner's Cloudflare rule challenges any Chrome on desktop Linux, a scraper's name, and
  // GitHub's machines are Linux: the front page answered 403, 2026-12-21.)
  await page.setUserAgent((await browser.userAgent()).replace(/X11; Linux x86_64/, "statebilltracker.org site check"));
  page.on("close", () => context.close().catch(() => {}));
  await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "light" }, { name: "prefers-reduced-motion", value: "reduce" }]);
  await page.setViewport({ width: 1200, height: 900 });
  page.setDefaultTimeout(30000);
  page.on("pageerror", (e) => errors.push("script error: " + String(e.message || e).split("\n")[0]));
  page.on("console", (m) => { if (m.type() === "debug" && m.text().startsWith("axe ms")) log(m.text()); if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errors.push("console error: " + m.text().slice(0, 200)); });
  page.on("requestfailed", (r) => {
    const u = r.url(), why = r.failure()?.errorText || "";
    if (/ERR_ABORTED/.test(why)) return;  // navigations away and cancelled fetches
    errors.push((u.startsWith(BASE) ? "" : "(other site) ") + `request failed: ${u.slice(0, 120)} ${why}`);
  });
  page.on("response", (r) => {
    if (r.status() >= 400 && r.url().startsWith(BASE)) errors.push(`HTTP ${r.status()}: ${r.url().slice(0, 120)}`);
  });
  return page;
}
// Errors from this site's own pages fail; a font or other site that didn't answer is only worth a look.
function report(group, where, errors) {
  for (const e of [...new Set(errors)]) (e.startsWith("(other site)") ? LOOK : FAIL)(group, `${where}: ${e}`);
  errors.length = 0;
}

// ---- axe ----
const IMPACT = { critical: 4, serious: 3, moderate: 2, minor: 1 };
const axeFound = new Map();  // rule -> {impact, help, nodes, pages:Set, example}
// In dark mode only colors change, so only the contrast rule runs again.
const axeSkipped = new Set();
async function runAxe(page, where, dark) {
  if (!AXE_ON) return;
  if (Date.now() > AXE_UNTIL) { axeSkipped.add(where.split(" ")[0]); return; }
  try {
    if (!(await page.evaluate(() => !!window.axe))) await page.addScriptTag({ content: AXE });
    const res = await page.evaluate(async (dark) => {
      const t = performance.now();
      const r = await window.axe.run(document, { resultTypes: ["violations"], ...(dark ? { runOnly: { type: "rule", values: ["color-contrast"] } } : {}) });
      console.debug("axe ms", Math.round(performance.now() - t), document.getElementsByTagName("*").length);
      return r.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, n: v.nodes.length,
        examples: v.nodes.slice(0, 3).map((n) => `${n.target.join(" ")}: ${(n.failureSummary || "").split("\n").slice(1, 2).join("").trim()}`),
        // For contrast, each color pair once: "#8a96ad on #e3e8f1 (2.42)", with an element that has it.
        pairs: v.id === "color-contrast" ? v.nodes.map((n) => { const d = (n.any[0] || {}).data || {};
          return [`${d.fgColor} on ${d.bgColor} (${d.contrastRatio})`, `${n.target.join(" ")} "${(document.querySelector(n.target[0])?.textContent || "").trim().slice(0, 40)}"`]; }) : [] }));
    }, !!dark);
    for (const v of res) {
      const k = v.id;
      const e = axeFound.get(k) || { impact: v.impact, help: v.help, nodes: 0, pages: new Set(), examples: [] };
      if ((IMPACT[v.impact] || 0) > (IMPACT[e.impact] || 0)) e.impact = v.impact;
      e.nodes += v.n;
      // Examples from different pages first: two from the first page, then one from each other page, up to four.
      for (const x of v.examples.slice(0, e.pages.size ? 1 : 2)) if (e.examples.length < 4) e.examples.push(`${where}, ${x}`.slice(0, 300));
      e.pages.add(where);
      for (const [pair, el] of v.pairs) { const c = ((e.pairs ||= {})[pair] ||= { n: 0, el: `${where}, ${el}` }); c.n++; }
      axeFound.set(k, e);
    }
  } catch (e) {
    LOOK("Accessibility", `${where}: axe didn't run (${String(e.message).split("\n")[0]})`);
  }
}
async function setTheme(page, theme) {
  await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, theme);
  await sleep(150);
}

// ---- the front page ----
async function frontPage() {
  const errors = [];
  const page = await newPage(errors);
  const resp = await page.goto(BASE, { waitUntil: "networkidle2" }).catch((e) => ({ status: () => 0, err: e }));
  if (!resp || resp.status() !== 200) { FAIL("Pages load", `front page: HTTP ${resp && resp.status()}`); return { states: [] }; }
  await sleep(500);
  const states = await page.evaluate(() => [...document.querySelectorAll(".allst a")].map((a) => a.getAttribute("href").replace(/\/.*$/, "")));
  if (states.length < 10) FAIL("Pages load", `front page lists only ${states.length} states`);

  // The map says in words what its dots, rings and outlines show.
  const words = { D: /Democrat/i, R: /Republican/i, N: /nonpartisan/i, C: /coalition|split/i, S: /split|tied|coalition/i, I: /independent/i };
  const mapCheck = async (view) => page.evaluate((view, wordsSrc) => {
    const words = Object.fromEntries(Object.entries(wordsSrc).map(([k, v]) => [k, new RegExp(v, "i")]));
    const out = [];
    const tiles = [...document.querySelectorAll("#tiles a")];
    if (!tiles.length) out.push(["FAIL", `${view}: the map has no state links`]);
    if (document.getElementById("tiles")?.getAttribute("aria-hidden") === "true") out.push(["FAIL", `${view}: the map is hidden from screen readers`]);
    const noName = [], noRing = [], noParty = [], noChange = [];
    for (const a of tiles) {
      const label = (a.getAttribute("aria-label") || "") + " " + (a.getAttribute("title") || "");
      const code = a.textContent.trim().slice(0, 2);
      if (!label.trim()) { noName.push(code); continue; }
      const dots = [...a.querySelectorAll(".dot")];
      const sm = dots.filter((d) => d.classList.contains("sm")).length;
      if (sm && !/supermajorit/i.test(label)) noRing.push(code);
      // Each dot's party is in the words.
      const missing = dots.map((d) => [...d.classList].find((c) => words[c])).filter((c) => c && !words[c].test(label));
      if (missing.length) noParty.push(code + " (" + [...new Set(missing)].join("") + ")");
      if (a.classList.contains("changed") && !/now:|chang|january/i.test(label)) noChange.push(code);
    }
    if (noName.length) out.push(["FAIL", `${view}: map squares with no title or aria-label: ${noName.join(", ")}`]);
    if (noRing.length) out.push(["FAIL", `${view}: a supermajority ring with no "supermajority" in the square's label: ${noRing.join(", ")}`]);
    if (noParty.length) out.push(["FAIL", `${view}: party dots whose party isn't in the square's label: ${noParty.join(", ")}`]);
    if (noChange.length) out.push(["FAIL", `${view}: "changes in January" outline with no words saying so: ${noChange.join(", ")}`]);
    const legend = document.getElementById("legend");
    if (!legend || legend.hidden || !legend.offsetParent) out.push(["FAIL", `${view}: the map's legend isn't shown`]);
    else for (const w of ["Democratic", "Republican", "Supermajority"]) if (!legend.textContent.toLowerCase().includes(w.toLowerCase())) out.push(["LOOK", `${view}: the legend doesn't say "${w}"`]);
    return out;
  }, view, Object.fromEntries(Object.entries(words).map(([k, v]) => [k, v.source])));
  for (const [kind, msg] of await mapCheck("front page map (Now)")) (kind === "FAIL" ? FAIL : LOOK)("Map text equivalents", msg);
  const hasSwitch = await page.evaluate(() => { const w = document.getElementById("when"); return !!(w && !w.hidden && w.offsetParent); });
  if (hasSwitch) {
    await page.click('#when button[data-when="after"]');
    await sleep(300);
    for (const [kind, msg] of await mapCheck("front page map (From January)")) (kind === "FAIL" ? FAIL : LOOK)("Map text equivalents", msg);
    const key = await page.evaluate(() => { const k = document.getElementById("changedKey"); return !document.querySelector("#tiles a.changed") || (k && !k.hidden); });
    if (!key) FAIL("Map text equivalents", 'From January: squares are outlined but the legend has no "Changes in January" entry');
    await page.click('#when button[data-when="now"]');
    await sleep(200);
  }

  for (const theme of ["light", "dark"]) { await setTheme(page, theme); await runAxe(page, `front page (${theme})`, theme === "dark"); }
  await setTheme(page, "light");

  // Keyboard: Tab reaches the switch, the map and the list, and Enter or Space works them.
  await page.goto(BASE, { waitUntil: "networkidle2" });
  await sleep(300);
  const reached = new Set();
  const want = hasSwitch ? ["switch", "map", "list"] : ["map", "list"];
  for (let i = 0; i < 200 && !want.every((w) => reached.has(w)); i++) {
    await page.keyboard.press("Tab");
    const k = await page.evaluate(() => {
      const a = document.activeElement;
      return a.closest("#when") ? "switch" : a.closest("#tiles") ? "map" : a.closest("#states") ? "list" : a.id === "find" ? "find" : "";
    });
    if (k) reached.add(k);
  }
  for (const w of want) if (!reached.has(w)) FAIL("Keyboard", `front page: Tab never reaches the ${{ switch: "Now/From January switch", map: "map squares", list: "state list" }[w]}`);
  if (hasSwitch) {
    await page.focus('#when button[data-when="after"]');
    await page.keyboard.press("Space");
    await sleep(200);
    if (await page.$eval('#when button[data-when="after"]', (b) => b.getAttribute("aria-pressed")) !== "true") FAIL("Keyboard", "front page: Space on \"From January\" doesn't switch the map");
    await page.focus('#when button[data-when="now"]');
    await page.keyboard.press("Enter");
    await sleep(200);
    if (await page.$eval('#when button[data-when="now"]', (b) => b.getAttribute("aria-pressed")) !== "true") FAIL("Keyboard", "front page: Enter on \"Now\" doesn't switch the map back");
  }
  for (const [what, sel] of [["a map square", "#tiles a"], ["a state in the list", "#states a"]]) {
    const href = await page.$eval(sel, (a) => a.href).catch(() => null);
    if (!href) continue;
    await page.focus(sel);
    const nav = page.waitForNavigation({ timeout: 15000 }).catch(() => null);
    await page.keyboard.press("Enter");
    await nav;
    if (page.url() !== href) FAIL("Keyboard", `front page: Enter on ${what} doesn't open it (still at ${page.url()})`);
    await page.goto(BASE, { waitUntil: "networkidle2" });
  }
  report("Front page", "front page", errors);
  await page.close();
  return { states };
}

// ---- the front page's search: each result opens its own bill ----
// (2026-12-14, the owner: "6394B" listed New York S 6394B, whose link, #S6394B, opened the whole list: the state page
// didn't read a number with its version letter.) A few states' numbers of each awkward kind (a version letter, a twin's
// number, letters after the number, letters only) are typed into the box, and every result is opened: the state page
// must open that bill alone.
const baseNum = (n) => n.replace(/(\d)[A-Z]$/, "$1");
async function searchLinks(states) {
  const want = ["ny", "nj", "mn", "mi", "ne", "us"].filter((s) => states.includes(s));
  const queries = [];
  for (const st of want) {
    const d = await fetch(`${BASE}search/${st}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const rows = (d?.s || []).flatMap((s) => s.b);
    const picks = [rows.find((r) => /\d[A-Z]$/.test(r[0])), rows.find((r) => r[4]?.length), rows.find((r) => !/^[A-Z]+\d+$/.test(baseNum(r[0]))), rows[0]];
    for (const r of new Set(picks.filter(Boolean).slice(0, 3))) queries.push([st, r[0]]);
  }
  const errors = [];
  const page = await newPage(errors);
  try {
    for (const [st, num] of queries) {
      await page.goto(BASE, { waitUntil: "networkidle2" });
      await page.type("#q", `${st === "us" ? "Congress" : st.toUpperCase()} ${num}`);
      await page.waitForFunction(() => document.querySelectorAll("#found li a:not(.fper)").length > 0, { timeout: 20000 }).catch(() => null);
      await sleep(1500);
      const links = await page.$$eval("#found li a:not(.fper)", (as) => as.slice(0, 5).map((a) => a.href));
      if (!links.length) { FAIL("Search", `front page: "${st} ${num}" finds nothing, though search/${st}.json has it`); continue; }
      for (const href of links) {
        const asked = decodeURIComponent(href.split("#")[1] || "").split("&")[0];
        await page.goto(href, { waitUntil: "networkidle2", timeout: 60000 });
        await page.waitForFunction(() => document.documentElement.classList.contains("ready") && typeof BILLS !== "undefined", { timeout: 60000 }).catch(() => null);
        const got = await page.evaluate(() => (typeof ONE !== "undefined" && ONE != null && BILLS[ONE] ? BILLS[ONE].nums : null));
        if (!got) FAIL("Search", `front page: the result ${href.replace(BASE, "/")} (searched "${num}") opens the list, not the bill`);
        else if (!got.some((n) => baseNum(n) === baseNum(asked.toUpperCase()))) FAIL("Search", `front page: the result ${href.replace(BASE, "/")} opens ${got.join(" / ")}`);
      }
    }
  } catch (e) {
    FAIL("Checker", `search links: the check stopped: ${String(e.message).split("\n")[0]}`);
  }
  report("Search", "search", errors);
  await page.close();
  log(`search: ${queries.map((q) => q.join(" ")).join(", ")} checked`);
}

// ---- a state's current page ----
const GROUPS = [["in committee", [0]], ["passed one or both houses", [2, 3, 4]], ["signed or vetoed", [5, 6]]];
async function statePage(code, quick, counts, today, keyboard) {
  const where = code.toUpperCase();
  const url = BASE + code + "/";
  const errors = [];
  const page = await newPage(errors);
  try {
    const resp = await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 }).catch((e) => null);
    if (!resp || resp.status() !== 200) { FAIL("Pages load", `${where}: ${url} answered ${resp ? "HTTP " + resp.status() : "nothing"}`); return; }
    const ready = await page.waitForFunction(() => document.documentElement.classList.contains("ready") && typeof BILLS !== "undefined",
      { timeout: 45000 }).then(() => true).catch(() => false);
    if (!ready) { FAIL("Pages load", `${where}: the page never finished loading`); report("Script errors", where, errors); return; }
    // The bill data (a separate file, 14 MB for Congress) can fail to arrive; the page then says so instead of a list.
    const noData = async (when) => {
      const msg = await page.evaluate(() => (DATA ? "" : document.getElementById("list")?.textContent.trim() || "no data"));
      if (msg) FAIL("Pages load", `${where}${when}: ${msg}`);
      return !!msg;
    };
    if (await noData("")) { report("Script errors", where, errors); return; }

    // 1. Freshness and the count of bills.
    // (Bill numbers, not records: joining a House and a Senate bill into one record, states/twins.py, keeps both numbers,
    // and counting records read each new pairing as lost bills: TX, WA, FL, HI, MD on 2026-11-30.)
    const info = await page.evaluate(() => ({ fetched: DATA.fetched, session: DATA.session, current: DATA.current,
      bills: BILLS.reduce((n, b) => n + (b.nums?.length || 1), 0),
      label: document.getElementById("notice")?.textContent || "" }));   // ("Updated ...", or "Last updated ..." when late)
    const tz = TZ[code];
    const when = tz && zoned(info.fetched, tz);
    if (!when) FAIL("Freshness", `${where}: no "updated" time (DATA.fetched = ${JSON.stringify(info.fetched)}${tz ? "" : ", no TIMEZONE in its profile.py"})`);
    else {
      const hours = (Date.now() - when) / 3600000;
      const limit = quick ? QUICK_HOURS : ALL_HOURS;
      const place = `${tz.replace(/.*\//, "").replace(/_/g, " ")} time`;
      if (quick && CHECKED[code]) {
        // Quiet states: the download is what must be recent; the page may show a mark up to 12 hours older than it.
        const since = (Date.now() - CHECKED[code]) / 3600000;
        if (since > limit) FAIL("Freshness", `${where}: last successful download ${since.toFixed(1)} hours ago; limit ${limit} hours (quick lane)`);
        else if (hours > limit + MARK_HOURS) FAIL("Freshness", `${where}: updated ${info.fetched} (${place}), ${hours.toFixed(1)} hours ago, though its download succeeded ${since.toFixed(1)} hours ago: the publish isn't carrying the new copy`);
      } else if (hours > limit) (KNOWN_OUT[code] && new Date() < new Date(KNOWN_OUT[code].until) ? LOOK : FAIL)("Freshness", `${where}: ${KNOWN_OUT[code] && new Date() < new Date(KNOWN_OUT[code].until) ? `known outage until ${KNOWN_OUT[code].until} (${KNOWN_OUT[code].why}); ` : ""}updated ${info.fetched} (${place}), ${hours.toFixed(1)} hours ago; limit ${limit} hours${quick ? " (quick lane)" : ""}${FAILED[code] ? `; its download failed in every recent run read (the last ${((Date.now() - FAILED[code]) / 3600000).toFixed(1)} hours ago; the job stays green: see its Download step's log)` : ""}`);
      if (hours < -1) LOOK("Freshness", `${where}: "updated" time ${info.fetched} is in the future`);
    }
    if (!/updated/i.test(info.label)) LOOK("Freshness", `${where}: the line under the tabs doesn't say when it was updated`);
    // Compared with the last count from an earlier day (a second run the same day compares with the same one).
    const prev = counts[code];
    const base = prev && (prev.date < today ? prev : prev.before);
    // (Each count keeps its session: on January 1, 2027 the day's second run compared New York's 740 bills of 2027 with
    // 2025's 21,128.)
    if (base && base.session === info.session && info.bills < base.bills * (1 - DROP))
      FAIL("Bill counts", `${where}: ${info.bills} bills in ${info.session}, down from ${base.bills} on ${base.date} (${Math.round(100 - 100 * info.bills / base.bills)}% fewer)`);
    if (!info.bills) FAIL("Bill counts", `${where}: the ${info.session} page has no bills`);
    counts[code] = !prev || prev.date < today || prev.session !== info.session
      ? { session: info.session, bills: info.bills, date: today, before: prev && prev.date < today ? { date: prev.date, bills: prev.bills, session: prev.session } : prev?.before }
      : { ...prev, bills: info.bills };
    report("Script errors", `${where} on load`, errors);
    // The place's Issues and Rules tabs (2026-12-31, the owner: one row for its bills, issues and rules; build_data.py's
    // frame_tabs()): Issues on every state's page, linking to /<st>/issues/; Rules where the site has the place's rules
    // (/rules/places.json), linking to /<st>/rules/, and nowhere else.
    const tb = await page.evaluate(async (c) => {
      const n = await fetch("/rules/places.json").then((r) => r.json()).catch(() => ({}));
      const href = (id) => { const a = document.querySelector(`#${id}:not([hidden])`); return a ? new URL(a.href).pathname : ""; };
      return { has: !!n[c], issues: href("tabIssues"), rules: href("tabRules") };
    }, code);
    if (code.length === 2 && tb.issues !== `/${code}/issues/`) FAIL("State pages", `${where}: no Issues tab linking to /${code}/issues/${tb.issues ? ` (it links to ${tb.issues})` : ""}`);
    if (tb.has && tb.rules !== `/${code}/rules/`) FAIL("State pages", `${where}: no Rules tab linking to /${code}/rules/${tb.rules ? ` (it links to ${tb.rules})` : ""}`);
    if (!tb.has && tb.rules) FAIL("State pages", `${where}: a Rules tab, but /rules/places.json has no rules for it`);

    log(`${where}: loaded`);
    // 2. Tabs: each one shows its view, then back to Bills.
    const tabs = await page.$$eval(".view-tab[data-view]", (ts) => ts.filter((t) => !t.hidden && t.offsetParent).map((t) => t.dataset.view));
    for (const v of [...tabs.filter((v) => v !== "bills"), "bills"]) {
      await page.click(`.view-tab[data-view="${v}"]`);
      await sleep(v === "stats" ? 1200 : 300);
      const shown = await page.evaluate((v) => { const el = document.getElementById("view-" + v); return !!el && !el.hidden; }, v);
      if (!shown) FAIL("Tabs", `${where}: the ${v} tab doesn't show its view`);
      report("Script errors", `${where} after the ${v} tab`, errors);
    }
    for (const v of ["bills", "watch", "stats", "how"]) if (!tabs.includes(v)) LOOK("Tabs", `${where}: no ${v} tab`);

    log(`${where}: tabs done`);
    // Bills at three stages, chosen with the "Where it is now" filter as a visitor would.
    const opened = [];
    for (const [name, stages] of GROUPS) {
      const k = await page.evaluate((stages) => {
        const rows = [...document.querySelectorAll("#pipeline button.srow[data-k]")];
        const r = rows.filter((b) => stages.includes(+b.dataset.k) && +(b.querySelector(".sn")?.textContent || "0").replace(/,/g, "") > 0);
        return r.length ? r[0].dataset.k : null;
      }, stages);
      if (k == null) { opened.push(null); continue; }
      await page.click(`#pipeline button.srow[data-k="${k}"]`);
      await sleep(400);
      const bill = await page.evaluate(() => {
        const d = document.querySelector("#list details.bill");
        if (!d) return null;
        // Into the middle of the window: scrolled to the top, the sticky results bar can sit over it.
        d.scrollIntoView({ block: "center" });
        return d.dataset.idx;
      });
      if (bill == null) FAIL("Bills", `${where}: the "${name}" stage filter shows no bills though its count isn't 0`);
      else {
        // (The title, as a visitor opens a bill: the number has the link to the bill's own page laid over it, and a click
        // there left the page: "BILLS is not defined" for New York City, 2026-12-21.)
        await page.click(`#list details.bill[data-idx="${bill}"] > summary .title`);
        // A big bill's panel (a state budget) can take a few seconds to fill on a slow machine.
        const ok = await page.waitForFunction((i) => { const d = document.querySelector(`#list details.bill[data-idx="${i}"]`); return d && d.open && d.querySelector(".detail").textContent.trim().length > 20; },
          { timeout: 10000, polling: 250 }, bill).then(() => true).catch(() => false);
        const num = await page.evaluate((i) => BILLS[i]?.nums?.join(" / "), bill);
        if (!ok) FAIL("Bills", `${where}: ${num} (${name}) doesn't open, or its panel is empty`);
        opened.push({ k, bill, num, name });
        report("Script errors", `${where} opening ${num} (${name})`, errors);
        await page.click(`#list details.bill[data-idx="${bill}"] > summary .title`).catch(() => {});
      }
      await page.click(`#pipeline button.srow[data-k="${k}"]`);  // the filter off again
      await sleep(300);
    }
    if (!opened.some(Boolean)) FAIL("Bills", `${where}: no bill could be opened`);

    log(`${where}: bills done`);
    // 3. Accessibility: Bills with a bill open, and Statistics, light and dark.
    const first = opened.find(Boolean);
    const openOne = async () => {
      if (!first) return;
      await page.click(`.view-tab[data-view="bills"]`);
      await page.click(`#pipeline button.srow[data-k="${first.k}"]`);
      await sleep(300);
      await page.evaluate((i) => { const d = document.querySelector(`#list details.bill[data-idx="${i}"]`) || document.querySelector("#list details.bill"); if (d && !d.open) d.querySelector("summary").click(); }, first.bill);
      await sleep(800);
    };
    if (AXE_ON) {
      await openOne();
      // Bill rows past the tenth repeat the first ten's markup; taken out (the page is reloaded after), axe takes a
      // fraction of the time.
      await page.evaluate(() => { for (const d of [...document.querySelectorAll("#list details.bill")].slice(10)) d.remove(); });
      for (const theme of ["light", "dark"]) { await setTheme(page, theme); await runAxe(page, `${where} Bills (${theme})`, theme === "dark"); }
      if (tabs.includes("stats")) {
        await page.click(`.view-tab[data-view="stats"]`);
        await sleep(1200);
        for (const theme of ["light", "dark"]) { await setTheme(page, theme); await runAxe(page, `${where} Statistics (${theme})`, theme === "dark"); }
      }
      await setTheme(page, "light");
      report("Script errors", `${where} during the accessibility check`, errors);
      await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });
      await page.waitForFunction(() => document.documentElement.classList.contains("ready"), { timeout: 45000 });
      if (await noData(" (loaded again after the accessibility check)")) { report("Script errors", where, errors); return; }
    }

    log(`${where}: axe done`);
    // Phone width: no sideways scroll with each bill open.
    // Changing isMobile makes Chrome load the page again: wait for its data before clicking (Congress's 14 MB file took
    // longer than the half second this once waited, and the tabs ran without data: "Cannot read properties of null").
    // With legislators chosen, as a visitor who looked them up: the header's "Your legislators: ..." line made Congress's
    // page 554px wide (2026-11-29), unseen here while none were chosen. (The page loads again below, reading them.)
    await page.evaluate(() => {
      const s = LEGS.find((L) => L.house === "S"), a = LEGS.find((L) => L.house === LOW);
      try { if (s && a) localStorage.setItem(STORE + "reps", JSON.stringify({ S: s.district, [LOW]: a.district })); } catch (e) {}
    });
    await page.setViewport({ width: 375, height: 800, isMobile: true, hasTouch: true });
    await sleep(500);
    await page.waitForFunction(() => document.readyState === "complete" && document.documentElement.classList.contains("ready"), { timeout: 45000 });
    if (await noData(" (at phone width)")) { report("Script errors", where, errors); return; }
    for (const o of opened.filter(Boolean)) {
      const w = await page.evaluate(async (o) => {
        document.querySelector('.view-tab[data-view="bills"]').click();
        const row = document.querySelector(`#pipeline button.srow[data-k="${o.k}"]`);
        if (row && row.getAttribute("aria-pressed") !== "true") row.click();
        await new Promise((r) => setTimeout(r, 400));
        const d = document.querySelector(`#list details.bill[data-idx="${o.bill}"]`) || document.querySelector("#list details.bill");
        if (d && !d.open) d.querySelector("summary").click();
        await new Promise((r) => setTimeout(r, 800));
        const sw = document.documentElement.scrollWidth;
        // What sticks out: the outermost elements past the right edge (their parent fits), and the bill they're in.
        const out = (e) => e.getBoundingClientRect().right > 376;
        const wide = sw > 375 ? [...document.querySelectorAll("body *")].filter((e) => e.offsetParent && out(e) && !(e.parentElement && out(e.parentElement)))
          .slice(0, 3).map((e) => {
            const row = e.closest("details.bill");
            const num = row ? BILLS[row.dataset.idx]?.nums?.[0] + "'s " : "";
            return `${num}${e.tagName.toLowerCase()}${e.id ? "#" + e.id : ""}${e.className && typeof e.className === "string" ? "." + e.className.trim().split(/\s+/).join(".") : ""} "${e.textContent.trim().slice(0, 60)}" (${Math.round(e.getBoundingClientRect().right)}px)`;
          }) : [];
        if (d && d.open) d.querySelector("summary").click();
        const again = document.querySelector(`#pipeline button.srow[data-k="${o.k}"]`);  // the list is drawn anew on each change
        if (again && again.getAttribute("aria-pressed") === "true") again.click();
        return { sw, wide };
      }, o);
      if (w.sw > 375) { FAIL("Phone width", `${where}: with ${o.num} (${o.name}) open, the page is ${w.sw}px wide at 375px; sticking out: ${w.wide.join("; ")}`); break; }
    }
    report("Script errors", `${where} at phone width`, errors);
    await page.setViewport({ width: 1200, height: 900 });

    log(`${where}: phone width done`);
    if (keyboard) await stateKeyboard(page, url, where);
    report("Script errors", `${where} keyboard test`, errors);
  } catch (e) {
    FAIL("Checker", `${where}: the check stopped: ${String(e.message).split("\n")[0]}`);
  } finally {
    await page.close().catch(() => {});
  }
}

// Keyboard on one state page: Tab reaches the tabs, the filters and a bill row; Enter and Space work them.
async function stateKeyboard(page, url, where) {
  await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });
  await page.waitForFunction(() => document.documentElement.classList.contains("ready"), { timeout: 45000 });
  const reached = new Set();
  for (let i = 0; i < 400 && reached.size < 3; i++) {
    await page.keyboard.press("Tab");
    const k = await page.evaluate(() => {
      const a = document.activeElement;
      return a.classList.contains("view-tab") ? "tabs" : a.closest("#side, #pipeline") ? "filters" : a.closest("#list details.bill") ? "bill" : "";
    });
    if (k) reached.add(k);
  }
  for (const [k, name] of [["tabs", "the tabs"], ["filters", "the filters"], ["bill", "a bill row"]])
    if (!reached.has(k)) FAIL("Keyboard", `${where}: Tab never reaches ${name} (400 presses)`);
  const key = async (sel, k) => { await page.focus(sel); await page.keyboard.press(k); await sleep(400); };
  await key('.view-tab[data-view="stats"]', "Enter");
  if (!(await page.evaluate(() => !document.getElementById("view-stats").hidden))) FAIL("Keyboard", `${where}: Enter on the Statistics tab doesn't open it`);
  await key('.view-tab[data-view="bills"]', "Space");
  if (!(await page.evaluate(() => !document.getElementById("view-bills").hidden))) FAIL("Keyboard", `${where}: Space on the Bills tab doesn't open it`);
  const row = await page.evaluate(() => { const b = [...document.querySelectorAll("#pipeline button.srow[data-k]")].find((b) => +(b.querySelector(".sn")?.textContent || "0").replace(/,/g, "") > 0); return b ? b.dataset.k : null; });
  if (row != null) {
    const sel = `#pipeline button.srow[data-k="${row}"]`;
    await key(sel, "Space");
    if ((await page.$eval(sel, (b) => b.getAttribute("aria-pressed"))) !== "true") FAIL("Keyboard", `${where}: Space on a "Where it is now" filter doesn't turn it on`);
    await key(sel, "Enter");
    if ((await page.$eval(sel, (b) => b.getAttribute("aria-pressed"))) !== "false") FAIL("Keyboard", `${where}: Enter on a "Where it is now" filter doesn't turn it off`);
  }
  await key("#list details.bill > summary", "Enter");
  if (!(await page.$eval("#list details.bill", (d) => d.open))) FAIL("Keyboard", `${where}: Enter on a bill row doesn't open it`);
  else {
    const focusIn = await page.evaluate(() => {
      const s = document.querySelector("#list details.bill > summary");
      return document.activeElement === s;
    });
    if (!focusIn) LOOK("Keyboard", `${where}: opening a bill with Enter moves focus away from its row`);
    await key("#list details.bill > summary", "Space");
    if (await page.$eval("#list details.bill", (d) => d.open)) FAIL("Keyboard", `${where}: Space on an open bill row doesn't close it`);
  }
}

// ---- main ----
(async () => {
  if (!CHROME) { console.log("FAIL  Checker: no Chrome found (set CHROME)"); process.exit(2); }
  const quick = quickLane();
  let counts = {};
  try { counts = JSON.parse(fs.readFileSync(COUNTS, "utf8")); } catch (e) { LOOK("Bill counts", `no earlier counts (${COUNTS}): this run only records them`); }
  const today = new Date().toISOString().slice(0, 10);
  browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--no-sandbox", "--disable-gpu", "--lang=en-US"] });
  const { states } = await frontPage();
  log(`front page: ${states.length} states; quick lane (${quick.note}): ${[...quick.codes].sort().join(" ") || "none"}`);
  await searchLinks(ONLY ? states.filter((s) => ONLY.includes(s)) : states);
  if (!flag("no-national")) { log("the national pages"); await nationalPages(); log("visit counts"); await countedPages(); }
  // A different starting state each day, so if time runs short, a different set goes without axe.
  const listed = ONLY ? states.filter((s) => ONLY.includes(s)) : states;
  const day = Math.floor(Date.now() / 86400000);
  const todo = listed.map((_, i) => listed[(i + day) % listed.length]);
  if (ONLY) for (const s of ONLY) if (!states.includes(s)) FAIL("Pages load", `${s.toUpperCase()}: not on the front page`);
  const skipped = [];
  const keyState = todo.includes(KEY_STATE) ? KEY_STATE : todo[0];
  for (const code of todo) {
    if (Date.now() > DEADLINE) { skipped.push(code); continue; }
    log(`checking ${code}`);
    await statePage(code, quick.codes.has(code), counts, today, code === keyState);
    await sleep(PAUSE);
  }
  if (skipped.length) FAIL("Checker", `ran out of time; not checked: ${skipped.join(", ")}`);
  if (axeSkipped.size) LOOK("Accessibility", `axe-core ran out of time and wasn't run for: ${[...axeSkipped].join(", ")}`);
  await browser.close();
  fs.mkdirSync(path.dirname(COUNTS), { recursive: true });
  fs.writeFileSync(COUNTS, JSON.stringify(counts, null, 1));

  // Accessibility, worst first.
  const rules = [...axeFound.entries()].sort((a, b) => (IMPACT[b[1].impact] - IMPACT[a[1].impact]) || b[1].nodes - a[1].nodes);
  for (const [id, e] of rules) {
    const pages = [...e.pages];
    const line = `[${e.impact}] ${id}: ${e.help}. ${e.nodes} elements on ${pages.length} pages (${pages.slice(0, 6).join("; ")}${pages.length > 6 ? " ..." : ""})` +
      (e.pairs ? Object.entries(e.pairs).sort((a, b) => b[1].n - a[1].n).map(([pair, c]) => `\n          ${pair}: ${c.n}, e.g. ${c.el}`).join("")
        : e.examples.map((x) => `\n          e.g. ${x}`).join(""));
    (IMPACT[e.impact] >= 3 ? FAIL : LOOK)("Accessibility (axe-core)", line);
  }

  // A publish that goes live while the check runs replaces the data files (data/v/, named by their contents), so a page
  // loaded just before it asks for files that are gone; a visitor's page then re-reads its own page for the new names
  // (tracker.html's rename()), but the check has already seen the 404, and a page loading across the switch can time
  // out. Those are a LOOK when an upload finished in the ten minutes before (2026-12-29: one finished at 19:01:04 UTC,
  // a minute into the check: three 404s and a search link's timeout, all fine on a second run).
  const racy = ([g, m]) => /HTTP 404: \S*\/data\/v\//.test(m) || (g === "Checker" && /timeout|net::ERR_/i.test(m));
  if (fails.some(racy)) {
    let ups = null;
    try { ups = deploysBetween(t0 - 10 * 60000, Date.now()); }
    catch (e) { LOOK("Checker", `couldn't read publish.yml's uploads with gh (${String(e.message).split("\n")[0]}), to tell a publish during the check from a missing file`); }
    for (const f of fails.filter(racy)) {
      const up = (ups || []).filter((t) => t <= f[2] && t >= f[2] - 10 * 60000).pop();
      if (!up) continue;
      fails.splice(fails.indexOf(f), 1);
      LOOK(f[0], `${f[1]} (a publish went live at ${new Date(up).toISOString().slice(11, 19)} UTC, during the check, and replaced files that pages loaded just before it then asked for)`);
    }
  }

  const order = ["Pages load", "Freshness", "Bill counts", "Script errors", "Front page", "National pages", "Search", "Tabs", "Bills", "Phone width",
    "Accessibility (axe-core)", "Accessibility", "Keyboard", "Map text equivalents", "Checker"];
  const print = (kind, list) => {
    const groups = {};
    for (const [g, m] of list) (groups[g] ||= []).push(m);
    const out = [];
    for (const g of [...order, ...Object.keys(groups).filter((g) => !order.includes(g))]) {
      if (!groups[g]) continue;
      out.push(`${kind}  ${g} (${groups[g].length})`);
      for (const m of groups[g]) out.push(`      ${m}`);
    }
    return out;
  };
  const minutes = ((Date.now() - t0) / 60000).toFixed(1);
  const text = [`Site check of ${BASE}: ${todo.length - skipped.length} states and the front page in ${minutes} minutes.`,
    fails.length ? `${fails.length} problem${fails.length > 1 ? "s" : ""}:` : "No problems.", ...print("FAIL", fails),
    ...(looks.length ? ["", "To look at:", ...print("LOOK", looks)] : [])].join("\n");
  console.log(text);
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, "```\n" + text + "\n```\n");
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.log("FAIL  Checker: " + (e.stack || e)); process.exit(2); });
