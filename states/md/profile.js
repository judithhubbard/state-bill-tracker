// Maryland: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "md",
  name: "Maryland",
  abbr: "MD",
  // Steps that aren't news on a watchlist card.
  routine: /^(First reading|Second reading)/i,
  // A hearing in a row's few words (short): "Hearing (Judicial Proceedings)" reads "Hearing in the Judicial Proceedings
  // Committee" (2026-12-06: hearings are news, and the bare name in parentheses read as a place). History keeps the line.
  actionWords(t, d, acts, short) {
    const m = short && /^Hearing \((.+)\)$/.exec(t || "");
    return m ? `Hearing in the ${m[1]} Committee` : "";
  },
  publicSite: "https://statebilltracker.org/md/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House of Delegates" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 6 days: becomes law", tip: "Not counting Sundays. Bills presented in the session's last 6 days or after it, as most are, get 30 days; they reach the governor within 20 days of its end." }],
  override: { t: "Three-fifths can override", tip: "Three-fifths of each house's members." },
  titles: { S: "Sen.", H: "Del." },
  memberWords: { S: "state senator", H: "delegate" },
  greetings: { S: "Senator", H: "Delegate" },
  // One 90-day session a year; bills die when it ends.
  years: 1,
  // Constitutional amendments pass both houses once, by three-fifths, then go to the voters at the next general
  // election (even years); never to the governor (Maryland Constitution, Art. XIV).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses by three-fifths",
  ballotEvenYears: true,
  sessionLabel: (s) => String(s),
  govReach: `<a href="https://govassist.maryland.gov/gov-assist/constituent-management/p/intake/dept-the-office-of-the-governor-987ee424" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Annapolis <a class="phone" href="tel:+14109743901" data-contact="call|governor">(410) 974-3901</a> · toll-free <a class="phone" href="tel:+18008118336" data-contact="call|governor">(800) 811-8336</a>`,

  // The General Assembly's bill page (status, text, fiscal and policy note, votes).
  billUrl: (p, session = DATA.session) => `https://mgaleg.maryland.gov/mgawebsite/Legislation/Details/${p.slice(0, 2).toLowerCase()}${p.slice(2).padStart(4, "0")}?ys=${session}RS`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text, fiscal note and votes`)).join("<br>");
  },

  // The session opens the second Wednesday of January (Maryland Constitution, Art. III, sec. 14) and lasts 90 days (sec. 15(1)).
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 7);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds(year) {
    const [y, m, d] = STATE.opens(year).split("-").map(Number), t = new Date(y, m - 1, d + 89);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // "If any Bill presented to the Governor while the General Assembly is in session is not returned by the Governor
  // with objections within six days (Sundays excepted), the Bill shall be a law ..." and "Any Bill presented to the
  // Governor within six days (Sundays excepted), prior to adjournment of any session of the General Assembly, or after
  // such adjournment, shall become law without the Governor's signature unless it is vetoed by the Governor within 30
  // days after its presentment" (Art. II, sec. 17(b), (c)). Bills passed in a session are presented "no later than 20
  // days after adjournment" (Art. III, sec. 30), so the last possible day is 50 days after the session ends.
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // Maryland's records don't say when a bill reached the governor, so a bill waiting on the governor gets the last possible
  // day (govLastDay: 50 days after the session ends), shown as "at the latest".
  govDeadline(iso, session) {
    if (!iso) return session ? STATE.govLastDay(+session) : null;
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d);
    let n = 6;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    const six = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    return six < STATE.sessionEnds(y) ? six : STATE.plusDays(iso, 30);
  },
  dueLabel: () => "The governor's last day to act (bills passed at the session's end reach the governor within 20 days, then get 30)",

  passedBothBy: (session) => STATE.plusDays(STATE.sessionEnds(session), 50),
  // The last day the governor can act on a bill passed at the end: presented within 20 days, then 30 (Art. II §17(c), Art. III §30).
  govLastDay: (session) => STATE.plusDays(STATE.sessionEnds(session), 50),
  passedBothNote: (live) => live ? "On the way to the governor" : "No action recorded",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 6 days,
  // not counting Sundays, during the session (Const. Art. II, sec. 17(b)); bills passed at its end are presented within 20
  // days after it (Art. III, sec. 30) and the governor has 30 days from presentment (Art. II, sec. 17(c)). The session's
  // 90 days (Art. III, sec. 15(1)) can be extended, rarely: by a three-fifths vote, or for an unfinished budget (sec. 52(10)).
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), end = STATE.sessionEnds(DATA.session), by = STATE.plusDays(end, 20);
    if (t > end) return t <= by ? `These must be sent by ${fmtDate(by)}; the governor then has 30 days` : "";
    return "Once sent, the governor has 6 days, or 30 for bills sent at the session's end";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses go to the governor, who signs most of them at bill signings in April and May."],
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "The governor can veto items in spending bills, but in the budget only what legislators added or increased. A bill the governor doesn't veto becomes law. Vetoes of bills passed at the end of a session are taken up at the next session, except after an election year's session: a new General Assembly can't take them up.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or testify at the hearing" row (tracker.html's testifyRow()): the
  // Legislature's witness sign-up page for the bill (Legislation/WitnessSignup/HB0001?ys=2026RS, checked 2026-12-02:
  // the hearing, positions FAV/UNF/INFO/FWA, oral in person or by video, written PDF; MyMGA sign-in). The House's 2026
  // guidelines open sign-up 10 a.m. to 6 p.m. two business days before the hearing; the Senate's times are on the page.
  testify: {
    head: (day) => `Or testify at the ${day} hearing`,
    desc: "Sign up to speak or send written testimony.",
    button: "Sign up",
    url: (b, v) => `https://mgaleg.maryland.gov/mgawebsite/Legislation/WitnessSignup/${v.p.slice(0, 2).toUpperCase()}${v.p.slice(2).padStart(4, "0")}?ys=${DATA.session}RS`,
    opens: (w, h) => (h === "H" ? STATE.mdSignup(w, 10) : null),
    closes: (w, h) => (h === "H" ? STATE.mdSignup(w, 18) : null),
    tip: "You don't have to speak. You can send written testimony or sign up to speak, in person or by video; both are public, with your name (a free MyMGA account). For House hearings, sign-up is open only 10 a.m. to 6 p.m., two business days before.",
  },
  // Two business days before a hearing, at the hour given (local time), for the House's sign-up window.
  mdSignup(w, hour) {
    const d = new Date(w);
    for (let n = 0; n < 2; ) { d.setDate(d.getDate() - 1); if (d.getDay() !== 0 && d.getDay() !== 6) n++; }
    d.setHours(hour, 0, 0, 0);
    return d.toISOString();
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingsAll: "Nearly every bill gets one.",
  hearingVotesLater: true,  // the committee votes at a later meeting than the hearing
  townWord: "City, town, community or county",
  addressLookup: true,
  findReps: "https://mgaleg.maryland.gov/mgawebsite/Members/District",
  oneNumber: true,
  diesAfterFloor: () => "The session has ended, so it died. It would have to be introduced again next year.",
  outOfTimeLine: "Died when the session ended",

  // A committee's unfavorable report ends a bill; the sponsor then usually withdraws it.
  heldLabel: "Withdrawn",
  heldTip: "The sponsor withdrew it, usually after the committee signaled it wouldn't pass it (or it went to summer study).",
  heldNote: "the sponsor withdrew it, usually after the committee signaled it wouldn't pass it.",

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session ended ${fmtDate(end)}. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), due = STATE.plusDays(adj, 50);
    return {
      leg: [["", open, adj, "90-day session"]],
      gov: [["light", open, adj, "Signs bills"], ["", adj, due, "Bill signings, vetoes"]],
      events: [
        [open, "up", LEG, MD(open), "The session opens. Most bills get a hearing in the first two months."],
        [adj, "down", LEG, MD(adj), "Sine die: the session ends at midnight. Bills that didn't pass both houses die."],
        [due, "down", LEG, MD(due), "The governor's last vetoes; bills not vetoed become law."],
        [`${Y}-10-01`, "down", LEG, "October 1", "Most new laws take effect."],
      ],
      note: "The governor has 6 days (not counting Sundays) to act during the session, and 30 days for bills presented in its last 6 days or after it ends.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the General Assembly's member pages",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Every bill gets a hearing.", "Each house sends a bill to one of its policy committees (four in the Senate, seven in the House of Delegates), which holds a hearing on nearly every bill."],
    ["Bills from the other house come late.", "A bill that passes one house goes to a committee of the other, often in the session's last weeks."],
    ["Most bills are paired.", "Many House bills have an identical Senate \"cross-file\"; whichever moves first usually becomes the law."],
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
    "Waiting in a committee, which holds a hearing and then votes. Most bills that die, die here.",
    "A committee reported it favorably, and it waits for the full house's second and third readings.",
    "Passed the Senate or the House of Delegates, but not both. Both houses have to pass the same text.",
    "Passed both houses. It goes to the governor within 20 days of the session's end.",
    "With the governor, who has 30 days after it's presented to sign or veto it.",
    "Signed into law (or became law without the governor's signature), with a chapter number.",
    "Vetoed by the governor. Overriding a veto takes three-fifths of each house's members.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the Senate or the House of Delegates, but not both.",
    "Passed both houses; no signature or veto is recorded.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Budget and Taxation", H: "Appropriations" },
  secondCommittee: "Bills that cost money may also go to Budget and Taxation (Senate) or Appropriations (House of Delegates).",
  // The money step (2026-12-05; states/md/money.py, states/md/NOTES.md "The money step"). Maryland's committees are by
  // subject, so being in Budget and Taxation or Appropriations isn't a sign of cost; the synopsis is: a bill that requires
  // the governor to put an amount in the budget (a mandated appropriation), changes one, or allows one (moneyOf(b).md).
  // Funding asks for the first and last: the governor writes the budget, and the General Assembly can cut it and move money
  // within it but not raise its total (Md. Const. art. III, sec. 52(6b)).
  // (The owner's plain pattern of 2026-12-05: what the bill does to the budget, then fundStep()'s note on how Maryland's
  // budget is made; no rate: states/md/NOTES.md says why.)
  moneyLine: (b, M) => {
    const k = M.md;
    // (No such clause: no line and no funding asks, though the bill is in Budget and Taxation or Appropriations; SB 117 of
    // 2026, a property tax credit.)
    if (!k) return { likely: false };
    const rule = "The governor writes Maryland’s budget. The General Assembly can cut it and, since 2023, move money within it, but can’t raise its total; the governor can add money in a supplemental budget before it passes, including for bills about to pass (Md. Const. art. III, sec. 52).";
    if (k === "req") return { likely: true, lines: [`This bill would ${TERM("require the governor to fund it in the budget", `A “mandated appropriation”: once it’s law, the governor’s budget for the years it names must include that amount (Md. Const. art. III, sec. 52(11)–(12)). ${rule}`)}.`] };
    if (k === "auth") return { likely: true, lines: [`This bill would let the governor fund it in the budget, ${TERM("but wouldn't require it", `Whether it gets the money is up to the governor’s budget. ${rule}`)}.`] };
    return { likely: false, lines: [`This bill would change ${TERM("an amount the law already requires in the budget", `A “mandated appropriation”: an amount a law requires the governor’s budget to include (Md. Const. art. III, sec. 52(11)–(12)). ${rule}`)}.`] };
  },
  // The budget calendar (fundStep()): the governor's budget on the third Wednesday of January (a newly elected governor's
  // within ten days of the session's start: by hand, next possible 2031), one Budget Bill passed by one house and then
  // the other, a conference report by both (DATA.moneyFacts.budget, calendar days: money.py). The asks: the governor to
  // include it, then the budget committees' chairs to find room for it (they can move money, not add it).
  fundCal: {
    oneBill: true,
    govDue: (y) => DATA.moneyFacts?.budget?.[y]?.gov || (() => { const d = new Date(Date.UTC(y, 0, 1)); const w = (3 - d.getUTCDay() + 7) % 7; return `${y}-01-${String(1 + w + 14).padStart(2, "0")}`; })(),
    // (The day is in the houses' note, not before it.)
    govWhen: "",
    prep: (y) => ({ note: "In Maryland the governor writes the budget, due the third Wednesday in January. Legislators can cut it or move money around, but can't add to it.", rows: [
      { who: "gov", k: "f:gov", ask: ["include it in the budget", "keep it out of the budget"], role: "Writes the budget; legislators can't add to it." },
    ] }),
    houses: {
      note: (y) => { const d = DATA.moneyFacts?.budget?.[y]?.gov; return `In Maryland the governor writes the budget${d ? `; this year's came out ${fmtDate(d).replace(/, \d{4}$/, "")}` : ""}. Legislators can cut it or move money around, but can't add to it.`; },
      reps: ["help find room for it in the budget", "help keep it out of the budget"],
      chair: ["find room for it", "leave it out of the budget"],
      role: (h) => `Chairs the ${h === "S" ? "Senate Budget and Taxation" : "House Appropriations"} Committee, which goes through the budget.`,
    },
    chairAsk: ["find room for it", "leave it out of the budget"],
    repsAsk: ["help find room for it in the budget", "help keep it out of the budget"],
    final: "A conference committee settles the final budget. If it isn't passed a week before the session ends in April, the session is extended for the budget alone.",
    afterNote: "If this bill passes, the money for it would come in a later year's budget.",
  },
};
