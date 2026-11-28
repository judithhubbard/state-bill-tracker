// Each bill's latest real step's day, by the page's own rule (billfacts.js's realStep(): not paperwork), for the list's
// "Latest step" sort: build_data.py puts it in the list part ("news"), so sorting needs no histories.
// stdin {profile (the state's STATE source), session, facts {c, u}, bills: [{stage, last, vers: [{actions}], ...}]}
// stdout ["YYYY-MM-DD", ...] in the same order.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ctx = vm.createContext({ console });
vm.runInContext(["watchrules.js", "billfacts.js"].map((f) => fs.readFileSync(path.join(__dirname, f), "utf8")).join("\n")
  + "\n;globalThis.WatchRules = WatchRules; globalThis.BillFacts = BillFacts;", ctx);
const { WatchRules, BillFacts } = ctx;

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const f = input.facts || {};
const S = BillFacts.runProfile(input.profile, +input.session, f);
if (!S) { console.error("realsteps.js: the profile didn't run"); process.exit(1); }
const F = { session: +input.session, current: !!f.c, upcoming: !!f.u, lastVote: "", lastComm: "", sessionEnd: {}, timing: [] };
const today = WatchRules.localToday;
const WR = WatchRules.make(S, () => F, { today });
const BF = BillFacts.make(S, { WR, facts: () => F, today, fmtDate: (d) => d || "" });
process.stdout.write(JSON.stringify(input.bills.map((b) => {
  b.dates = b.dates || {};
  b.topics = b.topics || [];
  try { return BF.realStep(b)[0] || b.last || ""; } catch (e) { return b.last || ""; }
})));
