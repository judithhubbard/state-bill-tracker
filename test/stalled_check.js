// Stalled pairs as the panel shows them (2026-12-06): a joined pair whose copies each passed only their own house. Runs
// tracker.html's own stalledNote() and stalledLanes() (by name: decl(), as test/wording_check.js) on each such record,
// so test/data_check.py's check_stalled_pairs() can hold the line and the road against the copies' histories.
// stdin: {"profile": profile.js source, "session": 2025, "bills": [{n, stage, vers: [{p, actions}], stalledPair}]}
// stdout: [{n, html, text, lanes: [{h, comm, floor, date}]}], the lanes in the road's order (the lead's own house first).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.join(__dirname, "..");
const page = fs.readFileSync(path.join(REPO, "tracker.html"), "utf8");
const BillFacts = require(path.join(REPO, "lists_pages", "billfacts.js"));
function decl(name) {
  const i = page.search(new RegExp(`\\n(?:async )?function ${name}\\(`));
  if (i >= 0) return page.slice(i + 1, page.indexOf("\n}\n", i) + 2);
  const m = new RegExp(`\\nconst ${name} = [^\\n]*\\n`).exec(page);
  if (!m) throw new Error(`tracker.html has no top-level ${name}`);
  return m[0].slice(1);
}
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const S = BillFacts.runProfile(input.profile, input.session, { c: false });
if (!S) { console.log("[]"); process.exit(0); }
const LOW = Object.keys(S.houses).find((h) => h !== "S");
// (officialLinks() reads the profile's textLinks() through the page's DOM: here, its first address.)
const officialLinks = (b, v) => ({ main: ((S.textLinks?.({ ...b, vers: [v] }) || "").match(/href="([^"]*)"/) || [])[1] || "" });
const ctx = vm.createContext({ STATE: S, HOUSE: S.houses, LOW, UNI: Object.keys(S.houses).length === 1, officialLinks,
  DATE_FMT: new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }) });
// (fmtDate() as tracker.html's: DATE_FMT, "Jan 29, 2026".)
ctx.fmtDate = (d) => { if (!d) return ""; const [y, m, day] = d.split("-").map(Number); return ctx.DATE_FMT.format(new Date(y, m - 1, day)); };
const NAMES = ["esc", "commPlain", "refName", "pairFacts", "pairHouse", "pairCounts", "pairMonth", "stalledNote", "stalledLanes"];
vm.runInContext(NAMES.map(decl).join("\n") + `\nglobalThis.T = { ${NAMES.join(", ")} };`, ctx);
const T = ctx.T;
const out = input.bills.map((b) => {
  const origin = b.vers[0].p[0] === "S" ? "S" : LOW;
  const lanes = (origin === LOW ? [LOW, "S"] : ["S", LOW]).map((h) => ({ h, v: b.vers[0] }));
  const bill = { ...b, nums: b.n, dates: {} };
  const html = T.stalledNote(bill);
  T.stalledLanes(bill, lanes);
  return { n: b.n, html, text: html.replace(/<[^>]+>/g, "").replace(/&amp;/g, "&"), lanes: lanes.map(({ h, comm, floor, date }) => ({ h, comm, floor, date })) };
});
console.log(JSON.stringify(out));
