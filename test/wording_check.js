// The lines the site writes in its own words, checked against the official record they stand for. tracker.html's History
// says "Returned to the Assembly's floor calendar for the new year", "Approved by committee and sent to the floor",
// "Approved by the Senate Judiciary Committee · 4–3", "Signed into law"; each is worked out from the record, and each was
// once wrong for some state (2026-11-23: New York's Assembly bills "Sent back to committee" while on the floor calendar;
// California's failed committee votes and votes to reconsider "Approved by"; Alabama's laws "Signed into law" with no
// signature in the record; New York Senate bills discharged from committee "Approved by committee").
// test/data_check.py runs this for each state, with the state's bills as the page sees them on stdin:
//   {"profile": profile.js source, "session": 2025, "current": true, "bills": [{n, stage, dates, vers: [{p, actions:
//   [[day, text]]}], votes: [[house, kind, committee, day, yes, no, result]]}]}
// and prints one JSON object: {"fails": [...], "looks": [...]} (each a sentence; data_check.py says them as FAIL / LOOK).
// The page's own code is run (tracker.html's declarations, by name: decl()), not a copy of it.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO = path.join(__dirname, "..");
const page = fs.readFileSync(path.join(REPO, "tracker.html"), "utf8");
const BillFacts = require(path.join(REPO, "lists_pages", "billfacts.js"));

// A top-level declaration's text in tracker.html (as test/ports_check.js reads them): "function NAME(...) {" to its
// closing "}" at a line's start, a "const NAME = {" to its "};" at a line's start, or a one-line "const NAME = ...".
function decl(name) {
  const i = page.search(new RegExp(`\\n(?:async )?function ${name}\\(`));
  if (i >= 0) return page.slice(i + 1, page.indexOf("\n}\n", i) + 2);
  const j = page.search(new RegExp(`\\nconst ${name} = \\{\\n`));
  if (j >= 0) return page.slice(j + 1, page.indexOf("\n};\n", j) + 3);
  const m = new RegExp(`\\nconst ${name} = [^\\n]*\\n`).exec(page);
  if (!m) throw new Error(`tracker.html has no top-level ${name}`);
  return m[0].slice(1);
}
const WORDING = ["NO_SIGNATURE", "overriddenLaw", "unsignedLaw", "SIGNATURE", "ENROLL_SIGNED", "hasSignature", "signedLaw", "lawLine", "GOV_KINDS",
  "NO_RECOMMENDATION", "DISCHARGED", "APPROVED", "NO_COMMITTEE", "floorLine", "voteCarried", "voteReconsider"];

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const S = BillFacts.runProfile(input.profile, input.session, { c: !!input.current });
if (!S) { console.log(JSON.stringify({ fails: ["the profile didn't run"], looks: [] })); process.exit(0); }
const ctx = vm.createContext({ STATE: S, EXEC: { the: "the governor", ...(S.executive || {}) } });
vm.runInContext(WORDING.map(decl).join("\n") + `\nglobalThis.T = { ${WORDING.join(", ")} };`, ctx);
const T = ctx.T;
// (unsignedLaw() without its stage and override tests: what stages.py's unsigned() reads.)
T.vers_unsigned = (b) => b.vers.some((v) => v.actions.some(([, t]) => T.NO_SIGNATURE.test(t)));

const fails = [], looks = [];
const s = input.session;
const todayIso = new Date().toISOString().slice(0, 10);
const say = (bad, total, limit, what) => {
  if (!bad.length) return;
  (bad.length > limit * Math.max(1, total) ? fails : looks).push(`${s}: ${bad.length} ${what}, e.g. ${bad.slice(0, 4).join(", ")}`);
};
const bills = input.bills.map((b) => ({
  ...b, nums: b.n,
  votes: b.votes.map(([house, kind, committee, date, yes, no, result]) => ({ house, kind, committee, date, yes, no, result: result || "" })),
}));
const dayLines = (b, d, v = null) => (v ? [v] : b.vers).flatMap((x) => x.actions).filter(([x]) => x === d).map(([, t]) => t);

// 1. The reset line (dates.died: a passage undone between a two-year session's years). Where it says the bill went must be
// what the record says that day: a committee only with a referral, a floor calendar only with an order to third reading.
// A state that resets passages must say where the bill went (STATE.resetLine): the shared default names no place.
const resets = bills.filter((b) => b.dates.died);
if (resets.length && !S.resetLine) fails.push(`${s}: ${resets.length} bills with a reset passage and no STATE.resetLine to say where they went`);
if (resets.length && S.resetLine) {
  const wrong = [], vague = [];
  for (const b of resets) {
    const line = S.resetLine(b), short = S.resetLine(b, true), day = dayLines(b, b.dates.died);
    if (!line || !short) { vague.push(b.n[0]); continue; }
    const text = `${line} | ${short}`;
    if (/committee/i.test(text) && !day.some((t) => /^REFERRED TO |referred to|returned to .*committee/i.test(t))) wrong.push(`${b.n[0]} ("${line}", no referral that day)`);
    else if (/floor calendar/i.test(text) && !day.some((t) => /THIRD READING|calendar/i.test(t))) wrong.push(`${b.n[0]} ("${line}", no floor calendar that day)`);
    // Each committee the line names must be one a version was referred to that day.
    const named = [...line.matchAll(/the (?:Senate|Assembly|House) ([^,]+?) Committee/g)].map((m) => m[1].toUpperCase());
    for (const c of named) if (!day.some((t) => t.toUpperCase().includes(c))) { wrong.push(`${b.n[0]} ("${line}": no referral to ${c} that day)`); break; }
  }
  say(wrong, resets.length, 0, "reset lines that name a place the record doesn't send the bill that day");
  say(vague, resets.length, 0.01, "reset lines that don't say where the bill went");
}

