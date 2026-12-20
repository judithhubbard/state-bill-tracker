// Arizona: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "az",
  name: "Arizona",
  abbr: "AZ",
  // Steps that aren't news on a watchlist card.
  routine: /^(Prefiled|House First Reading|House Second Reading|Senate First Reading|Senate Second Reading|Transmit to (?:House|Senate)|Referred to committee|House Placed on Consent Calendar|Senate Consent Calendar)/i,
  publicSite: "https://statebilltracker.org/az/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Not counting Sundays; 10 days after the session adjourns." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // One regular session a year; bills die when it adjourns.
  years: 1,
  sessionLabel: (s) => String(s),
  govReach: `<a href="https://azgovernor.gov/office-arizona-governor/form/voice-an-opinion" target="_blank" rel="noopener" data-contact="online|governor">Share your opinion with the governor</a> · Phoenix <a class="phone" href="tel:+16025424331" data-contact="call|governor">(602) 542-4331</a>`,

  // Concurrent resolutions proposing constitutional amendments pass each house once, by a majority of its members, then go
  // to the voters at the next general election (even years), never to the governor (Arizona Constitution, Art. XXI, sec. 1;
  // the Legislature can call a special election by two-thirds of each house, which it rarely does).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of the members of each house",
  ballotEvenYears: true,

  // The Legislature's bill page (apps.azleg.gov, linked from Open States' record) for status, text and votes.
  billUrl(p) {
    const v = (BILLS || []).flatMap((b) => b.vers).find((x) => x.p === p);
    return v?.link || "https://www.azleg.gov/bills/";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(v.p)}: status, text and votes`)).join("<br>");
  },

  // The session opens the second Monday of January and runs until it adjourns sine die, set by the Legislature (in recent
  // years from April to late June). `dated` holds each year's sine die day, from the Legislature's session summaries
  // (azleg.gov, alispdfs/<leg>/<session>/House/SummaryComplete.pdf; add each year's); a year without one is taken as June 30.
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + 7);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  dated: { 2023: "2023-07-31", 2024: "2024-06-15", 2025: "2025-06-27", 2026: "2026-06-13" },
  sessionEnds: (year) => STATE.dated[year] || `${year}-06-30`,
  // The governor has 5 days (not counting Sundays) during the session, and 10 days (not counting Sundays) after it adjourns
  // (Arizona Constitution, Art. V, sec. 7).
  govDeadline(iso) {
    if (!iso) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const plus = (from, n) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; } return ymd(t); };
    const end = STATE.sessionEnds(+iso.slice(0, 4)), five = plus(iso, 5);
    // The ten days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    // A fifth day on the sine die day itself is cut short by the adjournment, so it gets the ten days (Art. V, sec. 7).
    const after = plus(end, 10);
    return five < end || iso > after ? five : after;
  },
  dueLabel: () => "Governor's decision due (5 days during the session, 10 after it, not counting Sundays)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // or 10 after the final adjournment, not counting Sundays (Const. Art. V, sec. 7). The date only once the year's sine die
  // day is recorded in `dated`.
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = DATA.session, end = STATE.sessionEnds(y), due = STATE.govDeadline(end);
    if (STATE.dated[y] && t > end) return t <= due ? `Once sent, the governor has until ${fmtDate(due)} to act` : "";
    return "Once sent, the governor has 5 days, or 10 after adjournment, not counting Sundays";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses go to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "The governor can also veto items in a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town, community or county",
  addressLookup: true,
  findReps: "https://www.azleg.gov/findmylegislator/",
  oneNumber: true,
  diesAfterFloor: () => "The session has ended, so it died. It would have to be introduced again next year.",
  outOfTimeLine: "Died when the session ended",

  // Every bill goes through each house's Rules Committee, which checks it before the floor.
  committeeNext: {
    "Rules": "the Rules Committee decides whether it goes on to the floor.",
  },
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session ended ${fmtDate(end)}. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.govDeadline(adj);
    return {
      leg: [["", open, adj, "Regular session"]],
      gov: [["light", open, adj, "5 days a bill"], ["", adj, due, "10 days"]],
      events: [
        [open, "up", LEG, MD(open), "The session opens."],
        [adj, "down", LEG, MD(adj), "Sine die: the session adjourns. Bills that didn't pass both houses die."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act during the session, and 10 days after it adjourns.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's records",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Every bill starts in a committee on its subject.", "The Speaker or the Senate President assigns it to one or more standing committees, whose chairs decide whether it gets a hearing."],
    ["Then the Rules Committee and caucuses.", "Each house's Rules Committee checks every bill before the floor, and each party's caucus discusses it."],
    ["Then the Committee of the Whole.", "The full house debates and amends it as the Committee of the Whole, then votes on third reading."],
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
    "Waiting in a committee. The chair decides whether it gets a hearing and a vote.",
    "A committee approved it, and it waits for the Rules Committee, the caucuses and the full house.",
    "Passed the Senate or the House, but not both. Both houses have to pass the same text.",
    "Passed both houses. It goes to the governor.",
    "With the governor, who has 5 days (not counting Sundays) during the session or 10 after it.",
    "Signed into law (or became law without the governor's signature), with a chapter number.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of each house's members (three-fourths for an emergency measure).",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the Senate or the House, but not both.",
    "Passed both houses; no signature or veto is recorded.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  commPairs: {},
  commNotes: {},
  // (The Senate's money committee is "Appropriations, Transportation and Technology" in 2025-26's second year; check the
  // name each January: states/az/NOTES.md "The money step".)
  moneyCommittees: { S: "Appropriations, Transportation and Technology", H: "Appropriations" },
  secondCommittee: "Bills that cost money may also go to an Appropriations Committee.",
  // The money step (2026-12-05; states/az/money.py, NOTES.md "The money step"; tracker.html's moneyAhead() calls this), in
  // the owner's plain pattern of 2026-12-05: what's going on, how bills like it did, then (fundStep()'s note) how the
  // budget is made. A bill whose title says it makes an appropriation: it needs a spot in the budget, and what became of
  // such bills; else a bill in an Appropriations Committee, and what became of such bills.
  moneyLine: (b, M, R, inComm) => {
    const v = inComm.find((x) => /^appropriations\b/i.test(x.committee || ""));
    const h = v ? (/senate/i.test(v.statusDesc || "") ? "S" : "H") : null;
    const tip = "The Speaker and the Senate President assign each bill to its committees when it’s introduced; a bill that spends money usually goes to Appropriations after its policy committee. The governor proposes the budget in January (A.R.S. 35-111); it should pass before the fiscal year starts July 1.";
    const ap = R.ap, sent = h && R.sent?.[h], lines = [];
    // (A tax bill in Appropriations, "TPT; exemption; utilities; repeal", gets the committee line but no funding asks.)
    const tax = /\b(?:tax\w*|tpt|exemptions?|credits?|deductions?|fees?)\b/i.test(b.title || "");
    if (M.ap && ap?.[0] >= 40) {
      const on = ap[2] >= 20 ? ` ${likeIt(ap[3] / ap[2], R.sentYears[0], R.sentYears[1], { what: "bills like it that got out of their first committee", did: "went on to Appropriations" })}` : "";
      lines.push(`This bill ${TERM("would spend state money", `Its short title says “appropriation”: the bill itself would set aside state money.${on} ${tip}`)}, so it also needs a spot in the budget.`, likeIt(ap[1] / ap[0], R.apYears[0], R.apYears[1]));
    } else if (sent?.[0] >= 40) {
      const comm = TERM(`${HOUSE[h]} Appropriations Committee`, tip);
      lines.push(tax ? `It's in the ${comm}, which weighs what bills cost.` : `This bill would cost money, so it also goes to the ${comm}.`, likeIt(sent[1] / sent[0], R.sentYears[0], R.sentYears[1]));
    }
    return { lines, likely: !!(M.ap || (h && !tax)), comms: h ? { [h]: v.committee } : {} };
  },
  // The funding asks (tracker.html's fundStep()): the governor until the budget comes out, five days after the session
  // opens (A.R.S. 35-111); then your legislators and each house's Appropriations chair (else its leader; the House chair
  // from contacts.py's hand list while the web service names none) until the general appropriations act passes
  // (DATA.moneyFacts.budget, from its history). Arizona's budget is worked out by the leaders and the governor and passed
  // in a few days (Jun 15, 2024; Jun 27, 2025; Jun 11, 2026), so there are no separate House and Senate budget seasons.
  fundCal: {
    govDue: (y) => { const [a, m, d] = STATE.opens(y).split("-").map(Number), t = new Date(a, m - 1, d + 5); return `${y}-01-${String(t.getDate()).padStart(2, "0")}`; },
    govWhen: "in January",
    prep: (y) => ({ note: "The governor proposes a budget in January. Then legislative leaders and the governor work out the final one, which usually passes in a few days in June.", rows: [
      { who: "gov", k: "f:gov", ask: ["include it in the budget", "keep it out of the budget"], role: "Proposes the budget the Legislature starts from." },
    ] }),
    houses: {
      note: "Arizona's budget is worked out by legislative leaders and the governor, and usually passes in a few days in June.",
      reps: ["help get it into the budget", "help keep it out of the budget"],
      chair: ["include it in the budget", "leave it out of the budget"],
      role: (h) => `Chairs the ${HOUSE[h]} ${STATE.moneyCommittees[h]} Committee.`,
    },
    leadRole: (h) => `Leads the ${HOUSE[h]}, and works out the budget with the other house's leaders and the governor.`,
  },
};
