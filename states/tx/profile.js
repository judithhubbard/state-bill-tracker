// Texas: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "tx",
  name: "Texas",
  abbr: "TX",
  // Steps that aren't news on a watchlist card.
  routine: /^(INTRODUCED|Filed$|Read first time|Received from the (House|Senate)|Committee substitute considered|Comte report filed|Committee report (distributed|printed)|Considered in (Calendars|Local)|Reported engrossed|Reported enrolled|Signed in the (House|Senate)|Co-?author authorized|Co-?sponsor authorized|Statement\(s\) of vote|Vote recorded|Record vote|Nonrecord vote|Rules suspended|Three day rule|Amendment|Point of order|Text of|Senate Amendments (distributed|Analysis)|Corrected|Effective|See remarks|Remarks ordered printed|Sent to the Comptroller|Laid out|Not again placed)/i,
  publicSite: "https://statebilltracker.org/tx/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 10 days: becomes law", tip: "Not counting Sundays; 20 days after the session for bills that arrive in its last 10 days." }],
  override: { t: "Two-thirds can override", tip: "A veto after the session ends can't be overridden, so most vetoes are final." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025 (the 89th Legislature's regular session).
  sessionLabel: (s) => String(s),
  govReach: `<a href="https://gov.texas.gov/contact" target="_blank" rel="noopener" data-contact="online|governor">Governor's website</a> · <a class="phone" href="tel:+18008435789" data-contact="call|governor">(800) 843-5789</a>`,

  // Joint resolutions (HJR/SJR) proposing constitutional amendments pass once, by two-thirds of all the members elected
  // to each house, then go to the voters at an election the resolution sets (usually that November, odd years too);
  // never to the governor (Texas Constitution, Art. XVII, Sec. 1).
  amendments: true,
  amendmentOnce: true,
  // Where the voters' decisions are (the Secretary of State's election results), once an amendment's election has passed.
  electionResults: "https://www.sos.state.tx.us/elections/historical/index.shtml",
  amendmentVote: "two-thirds of each house's members",

  billUrl(p, session = DATA.session) {
    const leg = (session - 1847) / 2, sp = /^([HS](?:B|JR))X([A-I])(\d+)$/.exec(p);  // "HBXA1": the first special session's HB 1
    return `https://capitol.texas.gov/BillLookup/History.aspx?LegSess=${leg}${sp ? sp[2].charCodeAt(0) - 64 : "R"}&Bill=${sp ? sp[1] + sp[3] : p}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))} on Texas Legislature Online: text, analyses and history`)).join("<br>");
  },
  // Under "What it does", when it's from a bill analysis: the bill's Text tab on TLO (each version's text, bill analyses,
  // fiscal notes). Pattern from search results, 2026-11-29 (robots.txt bars /BillLookup/ to programs; people follow it).
  summaryLink(b) {
    const v = b.vers[0], label = billTextOf(b)?.[baseNum(b.nums[0])]?.[5] || "";
    return v && /bill analysis/.test(label) ? { url: STATE.billUrl(v.p).replace("/History.aspx", "/Text.aspx"),
      text: "Bill analyses and fiscal notes, on capitol.texas.gov" } : null;
  },
  // "What changed since it was introduced" (states/tx/version_diffs.py): the Legislature's versions, "H" the House
  // committee's report, "S" the Senate committee's, "E" engrossed (as the first house passed it), "F" enrolled.
  versionUrl(n) {
    return STATE.billUrl(n).replace("/History.aspx", "/Text.aspx");
  },
  vdNames(n, v, d) {
    const first = n[0] === "S" ? "Senate" : "House", second = first === "House" ? "Senate" : "House";
    const step = { H: "House committee version", S: "Senate committee version", E: `As the ${first} passed it`,
      F: "Final version" }[v] || v;
    const where = { H: "in the House committee", S: "in the Senate committee", E: `on the ${first} floor`, F: `in the ${second}` }[v] || "";
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten ${where}, ${fmtDate(d)}`,
      full: `Every version of ${SN(n)} on Texas Legislature Online`, step };
  },

  // The regular session meets for 140 days from the second Tuesday of January in odd years.
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((2 - t.getDay() + 7) % 7) + 7);
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  day(session, n) {
    const [y, m, d] = STATE.opens(session).split("-").map(Number), t = new Date(y, m - 1, d + n - 1);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => STATE.day(session, 140),
  floorVotesEnd: false,
  // A House bill has to pass the House on second reading by the 122nd day (May 15, 2025).
  originDeadline: (b) => (/^H(B|JR)\d/.test(b.vers[0].p) ? STATE.day(DATA.session, 122) : null),
  originWord: "the House's deadline",
  // The governor has 10 days, not counting Sundays, during the session; for bills that arrive in its last 10 days,
  // until 20 days after it adjourns (Texas Constitution, Art. IV, sec. 14). A veto after adjournment can't be overridden.
  govDeadline(iso, session, special) {
    // (A special session's bill: that session's last day isn't known here, and most bills arrive in its last 10 days.)
    if (!iso || special) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d);
    for (let n = 0; n < 10;) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n++; }
    const end = STATE.sessionEnds(session);
    if (ymd(t) <= end) return ymd(t);
    const [ey, em, ed] = end.split("-").map(Number);
    return ymd(new Date(ey, em - 1, ed + 20));
  },
  dueLabel: () => "Governor's decision due (10 days, not counting Sundays, or 20 days after the session ends)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => (live ? "Not yet sent to the governor" : "Never sent to the governor"),
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 10 days,
  // not counting Sundays, or 20 days after the adjournment (Const. Art. IV, sec. 14); the regular session's 140 days are
  // fixed (Art. III, sec. 24).
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), end = STATE.sessionEnds(DATA.session), due = STATE.govDeadline(end, DATA.session);
    if (t > end) return t <= due ? `Once sent, the governor has until ${fmtDate(due)} to act` : "";
    return "Once sent, the governor has 10 days (not counting Sundays), or 20 after adjournment";
  },
  passedBothGroup: ["On the way to the governor", () => "These passed both houses and go to the governor once they're signed by the presiding officers."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 10 days to sign or veto it.",
    term: "10 days",
    tip: "Not counting Sundays; 20 days after the session ends for bills that arrive in its last 10 days. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or comment" row (tracker.html's testifyRow()): the House's public
  // comment site (comments.house.texas.gov; each hearing notice links it with the committee's code, which the
  // records here don't carry). The Senate has no online form.
  testify: {
    houses: ["H"],
    head: (day) => `Or comment for the ${day} hearing`,
    desc: "Send a public comment, until the hearing ends.",
    button: "Comment",
    url: () => "https://comments.house.texas.gov/",
    closes: (w) => `${w.slice(0, 10)}T23:59:00`,
    tip: "You don't have to speak. A short written comment takes a few minutes, and comments are posted publicly with your name. To speak, or just to register for or against, you sign in at the Capitol that day. Comments close when the hearing ends.",
  },
  townWord: "County",
  addressLookup: true,
  findReps: "https://wrm.capitol.texas.gov/home",
  oneNumber: true,
  diesAfterFloor: () => `It died when the session ended, ${fmtDate(STATE.sessionEnds(DATA.session))}.`,
  outOfTimeLine: "Died when the session ended",

  // A committee that hears a bill and doesn't vote on it "leaves it pending".
  heldLabel: "Left pending in committee",
  heldTip: "Heard but not voted on. The chair can bring it back up, but most bills left pending never come back.",
  heldNote: "heard but not voted on; the chair can bring a bill back up, but most never come back.",

  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t <= end) return "";
    const due = STATE.govDeadline(end, y), next = y + 2;
    // Prefiling opens the Monday after the general election, the Tuesday after the first Monday in November (House Rule
    // 8, sec. 7; Senate Rule 7.04): November 14, 2022, when November 1 was a Tuesday.
    const filing = (() => { const n = new Date(next - 1, 10, 1); n.setDate(1 + ((1 - n.getDay() + 7) % 7) + 7);
      return `${next - 1}-11-${String(n.getDate()).padStart(2, "0")}`; })();
    if (t <= due) return `The regular session ended ${fmtDate(end)}. The governor has until ${fmtDate(due)} to act on the bills it passed.`;
    return `The ${y} regular session ended ${fmtDate(end)}. The next one opens ${fmtDate(STATE.opens(next))}, and bills for it can be filed from ${fmtDate(filing)}. Now is the time to ask your legislators to file a bill.`;
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed; committees start hearing them after the session opens. Bills you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The calendar: the session's 140 days in the first year; nothing in the second.
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.opens(Y), end = STATE.sessionEnds(Y), due = STATE.govDeadline(end, Y);
    return {
      leg: [["", open, end, "Regular session"], ["light", end, `${Y + 1}-11-09`, "Interim"]],
      gov: [["light", open, end, "10 days a bill"], ["", end, due, "20 days"]],
      events: [
        [open, "up", LEG, MD(open), "Session opens (bills filed since November)."],
        [STATE.day(Y, 60), "down", LEG, MD(STATE.day(Y, 60)), "Last day to file most bills."],
        [STATE.day(Y, 122), "up", LEG, MD(STATE.day(Y, 122)), "Last day for the House to pass its own bills."],
        [end, "down", LEG, MD(end), "Session ends. Bills that didn't pass die."],
        [due, "down", GOV, MD(due), "Last day for the governor to act."],
        [`${Y + 1}-11-09`, "up", LEG, "November", "Bills for the next session can be filed."],
      ],
      note: "The governor has 10 days (not counting Sundays) to act during the session, and 20 days after it ends for bills that arrive in its last 10 days.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislative Reference Library's list of members",
  openUntil: (s) => `the session ends ${fmtDate(STATE.sessionEnds(s))}`,

  // The current Legislature's page between sessions (most of its two years) reads like a finished session's, as North
  // Dakota's, Montana's and Nevada's do.
  between() {
    const t = new Date().toISOString().slice(0, 10), y = +t.slice(0, 4), s = y % 2 ? y : y - 1;
    return t > STATE.sessionEnds(s) && t < STATE.opens(s + 2);
  },
  stageWords: {
    pipe: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
    long: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
    chart: ["In committee", "Awaiting floor vote", "Passed one house", "Passed both", "Governor's desk", "Became law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.between() ? STATE.stageText.final : STATE.stageWords; },
    prefiled: {
      pipe: ["Prefiled", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      long: ["Prefiled", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      chart: ["Prefiled", "Awaiting floor vote", "Passed one house", "Passed both", "Governor's desk", "Became law", "Vetoed"],
    },
    final: {
      pipe: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died awaiting vote", "Passed one house", "Passed both", "Sent, no action", "Became law", "Vetoed"],
    },
  },
  stageTips: [
    "Waiting in a committee. In the House, bills a committee approves go next to the Calendars Committee, which decides which ones reach the floor.",
    "On a calendar for a vote of the full House or Senate.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses and on its way to the governor.",
    "Passed both houses and sent to the governor, who has 10 days to sign or veto it (20 days after the session ends for bills that arrive in its last 10 days).",
    "Became law: signed by the governor, or filed without the governor's signature.",
    "Vetoed by the governor. A veto after the session ends can't be overridden.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee approved it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "The regular session is over. Bills that didn't become law have to be filed again for the next session.",

  // Committees in the two houses that cover the same subject (Senate name -> [House name, label]).
  commPairs: {
    "Finance": ["Appropriations", "Budget and spending"],
    "Criminal Justice": ["Criminal Jurisprudence", "Criminal justice"],
    "Jurisprudence": ["Judiciary & Civil Jurisprudence", "Courts and civil law"],
    "Health and Human Services": ["Public Health", "Health and human services"],
    "Business and Commerce": ["Business & Industry", "Business"],
    "Education K-16": ["Public Education", "Education"],
    "Water, Agriculture, and Rural Affairs": ["Agriculture & Livestock", "Agriculture and water"],
    "Natural Resources": ["Natural Resources", "Natural resources"],
    "Local Government": ["Land & Resource Management", "Local government"],
    "Veteran Affairs": ["Defense & Veterans' Affairs", "Veterans"],
    "Border Security": ["Homeland Security, Public Safety & Veterans' Affairs", "Border and public safety"],
  },
  commNotes: {
    "budget and spending": "Bills that cost the state money often go here; the state budget itself is written here and in the Senate Finance Committee.",
  },
  // The House Calendars Committee decides which bills reach the floor.
  committeeNext: {
    "Calendars": "the Calendars Committee decides whether it gets a House floor vote.",
    "Local & Consent Calendars": "the Local and Consent Calendars Committee decides whether it gets a House floor vote.",
  },
  chairAsks: {
    "Calendars": ["schedule it for a floor vote", "keep it off the floor calendar"],
    "Local & Consent Calendars": ["schedule it for a floor vote", "keep it off the floor calendar"],
  },
  moneyCommittees: { S: "Finance", H: "Appropriations" },
  secondCommittee: "In the House, bills a committee approves go next to the Calendars Committee, which decides which reach the floor; in the Senate, the Lieutenant Governor decides which bills come up.",
  // The money step's funding asks for a bill in House Appropriations or Senate Finance (tracker.html's fundStep(),
  // 2026-12-02; states/tx/money.py): one budget every two years, in odd years; the session's budget bills are the
  // Legislative Budget Board's (HB 1 and SB 1, filed January 22, 2025); each house's money committee writes its version and
  // each house passes one (March-April), then a conference committee settles it in the last week (DATA.moneyFacts.budget,
  // from the General Appropriations Act's history).
  fundCal: {
    prepFrom: "09-01",
    oddYears: true,
    govDue: (y) => { const [a, m, d] = STATE.opens(y).split("-").map(Number), t = new Date(a, m - 1, d + 14); return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`; },
    govWhen: "in the session's first weeks",
    govLabel: "The Legislative Budget Board's budget bills",
    prep: (y) => ({ note: `The ${y} budget bills are filed in the session's first weeks; the Legislative Budget Board writes them.`, rows: [
      { who: "reps", k: "f:reps", ask: ["help get it into the budget", "help keep it out of the budget"], role: "Represent you." },
    ] }),
    houses: {
      note: "House Appropriations and Senate Finance each write their house's budget; each house passes one in March or April.",
      reps: ["include it in your house's budget", "keep it out of your house's budget"],
    },
    final: "A conference committee of the two houses settles the final budget in the session's last week.",
  },
};