// 2. The floor line: "Approved by committee and sent to the floor" needs a committee's approval that day (a report, a
// recommendation, or a committee vote that carried); otherwise the record should show how it got there.
const floors = bills.filter((b) => b.dates.floor);
const unbacked = floors.filter((b) => {
  if (T.floorLine(b) !== (S.committeeSent || "Approved by committee and sent to the floor")) return false;
  if (b.votes.some((v) => v.kind !== "F" && v.kind !== "R" && v.date === b.dates.floor && T.voteCarried(v) && !T.voteReconsider(v))) return false;
  const day = dayLines(b, b.dates.floor);
  return day.length && !day.some((t) => T.APPROVED.test(t) || /placed on|calendar|reading|general file|order|floor|substitut|adopted|advanced|rules/i.test(t));
}).map((b) => `${b.n[0]}@${b.dates.floor}`);
say(unbacked, floors.length, 0.02, `"Approved by committee and sent to the floor" lines with nothing that day about a committee or the floor`);
const noComm = floors.filter((b) => T.floorLine(b) === (S.committeeSent || "Approved by committee and sent to the floor") && dayLines(b, b.dates.floor).some((t) => T.NO_COMMITTEE.test(t)))
  .map((b) => `${b.n[0]}@${b.dates.floor}`);
say(noComm, floors.length, 0, `"Approved by committee" lines on a day the record says the bill went to the calendar without a committee`);
if (floors.length) {
  const kinds = {};
  for (const b of floors) { const l = T.floorLine(b); kinds[l] = (kinds[l] || 0) + 1; }
  looks.push(`${s}: floor lines: ${Object.entries(kinds).sort((x, y) => y[1] - x[1]).map(([l, n]) => `${n} "${l}"`).join(", ")}`);
}

// 3. Committee votes: "Approved by the ... Committee" when the vote carried, "Voted down in" when it didn't. A vote the
// page reads as carried on a day the record says the bill failed there (and nothing says it passed) is read wrongly:
// California's 8-0 with 11 not voting ("Failed passage in committee"), or a vote to reconsider. Or held: a vote that
// continued the bill, passed it by, tabled it, sent it to summer study or the suspense file (its yeas are for that
// motion: Virginia's 506 "Continued to next session (15-Y 0-N)", 2026-12-06; the converter marks it "H").
const FAILED = /continued to (?:the )?next session|continued to 20\d\d|passed by indefinitely|\btabled\b|summer study|suspense file|\bnot reported\b|held in committee|failed passage|failed to (?:pass|be reported|report)|motion to (?:report|pass|recommend)[^.;]* failed|\bdo not pass\b|recommended it not pass|ought not to pass|inexpedient to legislate|reported (?:adversely|unfavorably)/i;
const PASSED = /do pass\b|recommended it pass|ought to pass\b|reported (?:favorably|it)|\bapproved\b|\bpassed\b(?!.*failed)|\breported\b(?! (?:adversely|unfavorably))/i;
const cvotes = bills.flatMap((b) => b.votes.filter((v) => v.kind !== "F" && v.kind !== "R").map((v) => [b, v]));
const upside = cvotes.filter(([b, v]) => T.voteCarried(v) && !T.voteReconsider(v)).filter(([b, v]) => {
  const day = dayLines(b, v.date);
  return day.some((t) => FAILED.test(t)) && !day.some((t) => PASSED.test(t) && !FAILED.test(t));
}).map(([b, v]) => `${b.n[0]}@${v.date} ${v.committee} ${v.yes}-${v.no}`);
say(upside, cvotes.length, 0.005, `committee votes worded "Approved by" on a day the record says the bill failed in committee`);

