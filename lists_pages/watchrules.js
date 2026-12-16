// The watchlist's deadline rules, in one copy: each state's page (build_data.py puts this file in it, just before the
// state's profile) and /your-bills/ (build_site.sh puts it inside the page) group starred bills with them.
// WatchRules.make(S, facts, hooks) answers the rules for one session of one state:
//   S: the state's profile (its STATE object: govDeadline, passedBothBy, sessionEnds, originDeadline, floorVotesEnd,
//     passedBothGroup, originWord, years).
//   facts(): the session's facts, read each time a rule runs: {session, current, upcoming, lastVote (the last floor vote's
//     day), lastComm (the last or next committee vote or scheduled meeting's day), sessionEnd ({year: the scheduled last session day}), timing (past sessions' [{lastVote}])}.
//   hooks: {today() (ISO date), nextMeeting(b) (the next committee meeting with the bill on its agenda, {when, committee},
//     or null), isAmendment(b), toVoters(b), passedBothLc ("passed both houses")}.
// A bill (b) here needs stage and due (the governor's deadline, stage 4), plus whatever the state's originDeadline() reads
// (topics, vers, budget: the page's own bill, or /your-bills/'s stand-in for one).
const WatchRules = (() => {
  const SOON_DAYS = 14;
  const localToday = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  const monthDay = (d) => new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString("en-US", { month: "long", day: "numeric" });
  const shortDay = (d) => new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
  // The groups, in order; the "year" group's name and note are the state's (S.passedBothGroup).
  const ORDER = ["soon", "session", "year", "later"];
  function make(S, facts, hooks = {}) {
    const today = hooks.today || localToday;
    const YEARS = S.years || 2;
    const lastYear = (s) => s + YEARS - 1;
    const daysUntil = (d) => (new Date(d.slice(0, 10)) - new Date(today())) / 864e5;
    // This year's scheduled last session day (data/session_calendar.json), or when past sessions ended.
    function sessionEnd() {
      const F = facts();
      // States whose Legislature meets until the session's last day: bills die only then.
      if (S.floorVotesEnd === false) return { date: S.sessionEnds(F.session), last: true };
      const y = today().slice(0, 4), date = F.sessionEnd?.[y];
      if (date) return { date };
      const past = (F.timing || []).map((t) => t.lastVote.slice(5)).sort();
      return past.length ? { from: `${y}-${past[0]}`, to: `${y}-${past[past.length - 1]}` } : {};
    }
    // True once the current session's second year has had no floor votes for three weeks.
    function floorVotesOver() {
      // States whose Legislature meets until the session's last day: over once that day has passed (Texas, Montana,
      // Nevada and North Dakota between their odd-year sessions; California after August 31 of its second year).
      const F = facts();
      if (!F.current) return false;
      if (S.floorVotesEnd === false) return !F.upcoming && today() > S.sessionEnds(F.session);
      const lv = F.lastVote || "", t = today();
      return lv.startsWith(String(lastYear(F.session))) && (new Date(t) - new Date(lv)) / 864e5 > 21;
    }
    // A special session's bill ("HBXC1": billfacts.js's specialOf()): "live" while it has moved in the last three weeks
    // (a special session lasts days), then "over"; "" for any other bill.
    const SPECIAL = /^[A-Z]{2,}X[A-I]\d+$/;
    function special(b) {
      const n = b && (b.vers?.[0]?.p || b.nums?.[0] || b.num);
      if (!SPECIAL.test(n || "")) return "";
      const last = b.last || (b.vers?.[0]?.actions || []).map(([d]) => d).sort().pop() || "";
      return last && (new Date(today()) - new Date(last)) / 864e5 <= 21 ? "live" : "over";
    }
    // Where the session stands for a bill: {today, y2 (the session's last year), lv (the last floor vote), quiet (no floor
    // votes for three weeks), adjourned (the session is over), recess (between a two-year session's years), missed (the
    // day of the deadline to pass its own house it missed)}.
    // (Quiet only when committees haven't met for three weeks either, and none is scheduled to: New Jersey's committees
    // meet in November and December with no floor votes.)
    function standing(b) {
      const F = facts(), t = today(), y2 = lastYear(F.session), sp = special(b);
      if (sp) return { today: t, y2, lv: b.last || "", quiet: sp !== "live", adjourned: sp !== "live", recess: false, missed: null };
      const lv = F.lastVote || "", lc = F.lastComm || "";
      const quiet = !!lv && (new Date(t) - new Date(lv)) / 864e5 > 21 && !(lc && (new Date(t) - new Date(lc.slice(0, 10))) / 864e5 <= 21);
      const adjourned = S.floorVotesEnd === false ? t > S.sessionEnds(F.session)
        : t > `${y2}-12-31` || (quiet && lv.startsWith(String(y2)));
      const recess = !adjourned && quiet && t.startsWith(String(F.session));
      // A state's deadline for passing a bill's own house (Virginia's crossover), once it has gone by.
      const origin = !adjourned && b.stage <= 1 && F.current && S.originDeadline?.(b);
      const missed = origin && t > origin ? origin : null;
      return { today: t, y2, lv, quiet, adjourned, recess, missed };
    }
    // Whether anything can move on the bill before the session ends (s: standing(b); ended: the bill ended before the
    // session did, a floor defeat or a withdrawal, as the state's page reads its history).
    const live = (s, ended) => !!(s.recess || (!(ended && !s.adjourned) && !s.missed && !s.adjourned));
    // Whether there's something to ask for on it now (the watchlist's "Needs action"; else "Can't move right now" or
    // "Decided"). vetoLive: a veto the Legislature can still override (Nevada's); votersDone: the voters have decided it.
    const canAct = (b, isLive, vetoLive, votersDone) => (b.stage <= 4 || !!vetoLive) && (isLive || b.stage >= 3) && !votersDone;
    // The deadline a bill faces: {g: its group, d: the day, origin: the deadline to pass its own house}.
    function deadlineOf(b) {
      const F = facts();
      const soon = (d) => daysUntil(d) <= SOON_DAYS;
      if (b.stage === 4 && b.due) return { g: "soon", d: b.due };
      const meet = hooks.nextMeeting?.(b);
      if (meet && soon(meet.when)) return { g: "soon", d: meet.when.slice(0, 10) };
      if (b.stage === 3 && (hooks.isAmendment?.(b) || hooks.toVoters?.(b))) return { g: "later" };
      if (b.stage === 3) {
        const end = S.passedBothBy(F.session);
        return { g: soon(end) ? "soon" : "year", d: end };  // (in a two-year session's first year too: the date is real)
      }
      // A state's deadline for passing a bill's own house (Virginia's crossover).
      const origin = b.stage <= 1 && S.originDeadline?.(b);
      if (origin && daysUntil(origin) >= 0) return { g: soon(origin) ? "soon" : "session", d: origin, origin: true };
      if (b.stage <= 2 && !floorVotesOver()) {
        const e = sessionEnd();
        return { g: e.date && daysUntil(e.date) >= 0 && soon(e.date) ? "soon" : "session", d: e.date };
      }
      return { g: "later" };
    }
    // What a watchlist card adds after the bill's status: " · due Dec 1, 2026", " · session ends Jun 4, 2026".
    // (fmt: the page's way of writing a day.)
    function dueText(b, dl, fmt = shortDay) {
      if (!facts().current || !dl.d) return "";
      if (b.stage === 4) return ` · Deadline: about ${fmt(dl.d).replace(`, ${today().slice(0, 4)}`, "").replace(/ /g, "\u00a0")}`;
      const fl = dl.g === "soon" && hooks.nextMeeting?.(b);
      if (dl.g === "soon" && b.stage < 3) return ` · ${dl.origin ? S.originWord || "deadline to pass its house" : dl.d === sessionEnd().date ? "session ends"
        : fl?.kind === "floor" && fl.when.slice(0, 10) === dl.d ? (fl.note === "listed" ? "on the calendar" : fl.note === "likely" ? "likely floor vote" : "floor vote") : "meets"} ${fmt(dl.d)}`;
      return "";
    }
    // Each group's name and its note.
    const groups = {
      soon: ["Coming up", () => "A vote, hearing or deadline is coming up."],
      session: ["By the end of the session", () => {
        const e = sessionEnd(), then = e.last || today().startsWith(String(lastYear(facts().session)))
          ? `Bills that haven't ${hooks.passedBothLc || "passed both houses"} by then die.` : "After that, nothing moves until January.";
        if (e.last) return `The session ends ${monthDay(e.date)}, ${e.date.slice(0, 4)}. ${then}`;
        if (e.date && daysUntil(e.date) >= 0) return `The session is scheduled to end ${monthDay(e.date)}. ${then}`;
        if (e.date) return `The session was scheduled to end ${monthDay(e.date)}; it could end any day. ${then}`;
        return e.from ? `The session usually ends between ${monthDay(e.from)} and ${monthDay(e.to)}. ${then}` : then;
      }],
      year: S.passedBothGroup,
      later: ["No deadline yet", () => "Nothing is due soon on these."],
    };
    return { daysUntil, sessionEnd, floorVotesOver, special, standing, live, canAct, deadlineOf, dueText, groups, lastYear };
  }
  // The next committee meeting with the bill on its agenda ([{when, committee, kind, note}]), in the current session (or
  // floor day: kind "floor", the house as committee, "Senate floor").
  // (stage: the bill's; a floor day counts only while it still needs a floor vote, stage 2 or less.)
  function nextMeeting(agenda, current, stage) {
    if (!current || !agenda || !agenda.length) return null;
    // A meeting with a time counts until 6 hours after it starts; a day with no time (California's and New York's
    // calendars, "T00:00:00") counts all that day (it vanished from the morning of the vote).
    const now = new Date(Date.now() - 6 * 36e5).toISOString().slice(0, 16), day = localToday();
    const ahead = (w) => (w.slice(11, 16) === "00:00" ? w.slice(0, 10) >= day : w >= now);
    return agenda.filter((a) => ahead(a.when) && !(a.kind === "floor" && stage > 2)).sort((x, y) => (x.when < y.when ? -1 : 1))[0] || null;
  }
  return { make, nextMeeting, SOON_DAYS, monthDay, shortDay, ORDER, localToday };
})();

