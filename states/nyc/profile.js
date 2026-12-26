// New York City: the page's settings and rules particular to the City Council (2026-12-20, the first city; the model is the
// District of Columbia's profile.js). build_data.py puts this file into every page, just before the main script; tracker.html
// reads it as STATE.
// The Council has one house (`houses` has one entry, "I": its local law bills are "Int 1252-2026", kept as INT1252), and
// the Mayor signs or vetoes (`executive`). The City Charter: the Mayor holds a public hearing on each local law and has 30
// days after it is presented to sign or veto it; one not returned in 30 days becomes law ("City Charter Rule Adopted",
// sec. 37(b)); two-thirds of all the members (34 of 51) can override a veto within 30 days (sec. 37(b)).
const STATE = {
  code: "nyc",
  name: "New York City",
  // "How a bill becomes law in New York City".
  inName: "New York City",
  abbr: "NYC",
  repsWord: "Council Member",
  placeTag: "For one place",
  city: true,
  // Numbers shown as the Council writes them, "Int 1252" (tracker.html's SN(), billfacts.js's numText()).
  spacedNums: true,
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced$|Referred to |Returned to the Council by the Mayor|Public hearing scheduled)/,
  publicSite: "https://statebilltracker.org/nyc/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { I: "Council" },
  executive: { the: "the Mayor", The: "The Mayor", office: "Mayor's office", title: "Mayor", dear: "Dear Mayor," },
  // The picture at the top of How (tracker.html's renderHowPic()).
  trackVote: ["The Council votes", "at a Stated Meeting"],
  unsigned: [{ law: "No action in 30 days: law", tip: "A bill the Mayor neither signs nor vetoes within 30 days becomes law without the signature. That's the most common route." }],
  overrideDays: 30,   // (tracker.html's overrideLate(): Charter sec. 37(b))
  override: { t: "Two-thirds can override", tip: "Two-thirds of all the Council Members, 34 of 51, within 30 days of the veto reaching the Council." },
  howCap: "The Council has one house, so a bill takes one track: a committee, then the full Council, then the Mayor.",
  titles: { I: "Council Member" },
  memberWords: { I: "Council Member" },
  greetings: { I: "Council Member" },
  bodyName: "the Council",
  // A session is a Council term: 2, 2, then 4 years around each redistricting (2022–23, 2024–25, 2026–29; profile.py's
  // session_years(), checked 2026-12-20 in Legistar's numbering). Bills are numbered afresh at its start and die at its end.
  lastYear: (s) => ([2002, 2004, 2022, 2024].includes(s) ? s + 1 : s + 3),
  years: 4,  // (the longest; each session's own length is lastYear())
  // How a session is written: 2026–29.
  sessionLabel: (s) => `${s}–${String(STATE.lastYear(s)).slice(2)}`,
  ls: (s) => `the ${STATE.sessionLabel(s)} session`,
  // (Checked 2026-12-20: the Mayor's office lists no phone line, only this form and mail to City Hall, New York, NY 10007.)
  govReach: `<a href="https://www.nyc.gov/mayors-office/contact-the-mayor" target="_blank" rel="noopener" data-contact="online|governor">Write to the Mayor</a>`,
  noSignatures: false,
  districtWord: "District",
  seatText: (h, d) => `District ${d}`,
  signedWords: "signed",
  distPhrase: (h, d) => `Council District ${d}`,
  // The bill panel's "Or speak up at the hearing" row (tracker.html's testifyRow()): the Council takes testimony at its
  // committee hearings, in person, by video or in writing (council.nyc.gov/testify).
  testify: {
    head: (day) => `Or speak up at the ${day} hearing`,
    desc: "Sign up to testify, or send written testimony, on the Council's page.",
    button: "Testify",
    url: (b, v, meet) => (meet.kind === "hearing" ? "https://council.nyc.gov/testify/" : null),
    tip: "You don't have to speak. You can register to testify in person or by video, or send your testimony in writing; it becomes part of the hearing's record.",
  },
  hearingVotesLater: true,  // a committee usually votes at a later meeting than its hearing
  townWord: "Neighborhood",
  // Find by address (2026-12-21, the owner): the Census geocoder doesn't know Council districts, so the city's own
  // services: NYC Planning's GeoSearch turns the address into a point, and NYC Open Data's Council district map (dataset
  // mkqi-d8x3, water areas included, so a point at the shore still falls in a district) names the district it's in. Both
  // answer web pages (CORS) without a key; the address goes to GeoSearch only, the point to Open Data. (at: {lat, lon}
  // from "Use my location".) Answers the district number, null when not found, or "unavailable".
  addressLookup: true,
  lookupWhere: "New York City",
  addressHint: "Street address and borough, or ZIP code",
  lookupNotFound: "Add the borough or ZIP code (several streets share a name), or choose from the list below.",
  async lookUp(address, at) {
    try {
      let lon, lat;
      if (at) ({ lon, lat } = at);
      else {
        const r = await fetch(`https://geosearch.planninglabs.nyc/v2/search?size=1&text=${encodeURIComponent(address)}`);
        if (!r.ok) return "unavailable";
        const f = (await r.json()).features?.[0];
        // (Only an address or a building: a street or neighborhood name alone is too rough for a district.)
        if (!f || !f.properties?.housenumber) return null;
        // GeoSearch knows only the city and always answers with its best match: "250 Broadway" alone came back as
        // Brooklyn's, not Manhattan's, and "10 Main Street, Albany NY" as Brooklyn's Main Street. So the address must
        // name its ZIP code, borough or neighborhood, and the match must agree with it.
        const pr = f.properties, said = address.toLowerCase();
        const zip = (address.match(/\b(\d{5})(?:-\d{4})?\b/) || [])[1];
        const boro = { manhattan: "Manhattan", "new york, ny": "Manhattan", "new york ny": "Manhattan", brooklyn: "Brooklyn",
          queens: "Queens", bronx: "Bronx", "staten island": "Staten Island" };
        const named = Object.keys(boro).find((k) => said.includes(k));
        const hood = pr.neighbourhood && said.includes(pr.neighbourhood.toLowerCase());
        if (zip ? zip !== pr.postalcode : named ? boro[named] !== pr.borough : !hood) return null;
        [lon, lat] = f.geometry.coordinates;
      }
      const q = `$select=coun_dist&$where=${encodeURIComponent(`intersects(the_geom,'POINT(${+lon} ${+lat})')`)}`;
      const r = await fetch(`https://data.cityofnewyork.us/resource/mkqi-d8x3.json?${q}`);
      if (!r.ok) return "unavailable";
      const d = +(await r.json())[0]?.coun_dist;
      return d >= 1 && d <= 51 ? d : null;
    } catch (e) {
      return "unavailable";
    }
  },
  findReps: "https://council.nyc.gov/districts/",

  lawText(b) {
    return "";
  },

  // The Council's Legislative Research Center page for each bill (a version's `link`).
  official: (p, s = DATA.session) => `Int ${String(+p.slice(3)).padStart(4, "0")}-${s}`,
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    return "https://legistar.council.nyc.gov/Legislation.aspx";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `The Council's page for this bill: text, committee report, fiscal impact and votes`)).join("<br>");
  },
  lawLine: (b) => {
    const t = b.vers[0].actions.map(([, x]) => x);
    return t.some((x) => /^Veto overridden/.test(x)) ? "Became law over the Mayor's veto"
      : t.some((x) => /^Became law without the Mayor/.test(x)) ? "Became law without the Mayor's signature"
      : t.some((x) => /^Signed into law/.test(x)) ? "Signed by the Mayor" : "Became law";
  },
  voteWhat: (v) => (v.kind === "F" && v.committee && v.committee !== "Council vote" ? `${esc(v.committee)}` : ""),

  // A session runs from January 1 of its first year to December 31 of its last (STATE.lastYear()); the Council meets all
  // year, with an August recess. Bills that haven't become law die.
  opens: (year) => `${year}-01-01`,
  sessionEnds: (session) => `${STATE.lastYear(session)}-12-31`,
  floorVotesEnd: false,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The Mayor has 30 days after a local law is presented (City Charter sec. 37(b)).
  govDeadline: (iso) => (iso ? STATE.plusDays(iso, 30) : null),
  dueLabel: () => "Mayor's decision due (30 days)",

  passedBothText: "Passed the Council",
  // (The watchlist's heading for these: the state one said "Passed both houses: deadline" with the end of the term; 2026-12-25.)
  passedBothHead: "Passed the Council: the Mayor's turn",
  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the Mayor" : "Never sent to the Mayor",
  waitingLine: (live) => live ? "Once sent, the Mayor has 30 days to sign or veto" : "",
  passedBothGroup: ["Before the Mayor's deadline", () => "After the Council passes a bill it goes to the Mayor, who has 30 days to sign or veto it (signing comes after a public hearing)."],
  passedBothNext: () => ({
    what: "it goes to the Mayor, who has 30 days to sign or veto it (signing comes after a public hearing).",
    term: "30 days",
    tip: "A bill the Mayor doesn't sign or veto in 30 days becomes law without the signature. Overriding a veto takes 34 of the 51 Council Members.",
    gov: ["sign it", "veto it"],
    reps: ["urge the Mayor to sign it", "urge the Mayor to veto it"],
  }),
  diesAfterFloor: () => "The session has ended, so it died; a bill has to be introduced again in the next session.",
  outOfTimeLine: "Died when the session ended",

  heldLabel: "Held in committee",
  heldTip: "The committee never voted on it. Most bills stay in committee until the session ends.",
  heldNote: "the committee never voted on it.",
  endedNote(b) {
    if (b.stage > 1) return null;
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Withdrawn|Failed in the Council|Not approved by)/.test(t));
    if (k < 0) return null;
    const d = fmtDate(acts[k][0]);
    if (/^Withdrawn/.test(texts[k])) return { status: "Withdrawn", when: `Withdrawn on ${d}.`, tail: "That ends it." };
    return { status: "Voted down", when: `${texts[k]} on ${d}.`, tail: "That ends it for this session." };
  },

  committeeNext: {},
  chairAsks: {},

  between: () => false,
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y))
      return `The ${STATE.sessionLabel(y)} session ended December 31, ${STATE.lastYear(y)}. Bills that didn't become law died; the Mayor can still act on bills already sent.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.sessionLabel(raw.session)} session begins ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to ${span(LATEST)}</a>` : ""}`,

  // The session's calendar (two or four years). The city's fiscal year runs July to June: the Mayor's preliminary budget in January, the
  // executive budget in April, adoption by June 30 (City Charter secs. 236, 249, 254).
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o = STATE.opens(Y), e = STATE.sessionEnds(Y);
    const YRS = Array.from({ length: STATE.lastYear(Y) - Y + 1 }, (_, i) => Y + i);
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      // (The August recesses as plain gaps, and one budget line, so four years' labels don't run together: 2026-12-20.)
      leg: YRS.flatMap((y, i) => [["", i ? `${y - 1}-09-01` : o, `${y}-07-31`, "Meets"], ["light", `${y}-08-01`, `${y}-08-31`, ""]])
        .concat([["", `${STATE.lastYear(Y)}-09-01`, e, "Meets"]]),
      gov: [["light", o, e, "Signs or vetoes bills (30 days each)"]],
      events: [
        [o, "up", LEG, MDY(o), "A new session begins."],
        [`${Y}-06-30`, "up", LEG, "By June 30 each year", "The Council adopts the city's budget for the year from July, usually in late June, after the Mayor's preliminary budget (by January 16) and executive budget (by April 26)."],
        [e, "down", LEG, MDY(e), "The session ends. Bills that haven't become law die; bills already sent to the Mayor can still be signed."],
      ],
      note: "The full Council votes at its Stated Meetings, usually twice a month; committees hold hearings and vote in between.",
    };
  },
  waitingHead: "On the way to the Mayor",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `The ${STATE.sessionLabel(s)} session ends December 31, ${STATE.lastYear(s)}`,

  commIntro: [
    ["Most bills go to a committee.", "The Speaker refers each bill to one of the Council's committees. The committee may hold a public hearing, and may later vote on it, often in an amended version. Most bills never get a committee vote."],
    ["Then the full Council.", "A bill the committee approves usually goes to the full Council's next Stated Meeting, often the same day."],
  ],
  stageWords: {
    pipe: ["In committee", "Approved by committee", "", "Passed the Council", "With the Mayor", "Became law", "Vetoed"],
    long: ["In committee", "Waiting for the full Council's vote", "", "Passed the Council", "With the Mayor", "Became law", "Vetoed"],
    chart: ["In committee", "Committee", "", "Passed", "Mayor", "Law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Introduced", ...v.slice(1)]])); },
    final: {
      pipe: ["Died in committee", "Died before the Council's vote", "", "Passed the Council", "Sent to the Mayor", "Became law", "Vetoed"],
      long: ["Died in committee", "Died before the Council's vote", "", "Passed the Council", "Sent to the Mayor, no action recorded", "Became law", "Vetoed"],
      chart: ["Died in committee", "Died before vote", "", "Passed", "Sent, no action", "Law", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which may hold a public hearing and then vote on it.",
    "Approved by its committee and waiting for the full Council's vote at a Stated Meeting.",
    "",
    "Passed the full Council. It goes to the Mayor next.",
    "With the Mayor, who has 30 days to sign or veto it.",
    "Became law: signed by the Mayor, or not acted on in 30 days, or passed over a veto.",
    "Vetoed by the Mayor. Overriding takes 34 of the 51 Council Members, within 30 days of the veto reaching the Council.",
  ],
  pastStageTips: [
    "Never voted on by its committee before the session ended.",
    "Approved by its committee, but never voted on by the full Council.",
    "",
    "Passed the Council but was never sent to the Mayor.",
    "Sent to the Mayor; no signature or veto is recorded.",
  ],
  outOfTime: "This session is over. Bills that didn't become law have to be introduced again in the next one.",
  oddsExits: ["Died in committee", "Died before the Council's vote"],
  fateLabels: { committee: "Died in committee", floor: "Died before the Council's vote" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { I: "Finance" },
  secondCommittee: "",
};
