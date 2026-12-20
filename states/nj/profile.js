// New Jersey: the page's settings and rules that are particular to this state. build_data.py puts
// this file into every page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "nj",
  name: "New Jersey",
  // The public site, and the Worker that keeps published watchlists (none yet for New Jersey).
  publicSite: "https://statebilltracker.org/nj/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", A: "Assembly" },
  // "Find your legislators": a town, or an address (the public site; the Census geocoder gives the district).
  addressLookup: true,
  // The bill panel's "Or email the committee" row (tracker.html's testifyRow()): the committee aide's address from
  // COMMITTEE.TXT (convert.py's agendas(): {email} on the meeting). Facts from the Legislature's FAQ ("I would like to
  // testify"; 2026-12-03): written testimony may go to the committee aide electronically; testimony "is a public record
  // and may be posted on the Legislature's website". No deadline stated. A meeting whose online Register to Testify form
  // is open (fetch.py's registrations(), {reg} on the meeting; 2026-12-03, the owner: "yes") links that form instead: name,
  // email, phone, the bill, in favor or opposed, and whether you wish to testify; no account.
  testify: {
    head: (day, meet) => (meet.reg ? `Or sign up for the ${day} meeting` : `Or email the committee before the ${day} meeting`),
    desc: (meet) => (meet.reg ? "Register for or against it, and say whether you want to speak." : "Send written testimony to the committee."),
    button: (meet) => (meet.reg ? "Register" : "Email"),
    url: (b, v, meet) => meet.reg || (meet.email ? `mailto:${meet.email}?subject=${encodeURIComponent(`Testimony on ${v.p}`)}` : null),
    tip: (meet) => (meet.reg
      ? "You don't have to speak. The Legislature's form takes your name, email and phone, and whether you're in favor or opposed; then choose whether to testify. Writing to the chair or your legislators, above, is separate and still worth doing."
      : "You don't have to speak. Say whether you support or oppose it and why, in a few sentences. Testimony is a public record and may be posted online. Writing to the chair or your legislators, above, is separate and still worth doing."),
  },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "twins",
  unsigned: [{ law: "Not signed in 45 days: becomes law" }, { dies: "Not signed a week after the session: dies (pocket veto)", term: "pocket veto", tip: "Bills passed in the session's last 10 days have until a week after it ends. One left unsigned dies, with no veto to override." }],
  // A pocket veto's bill panel says why there's no veto message (tracker.html's pocketNote(); only where the
  // bill's history says "pocket veto"; "Pocket veto" is explained by the unsigned line's tip above).
  pocketVeto: "Pocket veto: the governor didn't sign it within a week after the session ended, so no message was issued.",
  override: { t: "Two-thirds can override", tip: "27 senators and 54 Assembly members." },
  // How a session is written: 2026–27.
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // The governor's office, wherever it's the one to contact.
  govReach: `<a href="https://www.nj.gov/governor/" target="_blank" rel="noopener" data-contact="online|governor">Governor's website</a> · <a class="phone" href="tel:+16092926000" data-contact="call|governor">(609) 292-6000</a>`,
  // Constitutional amendments (concurrent resolutions, ACR and SCR) never go to the governor. Passed by three-fifths of
  // all members of each house (24 senators and 48 Assembly members), one goes to the voters at the next general
  // election; passed by a smaller majority, it has to pass both houses again, by a majority of all members, in the next
  // legislative year (NJ Constitution, Art. IX, para. 1).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses by three-fifths of all members, or by a majority two years running",
  amendmentFinal(b) {
    const d = b.dates, last = [d.passS, d.passA].sort().pop() || "";
    if (!d.passS || !d.passA) return false;
    const floor = (h, day) => b.votes.filter((v) => v.kind === "F" && v.house === h && v.date === day && v.yes > v.no);
    const s = floor("S", d.passS), a = floor("A", d.passA);
    // Without a recorded vote, count it as three-fifths (nearly all that pass do).
    if ((!s.length || s.some((v) => v.yes >= 24)) && (!a.length || a.some((v) => v.yes >= 48))) return true;
    // A second passage by a majority: both houses passed it the year before, as this resolution or (a new session's
    // first year) as the last session's.
    const y = +last.slice(0, 4), before = (all) => all.some((x) => x.startsWith(String(y - 1)));
    if (before(d.passSAll) && before(d.passAAll)) return true;
    return y === DATA.session && b.earlier.some((e) => e[0] === DATA.session - 2 && e[2] >= 3);
  },
  amendmentAgain(b) {
    const y = +([b.dates.passS, b.dates.passA].sort().pop() || String(DATA.session)).slice(0, 4);
    return `Next: it passed with less than three-fifths, so both houses have to pass it again, by a majority of all members, in ${y + 1}; then it goes to the voters.`;
  },

  billUrl(p, session = DATA.session) {
    return `https://www.njleg.gov/bill-search/${session}/${p}`;
  },
  textLinks(b) {
    // The Legislature's bill page has each version's text and statements.
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `${esc(v.p)} on the Legislature's site: text and statements`)).join("<br>");
  },
  // "What changed since it was introduced" (states/nj/version_diffs.py): "R2.SF" is the second reprint, with the Senate's
  // floor amendments; "R1.A" the first, an Assembly committee's; "U1.S" a Senate committee substitute.
  versionUrl(n) {
    return STATE.billUrl(n);
  },
  vdNames(n, v, d) {
    const [doc, by = ""] = v.split(".");
    const house = by[0] === "S" ? "Senate" : by[0] === "A" ? "Assembly" : "";
    const step = doc[0] === "U" ? (house ? `${house} committee substitute` : "Committee substitute")
      : by.endsWith("F") ? `Amended on the ${house} floor` : house ? `Amended in a ${house} committee` : "Amended";
    const where = doc[0] === "U" ? `by a ${house ? `${house} ` : ""}committee substitute` : by.endsWith("F") ? `on the ${house} floor` : `in a ${house ? `${house} ` : ""}committee`;
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten ${where}, ${fmtDate(d)}`,
      full: `Every version of ${n} on the Legislature's site`, step };
  },

  // A two-year session ends the second Tuesday of January after its second year (YYYY-MM-DD).
  sessionEnds(session) {
    const jan1 = new Date(session + 2, 0, 1).getDay();
    return `${session + 2}-01-${String(1 + ((9 - jan1) % 7) + 7).padStart(2, "0")}`;
  },
  // The governor has 45 days after a bill is presented (NJ Constitution, Art. V, sec. I, para. 14).
  // The data has no presentation date, so this counts from the day it passed both houses. A bill passed
  // 45 to 10 days before the session ends has to be returned by the day before it ends (noon), or it
  // becomes law (para. 14(c)(2)); one passed in the last 10 days has until the seventh day after, or the
  // bill dies (a pocket veto, para. 14(c)(3)).
  govDeadline(iso, session) {
    if (!iso) return null;
    const ymd = (dt) => `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
    const [y, m, d] = iso.split("-").map(Number);
    const [ey, em, ed] = STATE.sessionEnds(session).split("-").map(Number);
    const left = Math.round((new Date(ey, em - 1, ed) - new Date(y, m - 1, d)) / 864e5);
    return ymd(left < 10 ? new Date(ey, em - 1, ed + 7) : left <= 45 ? new Date(ey, em - 1, ed - 1) : new Date(y, m - 1, d + 45));
  },

  // Bills that passed both houses go straight to the governor; any others die when the session ends.
  passedBothBy: (session) => STATE.sessionEnds(session),
  // The line under "Passed both houses", in the stage list and (with the bill) in its row. Most bills
  // here were sent back with the governor's changes (a conditional veto).
  passedBothNote: (live, b) => !live ? "Never sent to the governor"
    : !b ? ""
    : b.vers.some((v) => v.actions.some(([, t]) => t === "CONDITIONALLY VETOED")) ? "Sent back with the governor's changes" : "Not yet sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has
  // 45 days, and less for bills passed near the end of the two-year session (Const. Art. V, sec. I, para. 14).
  waitingLine: (live) => live ? `Once sent, the governor has 45 days; the session ends ${fmtDate(STATE.sessionEnds(DATA.session))}` : "",
  passedBothGroup: ["By the end of the session", () => "These go to the governor once they pass both houses. Any still waiting die when the two-year session ends in January."],

  // The governor's deadline in a bill's key dates (from govDeadline()).
  dueLabel: () => "Governor's decision due (estimated: 45 days after it passed both houses, or by the session's end)",
  // Wording on the Weigh in and Statistics tabs. "Passed both houses" here means sent back with the
  // governor's changes (bills that pass both houses go straight to the governor).
  waitingHead: "Sent back with the governor's changes",
  govYearsNote: "",
  partySource: "Party from each session's list of legislators",
  openUntil: (s) => `the session ends in January ${s + 2}`,
  // What happens to a bill that passed both houses: the line under "Next:", and the asks (support, oppose).
  // A bill sent back with the governor's changes needs both houses to accept them, one after the other:
  // the house it's been delivered to since votes now.
  passedBothNext(b) {
    const acts = b.vers.flatMap((v) => v.actions).sort((x, y) => (x[0] < y[0] ? -1 : 1));
    const cv = acts.map(([, t]) => t).lastIndexOf("CONDITIONALLY VETOED");
    if (cv < 0) return {
      what: "it goes to the governor, who has 45 days to sign or veto it.",
      term: "45 days",
      tip: "The governor can also send it back with changes (a conditional veto).",
      gov: ["sign it", "veto it"],
      reps: ["urge the governor to sign it", "urge the governor to veto it"],
    };
    const after = acts.slice(cv).map(([, t]) => t);
    const now = [...after].reverse().find((t) => t.startsWith("DELIVERED TO "))?.endsWith("ASSEMBLY") ? "A" : "S";
    const other = now === "S" ? "A" : "S", done = after.some((t) => t === `REPASSED ${STATE.houses[other].toUpperCase()}`);
    return {
      what: done ? `the ${STATE.houses[now]} votes on the governor's changes; the ${STATE.houses[other]} already accepted them. Then it goes back to the governor to sign.`
        : `the ${STATE.houses[now]} votes on the governor's changes, then the ${STATE.houses[other]}. If both accept them, it goes back to the governor to sign.`,
      leaders: [now],
      leaderAsk: ["bring it to a vote to accept the governor's changes", "keep it from coming to a vote"],
      reps: ["vote to accept the governor's changes", "vote no"],
    };
  },

  // The note above the bill list during the Legislature's breaks (empty while it meets): the summer break of the
  // first year, and the campaign break before November of the second, when all 80 Assembly seats are up.
  sessionNotice(raw) {
    const t = isoToday(), md = t.slice(5), y = raw.session;
    if (t.startsWith(String(y)) && md >= "07-01" && md < "09-01")
      return "The Legislature is on its summer break; committees usually start meeting again in September. Legislators are often in their district offices.";
    if (t.startsWith(String(y + 1)) && md >= "07-01" && md < "11-10")
      return "Legislators are campaigning for the November election, so committees rarely meet before it. It's a good time to ask your legislators where they stand; the session's busiest weeks come in December and January.";
    return "";
  },

  // The Legislature meets, with long breaks, until the session's last day in January.
  floorVotesEnd: false,

  // Stage names (the stage numbers are build_data.py's), and their tips.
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
    "Waiting in a committee. Most bills never get out of committee.",
    "A committee approved it, and it's waiting for a vote of the full Senate or Assembly. Leaders decide which bills get a vote.",
    "Passed the Senate or the Assembly, but not both. Both houses have to pass the same text.",
    "Passed both houses. A bill the governor sent back with changes (a conditional veto) waits here until both houses vote to accept them.",
    "Passed both houses and sent to the governor, who has 45 days to sign it, veto it, or send it back with changes.",
    "Signed by the governor.",
    "Vetoed by the governor. Overriding a veto takes two-thirds of each house, which is rare.",
  ],
  pastStageTips: [
    "Never got out of committee before the session ended.",
    "A committee approved it, but it never got a vote of the full house.",
    "Passed the Senate or the Assembly, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This two-year session is over. Bills that didn't become law have to be reintroduced in the next session.",

  // How a bill becomes law: committees in the two houses that cover the same subject (Senate name ->
  // [Assembly name, label]), notes on some, and which bills need a second committee.
  commPairs: {
    "Budget and Appropriations": ["Appropriations", "Budget and spending"],
    "Environment and Energy": ["Environment and Solid Waste", "Environment and energy"],
    "Health, Human Services and Senior Citizens": ["Health", "Health and human services"],
    "Law and Public Safety": ["Public Safety and Preparedness", "Public safety"],
    "Transportation": ["Transportation and Independent Authorities", "Transportation"],
    "Community and Urban Affairs": ["Housing", "Housing and urban affairs"],
    "State Government, Wagering, Tourism & Historic Preservation": ["State and Local Government", "State and local government"],
    "Commerce": ["Commerce and Economic Development", "Business"],
    "Economic Growth": ["Commerce and Economic Development", "Business"],
  },
  commNotes: {
    "budget and spending": "Bills that cost the state money often come here after their subject committee.",
  },
  // The committees bills that cost money go to after their subject committee.
  moneyCommittees: { S: "Budget and Appropriations", A: "Appropriations" },
  secondCommittee: "Bills that cost money often go to Assembly Appropriations or Senate Budget and Appropriations after their subject committee.",
  // The two-year calendar: the Legislature's and the governor's bars ([class, from, to, text]), the
  // events marked on it ([date, "up"/"down", row, when, text]; rows are LEG = 112, GOV = 150) and a
  // note. It runs into January of the third year, when the session ends.
  calendarDays: 20,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.sessionEnds(Y - 2), close = STATE.sessionEnds(Y);
    return {
      leg: [["", open, `${Y}-06-30`, "In session"], ["light", `${Y}-07-01`, `${Y}-08-31`, "Summer"],
        ["", `${Y}-09-01`, `${Y + 1}-06-30`, "In session"], ["light", `${Y + 1}-07-01`, `${Y + 1}-11-05`, "Campaigns"],
        ["", `${Y + 1}-11-05`, close, "Last weeks"]],
      gov: [["", open, `${Y + 2}-01-20`, "Signs or vetoes each bill within 45 days, all year"]],
      events: [
        [open, "up", LEG, `January ${Y}`, "Session opens. Committees meet and bills pass all year, except in summer."],
        [`${Y}-04-15`, "down", LEG, "April", "Committees mostly pause for budget hearings."],
        [`${Y}-06-30`, "up", LEG, "June 30", "Each year's budget is due, and many bills pass in the last weeks of June."],
        [`${Y}-11-01`, "down", LEG, "September to December", "Committees and floor votes start again after the summer break."],
        [`${Y + 1}-10-01`, "down", LEG, "July to November", "Hardly any meetings while legislators campaign for the November election."],
        [close, "up", LEG, `January ${Y + 2}`, "The busiest weeks of the session, then it ends. Bills that aren't law die."],
      ],
      note: "The governor has 45 days to act; bills passed in the session's last 10 days have until a week after it ends.",
    };
  },
  // The money step's funding asks for a bill in a money committee (tracker.html's fundStep(), 2026-12-03;
  // states/nj/money.py, states/nj/NOTES.md "The money step"). The governor's budget message comes on or before the fourth
  // Tuesday in February (N.J.S.A. 52:27B-20; a new governor's first one later by law: March 10, 2026, S3219/A4073). The
  // Senate Budget and Appropriations Committee and the Assembly Budget Committee hold hearings on it in March and April;
  // both houses pass the Appropriations Act by June 30, when the fiscal year ends (June 30, 2023; June 28, 2024; June 30,
  // 2025; June 30, 2026: DATA.moneyFacts.budget). The asks go to those two committees' chairs (`budgetComms`).
  fundCal: {
    // (A new governor's first budget message, put off by law: add the year and day when one is, next in 2030.)
    later: { 2026: "2026-03-10" },
    govDue: (y) => {
      if (STATE.fundCal.later[y]) return STATE.fundCal.later[y];
      const t = new Date(y, 1, 1); t.setDate(1 + ((2 - t.getDay() + 7) % 7) + 21);
      return `${y}-02-${String(t.getDate()).padStart(2, "0")}`;
    },
    govWhen: (y) => fmtDate(STATE.fundCal.govDue(y)).replace(/, \d{4}$/, ""),
    budgetComms: { S: "Budget and Appropriations", A: "Budget" },
    chairLabel: (h) => `The ${h === "S" ? "Senate Budget and Appropriations" : "Assembly Budget"} Committee chair`,
    houses: {
      // (Plain, the owner's pattern of 2026-12-05: the last budgets passed June 28-30, 2023-25: DATA.moneyFacts.budget.)
      note: "The budget committees of both houses hold hearings on it in March and April, and both houses usually pass the budget in the last days of June.",
      reps: ["help get it into the budget", "help keep it out of the budget"],
      chair: ["include it in the budget", "leave it out of the budget"],
      role: (h) => `Chairs the ${h === "S" ? "Senate Budget and Appropriations" : "Assembly Budget"} Committee, which writes the ${HOUSE[h]}'s side of the budget.`,
    },
  },
};
