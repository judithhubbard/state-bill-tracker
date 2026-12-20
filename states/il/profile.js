// Illinois: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "il",
  name: "Illinois",
  abbr: "IL",
  // Steps that aren't news on a watchlist card.
  routine: /^(INTRODUCED|First Reading|Prefiled with|Filed with|(Added|Removed|Remove) .*Sponsor|Chief (Senate |House )?Sponsor|Alternate Chief|Added as|Arrived? in|Placed on Calendar|Held on Calendar|Second Reading|.*Amendment No\. \d+ (Filed|Referred|Recommends|Rule|Tabled|Assignments|Postponed|Re-assigned|Adopted|Pursuant)|Third Reading Deadline|Committee Deadline|Rule \d+-\d+.*Deadline|Approved for Consideration|To .* Subcommittee|Effective Date|Recalled to Second|Motion Filed|Motion Referred)/i,
  publicSite: "https://statebilltracker.org/il/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "relay",
  unsigned: [{ law: "Not signed in 60 days: becomes law" }],
  override: "Three-fifths can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (the 104th General Assembly).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  // Constitutional amendments (HJRCA, SJRCA) pass both houses once, by three-fifths of the members elected, and go to
  // the voters at the next general election (even years) at least six months later; never to the governor (Illinois
  // Constitution, Art. XIV, Sec. 2).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "both houses, by three-fifths of their members",
  // The voters decide at the next general election (even years) at least six months after it passes (Art. XIV, sec. 2):
  // election day is the Tuesday after the first Monday in November, so a passage by May 3, 2026 goes on 2026's ballot.
  ballotYear(d) {
    const t = new Date(+d.slice(0, 4), +d.slice(5, 7) - 1 + 6, +d.slice(8, 10));
    const vote = (y) => { const n = new Date(y, 10, 1); n.setDate(2 + ((1 - n.getDay() + 7) % 7)); return n; };
    const y = t.getFullYear();
    return y % 2 ? y + 1 : t > vote(y) ? y + 2 : y;
  },
  ballotEvenYears: true,
  govReach: `<a href="https://gov.illinois.gov/contact-us.html" target="_blank" rel="noopener" data-contact="online|governor">Governor's website</a> · Springfield <a class="phone" href="tel:+12177820244" data-contact="call|governor">(217) 782-0244</a> · Chicago <a class="phone" href="tel:+13128142121" data-contact="call|governor">(312) 814-2121</a>`,

  // The General Assembly's public file repository has each bill's status page and text.
  // Files name a constitutional amendment HC or SC (HJRCA 12 -> 10400HC0012), in the HJRCA or SJRCA folder.
  fileCode: (p) => `${p.startsWith("HJRCA") ? "HC" : p.startsWith("SJRCA") ? "SC" : p.slice(0, 2)}${p.replace(/^\D+/, "").padStart(4, "0")}`,
  billUrl(p, session = DATA.session) {
    const ga = (session - 1817) / 2;
    return `https://ftp.ilga.gov/Legislation/${ga}/BillStatus/HTML/${ga}00${STATE.fileCode(p)}.html`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => {
      const ga = (DATA.session - 1817) / 2, n = STATE.fileCode(v.p);
      return `${link(STATE.billUrl(v.p), `${esc(v.p)}: status and history`)} · ${link(`https://ftp.ilga.gov/Legislation/${ga}/${v.p.replace(/\d+$/, "")}/${ga}00${n}.htm`, "text as introduced")}`;
    }).join("<br>");
  },
  // "What changed since it was introduced" (states/il/version_diffs.py): "E" the bill as the first house passed it
  // (engrossed), "F" as both houses passed it (enrolled), "HC1" House Committee Amendment No. 1 ("SF2": Senate Floor
  // Amendment No. 2), when it replaced the whole bill and no later text exists yet. Each is a file in the repository.
  vdFile(n, v) {
    const ga = (DATA.session - 1817) / 2, c = STATE.fileCode(n), m = /^([HS])([CF])(\d+)$/.exec(v);
    const end = v === "E" ? "eng" : v === "F" ? "enr" : m ? `${m[1] === "H" ? "ham" : "sam"}${m[3].padStart(3, "0")}` : "";
    return `https://ftp.ilga.gov/Legislation/${ga}/${c.slice(0, 2)}/${ga}00${c}${end}.htm`;
  },
  versionUrl: (n, v) => STATE.vdFile(n, v),
  vdNames(n, v, d) {
    const first = n[0] === "S" ? "Senate" : "House", second = first === "House" ? "Senate" : "House";
    const m = /^([HS])([CF])(\d+)$/.exec(v);
    const am = m ? `${m[1] === "H" ? "House" : "Senate"} ${m[2] === "C" ? "Committee" : "Floor"} Amendment ${m[3]}` : "";
    const step = v === "E" ? `As the ${first} passed it` : v === "F" ? "As both houses passed it" : am || v;
    const where = v === "E" ? `in the ${first}` : v === "F" ? `in the ${second}` : `by ${am}`;
    return { hint: `Largely rewritten ${fmtDate(d)}`, big: `Largely rewritten ${where}, ${fmtDate(d)}`,
      full: v === "E" || v === "F" ? `${n} ${step.toLowerCase()}` : `${am} (its text)`, step };
  },

  // A General Assembly sits from the second Wednesday of January of an odd year until the next one is sworn in.
  opens(session) {
    const t = new Date(session, 0, 1); t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 7);
    return `${session}-01-${String(t.getDate()).padStart(2, "0")}`;
  },
  sessionEnds(session) {
    const [y, m, d] = STATE.opens(session + 2).split("-").map(Number), t = new Date(y, m - 1, d - 1);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // It meets until the next General Assembly, with long breaks: the spring session ends May 31, the fall veto
  // session is in October and November.
  floorVotesEnd: false,
  // The governor has 60 days after a bill is presented, and bills are presented within 30 days of passing both houses
  // (Illinois Constitution, Art. IV, sec. 9).
  govDeadline(iso) {
    if (!iso) return null;
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + 60);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  dueLabel: () => "Governor's decision due (60 days after it reached the governor)",

  // A bill the governor sent back with changes (an amendatory veto) needs both houses to accept them.
  amended: (b) => b.vers.some((v) => v.actions.some(([, t]) => t === "AMENDATORY VETO")),
  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live, b) => !live ? "Never sent to the governor"
    : !b ? ""
    : STATE.amended(b) ? "Sent back with the governor's changes" : "Not yet sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): bills go to the
  // governor within 30 days of passing both houses, and the governor has 60 days (Const. Art. IV, sec. 9(a), (b)). The row
  // also holds bills the governor sent back with changes (an amendatory veto, sec. 9(e)), which wait on both houses.
  waitingLine: (live) => live ? "Sent within 30 days; the governor then has 60. Bills returned with changes need both houses" : "",
  passedBothGroup: ["Before the General Assembly ends", () => "Bills go to the governor within 30 days of passing both houses. A bill sent back with the governor's changes needs both houses to accept them."],
  passedBothNext(b) {
    if (!STATE.amended(b)) return {
      what: "it goes to the governor within 30 days; the governor then has 60 days to sign or veto it.",
      term: "60 days",
      tip: "The governor can also send it back with changes (an amendatory veto). A bill the governor doesn't act on becomes law.",
      gov: ["sign it", "veto it"],
      reps: ["urge the governor to sign it", "urge the governor to veto it"],
    };
    return {
      what: "both houses vote on the governor's changes, usually in the fall veto session.",
      term: "the governor's changes",
      tip: "If a majority of each house's members accept them and the governor certifies that they match, the bill becomes law with the changes; otherwise it fails, unless three-fifths of each house's members override the veto.",
      leaders: ["H", "S"],
      leaderAsk: ["bring up the motion to accept the governor's changes", "keep the governor's changes from coming up"],
      reps: ["vote to accept the governor's changes", "vote against the governor's changes"],
    };
  },
  // The bill panel's "Or file a witness slip" row (tracker.html's testifyRow()), only for a hearing whose ids are known:
  // the hearing's Create Witness Slip page, www.ilga.gov/<House|Senate>/hearings/details/<committee id>/<hearing id>/
  // createwitnessslip (the form the hearing page's "Create Witness Slip" opens; the pattern from the Legislature's own
  // pages as search engines list them, 2026-12-03, not read by us: www.ilga.gov turns programs away). The ids come from
  // Open States' events (states/il/fetch.py's hearings(); NOTES.md). Facts from the General Assembly's witness slip
  // tutorials and FAQ: proponent, opponent or no position on merits; an account is optional; slips are public record.
  testify: {
    head: (day) => `Or file a witness slip for the ${day} hearing`,
    desc: "Say you're for or against it, before the hearing starts.",
    button: "Witness slip",
    url: (b, v, meet) => (meet.hid && meet.cid ? `https://ilga.gov/${/^Senate\b/.test(meet.committee) ? "Senate" : "House"}/hearings/details/${meet.cid}/${meet.hid}/createwitnessslip` : null),
    tip: "You don't have to speak. A witness slip records you as for, against, or no position, with your name and any group you represent. It takes a few minutes, no account needed, and is public in the hearing's record.",
  },
  townWord: "City, village or county",
  addressLookup: true,
  findReps: "https://www.elections.il.gov/ElectionOperations/DistrictLocator.aspx",
  oneNumber: true,
  diesAfterFloor: () => "It died when the General Assembly ended.",
  outOfTimeLine: "Died when the General Assembly ended",

  // Bills that miss a deadline go back to the House Rules Committee or the Senate Assignments Committee.
  heldLabel: "Sent back to Rules",
  heldTip: "Missed a deadline and went back to the House Rules Committee or the Senate Assignments Committee, where most such bills stay.",
  heldNote: "missed a deadline and went back to the Rules (House) or Assignments (Senate) Committee, where most such bills stay.",
  // Every bill starts in the Rules (House) or Assignments (Senate) Committee, which sends it to a committee or keeps it.
  gates: { H: "Rules", S: "Assignments" },
  committeeNext: {
    "Rules": "the Rules Committee decides whether to send it to a committee for a hearing.",
    "Assignments": "the Assignments Committee decides whether to send it to a committee for a hearing.",
  },
  chairAsks: {
    "Rules": ["send it to a committee for a hearing", "keep it in the Rules Committee"],
    "Assignments": ["send it to a committee for a hearing", "keep it in the Assignments Committee"],
  },

  // The note above the bill list between the General Assembly's working months (empty while it meets).
  sessionNotice(raw) {
    const t = isoToday(), md = t.slice(5), y = raw.session, end = STATE.sessionEnds(y);
    if (t > end) return "";
    if (md >= "06-01" && md < "10-01")
      return "The General Assembly finished its spring session May 31 and returns for the fall veto session in October and November. Bills it passed go to the governor, who has 60 days to act on each.";
    if (t.startsWith(String(y + 1)) && md >= "11-20")
      return `The ${(y - 1817) / 2}th General Assembly ends ${fmtDate(end)}; bills that haven't passed both houses by then die. Bills for the next one can be filed from December.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${(raw.session - 1817) / 2}th General Assembly is sworn in ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're filed. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, GOV = 150, open = STATE.opens(Y), close = STATE.sessionEnds(Y);
    return {
      leg: [["", open, `${Y}-05-31`, "Spring session"], ["light", `${Y}-06-01`, `${Y}-10-01`, "Summer"], ["", `${Y}-10-01`, `${Y}-11-30`, "Veto session"],
        ["", STATE.opens(Y + 1), `${Y + 1}-05-31`, "Spring session"], ["light", `${Y + 1}-06-01`, `${Y + 1}-10-01`, "Summer"], ["", `${Y + 1}-10-01`, `${Y + 1}-11-30`, "Veto session"], ["", `${Y + 2}-01-02`, close, "Lame duck"]],
      gov: [["light", open, close, "60 days to act on each bill"]],
      events: [
        [open, "up", LEG, MD(open), "The General Assembly is sworn in; bills filed since December."],
        [`${Y}-05-31`, "down", LEG, "May 31", "Spring session ends. After this, a bill needs three-fifths to take effect before next June."],
        [`${Y}-10-20`, "up", LEG, "October", "Fall veto session: overrides and the governor's changes."],
        [`${Y + 1}-05-31`, "down", LEG, "May 31", "Spring session ends."],
        [`${Y + 1}-11-01`, "up", LEG, "November", "Veto session (after the election)."],
        [close, "down", LEG, MD(close), "The General Assembly ends. Bills that didn't pass both houses die."],
      ],
      note: "Bills go to the governor within 30 days of passing, and the governor has 60 days to act.",
    };
  },
  waitingHead: "Sent back with the governor's changes",
  govYearsNote: "",
  partySource: "Party from the General Assembly's list of members",
  openUntil: (s) => `the General Assembly ends in January ${s + 2}`,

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
    "Waiting in a committee. Every bill starts in the House Rules or Senate Assignments Committee, which decides whether to send it to a committee for a hearing; most bills never leave.",
    "A committee approved it, and it's on the calendar for a vote of the full House or Senate.",
    "Passed the House or the Senate, but not both. Both houses have to pass the same text.",
    "Passed both houses. It goes to the governor within 30 days; a bill sent back with the governor's changes waits here for both houses to accept them.",
    "Sent to the governor, who has 60 days to sign it, veto it, or send it back with changes.",
    "Signed into law (or became law without the governor's signature) and given a Public Act number.",
    "Vetoed by the governor. Overriding a veto takes three-fifths of each house's members (71 in the House, 36 in the Senate).",
  ],
  pastStageTips: [
    "Never got out of committee before the General Assembly ended.",
    "A committee approved it, but it never got a vote of the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This General Assembly is over. Bills that didn't become law have to be filed again in the next one.",

  // Each Senate committee's House counterpart (the 104th General Assembly's names) and the subject it's shown under.
  commPairs: {
    "Executive": ["Executive", "Executive"],
    "Appropriations": ["Appropriations-General Services", "Budget and spending"],
    "Appropriations- Health and Human Services": ["Appropriations-Health and Human Services", "Spending on health and human services"],
    "Appropriations- Education": ["Appropriations-Elementary & Secondary Education", "Spending on schools"],
    "Appropriations- Public Safety and Infrastructure": ["Appropriations-Public Safety and Infrastructure", "Spending on public safety and infrastructure"],
    "Criminal Law": ["Judiciary - Criminal", "Criminal law"],
    "Judiciary": ["Judiciary - Civil", "Courts and civil law"],
    "Revenue": ["Revenue & Finance", "Taxes"],
    "Environment and Conservation": ["Energy & Environment", "Environment and energy"],
    "Energy and Public Utilities": ["Public Utilities", "Utilities"],
    "Education": ["Education Policy", "Schools"],
    "Higher Education": ["Higher Education", "Colleges and universities"],
    "Health and Human Services": ["Human Services", "Social services"],
    "Behavioral and Mental Health": ["Mental Health & Addiction", "Mental health"],
    "Child Welfare": ["Adoption & Child Welfare", "Child welfare"],
    "State Government": ["State Government Administration", "State government"],
    "Transportation": ["Transportation: Vehicles & Safety", "Transportation"],
    "Labor": ["Labor & Commerce", "Labor"],
    "Local Government": ["Counties & Townships", "Local government"],
    "Agriculture": ["Agriculture & Conservation", "Agriculture"],
    "Pensions": ["Personnel & Pensions", "Pensions"],
    "Financial Institutions": ["Financial Institutions and Licensing", "Banks and financial institutions"],
    "Veterans Affairs": ["Veterans' Affairs", "Veterans"],
    "Human Rights": ["Immigration & Human Rights", "Human rights"],
  },

  commNotes: {},
  moneyCommittees: { S: "Appropriations", H: "Appropriations-General Services" },
  // The How tab's Committees section opens with these instead of the usual three points.
  commIntro: [
    ["Every bill starts in the Rules or Assignments Committee.", "The House Rules Committee and the Senate Assignments Committee, which the leaders control, decide which bills go to a committee on their subject for a hearing. Most bills never leave."],
    ["The chair decides which bills come up.", "A bill the committee never takes up stays there."],
    ["Bills that miss a deadline go back.", "A bill that misses a committee or floor deadline returns to Rules or Assignments, where most such bills stay."],
  ],
  secondCommittee: "Every bill starts in the House Rules Committee or the Senate Assignments Committee, which sends it to a committee for a hearing, or keeps it.",
  // The money step's funding asks for an appropriation bill or a bill in an appropriations committee (tracker.html's
  // fundStep(), 2026-12-03; states/il/money.py, states/il/NOTES.md "The money step"). The governor submits the budget the
  // third Wednesday in February (15 ILCS 20/50-5); the appropriations committees hear it in the spring, and the General
  // Assembly passes the budget bills by May 31, or later by three-fifths (Ill. Const. art. IV, sec. 10): the last day each
  // year from the "$" bills' histories (DATA.moneyFacts.budget). The ask goes to the chair of the appropriations committee
  // the bill was sent to in each house (moneyAhead()'s comms: the House has six, "Appropriations-Health and Human
  // Services", and no main one); a bill sent to none goes to the Speaker in the House (`chairNamed`: its budget is
  // negotiated by the leaders, not one committee) and to the Appropriations chair in the Senate. A budget proposed after
  // this General Assembly ends belongs to the next one (`withinSession`).
  // The appropriations committees with their house ("House Appropriations-Health and Human Services Committee"; the
  // Senate's records write "Appropriations- Education").
  moneyName: (h, c) => `${HOUSE[h]} ${commWord(commPlain(c).replace(/^Appropriations-\s+/, "Appropriations-"))}`,
  fundCal: {
    withinSession: true,
    chairNamed: ["H"],
    govDue: (y) => {
      const t = new Date(y, 1, 1);
      t.setDate(1 + ((3 - t.getDay() + 7) % 7) + 14);
      return `${y}-02-${String(t.getDate()).padStart(2, "0")}`;
    },
    govWhen: (y) => fmtDate(STATE.fundCal.govDue(y)).replace(/, \d{4}$/, ""),
    houses: {
      note: (y) => {
        const past = Object.entries(DATA.moneyFacts?.budget || {}).filter(([k, f]) => +k < y && f.final).slice(-3).map(([, f]) => fmtDate(f.final));
        return `The appropriations committees hold hearings on it in the spring, and the budget usually passes by May 31.${past.length ? ` Recent budgets passed ${past.join("; ")}.` : ""}`;
      },
      chair: ["include it in the budget", "leave it out of the budget"],
      role: (h) => `Chairs the ${HOUSE[h]} Appropriations Committee, which handles the ${HOUSE[h]}'s side of the budget.`,
    },
    leadRole: (h) => `Leads the ${HOUSE[h]}, and with its budget negotiators decides what's in the budget.`,
  },
};
