// New York: the page's settings and rules that are particular to this state. build_data.py puts
// this file into every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "ny",
  name: "New York",
  // The governor's office asks for ("requests") bills that passed both houses, in batches, through December.
  requestsBills: true,
  // The governor's pronoun, for "She could decide any day." (the bill panel's lit row, nearOf()); change it with the governor
  // (GOVERNORS in profile.py). A state without it says "The governor could ...".
  govPronoun: "She",
  // (The known lag, said in the "Checked ..." tips: the Senate's records show the governor's actions a day or two late;
  // A1541B, signed Dec 16, 2026, appeared Dec 18. tracker.html's checkedLine()/updatedTip().)
  checkLag: "The governor's actions reach the Senate's records a day or two after the governor acts.",
  // The public site, and the Worker that keeps published watchlists.
  publicSite: "https://statebilltracker.org/ny/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", A: "Assembly" },
  // (A bill passes both houses as two same-as bills, one in each: a member's page says a bill needs its other-house
  // version, tracker.html's personStats(). Elsewhere one bill goes house to house.)
  twinNeeded: true,
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "twins",
  unsigned: [{ law: "Not signed in 10 days: becomes law (rare)", tip: "Not counting Sundays. The 10 days start when the bill reaches the governor, which in New York is when the governor's office asks for it. From 2017 to 2026 no bill became law this way." }, { dies: "Sent at the end of the year, not signed in 30 days: dies (pocket veto, rare)", term: "at the end of the year", tip: "Going home in June is a recess, not an adjournment: the Legislature's year ends in late December. Bills it sends in those last days get 30 days from then, and one left unsigned dies, with no veto to override. One to five bills a session end this way." }],
  // When the pocket veto is the rule for a bill sent now (How's picture, tracker.html's pocketNow): a bill sent in the last
  // 10 days of the Legislature's year (it ends in late December; June is a recess) gets 30 days, and dies unsigned.
  pocketNow: (d) => d.getMonth() === 11 && d.getDate() >= 20,
  // The governor's step in How's picture: what happens in practice (2026-11-28, the owner).
  govNote: "The governor's office requests each bill when it's ready to act, any day through December. The governor then signs or vetoes it.",
  override: "Two-thirds can override",
  // How a session is written: 2025–26.
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // The governor's office, wherever it's the one to contact.
  // The bill panel's "Tell the Senate where you stand" row (tracker.html's testifyRow()): the
  // Senate's bill page, where anyone can vote Aye or Nay (checked 2026-12-02: name, email and address, which finds your
  // senator). Committees don't take public testimony, so it shows while the bill is on a Senate committee's agenda.
  testify: {
    houses: ["S"],
    head: () => "Or tell the Senate where you stand",
    desc: "Vote aye or nay on the Senate's site.",
    button: "Aye or nay",
    url: (b, v) => (v.p[0] === "S" ? STATE.billUrl(v.p) : null),
    tip: "A quick way to say where you stand: on the Senate's page for the bill, pick Aye or Nay and give your name, email and address. It takes a minute, and your senator sees it. Senate committees don't take public comment.",
  },
  govReach: `<a href="https://www.governor.ny.gov/content/governor-contact-form" target="_blank" rel="noopener" data-contact="online|governor">Send a message online</a> · <a class="phone" href="tel:+15184748390" data-contact="call|governor">(518) 474-8390</a>`,

  billUrl(p, session = DATA.session) {
    return `https://www.nysenate.gov/legislation/bills/${session}/${p.replace(/(\d)[A-Z]$/, "$1")}`;
  },
  // One print's full text (the bill panel's "What changed since it was introduced": "Full text of S620C").
  versionUrl(n, v, session = DATA.session) {
    return `https://www.nysenate.gov/legislation/bills/${session}/${n}${v ? `/amendment/${v}` : ""}`;
  },
  // The Senate's bill page has the text and, for Senate bills, the sponsor's memo; Assembly memos are on the Assembly's site.
  // (With its history, Actions=Y, since 2026-12-24: the owner opened A11560's link after it was signed and saw no signing.)
  asmUrl(p, session = DATA.session) {
    return `https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=A${p.slice(1).replace(/^\d+/, (n) => n.padStart(5, "0"))}&term=${session}&Summary=Y&Actions=Y&Text=Y&Memo=Y`;
  },
  textLinks(b) {
    // Each house's site has its own version's text and its sponsor's memo.
    const s = b.vers.find((v) => v.p[0] === "S"), a = b.vers.find((v) => v.p[0] === "A");
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return [s && link(STATE.billUrl(s.p), `${esc(s.p)} on the Senate's site: text and sponsor's memo`),
      a && link(STATE.asmUrl(a.p), `${esc(a.p)} on the Assembly's site: history, text and sponsor's memo`)].filter(Boolean).join("<br>");
  },

  // The governor has 10 days, not counting Sundays, after delivery; after the Legislature's final
  // adjournment, 30 days (NY Constitution, Art. IV, sec. 7).
  govDeadline(iso) {
    if (!iso) return null;
    const [y, m, d] = iso.split("-").map(Number);
    const dt = new Date(y, m - 1, d);
    for (let n = 0; n < 10;) { dt.setDate(dt.getDate() + 1); if (dt.getDay() !== 0) n++; }
    // After the Legislature's year ends, the governor has 30 days instead; unsigned bills are
    // pocket-vetoed. Estimated from December 31.
    if (dt.getFullYear() > y) return `${y + 1}-01-30`;
    return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
  },

  // Bills that passed both houses: the governor's office can request them through the end of the
  // session's second year, and they die if it doesn't.
  passedBothBy: (session) => `${session + 1}-12-31`,
  // The line under "Passed both houses", in the stage list and (with the bill) in its row.
  // Constitutional amendments (concurrent resolutions) pass two separately elected Legislatures, then the voters.
  amendments: true,
  // The next Legislature, where a first passage has to pass again (billfacts.js's lapsedOf(): once its time is up, a first
  // passage whose linked version there didn't pass reads "Died: not passed again in ...").
  amendmentNext: (s) => ({ sessions: [s + 2], ends: `${s + 3}-12-31`, label: `${s + 2}–${String(s + 3).slice(2)}` }),
  passedBothNote: (live) => `${live ? "Not yet requested" : "Never requested"} by the governor`,
  // The deadline under them while the session runs: the governor's office must request each and decide by December 31 of
  // the second year, or it dies (Art. IV, sec. 7; the Legislature's practice); once delivered, 10 days (not counting Sundays).
  waitingLine: (live) => live ? `The governor must request and decide on these by ${fmtDate(STATE.passedBothBy(DATA.session))}` : "",
  passedBothGroup: ["By December 31", () => "The governor's office has to request these and decide on them by the end of the year, or they die."],

  // The governor's deadline in a bill's key dates (from govDeadline()).
  dueLabel: (due) => due.endsWith("-01-30") ? "Governor's decision due (estimated: 30 days after the Legislature's year ends)"
    : "Governor's decision due (estimated: 10 days after delivery, not counting Sundays)",
  // Wording on the Weigh in and Statistics tabs.
  waitingHead: "Passed both houses, not yet requested by the governor",
  govYearsNote: "2020: short COVID session. 2021: Cuomo resigned in August, before year-end vetoes.",
  partySource: "Party from Open States",
  openUntil: () => "Dec. 31",
  // Between sessions: the row's line for a bill whose latest step (an amendment, a referral, a new filing) came after
  // the last floor votes of the second year. Bills that haven't passed both houses die December 31.
  interimDies: "Not meeting: dies December 31 unless lawmakers return.",

  // The second year's first day: a bill that passed one house and wasn't voted on in the other "dies" there and goes
  // back to its own house, which has to pass it again: the first year's vote no longer counts. The other house's own
  // version, set aside when this one took its place, goes back on that house's floor calendar. `short` is for the
  // bill's row and watchlist news.
  actionWords(t, d, acts, short) {
    if (d.slice(5, 7) !== "01" || +d.slice(0, 4) !== DATA.session + 1) return null;
    const H = { S: "Senate", A: "Assembly", SENATE: "Senate", ASSEMBLY: "Assembly" }, y = DATA.session;
    const other = (h) => (h === "Senate" ? "Assembly" : "Senate");
    const sameDay = (re) => acts.some(([x, u]) => x === d && re.test(u));
    let m = /^DIED IN (SENATE|ASSEMBLY)$/.exec(t);
    if (m && sameDay(/^RETURNED TO /)) {
      const here = H[m[1]], home = other(here);
      return short ? `Back to the ${home} for the new year; has to pass it again`
        : `The ${here} didn't vote on it in ${y}; under the rules, the ${home}'s ${y} vote was wiped and it had to pass the ${home} again.`;
    }
    m = /^RETURNED TO (SENATE|ASSEMBLY)$/.exec(t);
    if (m && sameDay(/^DIED IN /)) return `Sent back to the ${H[m[1]]} for the new year`;
    m = /^ORDERED TO THIRD READING CAL\.(\d+)$/.exec(t);
    const sub = m && acts.find(([x, u]) => x < d && /^SUBSTITUTED BY [SA]\d/.test(u));
    if (sub) {
      const theirs = H[sub[1].match(/^SUBSTITUTED BY ([SA])/)[1]], here = other(theirs);
      return short ? `Back on the ${here} floor calendar` : `Back on the ${here} floor calendar (calendar ${m[1]}) after the ${theirs}'s version was sent back`;
    }
    return null;
  },
  // The history's line for that January return (dates.died), from what each version that had passed its own house shows
  // that day: most Assembly bills go back to the Assembly's floor calendar ("RETURNED TO ASSEMBLY", "ORDERED TO THIRD
  // READING CAL.31": A836 of 2025), but some to a committee ("REFERRED TO WAYS AND MEANS": A5577B of 2025); Senate bills
  // go back to a committee ("RETURNED TO SENATE", "REFERRED TO HEALTH": S11 of 2025). short: for the bill's row
  // ("back to the Senate Health Committee"). (test/wording_check.js checks every line against the record.)
  resetLine(b, short) {
    const reset = b.dates.died;
    if (!reset) return "";
    const H = { S: "Senate", A: "Assembly" }, where = [];
    const cap = (c) => c.toLowerCase().replace(/\b[a-z]/g, (x) => x.toUpperCase()).replace(/ (And|Of|The|For|On)\b/g, (m, w) => ` ${w.toLowerCase()}`);
    for (const v of b.vers) {
      const h = H[v.p[0]];
      if (!h || !v.actions.some(([d, t]) => d < reset && (t === `PASSED ${h.toUpperCase()}` || t === `REPASSED ${h.toUpperCase()}`))) continue;
      const day = v.actions.filter(([d]) => d === reset).map(([, t]) => t);
      const ref = day.map((t) => /^REFERRED TO (.+)$/.exec(t)).find(Boolean);
      if (day.some((t) => /^ORDERED TO THIRD READING/.test(t))) where.push(`the ${h}'s floor calendar`);
      else if (ref) where.push(`the ${h} ${cap(ref[1])} Committee`);
      else if (day.some((t) => t === `RETURNED TO ${h.toUpperCase()}`)) where.push(`the ${h}`);
    }
    if (!where.length) return short ? "its earlier vote was reset" : "";
    return short ? `back to ${where.join(" and ")}` : `Back to ${where.join(" and ")} for the new year; it has to pass again`;
  },
  // The panel's one-line summary for a bill whose first-year passage was reset that way (dates.died).
  resetNote(b) {
    const D = b.dates, reset = D.died, H = { S: "Senate", A: "Assembly" };
    // (A joined pair each house passed only its own copy of, b.stalledPair: the line under the road tells each copy's
    // passage and its reset, stalledNote(); one line, not two. 2026-12-06.)
    if (!reset || b.stalledPair) return "";
    const passes = { S: D.passSAll || [], A: D.passAAll || [] };
    const before = ["S", "A"].filter((h) => passes[h].some((d) => d < reset));
    if (!before.length) return "";
    const since = ["S", "A"].map((h) => [h, passes[h].filter((d) => d > reset)]).filter(([, ds]) => ds.length).sort((x, y) => (x[1][0] < y[1][0] ? -1 : 1));
    // (Every house whose vote lapsed has passed it again: the old vote no longer matters, and the line under the road says
    // what does. The History lists it. 2026-12-11, the owner.)
    if (before.every((h) => since.some((x) => x[0] === h))) return "";
    const y = +reset.slice(0, 4);
    // (2026-12-06, the wording review: "that vote was reset in January" said what the rules do in their own words.)
    const was = `The ${before.map((h) => H[h]).join(" and the ")} passed it in ${y - 1}`;
    const lapsed = `${was}, but under the rules ${before.length > 1 ? "those votes" : "that vote"} stopped counting in January ${y}.`;
    if (!since.length) return `${lapsed} It hasn't passed either house since.`;
    return `${lapsed} Since then it has passed ${since.map(([h, ds]) => `the ${H[h]}${before.includes(h) ? " again" : ""} on ${fmtDate(ds[0])}`).join(" and ")}.`;
  },
  // What happens to a bill that passed both houses: the line under "Next:", and the asks (support, oppose).
  passedBothNext: () => ({
    what: "the governor asks for it (any day through December), then has 10 days to sign or veto it.",
    term: "asks for it",
    tip: "A bill that passes both houses waits until the governor's office asks for it, usually in batches. Then the governor has 10 days, not counting Sundays.",
    gov: ["request the bill and sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),

  // Stage names (the stage numbers are build_data.py's), and their tips.
  stageText: {
    live: {
      pipe: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      long: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses, not yet requested by the governor", "On the governor's desk", "Became law", "Vetoed"],
      chart: ["In committee", "Awaiting floor vote", "Passed one house", "Passed both, not requested", "Governor's desk", "Became law", "Vetoed"],
    },
    final: {
      pipe: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses, never requested by the governor", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died awaiting vote", "Passed one house", "Passed both, not requested", "Sent, no action", "Became law", "Vetoed"],
    },
  },
  stageTips: [
    "Waiting in a committee. Most bills never get out of committee.",
    "A committee approved it, and it's on the calendar waiting for a vote of the full Senate or Assembly. Leaders decide which bills get a vote.",
    "Passed the Senate or the Assembly, but not both. Both houses have to pass the same text.",
    "Passed both houses and waiting for the governor's office to request it. Her 10-day clock starts only when it's delivered.",
    "Delivered to the governor. She has 10 days, not counting Sundays, to sign or veto it.",
    "Signed by the governor.",
    "Vetoed by the governor. The Legislature can override a veto with two-thirds of each house, but rarely does.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee approved it, but it never got a vote of the full house.",
    "Passed the Senate or the Assembly, but not both.",
    "Passed both houses, but the governor's office never requested it, so it never reached her.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "Floor votes for this session are over. A bill that hasn't passed both houses can move only if lawmakers return for a special session; otherwise it dies December 31 and has to be reintroduced.",

  // How a bill becomes law: committees in the two houses that cover the same subject (Senate name ->
  // [Assembly name, label]), notes on some, and which bills need a second committee.
  commPairs: {
    "Finance": ["Ways And Means", "Budget and taxes"],
    "Alcoholism And Substance Use Disorders": ["Alcoholism And Drug Abuse", "Addiction"],
    "Cities 1": ["Cities", "Cities"], "Cities 2": ["Cities", "Cities"],
    "Civil Service And Pensions": ["Governmental Employees", "Public employees and pensions"],
    "Commerce, Economic Development And Small Business": ["Economic Development", "Economic development"],
    "Consumer Protection": ["Consumer Affairs And Protection", "Consumer protection"],
    "Crime Victims, Crime And Correction": ["Correction", "Prisons and crime victims"],
    "Cultural Affairs, Tourism, Parks And Recreation": ["Tourism, Parks, Arts And Sports Development", "Parks, tourism and the arts"],
    "Disabilities": ["People With Disabilities", "Disabilities"],
    "Elections": ["Election Law", "Elections"],
    "Energy And Telecommunications": ["Energy", "Energy"],
    "Ethics And Internal Governance": ["Ethics And Guidance", "Legislative ethics"],
    "Housing, Construction And Community Development": ["Housing", "Housing"],
    "Internet And Technology": ["Science And Technology", "Technology"],
    "Investigations And Government Operations": ["Governmental Operations", "State government"],
    "Libraries": ["Libraries And Education Technology", "Libraries"],
    "Local Government": ["Local Governments", "Local government"],
    "Racing, Gaming And Wagering": ["Racing And Wagering", "Racing and gambling"],
    "Veterans, Homeland Security And Military Affairs": ["Veterans' Affairs", "Veterans"],
  },
  commNotes: {
    codes: "Criminal law and the courts. Any bill that creates a crime or changes a penalty goes here, often after its subject committee.",
    rules: "Chaired by the Senate Majority Leader and the Assembly Speaker. In the last weeks of the session, most bills get to a floor vote through Rules rather than their usual committees, so Rules decides which of them get a vote.",
    "budget and taxes": "Any bill that costs the state money goes here after its subject committee.",
    cities: "The Senate has two: Cities 1 for New York City and Cities 2 for other cities.",
    "budget and revenue": "The Senate's tax committee. In the Assembly, tax bills go to Ways and Means.",
  },
  // The committees bills that cost money go to after their subject committee.
  moneyCommittees: { S: "Finance", A: "Ways And Means" },
  // The budget's calendar, for bills in those committees (tracker.html's budgetStep(), 2026-11-30, the owner;
  // notes/budget-and-bills.md). Each step's day comes from the budget bills (DATA.moneyFacts.budget, states/ny/money.py);
  // these are what the data can't show:
  //   prepFrom: from October 1 the governor's office is writing next year's budget (the Division of the Budget's fall
  //     work: agencies' requests are due in September).
  //   execDue(y): the day the governor's budget is due: the second Tuesday after the Legislature convenes (the first
  //     Wednesday after the first Monday of January), or February 1 in the year after a governor's election (Art. VII
  //     §1; the Division of the Budget's Citizen's Guide). The bills come out about then (2024-01-17, 2025-01-22,
  //     2026-01-21; 2023-02-01).
  //   testimony: where written testimony for the joint budget hearings goes (the 2026 hearings' announcement:
  //     nysenate.gov/newsroom/press-releases/2026/liz-krueger/legislature-announces-2026-joint-legislative-budget).
  //     Hearings run from late January through February.
  //   due: the fiscal year starts April 1, so the budget is due then (it has been late every year since 2023).
  budgetSeason: {
    prepFrom: "10-01",
    execDue(y) {
      if (y % 4 === 3) return `${y}-02-01`;
      const d = new Date(y, 0, 1);
      while (d.getDay() !== 1) d.setDate(d.getDate() + 1);   // the first Monday
      d.setDate(d.getDate() + 2);                            // the Wednesday after: the Legislature convenes
      d.setDate(d.getDate() + ((2 - d.getDay() + 7) % 7 || 7) + 7);  // the second Tuesday after
      return `${y}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    },
    testimony: { S: "financechair@nysenate.gov", A: "wamchair@nyassembly.gov" },
    due: "04-01",
  },
  // How's "Omnibus bills" (tracker.html's omnibusTab(), 2026-11-30).
  omnibusHow: `<p>Much of what New York enacts each year rides in the state budget: about ten bills the governor proposes in January, some of them (the “Article VII” bills) changing laws, not just spending. Policy that might not pass on its own, from bail law to tax credits, is often added there.</p>
    <p><b>Who decides what goes in:</b> the governor, the Senate Majority Leader and the Assembly Speaker, who negotiate until the budget passes: it's due April 1 and is often weeks late. The Legislature can't add to the governor's spending bills except as separate items, which the governor can veto one by one.</p>`,
  secondCommittee: "Bills that cost money go to Senate Finance or Assembly Ways and Means. Bills that create crimes or change penalties go to Codes. Near the end of the session, many bills go through Rules, which the leaders run.",
  // The two-year calendar: the Legislature's and the governor's bars ([class, from, to, text]), the
  // events marked on it ([date, "up"/"down", row, when, text]; rows are LEG = 112, GOV = 150) and a note.
  // end1 and end2 are the last floor votes of each year; MD formats a date as "June 10".
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150;
    return {
      leg: [["", `${Y}-01-07`, end1, "In session"], ["", `${Y + 1}-01-07`, end2, "In session"]],
      gov: [["light", `${Y}-01-01`, end1, "Signs or vetoes some bills"], ["", end1, `${Y}-12-31`, "Signs or vetoes most bills"],
        ["light", `${Y + 1}-01-01`, end2, "Signs or vetoes some bills"], ["", end2, `${Y + 1}-12-31`, "Signs or vetoes most bills"]],
      events: [
        [`${Y}-01-07`, "up", LEG, `January ${Y}`, "Session opens. Committees meet and floor votes happen only in session."],
        [end1, "up", LEG, MD(end1), "Session ends. Bills that didn't pass carry over to next year."],
        [`${Y + 1}-01-07`, "up", LEG, `January ${Y + 1}`, "Bills that passed only one house go back to committee."],
        [end2, "up", LEG, MD(end2), "Session ends: the last floor votes."],
        [`${Y}-11-20`, "down", GOV, "November–December", "Most vetoes come now, though the governor acts on bills all year."],
        [`${Y + 1}-12-31`, "down", LEG, `December 31, ${Y + 1}`, "Bills not passed by both houses die."],
      ],
      note: "The governor has 10 days (not counting Sundays) to act on a bill.",
    };
  },
};
