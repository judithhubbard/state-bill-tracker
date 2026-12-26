// District of Columbia: the page's settings and rules that are particular to the District. build_data.py puts this file
// into every page, just before the main script; tracker.html reads it as STATE.
// The Council has one house (`houses` has one entry, "B": its bills are B26-0001 ...), and the Mayor, not a governor,
// signs or vetoes its acts (`executive`). An act the Mayor signs (or that becomes an act without the signature, or over a
// veto) becomes law only after Congress has had it for 30 days of its session (60 for criminal law), unless Congress and
// the President disapprove it: such an act counts as enacted (stage 5, as a law everywhere on the site is counted from the
// signature) and its status says Congress is reviewing it (`lawText`) until its law number is recorded.
const STATE = {
  code: "dc",
  // Every bill is local (a city's): Statistics' box leaves out "bills about one place", not "local bills".
  allLocal: true,
  name: "District of Columbia",
  // "How a bill becomes law in the District of Columbia".
  inName: "the District of Columbia",
  abbr: "DC",
  repsWord: "Councilmembers",
  placeTag: "For one place",
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced$|Notice of (?!Public Hearing)|Act A[\d-]+ published|Returned from the Mayor$|Committee Report Filed|Amendment|Oral Amendment|Mendelson \(|\(R\.? ?White\)|Agendized; not considered|NOT CONSIDERED|Not Considered|Postponed to)/,
  publicSite: "https://statebilltracker.org/dc/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { B: "Council" },
  executive: { the: "the Mayor", The: "The Mayor", office: "Mayor's office", title: "Mayor", dear: "Dear Mayor," },
  // The picture at the top of How (tracker.html's renderHowPic()).
  trackVote: ["The Council votes", "twice, 13 days apart"],
  unsigned: [{ law: "No action in 10 days: enacted", tip: "10 days not counting Saturdays, Sundays and holidays." },
    { law: "Then Congress: 30 days to block it", tip: "Every act goes to Congress, which has 30 days of its session (60 for criminal law) to block it with a resolution the President signs. It rarely does; then the act becomes law." }],
  override: { t: "Two-thirds can override", tip: "Two-thirds of the members present and voting, within 30 days: 9 of 13 when all vote." },
  howCap: "The Council has one house, so a bill takes one track. Every act then goes to Congress before it becomes law.",
  titles: { B: "Councilmember" },
  memberWords: { B: "Councilmember" },
  greetings: { B: "Councilmember" },
  bodyName: "the Council",
  // How a session is written: 2025–26 (Council Period 26).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  period: (s) => 26 + (s - 2025) / 2,
  // "Council Period 26"
  ls: (s) => `Council Period ${STATE.period(s)}`,
  // From mayor.dc.gov's footer (checked by program 2026-11-22, not by the owner).
  govReach: `<a href="https://mayor.dc.gov/" target="_blank" rel="noopener" data-contact="online|governor">Office of the Mayor</a> · <a class="phone" href="tel:+12027272643" data-contact="call|governor">(202) 727-2643</a>`,
  noSignatures: false,
  // Wards: "Find your Councilmember" picks a neighborhood or a ward; the five at-large members (district 9 in the data)
  // represent everyone.
  districtWord: "Ward",
  atLarge: 9,
  atLargeLine: (names) => `Everyone in the District also has the five Councilmembers elected at large: ${names.join(", ")}.`,
  seatText: (h, d) => (d === 9 ? "Elected at large" : `Ward ${d}`),
  signedWords: "enacted",
  distPhrase: (h, d) => (d === 9 ? "the District at large" : `Ward ${d}`),
  // The bill panel's "Or speak up at the hearing" row (tracker.html's testifyRow()), for a public hearing (not a
  // mark-up): the Council's Hearing Management System, lims.dccouncil.gov/hearings, where the visitor finds the hearing
  // (no hearing ids in the LIMS API; LIMS's pages are robots-barred to us, so nothing more is read). Facts from the HMS
  // FAQ (2023) and "How to testify" (2026-12-03): Register to Testify takes a name and email; Submit Testimony takes
  // written testimony, added to the hearing's page; the notice sets the deadlines.
  testify: {
    head: (day) => `Or speak up at the ${day} hearing`,
    desc: "Find the hearing on the Council's hearings page.",
    button: "Hearings",
    url: (b, v, meet) => (meet.kind === "hearing" ? "https://lims.dccouncil.gov/hearings" : null),
    tip: "You don't have to speak. Find the hearing, then Submit Testimony to send it in writing, or Register to Testify to speak; each takes a name and email, no account. Written testimony is posted on the hearing's page. The hearing notice gives the deadlines.",
  },
  // The tip on "hearing" (tracker.html's HEARING_TIP, docs/features.md):
  hearingVotesLater: true,  // the committee votes at a later meeting than the hearing
  townWord: "Neighborhood",
  addressLookup: true,
  findReps: "https://planning.dc.gov/whatsmyward",

  // An enacted act's status until its law number: Congress's review (D.C. Code 1-206.02(c)).
  lawText(b) {
    const texts = b.vers[0].actions.map(([, t]) => t);
    if (texts.some((t) => /^Became law \(/.test(t))) return "";
    if (/Federal Portion Budget Request Act/.test(b.title || "")) return "Enacted (a budget request to Congress)";
    const sent = texts.findLast((t) => /^Sent to Congress for review/.test(t));
    if (sent) return DATA.current ? "Enacted; under review by Congress" : "Enacted; sent to Congress (no law number recorded)";
    return DATA.current ? "Enacted; goes to Congress for review" : "Enacted (no law number recorded)";
  },

  // The Council's LIMS page for each bill (a version's `link`), else LegiScan's.
  official: (p, s = DATA.session) => `B${26 + (s - 2025) / 2}-${String(+p.slice(1)).padStart(4, "0")}`,
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    return `https://lims.dccouncil.gov/Legislation/${STATE.official(p)}`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    const own = b.vers.map((v) => link(STATE.billUrl(v.p), `${esc(STATE.official(v.p))} on the Council's LIMS: text, committee report, fiscal impact and votes`));
    // Its emergency and temporary versions (named in its history).
    const comp = [...new Set(b.vers[0].actions.map(([, t]) => (t.match(/^(?:Emergency|Temporary) version, (B\d+-\d+)/) || [])[1]).filter(Boolean))];
    const more = comp.map((n) => link(`https://lims.dccouncil.gov/Legislation/${n}`, `${esc(n)} (its ${/Emergency version, ${n}/.test(b.vers[0].actions.map(([, t]) => t).join("\n")) ? "emergency" : "temporary"} version)`));
    const ls = `https://legiscan.com/DC/bill/${STATE.official(b.vers[0].p)}/${DATA.session}`;
    return [...own, ...more, link(ls, "LegiScan's page for this bill")].join("<br>");
  },
  // The enactment's line in a bill's History: an act isn't law until Congress's review ends (its law number is in "Every
  // action").
  lawLine: (b) => (b.dates.vetoed ? "Enacted over the Mayor's veto" : b.vers[0].actions.some(([, t]) => /^Enacted without the Mayor/.test(t))
    ? "Enacted without the Mayor's signature" : b.vers[0].actions.some(([, t]) => /^Signed by the Mayor/.test(t)) ? "Signed by the Mayor" : "Enacted"),
  voteWhat: (v) => (v.kind === "F" && v.committee ? `${esc(v.committee)}` : ""),

  // A Council Period runs from noon January 2 of the odd year to noon January 2 two years later (Council Rule 2(13); the
  // Council is in recess from December 23, so the code ends it December 31); the Council meets all year, with a summer
  // recess (mid-July to mid-September). Bills without a final reading by the end of the period lapse (Rule 418).
  opens: (year) => `${year}-01-02`,
  sessionEnds: (session) => `${session + 1}-12-31`,
  floorVotesEnd: false,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The District's legal holidays (D.C. Code 1-612.02 and 28-2701), each moved to Friday or Monday when it falls on a
  // weekend (next year's January 1 on a Saturday: Friday, December 31, 1-612.02(b)(1)); Inauguration Day (January 20
  // after a presidential election) moves only from a Sunday, to Monday (1-612.02(c)).
  holidays(y) {
    const iso = (m, d) => `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    const nth = (m, wd, n) => { const t = new Date(y, m - 1, 1); t.setDate(1 + ((wd - t.getDay() + 7) % 7) + 7 * (n - 1)); return iso(m, t.getDate()); };
    const last = (m, wd) => { const t = new Date(y, m, 0); t.setDate(t.getDate() - ((t.getDay() - wd + 7) % 7)); return iso(m, t.getDate()); };
    const fixed = (m, d) => { const t = new Date(y, m - 1, d), w = t.getDay(); if (w === 6) t.setDate(d - 1); if (w === 0) t.setDate(d + 1); return iso(t.getMonth() + 1, t.getDate()); };
    const out = [fixed(1, 1), new Date(y + 1, 0, 1).getDay() === 6 ? iso(12, 31) : null, nth(1, 1, 3), nth(2, 1, 3), fixed(4, 16), last(5, 1), fixed(6, 19), fixed(7, 4), nth(9, 1, 1), nth(10, 1, 2), fixed(11, 11), nth(11, 4, 4), fixed(12, 25)];
    if ((y - 1) % 4 === 0) out.push(iso(1, new Date(y, 0, 20).getDay() === 0 ? 21 : 20));
    return out;
  },
  // Days counted without Saturdays, Sundays and holidays.
  plusWorkdays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d);
    const day = () => `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
    while (n > 0) { t.setDate(t.getDate() + 1); if (t.getDay() !== 0 && t.getDay() !== 6 && !STATE.holidays(t.getFullYear()).includes(day())) n--; }
    return day();
  },
  // The Mayor has 10 days, not counting Saturdays, Sundays and holidays, after an act is presented to sign or veto it; an
  // act not returned in time is enacted without the signature, unless a Council recess of 10 days or more prevents its
  // return (Home Rule Act sec. 404(e), D.C. Code 1-204.04(e); the Secretary receives returns in recesses: Rule 306(c)).
  govDeadline: (iso) => (iso ? STATE.plusWorkdays(iso, 10) : null),
  dueLabel: () => "Mayor's decision due (10 days, not counting Saturdays, Sundays and holidays)",

  passedBothText: "Passed the Council",
  // (The watchlist's heading for these: the state one said "Passed both houses: deadline" with the end of the term; 2026-12-25.)
  passedBothHead: "Passed the Council: the Mayor's turn",
  passedBothBy: (session) => `${session + 1}-12-31`,
  passedBothNote: (live) => live ? "Not yet sent to the Mayor" : "Never sent to the Mayor",
  // Under "Not yet sent to the Mayor" in the sidebar (tracker.html's renderPipeline()): the Mayor has 10
  // days, not counting Saturdays, Sundays and holidays (D.C. Code sec. 1-204.04(e)).
  waitingLine: (live) => live ? "Once sent, the Mayor has 10 working days to sign or veto" : "",
  passedBothGroup: ["Before the Mayor's deadline", () => "After its final reading an act goes to the Mayor, usually within a few weeks; the Mayor then has 10 working days to sign or veto it."],
  passedBothNext: () => ({
    what: "it goes to the Mayor, who has 10 days to sign or veto it; then Congress has a chance to block it.",
    term: "10 days",
    tip: "Not counting weekends and holidays. An act the Mayor doesn't return is enacted without the signature. Overriding a veto takes two-thirds of the Councilmembers present and voting. The act becomes law after 30 days of Congress's session (60 for criminal law) unless Congress blocks it.",
    gov: ["sign it", "veto it"],
    reps: ["urge the Mayor to sign it", "urge the Mayor to veto it"],
  }),
  diesAfterFloor: () => "The Council Period has ended, so it died; a bill has to be introduced again in the next Council Period.",
  outOfTimeLine: "Died when the Council Period ended",

  heldLabel: "Held in committee",
  heldTip: "The committee never marked it up. Most bills stay in committee until the Council Period ends.",
  heldNote: "the committee never marked it up.",
  // A bill withdrawn, postponed indefinitely, or voted down at a reading says so.
  endedNote(b) {
    if (b.stage > 1) return null;
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Withdrawn|WITHDRAWN|Postponed Indefinitely|Tabled|(?:First|Final) reading failed)/.test(t));
    if (k < 0) return null;
    const t = texts[k], d = fmtDate(acts[k][0]);
    // (A later reading that passed undoes a failed one.)
    if (/failed/.test(t) && texts.slice(k + 1).some((x) => /^(?:First|Final) reading/.test(x) && !/failed/.test(x))) return null;
    if (/^withdrawn/i.test(t)) return { status: "Withdrawn", when: `Withdrawn on ${d}.`, tail: "That ends it." };
    if (/^(Postponed Indefinitely|Tabled)/.test(t)) return { status: "Postponed indefinitely", when: `Postponed indefinitely by the Council on ${d}.`, tail: "That ends it for this Council Period." };
    return { status: "Voted down", when: `${t} on ${d}.`, tail: "That ends it for this Council Period." };
  },

  committeeNext: {},
  chairAsks: {},

  between: () => false,
  // The note above the bill list once a Council Period has ended (empty while it runs).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y))
      return `${STATE.ls(y)} is over. Bills that didn't pass their final reading died; acts already sent to Congress can still become law.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `${STATE.ls(raw.session)} begins ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} Council Period</a>` : ""}`,

  // The two-year calendar.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o = STATE.opens(Y), e = STATE.sessionEnds(Y);
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      leg: [["", o, `${Y}-07-14`, "Meets"], ["light", `${Y}-07-15`, `${Y}-09-14`, "Summer recess"], ["", `${Y}-09-15`, `${Y + 1}-07-14`, "Meets"], ["light", `${Y + 1}-07-15`, `${Y + 1}-09-14`, "Summer recess"], ["", `${Y + 1}-09-15`, e, "Meets"]],
      gov: [["light", o, e, "Signs or vetoes acts (10 working days each)"]],
      events: [
        [o, "up", LEG, MDY(o), "A new Council Period begins; the Council adopts its rules and committees."],
        [`${Y}-03-20`, "down", LEG, `March ${Y}`, "The Mayor sends the budget for the next fiscal year (October to September)."],
        [`${Y}-06-01`, "up", LEG, `May–June ${Y}`, "The Council votes on the budget and its Budget Support Act."],
        [`${Y}-08-01`, "down", LEG, `July–September ${Y}`, "Summer recess; committees hold few hearings."],
        [`${Y + 1}-06-01`, "up", LEG, `May–June ${Y + 1}`, "The second year's budget."],
        [e, "down", LEG, `January 2, ${Y + 2}`, "The Council Period ends. Bills that didn't pass die; acts already passed go on to the Mayor and Congress."],
      ],
      note: "The Council holds a legislative meeting about once a month, where bills get their first and final readings.",
    };
  },
  waitingHead: "On the way to the Mayor",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `${STATE.ls(s)} ends January 2, ${s + 2}`,

  commIntro: [
    ["Most bills go to a committee.", "The Chairman refers each bill to one of the Council's committees (some to two, one after the other). The committee holds a public hearing, then marks it up: it votes on its own version and a report. Most bills never get a mark-up."],
    ["Then the Committee of the Whole.", "Every bill a committee approves goes to the Committee of the Whole, all 13 members with the Chairman presiding, which puts it on the agenda of a legislative meeting for its first reading."],
  ],
  stageWords: {
    pipe: ["In committee", "Before the full Council", "", "Passed the Council", "On the Mayor's desk", "Enacted", "Vetoed"],
    long: ["In committee", "Before the full Council", "", "Passed the Council", "On the Mayor's desk", "Enacted", "Vetoed"],
    chart: ["In committee", "Full Council", "", "Passed", "Mayor's desk", "Enacted", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Introduced", ...v.slice(1)]])); },
    final: {
      pipe: ["Died in committee", "Died before final reading", "", "Passed the Council", "Sent to the Mayor", "Enacted", "Vetoed"],
      long: ["Died in committee", "Died before final reading", "", "Passed the Council", "Sent to the Mayor, no action recorded", "Enacted", "Vetoed"],
      chart: ["Died in committee", "Died before final reading", "", "Passed", "Sent, no action", "Enacted", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which may hold a public hearing and then mark it up (vote on its version and report).",
    "Before the full Council: approved by its committee, or kept by the Council, and waiting for its first or final reading at a legislative meeting. Every bill is read and voted on twice, at least 13 days apart.",
    "",
    "Passed its final reading. It goes to the Mayor next.",
    "With the Mayor, who has 10 days (not counting Saturdays, Sundays and holidays) to sign or veto it.",
    "Enacted: signed by the Mayor, or not returned in 10 days, or passed over a veto. It becomes law after Congress's review: 30 days of Congress's session, 60 for criminal law.",
    "Vetoed by the Mayor. Overriding takes two-thirds of the Councilmembers present and voting.",
  ],
  pastStageTips: [
    "Never marked up by its committee before the Council Period ended.",
    "Approved by its committee, but never passed its final reading.",
    "",
    "Passed the Council but was never sent to the Mayor.",
    "Sent to the Mayor; no signature or veto is recorded.",
  ],
  outOfTime: "This Council Period is over. Bills that didn't pass have to be introduced again in the next one.",
  oddsExits: ["Died in committee", "Died before final reading"],
  fateLabels: { committee: "Died in committee", floor: "Died before final reading" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { B: "Committee of the Whole" },
  secondCommittee: "Bills that cost money must have their cost paid for in the budget before they take effect (“subject to appropriations”); the Committee of the Whole handles the budget.",
};
