// North Dakota: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "nd",
  name: "North Dakota",
  abbr: "ND",
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced|Received from the|Amendments adopted|An amendment|The (?:House|Senate) vote:|The .* Committee (?:recommended|reported|was divided)|Laid over|Conference committee appointed|Signed by the (?:President|Speaker)|The emergency clause|Part [A-Z] |The question was divided|The amendment was divided|The (?:House|Senate) took (?:it back|up the governor's veto)|A motion to reconsider failed|Placed on the calendar|Read the first time|Filed with the Secretary of State)/,
  publicSite: "https://statebilltracker.org/nd/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 3 days: becomes law", tip: "3 legislative days; once the session has adjourned, 15 weekdays after the bill arrives." }],
  override: { t: "Two-thirds can override", tip: "Two-thirds of each house's members." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (the 69th Legislative Assembly; its regular session met in 2025).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  assembly: (s) => 69 + (s - 2025) / 2,
  govReach: `<a href="https://www.governor.nd.gov/contact-us" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Bismarck <a class="phone" href="tel:+17013282200" data-contact="call|governor">(701) 328-2200</a>`,
  // Laws are chapters of the Session Laws, numbered from 1 each assembly ("Chapter 47").
  lawWord: "Chapter",
  // Concurrent resolutions proposing amendments to the Constitution of North Dakota pass each house once, by a majority of
  // its members, then go to the voters (Art. IV, sec. 16); never to the governor.
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members",
  ballotEvenYears: true,
  // The resolution names the statewide election (a June primary or the November general election); this says which year.
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || "";
    const y = +d.slice(0, 4) + (+d.slice(0, 4) % 2 ? 1 : 0);
    return isoToday() > `${y}-11-10` ? `It went to the voters by November ${y}; the result isn't shown here.` : `Next: the voters, at the statewide election the resolution names (by November ${y}).`;
  },

  // The Legislature's bill page: /assembly/69-2025/regular/bill-overview/bo1012.html (special sessions' bills carry their
  // own address, "link", from convert.py).
  billUrl: (p, session = DATA.session) => `https://ndlegis.gov/assembly/${STATE.assembly(session)}-${session}/regular/bill-overview/bo${p.replace(/^\D+/, "")}.html`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: versions, hearings, testimony and votes`)).join("<br>");
  },

  // The regular session meets only in the assembly's first year, from the first Tuesday after the first Monday of January,
  // for at most 80 legislative days (to late April or early May). `dated` holds each session's last floor day (add each
  // new one). The Legislative Management or the governor can call special sessions in between.
  opened: { 2019: "2019-01-03" },
  // Special sessions' days (add each new one): the 69th Assembly's two, January and September 2026.
  specialSittings: [["2026-01-21", "2026-01-23"], ["2026-09-02", "2026-09-04"]],
  // (2027: day 80 in the Legislative Council's "2027 Legislative Deadlines", April 30; replace it with the actual last day.)
  dated: { 2023: "2023-04-29", 2025: "2025-05-02", 2027: "2027-04-30" },
  opens(year) {
    if (STATE.opened[year]) return STATE.opened[year];
    // (The first Tuesday after January 3, Const. Art. IV, sec. 7: January 9 in 2029, not the 2nd.)
    const t = new Date(year, 0, 4); t.setDate(4 + ((2 - t.getDay() + 7) % 7));
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  adjourns: (year) => STATE.dated[year] || STATE.plusDays(STATE.opens(year), 116),
  sessionEnds: (session) => STATE.adjourns(session),
  // Bills that didn't pass die when the regular session adjourns; nothing waits for a second year.
  floorVotesEnd: false,
  // The governor has 3 legislative days after a bill is delivered while the Legislative Assembly is in session (taken as
  // weekdays, its usual week), and 15 days, not counting Saturdays and Sundays, after delivery when it isn't (Constitution,
  // Art. V, sec. 9; holidays count). A bill whose 3 days outrun the adjournment gets the 15 days, as the Legislative
  // Council's newsletter counts bills after adjournment ("15 days from the date of delivery"). Bills reach the governor a
  // day or two after they pass.
  govDeadline(iso) {
    if (!iso) return null;
    const weekdays = (from, n) => { const [a, b, c] = from.split("-").map(Number), t = new Date(a, b - 1, c);
      while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() % 6) n--; }
      return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`; };
    const a = +iso.slice(0, 4), end = STATE.adjourns(a % 2 ? a : a - 1), three = weekdays(iso, 3);
    // (A special session is in session too: 3 legislative days while it sits. ndlegis.gov's special-session pages.)
    const sitting = STATE.specialSittings.find(([s, e]) => iso >= s && iso <= e);
    if (sitting) return three <= sitting[1] ? three : weekdays(iso, 15);
    return iso <= end && three <= end ? three : weekdays(iso, 15);
  },
  dueLabel: () => "Governor's decision due (3 legislative days during the session; 15 weekdays after it adjourns)",

  passedBothBy: (session) => STATE.govDeadline(STATE.adjourns(session)),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 3
  // legislative days, or 15 days, not counting Saturdays and Sundays, once the session has adjourned (Const. Art. V, sec. 9).
  waitingLine: (live) => live ? "Once sent, the governor has 3 legislative days, or 15 weekdays after adjournment" : "",
  passedBothGroup: ["Waiting to go to the governor", () => "Bills that pass both houses are signed by the Speaker and the Senate's presiding officer and sent to the governor, usually within a few days."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 3 legislative days to sign or veto it.",
    term: "3 legislative days",
    tip: "15 weekdays once the session has adjourned. First the Speaker and the Senate's presiding officer sign it. The governor can veto items in a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingsAll: "Every bill gets one.",
  townWord: "City, community or county",
  addressLookup: true,
  findReps: "https://openstates.org/find_your_legislator/",
  oneNumber: true,
  diesAfterFloor: () => "Bills that didn't pass died when the session adjourned; a special session takes up only the bills it was called for.",
  outOfTimeLine: "Died when the session ended",
  // A withdrawn bill ends there (the sponsor's request, or the house taking it back from the committee to withdraw it).
  heldAction: "Withdrawn from further consideration",
  heldLabel: "Withdrawn",
  heldTip: "Withdrawn from further consideration, usually at the sponsor's request. That ends the bill.",
  heldNote: "withdrawn from further consideration, usually at the sponsor's request, before a committee reported it.",
  // Every committee report goes to the floor, "do not pass" too, so the bills that die mostly fail there: the Statistics
  // charts say so instead of "died in committee" and "died awaiting a floor vote".
  oddsExits: ["Not recommended; died", "Recommended; failed"],
  fateLabels: { committee: "Withdrawn", floor: "Failed on the floor" },
  // A bill voted down on the floor is dead at once, unless the house reconsiders the vote (usually the next day); a withdrawn
  // bill too. What the page says about it, instead of what comes next.
  endedNote(b) {
    const acts = b.vers.flatMap((v) => v.actions), texts = acts.map(([, t]) => t);
    const w = texts.lastIndexOf("Withdrawn from further consideration");
    if (w >= 0 && b.stage === 0) return { status: "Withdrawn", when: `Withdrawn ${fmtDate(acts[w][0])}.`, tail: "That ends it for this session." };
    const i = texts.findLastIndex((t) => /^Failed to pass the (House|Senate)/.test(t));
    if (i < 0 || texts.slice(i + 1).some((t) => /^PASSED |^The (House|Senate) voted to reconsider/.test(t))) return null;
    const h = texts[i].match(/the (House|Senate)/)[1];
    return {
      status: b.stage === 2 && b.passedIn !== h ? `Passed the ${b.passedIn}; voted down in the ${h}` : `Voted down in the ${h}`,
      when: `${texts[i].replace(/,.*$/, "")} on ${fmtDate(acts[i][0])}.`,
      tail: "That ends it, unless the house reconsiders the vote.",
    };
  },

  committeeNext: {},
  chairAsks: {},

  // The note above the bill list between sessions (empty while the Legislative Assembly meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, end = STATE.adjourns(y);
    if (t > end && t < STATE.opens(y + 2))
      return `The ${y} session ended ${fmtDate(end)}. Bills that didn't pass both houses died; special sessions take up only the bills they're called for. The next regular session opens ${fmtDate(STATE.opens(y + 2))}, and bills are filed from December.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} Legislative Assembly's session opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're prefiled. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar: one regular session, in the first year.
  calendarDays: 20,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y);
    return {
      leg: [["", o1, a1, "80-day session"], ["light", a1, `${Y + 1}-12-31`, "Interim (no regular session)"]],
      gov: [["light", o1, STATE.govDeadline(a1), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MD(o1), "The session opens; most bills must be filed in its first weeks."],
        [a1, "down", LEG, MD(a1), "The session adjourns. Bills that didn't pass both houses die."],
        [`${Y}-07-01`, "down", LEG, "July 1", "The two-year budget starts."],
        [`${Y}-08-01`, "down", LEG, "August 1", "Most new laws take effect."],
        [`${Y + 1}-12-01`, "up", LEG, "December", "The next assembly's organizational session; bills are prefiled."],
      ],
      note: "The governor has 3 legislative days to act during the session, and 15 weekdays for bills that arrive at the end or after it.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the Legislative Assembly's member list",
  openUntil: (s) => `the ${s} session adjourns`,

  commIntro: [
    ["Every bill gets a hearing and a vote.", "North Dakota's committees can't hold a bill: each one is heard, and the committee reports it to the floor with a recommendation, \"do pass\" or \"do not pass\" (with or without amendments)."],
    ["Then the full house votes on it.", "Bills that spend money usually go on to the Appropriations Committee before the floor vote. A bill the house votes down is dead, unless it reconsiders the vote."],
  ],
  // The current assembly's page between sessions (most of its two years) reads like a finished session's: every bill
  // still at the first stages was withdrawn or voted down.
  between() {
    const t = new Date().toISOString().slice(0, 10), y = +t.slice(0, 4), s = y % 2 ? y : y - 1;
    return t > STATE.adjourns(s) && t < STATE.opens(s + 2);
  },
  stageWords: {
    pipe: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
    long: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
    chart: ["In committee", "Awaiting floor vote", "Passed one house", "Passed both", "Governor's desk", "Became law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.between() ? STATE.stageText.final : STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Prefiled", ...v.slice(1)]])); },
    final: {
      pipe: ["Withdrawn", "Failed on the floor", "Passed one house only", "Passed both houses", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Withdrawn", "Failed on the floor", "Passed one house only", "Passed both houses", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Withdrawn", "Failed on floor", "Passed one house", "Passed both", "Sent, no action", "Became law", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which holds a hearing and then reports it to the floor, recommending \"do pass\" or \"do not pass\". Committees can't hold bills.",
    "Reported by its committee, with either recommendation. Every bill gets a vote of the full house; one that fails is dead unless the vote is reconsidered.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The Speaker and the Senate's presiding officer sign it, and it goes to the governor.",
    "Sent to the governor, who has 3 legislative days during the session, or 15 weekdays after it adjourns.",
    "Signed into law, or became law without the governor's signature or over a veto: a chapter of the Session Laws.",
    "Vetoed by the governor. Overriding takes two-thirds of each house's members.",
  ],
  pastStageTips: [
    "Withdrawn before its committee reported it.",
    "Voted down by the house where it started (most had a \"do not pass\" recommendation from the committee).",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in a later session.",

  // Both houses' committees mostly share names; where they differ, the Senate's -> [the House's, the subject].
  commPairs: {
    "Agriculture and Veterans Affairs": ["Agriculture", "Agriculture"],
    "Industry and Business": ["Industry, Business and Labor", "Business"],
    "State and Local Government": ["Political Subdivisions", "Local government"],
    "Workforce Development": ["Government and Veterans Affairs", "Workforce and government"],
  },
  commNotes: {
    "State and Local Government": "The Senate's State and Local Government Committee also takes state agencies and elections; in the House, Government and Veterans Affairs does.",
    "Workforce Development": "The Senate's Workforce Development Committee takes labor bills; in the House, Industry, Business and Labor does. Veterans' bills go to Agriculture and Veterans Affairs in the Senate and Government and Veterans Affairs in the House.",
  },
  moneyCommittees: { S: "Appropriations", H: "Appropriations" },
  secondCommittee: "Bills that spend money usually go on to the Appropriations Committee after their policy committee.",
};
