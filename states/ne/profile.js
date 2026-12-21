// Nebraska: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
// Nebraska's Legislature has one house (`houses` has one entry, "L"), and its 49 senators are elected without party
// labels (`nonpartisan`): tracker.html leaves out what assumes a second house or parties.
const STATE = {
  code: "ne",
  name: "Nebraska",
  abbr: "NE",
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced$|Carried over to the second session|Amendment |Sen\. .* moved |Speaker .* moved |The .* (?:Committee|Board) moved |A senator moved |The motion .* failed|Signed by the Speaker and the presiding officer|Includes provisions of|Placed on Select File|Placed on Final Reading|Passed on Final Reading)/,
  publicSite: "https://statebilltracker.org/ne/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { L: "Legislature" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  trackVote: ["The senators vote", "three rounds"],
  unsigned: [{ law: "Not signed in 5 days: becomes law", tip: "Not counting Sundays." }],
  override: { t: "Three-fifths can override", tip: "30 of the 49 senators." },
  titles: { L: "Sen." },
  memberWords: { L: "state senator" },
  greetings: { L: "Senator" },
  // One house, and no parties: the page leaves out second-house steps and party statistics (tracker.html's UNI, NOPARTY).
  nonpartisan: true,
  // "Passed both houses" in the shared wording becomes this.
  passedBothText: "Passed the Legislature",
  // How a session is written: 2025–26 (the 109th Legislature).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  legislature: (s) => 109 + (s - 2025) / 2,
  // "109th Legislature"
  ls(s) { const n = STATE.legislature(s), t = n % 100; return `${n}${t > 10 && t < 14 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" })[n % 10] || "th"}`; },
  // From governor.nebraska.gov's contact page and footer (checked by program 2026-11-13, not by the owner).
  govReach: `<a href="https://governor.nebraska.gov/contact-governor" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · Lincoln <a class="phone" href="tel:+14024712244" data-contact="call|governor">(402) 471-2244</a>`,
  // Laws aren't numbered by chapter in these records: a law is shown as signed (or as law without the signature).
  noSignatures: false,

  // A constitutional amendment is a resolution ("LR 19CA") that passes on Final Reading with three-fifths of the members (30
  // of 49), then goes to the voters at the next general election (or a special election called by four-fifths of the
  // members, 40 of 49), never to the governor (Constitution, Art. XVI, sec. 1).
  amendments: true,
  amendmentOnce: true,
  // The Secretary of State's election results, once an amendment's election has passed.
  electionResults: "https://electionresults.nebraska.gov/",
  amendmentVote: "three-fifths of the senators (30 of 49) on Final Reading",
  ballotEvenYears: true,

  // The Legislature's page for each bill, by its DocumentID (a version's `link`, from build_data.py), else the search.
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    const m = /^(LB|LR)(\d+)(A|CA)?$/.exec(p) || [];
    return `https://nebraskalegislature.gov/bills/search_by_number.php?Prefix=${m[1] || "LB"}&Number=${m[2] || ""}&Suffix=${m[3] || ""}&Legislature=${STATE.legislature(DATA.session)}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `${esc(SN(v.p).replace(/^(LB|LR)(?=\d)/, "$1 "))}: text, statement of intent, committee statement, fiscal note and votes`)).join("<br>");
  },
  // The round each floor vote was in (convert.py puts it where a committee vote has its committee).
  voteWhat: (v) => (v.kind === "F" && v.committee ? `${esc(v.committee)}` : ""),
  // Priority bills: each senator may name one a session, each committee two, the Speaker up to 25. They're the bills that
  // get floor time, so the list tags them.
  // (convert.py writes "Named Sen. X's priority bill", "Named a priority bill of the Judiciary Committee", "Named a Speaker
  // priority bill" or "Named a Speaker major proposal" into the history.)
  priorityBy: (b) => [...new Set(b.vers[0].actions.map(([, t]) => (/^Named a Speaker/.test(t) ? "the Speaker" : /^Named a priority bill of /.test(t) ? "a committee" : /^Named .*'s priority bill$/.test(t) ? "a senator" : "")).filter(Boolean))],
  rowTags: (b) => { const by = STATE.priorityBy(b); return by.length ? `<span class="tag narrow">${TERM("Priority bill", `Named a priority bill by ${andList(by)}. Each senator may name one priority bill a session, each committee two and the Speaker up to 25; priority bills are the ones the Legislature debates first.`)}</span>` : ""; },
  // A bills: each appropriation that pays for a bill is its own "A bill" (LB 304A pays for LB 304), passed and signed with
  // it. convert.py marks them `shell`, so they're left out of the statistics and tagged.
  shellTag: "A bill",
  shellTip: "An “A bill” carries the money for the bill with the same number (LB 304A pays for LB 304). It moves with that bill, so it's left out of the statistics.",
  shellNote: "Left out: bills that only pay for another bill (Nebraska calls them “A bills”).",

  // Each session opens the first Wednesday after the first Monday of January: 90 legislative days in odd years (to early
  // June), 60 in even years (to mid-April). `dated` holds each session's last day (add each new one); a year not listed
  // is estimated.
  // (2027: day 90 of the Legislature's tentative calendar, June 4; replace it with the actual last day.)
  dated: { 2023: "2023-06-01", 2024: "2024-04-18", 2025: "2025-06-02", 2026: "2026-04-17", 2027: "2027-06-04" },
  opens(year) {
    const t = new Date(year, 0, 1); t.setDate(1 + ((1 - t.getDay() + 7) % 7) + 2);
    return `${year}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  adjourns: (year) => STATE.dated[year] || (year % 2 ? `${year}-06-05` : `${year}-04-18`),
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // Days counted without Sundays.
  plusWeekdays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d);
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0) n--; }
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // Bills die with the second session: every bill still pending is indefinitely postponed on its last day.
  sessionEnds: (session) => STATE.adjourns(session + 1),
  floorVotesEnd: false,
  // The governor has 5 days (not counting Sundays) after a bill is presented to sign or veto it; a bill not returned becomes
  // law. When the Legislature adjourns before then, a veto goes to the Secretary of State within 5 days after adjournment
  // (Constitution, Art. IV, sec. 15). The governor can veto items of appropriation.
  govDeadline(iso, session, special) {
    if (!iso) return null;
    if (special) return STATE.plusWeekdays(iso, 5);
    const end = STATE.adjourns(+iso.slice(0, 4)), due = STATE.plusWeekdays(iso, 5);
    // A bill presented after the adjournment too: "by their adjournment prevent its return" (Art. IV, sec. 15); one after
    // those five days is a special session's.
    const after = STATE.plusDays(end, 5);
    return (iso > end || due > end) && iso <= after ? after : due;
  },
  dueLabel: () => "Governor's decision due (5 days, not counting Sundays; 5 days after the session ends for bills presented at its close)",

  passedBothBy: (session) => STATE.plusDays(STATE.adjourns(session + 1), 5),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 5 days,
  // not counting Sundays (Const. Art. IV, sec. 15).
  waitingLine: (live) => live ? "Once sent, the governor has 5 days, not counting Sundays" : "",
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass on Final Reading are signed by the Speaker and the presiding officer and presented to the governor, usually the same day or a few days later."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 5 days to sign or veto it.",
    term: "5 days",
    tip: "Not counting Sundays. A bill the governor doesn't act on becomes law. The governor can veto or reduce items of spending in any bill. Overriding a veto takes three-fifths of the senators, 30 of 49.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or comment for the hearing record" row (tracker.html's testifyRow()): the
  // comment form on each bill's page, once it's set for a hearing (committees/public-input.php, checked 2026-12-02: one
  // per person, by 8 a.m. Central the day of the hearing, confirmed by email; not with in-person testimony).
  testify: {
    head: (day) => `Or comment for the ${day} hearing`,
    desc: "Comment for the hearing record, by 8 a.m. Central that day.",
    button: "Comment",
    url: (b, v) => STATE.billUrl(v.p),
    closes: (w) => `${w.slice(0, 10)}T08:00:00`,
    tip: "You don't have to speak. A comment for the hearing record takes a few minutes: your name, address and position, confirmed by email. Your name and position are posted later. One per person, by 8 a.m. Central the day of the hearing.",
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingsAll: "Every bill gets one.",
  hearingVotesLater: true,  // the committee votes at a later meeting than the hearing
  townWord: "City, village or county",
  addressLookup: true,
  findReps: "https://nebraskalegislature.gov/senators/senator_find.php",
  diesAfterFloor: () => "The Legislature has adjourned for its term, so it died; a bill has to be introduced again in the next Legislature.",
  outOfTimeLine: "Died when the Legislature adjourned for its term",

  // Committees kill bills by indefinitely postponing them, but most bills they don't advance just stay there.
  heldLabel: "Held in committee",
  heldTip: "The committee heard it but never advanced it to General File. Every bill gets a public hearing; most stay in committee until the Legislature ends.",
  heldNote: "the committee heard it but never advanced it.",
  // A bill killed before the end (indefinitely postponed by its committee or on the floor, bracketed, withdrawn), or whose
  // text went into another bill, says so.
  endedNote(b) {
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Killed|Indefinitely postponed \(killed\)|Bracketed|Withdrawn by its introducer)/.test(t));
    const into = texts.findLastIndex((t) => /^Its provisions were amended into /.test(t));
    if (into >= 0 && b.stage <= 1) {
      const m = texts[into].match(/into (LB \d+A?)(?:.*\(it ([^)]+)\))?/);
      return { status: `Amended into ${m[1]}`, when: `Its provisions were amended into ${m[1]} on ${fmtDate(acts[into][0])}${m[2] ? `, which ${m[2]}` : ""}.`, tail: "Nebraska often passes a bill's text as part of another bill." };
    }
    if (k < 0 || b.stage > 1) return null;
    const t = texts[k];
    if (/^Withdrawn/.test(t)) return { status: "Withdrawn", when: `Withdrawn by its introducer on ${fmtDate(acts[k][0])}.`, tail: "That ends it." };
    if (/^Bracketed/.test(t)) return { status: "Bracketed (set aside)", when: `Set aside for the session on ${fmtDate(acts[k][0])}.`, tail: "That ends it for this Legislature." };
    if (/Committee \(indefinitely postponed\)$/.test(t)) return { status: "Killed in committee", when: `${t} on ${fmtDate(acts[k][0])}.`, tail: "That ends it for this Legislature." };
    return { status: "Killed on the floor", when: `Indefinitely postponed by the Legislature on ${fmtDate(acts[k][0])}.`, tail: "That ends it for this Legislature." };
  },

  committeeNext: {},
  chairAsks: {},

  // The current Legislature's page between sessions reads like a finished one's.
  between() {
    const t = new Date().toISOString().slice(0, 10), y = +t.slice(0, 4), s = y % 2 ? y : y - 1;
    return t > STATE.adjourns(s + 1) && t < STATE.opens(s + 2);
  },
  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.adjourns(y) && t < STATE.opens(y + 1))
      return `The ${y} session ended ${fmtDate(STATE.adjourns(y))}. Bills that haven't passed carry over to the ${y + 1} session, which opens ${fmtDate(STATE.opens(y + 1))}.`;
    if (t > STATE.adjourns(y + 1))
      return `The ${STATE.ls(y)} Legislature's last session ended ${fmtDate(STATE.adjourns(y + 1))}. Bills that didn't pass died; the ${STATE.ls(y + 2)} Legislature opens ${fmtDate(STATE.opens(y + 2))}.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.ls(raw.session)} Legislature opens ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar: two sessions, 90 and 60 legislative days.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y), o2 = STATE.opens(Y + 1), a2 = STATE.adjourns(Y + 1);
    const intro1 = STATE.plusDays(o1, 14), intro2 = STATE.plusDays(o2, 14);
    // (Two years on one line: each date with its year.)
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      leg: [["", o1, a1, "First session (90 days)"], ["light", a1, o2, "Interim"], ["", o2, a2, "Second session (60 days)"], ["light", a2, `${Y + 1}-12-31`, "Interim"]],
      gov: [["light", o1, STATE.plusDays(a1, 5), "Acts on bills"], ["light", o2, STATE.plusDays(a2, 5), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MDY(o1), "The Legislature convenes and elects its Speaker and committee chairs."],
        [intro1, "down", LEG, `January ${Y}`, "Senators may introduce bills only in the first 10 legislative days of each session."],
        [`${Y}-03-01`, "up", LEG, `February–March ${Y}`, "Public hearings on every bill; senators and committees name their priority bills."],
        [a1, "down", LEG, MDY(a1), "The first session ends with the two-year budget. Bills that didn't pass carry over."],
        [o2, "up", LEG, MDY(o2), "The second session starts where the first left off."],
        [intro2, "down", LEG, `January ${Y + 1}`, "The 10-day limit on new bills again."],
        [a2, "down", LEG, MDY(a2), "The Legislature ends. Every bill still pending is indefinitely postponed."],
      ],
      note: "The governor has 5 days (not counting Sundays) to act on a bill.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `the ${STATE.ls(s)} Legislature's last session ends in April ${s + 1}`,

  commIntro: [
    ["Every bill gets a hearing.", "The Reference Committee (the Executive Board) sends each bill to one of 14 standing committees, which must hold a public hearing on it. The committee then advances it to General File, often with an amendment, or indefinitely postpones it; most bills just stay in committee."],
    ["Three rounds on the floor.", "General File is the first round of debate, then Select File, then Final Reading, the vote that passes it. The Speaker sets the agenda, and priority bills come first; ending a filibuster takes 33 votes (cloture)."],
  ],
  stageWords: {
    pipe: ["In committee", "On the floor", "", "Passed the Legislature", "On the governor's desk", "Became law", "Vetoed"],
    long: ["In committee", "On the floor", "", "Passed the Legislature", "On the governor's desk", "Became law", "Vetoed"],
    chart: ["In committee", "On the floor", "", "Passed", "Governor's desk", "Became law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.between() ? STATE.stageText.final : STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Introduced", ...v.slice(1)]])); },
    final: {
      pipe: ["Died in committee", "Died on the floor", "", "Passed the Legislature", "Sent to the governor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died on the floor", "", "Passed the Legislature", "Sent to the governor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died on the floor", "", "Passed", "Sent, no action", "Became law", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which holds a public hearing on every bill and may advance it to General File, often amended.",
    "On the floor: General File (the first round of debate), Select File (the second) or Final Reading (the vote that passes it). The Speaker decides when bills come up; priority bills come first, and ending a filibuster takes 33 votes.",
    "",
    "Passed on Final Reading. The Speaker and the presiding officer sign it, then it goes to the governor (a constitutional amendment goes to the voters).",
    "Presented to the governor, who has 5 days (not counting Sundays) to sign or veto it.",
    "Became law: signed, or not returned within 5 days, or passed over a veto.",
    "Vetoed by the governor. Overriding takes three-fifths of the senators (30 of 49).",
  ],
  pastStageTips: [
    "Never advanced from committee before the Legislature ended.",
    "Advanced to the floor, but never passed on Final Reading.",
    "",
    "Passed the Legislature but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This Legislature is over. Bills that didn't become law have to be introduced again in the next one.",
  oddsExits: ["Died in committee", "Died on the floor"],
  fateLabels: { committee: "Died in committee", floor: "Died on the floor" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { L: "Appropriations" },
  // Bills a committee amends into another (its priority bill, a package): the ask to its chair, and the asks for a bill now
  // part of one (tracker.html's omniComm(), viaPlan(); 2026-11-30, from build_data.py's omnibus_comms(): 9 committees,
  // LB727 of 2023 took in 28 revenue bills). The governor can veto items in an appropriation bill (Neb. Const. art. IV, sec. 15).
  omnibusAsks: true,
  // (Who chooses what goes into a committee's larger bill: its members vote on the amendment; tracker.html's omniComm().)
  omnibusWho: "The committee",
  itemVeto: true,
  // How's "Omnibus bills" (tracker.html's omnibusTab()).
  // How's picture and Statistics' block (tracker.html's omnibusPic(), omnibusStats(), 2026-12-03): a committee amends
  // the bills into one already moving; the day it sends that bill to the floor.
  omnibusPic: { into: "a committee amends them into one bigger bill", at: "floor", atLabel: "the committee sends it to the floor", pass: "the Legislature passes it" },
  omnibusHow: `<p>Nebraska's committees often combine bills: after the hearings, a committee amends several bills it has heard into one that is already moving, often one of its two priority bills, so many bills become law without a vote of their own. The budget bills, from the Appropriations Committee, take in the most.</p>
    <p><b>Who decides what goes in:</b> the committee, when it votes to send the bill to the floor; then the senators, who can add or strike parts by amendment in the first two rounds of floor debate. The governor signs or vetoes the whole bill, but can veto items that spend money one by one.</p>`,
  secondCommittee: "Bills that spend money get a separate appropriation bill, an “A bill” (LB 304A for LB 304), which the Appropriations Committee's budget work and the floor take up with it.",
  // The money step's funding asks for a bill with an A bill (tracker.html's fundStep(), 2026-12-02; states/ne/money.py):
  // the governor's budget on or before January 15 of each odd year (Neb. Rev. Stat. 81-125); the Appropriations Committee
  // puts the budget bills on General File by the 70th day and they're to pass by the 80th (40th and 50th in a 60-day
  // session: Rule 8, Sec. 5); A bills that cost the General Fund wait for the budget in a 90-day session (same section).
  fundCal: {
    prepFrom: "10-01",
    govDue: (y) => (y % 2 ? `${y}-01-15` : STATE.opens(y)),
    govWhen: (y) => (y % 2 ? "by January 15" : ""),
    houses: {
      note: (y) => (y % 2 ? "The Appropriations Committee writes the budget bills; they're due to pass by the session's 80th day, usually in May."
        : "The Appropriations Committee adjusts the two-year budget; the bills are due to pass by the session's 50th day."),
      reps: ["help get it into the budget", "help keep it out of the budget"],
      chair: ["include it in the budget", "leave it out of the budget"],
      role: () => "Chairs the Appropriations Committee, which writes the budget.",
    },
    chairLabel: () => "The Appropriations Committee's chair",
    afterNote: "Bills that cost money can now come up for their final votes.",
  },
};
