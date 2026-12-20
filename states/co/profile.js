// Colorado: the page's settings and rules that are particular to this state. build_data.py puts this file into
// every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "co",
  name: "Colorado",
  abbr: "CO",
  // Steps that aren't news on a watchlist card.
  routine: /^((?:House|Senate) (?:Second|Third) Reading (?:Special Order - )?Laid Over|(?:House|Senate) Committee of the Whole Amendment|PLACED ON FLOOR|ENROLLED)/i,
  publicSite: "https://statebilltracker.org/co/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 10 days: becomes law", tip: "Sundays count (a deadline on a Sunday moves to Monday); 30 days after the session for bills that arrive at the end." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // One session a year; bills die when it adjourns.
  years: 1,
  sessionLabel: (s) => String(s),
  // Constitutional amendments the General Assembly refers are concurrent resolutions (HCR, SCR): adopted by two-thirds of
  // the members of each house, they go to the voters at the next general election (even Novembers), never to the
  // governor (Colorado Constitution, Art. XIX, Sec. 2). Since 2016 (Amendment 71) one needs 55% of the votes cast to pass,
  // except one that only repeals; citizens' initiatives aren't here.
  amendments: true,
  amendmentOnce: true,
  ballotEvenYears: true,
  amendmentVote: "two-thirds of each house's members",
  govReach: `<a href="https://governor.colorado.gov/contact-us" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Constituent services <a class="phone" href="tel:+13038662885" data-contact="call|governor">(303) 866-2885</a>`,

  // The General Assembly's bill page: "HB25-1001", "SB25-001" (Senate numbers have three digits: "SB25-1" is a 404),
  // "HCR24-1002", "SCR24-003".
  billUrl(p, session = DATA.session) {
    // (A special session's bill, "HBXA1001", is HB25B-1001.)
    const [, kind, x, n] = p.match(/^([A-Z]+?)(?:X([A-I]))?(\d+)$/) || [, p.slice(0, 2), "", p.slice(2)];
    return `https://leg.colorado.gov/bills/${kind}${String(session).slice(2)}${x ? "BCDEFGHIJ"["ABCDEFGHI".indexOf(x)] : ""}-${kind[0] === "S" ? n.padStart(3, "0") : n}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text, votes, fiscal notes and summary`)).join("<br>");
  },

  // The regular session opens no later than the second Wednesday of January and lasts at most 120 days (Colorado
  // Constitution, Art. V, sec. 7). `opened` holds a year that opens earlier (2027: January 11, HJR26-1031, so its 120th
  // day is May 10); `dated` a year whose last day differs.
  opened: { 2027: "2027-01-11" },
  dated: {},
  nth(year, month, weekday, nth) {
    const t = new Date(year, month - 1, 1); t.setDate(1 + ((weekday - t.getDay() + 7) % 7) + 7 * (nth - 1));
    return `${year}-${String(month).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  opens: (year) => STATE.opened[year] || STATE.nth(year, 1, 3, 2),
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (year) => STATE.dated[year] || STATE.plusDays(STATE.opens(year), 119),
  // The governor has 10 days during the session, Sundays included (a Sunday last day moves to Monday: In re Senate
  // Resolution, 9 Colo. 632 (1886), the Constitution's annotations), and 30 days after it adjourns (Art. IV, sec. 11).
  govDeadline(iso, session, special) {
    if (!iso) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const plus = (from, n, sundays) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (sundays || t.getDay() !== 0) n--; } return ymd(t); };
    if (special) return plus(iso, 30, true);  // (a special session's bill comes as it adjourns)
    const tenDay = plus(iso, 10, true), ten = new Date(`${tenDay}T12:00`).getDay() === 0 ? plus(tenDay, 1, true) : tenDay;
    const end = STATE.sessionEnds(+iso.slice(0, 4));
    // The thirty days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    const after = plus(end, 30, true);
    return ten <= end || iso > after ? ten : after;
  },
  dueLabel: () => "Governor's decision due (10 days during the session, 30 days after it)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 10 days,
  // Sundays included, or 30 days after the adjournment (Const. Art. IV, sec. 11); the session's 120 days are fixed by
  // Art. V, sec. 7.
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), end = STATE.sessionEnds(DATA.session), due = STATE.govDeadline(end);
    if (t > end) return t <= due ? `Once sent, the governor has until ${fmtDate(due)} to act` : "";
    return "Once sent, the governor has 10 days, or 30 after adjournment";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the Speaker and the Senate President, then go to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "First the Speaker and the Senate President sign it. The governor can veto items in a bill that spends money. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or speak up at the hearing" row (tracker.html's testifyRow()): the General Assembly's public
  // testimony sign-up (leg.colorado.gov/testimony, which forwards to sites.coleg.gov/public-testimony). One form for every
  // hearing, with no link to a bill (the app keeps the choice in the browser), so the visitor picks the bill there.
  // Facts from the app's About, FAQ and Help pages (2026-12-03): all testimony needs the sign-up; For, Against, Neutral,
  // Amend or Questions only; in person, remote or written (1,500 characters or a document); remote closes when the
  // hearing begins; testimony and registrations are public records posted with the meeting's staff summary.
  testify: {
    head: (day) => `Or speak up at the ${day} hearing`,
    desc: "Sign up on the Legislature's form, then pick this bill.",
    button: "Sign up",
    url: () => "https://leg.colorado.gov/testimony",
    tip: "You don't have to speak. Signing up takes a few minutes and needs no account: pick for, against or neutral, then testify in person, on Zoom, or in writing. What you send is a public record, posted with the hearing's summary.",
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingsAll: "Every bill gets one.",
  townWord: "City, town or county",
  addressLookup: true,
  findReps: "https://leg.colorado.gov/find-my-legislator",
  oneNumber: true,
  diesAfterFloor: () => "The session has adjourned, so it died. It would have to be introduced again in a later session.",
  outOfTimeLine: "Died when the session ended",

  heldLabel: "Laid over",
  heldTip: "The committee laid it over without a vote; near the end of the session that ends it.",
  heldNote: "laid over by the committee without a vote; near the end of the session that ends the bill.",

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session ended ${fmtDate(end).replace(/, \d{4}$/, "")}. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.govDeadline(adj);
    return {
      leg: [["", open, adj, "Regular session"]],
      gov: [["light", open, adj, "10 days a bill"], ["", adj, due, "30 days"]],
      events: [
        [open, "up", LEG, MD(open), "The 120-day regular session opens."],
        [adj, "down", LEG, MD(adj), "The session adjourns. Bills that didn't pass both houses die."],
        [STATE.plusDays(adj, 91), "down", LEG, MD(STATE.plusDays(adj, 91)), "Most new laws take effect, the day after the 90 days following the session."],
      ],
      note: "The governor has 10 days to act during the session, and 30 days after it ends for bills passed at the end.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's list of members",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Every bill gets a hearing.", "Colorado's committees of reference must hear every bill referred to them. The Speaker or the Senate President picks the committee."],
    ["Committees vote bills up or down.", "A committee refers a bill on (to another committee or the floor), lays it over, or kills it by \"postponing it indefinitely\"."],
    ["Bills that cost money go to Appropriations.", "Bills with a cost go on to the Appropriations Committee, which many hold until the budget is set late in the session."],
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
    "In a committee, which hears it and votes to refer it on, or kills it by postponing it indefinitely.",
    "A committee sent it to the floor. The full house debates and amends it on second reading, then votes on third reading.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The Speaker and the Senate President sign it, then it goes to the governor.",
    "Sent to the governor, who has 10 days during the session or 30 days after it.",
    "Signed into law (or became law without the governor's signature, or over a veto).",
    "Vetoed by the governor. Overriding a veto takes two-thirds of the members of each house, while the session lasts.",
  ],
  pastStageTips: [
    "Killed or laid over in committee, or never acted on before the session adjourned.",
    "A committee recommended it, but it never got through the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Appropriations", H: "Appropriations" },
  secondCommittee: "Bills that cost money go on to the Appropriations Committee.",
  // The money step (2026-12-05; states/co/money.py, states/co/NOTES.md "The money step"; tracker.html's moneyAhead() calls
  // this): a bill in a house's Appropriations Committee (the version's status says which house: "Passed the Senate" is the
  // House's), with what became of such bills in the finished sessions (DATA.moneyRoute.sent: [sent, laws, laws reported
  // after the Long Bill passed, held]). The Long Bill itself gets no line.
  moneyLine: (b, M, R, inComm) => {
    const v = b.vers.find((x) => x.committee && commKey(x.committee) === "appropriations");
    if (!v || /\bLong Appropriations Bill\b/i.test(b.title || "")) return null;
    const st = v.statusDesc || "", h = /^In Senate|Passed the House/i.test(st) ? "S" : /^In House|Passed the Senate/i.test(st) ? "H" : null;
    const x = h && R.sent?.[h];
    if (!h) return null;
    // (The owner's plain pattern of 2026-12-05: what's going on, how bills like it did, then fundStep()'s note.)
    const rule = h === "H" ? " (House Rule 25(e)(1)(E.3))" : "";
    const tip = `A bill that costs the state money carries its own appropriation, so once a committee approves it on its merits it goes to the Appropriations Committee, which weighs its cost${rule}. The Joint Budget Committee writes the budget, the Long Bill, in February and March; it passes in April, and the Appropriations Committees take up many of these bills after that, from the money the budget leaves for new laws. The session ends in early May.`;
    const what = `This bill would cost money, so it also goes to the ${TERM(`${HOUSE[h]} Appropriations Committee`, tip)}.`;
    if (!(x?.[0] >= 40)) return { lines: [what], likely: true };
    const r = x[1] >= 20 ? x[2] / x[1] : 0, after = r >= 0.6 ? ", most after the budget passed in April" : r >= 0.4 ? ", about half of them after the budget passed in April" : "";
    return { lines: [what, likeIt(x[1] / x[0], R.years[0], R.years[1], { tail: after })], likely: true };
  },
  // The funding asks (fundStep(), 2026-12-05): one budget a year, the Long Bill, written by the Joint Budget Committee from
  // the governor's request of early November and passed in April. Bills that cost money aren't funded in the Long Bill
  // (it follows current law) but by their own appropriation clauses, so the asks are to the Appropriations Committees and
  // your legislators until the budget passes (money.py gives no house days, so no "final budget" season), then
  // afterNote: the committees take up most of these bills in the session's last weeks (the bill's own committee row asks
  // the chair).
  fundCal: {
    govDue: (y) => `${y - 1}-11-01`,
    govWhen: "in November",
    govLabel: "The governor's budget request",
    houses: {
      note: "After the budget passes in April, the committee decides which bills to pay for from the money left over.",
      reps: ["help get it funded", "help keep it from being funded"],
      chair: ["fund it", "not fund it"],
      role: (h) => `Chairs the ${HOUSE[h]} Appropriations Committee, which weighs what bills cost.`,
    },
    chairAsk: ["fund it", "not fund it"],
    afterNote: "Now the committee decides which bills to pay for from the money left over, before the session ends in early May.",
  },
};