// Calendar files (2026-12-03): a watchlist's meetings as a .ics file made in the browser, nothing sent or stored. The same
// on a state's page (tracker.html's calClick()) and on /your-bills/. A meeting is {when: the state's local time,
// "2027-02-03T10:00:00" ("T00:00:00": no time, an all-day event), committee, kind ("floor", "meets", "markup", "hearing" or
// ""), note ("listed", "likely" for a floor day), room, live}; times are written in UTC from the state's zone (its profile's
// TIMEZONE). The same meeting keeps the same UID, so adding a newer file updates the event.
const CalFile = (() => {
  const text = (t) => String(t).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
  const stamp = (t) => new Date(t).toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
  // A line folded at 75 bytes (RFC 5545): the rest on lines that start with a space.
  function fold(line) {
    const out = [];
    let cur = "", n = 0;
    for (const ch of line) {
      const c = ch.codePointAt(0), k = c < 128 ? 1 : c < 2048 ? 2 : c < 65536 ? 3 : 4;
      if (n + k > 75) { out.push(cur); cur = " "; n = 1; }
      cur += ch; n += k;
    }
    return out.concat(cur).join("\r\n");
  }
  // A time in the state's zone in UTC: "20270203T160000Z". (No zone known: the time as it stands, the viewer's own.)
  function utc(when, tz) {
    const [y, mo, d, h, mi] = when.match(/\d+/g).map(Number), wall = Date.UTC(y, mo - 1, d, h, mi);
    const plain = `${when.slice(0, 10).replace(/-/g, "")}T${String(h).padStart(2, "0")}${String(mi).padStart(2, "0")}00`;
    if (!tz) return plain;
    try {
      const f = new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric" });
      const ahead = (t) => { const p = Object.fromEntries(f.formatToParts(new Date(t)).map((x) => [x.type, +x.value])); return Date.UTC(p.year, p.month - 1, p.day, p.hour % 24, p.minute) - t; };
      let t = wall - ahead(wall);
      t = wall - ahead(t);
      return stamp(t);
    } catch (e) { return plain; }
  }
  const sure = (m) => m.note !== "listed" && m.note !== "likely";
  const comm = (c) => (/committee\b/i.test(c) ? c : `${c} Committee`);
  // What a meeting is: "Senate Judiciary Committee", "Hearing: House Judiciary Committee", "Senate floor vote", "On the
  // Senate calendar", "Senate Judiciary Committee meets" (a meeting that names no bills).
  const what = (m) => (m.kind === "floor" ? (sure(m) ? `${m.committee} vote` : `On the ${m.committee.replace(/ floor$/i, "")} calendar`)
    : m.kind === "meets" ? `${comm(m.committee)} meets` : m.kind === "markup" ? `Markup: ${comm(m.committee)}` : m.kind === "hearing" ? `Hearing: ${comm(m.committee)}` : comm(m.committee));
  // One event: the meeting, its bills [{num, title, url}], and {place ("Texas", "Congress"), code and session (the UID), tz,
  // own (a bill's number, when the event is for that bill alone)}.
  function event(m, bills, { place, code, session, tz, own = "" }) {
    const timed = !/T00:00(:00)?$/.test(m.when), d = m.when.slice(0, 10).replace(/-/g, "");
    const after = new Date(Date.UTC(+d.slice(0, 4), +d.slice(4, 6) - 1, +d.slice(6, 8) + 1)).toISOString().slice(0, 10).replace(/-/g, "");
    const uid = `${code}-${session}-${m.committee.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${m.when.replace(/\D/g, "").slice(0, 12)}${own ? `-${own}` : ""}@statebilltracker.org`;
    const lines = bills.map((b) => `${b.num}: ${b.title}${b.url ? `\n${b.url}` : ""}`);
    if (m.kind === "meets") lines.unshift(`The committee meets${m.note ? ` (${m.note})` : ""}; ${bills.length === 1 ? "this bill" : "these bills"} could come up.`);
    else if (m.kind === "floor" && !sure(m)) lines.unshift("On the day's calendar; the vote may come later.");
    if (m.live) lines.push(`Livestream: ${m.live}`);
    return ["BEGIN:VEVENT", `UID:${uid}`, `DTSTAMP:${stamp(Date.now())}`, `SEQUENCE:${Math.floor(Date.now() / 6e4) - 29e6}`,
      ...(timed ? [`DTSTART:${utc(m.when, tz)}`, "DURATION:PT1H"] : [`DTSTART;VALUE=DATE:${d}`, `DTEND;VALUE=DATE:${after}`]),
      `SUMMARY:${text(`${what(m)}: ${bills.map((b) => b.num).join(", ")}${place ? ` (${place})` : ""}`)}`,
      ...(m.room ? [`LOCATION:${text(m.room)}`] : []),
      `DESCRIPTION:${text(lines.join("\n\n"))}`,
      ...(bills.length === 1 && bills[0].url ? [`URL:${bills[0].url}`] : []),
      "END:VEVENT"];
  }
  const file = (events) => ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//statebilltracker.org//Bill Tracker//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    ...events.flat(), "END:VCALENDAR"].map(fold).join("\r\n") + "\r\n";
  function download(name, events) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([file(events)], { type: "text/calendar;charset=utf-8" }));
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1e4);
  }
  // A watchlist's meetings still to come, each with its bills, soonest first: [{m, bills}], from [[bill, its meetings]].
  function group(pairs) {
    const by = new Map();
    for (const [b, ms] of pairs) for (const m of ms) {
      const k = `${m.committee}|${m.when}|${m.kind}`;
      if (!by.has(k)) by.set(k, { m, bills: [] });
      if (!by.get(k).bills.includes(b)) by.get(k).bills.push(b);
    }
    return [...by.values()].sort((x, y) => (x.m.when < y.m.when ? -1 : 1));
  }
  // "2 committee meetings, 1 floor vote" ("floor calendars" when a day only lists a bill).
  function words(groups) {
    const fl = groups.filter((x) => x.m.kind === "floor"), cm = groups.length - fl.length, n = fl.length;
    return [cm && `${cm} committee meeting${cm === 1 ? "" : "s"}`,
      n && (fl.every((x) => sure(x.m)) ? `${n} floor vote${n === 1 ? "" : "s"}` : `${n} floor calendar${n === 1 ? "" : "s"}`)].filter(Boolean).join(", ");
  }
  return { event, download, group, words, utc, what, file };
})();
