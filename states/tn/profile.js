// Tennessee: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "tn",
  // What the Legislature is called in sentences ("the General Assembly isn't meeting until ...").
  bodyName: "the General Assembly",
  name: "Tennessee",
  abbr: "TN",
  // Steps that aren't news on a watchlist card.
  routine: /^(Filed for introduction|Intro\.,|Introduced, Passed on First Consideration|P\dC|PNC held|Sponsor\(s\)|Sponsor change|No Action Taken|Engrossed|Received from House|Rcvd\. from S|Am\. withdrawn|Amendment withdrawn|H\. adopted am|Senate adopted Amendment|Signed by (?:Senate|H\.) Speaker|Effective date|Subst\. for comp|Senate substituted|Replaced by its companion|Rule #|Approved by Delayed Bills)/i,
  publicSite: "https://statebilltracker.org/tn/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "twins",
  unsigned: [{ law: "Not signed in 10 days: becomes law", tip: "Not counting Sundays, also after the session ends." }],
  override: { t: "A majority can override", tip: "A majority of the members elected to each house." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (a General Assembly, the 114th).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // Laws are numbered "Public Chapter 78" (local private acts: "Private Chapter").
  lawWord: "Public Chapter",
  // A joint resolution proposing an amendment to the Tennessee Constitution passes a majority of each house's members in
  // one General Assembly and two-thirds of each house's members in the next, then goes to the voters at the next
  // election for governor (Tennessee Constitution, Art. XI, sec. 3); never to the governor.
  amendments: true,
  // The next Legislature, where a first passage has to pass again (billfacts.js's lapsedOf(): once its time is up, a first
  // passage whose linked version there didn't pass reads "Died: not passed again in ...").
  amendmentNext: (s) => ({ sessions: [s + 2], ends: `${s + 3}-12-31`, label: `${s + 2}–${String(s + 3).slice(2)}` }),
  amendmentVote: "a majority of each house's members in one General Assembly, then two-thirds of each house's members in the next",
  ballotYear(d) {
    let y = +(d || String(DATA.session)).slice(0, 4);
    while (y % 4 !== 2) y++;  // governors are elected in 2026, 2030, ...
    return y;
  },
  amendmentAgain(b) {
    const y = +([b.dates.passS, b.dates.passA].sort().pop() || String(DATA.session)).slice(0, 4), vote = y % 2 ? y + 1 : y;
    return `Next: the General Assembly elected in November ${vote} has to pass it again, by two-thirds of each house's members; then it goes to the voters at the next election for governor.`;
  },
  // The governor's office (not checked by the owner yet).
  govReach: `<a href="https://www.tn.gov/governor/contact-us.html" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Nashville <a class="phone" href="tel:+16157412001" data-contact="call|governor">(615) 741-2001</a>`,

  // Each bill's page on the General Assembly's site (v.link, from LegiScan's record) and on LegiScan.
  billUrl: (p, session = DATA.session) => `https://wapp.capitol.tn.gov/apps/BillInfo/Default.aspx?BillNumber=${STATE.padded(p)}&GA=${114 + (session - 2025) / 2}`,
  // (An extraordinary session's record, "HBXB7001", is LegiScan's and the General Assembly's HB 7001 of the same session.)
  padded: (p) => p.replace(/X[A-I](?=\d+$)/, "").replace(/^([A-Z]+)(\d+)$/, (m, k, n) => k + n.padStart(4, "0")),
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => `${link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text and amendments`)} · ${link(`https://legiscan.com/TN/bill/${STATE.padded(v.p)}/${DATA.session}`, "on LegiScan")}`).join("<br>");
  },

  // The odd year's organizational session starts the second Tuesday of January (Tennessee Constitution, Art. II, sec. 8);
  // the even year's opening is set by joint resolution, in practice the second Tuesday too. Each usually ends in late
  // April; `dated` holds the actual last days. A General Assembly lasts until the next one convenes.
  dated: { 2023: "2023-04-21", 2024: "2024-04-25", 2025: "2025-04-22", 2026: "2026-04-23" },
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((2 - t.getDay() + 7) % 7) + 7);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  adjourns: (year) => STATE.dated[year] || `${year}-04-25`,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => STATE.plusDays(STATE.opens(session + 2), -1),
  // The governor has 10 days, not counting Sundays, after a bill is presented to sign or veto it; a bill the governor doesn't
  // act on becomes law, in session or after it (Art. III, sec. 18: there's no pocket veto).
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    let n = 10;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (10 days, not counting Sundays, after it's sent)",

  // No rule sets when bills are sent: LegiScan's records (data/tn/legiscan) show the last ones sent 17 to 21 days after
  // adjournment (May 16, 2024; May 9, 2025, one May 27; May 13, 2026), so the last deadline is counted from adjournment + 21.
  passedBothBy: (session) => STATE.govDeadline(STATE.plusDays(STATE.adjourns(session + 1), 21)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 10 days,
  // not counting Sundays, also after adjournment (Const. Art. III, sec. 18).
  waitingLine: (live) => live ? "Once sent, the governor has 10 days, not counting Sundays" : "",
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the Speakers of both houses, then sent to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 10 days to sign or veto it.",
    term: "10 days",
    tip: "Not counting Sundays. First the Speakers of the Senate and the House sign it. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town or county",
  addressLookup: true,
  // Members' terms end at the November election (Art. II, sec. 3), so a special session would have to come before it.
  diesAfterFloor: (y2) => `Unless lawmakers return for a special session before the November ${y2} election, it dies with the General Assembly.`,
  outOfTimeLine: "Died when the General Assembly ended",

  // Set aside without a vote: the sponsor took it off notice, the House put it behind the budget, the Senate committee sent
  // it to its general subcommittee or to summer study, or tabled it.
  heldAction: /^(Taken off notice|Assigned to General Subcommittee|Deferred to Summer Study|Lay on the Table|Tabled)/i,
  // ... unless a committee took it up on a later day, in either version (back on its calendar, voted on, reported):
  // HB 308 of 2025, off notice in February, voted down in April (2026-12-11).
  heldUndone: /^(?:Placed on (?:s\/c )?cal|Failed|Approved by|REPORTED|Rec\.? for|Recommended)/i,
  heldLabel: "Set aside",
  heldTip: "Set aside without a vote: the sponsor took it off notice, or a Senate committee sent it to its general subcommittee or to summer study, where bills usually stay.",
  heldNote: "the sponsor took it off notice, or a Senate committee sent it to its general subcommittee or to summer study, where bills usually stay.",
  committeeNext: {
    "Calendar and Rules": "the Calendar and Rules Committee decides whether and when it gets a House floor vote.",
    "Calendar": "the Senate Calendar Committee puts it on a floor calendar.",
  },
  chairAsks: {
    "Calendar and Rules": ["schedule it for a floor vote", "keep it off the floor calendar"],
    "Calendar": ["schedule it for a floor vote", "keep it off the floor calendar"],
  },

  // The note above the bill list between sessions (empty while the General Assembly meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y)) return "";
    if (t > STATE.adjourns(y) && t < STATE.opens(y + 1))
      return `The General Assembly finished its first session ${fmtDate(STATE.adjourns(y))}. Bills that didn't pass stay alive for the second session, which starts ${fmtDate(STATE.opens(y + 1))}.`;
    if (t > STATE.adjourns(y + 1))
      return `The General Assembly finished its second session ${fmtDate(STATE.adjourns(y + 1))}. Bills that didn't pass both houses died; the next General Assembly starts ${fmtDate(STATE.opens(y + 2))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} General Assembly starts ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y), o2 = STATE.opens(Y + 1), a2 = STATE.adjourns(Y + 1);
    return {
      leg: [["", o1, a1, "First session"], ["light", a1, o2, "Interim"], ["", o2, a2, "Second session"], ["light", a2, STATE.sessionEnds(Y), "Interim"]],
      gov: [["light", o1, STATE.govDeadline(STATE.plusDays(a1, 21)), "Acts on bills"], ["light", o2, STATE.govDeadline(STATE.plusDays(a2, 21)), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MD(o1), "The General Assembly convenes; bills filed since November."],
        [a1, "down", LEG, MD(a1), "The first session ends. Bills that didn't pass stay alive."],
        [o2, "up", LEG, MD(o2), "The second session starts where the first left off."],
        [a2, "down", LEG, MD(a2), "The second session ends. Bills that didn't pass both houses die."],
        [`${Y}-07-01`, "down", LEG, "Jul 1", "Most new laws take effect July 1."],
      ],
      note: "The governor has 10 days (not counting Sundays) to act once a bill arrives.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from LegiScan and Open States",
  openUntil: (s) => `the ${span(s)} General Assembly ends in January ${s + 2}`,

  // The Senate's and the House's Calendar Committees schedule floor votes.
  commIntro: [
    ["Every bill is filed in both houses.", "A bill has a House number and a Senate number with the same text; each goes through its own house's committees, and when one passes its house the other house votes on it in place of its own."],
    ["House committees work through subcommittees.", "A House bill goes first to a subcommittee, then to the full committee, then (if it costs money) to Finance, Ways and Means, then to Calendar and Rules, which schedules floor votes. In the Senate, a committee sends bills to the Calendar Committee."],
    ["Bills can be set aside without a vote.", "The sponsor can take a bill off notice; a Senate committee can send it to its general subcommittee or to summer study; bills that cost money wait \"behind the budget\" until the budget passes."],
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
    "In a committee or subcommittee. The House's Calendar and Rules Committee and the Senate's Calendar Committee then decide when bills reach the floor.",
    "A committee approved it, and it's on (or headed to) the House or Senate floor calendar.",
    "Passed the House or the Senate, but not both. The other house votes on it in place of its own companion bill.",
    "Passed both houses. The Speakers of both houses sign it, then it goes to the governor.",
    "Sent to the governor, who has 10 days (not counting Sundays) to sign or veto it; if the governor does neither, it becomes law.",
    "Became law (signed, without the governor's signature, or over a veto), with a public chapter number.",
    "Vetoed by the governor. Overriding a veto takes a majority of the members elected to each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the General Assembly ended.",
    "A committee approved it, but it never got through the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This General Assembly is over. Bills that didn't become law have to be filed again in the next one.",

  // Each Senate committee's House counterpart and the subject it's shown under (2025-26 names).
  commPairs: {
    "Finance, Ways and Means": ["Finance, Ways and Means", "Budget and taxes"],
    "Calendar": ["Calendar and Rules", "Floor schedule"],
    "Commerce and Labor": ["Commerce", "Business and labor"],
    "Energy, Agriculture and Natural Resources": ["Agriculture and Natural Resources", "Agriculture and natural resources"],
    "Health and Welfare": ["Health", "Health"],
    "Transportation and Safety": ["Transportation", "Transportation"],
  },
  commNotes: {},
  moneyCommittees: { S: "Finance, Ways and Means", H: "Finance, Ways and Means" },
  secondCommittee: "Bills that cost money also go to Finance, Ways and Means in each house (in the House, first its subcommittee, where they often wait \"behind the budget\").",
  // The money step (2026-12-05; states/tn/money.py, states/tn/NOTES.md "The money step"; tracker.html's moneyAhead() reads
  // this), in the owner's plain pattern of 2026-12-05: a bill set aside "behind the budget" and still waiting there
  // (moneyOf(b).bb: [house, day, still]): it's on hold until the budget passes, and what became of such bills in the last
  // finished General Assembly; else a version in Finance, Ways and Means, and what became of that house's bills sent there.
  moneyLine: (b, M, R, inComm) => {
    const x = R.bb, bb = M.bb;
    const tip = "Bills that would cost the state money go on to each house’s Finance, Ways and Means Committee (in the House, first its subcommittee), which can set one aside “behind the budget” until the budget is settled. The governor’s appropriations bill is filed in February and passes both houses in the session’s last week, in April; then the committee takes up the bills behind the budget once more. Those whose cost the budget covers can move on; the rest are usually taken off notice.";
    const v = inComm.find((v) => isMoneyComm(v.p[0], v.committee));
    if (!v) return null;
    if (bb?.[2]) {
      const after = x?.[1] >= 20 && x[2] / x[1] >= 0.6 ? `, ${x[2] / x[1] >= 0.9 ? "nearly all" : "most"} after the budget passed in April` : "";
      const rate = x?.[0] >= 40 ? likeIt(x[1] / x[0], R.years?.[0], R.years?.[1], { tail: after }) : "";
      const day = fmtDate(bb[1]).replace(/, \d{4}$/, "");
      // (Once this year's budget has passed, fundStep()'s note says so: "was on hold".)
      const fin = DATA.moneyFacts?.budget?.[isoToday().slice(0, 4)]?.final, waits = !(fin && isoToday() >= fin);
      return { likely: true, lines: [`This bill ${waits ? "is" : "was"} ${TERM(waits ? "on hold until the budget passes" : "on hold until the budget passed", tip)} (since ${esc(day)}).`, ...(rate ? [rate] : [])] };
    }
    const h = v.p[0], s = R.sent?.[h];
    return { likely: true, lines: [`This bill would cost money, so it also goes to the ${TERM(`${HOUSE[h]} Finance, Ways and Means Committee`, tip)}.`, ...(s?.[0] >= 40 ? [likeIt(s[1] / s[0], R.years?.[0], R.years?.[1])] : [])] };
  },
  // The funding asks (tracker.html's fundStep()): one budget a year, the general appropriations bill. The governor proposes it
  // in the State of the State address, usually late January or early February (March 4 in 2019, a new governor's first
  // year), and the bill is filed a week or two later (DATA.moneyFacts.budget[y].gov, from the records); both houses pass it
  // in the session's last week (April 16 in 2025 and 2026).
  fundCal: {
    govDue: (y) => DATA.moneyFacts?.budget?.[y]?.gov || `${y}-${y % 4 === 3 ? "03-31" : "02-20"}`,
    govWhen: (y) => { const d = DATA.moneyFacts?.budget?.[y]?.gov; return d ? fmtDate(d).replace(/, \d{4}$/, "") : ""; },
    govLabel: "The governor's budget bill",
    prep: (y) => ({ note: `The governor proposes the ${y} budget in the State of the State address, usually in late January or early February.`, rows: [
      { who: "gov", k: "f:gov", ask: ["include it in the budget", "keep it out of the budget"], role: "Writes the budget the General Assembly starts from." },
    ] }),
    houses: {
      note: "Bills that cost money wait until the last days of the session, when lawmakers decide which ones to pay for.",
      reps: ["help get it funded", "help keep it out of the budget"],
      chair: ["fund it", "not fund it"],
      role: (h) => `Chairs the ${HOUSE[h]} Finance, Ways and Means Committee, which goes through the budget.`,
    },
    chairAsk: ["fund it", "not fund it"],
    final: "Both houses pass the budget within a day or so of each other.",
    afterNote: "Bills whose cost it covers can still pass in the session's last days; the others usually wait for another year.",
  },
};
