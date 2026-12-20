// Wisconsin: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "wi",
  name: "Wisconsin",
  abbr: "WI",
  // Steps that aren't news on a watchlist card.
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced by|Representatives? |Senators? |Fiscal estimate received|Received from (?:Assembly|Senate)$|Ordered immediately messaged|Rules suspended|LRB correction|Published|Made a special order|Laid on the table|Ordered to a third reading|Report correctly enrolled|(?:Assembly|Senate) (?:Substitute )?Amendment \d+ offered)/i,
  publicSite: "https://statebilltracker.org/wi/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", A: "Assembly" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 6 days: becomes law", tip: "Not counting Sundays." }, { dies: "Not signed when the Legislature's final adjournment prevents its return: dies (pocket veto, rare)", term: "final adjournment", tip: "If the Legislature's final adjournment keeps the governor from returning a bill, an unsigned bill dies, with no veto to override. Since the session now runs until the next Legislature convenes, this hasn't happened since 1973." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", A: "Rep." },
  memberWords: { S: "state senator", A: "state representative" },
  greetings: { S: "Senator", A: "Representative" },
  // How a session is written: 2025–26.
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // A law's number: "2025 Wisconsin Act 12".
  lawWord: "Act",
  // Joint resolutions proposing constitutional amendments pass two successive Legislatures by a majority of the members
  // elected to each house ("first consideration", then "second consideration"), then go to the voters at an election
  // the second resolution sets; never to the governor (Wisconsin Constitution, Art. XII, Sec. 1). The title keeps the
  // "(second consideration)" that marks the final passage, so it's known even when the first isn't in these records.
  amendments: true,
  // The next Legislature, where a first passage has to pass again (billfacts.js's lapsedOf(): once its time is up, a first
  // passage whose linked version there didn't pass reads "Died: not passed again in ...").
  amendmentNext: (s) => ({ sessions: [s + 2], ends: `${s + 3}-12-31`, label: `${s + 2}–${String(s + 3).slice(2)}` }),
  amendmentFinal: (b) => /\(second consideration\)/i.test(b.title),
  amendmentVote: "two successive Legislatures, each by a majority of the members of both houses",
  // The second-consideration resolution names the election (often the April spring election or the August primary).
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || "";
    return d && d.slice(0, 4) < isoToday().slice(0, 4)
      ? "It went to the voters at the election the resolution named; the result isn't shown here."
      : "Next: the voters, at the election the resolution names (often the April spring election).";
  },
  govReach: `<a href="https://wi.accessgov.com/public/Forms/Page/governor/voice-an-opinion" target="_blank" rel="noopener" data-contact="online|governor">Share your opinion with the governor</a> · Madison <a class="phone" href="tel:+16082661212" data-contact="call|governor">(608) 266-1212</a>`,

  // The Legislature's bill page (history, text, analysis, votes).
  // (A special session's bill, "ABXA1", has its own address: its version's `link`.)
  billUrl: (p, session = DATA.session) => (BILLS || []).flatMap((b) => b.vers).find((v) => v.p === p && v.link)?.link || `https://docs.legis.wisconsin.gov/${session}/proposals/${p.toLowerCase()}`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: history, text, analysis and votes`)).join("<br>");
  },

  // A session convenes in January of an odd year; the Legislature meets in floor periods, the last for general business
  // in the spring of the second year, when bills still pending fail (the date is set each session by joint resolution;
  // the ones past are from the bills' histories).
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7));
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  dated: { 2023: "2024-04-15" },
  sessionEnds: (session) => STATE.dated[session] || `${session + 1}-04-15`,
  // The governor has 6 days, not counting Sundays, after a bill is presented (Wisconsin Constitution, Art. V, sec. 10); the
  // governor can veto parts of spending bills.
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    let n = 6;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (6 days after it reached the governor, not counting Sundays)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 6 days,
  // not counting Sundays (Const. Art. V, sec. 10(3)).
  waitingLine: (live) => live ? "Once sent, the governor has 6 days, not counting Sundays" : "",
  passedBothGroup: ["Before the session ends", () => "Bills that pass both houses are enrolled, then presented to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 6 days to sign or veto it.",
    term: "6 days",
    tip: "The governor can also veto parts of a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingVotesLater: true,  // the committee votes at a later meeting than the hearing
  townWord: "City, village or town",
  addressLookup: true,
  findReps: "https://maps.legis.wisconsin.gov/",
  oneNumber: true,
  // (2026-12-06, the wording review: "floor period" is the Legislature's own word; the month says it plainly.)
  diesAfterFloor: () => {
    const lv = typeof DATA !== "undefined" && DATA.lastVote;
    return lv ? `The session's last floor votes were in ${new Date(`${lv}T12:00`).toLocaleDateString("en-US", { month: "long" })}, so it died.` : "The session's last floor votes are over, so it died.";
  },
  outOfTimeLine: "Died when the session ended",

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y)) return "";
    if (t > STATE.sessionEnds(y)) return `The ${span(y)} session's last floor period has ended; bills that hadn't passed both houses failed. The next Legislature convenes in January ${y + 2}.`;
    if (t.startsWith(String(y + 1)) && t.slice(5) >= "02-15")
      return `The ${span(y)} session's last floor period ends in the spring of ${y + 1}; bills that haven't passed both houses by then fail. The next Legislature convenes in January ${y + 2}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} Legislature convenes ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), close = STATE.sessionEnds(Y);
    return {
      leg: [["", open, `${Y}-06-30`, "Floor periods; the budget"], ["light", `${Y}-07-01`, `${Y + 1}-01-01`, "Fall floor periods"], ["", `${Y + 1}-01-01`, close, "Last floor periods"]],
      gov: [["light", open, close, "6 days to act on each bill"]],
      events: [
        [open, "up", LEG, MD(open), "The Legislature convenes."],
        [`${Y}-06-30`, "down", LEG, "June 30", "The two-year budget is due before the fiscal year starts July 1."],
        [close, "down", LEG, MD(close), "The last general-business floor period ends; bills still pending fail."],
      ],
      note: "The governor has 6 days (not counting Sundays) to act on a bill.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's member pages",
  openUntil: (s) => `the session's last floor period, spring ${s + 1}`,

  // Each house's scheduling committee (Assembly Rules; Senate Organization) decides which bills reach the floor.
  committeeNext: {
    "Rules": "the Assembly Committee on Rules decides whether it gets a floor vote.",
    "Senate Organization": "the Committee on Senate Organization decides whether it gets a floor vote.",
  },
  chairAsks: {
    "Rules": ["schedule it for a floor vote", "keep it off the calendar"],
    "Senate Organization": ["schedule it for a floor vote", "keep it off the calendar"],
  },
  commIntro: [
    ["Every bill starts in a committee on its subject.", "The Speaker or the Senate President sends it to a standing committee; the chair decides whether it gets a public hearing and an executive session (the vote)."],
    ["Then the scheduling committees.", "A bill a committee recommends goes to the Assembly Committee on Rules or the Committee on Senate Organization, which decide which bills reach the floor."],
    ["Bills that cost money go to Joint Finance.", "The Joint Committee on Finance, with members of both houses, writes the budget and reviews bills with a cost."],
  ],
  stageText: {
    live: {
      pipe: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      long: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      chart: ["In committee", "Awaiting floor vote", "Passed one house", "Passed both", "Governor's desk", "Became law", "Vetoed"],
    },
    final: {
      pipe: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died awaiting vote", "Passed one house", "Passed both", "Sent, no action", "Became law", "Vetoed"],
    },
  },
  stageTips: [
    "Waiting in a committee. The chair decides whether it gets a public hearing and a vote.",
    "A committee recommended it, and it waits for the Rules Committee (Assembly) or Senate Organization to put it on the calendar.",
    "Passed the Assembly or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The presiding officers sign it, then it goes to the governor.",
    "Presented to the governor, who has 6 days (not counting Sundays) to sign or veto it.",
    "Signed into law (a Wisconsin Act), sometimes with parts vetoed, or became law without the governor's signature.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of the members present in each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the Assembly or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in the next Legislature.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Finance", A: "Finance" },
  secondCommittee: "Bills that spend money often go on to the Joint Committee on Finance.",
  // The money step's funding asks for a bill in the Joint Committee on Finance (tracker.html's fundStep(), 2026-12-03;
  // states/wi/money.py, states/wi/NOTES.md "The money step"): one budget every two years, the first business of a new
  // Legislature. The governor's budget message is due the last Tuesday in January of the odd year unless a joint
  // resolution allows a later day (s. 16.45, Wis. Stats.), as it did for 19 of the last 20 budgets (LFB Informational Paper
  // 80, 2025); the budget bill is introduced by the Joint Committee on Finance right after it (s. 16.47(1m)), and its day,
  // each house's passage and the final day come from the bill's history (DATA.moneyFacts.budget). Joint Finance holds
  // agency briefings and public hearings around the state (April 2023), then votes item by item (May 2 to June 22, 2023);
  // each house then passes it (2023: June 28 and 29; 2025: July 2). Asks to each house's co-chair.
  fundCal: {
    sameSession: true,
    oddYears: true,
    govDue: (y) => DATA.moneyFacts?.budget?.[y]?.gov || `${y}-12-31`,
    govWhen: (y) => { const d = DATA.moneyFacts?.budget?.[y]?.gov; return d ? fmtDate(d).replace(/, \d{4}$/, "") : ""; },
    prep: (y) => {
      const past = Object.entries(DATA.moneyFacts?.budget || {}).filter(([k, f]) => +k < y && f.gov).slice(-2).map(([, f]) => fmtDate(f.gov));
      return { note: `The governor's ${y} budget is due the last Tuesday in January, unless the Legislature allows a later day, as it nearly always does${past.length ? ` (${past.join("; ")})` : ""}.`, rows: [
        { who: "gov", k: "f:gov", ask: ["include it in the governor's budget", "keep it out of the governor's budget"], role: "Writes the budget the Legislature starts from." },
      ] };
    },
    houses: {
      note: "The Joint Committee on Finance holds public hearings on it around the state in the spring, then votes on it item by item in May and June; both houses pass it by early July.",
      reps: ["help get it into the budget", "help keep it out of the budget"],
      chair: ["include it in the budget", "leave it out of the budget"],
      role: () => "Co-chairs the Joint Committee on Finance, which writes the Legislature's budget.",
    },
    chairLabel: (h) => `The ${h === "S" ? "Senate" : "Assembly"} co-chair of Joint Finance`,
    final: "The other house votes on the same bill within days; then the governor signs it and can veto parts of it.",
    finalRole: () => "Co-chairs the Joint Committee on Finance.",
    finalReps: ["help keep it in the budget", "help keep it out of the budget"],
    afterNote: "Now bills that cost money can pass on their own.",
  },
};
