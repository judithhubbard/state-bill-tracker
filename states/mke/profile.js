// Milwaukee: the page's settings and rules particular to the Common Council (2026-12-25, the fourth city; the models are
// Seattle's and Chicago's profile.js). build_data.py puts this file into every page, just before the main script;
// tracker.html reads it as STATE.
// The Council has one house (`houses` has one entry, "F": its records are Common Council files, "File 260700", kept as
// F260700) of fifteen members, one for each aldermanic district, elected without party labels (`nonpartisan`). The Mayor
// signs or vetoes (`executive`): the City Clerk presents every passed act to the Mayor within 5 days; one the Mayor
// doesn't return within 7 days (Saturdays, Sundays and holidays excluded) takes effect as if signed; two-thirds of the
// members (10 of 15) can override a veto (City Charter s. 4-23).
const STATE = {
  code: "mke",
  name: "Milwaukee",
  // "How a bill becomes law in Milwaukee".
  inName: "Milwaukee",
  abbr: "MKE",
  repsWord: "Alderperson",
  placeTag: "For one place",
  city: true,
  nonpartisan: true,
  // Numbers shown as the Clerk writes them, "File 260700" (tracker.html's SN(), billfacts.js's numText()).
  spacedNums: true,
  // Steps that aren't news on a watchlist card.
  routine: /^(Introduced and assigned|Assigned to |Sent to the City Plan Commission|Substituted in |Hearing)/,
  publicSite: "https://statebilltracker.org/mke/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { F: "Council" },
  executive: { the: "the Mayor", The: "The Mayor", office: "Mayor's office", title: "Mayor", dear: "Dear Mayor," },
  // The picture at the top of How (tracker.html's renderHowPic()).
  trackVote: ["The Council votes", "at its regular meeting"],
  unsigned: [{ law: "Not returned: law", tip: "An ordinance the Mayor doesn't sign or return within 7 days (not counting weekends and holidays) takes effect as if signed." }],
  override: { t: "Two-thirds can override", tip: "Two-thirds of the Council, 10 of the 15 Alderpersons." },
  howCap: "The Council has one house, so an ordinance takes one track: a committee, then the full Council, then the Mayor.",
  titles: { F: "Alderperson" },
  memberWords: { F: "Alderperson" },
  greetings: { F: "Alderperson" },
  bodyName: "the Council",
  // A session is a Council term: four years from the third Tuesday in April (2020–24, 2024–28; terms.py). Files don't
  // die at its end: one still open is shown in the next term.
  lastYear: (s) => s + 4,
  years: 5,
  // How a session is written: 2024–28.
  sessionLabel: (s) => `${s}–${String(s + 4).slice(2)}`,
  ls: (s) => `the ${STATE.sessionLabel(s)} term`,
  govReach: `<a href="https://city.milwaukee.gov/mayor" target="_blank" rel="noopener" data-contact="online|governor">Write to the Mayor</a> or call <a class="phone" href="tel:+14142862200" data-contact="call|governor">(414) 286-2200</a>`,
  noSignatures: false,
  districtWord: "District",
  seatText: (h, d) => `District ${d}`,
  signedWords: "signed",
  distPhrase: (h, d) => `District ${d}`,
  // The bill panel's "Or speak up at the meeting" row (tracker.html's testifyRow()): committees take public testimony on
  // the files on their agenda; each agenda says how to take part, in person or remotely.
  testify: {
    head: (day) => `Or speak up at the ${day} meeting`,
    desc: "Committees hear from the public on the files on their agenda. The agenda says how to take part.",
    button: "Meetings",
    url: () => "https://milwaukee.legistar.com/Calendar.aspx",
    tip: "Each committee meeting's agenda, on the City Clerk's calendar, says how to testify in person or remotely, and any sign-up deadline.",
  },
  hearingVotesLater: false,
  townWord: "Neighborhood",
  // Find by address: the Census geocoder names the 2020 census block holding the address (JSONP, as lists_pages/home.js),
  // and BLOCKS (states/mke/districts.py, from the City's district map) says that block's district: Milwaukee's districts
  // are drawn from whole blocks. The address goes to the Census only. A block outside the city has no district.
  // (at: {lat, lon} from "Use my location".) Answers the district number, null, or "unavailable".
  addressLookup: true,
  lookupWhere: "Milwaukee",
  addressHint: "Street address, Milwaukee",
  lookupNotFound: "Check the street address, or choose from the list below.",
  async lookUp(address, at) {
    const jsonp = (url) => new Promise((resolve, reject) => {
      const cb = `mkeGeo${Date.now()}${Math.floor(Math.random() * 1e6)}`, s = document.createElement("script");
      const end = () => { clearTimeout(timer); delete window[cb]; s.remove(); };
      const timer = setTimeout(() => { end(); reject(new Error("timeout")); }, 15000);
      window[cb] = (data) => { end(); resolve(data); };
      s.onerror = () => { end(); reject(new Error("unavailable")); };
      s.src = `${url}&format=jsonp&callback=${cb}`;
      document.head.appendChild(s);
    });
    try {
      const base = "https://geocoding.geo.census.gov/geocoder/geographies/";
      const opts = "benchmark=Public_AR_Current&vintage=Current_Current&layers=2020%20Census%20Blocks";
      let geo;
      if (at) geo = (await jsonp(`${base}coordinates?x=${(+at.lon).toFixed(5)}&y=${(+at.lat).toFixed(5)}&${opts}`))?.result?.geographies;
      else {
        // (Milwaukee added when the address doesn't name it, so "200 E Wells St" alone is Milwaukee's.)
        const full = /milwaukee|\b53\d{3}\b/i.test(address) ? address : `${address}, Milwaukee, WI`;
        geo = (await jsonp(`${base}onelineaddress?address=${encodeURIComponent(full)}&${opts}`))?.result?.addressMatches?.[0]?.geographies;
      }
      const id = geo?.["2020 Census Blocks"]?.[0]?.GEOID || "";
      if (!id.startsWith(STATE.blocks.county)) return null;
      const t = STATE.blocks.tracts[id.slice(5, 11)];
      if (t === undefined) return null;
      return typeof t === "number" ? t : t[1][id.slice(11)] || t[0];
    } catch (e) {
      return "unavailable";
    }
  },
  findReps: "https://itmdapps.milwaukee.gov/MyMilwaukeeHome",

  lawText(b) {
    return "";
  },

  // The City Clerk's Legislative Research Center page for each file (a version's `link`).
  official: (p) => `File ${p.slice(1)}`,
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    if (b?.vers?.[0]?.link) return b.vers[0].link;
    return "https://milwaukee.legistar.com/Legislation.aspx";
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    return b.vers.map((v) => link(STATE.billUrl(v.p), `The City Clerk's page for this file: its text, history and votes`)).join("<br>");
  },
  lawLine: (b) => {
    const t = b.vers[0].actions.map(([, x]) => x);
    return t.some((x) => /^Veto overridden/.test(x)) ? "Became law over the Mayor's veto"
      : t.some((x) => /^Returned unsigned/.test(x)) ? "Became law without the Mayor's signature"
      : t.some((x) => /^Signed by the Mayor/.test(x)) ? "Signed by the Mayor" : "Became law";
  },
  voteWhat: (v) => (v.kind === "F" && v.committee && v.committee !== "Council vote" ? `${esc(v.committee)}` : ""),

  // A term runs from the third Tuesday in April to the day before the next one, four years later. The Council meets all
  // year; files carry over into the next term.
  opens: (year) => ({ 2020: "2020-04-21", 2024: "2024-04-16" }[year] || STATE.thirdTuesday(year)),
  thirdTuesday(year) {
    const d = new Date(year, 3, 1);
    while (d.getDay() !== 2) d.setDate(d.getDate() + 1);
    d.setDate(d.getDate() + 14);
    return `${year}-04-${String(d.getDate()).padStart(2, "0")}`;
  },
  sessionEnds: (session) => STATE.plusDays(STATE.opens(session + 4), -1),
  floorVotesEnd: false,
  plusDays(iso, n) {
    const [y, m, d] = iso.split("-").map(Number), t = new Date(y, m - 1, d + n);
    return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The Clerk presents a passed act within 5 days, and the Mayor has 7 days after that, not counting Saturdays, Sundays
  // and holidays: from the Council's vote, at most 5 days and then 7 weekdays (holidays aren't counted out, so this can be
  // a day or two early).
  govDeadline(iso) {
    if (!iso) return null;
    let d = STATE.plusDays(iso, 5), n = 0;
    while (n < 7) {
      d = STATE.plusDays(d, 1);
      const w = new Date(`${d}T12:00:00`).getDay();
      if (w !== 0 && w !== 6) n++;
    }
    return d;
  },
  dueLabel: () => "Mayor's decision due",

  passedBothText: "Passed the Council",
  // (The watchlist's heading for these: the state one said "Passed both houses: deadline" with the end of the term; 2026-12-25.)
  passedBothHead: "Passed the Council: the Mayor's turn",
  passedBothBy: (session) => STATE.sessionEnds(session),
  passedBothNote: (live) => live ? "Not yet signed" : "Never signed",
  waitingLine: (live) => live ? "The Mayor has about two weeks to sign or veto it" : "",
  passedBothGroup: ["Before the Mayor's deadline", () => "After the Council passes an ordinance, the City Clerk sends it to the Mayor, who has 7 working days to sign or veto it; one not returned in time takes effect as if signed."],
  passedBothNext: () => ({
    what: "it goes to the Mayor, who has 7 working days to sign it or veto it.",
    term: "7 working days",
    tip: "The City Clerk sends a passed ordinance to the Mayor within 5 days. One the Mayor doesn't return in time takes effect as if signed. Overriding a veto takes 10 of the 15 Alderpersons.",
    gov: ["sign it", "veto it"],
    reps: ["urge the Mayor to sign it", "urge the Mayor to veto it"],
  }),
  diesAfterFloor: () => "",
  outOfTimeLine: "Still open: files carry over to the next term",

  heldLabel: "Held in committee",
  heldTip: "The committee never voted to recommend it. Files the Council doesn't act on are eventually placed on file.",
  heldNote: "the committee never voted to recommend it.",
  endedNote(b) {
    if (b.stage > 1) return null;
    const acts = b.vers[0].actions, texts = acts.map(([, t]) => t);
    const k = texts.findLastIndex((t) => /^(Placed on file|Failed in the full Council)/.test(t));
    if (k < 0) return null;
    if (/^Failed/.test(texts[k])) return { status: "Voted down", when: `${texts[k]} on ${fmtDate(acts[k][0])}.`, tail: "That ends it." };
    return { status: "Placed on file", when: `Placed on file on ${fmtDate(acts[k][0])}, without becoming law.`, tail: "That ends it." };
  },

  committeeNext: {},
  chairAsks: {},

  between: () => false,
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session;
    if (t > STATE.sessionEnds(y))
      return `The ${STATE.sessionLabel(y)} term ended ${fmtDate(STATE.sessionEnds(y))}. Files still open then carry over and are shown with the newest term.`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.sessionLabel(raw.session)} term begins ${fmtDate(STATE.opens(raw.session))}. Ordinances appear here as they're introduced. Ordinances you star now stay on your watchlist.${cur?.url ? ` <a href="${esc(cur.url)}">Back to ${span(LATEST)}</a>` : ""}`,

  // The term's calendar. The city's fiscal year is the calendar year: the Mayor proposes a budget by late September, the
  // Finance and Personnel Committee holds hearings on it in October, and the Council adopts it in November.
  calendarDays: 21,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o = STATE.opens(Y), e = STATE.sessionEnds(Y);
    const MDY = (d) => `${MD(d)}, ${d.slice(0, 4)}`;
    return {
      leg: [["", o, e, "Meets about every three weeks"]],
      gov: [["light", o, e, "Signs or vetoes ordinances (7 working days each)"]],
      events: [
        [o, "up", LEG, MDY(o), "A new term begins: the Alderpersons and Mayor elected that April take office, and the Council elects its President."],
        [`${Y}-11-10`, "up", LEG, "November each year", "The Council adopts the city's budget for the next year, after the Mayor proposes it in late September."],
        [e, "down", LEG, MDY(e), "The term ends. Files still open carry over to the next one."],
      ],
      note: "The full Council meets on Tuesdays, about every three weeks; its committees meet in the weeks between.",
    };
  },
  waitingHead: "On the way to the Mayor",
  govYearsNote: "",
  partySource: "",
  openUntil: (s) => `The ${STATE.sessionLabel(s)} term ends ${fmtDate(STATE.sessionEnds(s))}; files still open carry over`,

  commIntro: [
    ["Every ordinance goes to a committee.", "Each new file is assigned to one of the Council's committees, which holds a public hearing on it and votes on a recommendation, often amending it or substituting a new version. Zoning changes also go to the City Plan Commission."],
    ["Then the full Council.", "A file the committee recommends goes to the next meeting of the full Council, which votes on it."],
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
    "In a committee, which holds a hearing on it and votes on a recommendation.",
    "Recommended by its committee and waiting for the full Council's vote.",
    "",
    "Passed the full Council. It goes to the Mayor next.",
    "Passed the full Council and with the Mayor, who has 7 working days to sign it or veto it.",
    "Became law: signed by the Mayor, not returned in time, or passed over a veto.",
    "Vetoed by the Mayor. Overriding takes 10 of the 15 Alderpersons.",
  ],
  pastStageTips: [
    "Never recommended by its committee; placed on file.",
    "Recommended by its committee, but never passed by the full Council.",
    "",
    "Passed the Council but was never sent to the Mayor.",
    "Sent to the Mayor; no signature or veto is recorded.",
  ],
  outOfTime: "This term is over. Files still open carried over to the next one.",
  oddsExits: ["Never passed committee", "Never voted on by the Council"],
  fateLabels: { committee: "Never passed committee", floor: "Never voted on by the Council" },

  commPairs: {},
  commNotes: {},
  moneyCommittees: { F: "Finance and Personnel" },
  secondCommittee: "",

  // The census blocks of Milwaukee County in the city, by tract: a tract wholly in one district is its number; a split
  // tract is [its most common district, {block: district} for the rest]. Written by states/mke/districts.py.
  blocks: /*BLOCKS*/{"county":"55079","tracts":{"000101":9,"000102":9,"000201":9,"000202":9,"000301":5,"000302":5,"000303":[5,{"2000":2,"2001":2,"2002":2,"2003":2,"2004":2,"2005":2,"2006":2,"2007":2,"2008":2,"2011":2,"2012":2,"2013":2}],"000304":[9,{"1000":5,"1001":5,"1002":5,"1003":5,"1004":5,"1005":5,"1006":5,"1007":5,"1008":5,"1009":5,"1010":5,"1011":5,"1012":5,"1013":5,"1014":5,"1015":5,"1016":5,"1017":5,"1018":5,"1019":5,"2021":2,"2022":2,"2023":2,"2027":2,"2028":2,"2029":5}],"000400":5,"000501":[5,{"1005":2}],"000502":2,"000600":9,"000700":9,"000800":[9,{"1000":1,"1001":1,"1013":1,"1017":1,"3011":1}],"000900":1,"001000":1,"001100":[1,{"1003":9,"1004":9,"1005":9,"1006":9,"1036":9}],"001200":[9,{"1005":1,"1006":1,"1007":1,"1008":1,"1009":1,"1010":2,"1011":2,"1012":2,"1013":1,"1014":1,"1015":1,"2000":2,"2001":2,"2002":2,"2003":2,"2004":2,"2005":2}],"001300":2,"001400":2,"001500":2,"001600":2,"001700":[2,{"3009":5,"4000":5,"4001":5,"4002":5,"4003":5,"4004":5,"4005":5,"4006":5,"4007":5,"4008":5,"4009":5,"5003":5,"5004":5,"5005":5,"5006":5}],"001800":2,"001900":[2,{"1000":1,"1001":1,"1002":1,"1003":1,"1005":1,"1006":1,"1007":1,"1008":1,"2000":1,"2001":1,"2002":1,"2003":1}],"002000":1,"002100":1,"002200":1,"002300":1,"002400":1,"002500":1,"002600":[7,{"1000":1,"1001":1,"1002":1,"1010":1,"1011":1}],"002700":7,"002800":1,"002900":1,"003000":2,"003100":[2,{"1000":7,"1001":7,"1002":7,"1003":7,"1004":7,"1005":7,"1006":7,"1007":7,"1008":7,"1009":7,"2000":7,"2001":7,"2002":7,"2003":7,"2004":7,"2005":7,"2006":7,"2007":7,"2008":7,"2009":7,"2010":7,"2011":7}],"003200":2,"003300":5,"003400":5,"003500":2,"003600":[2,{"1000":7,"1001":7,"1002":7,"1003":7,"1004":7,"1005":7,"1009":7,"1010":7,"1011":7,"1012":7,"1013":7,"1014":7,"1027":7,"1028":7,"1032":7,"1033":7,"2011":7,"2012":7}],"003700":[7,{"2003":10,"2004":10,"2005":10,"2006":10}],"003800":7,"003900":7,"004000":7,"004100":[7,{"1000":1,"1001":1,"1002":1,"1003":1,"1009":1,"1010":1,"1011":1,"1012":1}],"004200":1,"004300":1,"004400":6,"004500":6,"004600":6,"004700":[6,{"4002":7,"4003":7,"4004":7,"4005":7,"4006":7,"4007":7,"4008":7,"4009":7,"4010":7,"4015":7,"4016":7}],"004800":7,"004900":7,"005000":[7,{"2006":10,"2007":10,"2008":10,"2009":10,"2010":10,"2011":10,"2012":10,"2013":10,"2014":10,"2015":10}],"005100":[10,{"1000":2,"1001":2,"1002":2,"1003":2,"1004":2,"1005":2,"1006":2,"1007":2,"1008":2,"1009":2,"1016":2,"1017":2,"1018":2,"1019":2}],"005200":5,"005300":5,"005400":5,"005500":5,"005600":5,"005700":5,"005800":10,"005900":[10,{"1000":7,"2000":7,"3000":15,"4000":15}],"006000":[7,{"1004":15,"1005":15,"2000":15,"2001":15,"2002":15,"2003":15,"2004":15,"2005":15,"3006":15,"3007":15}],"006100":[15,{"1002":7,"1003":7,"2000":7,"2001":7,"3000":7,"3001":7,"3002":7,"3003":7}],"006200":15,"006300":7,"006400":[7,{"1000":6,"2000":6,"3000":6}],"006500":[6,{"2004":7,"2005":7,"3003":7,"3004":7,"3005":7,"3006":7,"4000":7,"4001":7,"4002":7,"4003":7,"4004":7,"4005":7,"4006":7}],"006600":6,"006700":6,"006800":6,"006900":6,"007000":6,"007100":[3,{"1003":6,"1004":6,"1005":6,"2003":6,"2004":6,"2005":6,"2006":6,"2007":6,"2008":6}],"007200":[3,{"1000":6,"1001":6,"1002":6,"1003":6,"1004":6,"1005":6,"1006":6,"1007":6,"1008":6}],"007300":3,"007400":3,"007500":3,"007600":3,"007700":3,"007800":3,"007900":3,"008000":[6,{"1000":3,"1007":3,"2000":3,"2007":3}],"008100":6,"008400":[15,{"1000":6,"2000":6}],"008500":15,"008600":15,"008700":15,"008800":15,"008900":15,"009000":15,"009100":15,"009200":15,"009300":[10,{"1000":15}],"009400":10,"009500":[10,{"1000":15,"2000":15}],"009600":[15,{"2003":10}],"009700":15,"009800":15,"009900":15,"010600":6,"010700":[6,{"2006":3,"2007":3,"2008":3,"2009":3}],"010800":3,"011000":[3,{"3000":4,"3001":4,"3002":4,"3003":4,"3004":4,"3005":4}],"011100":[4,{"1000":3,"1001":3,"1002":3,"1005":3,"1006":3}],"011200":3,"011300":[4,{"1000":3,"1001":3,"1002":3,"1003":3,"1004":3,"1007":6}],"011400":6,"012200":[15,{"2000":4,"2001":4,"2002":4,"2003":4,"2004":4,"2005":4,"2006":4,"2007":4,"3008":4,"3009":4,"3010":4,"3011":4,"3012":4,"3013":4,"3014":4,"3015":4}],"012300":15,"012400":10,"012500":10,"012600":10,"012700":10,"012800":10,"012900":10,"013000":10,"013300":10,"013400":[10,{"2005":8,"2016":8,"2017":8}],"013500":4,"013600":4,"013700":[4,{"1000":15,"1001":15,"1002":15,"1003":15}],"014100":[6,{"1013":15,"1014":15,"1023":4,"1024":4,"1025":4,"1027":4,"1028":4,"1029":4,"1043":4}],"014300":4,"014400":4,"014600":4,"014700":4,"014800":[4,{"1000":15,"1001":15,"1002":15,"1004":15,"1005":15,"1006":15}],"014900":[4,{"1005":10,"1006":10,"2004":10,"2005":10,"2006":10,"2007":10,"2011":8}],"015700":[12,{"1002":8,"1003":8}],"015800":[8,{"2000":12,"2001":12,"2002":12,"2003":12,"2004":12,"2005":12,"2006":12,"3000":12,"3001":12,"3002":12,"3003":12}],"015900":8,"016000":8,"016100":8,"016200":8,"016300":[12,{"3001":8,"3002":8,"3003":8,"3004":8,"4001":8,"4002":8,"4003":8,"4004":8,"4005":8,"4006":8,"4007":8,"4008":8}],"016400":12,"016500":12,"016600":[12,{"2012":14,"2020":14,"2021":14,"2022":14,"2023":14,"2024":14,"2025":14,"2026":14,"2027":14}],"016700":12,"016800":12,"016900":[12,{"1004":8,"1005":8,"1006":8,"1007":8,"2003":8,"2004":8,"2005":8,"2006":8,"2007":8,"3004":8,"3005":8,"3006":8,"3009":8}],"017000":8,"017100":8,"017200":8,"017300":8,"017400":[12,{"1004":8,"1005":8,"1006":8,"1007":8,"2004":8,"2005":8,"2006":8,"2007":8}],"017500":12,"017600":[12,{"2000":14,"2001":14,"2002":14,"2003":14,"2004":14}],"017900":14,"018000":[14,{"2004":4}],"018100":14,"018200":14,"018300":14,"018400":14,"018500":[13,{"1000":14,"1001":14,"1002":14,"1003":14,"1004":14,"1005":14,"1006":14,"1007":14,"1008":14,"1009":14,"1010":14,"1011":14,"1012":14,"1013":14,"1014":14,"1015":14,"1016":14,"1017":14,"1018":14,"1019":14,"1020":14,"1025":14,"1028":14}],"018600":[14,{"1005":12,"2005":12}],"018700":[12,{"3000":14,"3001":14,"3003":14,"3004":14,"3005":14,"3006":14,"3007":14}],"018800":[12,{"2002":8}],"018900":8,"019000":[11,{"1000":8,"1001":8,"1002":8,"1003":8,"1006":8,"1007":8,"1008":8,"2000":8,"2001":8,"2002":8,"2003":8,"2004":8,"2005":8,"2006":8,"2007":8,"2008":8,"2009":8,"2010":8,"2011":8,"2012":8,"2013":8,"2014":8,"2015":8,"3000":8,"3001":8,"3014":8,"3015":8,"4010":8,"4011":8,"5009":8,"5010":8}],"019100":11,"019200":11,"019300":11,"019400":11,"019500":11,"019600":11,"019700":11,"019800":11,"019900":11,"020000":[11,{"1000":8,"1001":8,"1002":8,"1003":8,"1004":8,"1005":8,"1006":8,"1007":8,"1008":8,"1009":8,"1010":8,"1011":8,"1012":8,"1013":8,"1014":8,"1015":8,"1022":8,"1023":8,"1024":8,"1025":8,"2007":13,"2008":13,"2009":13,"2010":13,"2011":13,"2013":13,"2019":13}],"020100":[13,{"1000":12,"1001":14,"1002":14,"1005":14,"1006":14,"1007":14,"1008":14,"1009":14,"1011":14,"1012":14,"3000":8}],"020200":13,"020300":[13,{"1000":14,"1001":14,"1002":14,"1003":14,"1004":14,"1005":14,"1006":14,"1007":14,"1008":14,"1009":14,"1010":14,"1011":14,"2000":14,"2001":14,"2006":14,"2007":14}],"020400":14,"020500":14,"020600":14,"020700":14,"020800":14,"020900":[14,{"2001":13,"2002":13,"2003":13,"2004":13,"2005":13,"2006":13,"2007":13,"2008":13,"2009":13,"3003":13,"3004":13,"3005":13,"3007":13}],"021000":13,"021100":13,"021200":13,"021300":13,"021400":13,"021500":13,"021600":13,"021700":13,"021800":13,"060200":6,"090200":5,"120300":11,"185400":15,"185500":[15,{"1000":6,"1020":6,"1022":6,"1023":6,"1024":6}],"185600":6,"185700":6,"185800":15,"185900":15,"186000":[6,{"1002":15,"1003":15}],"186100":15,"186200":[15,{"1009":4,"1010":4,"1011":4,"1012":4,"1013":4,"1014":4,"1015":4,"1016":4,"2003":4,"2004":4,"2005":4,"2006":4}],"186300":4,"186400":[4,{"2013":8}],"186500":[12,{"1000":14,"1027":14,"1028":14}],"186600":[12,{"1000":14,"1001":14,"1002":14,"1003":14,"1004":14,"1021":14,"1022":14,"2000":14,"2001":14,"2002":14,"2003":14,"2004":14,"2005":14,"2006":14,"2007":14,"2008":14,"2009":14}],"186800":[8,{"1000":4,"1001":4,"1002":4,"1003":4,"1004":4,"1005":4,"1006":4,"1007":4,"1008":4,"1009":4,"1010":4,"1011":4,"1018":4,"1019":4,"1020":4,"1021":4,"1028":4,"1029":4,"1030":12,"1031":12,"1032":4,"1033":12,"1041":12,"1044":12,"1045":12,"1046":12,"1047":12,"1048":12,"1049":12,"2004":10,"2005":10,"2006":10,"2007":10,"2008":10,"2013":10,"2014":10,"2015":10,"2016":10,"2017":10,"2018":10,"2019":10,"2020":10,"2021":10,"2022":10,"2023":10,"2024":10,"2025":10,"2026":10}],"186900":[3,{"1001":4}],"187000":3,"187400":[4,{"3005":12,"3006":12,"3007":12,"3008":12,"3009":12,"3010":12,"3011":12,"3012":12,"3013":12,"3014":12,"3015":12,"3016":12,"3017":12,"3018":12,"3019":12,"3020":12,"3021":12,"3022":12,"3023":12,"3024":12,"3025":12,"3026":12,"3027":12,"3028":12,"3029":12,"3030":12}],"980000":[4,{"1003":3,"1004":3,"1005":3,"1010":3}]}}/*END BLOCKS*/,
};
