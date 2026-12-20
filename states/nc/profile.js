// North Carolina: the page's settings and rules that are particular to this state. build_data.py puts this file into
// every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "nc",
  name: "North Carolina",
  abbr: "NC",
  // Steps that aren't news on a watchlist card.
  // Steps that aren't news on a watchlist card.
  routine: /^(Filed|Passed 1st Reading|Withdrawn From Com|Withdrawn From Cal|Regular Message|Special Message|Engrossed|Ordered Engrossed|Cal Pursuant|Serial Referral|Amend Tabled|Amend Failed|Added to Calendar|Placed On Cal|Placed on Today)/i,
  publicSite: "https://statebilltracker.org/nc/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 10 days: becomes law", tip: "30 days from the adjournment if the General Assembly adjourns sine die or for more than 30 days. Local bills don't go to the governor." }],
  override: { t: "Three-fifths can override", tip: "Three-fifths of the members present and voting in each house." },
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26.
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  govReach: `<a href="https://governor.nc.gov/contact/contact-governor-stein" target="_blank" rel="noopener" data-contact="online|governor">Email the governor</a> · Raleigh <a class="phone" href="tel:+19198142000" data-contact="call|governor">(919) 814-2000</a>`,
  // Constitutional amendments are bills that pass both houses by three-fifths and go to the voters at the election the
  // act names; the governor can't veto them (North Carolina Constitution, Art. XIII, sec. 4).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "three-fifths of each house's members",
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || "";
    return d && d.slice(0, 4) < isoToday().slice(0, 4)
      ? "It went to the voters at the election the act named; the result isn't shown here."
      : "Next: the voters, at the election the act names (usually the next general election).";
  },
  // A law's number: "Session Law 2025-13".
  lawWord: "Session Law",

  // The General Assembly's bill page (history, versions, votes, summaries).
  billUrl: (p, session = DATA.session) => `https://www.ncleg.gov/BillLookUp/${session}/${p}`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(SN(v.p))}: history, text, votes and summary`)).join("<br>");
  },
  // "What changed since it was introduced" (states/nc/version_diffs.py): an edition's code is its number in the file's
  // name and how it came to be ("3SC": the Senate committee's substitute, "4SF": amended on the Senate floor, "5R": as
  // both houses passed it, "5RC": the same, from a conference report). Its text is a PDF on ncleg.gov.
  versionUrl(n, v) {
    return `https://www.ncleg.gov/Sessions/${DATA.session}/Bills/${n[0] === "S" ? "Senate" : "House"}/PDF/${n}v${parseInt(v, 10)}.pdf`;
  },
  vdNames(n, v, d) {
    const [, num, how] = /^(\d+)(.*)$/.exec(v) || [, v, ""];
    const house = how[0] === "S" ? "Senate" : "House";
    const step = how === "RC" ? "Conference committee’s version" : how === "R" ? "As both houses passed it"
      : how[1] === "C" ? `${house} committee’s version` : how[1] === "F" ? `Amended on the ${house} floor` : `Edition ${num}`;
    const where = how === "RC" ? "in the conference committee" : how[1] === "C" ? `in a ${house} committee`
      : how[1] === "F" ? `on the ${house} floor` : "";
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten${where ? ` ${where}` : ""}, ${fmtDate(d)}`,
      full: `${n} as it reads in this version`, step };
  },
  // Under "What it does", when it's the staff's summary: the bill's Summaries page, every summary the Legislative Analysis
  // Division wrote (each version, committee substitutes, the session law); states/nc/fetch.py reads the same page.
  summaryLink(b) {
    const v = b.vers[0], label = billTextOf(b)?.[baseNum(b.nums[0])]?.[5] || "";
    return v && !v.link && /^From the .*Division.s summar/.test(label) ? { url: `https://www.ncleg.gov/Legislation/Bills/Summaries/${DATA.session}/${v.p}`,
      text: "Every version's summary, on ncleg.gov" } : null;
  },

  // A two-year session: the long session convenes in January of the odd year, the short session in the spring of the
  // even year; the General Assembly can reconvene through the end of the second year.
  // The long session convenes "the second Wednesday in January next after their election" (G.S. 120-11.1).
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 7);  // the second Wednesday
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => `${session + 1}-12-31`,
  floorVotesEnd: false,
  // "If any bill shall not be returned by the Governor within 10 days after it shall have been presented to him, the
  // same shall be a law ... unless the General Assembly shall have adjourned: (a) For more than 30 days jointly ...; or
  // (b) Sine die in which case it shall become a law unless, within 30 days after such adjournment, it is returned by
  // the Governor with objections" (Art. II, sec. 22(7)). Ten calendar days; when they run past the session's end, the
  // governor has 30 days from that adjournment. (Adjournments of more than 30 days within the session count too; they
  // aren't known here.) Local bills, constitutional amendments and redistricting acts don't go to the governor.
  govDeadline(iso, b, special) {
    if (!iso) return null;
    const ymd = (t) => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    const [a, m, c] = iso.split("-").map(Number);
    // (An extra session adjourns sine die within days: 30 days, counted from the presentment.)
    if (special) return ymd(new Date(a, m - 1, c + 30));
    const t = new Date(a, m - 1, c + 10);
    const end = STATE.sessionEnds(a % 2 ? a : a - 1);
    if (ymd(t) <= end) return ymd(t);
    const [x, y, z] = end.split("-").map(Number);
    return ymd(new Date(x, y - 1, z + 30));
  },
  dueLabel: () => "Governor's decision due (10 days during the session, 30 after it adjourns sine die or for more than 30 days)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 10 days,
  // or 30 after an adjournment sine die or of more than 30 days (Const. Art. II, sec. 22(7)). Local bills don't go to the
  // governor.
  waitingLine: (live) => live ? "Once sent, the governor has 10 days (30 if the General Assembly has adjourned)" : "",
  passedBothGroup: ["By the end of the session", () => "Bills that pass both houses are ratified by the presiding officers; public bills then go to the governor, while local bills become law at once."],
  passedBothNext: () => ({
    what: "the presiding officers sign it, and it goes to the governor, who can sign or veto it.",
    term: "sign or veto it",
    tip: "A bill the governor doesn't act on becomes law. A local bill doesn't go to the governor: it becomes law when the presiding officers sign it (ratify it).",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, town or county",
  addressLookup: true,
  findReps: "https://www.ncleg.gov/FindYourLegislators",
  oneNumber: true,
  diesAfterFloor: () => "It died when the two-year session ended.",
  outOfTimeLine: "Died when the session ended",

  // Every Senate bill is first sent to the Senate Rules Committee, which decides whether it goes to a committee.
  gates: { S: "Rules" },
  committeeNext: {
    "Rules": "the Rules Committee decides whether it goes on to a committee or the floor.",
  },
  chairAsks: {
    "Rules": ["send it on for a hearing or a vote", "keep it in the Rules Committee"],
  },
  sessionNotice: () => "",
  upcomingNotice: (raw, cur) => `The ${span(raw.session)} session convenes ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, open = STATE.opens(Y), close = STATE.sessionEnds(Y);
    return {
      leg: [["", open, `${Y}-07-31`, "Long session"], ["light", `${Y}-08-01`, `${Y + 1}-04-20`, "Reconvenes as needed"],
        ["", `${Y + 1}-04-21`, `${Y + 1}-07-31`, "Short session"], ["light", `${Y + 1}-08-01`, close, "Reconvenes as needed"]],
      gov: [["light", open, close, "10 days to act on each public bill"]],
      events: [
        [open, "up", LEG, MD(open), "The long session convenes."],
        [`${Y}-05-01`, "down", LEG, "Spring", "Crossover: most bills must have passed one house to stay alive."],
        [`${Y}-07-01`, "down", LEG, "July 1", "The fiscal year starts. The two-year budget is due by June 15; without one, spending goes on at the last year's level."],
        [close, "down", LEG, MD(close), "The two-year session ends. Bills that didn't become law die."],
      ],
      note: "The governor has 10 days to act while the General Assembly is in session, and 30 days after it adjourns sine die or for more than 30 days.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the General Assembly's member lists",
  openUntil: (s) => `the two-year session ends in ${s + 1}`,

  commIntro: [
    ["Senate bills start in the Rules Committee.", "Every Senate bill is first sent to the Senate Rules Committee, which decides whether it goes on to a committee on its subject."],
    ["Bills often go to several committees.", "A referral like \"Judiciary, if favorable, Rules\" sends a bill to one committee after another; Appropriations and Finance see bills with a cost."],
    ["Local bills are different.", "Bills for fewer than 15 counties pass with the support of that area's legislators and become law when ratified, without the governor."],
  ],
  stageText: {
    live: {
      pipe: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      long: ["In committee", "Awaiting a floor vote", "Passed one house", "Passed both houses", "On the governor's desk", "Became law", "Vetoed"],
      chart: ["In committee", "Awaiting floor vote", "Passed one house", "Passed both", "Governor's desk", "Law", "Vetoed"],
    },
    final: {
      pipe: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died awaiting a floor vote", "Passed one house only", "Passed both houses", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died awaiting vote", "Passed one house", "Passed both", "Sent, no action", "Law", "Vetoed"],
    },
  },
  stageTips: [
    "Waiting in a committee. Senate bills start in the Rules Committee, which decides whether they go on.",
    "A committee reported it favorably, and it waits for the calendar and the second and third readings.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses and ratified. A public bill goes to the governor; a local bill is already law.",
    "Presented to the governor, who has 10 days (30 after an adjournment sine die or of more than 30 days) to sign or veto it.",
    "Became law (a Session Law): signed, ratified as a local bill, passed over a veto, or not acted on.",
    "Vetoed by the governor. Overriding a veto takes three-fifths of the members present and voting in each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee reported it, but it never passed the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in the next one.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Appropriations/Base Budget", H: "Appropriations" },
  secondCommittee: "Bills with a cost go on to Appropriations or Finance.",
  // The money step's funding asks for a bill bound for Appropriations (tracker.html's fundStep(), 2026-12-03;
  // states/nc/money.py, states/nc/NOTES.md "The money step"). The governor presents the budget on a day the General Assembly
  // sets by joint resolution (G.S. 143C-3-5(a)): a two-year budget in odd years, changes to its second year in even years
  // (the releases: March 15, 2023; April 24, 2024; March 19, 2025; April 21, 2026). One house passes its version, then the
  // other (the House first in 2023, the Senate in 2025), and a conference committee settles it; by law it's due June 15 in
  // odd years and June 30 in even years, and without one spending continues at the prior year's level (G.S. 143C-5-4). The
  // houses' and the final days come from the Appropriations Acts' histories (DATA.moneyFacts.budget). A budget proposed
  // after this session ends (December 31 of the even year) is the next General Assembly's (`withinSession`).
  fundCal: {
    withinSession: true,
    released: { 2023: "2023-03-15", 2024: "2024-04-24", 2025: "2025-03-19", 2026: "2026-04-21" },
    govDue: (y) => STATE.fundCal.released[y] || `${y}-${y % 2 ? "03-15" : "04-20"}`,
    govWhen: (y) => (STATE.fundCal.released[y] ? fmtDate(STATE.fundCal.released[y]).replace(/, \d{4}$/, "") : "in the spring, on a day the General Assembly sets"),
    houses: {
      note: (y) => (y % 2 ? "Each house passes its own version of the two-year budget, one after the other; a conference committee settles it. By law it's due June 15."
        : "In the short session the two houses change the second year of the two-year budget; by law the changes are due June 30."),
    },
    final: (y) => {
      const past = Object.entries(DATA.moneyFacts?.budget || {}).filter(([k, f]) => +k <= y && f.final && f.final < isoToday()).slice(-2).map(([, f]) => fmtDate(f.final));
      return `A conference committee settles the final budget; without one, spending continues at the last year's level.${past.length ? ` The last ${past.length > 1 ? "two passed" : "one passed"} ${past.join(" and ")}.` : ""}`;
    },
  },
};
