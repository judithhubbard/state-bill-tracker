// Each older bill's page on the legislature's own site, for the issue pages' older years (build_data.py's light_urls()):
// the state's profile's STATE.billUrl(number, session), run as on a page for that session (DATA.session), as the bill
// panel's "This bill in other sessions" links do. stdin {profile, session, current, nums}; stdout [url or "", ...].
// An address is left out (""), so the bill shows as plain text, when it can't be the bill's own page for that session:
// the same address for another bill (a search page: Arizona, Georgia, Michigan), the same as the bill's in the current
// session (a profile that ignores the session), not a web address, or an aggregator's (LegiScan), not the legislature's.
// With "own": true (a session's own bills, for their bill pages' schema.org sameAs: build_data.py's bill_urls()), the
// current-session comparison is skipped and no aggregator's address is asked for in its place (oldBillUrl).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync(path.join(__dirname, "billfacts.js"), "utf8") + "\n;globalThis.BillFacts = BillFacts;", ctx);
const { BillFacts } = ctx;

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const session = +input.session, current = +input.current;
const own = !!input.own;
const S = BillFacts.runProfile(input.profile, session, { c: own && session >= current, u: own && session > current });
const C = BillFacts.runProfile(input.profile, current, { c: true, u: false });
if (!S || !C) { console.error("billurls.js: the profile didn't run"); process.exit(1); }
// (A profile whose billUrl is an aggregator's may name the legislature's own document for an older bill as oldBillUrl:
// Rhode Island's bill text as introduced, 2026-11-29.)
const url = (X, p, s) => {
  try {
    const f = !own && typeof X.oldBillUrl === "function" ? X.oldBillUrl : X.billUrl;
    return typeof f === "function" ? String(f(p, s) || "") : "";
  } catch (e) { return ""; }
};
// Another bill's number: the last run of digits plus one ("HB0109" -> "HB0110").
const other = (p) => p.replace(/(\d+)(?!.*\d)/, (d) => String(+d + 1).padStart(d.length, "0"));
const out = (input.nums || []).map((p) => {
  const u = url(S, p, session);
  if (!/^https?:\/\//.test(u) || /legiscan\.com/i.test(u)) return "";
  if (u === url(S, other(p), session) || (!own && u === url(C, p, current))) return "";
  return u;
});
process.stdout.write(JSON.stringify(out));
