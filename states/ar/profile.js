// Arkansas: the page's settings and rules that are particular to this state. build_data.py puts this file into
// every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "ar",
  name: "Arkansas",
  abbr: "AR",
  // The records give a law its Act number without saying whether the governor signed it or let it become law
  // without a signature (a few say "Approved by the Governor"): laws say "Became law".
  noSignatures: true,
  // Steps that aren't news on a watchlist card.
  routine: /^(Filed$|REPORTED CORRECTLY ENGROSSED|RULES SUSPENDED|Rules suspended|Received from the (?:House|Senate)|RECEIVED FROM THE SENATE|EMERGENCY CLAUSE ADOPTED|Ordered immediately|Placed on second reading for (?:the )?purpose of amendment|Returned (?:from|to|From|To)\s+(?:the )?(?:House|Senate) as (?:passed|adopted|concurred)|Sine Die adjournment$|Roll call (?:was )?requested|Sounding of the Ballot requested)/i,
  publicSite: "https://statebilltracker.org/ar/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Not counting Sundays; 20 days after the General Assembly adjourns." }],
  override: { t: "A majority can override", tip: "A majority of each house's members." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // A session a year: the regular session in odd years, the fiscal session in even years; bills die when it adjourns.
  years: 1,
  sessionLabel: (s) => `${s} ${s % 2 ? "regular" : "fiscal"}`,
  // Statistics count each General Assembly's two sessions together (STAT_CYCLE in profile.py): its name, each session's
  // kind, and a line under the odds chart.
  sessionKind: (s) => (s % 2 ? "regular" : "fiscal"),
  cycleName: (c) => `${((n) => `${n}${[11, 12, 13].includes(n % 100) ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"}`)(95 + (c - 2025) / 2)} General Assembly`,
  cycleNote: "Each General Assembly's regular session and fiscal session are counted together; the fiscal session's bills are nearly all appropriations, the state's budget.",
  // Laws are numbered "Act 123" (of the session: Act 123 of 2025).
  lawWord: "Act",
  // A joint resolution proposing a constitutional amendment passes both houses once, by a majority of each house's
  // members, and goes to the voters at the next general election, never to the governor (Arkansas Constitution, Art. 19,
  // sec. 22). The General Assembly can refer up to three at a time. The records still show the presiding officers
  // enrolling it and the governor "approving" it, a formality.
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members (the General Assembly can refer up to three per election)",
  ballotEvenYears: true,
  govReach: `<a href="https://governor.arkansas.gov/contact/" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Little Rock <a class="phone" href="tel:+15016822345" data-contact="call|governor">(501) 682-2345</a>`,

  // The Legislature's bill page: /Bills/Detail?id=HB1001&ddBienniumSession=2025%2F2025R (joint resolutions "HJR1001").
  billUrl(p, session = DATA.session) {
    const b = session - ((session + 1) % 2), kind = p[1] === "J" ? "JR" : "B";
    return `https://arkleg.state.ar.us/Bills/Detail?id=${p[0]}${kind}${p.slice(2)}&ddBienniumSession=${b}%2F${session}${session % 2 ? "R" : "F"}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text, amendments and votes`)).join("<br>");
  },

  // The regular session opens the second Monday of January in odd years and lasts 60 days unless two-thirds of each
  // house extend it; in practice it recesses in April and adjourns sine die a few weeks later. The fiscal session opens
  // the second Wednesday of April in even years and lasts 30 days (45 with three-fourths' consent) (Art. 5, sec. 5;
  // Amendment 86). `dated` holds each year's sine die adjournment, when bills die (add each year's).
  dated: { 2023: "2023-05-01", 2024: "2024-05-09", 2025: "2025-05-05", 2026: "2026-04-29" },
  nth(year, month, weekday, nth) {
    const t = new Date(year, month - 1, 1); t.setDate(1 + ((weekday - t.getDay() + 7) % 7) + 7 * (nth - 1));
    return `${year}-${String(month).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  opens: (year) => year % 2 ? STATE.nth(year, 1, 1, 2) : STATE.nth(year, 4, 3, 2),
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (year) => STATE.dated[year] || STATE.plusDays(STATE.opens(year), year % 2 ? 112 : 29),
  // The governor has 5 days (not counting Sundays) to sign or veto a bill while the General Assembly is in session; a bill it
  // can't be returned to because the session adjourned becomes law unless vetoed within 20 days after adjournment
  // (Art. 6, sec. 15). A bill the governor doesn't act on becomes law.
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    for (let n = 5; n > 0;) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    const five = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const end = STATE.sessionEnds(+iso.slice(0, 4));
    // The twenty days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    const after = STATE.plusDays(end, 20);
    return five <= end || iso > after ? five : after;
  },
  dueLabel: () => "Governor's decision due (5 days during the session, not counting Sundays; 20 days after it adjourns)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // not counting Sundays, or 20 days after the adjournment (Const. Art. 6, sec. 15). The date only once the year's sine die
  // day is recorded in `dated`.
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = DATA.session, end = STATE.sessionEnds(y), due = STATE.govDeadline(end);
    if (STATE.dated[y] && t > end) return t <= due ? `Once sent, the governor has until ${fmtDate(due)} to act` : "";
    return "Once sent, the governor has 5 days (not counting Sundays), or 20 after adjournment";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are enrolled, signed by the Speaker and the Senate President, and sent to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 5 days to sign or veto it.",
    term: "5 days",
    tip: "Not counting Sundays; 20 days after the session adjourns. The governor can veto items in a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town or county",
  addressLookup: true,
  findReps: "https://arkleg.state.ar.us/Legislators/List",
  oneNumber: true,
  diesAfterFloor: () => "The session has adjourned, so it died. It would have to be introduced again in a later session.",
  outOfTimeLine: "Died when the session ended",

  // Arkansas's committees can recommend that a bill "do not pass", or send it to an interim committee for study, where it
  // dies; most bills that fail are simply never taken up.
  heldAction: "INTERIM STUDY",
  heldLabel: "Sent to interim study",
  heldTip: "The committee recommended it for study between sessions by an interim committee. That ends the bill for this session.",
  heldNote: "the committee sent it to an interim committee for study, which ends the bill for this session.",

  // Even years' fiscal sessions are almost all appropriations: say so, so the counts don't look wrong.
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    const fiscal = y % 2 ? "" : " It was a fiscal session: 30 days for the budget's appropriation bills; any other bill needed two-thirds of each house to be introduced, so there are far fewer bills than in a regular session.";
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session ended ${fmtDate(end).replace(/, \d{4}$/, "")}. Bills that didn't pass both houses died; the ${y + 1} ${y % 2 ? "fiscal" : "regular"} session opens ${fmtDate(STATE.opens(y + 1))}.${fiscal}`;
    if (!(y % 2) && t <= end)
      return `${y} is a fiscal session: 30 days for the budget's appropriation bills; any other bill needs two-thirds of each house to be introduced.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // Laws with no emergency clause or date of their own take effect the day after the referendum petitions' deadline: 90
  // days after sine die, moved to the next business day from a weekend or holiday (AG Opinion 2025-032; Art. 5, sec. 1).
  // The holidays that can fall then are July 4 and Labor Day.
  effective(adj) {
    let d = STATE.plusDays(adj, 90);
    const off = (iso) => { const t = new Date(`${iso}T12:00`); return t.getDay() === 0 || t.getDay() === 6 || iso.slice(5) === "07-04" || (t.getMonth() === 8 && t.getDay() === 1 && t.getDate() <= 7); };
    while (off(d)) d = STATE.plusDays(d, 1);
    return STATE.plusDays(d, 1);
  },
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.govDeadline(adj), effective = STATE.effective(adj);
    return {
      leg: [["", open, adj, Y % 2 ? "Regular session" : "Fiscal session"]],
      gov: [["light", open, adj, "5 days a bill"], ["", adj, due, "20 days"]],
      events: [
        [open, "up", LEG, MD(open), Y % 2 ? "The regular session opens (60 days, often extended; it recesses in April)." : "The fiscal session opens (30 days, for appropriations)."],
        [adj, "down", LEG, MD(adj), "The session adjourns sine die. Bills that didn't pass both houses die."],
        [effective, "down", LEG, MD(effective), "Laws without an emergency clause or another date take effect the day after the 90-day window for referendum petitions closes."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act during the session, and 20 days after it adjourns.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's list of members",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Bills go to a standing committee on their subject.", "Each house has ten standing committees, and appropriation bills go to the Joint Budget Committee, made up of members of both houses."],
    ["The committee recommends it, or not.", "A committee votes to report a bill \"do pass\" (often after amending it), \"do not pass\", or recommends it for interim study; a bill the committee never takes up dies there when the session adjourns."],
    ["Reported bills go on the calendar.", "A bill reported \"do pass\" goes on its house's calendar for a third reading and vote."],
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
    "In a standing committee (appropriations: the Joint Budget Committee). The committee decides whether to recommend it.",
    "A committee recommended it (\"do pass\"), and it's on the House or Senate calendar for a third reading and vote.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. It goes to the governor.",
    "Sent to the governor, who has 5 days (not counting Sundays) to sign or veto it, or 20 days after the session adjourns; if the governor does neither, it becomes law.",
    "Became law: signed, or became law without the governor's signature or over a veto. Laws are numbered as Acts.",
    "Vetoed by the governor. Overriding a veto takes a majority of each house's members.",
  ],
  pastStageTips: [
    "Never got out of committee before the session adjourned.",
    "A committee recommended it, but it never got through the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  // Senate committee -> [its House counterpart, the subject], where the names differ.
  commPairs: {
    "Revenue and Tax": ["Revenue and Taxation", "Taxes"],
    "Transportation, Technology and Legislative Affairs": ["Public Transportation", "Transportation"],
    "Children and Youth": ["Aging, Children and Youth, and Legislative Affairs", "Children and youth"],
    "Rules, Resolutions and Memorials": ["Rules", "Rules"],
  },
  commNotes: {},
  moneyCommittees: { S: "Joint Budget", H: "Joint Budget" },
  secondCommittee: "Appropriation bills go to the Joint Budget Committee, which members of both houses sit on.",
};