// 4. Laws: the stage's own name. A profile naming stage 5 "Signed into law" when some of the session's laws weren't signed
// (over a veto, without the signature, or no signature in the record) says it of laws that weren't.
const laws = bills.filter((b) => b.stage === 5);
const notSigned = laws.filter((b) => !T.signedLaw(b));
const T5 = S.stageText || {};
const signedNames = ["live", "final"].flatMap((k) => ["pipe", "long"].map((x) => (T5[k] && T5[k][x] ? T5[k][x][5] : ""))).filter((x) => /^Signed/.test(x || ""));
if (notSigned.length && signedNames.length) {
  fails.push(`${s}: stage 5 is named "${signedNames[0]}" (STATE.stageText) but ${notSigned.length} of ${laws.length} laws weren't signed by the record ` +
    `(${notSigned.slice(0, 4).map((b) => `${b.n[0]}: ${T.lawLine(b)}`).join("; ")})`);
}
// Stage 5's tip (STATE.stageTips[5]) saying only "Signed by the governor." when laws weren't signed (Virginia's laws enacted
// with the governor's amendments said so until 2026-12-07).
const tip5 = (S.stageTips || [])[5] || "";
if (notSigned.length && /^Signed by [^,(]*\.$/.test(tip5)) {
  fails.push(`${s}: stage 5's tip says "${tip5}" but ${notSigned.length} of ${laws.length} laws weren't signed by the record ` +
    `(${notSigned.slice(0, 4).map((b) => `${b.n[0]}: ${T.lawLine(b)}`).join("; ")})`);
}
// Every law line's claim, against the record: over a veto needs a veto, without the signature a line saying so.
const lawWrong = laws.filter((b) => {
  const l = T.lawLine(b);
  if (/over .*veto/.test(l)) return !b.dates.vetoed;
  if (/without/.test(l)) return !b.vers.some((v) => v.actions.some(([, t]) => T.NO_SIGNATURE.test(t)));
  if (/^Signed/.test(l)) return !T.hasSignature(b);
  return false;
}).map((b) => b.n[0]);
say(lawWrong, laws.length, 0, "law lines the record doesn't bear out");
// The governor's page: each law not made over a veto is in one of Signed, Became law, Without signature, and Signed only
// with a signature in the record. Past sessions are counted by build_data.py's governor_record() with stages.py's copies
// of the same tests (data_check.py sends them as sig: [has_signature, unsigned]): they must agree with the page's.
const kindsOf = (b) => ["signed", "law", "unsigned"].filter((k) => T.GOV_KINDS[k][1](b));
const govWrong = laws.filter((b) => !T.overriddenLaw(b)).filter((b) => kindsOf(b).length !== 1 || (kindsOf(b)[0] === "signed" && !T.hasSignature(b)))
  .map((b) => `${b.n[0]} (${kindsOf(b).join("+") || "none"})`);
say(govWrong, laws.length, 0, "laws the governor's page counts in no kind, two kinds, or as Signed without a signature");
const portWrong = laws.filter((b) => b.sig && (b.sig[0] !== T.hasSignature(b) || b.sig[1] !== T.vers_unsigned(b))).map((b) => b.n[0]);
say(portWrong, laws.length, 0, "laws where stages.py's has_signature()/unsigned() (past sessions on the governor's page) disagree with tracker.html's");

// 5. A bill the status words say ended early (STATE.endedNote: a floor defeat, a deadline; STATE.heldAction: "Held in the
// ... Committee") whose last step sends it on (a report, a floor placement, a passage): the ending was undone.
const BF = BillFacts.make(S, { WR: { floorVotesOver: () => false, lastYear: (x) => x + 1 }, today: () => "9999-12-31", fmtDate: (d) => d,
  facts: () => ({ session: s, current: !!input.current, upcoming: false }) });
const FORWARD = /^(?:REPORTED|PLACED ON FLOOR|PASSED|ADVANCED TO THIRD|ORDERED TO THIRD|Taken off the table|Removed from table|Taken from the table)/;
const undone = bills.filter((b) => b.stage <= 2).filter((b) => {
  let e = null;
  try { e = BF.endedOf(b); } catch (err) { return false; }
  if (!e) return false;
  const acts = b.vers.flatMap((v) => v.actions);
  const lastDay = acts.reduce((m, [d]) => (d > m ? d : m), "");
  const last = acts.filter(([d]) => d === lastDay).map(([, t]) => t);
  return last.length && last.every((t) => FORWARD.test(t));
}).map((b) => `${b.n[0]} ("${BF.endedOf(b).status}")`);
say(undone, bills.length, 1, "bills worded as ended early whose last step sends them on (LOOK only)");

// 6. Labels that count every law: "Signed" there says it of laws made without a signature or over a veto (the Statistics
// tab's sessions table and charts said "Signed into law" until 2026-11-23). Checked in the page's source.
const allLaws = [/<th>Signed/, /k-law"><\/i>Signed/, /\["s5", "Signed"\]/, /\["signed", "Signed", "l"\]/, /Signed into law or vetoed/];
for (const re of allLaws) if (re.test(page)) fails.push(`tracker.html labels every law "Signed" (${re})`);
// (The issue pages' older bills: their records don't say whether a law was signed, 2026-12-07.)
try {
  if (/\[signed, "Signed"\]/.test(fs.readFileSync(path.join(REPO, "lists_pages/issueopen.js"), "utf8"))) fails.push(`lists_pages/issueopen.js labels every older law "Signed"`);
} catch (e) {}

// 6b. Wording the owner approved replacing (2026-12-06, the wording review: scratchpad wording-review.md), so it doesn't
// come back: in the page, the shared list scripts, the issue pages' build and every profile. Each entry: [where, the old
// phrase, what to say instead].
{
  const read = (f) => { try { return fs.readFileSync(path.join(REPO, f), "utf8"); } catch (e) { return ""; } };
  const profiles = fs.readdirSync(path.join(REPO, "states")).map((st) => `states/${st}/profile.js`).filter((f) => fs.existsSync(path.join(REPO, f)));
  const shared = ["tracker.html", "lists_pages/billfacts.js", "lists_pages/watchrows.js", "lists_pages/watchrules.js", "lists_pages/sankey.js", "lists_pages/issueviews.js", "lists_pages/issueyear.js", "issues_site.py"];
  const OLD = [
    [/all others voted yes|all members present voted yes/, `a tally's "all others voted yes" ("8–3, every member voted"; a unanimous committee vote is just "13–0")`],
    [/Sundays excepted/, `"Sundays excepted" ("not counting Sundays")`],
    [/make it out of (?:this committee|\$\{)/, `"N% of bills make it out of this committee" (commOdds(): "23% of bills get out of this committee.")`],
    [/Approves about \$\{/, `How's committee cards' "Approves about 21%" (commOdds())`],
    [/step came between sessions; it doesn't move the bill/, `interimNote()'s "Its Jul 29 step came between sessions" ("The Legislature wasn't meeting on July 29, so ...")`],
    [/\(est\.\)|decision due \$\{fmtDate|by about \$\{fmtDate\(b\.due|\} by \$\{day\(dl\.d\)\}/, `a governor's deadline worded other than "Deadline: about Dec 16" (dueWords())`],
    [/Of past \$\{like\}|% of past \$\{what\}/, `stepOdds()'s "Of past bills still waiting ..., 62% became law" ("In past years, 62% of bills still waiting ... became law")`],
    [/\} signed`|\} signed<\/text>/, `the odds chart's "85% signed" for every law ("became law")`],
    [/Laws signed in Oct/, `Timing's "Laws signed in Oct.–Dec." for every law ("Became law in October to December")`],
    [/More co-sponsors, better odds|of the time; Democrats' alone/, `the co-sponsor and party takeaways' old wording`],
    [/Passed one house\$\{/, `"Passed one house (Senate)" ("Passed the Senate")`],
    [/enrolled and (?:presented|delivered|sent)|it's enrolled/, `passedBothNext()'s "it's enrolled and presented to" (short, the detail in its tip)`],
    [/not yet requested by her/, `New York's waitingHead "not yet requested by her" ("by the governor")`],
    [/No data on this site for/, `the issue pages' "No data on this site for 2023 (the legislature met; ...)" ("No 2023 bills here yet for ...")`],
    [/<b>Next session<\/b> /, `"Next session Ask the sponsors" ("Next session: ask the sponsors")`],
    [/for the new year \(has to pass again\)|that vote was" : "those votes were"\} reset/, `New York's reset lines' old wording`],
    [/\$\{HOUSE\[v\.house\]\} floor`/, `History's "House floor: 78–57" (floorVoteWhat(): "House vote", "Assembly accepted the Senate's changes")`],
    [/biennium ended|committee never reported it/, `"Died when the biennium ended", "the committee never reported it" ("two-year session", "never voted it out")`],
    [/, not signed: dies \(pocket veto/,`How's pocket-veto labels "..., not signed: dies (pocket veto)" ("Not signed after ...: dies (pocket veto)")`],
    [/\nfunction (?:oddsLine|requestLine)\(/, `oddsLine()/requestLine(), unused, deleted 2026-12-06`],
  ];
  for (const f of [...shared, ...profiles]) {
    // (Comment lines left out: they may quote the old wording to say why it changed.)
    const src = read(f).split("\n").filter((l) => !/^\s*(?:\/\/|#)/.test(l)).join("\n");
    for (const [re, what] of OLD) if (re.test(src)) fails.push(`${f} has old wording: ${what}`);
  }
}

// N. Constitutional amendments' first passages (2026-11-26: Nevada's AJR 6 of 2023 read "Passed the first of two rounds"
// after the 2025 session let it die). In a state where an amendment passes two Legislatures, a first passage whose next
// Legislature's time is up reads as died when the record says so (billfacts.js's lapsedOf(): the state's own record of the
// second round, or its linked version there that didn't pass). FAIL: a state with first passages and no amendmentNext to
// say when the next Legislature's time is up; a first passage whose linked version in the next Legislature didn't pass,
// shown alive. LOOK: first passages still shown alive after the next Legislature, with no record of it there (passed
// again under a number the records don't link, or died: read the next Legislature's resolutions).
if (S.amendments && !S.amendmentOnce) {
  const BF = BillFacts.make(S, { WR: { floorVotesOver: () => true, lastYear: (x) => x }, facts: () => ({ session: s, current: !!input.current }), today: () => todayIso, fmtDate: (d) => d });
  const firsts = bills.filter((b) => b.stage === 3 && b.topics && BF.isAmendment(b) && !(() => { try { return BF.secondPassage(b); } catch (e) { return false; } })());
  const nx = firsts.length && S.amendmentNext ? S.amendmentNext(s) : null;
  if (firsts.length && !S.amendmentNext) fails.push(`${s}: ${firsts.length} first passages of constitutional amendments and no STATE.amendmentNext to say when the next Legislature's time is up`);
  if (nx && todayIso > nx.ends) {
    const shown = (b) => BillFacts.words(S, BF.factsOf(b));
    const alive = firsts.filter((b) => !/^Died\b/.test(shown(b)));
    const linkedDead = alive.filter((b) => { const vs = (b.later || []).filter((e) => nx.sessions.includes(e[0])); return vs.length && !vs.some((e) => e[2] >= 3); });
    if (linkedDead.length) fails.push(`${s}: ${linkedDead.length} first passages of constitutional amendments shown alive though their version in ${nx.label} didn't pass, e.g. ${linkedDead.slice(0, 4).map((b) => b.n[0]).join(", ")}`);
    const silent = alive.filter((b) => !(b.later || []).some((e) => nx.sessions.includes(e[0])));
    if (silent.length) looks.push(`${s}: ${silent.length} first passages of constitutional amendments still "${shown(silent[0])}" after ${nx.label}, with no record of them there (passed again under a number not linked, or died?), e.g. ${silent.slice(0, 4).map((b) => b.n[0]).join(", ")}`);
  }
}
// O. Voter results entered by hand (states/<st>/ballot_results.json; the page shows the result's own date): the year the
// page would predict without one (billfacts.js's ballotLine(): the state's ballotYear()/ballotEvenYears, or the default
// "passed by July: that November") against the result's. LOOK: where the rule mispredicts, amendments with no result
// entered yet may show the wrong year too (NY A1283 of 2023: passed again in January 2023, put on the November 2024
// ballot by the Legislature).
if (S.amendments) {
  const BF = BillFacts.make(S, { WR: { floorVotesOver: () => true, lastYear: (x) => x }, facts: () => ({ session: s, current: false }), today: () => "9999-12-31", fmtDate: (d) => d });
  const off = [];
  for (const b of bills.filter((x) => x.resultDay && x.stage === 3)) {
    const d = { ...b.dates, passS: (b.dates.passSAll || []).slice(-1)[0], passA: (b.dates.passAAll || []).slice(-1)[0] };
    let line = "";
    try { line = BF.ballotLine({ ...b, dates: d, ballotResult: undefined }); } catch (e) { continue; }
    const y = (line.match(/\b(\d{4})\b/) || [])[1];
    // (2026-12-02: the month too, where the line names one: North Dakota's SCR 4007 of 2025 went to the June 2026
    // primary, the rule says November.)
    const mo = (line.match(/\b(January|February|March|April|May|June|July|August|September|October|November|December) \d{4}/) || [])[1];
    const voted = new Date(`${b.resultDay}T12:00:00Z`).toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
    if (y && y !== b.resultDay.slice(0, 4)) off.push(`${b.n[0]} (rule ${y}, voted ${b.resultDay.slice(0, 4)})`);
    else if (y && mo && mo !== voted) off.push(`${b.n[0]} (rule ${mo} ${y}, voted ${voted} ${b.resultDay.slice(0, 4)})`);
  }
  if (off.length) looks.push(`${s}: ${off.length} amendments whose election the rule predicts wrongly (the entered result's date is what's shown): ${off.slice(0, 6).join(", ")}`);
}
// P. (2026-12-02) Amendments and measures shown as sent to the voters, with no result or correction entered
// (states/<st>/ballot_results.json) and an election more than 60 days past: LOOK, the list of what still needs a result,
// or a correction where it never reached the ballot (taken off by a court, withdrawn, or not an amendment at all: the
// 2026-12-02 audit found NC's 2023 Appropriations Act and OK's Article V resolution shown as amendments). The election's
// day is the line's month (the first Tuesday after the first Monday for November), or unknown where the state's line
// names none ("the statewide election it names").
{
  const BF = BillFacts.make(S, { WR: { floorVotesOver: () => true, lastYear: (x) => x }, facts: () => ({ session: s, current: !!input.current }), today: () => todayIso, fmtDate: (d) => d });
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const due = [], laws = [];
  for (const b of bills.filter((x) => x.stage === 3 && (BF.isAmendment(x) || BF.toVoters(x)))) {
    if (b.ballotResult && b.ballotResult[0] !== "scheduled") continue;
    if (BF.isAmendment(b) && !BF.secondPassage(b)) continue;
    const d = { ...b.dates, passS: (b.dates.passSAll || []).slice(-1)[0], passA: (b.dates.passAAll || []).slice(-1)[0] };
    let line = "";
    try { line = BF.ballotLine({ ...b, dates: d }); } catch (e) { continue; }
    if (!/^It went to the voters/.test(line)) continue;
    const m = line.match(new RegExp(`(${MONTHS.join("|")}) (\\d{4})`));
    let day = "";
    if (m) {
      const mo = MONTHS.indexOf(m[1]);
      const first = new Date(Date.UTC(+m[2], mo, 1));
      day = mo === 10 ? new Date(Date.UTC(+m[2], 10, 2 + ((8 - first.getUTCDay()) % 7))).toISOString().slice(0, 10)
        : new Date(Date.UTC(+m[2], mo + 1, 0)).toISOString().slice(0, 10);
    }
    const late = day ? (Date.parse(todayIso) - Date.parse(day)) / 864e5 > 60 : true;
    if (late) (BF.toVoters(b) ? laws : due).push(`${b.n[0]} (${day ? m[0] : "election not named"})`);
  }
  if (due.length) looks.push(`${s}: ${due.length} amendments or measures shown as sent to the voters, no result or correction entered, election over 60 days past (states/<st>/ballot_results.json): ${due.slice(0, 8).join(", ")}${due.length > 8 ? ", ..." : ""}`);
  // (2026-12-03) Laws the Legislature referred to the voters (b.ballot: Colorado's converter, or a "referred" entry,
  // states/referred.py) likewise.
  if (laws.length) looks.push(`${s}: ${laws.length} laws referred to the voters with no result entered, election over 60 days past (states/<st>/ballot_results.json, "referred"): ${laws.slice(0, 8).join(", ")}${laws.length > 8 ? ", ..." : ""}`);
}
// 7. A row's latest step (2026-12-05, the owner). (a) A record holding both houses' versions whose line names the record's
// own bill as the one that replaced it: NY's A9349B of 2025 read "Replaced by the other house's version, A9349B"
// (S8623B's "SUBSTITUTED BY A9349B", worded for the record A9349B leads). (b) The step a row names (realStep(), and the
// news the status rows carry, latestNews()) is a procedural note: Congress's HR 1849 of 2025 showed "ASSUMING FIRST
// SPONSORSHIP - Mr. Murphy asked unanimous consent ..." (now S.routine). (c) That news longer than a row's line (cut
// to 80 characters by newsWhat()).
const own = (b) => new Set(b.n.flatMap((n) => [n, n.replace(/(\d)[A-Z]$/, "$1")]));
const selfNamed = bills.filter((b) => {
  const all = b.vers.flatMap((v) => v.actions), mine = own(b);
  return all.some(([d, t]) => {
    if (!/^SUBSTITUTED BY /i.test(t || "")) return false;
    let w = "";
    try { w = BF.plainAction(t, d, all, true); } catch (e) { return false; }
    const m = /version, ([A-Z]+\d\w*)$/.exec(w);
    return m && /^Replaced by/.test(w) && (mine.has(m[1]) || mine.has(m[1].replace(/(\d)[A-Z]$/, "$1")));
  });
}).map((b) => b.n.join("/"));
say(selfNamed, bills.length, 0, "records whose history says they were replaced by their own bill (\"Replaced by the other house's version, <its own number>\")");
const PROCEDURAL = /^(?:ASSUMING FIRST SPONSOR|[A-Z][A-Z ]{4,} - .*\basked unanimous consent\b|Motion to reconsider laid on the table|Sponsor introductory remarks)/;
// (2026-12-06) A change of sponsors in any state's words, found by its words rather than billfacts.js's AUTHORS list (so
// a new state's or a new year's wording is caught too): a sponsor or author word with an added, removed, named, changed,
// withdrawn or substituted word ("Sponsor Removed Sen. ...", "SENATE CO-SPONSOR(S) NAMED: ...", "Remove Representative ...
// as principal House author and substitute with ...", "Request to withdraw as cosponsor"), but not the bill itself
// withdrawn, deferred or amended at its sponsor's request ("Withdrawn by the sponsor", "Amended by the sponsor").
const SPONSOR_WORD = /(?:co-?)?(?:sponsor|author)(?:s|\(s\)|ship)?\b/i, SPONSOR_VERB = /\b(?:add|remov|name|chang|withdr|substitut|assum|authoriz|revis)\w*/i;
const BILL_NEWS = /^withdrawn\b|\bwithdrawn (?:by|at)\b|at the [\w' ]*request|request of|amended by the sponsor|author's amendments|by (?:its|the) (?:prime )?(?:sponsor|author)|returned to its author|tabled by sponsor/i;
const sponsorship = (t) => !!t && SPONSOR_WORD.test(t) && SPONSOR_VERB.test(t) && !BILL_NEWS.test(t);
const procStep = [], longNews = [], sponsorNews = [];
for (const b of bills) {
  let step = null, news = "";
  try { step = BF.realStep(b)[1]; } catch (e) {}
  try { news = BF.latestNews(b); } catch (e) {}
  if (PROCEDURAL.test(step || "") || PROCEDURAL.test(news || "")) procStep.push(b.n[0]);
  if (sponsorship(step) || sponsorship(news)) sponsorNews.push(`${b.n[0]} ("${String(sponsorship(news) ? news : step).slice(0, 50)}")`);
  if ((news || "").length > 81) longNews.push(`${b.n[0]} (${news.length})`);
}
say(procStep, bills.length, 0, "rows whose latest step is a procedural note (a sponsorship request, a motion laid on the table: add it to the profile's routine)");
say(sponsorNews, bills.length, 0, "rows or status lines whose latest action is a change of sponsors (add its wording to billfacts.js's AUTHORS)");
// (2026-12-06) A record holding more than one bill whose latest step is another bill's must say whose (MD HB 394's row
// showed "Hearing (Education, Energy, and the Environment)", its cross-file SB 158's Senate hearing): the row's words
// (withCopy(), which newsWhat() uses for the status lines too) start with that bill's number.
const unnamed = [];
for (const b of bills) {
  if ((b.vers || []).length < 2) continue;
  let d = "", t = null, row = "";
  try { [d, t] = BF.realStep(b); } catch (e) { continue; }
  const c = t ? BF.copyOf(b, d, t) : "";
  if (!c) continue;
  let words = "";
  try { words = BF.plainAction(t, d, b.vers.flatMap((v) => v.actions), true); row = BF.withCopy(b, d, t, words); } catch (e) {}
  // (The governor's and the law's steps are the record's and take no number, 2026-12-07; a house after the number only
  // where the number doesn't name it: "SB 158: ...", Maine's "LD 123 (Senate): ...".)
  if (BF.lawStep(t, words)) { if (row.startsWith(BillFacts.numText(S.code, c))) unnamed.push(`${b.n[0]} ("${row.slice(0, 50)}": a law step named as ${c}'s)`); continue; }
  if (/^[A-Z]+ ?\d+[A-Z]? \((?:Senate|House|Assembly)\):/.test(row) && /^[A-Z]/.test(c) && BillFacts.numText(S.code, c)[0] === c[0]) unnamed.push(`${b.n[0]} ("${row.slice(0, 50)}": the house after a number that names it)`);
  else if (!row.startsWith(BillFacts.numText(S.code, c))) unnamed.push(`${b.n[0]} ("${row.slice(0, 50)}", ${c}'s)`);
}
say(unnamed, bills.length, 0, "rows or status lines naming another bill's step of the record as the lead's (billfacts.js's withCopy())");
// (2026-12-08, the owner) A step in the second house, after the first house passed the bill, shown under "Passed the
// House" as "Approved by committee" (NC's H 565 of 2025: a Senate committee's) reads as the first house's: the row names
// the house (billfacts.js's stepHouse(), inHouse(): "Approved by a Senate committee"). FAILs on a row of such a step that
// still says only "committee" or "the floor", naming no house and no committee (a new wording inHouse() doesn't know).
const HOUSE_NAMES = Object.values(S.houses || {});
const houseless = [];
for (const b of bills) {
  let d = "", t = null;
  try { [d, t] = BF.realStep(b); } catch (e) { continue; }
  if (!t || BF.copyOf(b, d, t) || !BF.stepHouse(b, d)) continue;
  let words = "", row = "";
  try { words = BF.plainAction(t, d, b.vers.flatMap((v) => v.actions), true); row = BF.withCopy(b, d, t, words); } catch (e) { continue; }
  if (BF.lawStep(t, words) || HOUSE_NAMES.some((n) => new RegExp(`\\b${n}\\b`).test(row))) continue;
  if (/\b[Cc]ommittee\b(?!\s+(?:on|of|for)\b|\s+[A-Z]|\s+-\s|:\s+the\b|\(s\) on\b)|\bthe floor\b|^Placed on floor\b/.test(row) && !/\b[A-Z0-9][\w&,.'-]* Committee\b/.test(row.replace(/^Committee\b/, ""))) houseless.push(`${b.n[0]} ("${row.slice(0, 60)}")`);
}
say(houseless, bills.length, 0.002, "rows whose latest step, in the second house, says \"committee\" or \"the floor\" without naming the house (billfacts.js's inHouse())");
say(longNews, bills.length, 0, "rows whose latest news is longer than a row's line");
// 8. A bill the Senate voted not to take up (a motion to proceed rejected, nothing after it on the floor) shown as still
// waiting for a floor vote (2026-12-05, the owner: Congress's S.J.Res. 204 of the 119th, "Awaiting a floor vote" with
// floor odds after the Senate voted 36-51 not to take it up). The state's endedNote must stop it.
const NOT_UP = /^Motion to proceed to (?:consideration of )?(?:the )?measure (?:rejected|not agreed to) in Senate/;
const notUp = bills.filter((b) => b.stage <= 1).filter((b) => {
  const texts = b.vers.flatMap((v) => v.actions).map(([, t]) => t), i = texts.findLastIndex((t) => NOT_UP.test(t));
  if (i < 0 || texts.slice(i + 1).some((t) => /^PASSED |^Motion to proceed .*\bagreed to in Senate|^Cloture .* invoked in Senate/.test(t) && !/not invoked/.test(t))) return false;
  try { return !BF.endedOf(b); } catch (e) { return true; }
}).map((b) => b.n[0]);
say(notUp, bills.length, 0, "bills the Senate voted not to take up still shown as waiting for a floor vote (no endedNote)");
// 9. History shows only what happened (2026-12-05: NY's A563A, sent to the governor Dec 4, read "9 steps, last Dec 16,
// 2026" on Dec 5: the governor's estimated due date was History's last line and the fold counted it as a step, on every
// bill on a desk). No date History reads may be after today, and historyBlock() may not add a scheduled one (the due
// date, b.due, belongs in the Next block).
if (/\bb\.due\b|\bdueLabel\b/.test(decl("historyBlock"))) fails.push(`${s}: tracker.html's historyBlock() adds the governor's due date (b.due), a date that hasn't happened, to History`);
const future = bills.filter((b) => {
  const D = b.dates || {};
  const days = [D.intro, D.floor, D.died, D.deliv, D.signed, D.vetoed, ...(D.passSAll || []), ...(D.passAAll || []),
    ...b.vers.flatMap((v) => v.actions.map(([d]) => d)), ...b.votes.map((v) => v.date)];
  return days.some((d) => d && d > todayIso);
}).map((b) => b.n[0]);
say(future, bills.length, 0, "records with a step or vote dated after today (History would show it as done)");
// 10. The money step in plain words (2026-12-05, the owner found it "weirdly robotic and unclear"): what's going on, how
// bills like it did ("Since 2023, 30% of bills like it became law."; percentages, as everywhere on the site: the owner,
// 2026-12-06, so no "3 in 10"), how the state makes its budget, and the asks in plain verbs ("fund it", "include it in the
// budget"). None of the old phrases may come back, in the page's money step (likeIt(), moneyAhead(), fundStep(),
// budgetStep(), moneyRows(), suspenseStep(), budgetAmendStep(), viaPlan()) or the state's profile (moneyLine, fundCal);
// comments aside, tips included. Percentages ("80% of bills like it") are what's wanted, never banned.
{
  const BANNED = [/push (?:for|to keep)[^"`]*budget/i, /\burge (?:the|their|your) [^"`]*(?:Committee|committees|conferees|budget writers|Ways and Means|House|Joint)\b[^"`]*\b(?:to|not to) (?:fund|include|leave|keep|release|hold|move)/i,
    /\bmakes an appropriation\b/i, /\bplaced behind the budget\b/i, /\bbecame law on their own\b/i, /\bOf (?:bills|such bills|appropriation bills|[A-Z][a-z]+ bills) (?:sent|placed|held|flagged|referred|assigned|with an?)\b[^\n]{0,500}? in \$\{yearsSpan\(/,
    /\btenths\(/, /\$\{[^}]*\} in 10\b/, /\b\d in 10 (?:bills|of|went|became|then)\b/,
    /\bmoney for it in\b/, /\bincludes? money for it\b/, /\bprovisions (?:in|out of|from)\b/];
  const code = (src) => src.split("\n").filter((l) => !/^\s*\/\//.test(l)).map((l) => l.replace(/\s\/\/ .*$/, "")).join("\n");
  const where = ["likeIt", "moneyAhead", "fundStep", "budgetStep", "moneyRows", "suspenseStep", "budgetAmendStep", "viaPlan"].map((n) => [`tracker.html's ${n}()`, code(decl(n))]);
  const prof = code(input.profile || ""), i = prof.search(/\n {2}(?:moneyLine|fundCal|budgetSeason):/);
  if (i >= 0) where.push(["the profile's money step", prof.slice(i)]);
  for (const [name, src] of where) for (const re of BANNED) {
    const m = re.exec(src);
    if (m) fails.push(`${s}: ${name} says "${m[0].slice(0, 60)}", money-step wording the owner replaced on 2026-12-05 (plain verbs: "fund it", "include it in the budget"; rates as "Since 2023, 30% of bills like it became law")`);
  }
}
// 11. The latest step a bill's row and status name is never older than a committee action in its own record (2026-12-07,
// the owner: Alaska's SB 124 of 2025 read "Referred to the Labor and Commerce Committee · Mar 10, 2025", and History "1
// step, last Mar 10, 2025", over "Heard and held in the Labor and Commerce Committee" on Mar 27, 2026: the profile's routine
// skipped the hearing). (a) A hearing that took place (billfacts.js's heard()) after the step shown: FAIL. (b) Other lines
// naming a committee, after the step shown (the routine skipped them): LOOK, by wording, so a hearing worded in a way
// heard() doesn't know is seen. (c) History must show the hearings (historyBlock() reads heardLines()).
{
  const COMMITTEE_LINE = /\bcomm(?:ittee|\.)|\bcomte\b|\bsubcommittee\b/i;
  const behind = [], skipped = {};
  for (const b of bills) {
    let day = "";
    try { day = BF.realStep(b)[0] || ""; } catch (e) { continue; }
    const later = b.vers.flatMap((v) => v.actions).filter(([d]) => d && d > day && d <= todayIso);
    const h = later.find(([d, t]) => BF.heard(t, d));
    if (h) { behind.push(`${b.n[0]} ("${h[1].slice(0, 50)}", ${h[0]}; shown: ${day || "none"})`); continue; }
    for (const [, t] of later) if (COMMITTEE_LINE.test(t)) { const k = t.replace(/\d+/g, "#").slice(0, 50); (skipped[k] = skipped[k] || []).push(b.n[0]); }
  }
  say(behind, bills.length, 0, "bills whose latest step shown is older than a committee hearing in their record (billfacts.js's realStep() skipped it)");
  const kinds = Object.entries(skipped).sort((x, y) => y[1].length - x[1].length);
  if (kinds.length) looks.push(`${s}: committee lines newer than the latest step shown (the profile's routine skips them; a hearing that took place belongs in billfacts.js's HEARD or the profile's heard): `
    + kinds.slice(0, 5).map(([k, v]) => `${v.length} "${k}" (${v[0]})`).join(", "));
  if (!/\bheardLines\(/.test(decl("historyBlock"))) fails.push(`${s}: tracker.html's historyBlock() doesn't show the bill's committee hearings (BF.heardLines())`);
}
// 12. A vetoed bill's latest action (2026-12-08, the owner): the veto, or a later attempt to override it, never the
// housekeeping after it (California's AB 1064 of 2025, vetoed Oct 13, 2025, read "Consideration of Governor's veto stricken
// from file. · Jan 22, 2026"). (a) The step its row names (realStep()) or its news day (newsDay(), the status rows') after
// the veto day with no line about an override (or the governor's changes, New Jersey's conditional vetoes) and no floor
// vote that day: FAIL. Found by its own words, not billfacts.js's lists, so a new state's wording is caught too.
// (b) An override vote that fell short reads "Override failed" (with the vote where the record has it): FAIL otherwise.
{
  const TRY = /overr+(?:id|od)|sustain|notwithstanding|\bpoll\b|enrolled form|governor'?s (?:changes|recommendation)|over (?:the )?veto/i;
  const routine = S.routine || BillFacts.ROUTINE;
  const housekeeping = [], unworded = [];
  for (const b of bills) {
    const v = b.stage === 6 && b.dates.vetoed;
    if (!v) continue;
    const all = b.vers.flatMap((x) => x.actions);
    const tried = (d) => b.votes.some((x) => x.kind === "F" && x.date === d) || all.some(([x, t]) => x === d && TRY.test(t || ""));
    let d = "", t = null, nd = "";
    try { [d, t] = BF.realStep(b); } catch (e) { continue; }
    try { nd = BillFacts.newsDay(all, routine, b); } catch (e) {}
    for (const [day, line] of [[d, t], [nd, all.filter(([x]) => x === nd).map(([, u]) => u).join(" / ")]]) {
      // (Not a step of another bill in the record: New York's A7492 of 2019 holds its 2020 successor S7569.)
      if (day && day > v && !tried(day) && !(day === d && t && BF.copyOf(b, d, t))) { housekeeping.push(`${b.n[0]} ("${String(line || "").slice(0, 60)}", ${day}; vetoed ${v})`); break; }
    }
    if (t && BillFacts.overrideFailed(t)) {
      let row = "";
      try { row = BF.withCopy(b, d, t, BF.plainAction(t, d, all, true)); } catch (e) {}
      // (A twin's vote is named as that bill's, "HB 1174: Override failed": billfacts.js's withCopy().)
      if (!/^(?:[^:]{2,20}: )?Override failed\b/.test(row) &&!/stricken from file/i.test(dayLines(b, d).join(" "))) unworded.push(`${b.n[0]} ("${t.slice(0, 40)}" -> "${row.slice(0, 40)}")`);
    }
  }
  // (c) A try at an override that ended without one reads "Override failed" too (2026-12-08, the owner): a motion to
  // override tabled the same day (New Jersey's A4296 of 2024), or, in a session that's over, one house's override the
  // other never voted on (Mississippi's HB 1648 of 2026, "The House overrode the veto"). Found by their own words.
  // (d) Montana's mail poll with its tally (fetch.py's veto_polls()) names both houses' votes. (e) A law's row or news
  // never reads "Override failed".
  const stopped = [], polls = [], lawFailed = [];
  for (const b of bills) {
    // (e) Never "Override failed" on a law.
    if (b.stage === 5) {
      let row = "", news = "";
      try { const [d, t] = BF.realStep(b); row = t ? BF.withCopy(b, d, t, BF.plainAction(t, d, b.vers.flatMap((x) => x.actions), true)) : ""; } catch (e) {}
      try { news = BF.latestNews(b); } catch (e) {}
      if (/Override failed/.test(`${row} ${news}`)) lawFailed.push(`${b.n[0]} ("${row || news}")`);
      continue;
    }
    const v = b.stage === 6 && b.dates.vetoed;
    if (!v) continue;
    const all = b.vers.flatMap((x) => x.actions);
    let d = "", t = null, row = "";
    try { [d, t] = BF.realStep(b); row = t ? BF.withCopy(b, d, t, BF.plainAction(t, d, all, true)) : ""; } catch (e) { continue; }
    if (!t || d < v) continue;
    const tabled = /motion\W+(?:\w+\W+){0,2}override/i.test(t) && all.some(([x, u]) => x === d && /\btabled?\b/i.test(u || ""));
    const oneHouse = !input.current && /overr?ode|overridden|notwithstanding/i.test(t) && !/fail|sustain|\bnot\b|\bno\b/i.test(t);
    if ((tabled || oneHouse) && !/^(?:[^:]{2,20}: )?Override failed\b/.test(row)) stopped.push(`${b.n[0]} ("${t.slice(0, 50)}" -> "${row.slice(0, 40)}")`);
    if (/\bpoll\b.*\bHouse \d+-\d+, Senate \d+-\d+/.test(t) && !/House \d+–\d+, Senate \d+–\d+/.test(row)) polls.push(`${b.n[0]} ("${row}")`);
  }
  say(stopped, bills.length, 0, "vetoed bills whose override try ended without one (a tabled motion, one house's override) and don't read \"Override failed\" (billfacts.js's overrideStopped())");
  say(lawFailed, bills.length, 0, "laws whose latest action reads \"Override failed\" (billfacts.js's withCopy() must refuse it on a law)");
  say(polls, bills.length, 0, "vetoed bills whose override poll's tally isn't shown (billfacts.js's overrideWords())");
  say(housekeeping, bills.length, 0, "vetoed bills whose latest action is housekeeping after the veto, not an override vote (add its wording to billfacts.js's VETO_PAPER or AFTER_VETO)");
  say(unworded, bills.length, 0, "vetoed bills whose failed override doesn't read \"Override failed\" (billfacts.js's OVERRIDE_FAILED)");
}
// 13. The Senate's cloture votes and motions to proceed in the Senate's own words (2026-12-08, the owner: a Congress row
// read "Cloture on the motion to proceed to the measure not invoked in Senate by..." and she couldn't tell what it
// meant). A row's latest step (realStep(), worded as the row words it) and the status rows' news (latestNews()) must not
// show the record's "cloture ... invoked", "cloture motion", "motion to proceed" or "Record Vote Number": the profile words
// them ("Senate vote to take it up failed, 52–47 (60 needed)"; states/us/profile.js's actionWords()). Found by its words,
// so any state whose senate records cloture that way is caught too (Nebraska's own "Cloture failed ..." is plain words).
{
  const RAW = /\bcloture\b.*\binvoked\b|\bcloture motion\b|\bmotion to proceed\b|Record Vote (?:Number|No\.)/i;
  const raw = [];
  for (const b of bills) {
    let d = "", t = null, row = "", news = "";
    try { [d, t] = BF.realStep(b); } catch (e) { continue; }
    try { if (t) row = BF.withCopy(b, d, t, BF.plainAction(t, d, b.vers.flatMap((x) => x.actions), true)); } catch (e) {}
    try { news = BF.latestNews(b); } catch (e) {}
    const bad = [row, news].find((w) => RAW.test(w || ""));
    if (bad) raw.push(`${b.n[0]} ("${bad.slice(0, 70)}", ${d})`);
  }
  say(raw, bills.length, 0, "rows whose latest step shows the Senate's own cloture or motion-to-proceed wording (word it in the profile's actionWords())");
}
console.log(JSON.stringify({ fails, looks }));
