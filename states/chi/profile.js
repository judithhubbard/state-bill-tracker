// Chicago: the page's settings and rules particular to the City Council (2026-12-21, the second city; the model is New
// York City's profile.js). build_data.py puts this file into every page, just before the main script; tracker.html reads
// it as STATE.
// The Council has one house (`houses` has one entry, "O": its ordinances are "O2025-0017549", kept as O20250017549), and
// the Mayor can veto (`executive`). Most ordinances take effect without the Mayor's signature: a veto is read to the
// Council at its next regular meeting at least five days after passage, and two-thirds of all the members (34 of 50) can
// override it (65 ILCS 20/21-16). Alderpersons are elected without party labels (`nonpartisan`, as Nebraska's senators).
// (Its 13-letter numbers need smaller type on a phone: tracker.html's html.longnums.)
if (typeof document !== "undefined") document.documentElement.classList.add("longnums");
const STATE = {
  code: "chi",
  name: "Chicago",
  // "How a bill becomes law in Chicago".
  inName: "Chicago",
  abbr: "CHI",
  repsWord: "Alderperson",
  placeTag: "For one place",
  city: true,
  nonpartisan: true,
  // Nothing is sent to the Mayor: a passed ordinance stays "Passed the Council" (stage 3) until the Council's next meeting
  // without a veto makes it law, so no "With the Mayor" box (tracker.html's renderPipeline()).
  noDesk: true,
  // Numbers shown as the Clerk writes them, "O2025-0017549" (tracker.html's SN(), billfacts.js's numText()).
  spacedNums: true,
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced$|Referred to |Published in the Council's pamphlet)/,
  publicSite: "https://statebilltracker.org/chi/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { O: "Council" },
  executive: { the: "the Mayor", The: "The Mayor", office: "Mayor's office", title: "Mayor", dear: "Dear Mayor," },
  // The picture at the top of How (tracker.html's renderHowPic()).
  trackVote: ["The Council votes", "at its monthly meeting"],
  unsigned: [{ law: "No veto: law", tip: "Most ordinances take effect without the Mayor's signature. A veto has to reach the Council at its next regular meeting at least five days after the vote." }],
  vetoFinal: true,   // (tracker.html's overrideLate(): a vetoed ordinance's record is closed once the Council has acted)
  override: { t: "Two-thirds can override", tip: "Two-thirds of all the alderpersons, 34 of 50." },
  howCap: "The Council has one house, so an ordinance takes one track: a committee, then the full Council. The Mayor can veto it.",
  titles: { O: "Alderperson" },
  memberWords: { O: "Alderperson" },
  greetings: { O: "Alderperson" },
  bodyName: "the Council",
  // A session is a Council term: four years from the inauguration in May after the city election (2019–23, 2023–27;
  // terms.py). Ordinances not passed by its end are filed.
  lastYear: (s) => s + 4,
  years: 5,
  // How a session is written: 2023–27.
  sessionLabel: (s) => `${s}–${String(s + 4).slice(2)}`,
  ls: (s) => `the ${STATE.sessionLabel(s)} term`,
  govReach: `<a href="https://www.chicago.gov/city/en/depts/mayor/supp_info/contact-us.html" target="_blank" rel="noopener" data-contact="online|governor">Write to the Mayor</a>`,
  noSignatures: true,
  districtWord: "Ward",
  seatText: (h, d) => `Ward ${d}`,
  signedWords: "signed",
  distPhrase: (h, d) => `Ward ${d}`,
  // Committees take public comment at their meetings, in person or in writing before a deadline the notice gives.
  testify: {
    head: (day) => `Or speak up at the ${day} meeting`,
    desc: "Committees take public comment at their meetings, in person or in writing; the meeting's notice gives the deadline.",
    button: "Meetings",
    url: (b, v, meet) => (meet.kind === "hearing" ? "https://chicityclerkelms.chicago.gov/Meetings/" : null),
    tip: "Written comments become part of the committee's record. The notice for each meeting gives the deadline for sending them.",
  },
  hearingVotesLater: false,
  townWord: "Community area",
  addressLookup: false,
  findReps: "https://www.chicago.gov/city/en/depts/mayor/iframe/lookup_ward_and_alderman.html",

  lawText(b) {
    return "";
  },

  // The City Clerk's page for each ordinance (a version's `link`).
  official: (p) => `O${p.slice(1, 5)}-${p.slice(5)}`,
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    return "https://chicityclerkelms.chicago.gov/";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `The City Clerk's page for this ordinance: its text, history and votes`)).join("<br>");
  },
  lawLine: (b) => {
    const t = b.vers[0].actions.map(([, x]) => x);
    return t.some((x) => /^Signed by the Mayor/.test(x)) ? "Signed by the Mayor" : "Became law";
  },
  voteWhat: (v) => (v.kind === "F" && v.committee && v.committee !== "Council vote" ? `${esc(v.committee)}` : ""),

  // A term runs from the inauguration (the third Monday of May) to the day before the next one.
  opens: (year) => ({ 2019: "2019-05-20", 2023: "2023-05-15" }[year] || STATE.thirdMonday(year)),
  thirdMonday(year) {
    const d = new Date(year, 4, 15);
    while (d.getDay() !== 1) d.setDate(d.getDate() + 1);
    return `${year}-05-${String(d.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => STATE.plusDays(STATE.opens(session + 4), -1),
  floorVotesEnd: false,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // No fixed number of days: a veto comes at the Council's next regular meeting at least five days after passage.
  govDeadline: () => null,
  dueLabel: () => "Mayor's veto due by the next Council meeting",

  passedBothText: "Passed the Council",
  // (The watchlist's heading for these: the state one said "Passed both houses: deadline" with the end of the term; 2026-12-25.)
  passedBothHead: "Passed the Council: the Mayor's turn",
  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "The Mayor can still veto it" : "",
  waitingLine: (live) => live ? "Unless the Mayor vetoes it by the Council's next meeting, it takes effect" : "",
  passedBothGroup: ["Before the Mayor's deadline", () => "After the Council passes an ordinance, the Mayor can veto it at the Council's next regular meeting; otherwise it takes effect."],
  passedBothNext: () => ({
    what: "the Mayor can veto it at the Council's next regular meeting; otherwise it takes effect.",
    term: "next regular meeting",
    tip: "A veto has to reach the Council at its next regular meeting at least five days after the vote. Overriding it takes 34 of the 50 alderpersons.",
    gov: ["let it stand", "veto it"],
    reps: ["urge the Mayor not to veto it", "urge the Mayor to veto it"],
  }),
  diesAfterFloor: () => "The term has ended, so it died; an ordinance has to be introduced again in the next term.",
  outOfTimeLine: "Died when the term ended",

  heldLabel: "Held in committee",
  heldTip: "The committee never recommended it. Most ordinances that don't pass stay in committee until the term ends.",
  heldNote: "the committee never recommended it.",
  endedNote(b) {
    if (b.stage > 1) return null;
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Withdrawn|Failed in the Council|Recommended not to pass)/.test(t));
    if (k < 0) return null;
    const d = fmtDate(acts[k][0]);
    if (/^Withdrawn/.test(texts[k])) return { status: "Withdrawn", when: `Withdrawn on ${d}.`, tail: "That ends it." };
    if (/^Recommended not/.test(texts[k])) return null;
    return { status: "Voted down", when: `${texts[k]} on ${d}.`, tail: "That ends it for this term." };
  },

  committeeNext: {},
  chairAsks: {},

  between: () => false,
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y))
      return `The ${STATE.sessionLabel(y)} term ended ${fmtDate(STATE.sessionEnds(y))}. Ordinances that hadn't passed died.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.sessionLabel(raw.session)} term begins ${fmtDate(STATE.opens(raw.session))}. Ordinances appear here as they're introduced. Ordinances you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to ${span(LATEST)}</a>` : ""}`,

  // The term's calendar. The city's fiscal year is the calendar year: the Mayor proposes a budget in the fall and the
  // Council adopts it by December 31.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o = STATE.opens(Y), e = STATE.sessionEnds(Y);
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      leg: [["", o, e, "Meets about monthly"]],
      gov: [["light", o, e, "Can veto ordinances"]],
      events: [
        [o, "up", LEG, MDY(o), "A new term begins: the Mayor and alderpersons elected that spring take office."],
        // (The second December of the term: the first one's dot sat on the bar's words, 2026-12-22.)
        [`${Math.min(+Y + 1, +e.slice(0, 4) - 1)}-12-31`, "up", LEG, "By December 31 each year", "The Council adopts the city's budget for the next year, after the Mayor proposes it in the fall."],
        [e, "down", LEG, MDY(e), "The term ends. Ordinances that haven't passed die."],
      ],
      note: "The full Council usually meets once a month; committees meet in between.",
    };
  },
  waitingHead: "Passed, the Mayor can still veto",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `The ${STATE.sessionLabel(s)} term ends ${fmtDate(STATE.sessionEnds(s))}`,

  commIntro: [
    ["Most ordinances go to a committee.", "The Council refers each ordinance to one of its committees. The committee may take public comment and vote to recommend it, often in a substitute version."],
    ["Then the full Council.", "An ordinance the committee recommends goes to the full Council's next meeting. Two members can put off the vote to the following meeting (\"deferred and published\")."],
  ],
  stageWords: {
    pipe: ["In committee", "Recommended by committee", "", "Passed the Council", "With the Mayor", "Became law", "Vetoed"],
    long: ["In committee", "Waiting for the full Council's vote", "", "Passed; the Mayor can still veto it", "With the Mayor", "Became law", "Vetoed"],
    chart: ["In committee", "Committee", "", "Passed", "Mayor", "Law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Introduced", ...v.slice(1)]])); },
    final: {
      pipe: ["Died in committee", "Died before the Council's vote", "", "Passed the Council", "Passed the Council", "Became law", "Vetoed"],
      long: ["Died in committee", "Died before the Council's vote", "", "Passed the Council", "Passed the Council", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died before vote", "", "Passed", "Passed", "Law", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which may take public comment and then vote to recommend it.",
    "Recommended by its committee and waiting for the full Council's vote.",
    "",
    "Passed the full Council. The Mayor can still veto it, at the Council's next regular meeting at least five days after the vote; otherwise it takes effect.",
    "With the Mayor.",
    "Law: passed, and not vetoed (or signed by the Mayor).",
    "Vetoed by the Mayor. Overriding takes 34 of the 50 alderpersons.",
  ],
  pastStageTips: [
    "Never recommended by its committee before the term ended.",
    "Recommended by its committee, but never voted on by the full Council.",
    "",
    "Passed the Council.",
    "Passed the Council.",
  ],
  outOfTime: "This term is over. Ordinances that didn't pass have to be introduced again in the next one.",
  oddsExits: ["Died in committee", "Died before the Council's vote"],
  fateLabels: { committee: "Died in committee", floor: "Died before the Council's vote" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { O: "Finance" },
  secondCommittee: "",
};
