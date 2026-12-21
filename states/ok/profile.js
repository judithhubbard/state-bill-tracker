// Oklahoma: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "ok",
  name: "Oklahoma",
  abbr: "OK",
  // Steps that aren't news on a watchlist card.
  routine: /^(First Reading|Introduced$|Authored by|Coauthored by|Remove (?:as )?(?:co|principal )?author|remove as|Referred for engrossment|Engrossed|Signed, returned|Enrolled measure signed|Enrolled, signed|Enrolled, to|To (?:Senate|House)$|Measure (?:returned|sent) to|Title (?:stricken|restored)|Enacting clause|Emergency (?:added|removed)|HAs read|SA's received|Received from|Notice served|Motion expired|House Rule suspended|Withdrawn from .*[Cc]ommittee$|HC's named|SCs (?:named|changed)|Conference granted|Naming of)/i,
  publicSite: "https://statebilltracker.org/ok/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "While the Legislature meets, not signed in 5 days: becomes law", tip: "Not counting Sundays." }, { dies: "Not signed 15 days after the session: dies (pocket veto)", term: "pocket veto", tip: "A bill that arrives in the session's last 5 days dies if not signed within 15 days after the session ends, with no veto to override." }],
  // A pocket veto's bill panel says why there's no veto message (tracker.html's pocketNote(); only where the
  // bill's history says "pocket veto"; "Pocket veto" is explained by the unsigned line's tip above).
  pocketVeto: "Pocket veto: the governor didn't sign it within 15 days after the session ended, so no message was issued.",
  override: { t: "Two-thirds can override", tip: "Two-thirds of each house's members (68 representatives, 32 senators); three-fourths for a bill with an emergency clause." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (a Legislature, the 60th).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // Laws are chapters of the year's session laws ("Chapter 1, O.S.L. 2025"): from the Secretary of State's file (states/ok/sos.py).
  lawWord: "Chapter",
  // Placeholder bills ("Schools; Education Reform Act of 2026; effective date."): convert.py marks them `shell`.
  shellTip: "A placeholder that only names a new act. Leaders file hundreds of these so they can later rewrite one into a real bill, often late in the session. Most are never used.",
  shellNote: "Shell bills (placeholders that only name a new act) are left out unless they moved past a committee.",
  // A joint resolution proposing an amendment to the Oklahoma Constitution passes a majority of each house's members
  // and goes to the voters at the next general election, or at a special election the Legislature sets by a two-thirds
  // vote of each house (Oklahoma Constitution, Art. XXIV, sec. 1); never to the governor.
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members",
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || String(DATA.session);
    let y = +d.slice(0, 4); if (y % 2) y++;
    const t = new Date(y, 10, 1); t.setDate(2 + ((1 - t.getDay() + 7) % 7));  // election day: the Tuesday after the first Monday
    const vote = `${y}-11-${String(t.getDate()).padStart(2, "0")}`;
    return isoToday() > vote ? `It went to the voters (in November ${y}, unless the Legislature set a special election); the result isn't shown here.`
      : `Next: the voters, in November ${y}, unless the Legislature sets a special election.`;
  },
  // The governor's office (not checked by the owner yet).
  govReach: `<a href="https://oklahoma.gov/governor/contact.html" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Oklahoma City <a class="phone" href="tel:+14055212342" data-contact="call|governor">(405) 521-2342</a>`,

  // Each bill's page on the Legislature's site (v.link, from LegiScan's record) and on LegiScan. A Legislature's bills
  // are filed under its second year there.
  billUrl: (p, session = DATA.session) => `https://www.oklegislature.gov/BillInfo.aspx?Bill=${p.toLowerCase()}&Session=${String(session + 1).slice(2)}00`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    // (A special session's bill, "HBXA1001": its own page from LegiScan's record; LegiScan's address for it isn't the
    // regular session's, so that link is left out.)
    return b.vers.map((v) => `${link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text and amendments`)}` +
      (SN(v.p) !== v.p ? "" : ` · ${link(`https://legiscan.com/OK/bill/${esc(v.p)}/${DATA.session + 1}`, "on LegiScan")}`)).join("<br>");
  },

  // Each year's session starts the first Monday in February and must end by 5 p.m. on the last Friday in May (Oklahoma
  // Constitution, Art. V, sec. 26); in odd years the new Legislature first meets in January to organize. `dated` holds
  // the actual last days (2026's ended early, May 14).
  dated: { 2023: "2023-05-26", 2024: "2024-05-30", 2025: "2025-05-30", 2026: "2026-05-14" },
  opens(year) {
    const t = new Date(year, 1, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7));
    return `${year}-02-${String(t.getDate()).padStart(2, "0")}`;
  },
  adjourns(year) {
    if (STATE.dated[year]) return STATE.dated[year];
    const t = new Date(year, 4, 31); t.setDate(31 - ((t.getDay() - 5 + 7) % 7));
    return `${year}-05-${String(t.getDate()).padStart(2, "0")}`;
  },
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // A Legislature's bills die when its second session ends; the next one organizes in January.
  sessionEnds: (session) => STATE.adjourns(session + 1),
  // The governor has 5 days, not counting Sundays, while the Legislature is in session; for a bill that arrives in the last
  // five days, 15 days after the session ends, and a bill not signed by then doesn't become law (a pocket veto). Art. VI,
  // sec. 11.
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    let n = 5;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    const due = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const end = STATE.adjourns(a);
    // No bill becomes law after the adjournment unless signed within 15 days after it, whenever it arrived (a delivery
    // after them is a special session's).
    const after = STATE.plusDays(end, 15);
    return due <= end || iso > after ? due : after;
  },
  dueLabel: () => "Governor's decision due (5 days, not counting Sundays; 15 days after the session ends)",

  passedBothBy: (session) => STATE.plusDays(STATE.adjourns(session + 1), 15),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // not counting Sundays; after the year's sine die adjournment a bill must be signed within 15 days, or it dies (Const. Art.
  // VI, sec. 11). The date only once that year's sine die day is recorded in `dated`.
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = +t.slice(0, 4), a = STATE.dated[y], s = DATA.session;
    if (a && t > a && y >= s && y <= s + 1) {
      const due = STATE.plusDays(a, 15);
      if (t <= due) return `The governor must sign these by ${fmtDate(due)}, or they die`;
      if (y === s + 1) return "";
    }
    return "Once sent, the governor has 5 days; at the session's end, 15 days to sign, or they die";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the presiding officers of both houses, then sent to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 5 days to sign or veto it.",
    term: "5 days",
    tip: "Not counting Sundays, while the Legislature meets; if the governor doesn't act, the bill becomes law. After the session ends, the governor has 15 days, and a bill not signed by then dies (a pocket veto).",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town or county",
  addressLookup: true,
  diesAfterFloor: (y2) => `Unless lawmakers return for a special session, it dies when the session ends in May ${y2}.`,
  outOfTimeLine: "Died when the Legislature's second session ended",

  // Oklahoma's committees don't set bills aside by a vote: a bill not heard just stays.
  heldAction: /(?!)/,
  heldLabel: "Set aside",
  heldTip: "Set aside without a vote.",
  heldNote: "set aside without a vote.",
  committeeNext: {},
  chairAsks: {},

  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.adjourns(y) && t < STATE.opens(y + 1))
      return `The Legislature finished its first session ${fmtDate(STATE.adjourns(y))}. Bills that didn't pass stay alive for the second session, which starts ${fmtDate(STATE.opens(y + 1))}.`;
    if (t > STATE.adjourns(y + 1))
      return `The Legislature finished its second session ${fmtDate(STATE.adjourns(y + 1))}. Bills that didn't pass both houses died; the next Legislature's first session starts ${fmtDate(STATE.opens(y + 2))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} Legislature's first session starts ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y), o2 = STATE.opens(Y + 1), a2 = STATE.adjourns(Y + 1);
    return {
      leg: [["", o1, a1, "First session"], ["light", a1, o2, "Interim"], ["", o2, a2, "Second session"], ["light", a2, `${Y + 1}-12-31`, "Interim"]],
      gov: [["light", o1, STATE.plusDays(a1, 15), "Acts on bills"], ["light", o2, STATE.plusDays(a2, 15), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MD(o1), "The first session convenes; bills were filed in December and January."],
        [a1, "down", LEG, MD(a1), "The first session ends (by the last Friday in May). Bills that didn't pass stay alive."],
        [o2, "up", LEG, MD(o2), "The second session starts where the first left off."],
        [a2, "down", LEG, MD(a2), "The second session ends. Bills that didn't pass both houses die."],
        [`${Y}-11-01`, "down", LEG, "Nov 1", "Most new laws take effect November 1."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act while the Legislature meets, and 15 days after the session ends.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from LegiScan and Open States",
  openUntil: (s) => `the ${span(s)} Legislature's second session ends in May ${s + 1}`,

  commIntro: [
    ["House bills go to a policy committee first.", "Since 2025 the House sends a bill to an oversight committee and, within it, to a policy committee (Civil Judiciary under Judiciary and Public Safety Oversight, for example). The policy committee recommends it to the oversight committee, which reports it to the floor. Bills that cost money go through Appropriations and Budget and its subcommittees the same way. Many House bills are first sent to the Rules Committee and later moved to the committee that hears them."],
    ["Senate committees then Appropriations.", "A Senate bill goes to a standing committee, and bills that cost money then to Appropriations (or Revenue and Taxation)."],
    ["The floor leaders decide what gets a vote.", "A bill a committee approves goes on the General Order calendar; each house's majority floor leader decides which bills are taken up."],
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
    "In a committee. In the House that's usually a policy committee, which recommends it to its oversight committee.",
    "A committee approved it, and it's on the General Order calendar; the majority floor leader decides when it gets a vote.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses. The presiding officers of both houses sign it, then it goes to the governor.",
    "Sent to the governor, who has 5 days (not counting Sundays) while the Legislature meets, or 15 days after the session ends.",
    "Became law: signed, without the governor's signature, or over a veto.",
    "Vetoed by the governor (or not signed within 15 days after the session: a pocket veto). Overriding a veto takes two-thirds of each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the Legislature ended.",
    "A committee approved it, but it never got through the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This Legislature is over. Bills that didn't become law have to be filed again in the next one.",

  // Each Senate committee's House counterpart and the subject it's shown under (2025-26 names).
  commPairs: {
    "Appropriations": ["Appropriations and Budget", "Budget"],
    "Judiciary": ["Judiciary and Public Safety Oversight", "Courts and public safety"],
    "Education": ["Education Oversight", "Education"],
    "Health and Human Services": ["Health and Human Services Oversight", "Health and human services"],
    "Energy": ["Energy and Natural Resources Oversight", "Energy and natural resources"],
    "Business and Insurance": ["Commerce and Economic Development Oversight", "Business"],
    "Retirement and Government Resources": ["Government Oversight", "State government"],
  },
  commNotes: {},
  moneyCommittees: { S: "Appropriations", H: "Appropriations and Budget" },
  secondCommittee: "Bills that cost money also go to Appropriations in the Senate, and to Appropriations and Budget (through one of its subcommittees) in the House.",
};
