// Where a bill is, in words, in one copy. Every view that names a bill's status uses BillFacts.words(): each state's page
// (its Bills rows, opened panels and Watchlist tab: build_data.py puts this file in the page beside watchrules.js) works
// it out in the browser from the bill; the build works it out the same way (lists_pages/billlabels.js runs this file in
// Node over every bill) and writes it into the status rows, the issue files and the search files, which the front page,
// the issue pages, /your-bills/, /list/ and the list editor show as written. So a bill reads the same everywhere.
//   BillFacts.make(S, opt): the readings that need a bill's history, for one session of one state (S: its profile; opt:
//     {WR (watchrules.js's rules), facts() ({session, current, upcoming}), today(), fmtDate(d)}): .factsOf(b) gives the
//     facts words() reads, and the page's own helpers (endedOf, isAmendment, secondPassage, toVoters, votersDone,
//     ballotLine, continuedTo, billsDied, gateBack), and the plain words for an action (.plainAction(t, d, acts, short),
//     .newsWhat(t, d, b), .latestNews(b): the build writes the last into the status rows, so "New: ..." reads the same
//     on /your-bills/ and the front page as on the state's page).
//   BillFacts.words(S, f): the status words from those facts.
//   BillFacts.nextStep(S, f): what comes next for an amendment or a measure sent to the voters (the watchlist's "due" line).
//   BillFacts.newsDay(actions, routine): the latest day with an action that isn't paperwork; isNew(seen, day): "New".
//   BillFacts.hash(num): which piece or shard holds a bill (FNV-1a of its number without the version letter; build_data.py's
//     shard_of() is the same, and test/hash_check.py checks the two agree).
//   BillFacts.runProfile(src, session, F): a state's profile.js run outside its page (/your-bills/, the build).
//   BillFacts.numText(st, num): a bill number as shown ("HB 1005", Maine's "LD 307").
const BillFacts = (() => {
  const commPlain = (n) => (n || "").replace(/ And /g, " and ").replace(/ Committee$/, "");
  // "the Health Committee"; a name that starts with "Committee" as it is ("the Committee of the Whole").
  // (A name with "Committee" in it keeps it once: "the Select Committee on Aging", not "... on Aging Committee", 2026-12-26.)
  const hasComm = (n) => /\b(?:sub)?committee\b/i.test(n || "");
  const commThe = (n) => { const c = commPlain(n); return hasComm(c) ? `the ${c}` : `the ${c} Committee`; };
  const ymd = (d) => (/^\d{8}$/.test(d || "") ? `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}` : d || "");
  // A history line saying a bill's contents went into another (states/part_of.py's LINE, loosely: it's matched only on
  // the day part_of.py found).
  const FOLD_LINE = /incorporat|includ|insert|placed in|amended into|rolled into|folded into|final disposition/i;
  const BALLOT_MONTHS ="January|February|March|April|May|June|July|August|September|October|November|December";
  // FNV-1a, 32 bits, of the number without its amendment letter ("S1234A" and "S1234" land together).
  function hash(num) {
    let h = 0x811c9dc5;
    for (const c of String(num).replace(/(\d)[A-Z]$/, "$1")) h = Math.imul(h ^ c.charCodeAt(0), 0x01000193) >>> 0;
    return h;
  }
  function make(S, opt) {
    const F = () => opt.facts();
    const today = () => opt.today();
    const fmtDate = (d) => (opt.fmtDate ? opt.fmtDate(d) : d || "");
    const acts = (b) => (b.vers || []).flatMap((v) => v.actions || []);
    // A constitutional amendment that doesn't go to the governor (S.amendments: New York's concurrent resolutions): it
    // passes two separately elected Legislatures (or once, S.amendmentOnce), then the voters. Elsewhere "Constitutional
    // amendments" is just a topic (Virginia's are bills setting up the ballot question, which the governor signs).
    const isAmendment = (b) => !!S.amendments && (b.topics || []).includes("const");
    // A bill the Legislature refers to the voters (Colorado's TABOR questions): it passes both houses and goes on the
    // ballot, not to the governor. The converter marks it `ballot`.
    const toVoters = (b) => !!b.ballot && !isAmendment(b);
    // Its second passage: the version in the session two years earlier passed both houses (or the state decides it per
    // bill, S.amendmentFinal; or one passage is enough, S.amendmentOnce).
    const secondPassage = (b) => (S.amendmentFinal ? !!S.amendmentFinal(b) : !!S.amendmentOnce || (b.earlier || []).some((e) => e[0] === F().session - 2 && e[2] >= 3));
    // A first passage the next Legislature let die (2026-11-26: Nevada's AJR 6 of 2023 read "Passed the first of two
    // rounds" long after the 2025 session let it die): the state's own record of its second round (b.lapsed, b.passedAgain:
    // Nevada's converter reads it), or its version in the next Legislature, linked by the state's records (b.later), that
    // didn't pass both houses once that Legislature's time is up (S.amendmentNext(session): {sessions: [the next
    // Legislature's sessions], ends: its last day, label: "2025-26"}). No linked version says nothing: second passages
    // aren't always linked (New York's 2021 S517, Iowa's flat tax of 2024), so the first passage is left as it was.
    // Returns the status words ("Died: not passed again in 2025"), or "".
    function lapsedOf(b) {
      if (!isAmendment(b) || b.stage !== 3 || b.passedAgain || secondPassage(b)) return "";
      const nx = S.amendmentNext?.(F().session);
      const words = () => `Died: not passed again${nx?.label ? ` in ${nx.label}` : " by the next Legislature"}`;
      if (b.lapsed) return words();
      if (!nx || !(today() > nx.ends)) return "";
      const vs = (b.later || []).filter((e) => nx.sessions.includes(e[0]) && e[2] !== -2);
      return vs.length && !vs.some((e) => e[2] >= 3) ? words() : "";
    }
    // After its second passage it goes on the ballot in November: that year's if it passed by July, else the next year's.
    // A result entered from an official source (states/<st>/ballot_results.json, build_data.py's ballot_results():
    // b.ballotResult = [result, yes %, election day]): "Approved by voters (November 2025, 52%)".
    // (2026-12-02) Also [kind, null, day, words] for an amendment taken off the ballot ("removed": by a court; "withdrawn":
    // by the Legislature, from the entry or the record, Maryland's: "Withdrawn by the Legislature (March 2026, by SB933 of
    // 2026)"); [result, yes %, day, words, challenge] adds "; certification challenged in court" (Texas's 2021
    // Proposition 2); and ["scheduled", null, election day] is no result, only the election the measure goes to, which
    // ballotLine() says instead of the state's rule (Louisiana's SB 68 of 2026: April 2027).
    const monthOf = (d, day) => new Date(`${d}T12:00:00Z`).toLocaleDateString("en-US", { month: "long", ...(day ? { day: "numeric" } : {}), year: "numeric", timeZone: "UTC" });
    const OFF = { removed: "Removed from the ballot by court order", withdrawn: "Withdrawn by the Legislature" };
    const decided = (b) => !!b.ballotResult && b.ballotResult[0] !== "scheduled";
    function resultWords(b) {
      const r = b.ballotResult;
      if (!r || r[0] === "scheduled") return "";
      if (OFF[r[0]]) {
        const own = r[3] || "", by = /^by /.test(own) ? own : "";
        return by || !own ? `${OFF[r[0]]}${r[2] || by ? ` (${[r[2] ? monthOf(r[2]) : "", by].filter(Boolean).join(", ")})` : ""}` : own;
      }
      const when = r[2] ? monthOf(r[2]) : "";
      const pct = typeof r[1] === "number" ? `${Math.round(r[1])}% yes` : "";
      const more = [when, pct].filter(Boolean).join(", ");
      return r[3] || `${r[0] === "approved" ? "Approved" : "Rejected"} by voters${more ? ` (${more})` : ""}${r[4] ? `; ${r[4]}` : ""}`;
    }
    function ballotLine(b) {
      if (decided(b)) return `${resultWords(b)}.`;
      // An election entered by hand ("scheduled"): its own day, not the state's rule.
      const sched = b.ballotResult && b.ballotResult[0] === "scheduled" ? b.ballotResult[2] : "";
      if (sched) return today() > sched ? `It went to the voters in ${monthOf(sched)}. The result isn't shown here.` : `Next: the voters, on ${monthOf(sched, true)}.`;
      if (S.ballotLine) return S.ballotLine(b);
      const d = [b.dates?.passS, b.dates?.passA].filter(Boolean).sort().pop() || "";
      let y = S.ballotYear ? S.ballotYear(d) : +d.slice(0, 4) + (d.slice(5, 7) > "07" ? 1 : 0);
      if (S.ballotEvenYears && y % 2) y++;
      return today() > `${y}-11-10` ? `It went to the voters in November ${y}. The result isn't shown here.` : `Next: the voters, in November ${y}.`;
    }
    // An amendment (or a measure referred to the voters) whose election has passed: "Went to the voters (November 2025)".
    function votersDone(b) {
      if (b.stage !== 3 || S.amendmentDone || !((isAmendment(b) && secondPassage(b)) || toVoters(b))) return "";
      if (decided(b)) return resultWords(b);
      const line = ballotLine(b);
      if (!/^It went to the voters/.test(line)) return "";
      const m = line.match(new RegExp(`(${BALLOT_MONTHS}) (\\d{4})`));
      return m ? `Went to the voters (${m[1]} ${m[2]})` : "Went to the voters";
    }
    // A bill kept over to the next session (Virginia's continued bills, New Hampshire's retained ones).
    const continuedTo = (b) => S.continuedTo?.(b) || null;
    // How a bill ended before the session did: the state's own reading (S.endedNote: North Dakota's floor defeats,
    // Mississippi's deadlines), or a committee step that ends it (S.heldAction: Massachusetts's study orders).
    // The bill its contents went into, where its history says so (states/part_of.py, the rows' columns 29 and 32): b.partOf,
    // a law, [number, chapter, the law's day, the day]; b.into, a bill not (yet) a law, [number, the day]. {num, day
    // (YYYY-MM-DD, or "" when only a law's list or a summary says so), law}, or null.
    function foldOf(b) {
      if (!b || b.stage > 3) return null;
      if (Array.isArray(b.partOf)) return { num: b.partOf[0], day: ymd(b.partOf[3]), law: true };
      if (Array.isArray(b.into) && b.stage <= 2) return { num: b.into[0], day: ymd(b.into[1]), law: false };
      return null;
    }
    // The history line that says so, on that day: news, worded "Now part of HB148" (newsWhat()).
    const foldLine = (b, d, t) => { const f = foldOf(b); return !!f && !!f.day && d === f.day && FOLD_LINE.test(t || ""); };
    function endedOf(b) {
      const own = b.stage <= 2 && S.endedNote?.(b);
      if (own) return own;
      // (Its contents went into a bill that's still moving, or that stopped: "Now part of HB148".)
      const fo = foldOf(b);
      if (fo && !fo.law) return { status: `Now part of ${fo.num}`, when: `Its contents went into ${fo.num}${fo.day ? `, ${fmtDate(fo.day)}` : ""}.`, tail: "" };
      if (b.stage !== 0 || !S.heldAction) return null;
      const held = (x) => (S.heldAction instanceof RegExp ? S.heldAction.test(x) : x === S.heldAction);
      const hit = acts(b).filter(([, x]) => held(x)).pop();
      if (!hit) return null;
      // (Taken up again after it: S.heldUndone, a committee's vote or its calendar on a later day, in either version.
      // Tennessee's HB 308 of 2025, off notice in February, voted down in committee in April, read "Set aside". 2026-12-11.)
      if (S.heldUndone && acts(b).some(([d, x]) => d > hit[0] && S.heldUndone.test(x || ""))) return null;
      const where = b.comm ? ` by ${commThe(b.comm)}` : "";
      return { status: `${S.heldLabel}${where}`, when: `${S.heldLabel}${where}, ${fmtDate(hit[0])}.`, tail: S.heldTip || "" };
    }
    // True once the current session is over and its unpassed bills have died with it (Texas between its odd-year
    // sessions, Virginia after its spring session); not New York's, which can still move until December 31. A state
    // whose bills die only later keeps New York's wording until that day: out of time, but not dead yet.
    const billsDied = () => opt.WR.floorVotesOver() && (S.floorVotesEnd === false || (!!S.diesAfterFloor
      && (/\bdied\b/.test(S.diesAfterFloor(opt.WR.lastYear(F().session))) || !S.sessionEnds || today() > S.sessionEnds(F().session))));
    // Illinois: back in Rules or Assignments after a committee approved it means it missed a deadline: {ok (the
    // approval), back (the referral back)}, or null.
    // A bill its committee approved and sent toward the floor (dates.floor: History's "Approved by committee and sent to
    // the floor") that then sat in, or was sent to, a Rules committee (Illinois's Rule 19 re-referrals and its Senate's
    // Assignments, New York's end-of-session "COMMITTED TO RULES", Washington's "X file", a calendar committee), or where
    // nothing followed, and never got a floor vote (2026-12-06, the owner): {v (the version), rules (a Rules-like
    // committee holds it)}, or null. Sent from there to another policy committee, it's back in committee: null.
    // (Not a policy committee named for rules too: Idaho's House "Judiciary, Rules and Administration", H489 of 2026.)
    const GATE = /^(?!.*judiciary,? rules).*\b(?:rules|assignments|calendars?)\b/i;
    function heldOf(b) {
      const D = b.dates || {};
      if (b.stage !== 0 || !D.floor) return null;
      const v = (b.vers || []).find((x) => (x.actions || []).some(([d]) => d === D.floor));
      if (!v) return null;
      // (A passage that still counts, not reconsidered since: not held before its floor vote. Utah's HJR 25 of 2026
      // passed the House and was held in the Senate's Rules; its stage reads 0. New York's S4408A of 2025-26, passed
      // in February 2026 and then recalled, "VOTE RECONSIDERED", and committed to Rules, is held.)
      const counted = [D.passS, D.passA].filter((d) => d && !(D.died && d <= D.died)).sort().pop();
      if (counted && !(v.actions || []).some(([d, t]) => d >= counted && /\breconsider/i.test(t || ""))) return null;
      const sent = (v.actions || []).filter(([d, t]) => d && d >= D.floor && /\b(?:re-?)?referred to\b|\b(?:re)?committed to\b/i.test(t || ""));
      const last = sent[sent.length - 1];
      if (last && (!GATE.test(last[1]) || /for printing/i.test(last[1]))) return null;
      // (voted: it passed a house before the end-of-year reset sent it back, Washington's and New York's resets: it did get
      // a floor vote, so the words don't say it never did.)
      // (Rules approved it since, Missouri's "The Rules - Legislative Committee voted do pass": not held there; it waited
      // for a floor vote.)
      const acts = v.actions || [], at = last ? acts.lastIndexOf(last) : -1;
      const passedOn = at >= 0 && acts.slice(at + 1).some(([, t]) => /\bdo pass\b|^reported\b/i.test(t || "") && !/\bnot\b|referred|committed/i.test(t || ""));
      return { v, rules: !passedOn && (!!last || GATE.test(v.committee || b.comm || "")), voted: !!(D.passS || D.passA) };
    }
    // One house's own version (a twin's, New York's same-as or Wisconsin's companion bill) its committee reported and
    // then sent to a Rules committee, its last referral, with no floor vote: true (roadOf()'s twin lanes, 2026-12-06).
    function heldVer(v) {
      const acts = (v && v.actions) || [];
      const isRef = (t) => /\b(?:re-?)?referred to\b|\b(?:re)?committed to\b/i.test(t);
      const i = acts.map(([, t]) => t || "").findLastIndex(isRef);
      if (i < 0 || !GATE.test(acts[i][1]) || /for printing/i.test(acts[i][1])) return false;
      if (acts.slice(i + 1).some(([, t]) => /\bpassed\b|\bdo pass\b|^reported\b/i.test(t || ""))) return false;
      const j = acts.slice(0, i).map(([, t]) => t || "").findLastIndex(isRef);
      if (acts.slice(j + 1, i).some(([, t]) => /\bpassed\b/i.test(t || ""))) return false;   // (sent to the other house's Rules)
      // (New York's "1ST REPORT CAL.1248" and "ADVANCED TO THIRD READING" are its committee's report.)
      return acts.slice(j + 1, i + 1).some(([, t]) => /^reported\b|\bdo pass\b|\breport cal\b|advanced to third reading/i.test(t || "") && !/\bnot\b|without recommendation/i.test(t || ""));
    }
    function gateBack(b) {
      const gv = S.gates && (b.vers || []).find((v) => v.committee === b.comm && S.gates[v.p[0]] === b.comm);
      if (!gv) return null;
      const a = gv.actions, back = a.map(([, x]) => x).lastIndexOf(`REFERRED TO ${(b.comm || "").toUpperCase()}`);
      const ok = a.slice(0, Math.max(back, 0)).filter(([, x]) => x === "REPORTED").pop();
      return ok ? { ok, back: a[back] } : null;
    }
    // The facts words() reads (each step can fail on a profile hook that needs the page: then it's left out).
    function factsOf(b) {
      const f = F(), x = { stage: b.stage, comm: b.comm || "", current: !!f.current, up: !!f.upcoming, passedIn: b.passedIn || "",
        differ: b.differ || "", conf: !!b.conf, rewrite: b.rewrite ? b.rewrite.h : "", exec: S.executive?.the || "the governor" };
      const tryIt = (fn, d) => { try { return fn(); } catch (e) { return d; } };
      // (A special session's bill: alive while its session is fresh, whatever became of the regular session.)
      const sp = opt.WR.special?.(b) || "";
      x.alive = x.current && (sp ? sp === "live" : !tryIt(billsDied, false));
      x.carried = b.stage <= 2 ? tryIt(() => continuedTo(b), null) || "" : "";
      const own = b.stage <= 2 && tryIt(() => S.endedNote?.(b), null);
      const ended = own || (b.stage <= 2 ? tryIt(() => endedOf(b), null) : null);
      // (A bill carried over isn't ended by a committee step; a state's own reading still wins.)
      x.ended = own ? own.status : ended && !(b.stage === 0 && x.carried && !x.alive) ? ended.status : "";
      x.stops = !!ended;  // (it can't move again this session: the watchlist's "Out of time")
      x.gate = b.stage === 0 && !x.ended && !!tryIt(() => gateBack(b), null);
      // (Approved by its committee, then held in Rules or with nothing after: never got a floor vote. heldOf().)
      const held = b.stage === 0 && !x.ended ? tryIt(() => heldOf(b), null) : null;
      x.held = held ? (held.rules ? "rules" : "floor") : "";
      x.heldVoted = !!held?.voted;
      // (Its full house voted it down: its last passage vote, in the converters' shared words, "FAILED". Arizona's HB 2096
      // of 2024, 29-28 and 27-31, both short of the 31 it needed, read "Died awaiting a floor vote". 2026-12-11.)
      x.floorDown = b.stage === 1 && !x.alive && !x.ended && acts(b).filter(([, t]) => /^(?:PASSED\b|FAILED$)/.test(t || "")).pop()?.[1] === "FAILED";
      // (Maine: both houses passed it to be engrossed, not both enacted it: S.engrossedBoth, 2026-12-06.)
      const D = b.dates || {};
      x.engrossed = !!S.engrossedBoth && b.stage === 2 && !b.differ && !!D.passS && !!D.passA && ![D.passS, D.passA].some((d) => D.died && d <= D.died);
      x.amend = isAmendment(b);
      x.ballot = toVoters(b);
      x.second = x.amend && b.stage === 3 && tryIt(() => secondPassage(b), false);
      x.lapsed = x.amend && b.stage === 3 && !x.second ? tryIt(() => lapsedOf(b), "") : "";
      x.voted = b.stage === 3 ? tryIt(() => votersDone(b), "") : "";
      // A law's own words while it isn't in force yet (S.lawText: the District's acts, under review by Congress).
      x.lawText = b.stage === 5 && S.lawText ? tryIt(() => S.lawText(b), "") || "" : "";
      // Its contents became law inside a larger bill (build_data.py's part_of(): "Passed as part of HF1830").
      x.partOf = b.stage <= 3 && b.partOf ? (Array.isArray(b.partOf) ? b.partOf[0] : b.partOf) : "";
      if (x.partOf) x.stops = true;
      // Out of time while the session is still open on paper (2026-12-06, the owner: NY S9072A passed the Senate, then floor
      // votes ended in June; it dies December 31): a bill that passed one house, still alive, in a state whose floor votes
      // end before its session does (the profile's floorVotesEnd, and diesAfterFloor not yet "died"). words() says so.
      x.floorOver = x.alive && !sp && !x.up && b.stage === 2 && !x.stops && !x.carried && S.floorVotesEnd !== false && tryIt(() => opt.WR.floorVotesOver(), false);
      return x;
    }
    // An action in plain words. The API's action log is in capitals with abbreviations: "ORDERED TO THIRD READING RULES
    // CAL.897". d is the action's date and acts the other actions of its bill or version, for a state's own wording of a
    // step that depends on when it happened (S.actionWords: New York's second-year reset); short asks for a few words
    // (row, news). (The state's page words every action with it; the build words each bill's latest news with it, for
    // the views that show a bill without its page: newsWhat().)
    const HOUSE_WORDS = Object.values(S.houses || {}).map((h) => h.toLowerCase()).join("|");
    const EXEC_THE = (S.executive && S.executive.the) || "the governor";
    // The second house's passage that replaced the bill's text (b.rewrite: {h, day}, Congress's "vehicle" bills), or a
    // state's committee substitute or amendment that did ("gut and amend", states/rewrites.py: NC's "Com Substitute
    // Adopted", California's "author's amendments", Illinois's "House Floor Amendment No. 2 Adopted"): news above any
    // other step but a decision, worded "The Senate replaced its text".
    const rewriteStep = (b, d, t) => !!(b && b.rewrite && d === b.rewrite.day && (b.rewrite.newVer === false
      ? /substitut\w* adopted|amendment no\. \d+ adopted|author's amendments|\bamended\b/i.test(t || "") : /^PASSED\b/.test(t || "")));
    // (The line saying its contents went into another bill is news as big as a decision: foldLine().)
    // (On a law, a failed override vote ranks last among its day's lines: Vermont's H 72 of 2024, the Senate's 19-10
    // then 20-9 the same day, read "Override failed, 19–10"; Kansas's and Oklahoma's line-item override votes.)
    const lawWeight = (b, t) => (b && b.stage === 5 && overrideFailed(t) ? WEIGHT.length + 1 : weightOf(t));
    const newsWeight = (b, [d, t]) => (rewriteStep(b, d, t) ? -1 : foldLine(b, d, t) ? 0 : lawWeight(b, t));
    // Lines already in English but in the legislature's own terms, as rows, watchlist cards and /your-bills/ showed them
    // (2026-12-06, the wording review: California's, Texas's, Wisconsin's and Congress's most common ones). Whole lines,
    // matched on the record's own text.
    const WRITTEN = [
      // (Wisconsin's: no vote, the veto stood at the deadline. A vote that failed is "Override failed": overrideWords().)
      [/^Failed to pass notwithstanding the objections of the Governor pursuant to Joint Rule (\d+)\.?$/i, "The veto stands: no override vote by the deadline (Joint Rule $1)"],
      [/^Died at Desk\.?$/i, "Died when the session ended"],
      [/^From committee without further action\.?$/i, "Died in committee"],
      [/^From committee: Filed with the Chief Clerk pursuant to Joint Rule 56\.?$/i, "Died in committee"],
      [/^Died pursuant to Art\. IV, Sec\. 10\(c\) of the Constitution\.?$/i, "Died: missed the deadline to pass its house"],
      [/^Died on inactive file\.?$/i, "Died on the floor calendar"],
      [/^Placed on intent calendar\.?$/i, "Listed for a possible Senate floor vote"],
      [/^Read 3rd time\.?$/i, "Final reading on the floor"],
      [/^Recommendations filed with the Speaker\.?$/i, "Committee report filed"],
      [/^Committee report sent to Calendars\.?$/i, "Sent to the Calendars Committee"],
      // (Arkansas's line when a bill becomes law, signed or not: "Notification that HB1876 is now Act 927".)
      [/^Notification that \S+ is now Act (\d+)\.?$/i, "Became law as Act $1"],
      [/^Subcommittee on (.+?) Discharged\.?$/i, "Taken out of the $1 Subcommittee"],
      [/^Referred to the Committee on (?:the )?([^,]+?),? and in addition to .*$/i, "Sent to the $1 Committee (and others)"],
      // Hearings that took place (HEARD, 2026-12-07), shown as a bill's latest step and in History: Congress's Senate lines
      // ("Committee on Energy and Natural Resources Subcommittee on National Parks. Hearings held. Hearings printed: ...").
      // (California's and Maryland's are worded by their profiles' actionWords().)
      [/^(?:Committee on ([^.]+?)(?: Subcommittee on ([^.]+))?|Subcommittee on ([^.]+))\. Hearings held\b.*$/i,
        (m, c, sub, sub2) => (sub || sub2 ? `Hearing in the Subcommittee on ${sub || sub2}` : `Hearing in the Committee on ${c}`)],
      // (Rhode Island's "Committee heard", Oregon's "Public Hearing held.",
      // Maine's and Oregon's work sessions with Maine's result: TABLED, ONTP ought not to pass, OTP-AM ought to pass as amended.)
      [/^Committee heard$/i, "Heard in committee"],
      [/^Public Hearing held\.$/i, "Public hearing held"],
      [/^Work Session Held(?:: *(TABLED?|TAB|ONTP|OTP-AM|OTP))?\.?$/i, (m, r) => `Committee work session${!r ? ""
        : /^TAB/i.test(r) ? "; tabled" : /^ONTP$/i.test(r) ? "; voted ought not to pass" : /^OTP-AM$/i.test(r) ? "; voted ought to pass as amended" : "; voted ought to pass"}`],
    ];
    function plainAction(t, d, acts, short) {
      // (An override vote that fell short, in any state's words: "Override failed, 23–37". Not California's "Veto
      // sustained." entered with "Stricken from file." when no one moved to override: vetoPaper().)
      if (overrideFailed(t) && !(/^veto sustained\.?$/i.test(t) && (acts || []).some(([x, u]) => x === d && /stricken from file/i.test(u || ""))))
        return overrideWords(t, d, null, !short);
      const own = d && S.actionWords?.(t, d, acts || [], short);
      if (own) return own;
      // A committee report without a recommendation isn't an approval (Nevada's "recommended: without recommendation", New
      // Mexico's, Minnesota's, West Virginia's lines beside the shared "REPORTED"; not Washington's minority reports).
      const sameDay = (re) => !!d && (acts || []).some(([x, u]) => x === d && re.test(u || ""));
      if (t === "REPORTED" && sameDay(/^(?!minority).*(?:without (?:a )?recommendation|no recommendation\b(?! \())/i)
        && !sameDay(/do pass|favorabl|recommend(?:ed|s)? (?:that )?(?:it )?pass/i)) return "Sent on by committee without a recommendation";
      // Actions already written in plain English (Virginia's) are kept as written unless a rule below fits.
      const written = /[a-z]/.test(t || "");
      if (written) for (const [re, w] of WRITTEN) if (re.test(t)) return t.trim().replace(re, w);
      // A referral written out that already names the committee as one ("Referred to the Committee on Oversight and
      // Government Reform, and in addition to ...", Congress's) is kept as written: the rule below made it "Referred to
      // the The Committee On Oversight ... Committee" (2026-11-22).
      if (written && /^(?:re-)?referred to\b/i.test(t) && /\bcommittees?\b/i.test(t)) return t;
      // (Colorado's "Referred to the voters" step, 2026-12-03: was "Referred to the The Voters Committee".)
      if (written && /^referred to the voters$/i.test(t)) return t;
      let s = (t || "").toLowerCase()
        .replace(/\b([sa])(\d+[a-z]?)\b/g, (m, h, n) => h.toUpperCase() + n.toUpperCase())
        .replace(/\bcal\.(\d+)/g, "calendar $1").replace(/\bchap\.(\d+)/g, "chapter $1")
        .replace(/\b(memo|veto)\.(\d+)/g, "$1 $2").replace(new RegExp(`\\b(${HOUSE_WORDS}|governor|rules)\\b`, "g"), (w) => w[0].toUpperCase() + w.slice(1))
        .replace(/\bthird reading (Rules) calendar/, "third reading, $1 calendar");
      // The state's shorthand, in plain words.
      const cap = (c) => c.replace(/\b[a-z]/g, (x) => x.toUpperCase()).replace(/ (And|Of|The|For|On)\b/g, (m, w) => ` ${w.toLowerCase()}`);
      const comm = (c) => (/^rules$/i.test(c) ? "the Rules Committee" : /^calendar$/i.test(c) ? "the floor calendar" : hasComm(c) ? `the ${cap(c)}` : `the ${cap(c)} Committee`);
      const PLAIN = [
        [/^reported (?:referred|and committed) to (.+)$/, (m, c) => `Approved by committee; sent to ${comm(c)}`],
        [/^reported$/, () => "Approved by committee"],
        [/^reported with committee amendments$/, () => "Approved with changes"],
        [/^reported as a committee substitute$/, () => "Approved as a rewritten bill"],
        [/^reported to calendar for consideration$/, () => "Sent to the floor calendar for consideration"],
        [/^committee discharged and committed to (.+)$/, (m, c) => `Taken out of committee; sent to ${comm(c)}`],
        [/^(?:re-)?referred to (.+)$/, (m, c) => `Referred to ${comm(c)}`],
        [/^committed to (.+)$/, (m, c) => `Sent to ${comm(c)}`],
        [/^recommitted to (.+)$/, (m, c) => `Sent back to ${comm(c)}`],
        [/^held for consideration in (.+)$/, (m, c) => `Held in ${comm(c)} (not advanced)`],
        [/^Rules report calendar (\d+)/, (m, n) => `Approved by the Rules Committee (calendar ${n})`],
        [/^(?:ordered|advanced) to third reading,? (?:Rules )?calendar (\d+)/, (m, n) => `Placed on the floor calendar for a vote (calendar ${n})`],
        [/^(?:ordered|advanced) to third reading$/, () => "Placed on the floor calendar for a vote"],
        [/^3rd reading calendar (\d+)/, (m, n) => `On the floor calendar for a vote (calendar ${n})`],
        [/^(1st|2nd) report cal(?:endar|\.)?.*$/, (m, n) => `${n === "1st" ? "First" : "Second"} report to the floor`],
        [/^amend(?: \(t\))? and recommit to (.+)$/, (m, c) => `Amended by the sponsor; back to ${comm(c)}`],
        [/^amended(?: \(t\))? on third reading (\w+)$/, (m, n) => `Amended while on the floor calendar (${n.toUpperCase()})`],
        [/^print number (\w+)$/, (m, n) => `New version printed (${n.toUpperCase()})`],
        [/^substituted by ([A-Z]+\d\w*)$/, (m, n) => `Replaced by the other house's version, ${n}`],
        [/^substituted for ([A-Z]+\d\w*)$/, (m, n) => `Took the place of this house's own version, ${n}`],
        [/^passed (Senate|Assembly|House)$/, (m, h) => `Passed the ${h}`],
        [/^passed (Senate|Assembly|House) by voice vote$/, (m, h) => `Passed the ${h} by voice vote`],
        [/^repassed (Senate|Assembly|House)$/, (m, h) => `Passed the ${h} again`],
        [/^delivered to (Senate|Assembly|House)$/, (m, h) => `Sent to the ${h}`],
        [/^returned to (Senate|Assembly|House)$/, (m, h) => `Sent back to the ${h} after passing`],
        [/^delivered to Governor$/, () => `Sent to ${EXEC_THE}`],
        [/^died in (Senate|Assembly|House)$/, (m, h) => `Died in the ${h}`],
        [/^signed chapter (\d+)$/, (m, n) => `Signed into law (chapter ${n})`],
        [/^enacted chapter (\d+)$/, (m, n) => `Became law (chapter ${n})`],  // (Virginia: the governor's amendments accepted)
        [/^vetoed memo (\d+)$/, (m, n) => `Vetoed (memo ${n})`],
        [/^approval memo (\d+)$/, (m, n) => `Governor's signing memo (memo ${n})`],
        [/^(?:recommit, )?enacting clause stricken$/, () => "Withdrawn by the sponsor"],
      ];
      // (A record holding both houses' versions, led by the bill that took the other's place: New York's A9349B of 2025
      // took S8623B's place, and S8623B's own "SUBSTITUTED BY A9349B" read "Replaced by the other house's version,
      // A9349B" on A9349B's row, naming itself. With the record's "SUBSTITUTED FOR" line beside it, it names the bill
      // set aside. test/wording_check.js FAILs on a line naming the record's own number.)
      const subFor = /^substituted by /.test(s) && (acts || []).map((a) => /^SUBSTITUTED FOR ([A-Z]+\d\w*)$/i.exec((a && a[1]) || "")).find(Boolean);
      if (subFor) return `Took the place of the other house's version, ${subFor[1].toUpperCase()}`;
      let ruled = false;
      for (const [re, fn] of PLAIN) if (re.test(s)) { s = s.replace(re, fn); ruled = true; break; }
      if (written && !ruled && !/^(?:re-)?referred to /.test(s)) return t;
      // Committee names after "referred to" and similar read as names.
      s = s.replace(/^((?:re-)?referred to|recommitted to|committed to|reported and committed to|reference changed to|held for consideration in|amend and recommit to) (.+)$/, (m, v, c) => `${v} ${c.replace(/\b[a-z]/g, (x) => x.toUpperCase()).replace(/ And /g, " and ")}`);
      return s.charAt(0).toUpperCase() + s.slice(1);
    }
    // The main thing that happened to a bill, for "New: ..." ("Signed into law"). (The passage that made it pass both
    // houses says so, as the bill's status does, not "Passed Senate".)
    const PB = S.passedBothText || "Passed both houses";
    const newsWhat = (t, d, b) => (rewriteStep(b, d, t) ? `The ${(S.houses || {})[b.rewrite.h] || b.rewrite.h} replaced its text`
      : foldLine(b, d, t) ? `Now part of ${foldOf(b).num}`
      : b && b.stage >= 3 && /^(?:RE)?PASSED\b/.test(t) && d === [b.dates.passS, b.dates.passA].sort().pop() ? PB
      : withCopy(b, d, t, plainAction(t, d, b ? acts(b) : [], true).replace(/; back to .*$/, "").replace(/ \((?:calendar|chapter|memo) \d+\)$/, "")));
    // A record holding more than one bill (Maryland's cross-files, New York's same-as bills, Virginia's and Texas's
    // identical bills, Congress's companions: the number shown first leads): a step of one of the others is named as
    // its own, "SB 158: Hearing in the ... Committee" (2026-12-06: MD HB 394's row said "Hearing (Education, Energy, and
    // the Environment)", SB 158's Senate hearing, as if HB 394 had had it). The house follows the number only where the
    // number doesn't name it (Maine's "LD 123 (Senate): ..."); the governor's steps and the law's (signed, vetoed, became
    // law, chaptered) are the record's, not one bill's, and take no number: "Signed" (the owner, 2026-12-07).
    // copyOf(b, d, t): that bill's number without its version letter, or "" when the step is the lead's (an amended
    // print of it, "S1234A", is the lead too). History's "Every action" lists each bill's own actions under its number.
    const baseOf = (n) => String(n || "").replace(/(\d)[A-Z]$/, "$1");
    function copyOf(b, d, t) {
      const vs = (b && b.vers) || [];
      if (vs.length < 2) return "";
      const lead = baseOf(vs[0].p), has = (v) => (v.actions || []).some(([x, u]) => x === d && u === t);
      if (vs.some((v) => baseOf(v.p) === lead && has(v))) return "";
      const v = vs.find((v) => baseOf(v.p) !== lead && has(v));
      return v ? baseOf(v.p) : "";
    }
    // The house a step took place in, where the bill's status could make it read as the other's (2026-12-08, the owner:
    // NC's H 565 of 2025 read "Passed the House" over "Approved by committee", a Senate committee's): a step after the
    // first house passed the bill, and before the second house passed it, is the second house's. "" where there's one
    // house, or no passage yet, or the day is a passage's own or after both (a concurrence can go to either house's
    // committee).
    function stepHouse(b, d) {
      const hs = S.houses || {}, keys = Object.keys(hs), low = keys.find((k) => k !== "S");
      if (keys.length < 2 || !low || !b || !b.dates || !d || !(b.stage >= 2)) return "";
      const D = b.dates, first = (all, one) => ((all && all.length ? all : one ? [one] : []).slice().sort()[0] || "");
      const s = first(D.passSAll, D.passS), a = first(D.passAAll, D.passA);
      if (!s && !a) return "";
      const [day1, other, day2] = !a || (s && s < a) ? [s, low, a] : [a, "S", s];
      return d > day1 && (!day2 || d < day2) ? hs[other] || "" : "";
    }
    // A step's words naming that house where they say only "committee" or "the floor" ("Approved by committee" ->
    // "Approved by a Senate committee", "Placed on floor" -> "Placed on the Senate floor"). Words that already name a
    // house or a committee ("Referred to the Rules Committee", "Hearing in the Committee on ...", Virginia's "Left in
    // Committee Rules", Idaho's "Failed in Committee - Education", "Sent back to committee: the Select Committee on ...")
    // are kept as they are.
    function inHouse(words, h) {
      const names = Object.values(S.houses || {});
      if (!h || !words || names.some((n) => new RegExp(`\\b${n}\\b`).test(words))) return words;
      const aH = `${/^[AEIOU]/.test(h) ? "an" : "a"} ${h}`;
      const bare = "[Cc]ommittee(?!\\s+(?:on|of|for)\\b|\\s+[A-Z]|\\s+-\\s|:\\s+the\\b|\\(s\\) on\\b)\\b";
      const rules = [
        [/^Committee Hearings Held\.?$/, `Hearing in ${aH} committee`],
        [/^Committee (voted)\b/, `The ${h} committee $1`],
        [/^Committee [Rr]eport\b/, `${h} committee report`],
        [new RegExp(`^${bare}`), `${h} committee`],
        [/^Approved (with changes|as a rewritten bill)$/, `Approved $1 by ${aH} committee`],
        [new RegExp(`\\b([Bb]y|[Ii]n|[Ff]rom|[Oo]ut of|[Tt]o) (?:the )?${bare}`), `$1 ${aH} committee`],
        // (Michigan's "Discharge committee approved", Pennsylvania's "Resolution to discharge committee ...", Delaware's
        // "On the committee's agenda, but not taken up" and "Not released: too few committee members signed", Wyoming's
        // "No committee report by the deadline".)
        [/^Discharge committee approved$/, `Taken out of ${aH} committee`],
        [/\bdischarge committee\b/, `discharge ${aH} committee`],
        [/\bthe committee's\b/, `${aH} committee's`],
        [/\b(No|no|few) committee\b/, `$1 ${h} committee`],
        [/^Public hearing held$/, `Public hearing held in the ${h}`],
        [/^Considered in public hearing$/, `Considered in ${aH} public hearing`],
        [/\b(on|to) (?:the )?floor\b/, `$1 the ${h} floor`],
      ];
      for (const [re, w] of rules) if (re.test(words)) return words.replace(re, w);
      return words;
    }
    // A try at overriding a veto that ended without an override (2026-12-08, the owner: it reads "Override failed", with
    // no tally when no override vote was taken): on a bill still vetoed, a motion to override tabled the same day (New
    // Jersey's A4296 of 2024: "MOTION: TO OVERRIDE VETO (KANITRA)", then "MOTION: TO TABLE (GREENWALD) (44-21-1)"), or
    // one house's override the other never voted on, once the session is over (Mississippi's HB 1648 of 2026, "The House
    // overrode the veto"; while the session goes on it is news, and the other house may still vote). The other house's
    // failed vote reads "Override failed" itself (overrideWords()); its paperwork ("No override vote in the Senate: the
    // veto stands") is skipped (vetoPaper()), leaving the first house's override as the latest step.
    function overrideStopped(b, d, t) {
      const v = b && b.stage === 6 && b.dates && b.dates.vetoed;
      if (!v || !d || !t || d < v || overrideFailed(t)) return false;
      if (OVERRIDE_MOTION.test(t)) return acts(b).some(([x, u]) => x === d && OVERRIDE_TABLED.test(u || ""));
      if (!OVERRIDE_CARRIED.test(t)) return false;
      if (!F().current) return true;
      try { return !!opt.WR.floorVotesOver(); } catch (e) { return false; }
    }
    // The words cut to a row's line, named as that bill's when the step is another's (the name kept whole), or as the
    // second house's step (stepHouse()).
    function withCopy(b, d, t, words) {
      // (An override that fell short, its vote from the bill's roll calls when the line gives none: overrideWords().)
      if (/^Override failed$/.test(words) && overrideFailed(t)) words = overrideWords(t, d, b, false);
      // (A try at an override that ended without one: a tabled motion, one house's override: overrideStopped().)
      else if (overrideStopped(b, d, t)) words = "Override failed";
      // (Never on a law: a failed vote the record shows as its latest step reads as the record words it.)
      if (b && b.stage === 5 && /^Override failed\b/.test(words)) words = t;
      const c = copyOf(b, d, t), hs = S.houses || {};
      if (!c && !lawStep(t, words)) words = inHouse(words, stepHouse(b, d));
      if (!c || lawStep(t, words)) return cutStep(words);
      const n = numText(S.code, c), h = Object.keys(hs).length > 1 && n[0] !== c[0] && hs[c[0]], pre = `${n}${h ? ` (${h})` : ""}: `;
      return pre + cutStep(words, 80 - pre.length);
    }
    // The governor's step or the law's, in the legislature's words or plain ones (withCopy()).
    const LAW_STEP = /^(?:signed|vetoed|veto\b|line[- ]item veto|partial(?:ly)? veto|pocket veto|became (?:law|public law|act)|enacted|chapter(?:ed)?\b|approved by (?:the )?governor|governor|delivered to (?:the )?governor|presented to (?:the )?governor|sent to (?:the )?governor|public (?:law|act)|session law|act no)/i;
    const lawStep = (t, words) => WEIGHT.slice(0, 3).some((re) => re.test(t || "")) || LAW_STEP.test(t || "") || LAW_STEP.test(words || "");
    // (A long line from the legislature keeps its first sentence, cut short, as a bill's row on its state's page does,
    // tracker.html's rowStep(), through withCopy(): Congress's "Referred to the Committee on X, and in addition to ... for a period to be
    // subsequently determined ..." on /your-bills/. 2026-12-05.)
    function cutStep(s, max = 80) {
      s = s.replace(/ \(Sponsor introductory remarks on measure[^)]*\)/, "");
      if (s.length > max - 10) { const first = s.split(/(?<=[a-z0-9)])\. (?=[A-Z])/)[0]; if (first.length >= 12) s = first.replace(/\.$/, ""); }
      if (s.length > max) s = s.slice(0, max - 4).replace(/[\s,;:]+\S*$/, "") + "…";
      return s;
    }
    // A bill's latest news in those words: of the actions on its latest day with news (newsDay()), the most important
    // (WEIGHT), as the state's Watchlist tab names a bill's news; "" when there's none. (What the views without the
    // page show after "New:": the build writes it into the status row.)
    function latestNews(b, routine = S.routine || ROUTINE) {
      const all = acts(b), day = newsDay(all, routine, b);
      if (!day) return "";
      const top = all.filter(([d, t]) => d === day && !routine.test(t) && !AUTHORS.test(t) && !vetoPaper(t, d, b, all)).sort((x, y) => newsWeight(b, x) - newsWeight(b, y) || !!copyOf(b, ...x) - !!copyOf(b, ...y))[0];
      return top ? newsWhat(top[1], top[0], b) : "";
    }
    // A bill's latest real step, [day, the action] (2026-11-28, the clutter audit: the list's "Latest step" sort put
    // "Amended by the sponsor" ahead of laws just signed): the latest action that isn't paperwork: not the state's routine
    // lines (as for "New"), not a change of sponsors, not an amendment's paperwork or a new print. Of a day's actions, the
    // most important (WEIGHT). When every action is paperwork, the latest one not about sponsors or printing, as before.
    // The build sorts by its day (the list part's "news"); the row's grey line names it.
    // (A committee hearing that took place is a step even where the state's routine leaves it out of "New": heard().)
    function realStep(b, routine = S.routine || ROUTINE) {
      const all = acts(b);
      let day = "", top = null;
      for (const [d, t] of all) {
        if (!d || d < day || (routine.test(t) && !heard(t, d)) || AUTHORS.test(t) || paper(t) || vetoPaper(t, d, b, all)) continue;
        let w = "";
        try { w = plainAction(t, d, all, true); } catch (e) {}
        if (paper(w) || AUTHORS.test(w)) continue;
        // (Of a day's steps, the bigger; of two alike, the bill's own over its twin's, copyOf().)
        if (d > day || !top || lawWeight(b, t) < lawWeight(b, top) || (lawWeight(b, t) === lawWeight(b, top) && copyOf(b, d, top) && !copyOf(b, d, t))) { day = d; top = t; }
      }
      if (top) return [day, top, all];
      const days = [...new Set(all.map(([d]) => d))].sort().reverse();
      for (const d of days) {
        const t = all.filter(([x]) => x === d).map(([, x]) => x).find((x) => !/^PRINT NUMBER/.test(x) && !AUTHORS.test(x) && !vetoPaper(x, d, b, all));
        if (t) return [d, t, all];
      }
      return [b.last || "", null, all];
    }
    // A line saying a committee heard the bill, on or before today (HEARD, or the state's own S.heard), and the bill's
    // such lines, [[day, line], ...] by day: History's hearing lines (tracker.html's historyBlock()).
    function heard(t, d) { return (S.heard || HEARD).test(t || "") && !!d && d <= today(); }
    function heardLines(b) {
      const seen = new Set();
      return acts(b).filter(([d, t]) => heard(t, d) && !seen.has(`${d}|${t}`) && seen.add(`${d}|${t}`)).sort((x, y) => x[0].localeCompare(y[0]));
    }
    return { factsOf, isAmendment, toVoters, secondPassage, lapsedOf, ballotLine, votersDone, resultWords, continuedTo, endedOf, billsDied, gateBack, heldOf, heldVer, commPlain,
      plainAction, newsWhat, latestNews, realStep, rewriteStep, newsWeight, foldOf, foldLine, copyOf, withCopy, stepHouse, inHouse, lawStep, heard, heardLines };
  }
  // Which news matters most, so a "New: ..." names the step that matters.
  const WEIGHT = [/^SIGNED|^ENACTED CHAP/, /^VETOED/, /^DELIVERED TO GOVERNOR/, /^(RE)?PASSED/, /^SUBSTITUTED/, /ENACTING CLAUSE STRICKEN/, /^DIED/,
    /THIRD READING|^REPORTED|RULES REPORT|DISCHARGED/, /^AMEND/, /HELD/, /REFERRED|COMMITTED/];
  // (A hearing or committee meeting, scheduled, held, put off or canceled, is news (the owner, 2026-12-06: someone who
  // saw "Hearing Feb 14" needs to know it moved), below a committee's vote: Missouri's "Public hearing held by the
  // Education Committee" and "The Education Committee voted do pass" of the same day name the vote.)
  const HEARING = /hearing|\bheard\b|subcommittee meeting|work session|executive session|mark-up|agenda|scheduled|postponed|cancell?ed|placed on (?:s\/c )?cal\b|action def|reset on|testimony|discussed it/i;
  // (The owner, 2026-12-07: of one day's steps, a house's passage, then a committee's report or vote, then a hearing,
  // then a referral. A committee's vote in plain words, "voted do pass", counts as a report; a hearing ranks just above
  // a referral, and a line naming both, "Referred; hearing set", is the hearing.)
  const COMM_VOTE = /\bdo pass\b|\bvoted (?:to )?(?:report|pass|recommend|approve)|\breported (?:favorabl|out|with|without)|\bfavorabl[ey] report|\bapproved by (?:the )?[\w ,&-]*committee|\bcommittee (?:vote|report)/i;
  const weightOf = (t) => {
    const i = WEIGHT.findIndex((re) => re.test(t)), ref = WEIGHT.length - 1;
    // (An override vote that fell short ranks with the veto: Virginia's "House sustained Governor's veto" over the same
    // day's "Passed by for the day".)
    // (So does any override vote, Wisconsin's Senate's "Passed notwithstanding the objections of the Governor, Ayes 22,
    // Noes 9" over the same day's "Messaged", and a veto in any case, "Vetoed by the governor" over its paperwork.)
    // (Of a day's override vote and veto, the vote, the later step: South Dakota's HB 1169 of 2025, all on March 31. Not
    // Louisiana's "... no vote to override is recorded" nor a line saying the veto stood without a vote, VETO_AUTO.)
    if (i !== 0 && overrideFailed(t)) return 0.8;
    if (i < 0 && OVERRIDE_TRY.test(t) && !/\bno (?:vote to )?override\b/i.test(t) && !VETO_AUTO.test(t)) return 0.9;
    if (i < 0 && /^vetoed\b/i.test(t)) return 1;
    // (In plain words, the city councils': Seattle's same-day "Sent to the Mayor" and "Signed by the Mayor" ranked alike,
    // and a watchlist named the first; 2026-12-25.)
    if (i < 0 && /^signed (?:into law|by (?:the )?(?:governor|mayor|president of the united states))\b/i.test(t)) return 0;
    if (i < 0 && /^(?:sent|delivered|submitted|presented) to the (?:governor|mayor|president)\b/i.test(t)) return 2;
    if (i >= 0 && i < ref) return i;
    if (COMM_VOTE.test(t)) return 7;
    if (HEARING.test(t)) return ref - 0.5;
    return i === ref ? ref : WEIGHT.length;
  };
  // The status words. f: factsOf()'s, or the same fields from a status row.
  function words(S, f) {
    const T = S.stageText || {}, PB = S.passedBothText || "Passed both houses";
    const k = f.stage;
    const set = (f.up ? T.prefiled : null) || (k <= 2 ? (f.alive ? T.live : T.final) : f.current ? T.live : T.final) || T.live || {};
    const long = (i) => (set.long || [])[i] || ["In committee", "Awaiting a floor vote", "Passed one house", PB, "", "Became law", "Vetoed"][i];
    // (Floor votes over, the bill still alive: its words, then "· floor votes over", or the profile's own S.floorOverWord.)
    if (f.floorOver && k === 2 && !f.partOf && !f.ended) return `${f.passedIn && !f.differ ? `Passed the ${f.passedIn}` : words(S, { ...f, floorOver: false })} · ${S.floorOverWord || "floor votes over"}`;
    if (f.partOf && k <= 3) return `Passed as part of ${f.partOf}`;
    // (Ended comes before "Prefiled": Virginia's bills continued to the next session and then left in committee there.)
    if (k <= 2 && f.ended) return f.ended;
    if (k === 0 && f.up) return (T.prefiled?.long || [])[0] || "Prefiled";
    if (k === 0) {
      const c = f.comm ? ` in ${commThe(f.comm)}` : "";
      if (!f.alive && f.carried) return `Carried over to ${f.carried}${c}`;
      if (f.held === "rules") return f.alive || f.heldVoted ? "Held in the Rules Committee" : "Held in the Rules Committee; never got a floor vote";
      if (f.held) return f.alive ? long(1) : f.heldVoted ? "Approved by committee; no floor vote since" : "Approved by committee; never got a floor vote";
      if (f.gate) return f.alive ? `Sent back to ${f.comm}` : `Died in ${commThe(f.comm)}`;
      return `${f.alive ? "In" : "Died in"} ${f.comm ? commThe(f.comm) : "committee"}`;
    }
    if (k === 1) return f.floorDown ? "Voted down on the floor" : long(1);
    if (k === 2 && f.engrossed) return f.alive ? S.engrossedBoth.live : S.engrossedBoth.final;
    // Both houses passed it, in different versions (b.differ, 2026-11-29): one has to agree to the other's, or a
    // conference committee writes one both pass.
    // The second house replaced its text (f.rewrite, Congress's "vehicle" bills, 2026-11-29): "Rewritten by the Senate ·
    // House votes next".
    if (k === 2 && f.differ && f.rewrite && (f.alive || f.carried)) {
      const hs = S.houses || {}, other = Object.keys(hs).find((h) => h !== f.differ) || "";
      return `Rewritten by the ${hs[f.rewrite] || f.rewrite} · ${f.conf ? "in conference" : `${hs[other] || "the other house"} votes next`}`;
    }
    if (k === 2 && f.differ) return f.alive || f.carried ? "Passed both houses, in different versions" : "Passed both houses, never in the same version";
    // The second house replaced its text before voting on it (a state's "gut and amend", states/rewrites.py): "Passed the
    // House; rewritten in the Senate".
    if (k === 2 && f.rewrite && f.passedIn && (f.alive || f.carried)) return `Passed the ${f.passedIn}; rewritten in the ${(S.houses || {})[f.rewrite] || f.rewrite}`;
    // ("Passed the Senate", "Passed the Senate only" once its session is over: 2026-12-06, the wording review.)
    if (k === 2) return f.passedIn ? `Passed the ${f.passedIn}${f.alive || f.carried ? "" : " only"}` : long(2);
    if (k === 3) {
      if (f.voted) return f.voted;
      if (f.amend && f.second && S.amendmentDone) return S.amendmentDone;
      // A constitutional amendment that needs two passages, with only the first done (New York: the next Legislature votes
      // again), or the next Legislature let it die (f.lapsed: lapsedOf()'s words).
      if (f.amend && !f.second && f.lapsed) return f.lapsed;
      if (f.amend && !f.second) return "Passed the first of two rounds";
      if (f.amend || f.ballot) return `${PB}; goes to the voters`;
      return PB;
    }
    if (k === 4) return f.current ? `On ${f.exec}'s desk` : `Sent to ${f.exec}`;
    if (k === 5) return f.lawText || "Became law";
    if (k === 6) return "Vetoed";
    return "";
  }
  // What comes next for a bill that passed both houses but isn't the governor's: the voters, or a second passage.
  function nextStep(S, f) {
    // (Arizona's referred laws are marked `ballot` from the start: only one both houses passed goes to the voters.)
    if (f.ballot) return f.stage == null || f.stage >= 3 ? "Goes to the voters" : "";
    if (!f.amend || f.stage !== 3 || f.lapsed) return "";
    return f.second ? S.amendmentDone || "Goes to the voters" : `Must pass again${S.amendmentAgain ? "" : " in the next Legislature"}`;
  }
  // "New since you last looked": an action after the day last seen that isn't paperwork (a new print number, the "sent
  // to the other house" that comes with a pass; the state's own list, S.routine, else New York's).
  const ROUTINE = /^(PRINT NUMBER|INTRODUCED|DELIVERED TO (SENATE|ASSEMBLY)|RETURNED TO (SENATE|ASSEMBLY)|\d+(ST|ND) REPORT CAL|\d+RD READING CAL)/;
  // Changes of sponsors, in the legislature's words or in plain ones (tracker.html's AUTHORSHIP is this): not a step in a
  // bill's progress (realStep()), not news (newsDay(), latestNews(): "New", and the latest action the status rows carry),
  // so never a bill's latest action anywhere (2026-12-06: Congress's HR 1849 of 2025 showed "ASSUMING FIRST SPONSORSHIP -
  // Mr. Murphy asked unanimous consent ..." on Your bills; Illinois's "Sponsor Removed Sen. ...", Michigan's "SENATE
  // CO-SPONSOR(S) NAMED: ..." and "Rep. ... removed as cosponsor", Oklahoma's "Remove Senator ... as principal Senate
  // author and substitute with ...", Tennessee's "Sponsor change.", Vermont's "Request to withdraw as cosponsor" were
  // bills' latest news). The bill withdrawn by its sponsor, a hearing canceled or a bill deferred at the author's request,
  // "Amended by the sponsor" are news and don't match. test/wording_check.js (7b) FAILs on a row or news line that does.
  const AUTHORS = new RegExp([
    "^(?:co-?)?authored by", "^(?:co-?)?sponsored by", "(?:co-?author|co-?sponsor|sponsor)s?\\b.{0,40}\\b(?:added|removed|withdrawn|named)",
    "added as (?:a )?(?:co-?)?(?:author|sponsor)", "^(?:added|removed?) (?:as )?(?:a )?(?:(?:chief|alternate|principal|prime|house|senate) )*(?:co-?)?(?:author|sponsor)",
    "\\bremoved? as (?:a |the )?(?:(?:chief|principal|prime|house|senate) )*(?:co-?)?(?:author|sponsor)",
    "^remove\\b.{0,60}\\bas (?:co-?|principal )?(?:(?:house|senate) )?author", "principal (?:house|senate) author",
    "\\b(?:(?:chief|prime|first) )?(?:co-?)?(?:author|sponsor)(?:s|\\(s\\))? change", "assuming first sponsorship",
    // (Only a line that is the remarks alone: Congress appends "(Sponsor introductory remarks on measure: CR S1234)" to
    // the referral or passage it was made at, a step.)
    "^\\W*\\d*sponsor introductory remarks",
    "\\bwithdrawn? as (?:a )?(?:co-?)?(?:author|sponsor)", "\\bname as co-?sponsor", "^(?:co-?)?(?:author|sponsor) authorized",
  ].join("|"), "i");
  const PAPER = /^(?:amend(?:ed)?\b(?! (?:and )?(?:passed|adopted by|enacted|signed))|amend \(t\)|new version printed|print(?:ed)? number|(?:house|senate|floor|committee)? ?amendments? (?:no\.? ?)?[\w-]*\s*(?:filed|offered|printed|introduced|tabled|withdrawn|placed on|adopted)\b|fiscal (?:note|impact|statement)|sponsor(?:'s)? (?:statement|substitute|memo)\b)/i;
  // A committee hearing that took place, as the record says it (not one scheduled, set, moved or cancelled): a step in the
  // bill's progress, its latest step when nothing came after (realStep()) and a line in History, though most states count
  // it as routine for "New" (2026-12-07: Alaska's SB 124 of 2025, "Heard and held in the Labor and Commerce Committee" on
  // Mar 27, 2026, read "Referred to the Labor and Commerce Committee · Mar 10, 2025" with History "1 step, last Mar 10,
  // 2025"). A state whose hearing lines say something else sets S.heard.
  // Alaska's "Heard and held in the ... Committee", Connecticut's "Public hearing" (dated the hearing's day), Missouri's
  // "Public hearing held by the General Laws Committee", Oregon's "Public Hearing held.", Maryland's "Hearing (Judiciary)"
  // (the converter's line, dated the hearing's day), Rhode Island's "Committee heard", Maine's and Oregon's "Work Session
  // Held" (a committee meeting on the bill), West Virginia's "The Judiciary Committee discussed it" (a markup), Congress's
  // "Committee on Veterans' Affairs. Hearings held.", California's "In committee: Set, first hearing. Referred to
  // Appropriations suspense file." (what the hearing did; not "Hearing canceled").
  const HEARD = /^(?:Heard and held\b|Committee heard\b|Public hearing$|Public hearing held\b|Hearing \([^)]+\)$|Work session held\b|The (?:.+ )?Committee discussed it$|(?:Sub)?committee on [^.]+\. Hearings held\b|In committee: Set, \w+ hearing\. (?!Hearing canceled))/i;
  // (A line that also reports, passes or decides is a step: "Amended, do pass as amended".)
  const paper = (t) => PAPER.test(t || "") && !/\b(?:pass(?:ed)?|do pass|report(?:ed|s)?|recommend(?:ed|s)?|approved|signed|enacted|vetoed)\b/i.test(t);
  // (Nor a change of sponsors, AUTHORS: the day beside a latest-action line is the day of the news it names.)
  // After a veto (2026-12-08, the owner): when lawmakers didn't try to override it, a vetoed bill's latest action is the
  // veto, not the housekeeping that follows (California's AB 1064 of 2025, vetoed Oct 13, 2025, read "Consideration of
  // Governor's veto stricken from file. · Jan 22, 2026"). An override vote that failed stays its latest action, worded
  // "Override failed, 30–40" (overrideWords()); one that carried makes it a law. These lines stay in History.
  // OVERRIDE_FAILED: a vote to override that fell short, in each state's words: Alaska's "The override failed in joint
  // session; the veto stands, 23-37", Idaho's, Kansas's, South Carolina's, Wyoming's and Congress's "The Senate failed to
  // override the veto, 15-20", North Dakota's "The Senate sustained the veto (the override failed, 25-21)", Nebraska's
  // "The motion to override the governor's veto failed", New Hampshire's "VETO SUSTAINED", Oklahoma's "Veto overrride
  // failed: Ayes: 20 Nays: 25", Virginia's "House sustained Governor's veto (23-Y 70-N)" and "Passed in enrolled form
  // rejected", Vermont's "Veto of the Governor sustained on a roll call Yeas = 10, Nays = 20", Montana's poll of the
  // legislators after the session ("The veto stood: the legislators' poll fell short of two-thirds of each house").
  // VETO_AUTO: lines that say the veto stood with no vote: Wisconsin's "Failed to pass notwithstanding the objections of
  // the Governor pursuant to Joint Rule 82" (vetoes not taken up by a deadline), Oregon's "Veto sustained in accordance
  // with Art. V, sec. 15b" (after a motion to table), South Dakota's "Delivered veto sustained to the Secretary of State".
  const OVERRIDE_FAILED = /\bfail(?:ed|s)? to override\b|\boverr+ide(?: vote| motion)? failed\b|\bmotion to override (?:the )?(?:governor'?s |president'?s )?veto failed\b|\bveto (?:was |of the governor )?sustained\b|\bsustain(?:ed|s)? (?:the )?(?:governor'?s? )?veto\b|\bfailed of passage\b.*\bover (?:the )?veto\b|\bpoll fell short\b|^(?:motion to )?pass(?:ed)? in enrolled form rejected\b|^failed to pass notwithstanding\b/i;
  const VETO_AUTO = /pursuant to joint rule|in accordance with art|^delivered veto sustained/i;
  // Any override vote, carried or not (one house's override the other didn't follow leaves the veto standing).
  const OVERRIDE_TRY = /\boverr+(?:id|od)|notwithstanding the objections|veto (?:was |of the governor )?sustained|sustain(?:ed|s)? (?:the )?(?:governor'?s? )?veto/i;
  // Veto paperwork, whatever the bill's stage: California's "Consideration of Governor's veto pending." and "...
  // stricken from file." and "Last day to consider Governor's veto pursuant to Joint Rule 58.5.", Louisiana's "The House
  // received the governor's veto message", Oklahoma's "Veto override message received", North Carolina's "Veto Received
  // from House", Congress's "Veto message received in Senate. Ordered held at the desk." and "Motion to refer the bill and
  // accompanying veto message to the Committee on ...", Mississippi's "The veto was referred to the ... Committee",
  // Kansas's "No override vote in the House: the veto stands", Kentucky's "The veto stands: the bill and the veto message
  // went to the Secretary of State", South Carolina's "The House tabled the veto (no override vote)", Oregon's "Motion to
  // lay bill, together with Governor's message, on the table", Vermont's "Notice Calendar: Governor's Veto" and "Text of
  // Governor's message", Virginia's "Requires 67 affirmative votes to override Governor's veto", Idaho's "The Senate voted on overriding the veto" (the
  // vote's own line names the result), Nevada's "The governor's veto message was read in the Assembly" and the VETO_AUTO
  // lines. (Never on the veto's own day, vetoPaper(): there the veto outranks them, WEIGHT.)
  const VETO_PAPER = new RegExp([
    "veto message was read\\b", "consideration of (?:the )?governor'?s veto (?:pending|stricken)", "last day to consider (?:the )?governor'?s veto",
    "veto(?: override)? messages? (?:received|read|considered|entered|printed|laid)", "received the (?:governor'?s |president'?s )?veto message",
    "^veto received\\b", "governor'?s veto message entered", "veto message (?:was )?(?:referred|sent) to", "sent the veto message to committee",
    "motion to refer the bill and (?:the )?accompanying veto message", "^the veto was referred to", "^no override vote\\b",
    "veto stands: the bill and the veto message", "tabled the veto", "together with (?:the )?governor'?s message, on the table",
    "^(?:notice|action) calendar: governor.s veto", "^text of (?:the )?governor.s (?:veto )?message", "^requires [\\d/]+ (?:affirmative votes|members present)",
    "voted on overriding the veto", "took up the governor'?s veto", "^total veto stands\\b",
    VETO_AUTO.source,
  ].join("|"), "i");
  // Steps after the veto day that are housekeeping on a vetoed bill (the same lines are steps on any other): put on or
  // taken off a calendar or the floor, referred to a committee, passed by for the day, died or left at the desk when the
  // session ended, filed with the Secretary of State, sent between the houses, motions to reconsider (North Carolina's,
  // Virginia's, Nevada's "No further action taken", Arkansas's, North Dakota's, Vermont's, New Hampshire's, Oklahoma's
  // "Measure sent to House", New York's "TABLED" (the veto message), Oregon's "Motion to table carried." and "Governor's
  // message read in the House.", Wisconsin's "Messaged", Arkansas's "Returned to House from Governor Having Been Vetoed"
  // (on the veto's day it is the veto), Kentucky's "Received in the House for a vote on the governor's veto", Maryland's
  // "Motion Special Order vote on veto until next session (Delegate Moon) Adopted", a delay, and "Motion to Postpone
  // Indefinitely (Senator King) Adopted", the veto left to stand without a vote). Not the governor's changes (New
  // Jersey's conditional vetoes) or a motion to override.
  const AFTER_VETO = /^(?:stricken from file|tabled\.?$|motion to table carried|governor'?s (?:veto )?message read\b|messaged$|returned to (?:the )?(?:house|senate|assembly) from (?:the )?governor having been vetoed|received in the (?:house|senate|assembly) for a vote on the governor'?s veto|placed on (?:the )?(?:floor|calendar|desk)|withdrawn from cal|(?:re-?)?referred to|sent back to|passed by (?:for the day|temporarily)|debate adjourned|at desk upon adjournment|no further action|(?:filed|delivered) (?:with|in the office of|to) (?:the )?secretary of|died\b|to (?:senate|house|assembly)$|measure sent to|received from|delivered to (?:senate|assembly|house)$|action calendar|unfinished business|rules suspended|without objection\b|exempted from the deadlines|(?:a )?motion to reconsider\b|reconsider\b|\w+ roll call: reconsider|the veto stands\b|motion (?:to )?(?:postpone indefinitely|special order)\b)/i;
  // A motion to override and its tabling (overrideStopped(): New Jersey's "MOTION: TO OVERRIDE VETO (KANITRA)" and
  // "MOTION: TO TABLE (GREENWALD) (44-21-1)"); one house's override that carried: Mississippi's "The House overrode the
  // veto", Colorado's "OVERRIDDEN" (the Senate's; SB 86 of 2025), Kansas's and New Mexico's "The Senate voted to override
  // the veto", North Carolina's "Veto Overridden", Oklahoma's "Veto overridden: Ayes: 45 Nays: 0".
  const OVERRIDE_MOTION = /^motion:? to override\b/i;
  const OVERRIDE_TABLED = /^motion:? to (?:lay on the )?table\b|^(?:motion to override )?tabled\b|\bmotion to table carried\b/i;
  const OVERRIDE_CARRIED = /\boverr?ode\b|^(?:veto )?overridden\b|\bveto (?:was )?overridden\b|\bpassed,? notwithstanding the objections\b|\boverride (?:passed|adopted|carried|successful)\b|\bvoted to override\b/i;
  // An override vote that fell short (not a line saying the veto stood without one).
  const overrideFailed = (t) => OVERRIDE_FAILED.test(t || "") && !VETO_AUTO.test(t || "");
  // A line after a bill's veto that isn't news: veto paperwork anywhere; on a vetoed bill, AFTER_VETO's steps after the
  // veto day, and California's "Veto sustained." beside "Stricken from file." (entered without a vote when the
  // Legislature lets a veto go: SB 50 of 2021). all: the bill's actions. b may be missing (then only the paperwork).
  function vetoPaper(t, d, b, all) {
    if (!t) return false;
    // (On the veto's own day, nothing: a state whose only veto line is paperwork's wording keeps it, Arkansas's.)
    if (b && b.dates && b.dates.vetoed && d === b.dates.vetoed) return false;
    if (VETO_PAPER.test(t)) return true;
    const v = b && b.stage === 6 && b.dates && b.dates.vetoed;
    if (!v || !d || d <= v) return false;
    if (/^stricken from file\b/i.test(t) || AFTER_VETO.test(t) && !/overrid|governor'?s (?:changes|recommendation)/i.test(t)) return true;
    return /^veto sustained\.?$/i.test(t) && (all || []).some(([x, u]) => x === d && /stricken from file/i.test(u || ""));
  }
  // "Override failed, 30–40": the vote from the line ("23-37", "Ayes: 20 Nays: 25", "(23-Y 70-N)", "Yeas = 10, Nays =
  // 20"), else from the bill's floor votes that day (b.votes: {kind, date, yes, no}); house: the one the line names, for
  // History ("Override failed in the Senate, 15–20"); need: what it needed, where the line says.
  function overrideWords(t, d, b, long) {
    // (Both houses' totals, Montana's mail poll: "Override failed: House 44–44, Senate 16–23".)
    // (Montana's line-item veto, one poll an item: "Override failed on all 11 line-item vetoes", HB 5 of 2023.)
    const items = /override any of the (\d+) line-item vetoes/i.exec(t || "");
    if (items) return `Override failed on all ${items[1]} line-item vetoes`;
    const both = [...(t || "").matchAll(/\b(House|Senate|Assembly) (\d+)-(\d+)\b/g)];
    if (both.length > 1) return `Override failed: ${both.map(([, h, y, n]) => `${h} ${y}–${n}`).join(", ")}`;
    const m = /(\d+)-Y\s+(\d+)-N/.exec(t) || /\bAyes:?\s*(\d+),?\s*Nays:?\s*(\d+)/i.exec(t) || /\bYeas\s*=\s*(\d+),\s*Nays\s*=\s*(\d+)/i.exec(t)
      || /\b(\d+)\s*-\s*(\d+)\b/.exec(t);
    let n = m ? [+m[1], +m[2]] : null;
    if (!n && b && d) {
      const v = (b.votes || []).filter((x) => x && x.kind === "F" && x.date === d && typeof x.yes === "number").pop();
      if (v) n = [v.yes, v.no];
    }
    const hs = long ? [...new Set((t.match(/\b(?:Senate|House|Assembly|SENATE|HOUSE|ASSEMBLY)\b/g) || []).map((h) => h[0].toUpperCase() + h.slice(1).toLowerCase()))] : [];
    const need = long ? /\((?:it )?needed [^)]+\)|\(\d+ votes needed\)/i.exec(t) : null;
    return `Override failed${hs.length === 1 ? ` in the ${hs[0]}` : ""}${n ? `, ${n[0]}–${n[1]}` : ""}${need ? ` ${need[0]}` : ""}`;
  }
  // (b: the bill, for the steps after a veto that aren't news, vetoPaper().)
  const newsDay = (actions, routine = ROUTINE, b) => (actions || []).reduce((m, [d, t]) => (d > m && !routine.test(t) && !AUTHORS.test(t) && !vetoPaper(t, d, b, actions) ? d : m), "");
  const isNew = (seen, day) => !!day && day > (seen || "");
  // A state's profile run in its own scope, with the page helpers it uses (its STATE reads DATA.session for the session).
  // F: the session's facts ({c: current, u: upcoming}).
  function runProfile(src, session, F) {
    let S = null;
    const iso = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
    const DATA = { session, current: !!F.c, upcoming: !!F.u };
    const fmtDate = (d) => (d ? new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "");
    const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    const lastYear = (s) => (S && S.lastYear ? S.lastYear(s) : s + ((S && S.years) || 2) - 1);  // (New York City's own lengths)
    const span = (s) => (S && S.sessionLabel ? S.sessionLabel(s) : String(s));
    const monthDay = (d) => new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString("en-US", { month: "long", day: "numeric" });
    try {
      S = new Function("fmtDate", "esc", "isoToday", "lastYear", "span", "monthDay", "DATA", "BILLS", `${src}\n;return STATE;`)(
        fmtDate, esc, iso, lastYear, span, monthDay, DATA, []);
    } catch (e) { return null; }
    return S;
  }
  // A bill's progress as the five blocks every bill row shows (four in a one-house legislature: no "passed one house"),
  // filled up to its stage, in the colors of its status label (lists_pages/rows.css's .pips). Nebraska is the one
  // legislature with one house (oneHouse(), for the pages that show several states; a state's page reads its profile).
  // (And the city councils: Seattle's, Chicago's, New York City's and Milwaukee's rows on a watchlist drew five steps
  // where their own pages draw four; 2026-12-25.)
  const oneHouse = (st) => ["ne", "dc", "sea", "chi", "nyc", "mke"].includes(st);
  // (more: other classes, "mini" for the compact rows, "over" for a bill out of time. now: the row's status label, and
  // st the state's code, for the hover tip naming the steps: "In committee → ... → Law; now: Passed Senate". The pips
  // stay aria-hidden: the label beside them says the same to a screen reader.)
  // (noGov: Mississippi's resolutions redrawing a house's districts, done once both houses adopt them: four blocks, no
  // governor; 2026-12-10, the owner.)
  const noGov = (st, num) => st === "ms" && /^[HS]JR/.test(String(num || ""));
  const steps = (uni, st, ng) => ng ? ["In committee", "On the floor", "Adopted by one house", "Adopted by both houses"] : [...(uni ? ["In committee", "On the floor", "Passed"] : ["In committee", "On the floor", "Passed one house", "Passed both houses"]),
    st === "us" ? "President" : st === "dc" ? "Mayor" : "Governor", "Law"];
  const pipTip = (uni, st, now, ng) => `${steps(uni, st, ng).join(" → ")}${now ? `; now: ${now}` : ""}`;
  // The stage a bill's colors show: an amendment or measure that went to the voters stops at stage 3 (passed both
  // houses), but its colors show the voters' result, approved as a law's, rejected as a veto's (2026-12-15, the owner: an
  // approved amendment was still amber). now: its status words.
  function shade(stage, now) {
    const k = +stage || 0;
    return k === 3 && /^Approved by (?:the )?voters/.test(now || "") ? 5 : k === 3 && /^Rejected by (?:the )?voters/.test(now || "") ? 6 : k;
  }
  function pips(stage, uni, more, now, st, num) {
    stage = shade(stage, now);
    // Five steps, four in a one-house legislature (2026-12-02, the owner: "two grey blocks" after passing both houses read
    // as two steps left while the bill's picture shows one, the governor): the governor and the law are the last block,
    // outlined while the bill is on the governor's desk (stage 4).
    const ng = noGov(st, num), n = uni || ng ? 4 : 5, k = +stage || 0, desk = k === 4, filled = k >= 5 ? n : desk ? n - 1 : uni && k >= 3 ? k : k + 1;
    let out = "";
    for (let i = 0; i < n; i++) out += i < filled ? '<i class="on"></i>' : desk && i === filled ? '<i class="desk"></i>' : "<i></i>";
    const tip = String(pipTip(uni, st, now, ng)).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    return `<span class="pips s${k}${uni || ng ? " uni" : ""}${more ? ` ${more}` : ""}" aria-hidden="true" title="${tip}">${out}</span>`;
  }
  // A bill number as people write it: "HB1005" -> "HB 1005". Maine's records are "HLD307"/"SLD307" (the house that has
  // the paper, then its LD number), shown "LD 307". (The one copy in the pages; issues_site.py's shown() writes the same
  // in Python, and test/ports_check.js checks the two agree.) Vermont's Proposals are "SPR3" (the Senate, where they
  // start), shown "PR 3".
  // A special session's bill shown with its year's (2026-12-10, the owner): "HBXC1" is the third special session's HB 1.
  // {n: "HB 1", k: 3, w: "3rd special"}, or null.
  const specialOf = (st, n) => {
    const m = /^([A-Z]{2,})X([A-I])(\d+)$/.exec(String(n || ""));
    if (!m) return null;
    const k = m[2].charCodeAt(0) - 64, kind = st === "ms" ? m[1].replace(/^[HS](?=JR$)/, "") : m[1].replace(/^([HS])\1$/, "$1");  // ("HHXA2": North Carolina's H 2)
    return { n: `${kind} ${m[3]}`, k, w: `${k}${{ 1: "st", 2: "nd", 3: "rd" }[k] || "th"} special` };
  };
  const numText = (st, n) => {
    const sp = specialOf(st, n);
    if (sp) return `${sp.n} (${sp.w})`;
    const s = String(n || "").replace(/^([A-Z]+)(\d)/, "$1 $2");
    return st === "me" ? s.replace(/^[HS]LD /, "LD ") : st === "vt" ? s.replace(/^SPR /, "PR ") : st === "nyc" ? s.replace(/^INT /, "Int ") : st === "mke" ? s.replace(/^F /, "File ") : st === "chi" ? String(n || "").replace(/^O(\d{4})(\d+)$/, "O$1-$2") : s;
  };
  // ---- The step's odds as a sentence, in one copy (2026-12-08, the owner: the open bill's "Next:" block and the closed
  // rows of /list/ and Your bills say the same). From the session's statistics (build_data.py's insights(): I = {steps,
  // odds, waiting}) and where the bill is now (now: {step: "comm" | "floor" | "gov", h, v}: tracker.html's roadOf();
  // the build's plain stand-in, stepNow()). o: {narrow (about one place, person or group), amend (an amendment that
  // doesn't go to the governor), voters (sent to the voters), om (the committee's omnibus line, tracker.html's
  // omniComm()), st (omniStuck()'s)}. "" when too few bills went through the step to say. ----
  const pct = (n, d) => (d ? Math.round((n / d) * 100) : 0);
  function oddsLine(S, I, b, now, o = {}) {
    if (!now || now.step === "agree" || !I) return "";
    const HOUSE = S.houses || {}, UNI = Object.keys(HOUSE).length === 1, LOW = Object.keys(HOUSE).find((h) => h !== "S");
    if (now.step === "gov") {
      // A bill about one place, person or group is compared with its own kind ("all|n"), others with "all|g".
      if (o.amend || o.voters) return "";
      const kind = o.narrow ? "n" : "g", like = kind === "n" ? "bills about one place, person or group" : "bills";
      // New York's governor calls bills in through December: compared with past bills still waiting on this date.
      const w = I.waiting, x = S.requestsBills && b.stage === 3 && w?.date && w.kinds?.[kind];
      if (x && x[0] >= 30) {
        const [mm, dd] = w.date.split("-").map(Number);
        const day = new Date(2000, mm - 1, dd).toLocaleDateString("en-US", { month: "long", day: "numeric" });
        return `In past years, ${pct(x[1], x[0])}% of ${like} still waiting for ${S.executive?.the || "the governor"} on ${day} became law.`;
      }
      const both = I.odds?.[`all|${kind}`]?.both;
      if (!both || both[0] < 40) return "";
      if (kind === "n" && both[1] / both[0] >= 0.95) return `Nearly every bill like this one (about one place, person or group) becomes law once ${UNI ? `the ${HOUSE[LOW]} passes` : "both houses pass"} it.`;
      // (A share that rounds to 100 but isn't all of them, New York City's 2026-12-21: "100%" though the Mayor vetoed some.)
      if (both[1] < both[0] && pct(both[1], both[0]) === 100) return `Nearly every ${like === "bills" ? "bill" : "bill like this one"} that ${UNI ? `the ${HOUSE[LOW]} passes` : "both houses pass"} becomes law.`;
      return `${pct(both[1], both[0])}% of ${like} that pass ${UNI ? `the ${HOUSE[LOW]}` : "both houses"} become law.`;
    }
    const St = I.steps;
    if (!St) return "";
    const h = now.h, other = UNI ? "" : h === "S" ? LOW : "S";
    if (now.step === "floor") {
      const f = St.floor?.[h];
      return f && f[0] >= 40 ? `${pct(f[1], f[0])}% of bills that reach the ${UNI ? "floor" : `${HOUSE[h]} floor`} pass it.` : "";
    }
    const { om, st } = o;
    if (om?.line && !st) return om.line;
    const after = !!other && !!(other === "S" ? b.dates?.passS : b.dates?.passA);
    const c = St.comm?.[`${h} · ${now.v?.committee || ""}`], all = St.house?.[h];
    const pick = (x, min) => (x && x[after ? 2 : 0] >= min ? [x[after ? 3 : 1], x[after ? 2 : 0]] : null);
    const passedOther = after ? ` that passed the ${HOUSE[other]}` : "";
    const one = pick(c, 20);
    // (Two groups, Chicago's: the bill's own group and kind, the Mayor's or Alderpersons', general or about one place, over
    // every committee: build_data.py's steps.group, 2026-12-22, the owner.)
    const G = St.group, sp = I.oddsSplit;
    if (G && sp && !after) {
      const x = G[`${b.program ? "top" : "rest"}|${o.narrow ? "n" : "g"}`];
      if (x) {
        const whose = `${sp.key[b.program ? 0 : 1].replace(/^The/, "the")}${o.narrow ? " about one place, person or group" : " like this one"}`;
        const line = `${pct(x[1], x[0])}% of ${whose} get out of committee.`;
        const fl_ = I.odds?.["all|g"]?.floor || I.odds?.all?.floor;
        return line + (UNI && fl_ && fl_[0] >= 100 && fl_[1] / fl_[0] >= 0.95 ? " Nearly every bill a committee approves becomes law, so the committee is where it’s decided." : "");
      }
    }
    if (!one && om?.line) return om.line;
    // Where nearly every bill a committee approves becomes law (95% or more of at least 100: Chicago's and New York City's
    // Councils, no state above 87%; 2026-12-22, the owner: "comments really need to come while the bill is in committee"),
    // the line says so.
    const fl = I.odds?.["all|g"]?.floor || I.odds?.all?.floor;
    const decided = UNI && fl && fl[0] >= 100 && fl[1] / fl[0] >= 0.95 ? " Nearly every bill a committee approves becomes law, so the committee is where it’s decided." : "";
    if (one) return `${pct(one[0], one[1])}% of bills${passedOther} get out of this committee.${st ? ` ${st.rest}${om?.when ? ` ${om.when}` : ""}` : ""}${decided}`;
    const house = pick(all, 40);
    return house ? `${pct(house[0], house[1])}% of bills${passedOther} get out of ${UNI ? "" : `${HOUSE[h]} `}committees.${decided}` : "";
  }
  // Where a bill is now, for the closed rows' odds (the build, lists_pages/billlabels.js): tracker.html's roadOf() in its
  // plain cases only, null where the page's road takes more than the row knows (a bill in committee in both houses, a
  // stalled pair, passed in different versions, reported out of the other house's committee or held at its desk: the
  // row then says nothing, and the opened bill says it). test/row_odds.js compares the two on the built pages. BF: make()'s.
  function stepNow(S, BF, b, upcoming) {
    const HOUSE = S.houses || {}, UNI = Object.keys(HOUSE).length === 1, LOW = Object.keys(HOUSE).find((h) => h !== "S");
    const houses = UNI ? [LOW] : [LOW, "S"], origin = b.vers?.[0]?.p?.[0];
    if (!origin || b.stalledPair) return null;
    const vIn = (h) => (S.oneNumber ? b.vers[0] : b.vers.find((v) => v.p[0] === h));
    const inComm = (v) => !!(v && v.committee && /committee/i.test(v.statusDesc || ""));
    const D = b.dates || {};
    const passed = (h) => { const ds = ((h === "S" && !UNI ? D.passSAll : D.passAAll) || []).filter((d) => !D.died || d > D.died); return ds[ds.length - 1] || ""; };
    if (b.stage === 0) {
      if (new Set(b.vers.filter(inComm).map((v) => v.p[0])).size > 1) return null;
      let held = null;
      try { held = BF.heldOf(b); } catch (e) { return null; }
      if (held) return null;
      const l = houses.find((h) => !passed(h) && inComm(S.oneNumber ? (h === origin ? vIn(h) : null) : vIn(h)));
      if (l) return BF.heldVer(vIn(l)) ? null : { h: l, step: "comm", v: vIn(l) };
      if (upcoming) return null;
      const h = houses.includes(origin) ? origin : houses[0];
      return { h, step: "comm", v: vIn(h) };
    }
    if (b.stage === 1) {
      let hs = b.vers.filter((v) => /floor/i.test(v.statusDesc || "")).map((v) => v.p[0]);
      if (!hs.length) hs = b.vers.filter((v) => !inComm(v)).map((v) => v.p[0]).slice(0, 1);
      if (!hs.length) hs = [origin];
      return houses.includes(hs[0]) ? { h: hs[0], step: "floor" } : null;
    }
    if (b.stage === 2) {
      if (b.differ || houses.length < 2 || (S.engrossedBoth && houses.every(passed))) return null;
      const l = houses.find((h) => !passed(h)) || houses[1], v = S.oneNumber ? b.vers[0] : vIn(l);
      // (In the page's order: reported out of that house's committee ("" or "d") or put on its calendar ("c"): the floor;
      // reported against it ("x"): that committee; in a committee there; only referred ("r"); held at the desk ("n").)
      const kind = Array.isArray(b.secondReport) ? b.secondReport[2] || "" : null, away = l !== origin;
      const floorish = /floor|calendar|third reading/i.test(v?.statusDesc || "");
      // (That house's own version approved and held in Rules: the page puts it on the floor, its twins' rule; the row
      // leaves it to the page.)
      const ov = S.oneNumber ? b.vers.find((x, i) => i > 0 && x.p[0] === l) : vIn(l);
      try { if (ov && BF.heldVer(ov)) return null; } catch (e) { return null; }
      if (away && (kind === "" || kind === "d" || kind === "c")) return { h: l, step: "floor" };
      if (away && kind === "x") return { h: l, step: "comm", v };
      if (v && (inComm(v) || (v.committee && !floorish))) return { h: l, step: "comm", v };
      if (away && kind === "r" && !floorish) return { h: l, step: "comm", v };
      if (away && kind === "n") return null;
      return { h: l, step: "floor" };
    }
    return b.stage === 3 || b.stage === 4 ? { step: "gov" } : null;
  }
  // Whether a row's latest action only says again what its status label says (2026-12-09, the owner: "Sent to the Energy
  // and Commerce Committee (and others)" under "In the Energy and Commerce Committee"; "Passed the Senate" under "Passed
  // the Senate"; "Sent to the governor" under "On the governor's desk"): the row then gives a short verb and the day,
  // "Sent there Mar 20, 2026" (restateVerb(); watchrows.js, tracker.html's statusParts()).
  function restates(action, label) {
    const p = (s) => String(s || "").toLowerCase().replace(/\(and others\)/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    const a = p(action), l = p(label);
    if (!a || !l) return false;
    if (l.includes(a)) return true;
    const m = /^(?:sent|referred|re referred|rereferred|committed|recommitted) to (?:the )?(.+?)(?: committee| committees)?$/.exec(a);
    if (m && /committee/.test(l) && l.includes(m[1])) return true;
    // ("Referred to the Committee on Science, Space, and Technology, and in…" under "In the Science, Space, and Technology
    // Committee": Congress's words, the row's action cut short.)
    const lc = /^in the (.+?) committee$/.exec(l), ac = m ? m[1].replace(/^(?:house|senate|assembly) /, "").replace(/^committee on (?:the )?/, "") : "";
    if (lc && ac && (ac === lc[1] || ac.startsWith(`${lc[1]} `))) return true;
    return /^(?:sent|delivered|presented) to (?:the )?(?:governor|president|mayor)\b/.test(a) && /\b(?:desk|governor|president|mayor)\b/.test(l);
  }
  // The short verb a row puts before the day in place of an action that restates its label (2026-12-09, the owner: "Since
  // Mar 20, 2026" was unclear): a referral "Sent there", a house's vote "Passed", a committee's report "Approved", sent to
  // the governor "Sent". "" otherwise: the row keeps the action's own words. None under a finished status (a law, a veto,
  // a measure the voters decided, a bill that failed or died): label, the row's status words.
  function restateVerb(action, label) {
    if (/\b(?:law|vetoed|veto|voters|failed|died|dead|defeated|withdrawn|rejected)\b/i.test(String(label || ""))) return "";
    const a = String(action || "").toLowerCase().replace(/\(and others\)/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    if (/^(?:sent|delivered|presented) to (?:the )?(?:governor|president|mayor)\b/.test(a)) return "Sent";
    if (/^(?:sent|referred|re referred|rereferred|committed|recommitted) to\b/.test(a)) return "Sent there";
    if (/^passed\b/.test(a)) return "Passed";
    if (/^(?:reported|approved|favorabl)/.test(a)) return "Approved";
    return "";
  }
  return { make, words, nextStep, newsDay, isNew, ROUTINE, AUTHORS, WEIGHT, weightOf, vetoPaper, overrideFailed, overrideWords, hash, runProfile, commPlain, commThe, pips, shade, pipTip, oneHouse, numText, specialOf, oddsLine, stepNow, restates, restateVerb };
})();
if (typeof module !== "undefined") module.exports = BillFacts;
