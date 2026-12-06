// One list of bills from any number of states and sessions (/your-bills/'s tabs; build_site.sh puts it inside the page
// after common.js, embed.js, watchrules.js and watchrows.js), sorted across states by what's due first, in the same groups and
// order as each state's Watchlist tab (watchrows.js draws both). Each bill's group and
// deadline come from the same rules its state's watchlist uses (watchrules.js), run with the state's own profile
// (data/v/profile.<hash>.js, named in /status.json as each session's f.s) and the session's facts (/status.json's f) and
// the bill's status row (common.js's statusOf(): build_data.py's write_status()). A tapped row opens the bill's card in
// place (embed.js's Opener).
// OneList.items(bills) answers each bill ({st, session, num, stance, note?, entry?}) with what the row shows;
// OneList.draw(box, items, opt) draws them. Rows drawn last are kept in this browser (abt:yourbills:rows) so the page can
// show them at once next time (OneList.cached()).
const OneList = (() => {
  const CACHE = "abt:yourbills:rows";
  const SRC = {}, RULES = {};
  // A state's profile, as text (one file per state, whatever the session).
  async function profileText(st) {
    const ix = (await statusIndex())?.[st];
    const h = ix && Object.values(ix).map((x) => x.f?.s).find(Boolean);
    if (!h) return null;
    return (SRC[st] ||= fetch(`/${st}/data/v/profile.${h}.js`).then((r) => (r.ok ? r.text() : null)).catch(() => null));
  }
  const iso = WatchRules.localToday;
  // The rules for one state's session: {S (its profile), WR (watchrules.js), F (the facts)}, or null.
  async function rulesFor(st, session) {
    const k = `${st}/${session}`;
    if (k in RULES) return RULES[k];
    return (RULES[k] = (async () => {
      const f = (await statusIndex())?.[st]?.[session]?.f, src = f && (await profileText(st));
      if (!src) return null;
      const S = BillFacts.runProfile(src, +session, f);
      if (!S) return null;
      const F = { session: +session, current: !!f.c, upcoming: !!f.u, lastVote: f.v || "", lastComm: f.m || "", sessionEnd: f.e || {}, timing: (f.t || []).map((v) => ({ lastVote: v })) };
      const lc = (S.passedBothText || "Passed both houses").replace(/^./, (c) => c.toLowerCase());
      const WR = WatchRules.make(S, () => F, { today: iso, nextMeeting: (b) => WatchRules.nextMeeting(b.agenda, F.current, b.stage),
        isAmendment: (b) => !!S.amendments && b.topics.includes("const"), toVoters: (b) => !!b.ballot && !(S.amendments && b.topics.includes("const")), passedBothLc: lc });
      return { S, WR, F };
    })());
  }
  function extUrl(R, s, num, session) {
    const pre = String(num).match(/^([A-Z]+)\d{1,5}[A-Z]?$/)?.[1];
    if (!pre || !R?.S?.billUrl || !Object.keys(s.bills).some((k) => k.match(/^[A-Z]+/)?.[0] === pre)) return "";
    try { return R.S.billUrl(num, +session) || ""; } catch (e) { return ""; }
  }
  const sessionText = (R, session) => { try { return R?.S?.sessionLabel ? R.S.sessionLabel(+session) : String(session); } catch (e) { return String(session); } };
  // Each bill with what its row shows: {key, id, found, gone (its session isn't on the site any more), full, title, stage,
  // label, last, action, group, date (its deadline, for sorting), due (the deadline as words), out (it can't move this
  // session), later ([session, number, label] where it's back), sessionLabel, old (from a session that isn't the newest),
  // href, page}.
  async function itemOf(b) {
    const key = crossKey(b.st, b.session, b.num), x = { ...b, key, num: baseNum(b.num) };
    const index = await statusIndex(), named = index?.[b.st], ix = named?.[b.session];
    const R = named ? await rulesFor(b.st, ix ? b.session : Object.keys(named).sort().pop()) : null;
    x.sessionLabel = sessionText(R, b.session);
    x.old = !!named && Object.keys(named).some((s) => +s > +b.session && !named[s].f?.u);
    if (named && !ix) return { ...x, found: false, gone: true, group: "done", full: x.num, title: "" };
    const s = await statusOf(b.st, b.session, x.num);
    const lead = s ? (s.bills[x.num] ? x.num : s.alias?.[x.num]) : null, r = lead && s.bills[lead];
    // (Not in the session's bills: renumbered, withdrawn or mistyped. When the number has the shape of the session's
    // numbers, the row links the legislature's own page for it: ext.)
    if (!r) return { ...x, found: false, gone: !s, group: "done", full: x.num, title: "", href: `/${b.st}/`, ext: s ? extUrl(R, s, x.num, b.session) : "" };
    const { full, title, stage, last, action, comm, kind, deliv, meets, flags, later, label, news, other, into } = rowOf(r);
    const page = `/${b.st}/${s.page && s.page !== "./" ? s.page : ""}`, up = !!(ix?.f?.u ?? +b.session > THIS_YEAR);
    // (The status words and the day of the latest news, as the state's page has them: the build wrote them.)
    // (stepDay: the day of the news the row names, action, not a later line of paperwork or a change of sponsors.)
    Object.assign(x, { found: true, full, other, title: cut(title), stage, last, action, stepDay: news || last, page, href: `${page}#${full}`, label, news });
    // (Its meetings still to come and its state's time zone, for the calendar file: yourbills.html's calLine().)
    Object.assign(x, { meets, tz: ix?.f?.z || "", current: !!ix?.f?.c });
    if (later) {
      const lp = named?.[later[0]]?.p;
      x.later = [later[0], later[1], sessionText(R, later[0]), `/${b.st}/${lp && lp !== "./" ? lp : ""}`];
    }
    x.upcoming = up;
    // (Its contents became law inside a larger bill, "l": decided.)
    if (stage >= 5 || flags.includes("l") || !R) return { ...x, group: stage >= 5 || flags.includes("l") ? "done" : "later" };
    const { S, WR } = R;
    x.rules = R;
    // Now part of an omnibus bill (the row's "into", where the state's page asks about that bill: S.omnibusAsks): grouped
    // and sorted as that bill, from its own status row, as the state's Watchlist tab does (tracker.html's followOf()).
    if (into && stage <= 2 && S.omnibusAsks && R.F.current) {
      const ts = await statusOf(b.st, b.session, baseNum(into)), tl = ts && (ts.bills[baseNum(into)] ? baseNum(into) : ts.alias?.[baseNum(into)]);
      const t = tl && ts.bills[tl] && rowOf(ts.bills[tl]);
      if (t) {
        x.via = { num: t.full, label: t.label, stage: t.stage, last: t.last };
        if (t.stage >= 5 || t.flags.includes("l")) return { ...x, group: "done" };
        return { ...x, ...placeRow(t, b.session, R) };
      }
    }
    return { ...x, ...placeRow({ full, stage, comm, kind, deliv, meets, flags }, b.session, R) };
  }
  // A bill's group and deadline from its status row (rowOf()'s parts), by the same rules (watchrows.js's place()) as the
  // state's own Watchlist tab: a stand-in for the state's bill, with what only its history tells (worked out by the build,
  // as the state's page works it out: billfacts.js): it ended before the session did ("e"), a veto that can still be
  // overridden ("r"), the voters have decided it ("d"), an amendment ("a") on its second passage ("2").
  function placeRow({ full, stage, comm, kind, deliv, meets, flags }, session, R) {
    const { S, WR } = R, x = {};
    const has = (c) => flags.includes(c);
    x.lapsed = has("x");
    const bill = { stage, due: null, agenda: meets.map(([when, committee, kind, note]) => ({ when, committee, kind: kind || "", note: note || "" })), topics: kind === "const" ? ["const"] : [],
      vers: [{ p: full, actions: [], statusDesc: "", committee: comm || "" }], nums: [full], budget: has("b"), ballot: has("v") };
    try {
      if (stage === 4 && R.F.current) bill.due = S.govDeadline(deliv || null, +session);
      const act = R.F.current && !R.F.upcoming && WR.canAct(bill, WR.live(WR.standing(bill), has("e")), has("r"), has("d"));
      const next = () => BillFacts.nextStep(S, { stage, amend: has("a"), second: has("2"), ballot: has("v") && !has("a") });
      Object.assign(x, WatchRows.place(bill, { S, WR, current: R.F.current, upcoming: R.F.upcoming, act, exec: S.executive?.title || "Governor", session: +session, next }));
    } catch (e) { x.group = "later"; }
    return x;
  }
  async function items(bills) {
    const out = await Promise.all(bills.map(itemOf));
    keep(out);
    return out;
  }
  // ---- Kept in this browser, to show the rows at once next time ----
  const FIELDS = ["key", "st", "session", "num", "found", "gone", "full", "title", "stage", "label", "last", "action", "group", "date", "due", "out", "later", "sessionLabel", "old", "upcoming", "href", "ext", "page", "yearGroup", "news", "other", "lapsed", "via"];
  function keep(list) {
    try {
      const o = JSON.parse(localStorage.getItem(CACHE) || "{}");
      for (const x of list) o[x.key] = Object.fromEntries(FIELDS.filter((k) => x[k] !== undefined).map((k) => [k, x[k]]));
      // (Only bills still starred or on a list here are worth keeping: at most a few hundred.)
      const keys = Object.keys(o);
      if (keys.length > 800) for (const k of keys.slice(0, keys.length - 800)) delete o[k];
      localStorage.setItem(CACHE, JSON.stringify(o));
    } catch (e) {}
  }
  // The rows kept from last time for these bills (those not kept are left out), or [].
  function cached(bills) {
    try {
      const o = JSON.parse(localStorage.getItem(CACHE) || "{}");
      return bills.map((b) => { const c = o[crossKey(b.st, b.session, b.num)]; return c && { ...c, ...b, key: c.key, num: c.num }; }).filter(Boolean);
    } catch (e) { return []; }
  }
  // ---- Drawing: watchrows.js's rows (the same as each state's Watchlist tab), each opening its card in place ----
  const shown = (x) => WatchRows.numText(x.st, x.full || x.num);
  const nameOf = (x) => `${x.st === "us" ? "" : `${stName(x.st)} `}${shown(x)}`;
  // A star: in this browser's watchlist or not (data-star "st|session|number"; the page handles the click).
  function star(st, session, num, name) {
    const on = `${session}:${baseNum(num)}` in readWatch(st);
    return `<button type="button" class="star" data-star="${esc(`${st}|${session}|${baseNum(num)}`)}" aria-pressed="${on}" aria-label="${esc(`${on ? "On your watchlist" : "Add to your watchlist"}: ${name}`)}" title="${on ? "On your watchlist" : "Add to your watchlist"}">${on ? "★" : "☆"}</button>`;
  }
  // The last email this browser noted about a bill, from its state's action log (tracker.html's "Take action" writes it):
  // "✓ You wrote to Sens. Amato and Schepisi · Nov 26".
  // (A follow-up when the bill moved since: "You wrote to ... Nov 26; it passed the Senate Dec 10. Say thank
  // you?", from its latest news, as its state's Watchlist tab says it: watchrows.js's follow(), tracker.html's fuLine().)
  function wrote(x) {
    try {
      const k = `${x.session}:${baseNum(x.full || x.num)}`;
      const log = (JSON.parse(localStorage.getItem(`abt:${x.st}:log`) || "{}")[k] || []).slice().sort((p, q) => q.d.localeCompare(p.d) || q.id - p.id);
      const f = x.found && WatchRows.follow(log[0], x.news, x.action, x.stance || "support", WatchRows.seenOf(x.st)[k], x.label);
      if (f) return { text: `${f.line}${f.glad ? " Say thank you?" : ""}`, fu: true };
      const e = log.filter((y) => y.how === "Email")[0];
      return e ? `✓ You wrote to ${e.who} · ${new Date(`${e.d}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" })}` : "";
    } catch (err) { return ""; }
  }
  // opt: watchrows.js's (tab, byState, stance, isNew, noteOf, remove), onOpen(id, x), issue ({id, name}: a followed issue's
  // bills, whose rows' at, "offset|words", puts the part of a long "What it does" on it first), and mine (the bills are this
  // browser's own stars: their cards are its own, with its side and its action log).
  function draw(box, list, opt) {
    const open = Opener.parkAll();
    const byId = new Map();
    box._onOpen = opt.onOpen;
    Opener.wire(box, (id) => box._onOpen?.(id, box._rows?.get(id)));
    const rows = list.map((x) => (x.later && x.later[0] > x.session
      ? { ...x, laterStar: star(x.st, x.later[0], x.later[1], `${nameOf({ ...x, full: x.later[1] })} (${x.later[2]})`).replace('class="star"', 'class="star inline"') } : x));
    WatchRows.draw(box, rows, { ...opt, stName, newText: (x) => `${x.action || ""}${x.news ? ` · ${fmtDay(x.news)}` : ""}`, wroteOf: opt.mine ? wrote : undefined,
      // The star, then the list button (named.js, where the page has it: Your bills, shared lists).
      // (No star where every bill is the person's own, opt.noStar: Starred and their own lists, 2026-12-05, the owner.)
      buttons: (x) => (opt.noStar ? "" : star(x.st, x.session, x.full || x.num, nameOf(x)))
        + (window.NamedLists?.ready() ? NamedLists.button(NamedLists.code(x.st, x.session, x.full || x.num), nameOf(x)) : ""),
      onRow: (id, x) => { byId.set(id, x); Opener.row(id, { st: x.st, session: x.session, page: x.page, full: x.full, stance: x.stance, href: x.href, name: nameOf(x), mine: !!opt.mine, own: opt.ownList || "",
        issue: opt.issue && x.at ? { ...opt.issue, at: x.at } : null }); } });
    box._rows = byId;
    Opener.reopen(open);
    multi(box, list, opt);
  }
  // Above a group, where several of its bills of one state need the same person (as on the state's Watchlist tab): "4 of
  // these need the governor's office. Copy one message about all 4". Whom to ask and the email come from the state's page
  // (Opener.multi(): a frame of the session's page), asked once per state's session with two or more bills in a group.
  const TEXTS = new Map();
  let M = 0;
  async function multi(box, list, opt) {
    if (opt.byState) return;
    const ask = ["soon", "session", "year", "later"];
    const by = new Map();
    for (const x of list) {
      if (!x.found || !x.page || !ask.includes(x.group) || x.on === false) continue;
      const k = `${x.st}|${x.session}`;
      (by.get(k) || by.set(k, []).get(k)).push(x);
    }
    const draw = box._drawn = {};
    for (const xs of by.values()) {
      const groups = new Set(xs.map((x) => x.group));
      if (groups.size === xs.length) continue;   // (no group with two of its bills)
      const code = `${xs[0].session}.list.${xs.map((x) => (x.stance === "oppose" ? "-" : "") + baseNum(x.full || x.num)).join(".")}`;
      Opener.multi(xs[0], code, !!opt.mine).then((lines) => {
        if (box._drawn !== draw) return;   // (drawn again since)
        for (const l of lines) {
          const sec = box.querySelector(`section.wr-grp[data-g="${l.g}"]`), ol = sec?.querySelector("ol.wr-list");
          if (!ol) continue;
          // (In a group with several states, which state's.)
          const many = new Set(list.filter((x) => x.group === l.g).map((x) => x.st)).size > 1;
          const id = `mc${M++}`;
          TEXTS.set(id, l.text);
          ol.insertAdjacentHTML("beforebegin", `<p class="wr-multi">${many ? `${esc(xs[0].st === "us" ? "In Congress" : `In ${stName(xs[0].st)}`)}, ${esc(String(l.n))}` : esc(String(l.n))} of these need ${esc(l.who)}. `
            + `<button type="button" class="btn small" data-multicopy="${id}">${esc(l.label)}</button></p>`);
        }
      });
    }
    if (!box._multiWired) {
      box._multiWired = true;
      box.addEventListener("click", async (e) => {
        const b = e.target.closest("button[data-multicopy]");
        if (!b) return;
        const text = TEXTS.get(b.dataset.multicopy) || "";
        countUse("list/email-copied-several");
        try { await navigator.clipboard.writeText(text); (()=>{const w=b.textContent;b.textContent="Copied";setTimeout(()=>{b.textContent=w;},2000);})(); }
        catch (err) { const t = document.createElement("textarea"); t.className = "draft"; t.rows = 9; t.readOnly = true; t.value = text; b.replaceWith(t); }
      });
    }
  }
  // The bills in the order the list shows them.
  const ordered = (list) => WatchRows.ordered(list, stName);
  return { items, cached, draw, rulesFor, ordered, wrote };
})();
