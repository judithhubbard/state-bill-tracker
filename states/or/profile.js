// Oregon: the page's settings and rules that are particular to this state. build_data.py puts this file into
// every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "or",
  name: "Oregon",
  abbr: "OR",
  // Steps that aren't news on a watchlist card.
  routine: /^(First reading|Introduction and first reading|Referred to (?:Speaker|President).s desk|Second reading|Carried over|Rules suspended\. Carried over|Vote explanation|Assigned to|Returned to|Effective date|Speaker signed|President signed|ENROLLED)/i,
  publicSite: "https://statebilltracker.org/or/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Weekdays only; 30 weekdays after the session for bills that arrive at the end." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // One session a year; bills die when it adjourns.
  years: 1,
  sessionLabel: (s) => String(s),
  // Joint resolutions proposing constitutional amendments pass once, by a majority of each house's members, then go to
  // the voters at the next general election (in November of an even year) unless the Legislature calls a special
  // election; never to the governor (Oregon Constitution, Art. XVII, sec. 1). A revision needs two-thirds (sec. 2).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members (two-thirds for a revision)",
  ballotEvenYears: true,
  govReach: `<a href="https://www.oregon.gov/gov/Pages/share-your-opinion.aspx" target="_blank" rel="noopener" data-contact="online|governor">Share your opinion with the governor</a> · Salem <a class="phone" href="tel:+15033784582" data-contact="call|governor">(503) 378-4582</a>`,

  // The Legislature's bill page (OLIS).
  // (A special session's bill, "HBXA3991", is its HB 3991: liz/2025S1.)
  special: (p) => { const m = /^([A-Z]+)X([A-I])(\d+)$/.exec(p); return m ? [m[1] + m[3], `S${"_ABCDEFGHI".indexOf(m[2])}`] : [p, "R1"]; },
  billUrl: (p, session = DATA.session) => `https://olis.oregonlegislature.gov/liz/${session}${STATE.special(p)[1]}/Measures/Overview/${STATE.special(p)[0]}`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text, votes and analyses`)).join("<br>");
  },

  // A long session in odd years opens (organizes) the second Monday of January; its 160 days at most run from the Tuesday
  // after Martin Luther King Day, 8 days later. A short one in even years opens February 1, or the next Monday when
  // February 1 is a Thursday to Sunday, and lasts 35 days at most (ORS 171.010; Oregon Constitution, Art. IV, sec. 10).
  // Either can be extended 5 days at a time by two-thirds of each house (not modeled).
  monday(year, month, nth) {
    const t = new Date(year, month - 1, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + 7 * (nth - 1));
    return `${year}-${String(month).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  opens: (year) => year % 2 ? STATE.monday(year, 1, 2) : [4, 5, 6, 0].includes(new Date(year, 1, 1).getDay()) ? STATE.monday(year, 2, 1) : `${year}-02-01`,
  sessionEnds(year) {
    const [y, m, d] = STATE.opens(year).split("-").map(Number), t = new Date(y, m - 1, d + (year % 2 ? 8 + 159 : 34));
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The governor has 5 days (not counting Saturdays and Sundays) during the session; a bill that arrives after it adjourns,
  // or too late, gets 30 days after adjournment, Saturdays and Sundays excepted (holidays count) (Art. V, sec. 15b).
  govDeadline(iso, session, special) {
    if (!iso) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const plus = (from, n) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0 && t.getDay() !== 6) n--; } return ymd(t); };
    // (A special session's bill gets 5 days while it sits and 30 after its adjournment, but the profile has no special
    // sessions' dates: this counts 30 from delivery.)
    if (special) return plus(iso, 30);
    const end = STATE.sessionEnds(+iso.slice(0, 4)), five = plus(iso, 5);
    // The thirty days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    const after = plus(end, 30);
    return five <= end || iso > after ? five : after;
  },
  dueLabel: () => "Governor's decision due (5 weekdays during the session, 30 weekdays after it)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // or 30 after the adjournment, not counting Saturdays and Sundays (Const. Art. V, sec. 15b). No date: the session can end
  // before its limit, and the profile doesn't record the day.
  waitingLine: (live) => live ? "Once sent, the governor has 5 weekdays, or 30 weekdays after adjournment" : "",
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the Speaker and the Senate President, then go to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "First the Speaker and the Senate President sign it. The governor can veto items in a budget bill and a new bill's emergency clause. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or send testimony" row (tracker.html's testifyRow()): OLIS's written
  // testimony form for the committee (liz/<session>R1/Testimony/<code>; DATA.commCodes from convert.py's
  // testimony_codes(); checked 2026-12-02: taken until 48 hours after the meeting starts, posted publicly with name and city).
  testify: {
    head: (day) => `Or send testimony for the ${day} hearing`,
    desc: "Send written testimony, until 48 hours after it starts.",
    button: "Send testimony",
    url: (b, v, meet, code) => `https://olis.oregonlegislature.gov/liz/${DATA.session}${STATE.special(b.nums[0])[1]}/Testimony/${code}`,
    closes: (w) => new Date(new Date(w).getTime() + 48 * 3600e3).toISOString(),
    tip: "You don't have to speak. Written testimony takes a few minutes: type it in or upload a PDF. It's posted online with your name and city, so leave out anything private. It's taken until 48 hours after the hearing starts.",
  },
  townWord: "City or county",
  addressLookup: true,
  findReps: "https://www.oregonlegislature.gov/FindYourLegislator/leg-districts.html",
  oneNumber: true,
  diesAfterFloor: () => "The session has adjourned, so it died. It would have to be introduced again next year.",
  outOfTimeLine: "Died when the session ended",

  // Even years' short sessions have far fewer bills: say so, so the counts don't look wrong.
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    const short = y % 2 ? "" : ` It was a short session: 35 days, and each legislator and committee could introduce only a few bills, so there are far fewer bills than in a long session.`;
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session ended ${fmtDate(end).replace(/, \d{4}$/, "")}. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.${short}`;
    if (!(y % 2) && t <= end)
      return `${y} is a short session: 35 days, and each legislator and committee can introduce only a few bills.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.govDeadline(adj);
    return {
      leg: [["", open, adj, Y % 2 ? "Long session" : "Short session"]],
      gov: [["light", open, adj, "5 days a bill"], ["", adj, due, "30 weekdays"]],
      events: [
        [open, "up", LEG, MD(open), Y % 2 ? "The long session opens (160 days at most)." : "The short session opens (35 days at most)."],
        [adj, "down", LEG, MD(adj), "The session adjourns. Bills that didn't pass both houses die."],
        [`${Y + 1}-01-01`, "down", LEG, "January 1", "Many new laws take effect; others on the 91st day after adjournment."],
      ],
      note: "The governor has 5 days (not counting Saturdays and Sundays) to act during the session, and 30 weekdays after it adjourns for bills that arrive at the end.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's list of members",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  // Most committees belong to one house; joint committees (Ways and Means, the budget committee) have members of both.
  commIntro: [
    ["Every bill starts in a committee on its subject.", "Each house has its own committees; the Speaker or the Senate President decides where a bill goes. The committee holds a public hearing, then a work session where it votes."],
    ["Committees have deadlines.", "Each session sets dates by which committees must act on bills; a bill that misses them usually dies \"in committee upon adjournment\"."],
    ["Bills that cost money go to Ways and Means.", "The Joint Committee on Ways and Means, with members of both houses, writes the budget and decides most bills with a cost; tax bills go to the revenue committees."],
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
    "Waiting in a committee, which holds a public hearing and then votes in a work session. Bills with a cost also go to the Joint Committee on Ways and Means.",
    "A committee reported it favorably, and it's on the House or Senate calendar for a vote.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The Speaker and the Senate President sign it, then it goes to the governor.",
    "Sent to the governor, who has 5 days during the session or 30 weekdays after it.",
    "Signed into law (or became law without the governor's signature).",
    "Vetoed by the governor. Overriding a veto takes two-thirds of the members present in each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the session adjourned.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Ways and Means", H: "Ways and Means" },
  secondCommittee: "Bills that cost money go on to the Joint Committee on Ways and Means.",
  // The money step's funding asks (tracker.html's fundStep(), 2026-12-02; states/or/money.py): the governor's budget by
  // December 1 of the even year before a long session (ORS 291.218(2); February 1 when a new governor takes office, ORS
  // 291.222(4)); one budget for both houses, written in the Joint Committee on Ways and Means and its seven subcommittees,
  // passed in the session's last days (HB 5006, June 27, 2025). Each house's co-chair (states/or/contacts.py lists a
  // joint committee's own co-chair in each house). The short even-year sessions rebalance it (HB 5204 of 2026).
  fundCal: {
    prepFrom: "09-01",
    govDue: (y) => (y % 2 ? `${y - 1}-12-01` : STATE.opens(y)),
    govWhen: (y) => (y % 2 ? "by December 1" : ""),
    houses: {
      note: (y) => (y % 2 ? "Both houses write one budget together, in the Joint Committee on Ways and Means; it passes in the session's last days."
        : "In the short session the Joint Committee on Ways and Means adjusts the two-year budget; it passes in the session's last days."),
      reps: ["help get it into the budget", "help keep it out of the budget"],
      chair: ["include it in the budget", "leave it out of the budget"],
      role: (h) => `Co-chairs the Joint Committee on Ways and Means, which writes the budget.`,
    },
    chairLabel: (h) => `The ${h === "S" ? "Senate" : "House"} co-chair of Ways and Means`,
  },
};
