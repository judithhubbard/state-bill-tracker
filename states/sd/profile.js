// South Dakota: the page's settings and rules that are particular to this state. build_data.py puts this file into
// every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "sd",
  name: "South Dakota",
  abbr: "SD",
  // Steps that aren't news on a watchlist card.
  routine: /^(Motion to amend|Amend the amendment|Certified uncontested|Deferred to another day|Intent to reconsider|First Reading (?:House|Senate)|Remove from Consent|Removed from Consent|Conference Committee appointments|Prime Sponsor Changed|PLACED ON FLOOR|ENROLLED)/i,
  publicSite: "https://statebilltracker.org/sd/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Weekdays, not counting holidays; 15 days after the session for bills that arrive at the end." }],
  override: { t: "Two-thirds can override", tip: "Two-thirds of all members of each house, on veto day after the session." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // One session a year; bills die when it adjourns.
  years: 1,
  sessionLabel: (s) => String(s),
  // Joint resolutions proposing constitutional amendments pass once, by a majority of each house's members, then go to
  // the voters at an election the Legislature sets, usually the November general election of an even year (2022's
  // Amendment C was on the June primary ballot); never to the governor (South Dakota Constitution, Art. XXIII, secs. 1, 3).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members",
  ballotEvenYears: true,
  govReach: `<a href="https://governor.sd.gov/office/contact.aspx" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Pierre <a class="phone" href="tel:+16057733212" data-contact="call|governor">(605) 773-3212</a>`,

  // The Legislature's bill page, addressed by its own bill id (a version's `link`).
  billUrl(p) {
    const v = (BILLS || []).flatMap((b) => b.vers).find((x) => x.p === p);
    return v?.link || `https://sdlegislature.gov/Session/Bills/${DATA.session}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: status, text and votes`)).join("<br>");
  },

  // The session opens the second Tuesday of January (Art. III, sec. 7) and lasts at most 40 legislative days each
  // year (Art. III, sec. 6, as amended in 2008); the last regular day is in mid-March, and the Legislature returns for one
  // day near the end of March to consider vetoes. `dated` holds a year whose last regular day differs, `vetoDays` a year
  // whose veto day isn't 18 days after it (2027: Wednesday, March 31, the adopted calendar "2027 B"; the rule's March 29
  // is Easter Monday).
  dated: { 2026: "2026-03-12" },
  vetoDays: { 2027: "2027-03-31" },
  nth(year, month, weekday, nth) {
    const t = new Date(year, month - 1, 1); t.setDate(1 + ((weekday - t.getDay() + 7) % 7) + 7 * (nth - 1));
    return `${year}-${String(month).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  opens: (year) => STATE.nth(year, 1, 2, 2),
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (year) => STATE.dated[year] || STATE.plusDays(STATE.opens(year), 58),
  vetoDay: (year) => STATE.vetoDays[year] || STATE.plusDays(STATE.sessionEnds(year), 18),
  // The governor has 5 days, not counting Saturdays, Sundays or holidays, during the session; a bill presented within 5
  // days of the session's last regular day (when it recesses until veto day) gets 15 days after it (Art. IV, sec. 4, as
  // amended in 2002). Holidays in the session's months: Martin Luther King Jr. Day and the third Monday in February (SDCL 1-5-1).
  govDeadline(iso, session, special) {
    if (!iso) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const holiday = (t) => { const s = ymd(t), y = t.getFullYear();
      return s.endsWith("-01-01") || s === STATE.nth(y, 1, 1, 3) || s === STATE.nth(y, 2, 1, 3); };
    const plus = (from, n, every) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (every || (t.getDay() % 6 && !holiday(t))) n--; } return ymd(t); };
    if (special) return plus(iso, 15, true); // (a special session lasts a day or two, so its bills arrive at its end)
    const end = STATE.sessionEnds(+iso.slice(0, 4)), five = plus(iso, 5, false);
    // The fifteen days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    // They apply only when the recess starts "within five days from presentation": calendar days, unlike the five weekdays
    // (unqualified "days" are calendar days: In re Request of Janklow, S.D. 1999).
    const after = plus(end, 15, true);
    return plus(iso, 5, true) < end || iso > after ? five : after;
  },
  dueLabel: () => "Governor's decision due (5 weekdays during the session, 15 days after it)",

  passedBothBy: (session) => STATE.govDeadline(STATE.sessionEnds(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // not counting Saturdays, Sundays and holidays, or 15 days after the session's last day (Const. Art. IV, sec. 4). The
  // date only once the year's last day is recorded in `dated`.
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = DATA.session, end = STATE.sessionEnds(y), due = STATE.govDeadline(end);
    if (STATE.dated[y] && t > end) return t <= due ? `Once sent, the governor has until ${fmtDate(due)} to act` : "";
    return "Once sent, the governor has 5 working days, or 15 days after the session ends";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the Speaker and the Senate President, then go to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "First the Speaker and the Senate President sign it. The governor can veto items in a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or speak up at the hearing" row (tracker.html's testifyRow()): the meeting's own registration
  // form, sdlegislature.gov/Testify/<agenda's DocumentId> (states/sd/fetch.py's agendas(); the agenda prints the same
  // link). Facts from the LRC's release of 2026-01-12 (registration required to testify; at least 24 hours ahead) and
  // the form (For, Against or Presenting on each item; comments up to 4,000 characters; no account). 2026-12-03.
  testify: {
    head: (day) => `Or speak up at the ${day} hearing`,
    desc: "Register for or against it, in person, remotely or in writing.",
    button: "Register",
    url: (b, v, meet) => (meet.hid ? `https://sdlegislature.gov/Testify/${meet.hid}` : null),
    tip: "You don't have to speak. Registering takes a few minutes and needs no account: pick for or against, then come in person, ask to join remotely, or just send written comments. Everyone who testifies must register, ideally 24 hours before.",
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingsAll: "Every bill gets one.",
  townWord: "City, town or county",
  addressLookup: true,
  findReps: "https://sdlegislature.gov/Legislators/Find",
  oneNumber: true,
  diesAfterFloor: () => "The session has adjourned, so it died. It would have to be introduced again in a later session.",
  outOfTimeLine: "Died when the session ended",

  // There are only 40 legislative days, so deferring a bill to the 41st kills it.
  heldLabel: "Deferred to the 41st day",
  heldTip: "Killed in committee: the session has only 40 legislative days, so a bill deferred to the 41st never comes back. Committees kill most bills this way, or by tabling them.",
  heldNote: "killed in committee by deferring it to the 41st legislative day (the session has only 40) or tabling it.",

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end && t.startsWith(String(y)))
      return `The ${y} session's regular days ended ${fmtDate(end)}; the Legislature returned ${fmtDate(STATE.vetoDay(y))} to consider vetoes. Bills that didn't pass both houses died; the ${y + 1} session opens ${fmtDate(STATE.opens(y + 1))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${raw.session} session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), adj = STATE.sessionEnds(Y), veto = STATE.vetoDay(Y), due = STATE.govDeadline(adj);
    return {
      leg: [["", open, adj, "Session"], ["light", veto, veto, "Veto day"]],
      gov: [["light", open, adj, "5 days a bill"], ["", adj, due, "15 days"]],
      events: [
        [open, "up", LEG, MD(open), "The session opens (40 legislative days)."],
        [adj, "down", LEG, MD(adj), "The last regular day. Bills that didn't pass both houses die."],
        [veto, "up", LEG, MD(veto), "Veto day: the Legislature returns to consider the governor's vetoes."],
        [`${Y}-07-01`, "down", LEG, "July 1", "Most new laws take effect."],
      ],
      note: "The governor has 5 weekdays (not counting holidays) to act during the session, and 15 days after its last regular day for bills that arrive at the end.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's list of members",
  openUntil: (s) => `the governor acts on the last bills after the ${s} session`,

  commIntro: [
    ["Every bill starts in a committee on its subject.", "Each house has its own committees with the same subjects (Agriculture and Natural Resources, Judiciary, State Affairs and so on). Every bill gets a hearing."],
    ["Committees kill bills by deferring them.", "The session has 40 legislative days, so a committee that defers a bill \"to the 41st day\" ends it; tabling does the same."],
    ["Uncontested bills go on the consent calendar.", "A committee can put a bill no one opposed on the consent calendar, where the house passes them together."],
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
    "In a committee, which holds a hearing and votes on whether to recommend it (\"do pass\").",
    "A committee recommended it, and it's on the House or Senate calendar for a vote.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The Speaker and the Senate President sign it, then it goes to the governor.",
    "Sent to the governor, who has 5 weekdays during the session or 15 days after it.",
    "Signed into law (or became law without the governor's signature, or over a veto).",
    "Vetoed by the governor. Overriding a veto takes two-thirds of all members of each house.",
  ],
  pastStageTips: [
    "Killed in committee, or never got out of committee before the session ended.",
    "A committee recommended it, but it never got through the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Appropriations", H: "Appropriations" },
  secondCommittee: "Bills that spend money often go on to the Appropriations Committee.",
};
