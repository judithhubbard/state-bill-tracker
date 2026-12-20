// Minnesota: the page's settings and rules that are particular to this state. build_data.py puts this file into every
// page, just before the main script; tracker.html reads it as STATE.
const STATE = {
  code: "mn",
  name: "Minnesota",
  abbr: "MN",
  // Steps that aren't news on a watchlist card.
  routine: /^(Received in the|Second reading|Third reading|The (?:House|Senate) vote:|The (?:House|Senate) committee (?:approved|sent)|The committee (?:approved|sent)|Placed on the (?:Calendar for the Day|Consent Calendar)|Held to compare|For comparison with|(?:House|Senate) conferees|Takes effect|Amendments offered|Taken up as a special order$|Referred to Chief Clerk|Conference committee report|A motion |Point of order|House rule|Rule \d|Joint rule|Senate Concurrent Resolution)/,
  publicSite: "https://statebilltracker.org/mn/",
  listsApi: "https://state-lists.lists-worker.workers.dev",
  houses: { S: "Senate", H: "House" },
  // The picture at the top of How (tracker.html's renderHowPic()): how bills move ("twins": the same bill filed in
  // both houses moves in each until both pass the same text; "relay": one bill goes house to house), what a bill the
  // governor doesn't sign does ("law" or "dies" lines, each with an optional ⓘ tip), and who can override a veto.
  tracks: "twins",
  unsigned: [{ law: "Not signed in 3 days: becomes law", tip: "Not counting Sundays." }, { dies: "Not signed 14 days after the session: dies (pocket veto)", term: "pocket veto", tip: "A bill passed in the last 3 days of the second year's session, as many are, dies if not signed within 14 days after the Legislature finally adjourns, with no veto to override." }],
  override: "Two-thirds can override",
  titles: { S: "Sen.", H: "Rep." },
  memberWords: { S: "state senator", H: "state representative" },
  greetings: { S: "Senator", H: "Representative" },
  // How a session is written: 2025–26 (the 94th Legislature).
  sessionLabel: (s) => `${s}–${String(s + 1).slice(2)}`,
  legislature: (s) => 94 + (s - 2025) / 2,
  // "94th Legislature"
  ls(s) { const n = STATE.legislature(s), t = n % 100; return `${n}${t > 10 && t < 14 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" })[n % 10] || "th"}`; },
  // Laws are chapters of the session laws ("Laws 2025, chapter 39"), numbered through the Legislature's two years.
  lawWord: "Chapter",

  // Constitutional amendments are bills ("... constitutional amendment proposed"): a majority of each house's members
  // sends one to the voters at the next general election (November of an even year), never to the governor; it passes
  // with a majority of everyone voting in that election, so a ballot left blank on the question counts as a no
  // (Minnesota Constitution, Art. IX, sec. 1).
  amendments: true,
  amendmentOnce: true,
  amendmentVote: "a majority of each house's members",
  ballotEvenYears: true,
  // The governor's office (from general knowledge: mn.gov's contact page doesn't answer automated readers; not checked
  // by the owner yet).
  govReach: `<a href="https://mn.gov/governor/contact/" target="_blank" rel="noopener" data-contact="online|governor">Contact the governor</a> · St. Paul <a class="phone" href="tel:+16512013400" data-contact="call|governor">(651) 201-3400</a>`,

  // The Revisor of Statutes' page for each number: status, every text version, and the House's and Senate's votes.
  billUrl(p) {
    const b = typeof BILLS !== "undefined" && BILLS.find((x) => x.nums.includes(p));
    const v = b?.vers?.find((x) => x.p === p);
    const k = STATE.specialOf(p);
    return v?.link || `https://www.revisor.mn.gov/bills/${STATE.legislature(DATA.session)}/${DATA.session}/${k}/${p.slice(0, 2)}/${p.replace(/^\D+/, "")}/`;
  },
  textLinks(b) {
    const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener" data-out="bill-text">${text} ↗</a>`;
    const out = b.vers.map((v) => link(v.link || STATE.billUrl(v.p), `${esc(STATE.numText(v.p))}: status, text versions and votes`));
    const y = (b.dates?.signed || "").slice(0, 4);
    if (b.stage === 5 && b.chapter && y) out.push(link(`https://www.revisor.mn.gov/laws/${y}/0/Session+Law/Chapter/${b.chapter}/`, `Laws ${y}, chapter ${b.chapter}`));
    // A special session's law: "Laws 2025, First Special Session chapter 3".
    const sp = b.stage === 5 && STATE.specialOf(b.nums[0]);
    const ch = sp && b.vers.flatMap((v) => v.actions).map(([, t]) => t.match(/Special Session chapter (\d+)$/)).find(Boolean);
    if (sp && ch && y) out.push(link(`https://www.revisor.mn.gov/laws/${y}/${sp}/Session+Law/Chapter/${ch[1]}/`, `Laws ${y}, ${["", "First", "Second", "Third"][sp] || `${sp}th`} Special Session chapter ${ch[1]}`));
    return out.join("<br>");
  },
  // Under "What it does", the whole summary it quotes (the record keeps each section's heading and first sentence, 4,000
  // characters at most): House Research's PDF (/hrd/bs/94/hf0010.pdf), or the Senate's, at the address the Revisor's page
  // gives (the bill's year). Regular sessions only.
  summaryLink(b) {
    const label = billTextOf(b)?.[baseNum(b.nums[0])]?.[5] || "";
    const m = /^From the (House Research|Senate Counsel).*? summary of ([HS])\.F\. (\d+)\b/.exec(label);
    const v = m && b.vers.find((x) => x.p === `${m[2]}F${m[3]}`);
    const y = v && /\/bills\/\d+\/(\d{4})\/0\//.exec(v.link || "");
    if (!y) return null;
    const ls = STATE.legislature(DATA.session);
    return m[1] === "House Research"
      ? { url: `https://www.house.mn.gov/hrd/bs/${ls}/${m[2].toLowerCase()}f${m[3].padStart(4, "0")}.pdf`, text: "The whole summary (PDF), on house.mn.gov" }
      : { url: `https://www.mnsenate.gov/departments/scr/billsumm/summary_display.php?ls=${ls}&session=regular&body=Senate&billtype=${m[2]}F&billnumber=${m[3]}&ss_year=${y[1]}`,
        text: "The whole summary, on mnsenate.gov" };
  },
  // Special sessions' bills are numbered "HFXA2" (H.F. 2 of the first, convert.py's special_num()), or in the older years'
  // light files "HFS2": which special session, or 0.
  specialOf: (p) => { const m = /^[HS]F(?:X([A-I])|([S-Z]))\d/.exec(p); return !m ? 0 : m[1] ? m[1].charCodeAt(0) - 64 : m[2].charCodeAt(0) - 82; },
  numText: (p) => { const k = STATE.specialOf(p); return k ? `${p.slice(0, 2)} ${p.replace(/^\D+/, "")} (${["", "1st", "2nd", "3rd"][k] || `${k}th`} Special Session)` : p.replace(/^([HS]F)/, "$1 "); },

  // Each session opens in January in odd years (the second Tuesday since 2025) and in February in even years (on a date
  // the Legislature sets), and must end by the Monday after the third Saturday in May (Minnesota Statutes 3.05; 120
  // legislative days in the two years). `dated` holds the days each year opened (add each year's).
  dated: { 2023: "2023-01-03", 2024: "2024-02-12", 2025: "2025-01-14", 2026: "2026-02-17" },
  opens(year) {
    if (STATE.dated[year]) return STATE.dated[year];
    const t = new Date(year, year % 2 ? 0 : 1, 1); t.setDate(1 + ((2 - t.getDay() + 7) % 7) + 7);
    return `${year}-${year % 2 ? "01" : "02"}-${String(t.getDate()).padStart(2, "0")}`;
  },
  // The constitutional deadline: the Monday after the third Saturday in May.
  adjourns(year) {
    const t = new Date(year, 4, 1); t.setDate(1 + ((6 - t.getDay() + 7) % 7) + 14 + 2);
    return `${year}-05-${String(t.getDate()).padStart(2, "0")}`;
  },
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
  // Bills die with the second year's session.
  sessionEnds: (session) => STATE.adjourns(session + 1),
  // The governor has 3 days (not counting Sundays) after a bill is presented to sign or veto it; a bill not returned by then
  // becomes law. A bill passed in the session's last 3 days has 14 days after adjournment, and becomes law only if
  // signed by then (a pocket veto otherwise). The governor can veto items of appropriation (Constitution, Art. IV, sec. 23).
  govDeadline(iso, session, special) {
    if (!iso) return null;
    if (special) return STATE.plusDays(iso, 14);  // (a special session's bills pass at its close)
    // (Only the second year's adjournment is final: the first year's, to a day the next year, is an interim one, and the
    // 3 days still apply (State v. Hoppe, 1974; House Research's "Veto Procedures"; in 2025 every bill was signed
    // within 4 days of delivery, in 2026 up to 7 after). The last 3 days: the adjournment's day and the two before it. Second years are even: each Legislature opens in an
    // odd year.)
    const y = +iso.slice(0, 4), end = STATE.adjourns(y);
    if (y % 2 === 0 && iso >= STATE.plusDays(end, -2) && iso <= STATE.plusDays(end, 14)) return STATE.plusDays(end, 14);
    return STATE.plusWeekdays(iso, 3);
  },
  dueLabel: () => "Governor's decision due (3 days, not counting Sundays; 14 days after the second year's session for bills passed at its close)",

  passedBothBy: (session) => STATE.plusDays(STATE.adjourns(session + 1), 14),
  passedBothNote: (live) => live ? "Not yet sent to the governor" : "Never sent to the governor",
  // Under "Not yet sent to the governor" in the sidebar (tracker.html's renderPipeline()): the governor has 3 days,
  // not counting Sundays; a bill passed in the session's last 3 days must be signed within 14 days after adjournment, or it
  // dies (Const. Art. IV, sec. 23). Adjournment: the Monday after the third Saturday in May (Minn. Stat. 3.05).
  waitingLine(live) {
    if (!live) return "";
    const t = isoToday(), y = +t.slice(0, 4), s = DATA.session, a = STATE.adjourns(y);
    if (t > a && y === s + 1) {
      const due = STATE.plusDays(a, 14);
      if (t <= due) return `The governor must sign these by ${fmtDate(due)}, or they die`;
      return "";
    }
    return "Once sent, the governor has 3 days; at the end of the second year's session, 14 days to sign, or they die";
  },
  passedBothGroup: ["Before the governor's deadline", () => "Bills that pass both houses are signed by the Speaker and the President of the Senate and presented to the governor, usually within a few days."],
  passedBothNext: () => ({
    what: "it goes to the governor, who has 3 days to sign or veto it.",
    term: "3 days",
    tip: "Not counting Sundays; a bill the governor doesn't act on becomes law. For bills passed in the last 3 days of the second year's session, the governor has 14 days after adjournment, and a bill not signed by then doesn't become law. The governor can veto items in a spending bill; overriding a veto takes two-thirds of each house.",
    gov: ["sign it", "veto it"],
    reps: ["urge the governor to sign it", "urge the governor to veto it"],
  }),
  // The bill panel's "Or email the committee" row (tracker.html's testifyRow()), House meetings only: the staff address(es)
  // the meeting's notice gives for testimony and handouts (fetch.py's testimony_address(); none for a bill heard by
  // invitation only). Facts from 2026's notices (2026-12-03): written testimony and handouts as PDFs; deadlines vary by
  // committee, often noon the business day before; written testimony is public, part of the committee's record, and may
  // be posted on its page. (The Senate's testimony process wasn't determined.)
  testify: {
    houses: ["H"],
    head: (day) => `Or email the committee before the ${day} hearing`,
    desc: (meet) => "Send written testimony to the committee staff, or ask them to let you speak.",
    button: "Email",
    url: (b, v, meet) => (meet.email ? `mailto:${meet.email}?subject=${encodeURIComponent(`Testimony on ${v.p}`)}` : null),
    tip: "You don't have to speak. Say whether you support or oppose it and why. The notice gives the deadline, often noon the day before. Written testimony is public, part of the committee's record. Writing to the chair or your legislators, above, is separate and still worth doing.",
  },
  townWord: "City or county",
  addressLookup: true,
  findReps: "https://gis.lcc.mn.gov/iMaps/districts/",
  diesAfterFloor: () => "The Legislature has adjourned for its term, so it died; only a special session, which takes up the bills the governor and leaders agree on, could pass it now.",
  outOfTimeLine: "Died when the Legislature adjourned for its term",

  // Committees don't vote bills down: a bill a committee doesn't act on stays there. Many are laid over for possible
  // inclusion in an omnibus bill, which the records don't show.
  heldLabel: "Held in committee",
  heldTip: "The committee never acted on it. Minnesota committees often lay a bill over for possible inclusion in an omnibus bill; the Legislature's records don't show that.",
  heldNote: "the committee never acted on it; Minnesota committees often lay bills over for possible inclusion in an omnibus bill.",
  // A bill its author withdrew, or one voted down on the floor, ends there.
  endedNote(b) {
    const v = b.vers[0], acts = v.actions, texts = acts.map(([, t]) => t);
    const w = texts.findLastIndex((t) => /^Withdrawn and returned to its author/.test(t));
    if (w >= 0 && b.stage <= 1) return { status: "Withdrawn", when: `Withdrawn by its author ${fmtDate(acts[w][0])}.`, tail: "That ends it." };
    const i = texts.findLastIndex((t) => /^Failed in the (House|Senate)/.test(t));
    if (i < 0 || b.stage > 2 || texts.slice(i + 1).some((t) => /^PASSED |voted to reconsider/.test(t))) return null;
    const h = texts[i].match(/the (House|Senate)/)[1];
    return { status: `Voted down in the ${h}`, when: `${texts[i].replace(/,.*$/, "")} on ${fmtDate(acts[i][0])}.`, tail: "That ends it, unless the house reconsiders." };
  },

  committeeNext: {},
  chairAsks: {},

  // Special sessions, for the note above the list.
  specials: { 2025: "Most of the 2025 budget passed in a special session in June 2025: its 15 laws are here, marked “1st special”, and the regular-session omnibus bills they replaced say so in their history." },
  // The note above the bill list between sessions (empty while the Legislature meets).
  sessionNotice(raw) {
    const t = isoToday(), y = raw.session, sp = STATE.specials[y] ? ` ${STATE.specials[y]}` : "";
    if (t > STATE.adjourns(y) && t < STATE.opens(y + 1))
      return `The ${y} session ended ${fmtDate(STATE.adjourns(y))}. Bills that haven't passed stay alive for the ${y + 1} session, which opens ${fmtDate(STATE.opens(y + 1))}.${sp}`;
    if (t > STATE.adjourns(y + 1))
      return `The ${STATE.ls(y)} Legislature's last session ended ${fmtDate(STATE.adjourns(y + 1))}. Bills that didn't pass both houses died; the next Legislature opens in January ${y + 2}.${sp}`;
    return "";
  },
  upcomingNotice: (raw, cur) => `The ${STATE.ls(raw.session)} Legislature opens in January ${raw.session}. Bills appear here as they're introduced. Bills you star now stay on your watchlist when the session opens.${cur?.url ? ` <a href="${esc(cur.url)}">Back to the ${span(LATEST)} session</a>` : ""}`,

  // The two-year calendar: two sessions, each from January or February to May.
  calendarDays: 14,
  calendar(Y, end1, end2, MD) {
    const LEG = 112, o1 = STATE.opens(Y), a1 = STATE.adjourns(Y), o2 = STATE.opens(Y + 1), a2 = STATE.adjourns(Y + 1);
    return {
      leg: [["", o1, a1, "First session"], ["light", a1, o2, "Interim"], ["", o2, a2, "Second session"], ["light", a2, `${Y + 1}-12-31`, "Interim"]],
      gov: [["light", o1, STATE.plusDays(a1, 3), "Acts on bills"], ["light", o2, STATE.plusDays(a2, 14), "Acts on bills"]],
      events: [
        [o1, "up", LEG, MD(o1), "The Legislature convenes."],
        [`${Y}-03-15`, "down", LEG, "March–April", "Committee deadlines: a bill has to clear its policy committees, then its finance committees, by set dates (Joint Rule 2.03), or it waits for the next year."],
        [a1, "down", LEG, MD(a1), "The first session ends: the two-year budget is due. Bills that didn't pass stay alive."],
        [o2, "up", LEG, MD(o2), "The second session starts where the first left off."],
        [a2, "down", LEG, MD(a2), "The constitutional deadline. Bills that didn't pass both houses die."],
        [`${Y}-08-01`, "up", LEG, "Aug 1", "Most new laws take effect August 1; budget laws July 1."],
      ],
      note: "The governor has 3 days (not counting Sundays) to act, and, at the end of the second year, 14 days after the Legislature adjourns for bills passed in its last 3 days.",
    };
  },
  waitingHead: "On the way to the governor",
  govYearsNote: "",
  partySource: "Party from the House's and the Senate's member lists (DFL: the Democratic-Farmer-Labor Party, Minnesota's Democrats)",
  openUntil: (s) => `the ${STATE.ls(s)} Legislature's last session ends in May ${s + 1}`,

  commIntro: [
    ["Every bill has two numbers.", "Most bills are filed in both houses with the same text: a House File (H.F.) and a Senate File (S.F.), its companion. Each goes through its own house's committees; when one passes its house, the other house usually takes it up in place of its own."],
    ["Policy committees, then finance committees.", "A bill goes first to the committee on its subject; one that spends money or raises taxes goes on to a finance committee, the Senate Finance or Taxes Committee, or the House Ways and Means or Taxes Committee. Much of what passes is folded into large omnibus bills, one per budget area."],
    ["In 2025–26, House committees have two co-chairs.", "The House is tied 67–67, and under its power-sharing agreement each committee has a Republican and a DFL co-chair; contact cards name the first listed."],
  ],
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
    "In a committee. A bill moves from its policy committee to finance committees; one that misses the committees' deadlines waits for the next year.",
    "Approved by its committees and on the General Register (House) or General Orders (Senate), waiting for a floor vote.",
    "Passed the House or the Senate, but not both. The other house usually votes on it in place of its own companion bill; if it changes the bill, the first house has to agree, or a conference committee works out the differences.",
    "Passed both houses. The Speaker and the President of the Senate sign it, then it goes to the governor.",
    "Sent to the governor, who has 3 days (not counting Sundays), or, at the end of the second year, 14 days for bills passed at its close.",
    "Became law: signed, or (during the session) not returned within 3 days. A chapter of the session laws.",
    "Vetoed by the governor. Overriding takes two-thirds of each house.",
  ],
  pastStageTips: [
    "Never got out of committee before the Legislature ended.",
    "Approved by its committees, but never passed by the full house.",
    "Passed the House or the Senate, but not both.",
    "Passed both houses but was never sent to the governor.",
    "Sent to the governor; no signature or veto is recorded.",
  ],
  outOfTime: "This Legislature is over. Bills that didn't become law have to be introduced again in the next one.",

  // Each Senate committee's House counterpart (2025-26 names) and the subject it's shown under.
  commPairs: {
    "Agriculture, Veterans, Broadband, and Rural Development": ["Agriculture Finance and Policy", "Agriculture"],
    "Commerce and Consumer Protection": ["Commerce Finance and Policy", "Business and consumers"],
    "Elections": ["Elections Finance and Government Operations", "Elections"],
    "Energy, Utilities, Environment, and Climate": ["Energy Finance and Policy", "Energy"],
    "Environment, Climate, and Legacy": ["Environment and Natural Resources Finance and Policy", "Environment and natural resources"],
    "Finance": ["Ways and Means", "The budget"],
    "Health and Human Services": ["Health Finance and Policy", "Health"],
    "Higher Education": ["Higher Education Finance and Policy", "Higher education"],
    "Housing and Homelessness Prevention": ["Housing Finance and Policy", "Housing"],
    "Human Services": ["Human Services Finance and Policy", "Social services"],
    "Jobs and Economic Development": ["Workforce, Labor, and Economic Development Finance and Policy", "Jobs, labor and economic development"],
    "Judiciary and Public Safety": ["Public Safety Finance and Policy", "Public safety and courts"],
    "Rules and Administration": ["Rules and Legislative Administration", "Rules"],
    "State and Local Government": ["State Government Finance and Policy", "State and local government"],
    "Transportation": ["Transportation Finance and Policy", "Transportation"],
  },
  commNotes: {
    "Finance": "Bills that spend money go to a finance committee, then to the Senate Finance or the House Ways and Means Committee, which sets the spending targets for the omnibus budget bills.",
    "Judiciary and Public Safety": "In the House, civil law goes to the Judiciary Finance and Civil Law Committee.",
    "Jobs and Economic Development": "The Senate also has a Labor Committee; in the House, labor bills go to the Workforce, Labor, and Economic Development Committee.",
  },
  moneyCommittees: { S: "Finance", H: "Ways and Means" },
  // The money step (2026-12-05; states/mn/money.py, states/mn/NOTES.md "The money step"; tracker.html's moneyAhead() reads
  // it): a bill whose title says it appropriates money or issues bonds (moneyOf(b).t: "app", "bond"), with how few such bills
  // became law on their own in the finished Legislatures (DATA.moneyRoute). Its funding asks go to the chair of the committee
  // that writes the omnibus bill for its area in each house (the last one it was sent to there), else Ways and Means /
  // Finance. (omniComm()'s step line already says how many of a committee's bills became law inside its omnibus bill.)
  moneyLine: (b, M, R) => {
    const k = M.t, x = k && R[k];
    // (An omnibus budget bill itself gets no funding asks: it is the budget.)
    if (b.budget) return { likely: false };
    if (!k) return null;
    // (Each house's version's referrals in order, named as b.comms names them; b.comms itself is sorted by name.)
    const comms = {}, ok = (n) => (k === "bond" ? n === "Capital Investment" : !/^(?:Rules\b|Ways and Means$|Finance$|Taxes$)/.test(n) && !(/Policy$/.test(n) && !/Finance/.test(n)));
    for (const v of b.vers || []) {
      const h = v.p[0], named = Object.fromEntries((b.comms || []).filter((c) => c[0] === h).map((c) => { const n = c.split(" · ")[1] || ""; return [n.toUpperCase(), n]; }));
      for (const [, t] of v.actions || []) { const n = named[(/REFERRED TO (.+)$/i.exec(t || "")?.[1] || "").trim().toUpperCase()]; if (n && ok(n)) comms[h] = n; }
    }
    // (The owner's plain pattern of 2026-12-05: what's going on, then how such bills fare and how they're decided, the
    // counts in the tip.)
    const n = (v) => v.toLocaleString("en-US"), few = x?.[0] >= 40 && x[1] / x[0] < 0.15;
    const count = x?.[0] >= 40 ? `Since ${R.years[0]}, ${n(x[1])} of ${n(x[0])} bills like it passed on their own.` : "";
    if (k === "bond") {
      const how = "Building projects paid for with state bonds are put together in one bonding bill by each house’s Capital Investment Committee, mostly in even years; it needs three-fifths of each house. The governor recommends projects by January 15 of even years (Minn. Stat. 16A.11).";
      return { likely: true, comms, lines: [`This bill asks for ${TERM("state bonds", how)} for a building project, so it also needs a spot in the bonding bill.`,
        few ? `Bills like this ${TERM("rarely pass on their own", count)}. Projects are usually chosen together in one bonding bill, mostly in even years.` : x?.[0] >= 40 ? likeIt(x[1] / x[0], R.years[0], R.years[1], { did: "passed on their own" }) : ""].filter(Boolean) };
    }
    const how = "A bill whose title ends “and money appropriated” would spend state money itself. Minnesota passes its budget in a few large omnibus bills, one for each area. Each house sets every finance committee’s spending target in March, after the February forecast; the committee then chooses what goes into its omnibus bill, usually in April, and conference committees settle the final bills in May. The two-year budget must be in place by June 30 of odd years.";
    return { likely: true, comms, lines: [`This bill ${TERM("would spend state money", how)}, so it also needs a spot in the budget.`,
      few ? `Bills like this ${TERM("rarely pass on their own", count)}. They're usually folded into one of the large budget bills each committee writes in April.` : x?.[0] >= 40 ? likeIt(x[1] / x[0], R.years[0], R.years[1], { did: "passed on their own" }) : ""].filter(Boolean) };
  },
  // The funding asks' calendar (tracker.html's fundStep()): a two-year budget in odd years, due the fourth Tuesday in
  // January, or the third Tuesday in February after a new governor's election (Minn. Stat. 16A.11, subd. 1: `newGov`, by
  // hand: add 2031 if a new governor is elected in 2030); a supplemental budget in even years, after the February forecast
  // (March 18, 2024; March 17, 2026). Each house's days are when it had passed most of its omnibus budget bills, and the
  // final one when the last passed both houses (states/mn/money.py's budget(): DATA.moneyFacts.budget).
  fundCal: {
    sameSession: true,
    newGov: [2019, 2027],
    govDue: (y) => {
      const tue = (m, nth) => { const d = new Date(Date.UTC(y, m - 1, 1)).getUTCDay(); return `${y}-0${m}-${String(1 + ((9 - d) % 7) + 7 * (nth - 1)).padStart(2, "0")}`; };
      return y % 2 ? (STATE.fundCal.newGov.includes(y) ? tue(2, 3) : tue(1, 4)) : `${y}-03-17`;
    },
    govWhen: (y) => (y % 2 ? (STATE.fundCal.newGov.includes(y) ? "in February" : "in January") : "in March"),
    prep: (y) => ({
      note: y % 2 ? `The governor's budget for the two years from July ${y} is due ${fmtDate(STATE.fundCal.govDue(y))}.`
        : "The governor proposes changes to the two-year budget in March, after the February forecast (March 18, 2024; March 17, 2026).",
      rows: [{ who: "gov", k: "f:gov", ask: ["include it in the governor's budget", "keep it out of the governor's budget"], role: "Proposes the budget the Legislature starts from." }],
    }),
    houses: {
      note: "Each house then sets how much each of its committees can spend.",
      reps: ["help get it into the committee's budget bill", "help keep it out of the committee's budget bill"],
      chair: ["include it in their budget bill", "keep it out of their budget bill"],
      role: (h) => (h === "S" ? "Chairs the Senate Finance Committee, which reviews the Senate's budget bills." : "Chairs the House Ways and Means Committee, which reviews the House's budget bills."),
    },
    // ("The House passed most of its budget bills by May 4 and the Senate by May 6.")
    passedWords: "passed most of its budget bills by",
    chairAsk: ["include it in their budget bill", "keep it out of their budget bill"],
    final: (y) => `Conference committees settle the final budget bills, usually in May${y % 2 ? "; the two-year budget must be in place by June 30" : ""}.`,
    finalReps: ["help keep it in the final budget bill", "help keep it out of the final budget bill"],
  },
  // The governor can veto items in an appropriation bill (Minn. Const. art. IV, sec. 23): an omnibus bill's part that
  // spends money can be vetoed alone (tracker.html's viaPlan()).
  itemVeto: true,
  // Bills that became law inside a committee's omnibus bill (build_data.py's omnibus_comms(): 5 committees; S.F. 2909 of 2023
  // took in 61): the ask to the chair, and the asks for a bill now part of one (tracker.html's omniComm(), viaPlan()).
  omnibusAsks: true,
  // How's "Omnibus bills" (tracker.html's omnibusTab(), 2026-11-30).
  // How's picture of bills riding in a bigger bill, and Statistics' "How 2023–24's laws passed" (tracker.html's
  // omnibusPic(), omnibusStats(), 2026-12-03): how they get in, the day marked under the big bill ("floor": the day a
  // committee first approved it; "final": its last passage) and what happens next.
  omnibusPic: { into: "a committee puts them inside one bigger bill", at: "floor", atLabel: "the committee puts it together", pass: "both houses pass it" },
  omnibusHow: `<p>Much of what becomes law each year passes in a few large bills, one for each budget area: public safety, education, health and human services, and so on. The committee for each area writes its own omnibus bill and puts in the text of smaller bills it has heard, many of which never get a vote of their own. Committees often lay a bill over “for possible inclusion” in their omnibus bill.</p>
    <p><b>Who decides what goes in:</b> the committee's chair, in the weeks before the committee deadlines, usually March to May; then, in May, a conference committee of members from both houses writes the final version. The governor signs or vetoes the whole bill, but can veto items that spend money one by one.</p>`,
  secondCommittee: "Bills that spend money go on to a finance committee and then the Senate Finance or House Ways and Means Committee; tax bills go to each house's Taxes Committee. Many end up folded into an omnibus bill.",
};
