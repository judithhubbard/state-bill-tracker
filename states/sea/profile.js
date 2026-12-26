// Seattle: the page's settings and rules particular to the City Council (2026-12-23, the third city; the models are New
// York City's and Chicago's profile.js). build_data.py puts this file into every page, just before the main script;
// tracker.html reads it as STATE.
// The Council has one house (`houses` has one entry, "C": its bills are "CB 121276", kept as CB121276) of nine members,
// seven by district and two citywide (Positions 8 and 9: `atLarge`), elected without party labels (`nonpartisan`). The
// Mayor signs or vetoes (`executive`): a passed bill goes back to the City Clerk within 10 calendar days whatever the
// Mayor does, and one returned unsigned becomes law; at least 6 of the 9 can override a veto (the City Clerk's "How a
// Bill Becomes a Law"; City Charter, Art. IV, sec. 12).
const STATE = {
  code: "sea",
  name: "Seattle",
  // "How a bill becomes law in Seattle".
  inName: "Seattle",
  abbr: "SEA",
  repsWord: "Councilmember",
  placeTag: "For one place",
  city: true,
  nonpartisan: true,
  // Numbers shown as the Clerk writes them, "CB 121276" (tracker.html's SN(), billfacts.js's numText()).
  spacedNums: true,
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced and referred|Referred to |Sent to the Council by the Mayor|Discussed in )/,
  publicSite: "https://statebilltracker.org/sea/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { C: "Council" },
  executive: { the: "the Mayor", The: "The Mayor", office: "Mayor's office", title: "Mayor", dear: "Dear Mayor," },
  // The picture at the top of How (tracker.html's renderHowPic()).
  trackVote: ["The Council votes", "at its weekly meeting"],
  unsigned: [{ law: "Returned unsigned: law", tip: "The Mayor can let a bill become law without signing it. Whatever the Mayor does, the bill goes back to the City Clerk within 10 days." }],
  override: { t: "Two-thirds can override", tip: "At least 6 of the 9 Councilmembers." },
  howCap: "The Council has one house, so a bill takes one track: a committee, then the full Council, then the Mayor.",
  titles: { C: "Councilmember" },
  memberWords: { C: "Councilmember" },
  greetings: { C: "Councilmember" },
  bodyName: "the Council",
  // A session is a two-year Council period from January of an even year (profile.py). Bills don't die at its end: one
  // still open is shown in the next period.
  lastYear: (s) => s + 1,
  years: 2,
  // How a session is written: 2026–27.
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  ls: (s) => `the ${STATE.sessionLabel(s)} Council`,
  govReach: `<a href="https://www.seattle.gov/mayor/contact" target="_blank" rel="noopener" data-contact="online|governor">Write to the Mayor</a> or call <a class="phone" href="tel:+12066844000" data-contact="call|governor">(206) 684-4000</a>`,
  noSignatures: false,
  districtWord: "District",
  seatText: (h, d) => (d >= 8 ? `Position ${d} (citywide)` : `District ${d}`),
  signedWords: "signed",
  distPhrase: (h, d) => (d >= 8 ? `Position ${d}` : `Council District ${d}`),
  // The two citywide members represent everyone (tracker.html's myReps(), renderTownReps()).
  atLarge: [8, 9],
  atLargeLine: (names) => `Everyone in Seattle also has the two Councilmembers elected citywide: ${names.join(" and ")}.`,
  // The bill panel's "Or speak up at the meeting" row (tracker.html's testifyRow()): committees and the full Council take
  // public comment on items on their agenda, in person or by phone; written comments go to council@seattle.gov.
  testify: {
    head: (day) => `Or speak up at the ${day} meeting`,
    desc: "Sign up to comment in person or by phone, or email the Council.",
    button: "Public comment",
    url: () => "https://www.seattle.gov/council/meetings/public-comment",
    tip: "Comment is taken on items on the meeting's agenda. Remote sign-up opens an hour before the meeting; each speaker gets up to 2 minutes. Written comments can go to council@seattle.gov.",
  },
  hearingVotesLater: true,  // a committee usually discusses a bill at one meeting and votes at the next
  townWord: "Neighborhood",
  // Find by address: the Census geocoder turns the address into a point (JSONP, as lists_pages/home.js), then the City of
  // Seattle's council district map on ArcGIS (Seattle_City_Council_Districts_including_Water, CORS, no key) names the
  // district holding it. The address goes to the Census only, the point to the City's map. A point outside Seattle has
  // no district. (at: {lat, lon} from "Use my location".) Answers the district number, null, or "unavailable".
  addressLookup: true,
  lookupWhere: "Seattle",
  addressHint: "Street address, Seattle",
  lookupNotFound: "Check the street address, or choose from the list below.",
  async lookUp(address, at) {
    const jsonp = (url) => new Promise((resolve, reject) => {
      const cb = `seaGeo${Date.now()}${Math.floor(Math.random() * 1e6)}`, s = document.createElement("script");
      const end = () => { clearTimeout(timer); delete window[cb]; s.remove(); };
      const timer = setTimeout(() => { end(); reject(new Error("timeout")); }, 15000);
      window[cb] = (data) => { end(); resolve(data); };
      s.onerror = () => { end(); reject(new Error("unavailable")); };
      s.src = `${url}&format=jsonp&callback=${cb}`;
      document.head.appendChild(s);
    });
    try {
      let lon, lat;
      if (at) ({ lon, lat } = at);
      else {
        // (Seattle added when the address doesn't name it, so "600 4th Ave" alone is Seattle's.)
        const full = /seattle|\b98\d{3}\b/i.test(address) ? address : `${address}, Seattle, WA`;
        const r = await jsonp(`https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=${encodeURIComponent(full)}&benchmark=Public_AR_Current`);
        const c = r?.result?.addressMatches?.[0]?.coordinates;
        if (!c) return null;
        [lon, lat] = [c.x, c.y];
      }
      const q = new URLSearchParams({ geometry: `${(+lon).toFixed(5)},${(+lat).toFixed(5)}`, geometryType: "esriGeometryPoint", inSR: "4326",
        spatialRel: "esriSpatialRelIntersects", outFields: "C_DISTRICT", returnGeometry: "false", f: "json" });
      const r = await fetch(`https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/Seattle_City_Council_Districts_including_Water/FeatureServer/1/query?${q}`);
      if (!r.ok) return "unavailable";
      const d = +(await r.json()).features?.[0]?.attributes?.C_DISTRICT;
      return d >= 1 && d <= 7 ? d : null;
    } catch (e) {
      return "unavailable";
    }
  },
  findReps: "https://maps.seattle.gov/find-your-district",

  lawText(b) {
    return "";
  },

  // The Clerk's Legislative Information Center page for each bill (a version's `link`).
  official: (p) => `CB ${p.slice(2)}`,
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    return "https://seattle.legistar.com/Legislation.aspx";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `The City Clerk's page for this bill: its text, summary and fiscal note, history and votes`)).join("<br>");
  },
  lawLine: (b) => {
    const t = b.vers[0].actions.map(([, x]) => x);
    return t.some((x) => /^Veto overridden/.test(x)) ? "Became law over the Mayor's veto"
      : t.some((x) => /^Returned unsigned/.test(x)) ? "Became law without the Mayor's signature"
      : t.some((x) => /^Signed by the Mayor/.test(x)) ? "Signed by the Mayor" : "Became law";
  },
  voteWhat: (v) => (v.kind === "F" && v.committee && v.committee !== "Council vote" ? `${esc(v.committee)}` : ""),

  // A period runs from January 1 of an even year to December 31 of the next. The Council meets all year (a two-week
  // recess in August); bills carry over into the next period.
  opens: (year) => `${year}-01-01`,
  sessionEnds: (session) => `${session + 1}-12-31`,
  floorVotesEnd: false,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The Mayor returns a passed bill to the City Clerk within 10 calendar days (signed, unsigned or vetoed).
  govDeadline: (iso) => (iso ? STATE.plusDays(iso, 10) : null),
  dueLabel: () => "Mayor's decision due (10 days)",

  passedBothText: "Passed the Council",
  // (The watchlist's heading for these: the state one said "Passed both houses: deadline" with the end of the term; 2026-12-25.)
  passedBothHead: "Passed the Council: the Mayor's turn",
  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet sent to the Mayor" : "Never sent to the Mayor",
  waitingLine: (live) => live ? "Once sent, the Mayor has 10 days to sign or veto" : "",
  passedBothGroup: ["Before the Mayor's deadline", () => "After the Council passes a bill it goes to the Mayor, who has 10 days to sign it, let it become law unsigned, or veto it."],
  passedBothNext: () => ({
    what: "it goes to the Mayor, who has 10 days to sign it, let it become law unsigned, or veto it.",
    term: "10 days",
    tip: "A bill the Mayor returns unsigned becomes law. Overriding a veto takes 6 of the 9 Councilmembers.",
    gov: ["sign it", "veto it"],
    reps: ["urge the Mayor to sign it", "urge the Mayor to veto it"],
  }),
  diesAfterFloor: () => "",
  outOfTimeLine: "Still open: bills carry over to the next Council",

  heldLabel: "Held in committee",
  heldTip: "The committee never voted on it. A bill the Council doesn't act on is eventually retired by the City Clerk.",
  heldNote: "the committee never voted on it.",
  endedNote(b) {
    if (b.stage > 1) return null;
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Withdrawn|Failed in the Council|Retired)/.test(t));
    if (k < 0) return null;
    const d = fmtDate(acts[k][0]);
    if (/^Retired/.test(texts[k])) return { status: "Retired", when: `Retired by the City Clerk on ${d}, without a vote.`, tail: "That ends it." };
    if (/^Withdrawn/.test(texts[k])) return { status: "Withdrawn", when: `Withdrawn on ${d}.`, tail: "That ends it." };
    return { status: "Voted down", when: `${texts[k]} on ${d}.`, tail: "That ends it." };
  },

  committeeNext: {},
  chairAsks: {},

  between: () => false,
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y))
      return `The ${STATE.sessionLabel(y)} Council period ended December 31, ${y + 1}. Bills still open then carry over and are shown with the newest period.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.sessionLabel(raw.session)} Council period begins ${fmtDate(STATE.opens(raw.session))}. Bills appear here as they're introduced. Bills you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to ${span(LATEST)}</a>` : ""}`,

  // The period's calendar. The city's fiscal year is the calendar year: the Mayor proposes a budget in late September and
  // the Council's Select Budget Committee reworks it before the Council adopts it in November.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o = STATE.opens(Y), e = STATE.sessionEnds(Y);
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      leg: [["", o, e, "Meets weekly"]],
      gov: [["light", o, e, "Signs or vetoes bills (10 days each)"]],
      events: [
        [o, "up", LEG, MDY(o), "A new Council period begins: members elected the November before take office, and the Council elects its President."],
        [`${Y}-11-25`, "up", LEG, "November each year", "The Council adopts the city's budget for the next year, after the Mayor proposes it in late September."],
        [e, "down", LEG, MDY(e), "The period ends. Bills still open carry over to the next one."],
      ],
      note: "The full Council meets on Tuesday afternoons; committees meet during the week, most every other week.",
    };
  },
  waitingHead: "On the way to the Mayor",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `The ${STATE.sessionLabel(s)} Council period ends December 31, ${s + 1}; bills still open carry over`,

  commIntro: [
    ["Most bills go to a committee.", "The Council refers each bill to one of its committees on its Introduction and Referral Calendar. The committee usually discusses a bill at one meeting and votes on a recommendation at the next, often amending it. Urgent bills can go straight to the full Council."],
    ["Then the full Council.", "A bill the committee recommends goes to a meeting of the full Council, which votes on it, usually a week or two later."],
  ],
  stageWords: {
    pipe: ["In committee", "Recommended by committee", "", "Passed the Council", "With the Mayor", "Became law", "Vetoed"],
    long: ["In committee", "Waiting for the full Council's vote", "", "Passed the Council", "With the Mayor", "Became law", "Vetoed"],
    chart: ["In committee", "Committee", "", "Passed", "Mayor", "Law", "Vetoed"],
  },
  stageText: {
    get live() { return STATE.stageWords; },
    get prefiled() { return Object.fromEntries(Object.entries(STATE.stageWords).map(([k, v]) => [k, ["Introduced", ...v.slice(1)]])); },
    final: {
      pipe: ["Never passed committee", "Never voted on by the Council", "", "Passed the Council", "Sent to the Mayor", "Became law", "Vetoed"],
      long: ["Never passed committee", "Never voted on by the Council", "", "Passed the Council", "Sent to the Mayor, no action recorded", "Became law", "Vetoed"],
      chart: ["Never passed committee", "Never voted on", "", "Passed", "Sent, no action", "Law", "Vetoed"],
    },
  },
  stageTips: [
    "In a committee, which discusses it and then votes on a recommendation.",
    "Recommended by its committee and waiting for the full Council's vote.",
    "",
    "Passed the full Council. It goes to the Mayor next.",
    "With the Mayor, who has 10 days to sign it, let it become law unsigned, or veto it.",
    "Became law: signed by the Mayor, returned unsigned, or passed over a veto.",
    "Vetoed by the Mayor. Overriding takes 6 of the 9 Councilmembers.",
  ],
  pastStageTips: [
    "Never recommended by its committee; retired or voted down.",
    "Recommended by its committee, but never passed by the full Council.",
    "",
    "Passed the Council but was never sent to the Mayor.",
    "Sent to the Mayor; no signature or veto is recorded.",
  ],
  outOfTime: "This Council period is over. Bills still open carried over to the next one.",
  oddsExits: ["Never passed committee", "Never voted on by the Council"],
  fateLabels: { committee: "Never passed committee", floor: "Never voted on by the Council" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { C: "Finance, Native Communities, and Tribal Governments" },
  secondCommittee: "",
};
