// Ohio: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "oh",
  name: "Ohio",
  abbr: "OH",
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced|INTRODUCED|Informally passed|Conference managers|Removed from|Added as|Motion to|Reported - Re-referred|Line item veto receipt|line item veto receipt)/i,
  publicSite: "https://statebilltracker.org/oh/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 10 days: becomes law", tip: "Not counting Sundays." }],
  override: "Three-fifths can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (the 136th General Assembly).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // Constitutional amendments (joint resolutions, HJR and SJR) pass both houses once, by three-fifths of the members,
  // and go to the voters on a day the General Assembly picks, at least 90 days after filing, at a general or special
  // election; never to the governor (Ohio Constitution, Art. XVI, Sec. 1). Ohio holds elections every November, so no even-year rule.
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses, by three-fifths of their members",
  // The resolution names the election (it can be in May, August or November), so the page doesn't guess the date.
  ballotLine(b) {
    const d = [b.dates.passS, b.dates.passA].sort().pop() || "";
    return d && d.slice(0, 4) < isoToday().slice(0, 4)
      ? "It went to the voters at the election the resolution named; the result isn't shown here."
      : "Next: the voters, at the election the resolution names (in May, August or November).";
  },
  govReach: `<a href="https://governor.ohio.gov/" target="_blank" rel="noopener" data-contact="online|governor">Governor's website</a> · Columbus <a class="phone" href="tel:+16146444357" data-contact="call|governor">(614) 644-4357</a>`,

  // The Legislative Service Commission's API serves each bill's texts.
  // (A special session's bill, "HBXA1", has its own address, its version's `link`: /legislation/135-s1/hb1.)
  billUrl: (p, session = DATA.session) => (BILLS || []).flatMap((b) => b.vers).find((v) => v.p === p && v.link)?.link || `https://www.legislature.ohio.gov/legislation/${(session - 1753) / 2}/${p.toLowerCase()}`,
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    const ga = (DATA.session - 1753) / 2;
    return b.vers.map((v) => {
      const x = /^([A-Z]{2,})X([A-I])(\d+)$/.exec(v.p), api = x ? `${ga}_special_${x[2].charCodeAt(0) - 64}/legislation/${x[1]}${x[3]}` : `${ga}/legislation/${v.p}`;
      return `${link(STATE.billUrl(v.p), `${esc(SN(v.p))}: status and history`)} · ${link(`https://search-prod.lis.state.oh.us/api/v2/general_assembly_${api.toLowerCase()}/00_IN/html/`, "text as introduced")}`;
    }).join("<br>");
  },
  // Under "What it does", when it's from the Legislative Service Commission's analysis: the bill's Documents tab (each
  // version's analysis and fiscal note; the address from search results, 2026-11-30: legislature.ohio.gov answers
  // programs with 403, people follow it).
  summaryLink(b) {
    const v = b.vers[0], label = billTextOf(b)?.[baseNum(b.nums[0])]?.[5] || "";
    return v && /Legislative Service Commission/.test(label) ? { url: `${STATE.billUrl(v.p)}/documents`,
      text: "Every version's analysis and fiscal note, on legislature.ohio.gov" } : null;
  },

  // "What changed since it was introduced" (states/oh/version_diffs.py): a version is its place and the API's name for it,
  // "01_RH" (reported by a House committee), "02_PH" (passed by the House), "05_CR" (a conference committee's report).
  versionUrl: (n, v) => `https://search-prod.lis.state.oh.us/api/v2/general_assembly_${(DATA.session - 1753) / 2}/legislation/${n.toLowerCase()}/${v}/pdf/`,
  vdNames(n, v, d) {
    const [, how, h] = /_(R?R|R?P|A|C)(.)$/.exec(v) || [, "", ""];
    const house = h === "H" ? "House" : "Senate";
    const conf = how === "C" && h === "R", comm = /R$/.test(how);
    const step = conf ? "Conference committee’s version" : how === "C" ? "As both houses passed it"
      : comm ? `${house} committee’s version` : `As the ${house} passed it`;
    const where = conf ? "in the conference committee" : how === "C" ? "before both houses agreed"
      : comm ? `in a ${house} committee` : `on the ${house} floor`;
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten ${where}, ${fmtDate(d)}`,
      full: `${n} as it reads in this version`, step };
  },

  // A General Assembly convenes the first Monday of January of an odd year and sits until December 31 of the next. If that
  // Monday is a legal holiday (New Year's Day, or its Monday when it falls on a Sunday: R.C. 1.14), it convenes the next
  // day (Ohio Constitution, Art. II, sec. 8): January 3, 2023.
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + (t.getDay() <= 1 ? 1 : 0));
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => `${session + 1}-12-31`,
  // A full-time Legislature: it can vote until the General Assembly ends.
  floorVotesEnd: false,
  // The governor has 10 days, not counting Sundays, after a bill is presented; a bill not returned becomes law (Ohio
  // Constitution, Art. II, sec. 16).
  govDeadline(iso) {
    if (!iso) return null;
    const [a, b, c] = iso.split("-").map(Number), t = new Date(a, b - 1, c);
    let n = 10;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (10 days after it reached the governor, not counting Sundays)",

  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 10 days,
  // not counting Sundays (Const. Art. II, sec. 16).
  waitingLine: (live) => live ? "Once sent, the governor has 10 days, not counting Sundays" : "",
  passedBothGroup: ["Before the General Assembly ends", () => "Bills that pass both houses are signed by the presiding officers, then sent to the governor."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 10 days to sign or veto it.",
    term: "10 days",
    tip: "First the Speaker and the Senate President sign it. The governor can veto items in a spending bill. A bill the governor doesn't act on becomes law.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  townWord: "City, village or county",
  addressLookup: true,
  findReps: "https://www.legislature.ohio.gov/legislators/find-my-legislators",
  oneNumber: true,
  diesAfterFloor: () => "It died when the General Assembly ended.",
  outOfTimeLine: "Died when the General Assembly ended",

  // Each house's Rules and Reference Committee, chaired by the presiding officer, schedules floor votes.
  committeeNext: {
    "Rules and Reference": "the Rules and Reference Committee, which the leaders chair, decides whether it gets a floor vote.",
  },
  chairAsks: {
    "Rules and Reference": ["schedule it for a floor vote", "keep it off the floor calendar"],
  },

  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y)) return "";
    if (t.startsWith(String(y + 1)) && t.slice(5) >= "11-15")
      return `The ${(y - 1753) / 2}th General Assembly ends December 31, ${y + 1}; bills that haven't passed both houses by then die. The next one convenes in January.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${(raw.session - 1753) / 2}th General Assembly convenes ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 0,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.opens(Y), close = STATE.sessionEnds(Y);
    return {
      leg: [["", open, `${Y}-06-30`, "Budget year"], ["light", `${Y}-07-01`, `${Y}-12-31`, "Session continues"],
        ["", `${Y + 1}-01-01`, `${Y + 1}-06-30`, "Session"], ["light", `${Y + 1}-07-01`, close, "Election year: fewer sessions"]],
      gov: [["light", open, close, "10 days to act on each bill"]],
      events: [
        [open, "up", LEG, MD(open), "The General Assembly convenes."],
        [`${Y}-06-30`, "down", LEG, "June 30", "The two-year operating budget is due before the fiscal year starts July 1."],
        [(() => { const n = new Date(Y + 1, 10, 1); return `${Y + 1}-11-0${2 + ((1 - n.getDay() + 7) % 7)}`; })(), "up", LEG, "November", "Election; the lame-duck session follows."],
        [close, "down", LEG, MD(close), "The General Assembly ends. Bills that didn't pass both houses die."],
      ],
      note: "The governor has 10 days (not counting Sundays) to act on a bill.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the General Assembly's list of members",
  openUntil: (s) => `the General Assembly ends December 31, ${s + 1}`,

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
    "Waiting in a committee, which holds hearings and votes on whether to report it to the floor.",
    "A committee reported it, and it waits for the Rules and Reference Committee to schedule a vote of the full House or Senate.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. The presiding officers sign it, then it goes to the governor.",
    "Sent to the governor, who has 10 days (not counting Sundays) to sign or veto it.",
    "Signed into law, or became law without the governor's signature.",
    "Vetoed by the governor. Overriding a veto takes three-fifths of each house's members (60 in the House, 20 in the Senate).",
  ],
  pastStageTips: [
    "Never got out of committee before the General Assembly ended.",
    "A committee reported it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This General Assembly is over. Bills that didn't become law have to be introduced again in the next one.",

  commPairs: {},
  commNotes: {},
  moneyCommittees: { S: "Finance", H: "Finance" },
  secondCommittee: "Bills that spend money often go on to the Finance Committee; a committee can also send a bill to the Rules and Reference Committee, which schedules floor votes.",
  // The money step's funding asks for a bill in a Finance Committee (tracker.html's fundStep(), 2026-12-03; states/oh/money.py,
  // states/oh/NOTES.md "The money step"): one operating budget every two years, the first business of a new General
  // Assembly. The governor presents it "within four weeks after its organization early in January of every odd-numbered
  // year", or "as late as March 15" when a new governor takes office (LSC, A Guidebook for Ohio Legislators, Chapter 8); it's
  // introduced in the House (HB 96, February 11, 2025), heard by House Finance, passed by the House (April), then the
  // Senate (June), and settled by a conference committee by June 30 (DATA.moneyFacts.budget, from the bill's history).
  fundCal: {
    sameSession: true,
    oddYears: true,
    oneBill: true,
    govDue: (y) => DATA.moneyFacts?.budget?.[y]?.gov || `${y}-12-31`,
    govWhen: (y) => { const d = DATA.moneyFacts?.budget?.[y]?.gov; return d ? fmtDate(d).replace(/, \d{4}$/, "") : ""; },
    govLabel: "The governor's budget bill",
    prep: (y) => ({ note: `The governor's ${y} budget is due within four weeks after the General Assembly convenes in January, or by March 15 in a new governor's first year.`, rows: [
      { who: "gov", k: "f:gov", ask: ["include it in the governor's budget", "keep it out of the governor's budget"], role: "Writes the budget the General Assembly starts from." },
    ] }),
    houses: {
      note: "The House Finance Committee holds hearings on it and writes the House's version; the House passes it in April, then the Senate takes it up.",
      houses: ["H"],
      reps: ["help get it into the House's budget", "help keep it out of the House's budget"],
      chair: ["include it in the House's budget", "leave it out of the House's budget"],
      role: () => "Chairs the House Finance Committee, which writes the House's budget.",
    },
    final: "A conference committee of the two houses settles the final budget by June 30, when the fiscal year ends.",
  },
};
