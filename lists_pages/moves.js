// What the bill emails count as a bill moving (notes/email-alerts.md; 2026-12-10, the owner), from its record, in one copy:
// billlabels.js runs it in the build over a live session's bills, build_data.py's write_moves() writes the recent ones to
// data/moves.json, and the emails Worker (alerts_worker/) reads that.
//   BillMoves.make(S, {BF, WR, BillFacts, today}).of(b, since) -> [[kind, day, words], ...], oldest first: the steps from
//     the day `since` on. kind: "law", "veto", "gov", "override", "pass", "voters", "fail", "comm" (a committee's vote), "agree" (the houses settling their versions),
//     "amend" (its text changed), "died".
//   .ended(b, x, day) -> ["ended", day, words] for a bill that died when its session ended (billlabels.js says when), or null.
//   .next(b) -> [step, words] for what comes next ("gov", "floor", "comm", "agree", "voters"), or null when the bill can't
//     move or the record doesn't say.
// Never: introduction, referrals, readings, calendars, the other house receiving it, sponsors, fiscal notes, law numbers,
// an amendment only filed. (Hearings come from the agendas, not from here: write_moves().)
const BillMoves = (() => {
  // The steps the bill's own dates give, already checked in every state (test/data_check.py), so no state's wording is read.
  const dated = (S, b) => {
    const D = b.dates || {}, out = [], hs = S.houses || {}, keys = Object.keys(hs), low = keys.find((h) => h !== "S") || "A";
    const ex = (S.executive && S.executive.the) || "the governor", Ex = ex[0].toUpperCase() + ex.slice(1);
    for (const [h, all] of [["S", D.passSAll], [low, D.passAAll]]) {
      if (keys.length === 1 && h === "S") continue;
      for (const d of all || []) out.push(["pass", d, `Passed the ${hs[h] || h}`]);
    }
    if (D.deliv && b.stage >= 4) out.push(["gov", D.deliv, `Sent to ${ex}`]);
    if (D.signed && b.stage === 5) out.push(["law", D.signed, "Became law"]);
    if (D.vetoed && b.stage === 6) out.push(["veto", D.vetoed, `${Ex} vetoed it`]);
    return out;
  };
  // The rest, from the history's lines (the legislature's words, or the plain ones).
  const REF = /^(?:re-?)?(?:referred|committed|recommitted|assigned|sent)\b|^(?:first|second|third|1st|2nd|3rd) read/i;
  const NOT = /\b(?:fiscal|title amendment|filed|offered|proposed|printed|received|requested|scheduled|placed on|calendar|agenda|notice|deferred|postponed|carried over|withdrawn from|pending|motion to reconsider|reading copy|engross|enroll|co-?sponsor)/i;
  const RULES = [
    ["override", /\boverr?(?:ode|id(?:den|e))\b|\bnotwithstanding the objections\b/i],
    ["agree", /\bconference (?:committee )?report\b.{0,30}\b(?:adopted|agreed|approved|accepted|passed)|\badopted the conference|^(?:house |senate |assembly )?concurred\b|\bconcurred in\b.{0,40}\bamendments?|\bconcurs? (?:in|with)\b/i],
    ["fail", /^(?:failed|defeated|rejected|lost)\b|\b(?:bill|measure|third reading|final passage|final vote) (?:failed|defeated|rejected|lost)\b|\bfailed (?:to pass|of (?:passage|adoption)|passage|in committee|3rd reading|third reading|on (?:third|3rd|final))|\bdo not pass\b|\binexpedient to legislate.{0,12}(?:MA|RC|VV|adopted)|\bpassed by indefinitely\b|\bought not to pass\b.{0,20}accepted/i],
    ["died", /^(?:bill )?(?:died|withdrawn|stricken|tabled indefinitely|indefinitely postponed|postponed indefinitely|laid on the table)\b|\bdied in\b|\bpostponed? indefinitely\b|\benacting clause stricken\b|\bleft in\b.{0,40}\bcommittee|^sine die\b/i],
    ["comm", /^(?:approved (?:by|with changes|as a rewritten)|reported(?! (?:to|for) calendar)|ordered reported|voted? (?:do|to)|favorabl|released from|passed (?:out of )?.{0,40}committee|do pass)|\bdo pass\b|\b(?:reported|recommend(?:s|ed)?) (?:favorabl|out|with|without|do|by|from|passage|bill|and)|\bfavorabl[ey] (?:report|by|with)|\bcommittee (?:approved|voted|report(?:ed)?\b(?!.*\bno\b))|\bcommittee (?:substitute )?favorabl|\bapproved by (?:a |the )?[\w ,&-]*committee/i],
    ["amend", /\bamend(?:ed|ment|ments)\b.{0,60}\b(?:adopted|agreed to|approved|passed|accepted|carried|concurred)\b|\b(?:adopted|agreed to|approved|concurred in|adopts?)\b.{0,40}\bamendments?\b|^amended\b|^committee substitute (?:adopted|agreed)|\bsubstitute (?:adopted|agreed to)|\breplaced its text\b/i],
  ];
  function make(S, { BF, WR, BillFacts, today }) {
    const routine = S.routine || BillFacts.ROUTINE;
    const acts = (b) => (b.vers || []).flatMap((v) => v.actions || []);
    function kindOf(t, w) {
      // (A new year sends New York's bills back to the house they started in; New Hampshire's minority report, and a motion
      // to kill a bill that failed, "MF"; an agenda's or deadline's own notices.)
      if (/has to pass it again|^minority committee report|inexpedient to legislate.{0,12}\bMF\b/i.test(w)) return "";
      if (/^no\b.{0,20}\bcommittee report by the deadline/i.test(w) || /^refer(?:red)? (?:for|to) interim study.{0,12}\bMA\b/i.test(t)) return "died";
      for (const [k, re] of RULES) {
        if (!re.test(t) && !re.test(w)) continue;
        if (k === "amend" && (NOT.test(t) || /\b(?:fail|reject|not agreed|lost|withdrawn|tabled)/i.test(t))) return "";
        if (k === "comm" && (NOT.test(t) && !/\bdo pass|favorabl|voted|reported\b/i.test(t) || /\bsub-?committee\b/i.test(t) && !/report|recommend/i.test(t))) return "";
        if ((k === "fail" || k === "died") && /\b(?:amendment|motion|floor amdt|suspen|reconsider|adjourn|substitute)/i.test(t)) return "";
        return k;
      }
      return "";
    }
    function of(b, since) {
      const all = acts(b), out = dated(S, b).filter(([, d]) => d >= since);
      const has = (k, d) => out.some((x) => x[1] === d && x[0] === k);
      for (const [d, t] of all) {
        if (!d || d < since || d > today() || BillFacts.AUTHORS.test(t) || BillFacts.vetoPaper(t, d, b, all)) continue;
        let w = "";
        try { w = BF.newsWhat(t, d, b); } catch (e) {}
        if (!w || (REF.test(t) && REF.test(w))) continue;
        const k = kindOf(t, w);
        // (The day's passage, signing or veto says it already; a day has one step of a kind.)
        if (!k || has(k, d) || (k === "comm" || k === "amend" || k === "fail") && (has("pass", d) || has("law", d))) continue;
        if (k === "override" && (b.stage === 6 || has("law", d)) && /fail|sustain/i.test(w)) { out.push(["override", d, w]); continue; }
        // (A bill that went on after it didn't die: a step of another kind came later.)
        if (k === "died" && b.stage > 2) continue;
        out.push([k, d, w]);
      }
      // (b.ballotResult: [result, yes %, election day]; its words as the site's.)
      const r = b.ballotResult;
      if (r && r[0] !== "scheduled" && r[2] && r[2] >= since && r[2] <= today()) out.push(["voters", r[2], /^(?:passed|approved)/i.test(r[0]) ? "The voters approved it" : /^(?:failed|rejected)/i.test(r[0]) ? "The voters rejected it" : ""]);
      return out.filter((x) => x[2]).sort((x, y) => x[1].localeCompare(y[1]));
    }
    function next(b, play) {
      const hs = S.houses || {}, keys = Object.keys(hs), uni = keys.length === 1;
      const ex = (S.executive && S.executive.the) || "the governor", Ex = ex[0].toUpperCase() + ex.slice(1);
      if (b.stage === 3 && (BF.toVoters(b) || BF.isAmendment(b))) {
        const x = BF.factsOf(b);
        return x.voted || x.lapsed || (x.amend && !x.second) ? null : ["voters", "It goes to the voters"];
      }
      if (!play || b.stage > 4) return null;
      if (b.stage === 2 && b.differ) return b.conf ? ["agree", "A conference committee writes one version"] : hs[b.differ] ? ["agree", "The two houses have to agree on one version"] : null;
      const now = BillFacts.stepNow(S, BF, b, false);
      if (!now) return null;
      if (now.step === "gov") return b.stage === 4 ? ["gov", `${Ex} signs or vetoes it`] : null;
      if (now.step === "floor") return ["floor", uni ? "A vote of the full legislature" : `A vote of the full ${hs[now.h]}`];
      const c = now.v && now.v.committee;
      if (!c) return null;
      const n = BillFacts.commPlain(c), own = uni || new RegExp(`^(?:${keys.map((h) => hs[h]).join("|")}|Joint)\\b`, "i").test(n);
      return ["comm", `A vote in the ${own ? "" : `${hs[now.h]} `}${/^Committee\b/.test(n) ? n : `${n} Committee`}`];
    }
    // A bill that died with its session, as the site reads it (factsOf()'s x: no longer alive; not ended before it, carried
    // over, passed inside another bill or a special session's): ["ended", day (the session's end), words], else null.
    function ended(b, x, day) {
      if (!day || x.alive || x.up || b.stage > 2 || x.stops || x.carried || x.partOf || WR.special(b)) return null;
      return ["ended", day, "Died when the session ended"];
    }
    return { of, next, ended };
  }
  return { make };
})();
if (typeof module !== "undefined") module.exports = BillMoves;
