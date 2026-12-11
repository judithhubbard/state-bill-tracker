// Each bill's status words and watchlist facts, worked out at build time by the same code the state's page runs
// (billfacts.js with watchrules.js and the state's profile.js), for the views that show a bill without its page: the
// status rows (/your-bills/, /list/, the front page's Your bills), the search files and the issue pages.
// build_data.py's bill_labels() runs it: stdin {profile (profile.js's text), session, facts ({c, u, e, v, t}: the facts
// /status.json carries), bills: [the page's shape: stage, comm, passedIn, topics, ballot, title, summary, nums,
// vers [{p, committee, statusDesc, actions}], dates {passS, passA, ...}, earlier [[session, numbers, stage]]]};
// stdin may also carry odds ({steps, odds, waiting}: the session's statistics, a live session's) and omni (the committees,
// "H · Name", whose bills go into omnibus bills); stdout [[words, flags, newsDay, news, odds], ...] in the same order (odds:
// the step's odds as the opened bill says them, or ""; moves: the bill emails', [[[kind, day, words]...], [next step, words], the governor's deadline], or 0) (news: that day's news in plain words, as the state's
// Watchlist tab says it after "New:", BillFacts.make().latestNews()). flags: "e" ended before the session did, "a" a constitutional
// amendment that doesn't go to the governor, "2" its second (or only) passage, "d" the voters have decided it, "r" a
// veto the Legislature can still override, "x" a first passage the next Legislature let die (billfacts.js's lapsedOf()),
// "l" its contents became law inside a larger bill (the Watchlist's "Decided or ended").
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

// (In a context of its own, as in a page: the profile's regular expressions are that context's.)
const ctx = vm.createContext({ console });
vm.runInContext(["watchrules.js", "billfacts.js", "moves.js"].map((f) => fs.readFileSync(path.join(__dirname, f), "utf8")).join("\n")
  + "\n;globalThis.WatchRules = WatchRules; globalThis.BillFacts = BillFacts; globalThis.BillMoves = BillMoves;", ctx);
const { WatchRules, BillFacts, BillMoves } = ctx;

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const f = input.facts || {};
const S = BillFacts.runProfile(input.profile, +input.session, f);
if (!S) { console.error("billlabels.js: the profile didn't run"); process.exit(1); }
const F = { session: +input.session, current: !!f.c, upcoming: !!f.u, lastVote: f.v || "", lastComm: f.m || "", sessionEnd: f.e || {}, timing: (f.t || []).map((v) => ({ lastVote: v })) };
const today = WatchRules.localToday;
const WR = WatchRules.make(S, () => F, { today });
const fmtDate = (d) => (d ? new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "");
const BF = BillFacts.make(S, { WR, facts: () => F, today, fmtDate });
const routine = S.routine || BillFacts.ROUTINE;
// (The bill emails' steps of the last MOVE_DAYS days and what comes next, moves.js; a live or upcoming session's bills only.)
const MOVE_DAYS = 14;
const since = new Date(Date.parse(`${today()}T12:00:00Z`) - MOVE_DAYS * 864e5).toISOString().slice(0, 10);
const BMX = BillMoves.make(S, { BF, WR, BillFacts, today }), BM = F.current || F.upcoming ? BMX : null;
// (And the day the session ended, when that's in the last ENDED_DAYS days, for its bills that died with it, as the site
// reads it: once BillFacts' billsDied() says so, at the session's end (the profile's sessionEnds()) or else its last floor
// vote; a session no longer current whose bills were still alive on December 31 of its last year (New York's), that day.)
const ENDED_DAYS = 45;
let endOn = "";
try {
  const ses = +input.session, end = S.sessionEnds ? S.sessionEnds(ses) : "", y2end = `${WR.lastYear(ses)}-12-31`;
  const died = (Fx, t) => {
    const WRx = WatchRules.make(S, () => Fx, { today: () => t }), BFx = BillFacts.make(S, { WR: WRx, facts: () => Fx, today: () => t, fmtDate });
    return BFx.billsDied() ? (S.floorVotesEnd === false || (end && t > end) ? end : Fx.lastVote) : "";
  };
  const day = F.upcoming ? "" : F.current ? died(F, today()) : died({ ...F, current: true }, y2end) || y2end;
  const from = new Date(Date.parse(`${today()}T12:00:00Z`) - ENDED_DAYS * 864e5).toISOString().slice(0, 10);
  if (/^\d{4}-\d\d-\d\d$/.test(day || "") && day <= today() && day >= from) endOn = day;
} catch (e) { endOn = ""; }
const out = input.bills.map((b) => {
  b.dates = b.dates || {};
  b.topics = b.topics || [];
  const x = BF.factsOf(b);
  let veto = false;
  try { veto = !!S.vetoReturns?.(b)?.live; } catch (e) {}
  // "p": still in play, as the state page's "Still in play" counts it (2026-11-28, for the front page search's menu): a
  // live or prefiled session's bill that can still move: not ended, not a dead first passage, not decided by the voters;
  // before the session's floor votes are over every stage up to the governor, after them only bills past both houses.
  let over = false;
  try { over = WR.floorVotesOver(); } catch (e) {}
  const play = (x.current || x.up) && b.stage <= 4 && !x.stops && !x.lapsed && !x.voted && (b.stage >= 3 || x.up || (x.alive && (!over || WR.special(b) === "live")));
  const flags = (x.stops ? "e" : "") + (x.amend ? "a" : "") + (x.second ? "2" : "") + (x.voted ? "d" : "") + (veto ? "r" : "") + (x.lapsed ? "x" : "") + (play ? "p" : "") + (x.partOf ? "l" : "");
  let news = "";
  try { news = BF.latestNews(b, routine); } catch (e) {}
  // The step's odds, as the opened bill's "Next:" block says them (BillFacts.oddsLine()), for a bill of a live session
  // that can still move, where the row can tell the step (BillFacts.stepNow(); "" where it can't, or the step's
  // committee puts bills into an omnibus bill: only the page says that). 2026-12-08, the owner.
  let odds = "";
  try {
    let fold = false;
    try { fold = !!BF.foldOf(b); } catch (e) {}
    if (play && !x.up && b.stage <= 4 && !(WR.special(b) && b.stage < 3) && !fold && input.odds) {
      const now = BillFacts.stepNow(S, BF, b, false);
      const omni = now?.step === "comm" && input.omni?.includes(`${now.h} · ${now.v?.committee || ""}`);
      if (now && !omni) odds = BillFacts.oddsLine(S, input.odds, b, now, { narrow: !!b.narrow, amend: BF.isAmendment(b), voters: BF.toVoters(b) });
    }
  } catch (e) { odds = ""; }
  let moves = 0;
  try {
    if (BM || endOn) {
      const m = BM ? BM.of(b, since) : [], up = BM && (b.vers || []).length ? BM.next(b, play) : null;
      const e = endOn ? BMX.ended(b, x, endOn) : null;
      if (e && !m.some((s) => s[0] === "died")) m.push(e);
      let due = "";
      try { due = b.stage === 4 && x.current ? S.govDeadline(b.dates.deliv, +input.session, !!BillFacts.specialOf(S.code, b.vers[0].p)) || "" : ""; } catch (e) {}
      if (m.length || up) moves = [m, up, due];
    }
  } catch (e) { moves = 0; }
  return [BillFacts.words(S, x), flags, BillFacts.newsDay((b.vers || []).flatMap((v) => v.actions || []), routine, b), news, odds, moves];
});
process.stdout.write(JSON.stringify(out));
