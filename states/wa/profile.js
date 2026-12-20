// Washington: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "wa",
  name: "Washington",
  abbr: "WA",
  // Steps that aren't news on a watchlist card.
  routine: /^(Prefiled for introduction|First reading|INTRODUCED|.*Executive action taken|Minority;|Rules suspended|\d\w+ substitute bill substituted|Floor amendment|Committee amendment|Amendment ruled|Speaker signed|President signed|Effective date|By resolution, reintroduced|Held on calendar|Placed on second reading consent|.*Majority; .*proposed by)/i,
  publicSite: "https://statebilltracker.org/wa/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Not counting Sundays; 20 days after the session for bills that arrive in its last 5 days." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (a biennium).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // Constitutional amendments (joint resolutions, HJR and SJR) pass both houses once, by two-thirds of the members, and
  // go to the voters at the next general election, held every November; never to the governor (Washington
  // Constitution, Art. XXIII, Sec. 1).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses, by two-thirds of their members",
  govReach: `<a href="https://governor.wa.gov/contacting-governor/contacting-governors-office/send-gov-ferguson-e-message" target="_blank" rel="noopener" data-contact="online|governor">Message the governor</a> · Olympia <a class="phone" href="tel:+13609024111" data-contact="call|governor">(360) 902-4111</a>`,

  // The Legislature's bill summary page, and the bill as introduced.
  billUrl: (p, session = DATA.session) => `https://app.leg.wa.gov/billsummary?BillNumber=${p.replace(/^\D+/, "")}&Year=${session}`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    const bien = `${DATA.session}-${String(DATA.session + 1).slice(2)}`;
    return b.vers.map((v) => `${link(STATE.billUrl(v.p), `${esc(v.p)}: status and history`)} · ${link(`https://lawfilesext.leg.wa.gov/biennium/${bien}/Htm/Bills/${v.p[0] === "H" ? "House" : "Senate"} ${v.p.includes("JR") ? "Joint Resolutions" : "Bills"}/${v.p.replace(/^\D+/, "")}.htm`, "text as introduced")}`).join("<br>");
  },
  // "What changed since it was introduced" (states/wa/version_diffs.py): the versions are the Legislature's ("S" the
  // substitute, "S2" the second, ".E" engrossed: amended on the floor, "PL" as passed by the Legislature).
  versionUrl(n) {
    return STATE.billUrl(n);
  },
  vdNames(n, v, d) {
    const sub = (v.match(/^S(\d?)/) || [])[1];
    const which = sub === undefined ? "" : ["Substitute", "Substitute", "Second substitute", "Third substitute", "Fourth substitute"][+sub || 0];
    const step = /PL$/.test(v) ? "As passed by the Legislature" : /E\d?$/.test(v) ? (which ? `${which}, amended on the floor` : "Amended on the floor") : which || v;
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten (${step.toLowerCase()}), ${fmtDate(d)}`,
      full: `Every version of ${n} on the Legislature's site`, step };
  },

  // Each year's session starts the second Monday of January (RCW 44.04.010): at most 105 days in the first year, 60 in
  // the second (Washington Constitution, Art. II, sec. 12). The biennium runs until the next one starts.
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + 7);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  adjourns(year) {
    const [y, m, d] = STATE.opens(year).split("-").map(Number), t = new Date(y, m - 1, d + (year % 2 ? 104 : 59));
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds(session) {
    const [y, m, d] = STATE.opens(session + 2).split("-").map(Number), t = new Date(y, m - 1, d - 1);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // Floor votes end when the second year's session adjourns (the page's default rule: no floor votes for three weeks).
  // The governor has 5 days, not counting Sundays, while the Legislature is in session; a bill delivered in the last five
  // days or after it adjourns gets 20 days, not counting Sundays, after adjournment (Art. III, sec. 12).
  govDeadline(iso) {
    if (!iso) return null;
    const y = +iso.slice(0, 4), end = STATE.adjourns(y);
    const plus = (from, n) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
      return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`; };
    const five = plus(iso, 5);
    // The twenty days run from the adjournment, whenever the bill arrived (a delivery after them is a special session's).
    const after = plus(end, 20);
    return five <= end || iso > after ? five : after;
  },
  dueLabel: () => "Governor's decision due (5 days, not counting Sundays, during the session; 20 after it ends)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // or 20 after the adjournment, not counting Sundays (Const. Art. III, sec. 12); each year's session length is fixed (Art.
  // II, sec. 12).
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = +t.slice(0, 4), s = DATA.session, a = STATE.adjourns(y);
    if (t > a && y >= s && y <= s + 1) {
      const due = STATE.govDeadline(a);
      if (t <= due) return `Once sent, the governor has until ${fmtDate(due)} to act`;
      if (y === s + 1) return "";
    }
    return "Once sent, the governor has 5 days, or 20 after adjournment, not counting Sundays";
  },
  passedBothGroup: ["Before the session ends", () => "Bills that pass both houses are signed by the Speaker and the Senate President, then delivered to the governor."],
  // A bill that passed its first house in the first year but not the second goes back to the first house at the end of
  // that session (dates.died: "By resolution, returned to Senate Rules Committee for third reading") and has to pass it
  // again: the panel's one-line summary.
  resetNote(b) {
    const D = b.dates, reset = D.died, H = { S: "Senate", A: "House" };
    // (A joined pair each house passed only its own copy of, b.stalledPair: the line under the road tells each copy's
    // passage and its reset, stalledNote(); one line, not two. 2026-12-06.)
    if (!reset || b.stalledPair) return "";
    const passes = { S: D.passSAll || [], A: D.passAAll || [] };
    const before = ["S", "A"].filter((h) => passes[h].some((d) => d < reset));
    if (!before.length) return "";
    const since = ["S", "A"].map((h) => [h, passes[h].filter((d) => d > reset)]).filter(([, ds]) => ds.length).sort((x, y) => (x[1][0] < y[1][0] ? -1 : 1));
    // (Every house whose vote lapsed has passed it again: nothing to explain, as New York's. 2026-12-11, the owner.)
    if (before.every((h) => since.some((x) => x[0] === h))) return "";
    const was = `Passed the ${before.map((h) => H[h]).join(" and the ")} in ${reset.slice(0, 4)}; when that year's session ended it went back to the ${H[b.nums[0][0] === "S" ? "S" : "A"]} to pass again`;
    if (!since.length) return `${was}, and it hasn't passed either house since.`;
    return `${was}. Since then it has passed ${since.map(([h, ds]) => `the ${H[h]}${before.includes(h) ? " again" : ""} on ${fmtDate(ds[0])}`).join(" and ")}.`;
  },
  // The history's line for that return (dates.died): the resolution sends every such bill back to its own house's Rules
  // Committee ("By resolution, returned to Senate Rules Committee for third reading"), not to the committee it came from.
  // short: for the bill's row.
  resetLine(b, short) {
    const reset = b.dates.died;
    if (!reset) return "";
    const where = `the ${b.nums[0][0] === "S" ? "Senate" : "House"} Rules Committee`;
    return short ? `back to ${where}` : `Returned to ${where} when the ${reset.slice(0, 4)} session ended (has to pass again)`;
  },
  passedBothNext: () => ({
    what: "it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "First the Speaker and the Senate President sign it. The governor can veto parts of it. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or speak up at the hearing" row (tracker.html's testifyRow()): the
  // Legislature's Committee Sign In, which lists each house's posted hearings (checked 2026-12-02: testify in person or
  // remotely, position only, written testimony; sign-in closes 1 hour before, written testimony 24 hours after). Only for
  // a public hearing on the bill (agenda kind "hearing", from the API's HearingTypeDescription: states/wa/fetch.py).
  testify: {
    head: (day) => `Or speak up at the ${day} hearing`,
    desc: "Sign in for or against it. Closes an hour before.",
    button: "Sign in",
    url: (b, v, meet) => meet.kind !== "hearing" ? null : `https://app.leg.wa.gov/csi/${/^Senate\b/.test(meet.committee) ? "Senate" : /^Joint\b/.test(meet.committee) ? "Joint" : "House"}`,
    closes: (w) => new Date(new Date(w).getTime() - 3600e3).toISOString(),
    tip: "You don't have to speak. Signing in for or against takes a minute and goes in the committee's record, with your name. You can also send written comments, or sign up to speak briefly, in person or by video. Sign-in closes an hour before the hearing.",
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingVotesLater: true,  // the committee votes at a later meeting than the hearing
  townWord: "City, town or county",
  addressLookup: true,
  findReps: "https://app.leg.wa.gov/districtfinder",
  oneNumber: true,
  diesAfterFloor: (y2) => `Unless lawmakers return for a special session, it dies when the biennium ends in January ${y2 + 1}.`,
  outOfTimeLine: "Died when the two-year session ended",

  // Bills a committee approves go to the Rules Committee, which decides which reach the floor; bills it won't move go
  // in its "X file".
  heldLabel: "Put in the Rules X file",
  heldTip: "The Rules Committee put it in its \"X file\": bills it doesn't plan to bring to the floor.",
  heldNote: "the Rules Committee put it in its \"X file\" of bills it doesn't plan to bring to the floor.",
  committeeNext: {
    "Rules": "the Rules Committee decides whether it gets a floor vote.",
  },
  chairAsks: {
    "Rules": ["schedule it for a floor vote", "keep it off the floor calendar"],
  },

  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end) return "";
    if (t > STATE.adjourns(y) && t < STATE.opens(y + 1))
      return `The Legislature finished its first session ${fmtDate(STATE.adjourns(y))}. Bills that didn't pass stay alive for the second session, which starts ${fmtDate(STATE.opens(y + 1))}.`;
    if (t > STATE.adjourns(y + 1))
      return `The Legislature finished its second session ${fmtDate(STATE.adjourns(y + 1))}. Bills that didn't pass both houses died; the next biennium starts ${fmtDate(STATE.opens(y + 2))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} biennium starts ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're prefiled. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y), o2 = STATE.opens(Y + 1), a2 = STATE.adjourns(Y + 1);
    return {
      leg: [["", o1, a1, "105-day session"], ["light", a1, o2, "Interim"], ["", o2, a2, "60-day session"], ["light", a2, STATE.sessionEnds(Y), "Interim"]],
      gov: [["light", o1, STATE.govDeadline(a1), "Acts on bills"], ["light", o2, STATE.govDeadline(a2), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MD(o1), "The first session starts; bills prefiled since December."],
        [a1, "down", LEG, MD(a1), "The 105-day session ends. Bills that didn't pass stay alive."],
        [o2, "up", LEG, MD(o2), "The second session starts where the first left off."],
        [a2, "down", LEG, MD(a2), "The 60-day session ends. Bills that didn't pass both houses die."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act during a session, and 20 days after it ends for bills that arrive at the end.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislature's list of members",
  openUntil: (s) => `the ${span(s)} biennium ends in January ${s + 2}`,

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
    "Waiting in a committee. A bill a committee approves goes next to the Rules Committee, which decides which bills reach the floor.",
    "The Rules Committee placed it on the calendar for a vote of the full House or Senate.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The Speaker and the Senate President sign it, then it goes to the governor.",
    "Delivered to the governor, who has five days (not counting Sundays) during a session, or 20 after it ends.",
    "Signed into law (or became law without the governor's signature), with a chapter number in the session laws.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of the members present in each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the two-year session ended.",
    "A committee approved it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This biennium is over. Bills that didn't become law have to be introduced again in the next one.",

  // Each Senate committee's House counterpart and the subject it's shown under (2025-26 names).
  commPairs: {
    "Ways & Means": ["Appropriations", "Budget and taxes"],
    "Early Learning & K-12 Education": ["Education", "Schools"],
    "Higher Education & Workforce Development": ["Postsecondary Education & Workforce", "Colleges and job training"],
    "Health & Long-Term Care": ["Health Care & Wellness", "Health"],
    "Human Services": ["Early Learning & Human Services", "Social services"],
    "Law & Justice": ["Civil Rights & Judiciary", "Courts and civil law"],
    "Labor & Commerce": ["Labor & Workplace Standards", "Labor"],
    "Environment, Energy & Technology": ["Environment & Energy", "Environment and energy"],
    "Business, Trade & Economic Development": ["Consumer Protection & Business", "Business"],
    "State Government, Tribal Affairs & Elections": ["State Government & Tribal Relations", "State government and elections"],
  },
  commNotes: {},
  moneyCommittees: { S: "Ways & Means", H: "Appropriations" },
  // The budget's calendar (tracker.html's fundStep(), 2026-12-02): the governor submits the budget "no later than the twentieth
  // day of December in the year preceding the session" (RCW 43.88.060, read 2026-12-02); each house passes its own, then the two settle the final one (each document's day, and which
  // budgets name a bill: states/wa/budget.py, states/wa/money.py).
  fundCal: {
    prepFrom: "09-01",
    govDue: (y) => `${y - 1}-12-20`,
    govWhen: "by December 20",
    final: "The two houses settle the final budget before the session ends.",
  },
  secondCommittee: "Bills that cost money also go to Appropriations (House) or Ways & Means (Senate); tax bills to Finance in the House. Then every bill goes to the Rules Committee, which decides which reach the floor.",
};
