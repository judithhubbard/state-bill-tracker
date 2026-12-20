// Michigan: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "mi",
  name: "Michigan",
  abbr: "MI",
  // Steps that aren't news on a watchlist card.
  routine: /^(read a first time|(?:bill|joint resolution) electronically reproduced|printed joint resolution filed|introduced by|INTRODUCED BY|read a second time|read a third time|transmitted|received on|RULES SUSPENDED|rule suspended|PASSED BY (HOUSE|SENATE)|inserted full title|INSERTED FULL TITLE|full title agreed|FULL TITLE AGREED|title amended|GIVEN IMMEDIATE EFFECT|COMMITTEE RECOMMENDED IMMEDIATE EFFECT|laid over one day|filed with Secretary|FILED WITH SECRETARY|assigned PA|ASSIGNED PA|returned to (House|Senate)|RETURNED TO (HOUSE|SENATE)|roll call Roll Call)/i,
  publicSite: "https://statebilltracker.org/mi/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 14 days: becomes law", tip: "Counted from the hour it arrives, weekends included." }, { dies: "Not signed when the year's session ends: dies (pocket veto)", term: "pocket veto", tip: "If the Legislature ends that year's session (adjourns sine die) before the 14 days are up, an unsigned bill dies, with no veto to override." }],
  // A pocket veto's bill panel says why there's no veto message (tracker.html's pocketNote(); only where the
  // bill's history says "pocket veto"; "Pocket veto" is explained by the unsigned line's tip above).
  pocketVeto: "Pocket veto: the Legislature had ended that year's session and the governor didn't sign it, so no message was issued.",
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (the 103rd Legislature).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // A law's number: "Public Act 2 of 2025".
  lawWord: "Public Act",
  // Joint resolutions proposing constitutional amendments pass each house once, by two-thirds of the members elected and
  // serving, then go to the voters at the next general election (or a special election the Legislature calls); never to
  // the governor (Michigan Constitution, Art. XII, Sec. 1).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses by two-thirds",
  ballotEvenYears: true,
  govReach: `<a href="https://somgovweb.state.mi.us/ContactGovernor" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Lansing <a class="phone" href="tel:+15173357858" data-contact="call|governor">(517) 335-7858</a>`,

  // The Legislature's bill page is addressed by the year the bill was introduced ("2026-SB-0968"): a version's "link".
  billUrl(p) {
    const v = (BILLS || []).flatMap((b) => b.vers).find((x) => x.p === p);
    return v?.link || "https://www.legislature.mi.gov/Bills";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(v.p)}: status, text, analyses and votes`)).join("<br>");
  },

  // "What changed since it was introduced" (states/mi/version_diffs.py): a version is "H" or "S" (as that house passed
  // it), "C" (as both did) or "X" (the same, from a conference committee). Its PDF, which marks the changes to the law.
  versionUrl(n, v) {
    const year = /ObjectName=(\d{4})-/.exec(STATE.billUrl(n))?.[1];
    if (!year) return "";
    const s = DATA.session, house = n[0] === "S" ? "Senate" : "House", both = v === "C" || v === "X";
    return `https://www.legislature.mi.gov/documents/${s}-${s + 1}/${both ? "billconcurred" : "billengrossed"}/${house}/pdf/`
      + `${year}-${n[0]}${both ? "CB" : `EB${v}`}-${n.slice(2).padStart(4, "0")}.pdf`;
  },
  vdNames(n, v, d) {
    const house = v === "H" ? "House" : "Senate";
    const step = v === "X" ? "Conference committee’s version" : v === "C" ? "As both houses passed it" : `As the ${house} passed it`;
    const where = v === "X" ? "in the conference committee" : v === "C" ? "before both houses agreed" : `in the ${house}`;
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten ${where}, ${fmtDate(d)}`,
      full: v === "X" ? `${n} as the conference committee wrote it` : `${n} ${step[0].toLowerCase()}${step.slice(1)}`, step };
  },

  // A Legislature convenes the second Wednesday of January of an odd year and sits until the end of the next year.
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 7);
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => `${session + 1}-12-31`,
  // A full-time Legislature: it can vote until the session ends.
  floorVotesEnd: false,
  // The governor has 14 days "measured in hours and minutes from the time of presentation" (Sundays count; the 1908
  // constitution's "Not counting Sundays" was dropped); a bill not returned becomes law, unless the Legislature has finally
  // adjourned that year's session within the 14 days (Michigan Constitution, Art. IV, sec. 33; each year is a session, sec. 13).
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    t.setDate(t.getDate() + 14);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (14 days after it reached the governor)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has
  // 14 days from presentation (Const. Art. IV, sec. 33).
  waitingLine: (live) => live ? "Once sent, the governor has 14 days to sign or veto" : "",
  passedBothGroup: ["By the end of the session", () => "Bills that pass both houses are enrolled, then presented to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 14 days to sign or veto it.",
    term: "14 days",
    tip: "The governor can veto items in a spending bill. A bill the governor doesn't act on becomes law, unless the Legislature ends that year's session within the 14 days; then it dies.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or send testimony" row (tracker.html's testifyRow()): the House's written testimony form
  // (house.mi.gov/SubmitTestimony: committee, then meeting, then agenda item, chosen on the form; no link to one). The
  // Senate takes testimony by email. Facts from the form (2026-12-03): a position card (Support, Oppose, Neutral) and/or
  // written testimony with an optional PDF; name and email; public online with each bill; until 11:59 p.m. meeting day.
  testify: {
    houses: ["H"],
    head: (day) => `Or send testimony for the ${day} hearing`,
    desc: "Pick the committee, the meeting and this bill on the House's form.",
    button: "Send testimony",
    url: () => "https://house.mi.gov/SubmitTestimony",
    closes: (w) => `${w.slice(0, 10)}T23:59:00`,
    tip: "You don't have to speak. The form takes a few minutes and needs no account: say you support or oppose it, and add a short note or a PDF if you like. It's posted online with the bill, with your name. Open until 11:59 p.m. the day of the meeting.",
  },
  townWord: "City or township",
  addressLookup: true,
  findReps: "https://www.michigan.gov/sos/elections/voters/district-lookup",
  oneNumber: true,
  diesAfterFloor: () => "It died when the Legislature's two-year session ended.",
  outOfTimeLine: "Died when the session ended",

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y)) return "";
    if (t.startsWith(String(y + 1)) && t.slice(5) >= "11-15")
      return `The ${span(y)} session ends by December 31, ${y + 1}; bills that haven't passed both houses by then die. The next Legislature convenes in January.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} Legislature convenes ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.opens(Y), close = STATE.sessionEnds(Y);
    // Election day: the Tuesday after the first Monday in November (MCL 168.641).
    const nov = new Date(Y + 1, 10, 1), elect = `${Y + 1}-11-${String(2 + ((8 - nov.getDay()) % 7)).padStart(2, "0")}`;
    return {
      leg: [["", open, `${Y}-06-30`, "Session"], ["light", `${Y}-07-01`, `${Y}-12-31`, "Session continues"],
        ["", `${Y + 1}-01-01`, `${Y + 1}-06-30`, "Session"], ["light", `${Y + 1}-07-01`, close, "Election year: fewer sessions"]],
      gov: [["light", open, close, "14 days to act on each bill"]],
      events: [
        [open, "up", LEG, MD(open), "The Legislature convenes."],
        [`${Y}-07-01`, "down", LEG, "July 1", "The budget is due by law, ahead of the fiscal year that starts October 1."],
        [elect, "up", LEG, "November", "Election; the lame-duck session follows."],
        [close, "down", LEG, MD(close), "The session ends. Bills that didn't pass both houses die."],
      ],
      note: "The governor has 14 days to act on a bill.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the caucus websites the Legislature lists for each member",
  openUntil: (s) => `the session ends (by December 31, ${s + 1})`,

  commIntro: [
    ["Every bill starts in a committee on its subject.", "The Speaker or the Senate Majority Leader sends it to a standing committee; the chair decides whether it gets a hearing and a vote."],
    ["Then the floor.", "A House bill a committee reports goes to second and third reading; in the Senate, to the Committee of the Whole and then third reading."],
    ["Bills that spend money go to Appropriations.", "Each house's Appropriations Committee writes the budget bills and decides many bills with a cost."],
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
    "A committee reported it, and it waits for the full House (second and third reading) or Senate (the Committee of the Whole, then third reading).",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The presiding officers sign it, then it goes to the governor.",
    "Presented to the governor, who has 14 days to sign or veto it.",
    "Signed into law (a public act), or became law without the governor's signature.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of the members elected and serving in each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in the next Legislature.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Appropriations", H: "Appropriations" },
  secondCommittee: "Bills that spend money often go on to the Appropriations Committee.",
  // The money step's funding asks for a bill whose title says it provides funding (tracker.html's fundStep(), 2026-12-03;
  // states/mi/money.py, states/mi/NOTES.md "The money step"). The governor transmits the budget within 30 days after the
  // Legislature convenes, or 60 in a year a newly elected governor takes office (MCL 18.1363(1); presented February 8,
  // 2023, February 7, 2024, February 5, 2025, February 11, 2026). Each house writes its own budget bills at the same time;
  // conference committees settle them on totals the governor and the leaders agree, due to the governor by July 1 (MCL
  // 18.1365; the fiscal year starts October 1). The houses' and the final days from the budget bills' histories
  // (DATA.moneyFacts.budget). A budget proposed after this Legislature ends is the next one's (`withinSession`).
  fundCal: {
    withinSession: true,
    released: { 2023: "2023-02-08", 2024: "2024-02-07", 2025: "2025-02-05", 2026: "2026-02-11" },
    // (A year a newly elected governor takes office: 60 days. Add 2031 if one is elected in 2030.)
    newGovernor: [2019, 2027],
    govDue: (y) => {
      if (STATE.fundCal.released[y]) return STATE.fundCal.released[y];
      const t = new Date(y, 0, 1); t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 7 + (STATE.fundCal.newGovernor.includes(y) ? 60 : 30));
      return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    },
    govWhen: (y) => (STATE.fundCal.released[y] ? fmtDate(STATE.fundCal.released[y]).replace(/, \d{4}$/, "") : `within ${STATE.fundCal.newGovernor.includes(y) ? 60 : 30} days after the Legislature convenes`),
    houses: {
      note: "Each house's Appropriations Committee writes its own budget bills; conference committees settle them, by law by July 1.",
    },
    final: (y) => {
      const past = Object.entries(DATA.moneyFacts?.budget || {}).filter(([k, f]) => +k < y && f.final).slice(-3).map(([, f]) => fmtDate(f.final));
      return `Conference committees settle the final budget, using totals the governor and the leaders agree on; by law it's due July 1.${past.length ? ` Recent budgets passed ${past.join("; ")}.` : ""}`;
    },
  },
};
