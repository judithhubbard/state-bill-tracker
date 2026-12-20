// Mississippi: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "ms",
  name: "Mississippi",
  abbr: "MS",
  // Steps that aren't news on a watchlist card.
  routine: /^(Sent to the (?:House|Senate)$|Also referred to|(?:House|Senate): (?:Amended|Immediate Release|Unanimous Consent Granted|Committee Substitute Adopted|Point of Order|Amendment Failed|Title Suff Do Be Adopted|Tabled Failed)|(?:House|Senate): motion to reconsider tabled|Signed by the (?:Speaker|Lieutenant Governor)|Conference committee report filed|(?:House|Senate) conference committee members)/i,
  publicSite: "https://statebilltracker.org/ms/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Not counting Sundays; 15 days if the Legislature adjourns first." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // A session a year; bills die when it adjourns, and most die earlier, at a deadline.
  years: 1,
  sessionLabel: (s) => String(s),
  // Laws are chapters of each year's session laws ("Chapter 364" of 2026).
  lawWord: "Chapter",
  // A concurrent resolution proposing an amendment to the Mississippi Constitution passes each house once, by two-thirds,
  // and goes to the voters, never to the governor (Constitution, sec. 273).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "two-thirds of each house",
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || "";
    const y = +d.slice(0, 4);
    return isoToday() > `${y + 1}-11-10` ? "It went to the voters at the election the resolution named; the result isn't shown here." : "Next: the voters, at the election the resolution names (usually the next November general election).";
  },
  govReach: `<a href="mailto:governor@govreeves.ms.gov" data-contact="email|governor">Email the governor</a> · Jackson <a class="phone" href="tel:+16013593150" data-contact="call|governor">(601) 359-3150</a>`,

  // The bill's status page in the Legislature's bill status system (each version's `link`, from convert.py):
  // /sessions/2026/measures/HB/1.
  billUrl(p, session = DATA.session) {
    const m = /^([HS][BC])(\d+)$/.exec(p);
    return m ? `https://billstatus.lbo.ms.gov/sessions/${session}/measures/${m[1]}/${+m[2]}` : "https://billstatus.lbo.ms.gov/";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: history, text, amendments and roll calls`)).join("<br>");
  },

  // The session opens the Tuesday after the first Monday of January and lasts 90 days, or 125 in the first year of a
  // four-year term (2024, 2028); it often ends a little early or runs a few days over. `dated` holds each year's last
  // floor day (add each year's).
  dated: { 2024: "2024-05-14", 2025: "2025-04-03", 2026: "2026-04-15" },
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + 1);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionDays: (year) => (year % 4 === 0 ? 125 : 90),
  sessionEnds: (year) => STATE.dated[year] || STATE.plusDays(STATE.opens(year), STATE.sessionDays(year) - 1),
  // The governor has 5 days (not counting Sundays) after a bill is presented while the Legislature is in session; a bill it
  // can't be returned to because the Legislature adjourned becomes law unless vetoed within 15 days (not counting Sundays)
  // after it was presented (Constitution, sec. 72). A bill the governor doesn't act on becomes law.
  // (A joint resolution redrawing a house's districts, sec. 254: in effect once both houses adopt it.)
  noGovernor: (b) => /^[HS]JR/.test(b.nums[0]),
  // (The House's map is JR 1 on, the Senate's JR 201 on: the same session's other one.)
  sister(b) {
    const m = /^([HS])JR(X[A-I])(\d+)$/.exec(b.nums[0]);
    return m ? { num: m[1] === "H" ? `SJR${m[2]}${+m[3] + 200}` : `HJR${m[2]}${+m[3] - 200}`, label: `The ${m[1] === "H" ? "Senate" : "House"}'s map:` } : null;
  },
  // (The joint committee's hearings before the third special session of 2026. Its site bars programs: a link only.)
  extraLinks: (b) => (DATA.session === 2026 && /^[HS]JRXC/.test(b.nums[0])
    ? [["https://maris.mississippi.edu/MISC/Redistricting/Redistricting%20Hearing%20Schedule%202026.pdf", "Public hearings, Aug–Oct 2026"]] : []),
  lawLine: (b) => (STATE.noGovernor(b) ? "Adopted by both houses" : ""),
  lawText: (b) => (/^[HS]JR/.test(b.nums?.[0] || "") ? "Adopted by both houses" : ""),
  govDeadline(iso, session, special) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    for (let n = 5; n > 0;) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    const five = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const end = STATE.sessionEnds(a);
    if (special || five <= end) return five;  // (special: a special session's bill)
    for (let n = 10; n > 0;) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (5 days during the session, 15 at its end; not counting Sundays)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days, or
  // 15 if the Legislature's adjournment prevents the return, not counting Sundays (Const. sec. 72).
  waitingLine: (live) => live ? "Once sent, the governor has 5 days, or 15 if the session ends first, not counting Sundays" : "",
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are enrolled, signed by the Speaker and the Lieutenant Governor, and sent to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 5 days to sign or veto it.",
    term: "5 days",
    tip: "Not counting Sundays; 15 days if the session adjourns first. First the Speaker and the Lieutenant Governor sign it. The governor can veto parts of a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town, village or county",
  addressLookup: true,
  findReps: "https://openstates.org/find_your_legislator/",
  oneNumber: true,
  diesAfterFloor: () => "The session has adjourned, so it died. It would have to be introduced again in a later session.",
  outOfTimeLine: "Died when the session ended",

  // Mississippi's committees seldom vote a bill down: a bill they don't report by the deadline dies there ("Died In
  // Committee"), as most do.
  heldLabel: "Died in committee",
  heldTip: "The committee didn't report it by the deadline, which ends the bill for this session.",
  heldNote: "the committee didn't report it by the deadline, which ends the bill for this session.",
  // Deadlines end bills before the session does: a committee's, the floor's, and the conference committees'. What the page
  // says about a bill that died at one, instead of what comes next.
  endedNote(b) {
    const acts = b.vers.flatMap((v) => v.actions), texts = acts.map(([, t]) => t);
    const i = texts.findLastIndex((t) => /^Died (?:in|on the) (?:House|Senate) (?:committee|calendar) \(deadline\)$|^Died in conference$/.test(t));
    if (i < 0 || texts.slice(i + 1).some((t) => /^PASSED |^REPORTED|^REFERRED TO /.test(t))) return null;
    const t = texts[i], h = (t.match(/House|Senate/) || [""])[0];
    const where = /conference/.test(t) ? "in conference" : /calendar/.test(t) ? `on the ${h} calendar` : `in ${h} committee`;
    return {
      status: b.stage === 2 && b.passedIn && h && b.passedIn !== h ? `Passed the ${b.passedIn}; died ${where}` : `Died ${where}`,
      when: /conference/.test(t) ? `Died in conference ${fmtDate(acts[i][0])}: the houses didn't agree on a version by the deadline.`
        : `Died ${where} at the deadline, ${fmtDate(acts[i][0])}.`,
      tail: "Mississippi's deadlines end bills that miss them, unless the Legislature suspends the deadlines for a bill by a two-thirds vote, which is rare. It would have to be introduced again in a later session.",
    };
  },

  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end && t.startsWith(String(y)))
      return `The ${y} regular session ended ${fmtDate(end).replace(/, \d{4}$/, "")}. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.govDeadline(adj);
    return {
      leg: [["", open, adj, `${STATE.sessionDays(Y)}-day session`]],
      gov: [["light", open, adj, "5 days a bill"], ["", adj, due, "15 days, at the latest"]],
      events: [
        [open, "up", LEG, MD(open), `The session opens (${STATE.sessionDays(Y)} days${Y % 4 === 0 ? ", the first year of a four-year term" : ""}). Most bills are filed in its first weeks.`],
        // (The deadlines come 35 days later in a 125-day year: day 29 in 2025, day 64 in 2024, the Legislature's timetables.)
        [STATE.plusDays(open, STATE.sessionDays(Y) === 125 ? 63 : 28), "down", LEG, STATE.sessionDays(Y) === 125 ? "Early March" : "Early February", "The first deadlines: committees have to report general bills from their own house, and about nine days later each house has to pass them. Bills that miss a deadline die (spending, tax, local and private bills have later ones)."],
        [adj, "down", LEG, MD(adj), "The session adjourns sine die. Bills that didn't pass both houses die."],
        [`${Y}-07-01`, "down", LEG, "July 1", "Most new laws take effect, and the state's budget year starts."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act during the session, and 15 for bills that arrive at its end.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's member pages",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Bills go to a standing committee on their subject.", "The Speaker refers House bills, and the Lieutenant Governor Senate bills. Many go to two committees: a policy committee, then Appropriations or Ways and Means (Finance in the Senate)."],
    ["Deadlines decide most bills.", "A committee that doesn't report a bill by the deadline kills it (\"Died In Committee\"), and a bill the full house doesn't take up by its deadline dies on the calendar. Committee chairs and the presiding officers decide which bills move."],
    ["Reported bills go on the calendar.", "A bill reported \"do pass\" goes on its house's calendar for a vote. A member can hold a bill that passed with a motion to reconsider, which keeps it in that house until the motion is decided."],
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
    "In a standing committee, which has until its deadline to report it (\"title sufficient, do pass\"); a bill it doesn't report dies there.",
    "A committee reported it, and it's on the House or Senate calendar for a vote before the floor deadline.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. It's enrolled, signed by the Speaker and the Lieutenant Governor, and sent to the governor.",
    "Sent to the governor, who has 5 days (not counting Sundays) to sign or veto it, or 15 days if the session adjourns first; if the governor does neither, it becomes law.",
    "Became law: signed, or became law without the governor's signature or over a veto. Laws are chapters of the year's session laws.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of each house.",
  ],
  pastStageTips: [
    "Its committee didn't report it by the deadline.",
    "A committee reported it, but the full house didn't pass it by the deadline.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  // Senate committee -> [its House counterpart, the subject], where the names differ.
  commPairs: {
    "Business and Financial Institutions": ["Banking and Financial Services", "Banking and finance"],
    "Finance": ["Ways and Means", "Taxes and bonds"],
    "Elections": ["Apportionment and Elections", "Elections"],
    "Highways and Transportation": ["Transportation", "Transportation"],
    "Public Health and Welfare": ["Public Health and Human Services", "Health and welfare"],
    "Environment Protection, Conservation and Water Resources": ["Conservation and Water Resources", "Environment and water"],
    "Ports and Marine Resources": ["Marine Resources", "Marine resources and ports"],
    "Veterans and Military Affairs": ["Military Affairs", "Veterans and the military"],
    "Economic and Workforce Development": ["Workforce Development", "Workforce"],
    "Interstate and Federal Cooperation": ["Interstate Cooperation", "Interstate cooperation"],
  },
  commNotes: {
    "Judiciary, Division A": "Both houses split judiciary bills between two committees: the Senate's Divisions A and B, the House's Judiciary A and B.",
    "Appropriations": "The House divides spending bills among Appropriations A through E; the Senate has one Appropriations Committee.",
  },
  moneyCommittees: { S: "Appropriations", H: "Appropriations A" },
  secondCommittee: "Bills that spend money often go on to Appropriations after their policy committee, and bills about taxes or bonds to Ways and Means (Finance in the Senate).",
};
