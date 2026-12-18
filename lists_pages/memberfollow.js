// Following a legislator (2026-12-12, the owner): "Follow" on each member's page (tracker.html's renderPerson()), and on
// Your bills (/your-bills/#legislators) a row per member followed, opening in place to the bills they sponsor (prime
// sponsor) in their state's live sessions, those introduced or with a new step since the row was last opened marked New.
// Sponsored bills only, not votes. In each state's page script (build_data.py, with watchrows.js) and in Your bills
// (build_site.sh). Kept in this browser under abt:memberfollows (site-wide, as abt:issuefollows):
//   {<st>:<slug when followed>: {st, slug (their page's address now), house, name, title ("Sen."), since (day followed),
//                                 seen (day last looked), known: {"st:session:num": that bill's last action's day then}}}
// Data: each state's data/status.json names each live session's member pieces ("m", 8 characters a piece; build_data.py's
// write_members()), data/v/<session>.<hash>.m<k>.json: {last name: [[slug, house, name, title, [[number, last action's
// day, stage]]]]}, a member in piece BillFacts.hash(lastKey(name)) % n. Found by name, so a member keeps their follow
// when their page's address changes (a new member of the same last name) or they move to the other house; one not found
// has left office. The alerts Worker reads the same files (alerts_worker/src/index.js's readMembers()).
// The governor (the President, DC's Mayor) can be followed too (2026-12-14, the owner: "No follow for Hochul?"): house "G",
// their page's folder ("governor") as the slug, the bills that reached their desk as the bills (write_members()). Found by
// the full name only, so when the office changes hands the one followed shows "Not in office now", as a member who left;
// the follow's id carries the last name ("ny:governor:hochul"), so following the next one is a second follow.
const MemberFollow = (() => {
  const KEY = "abt:memberfollows";
  const read = () => { try { const o = JSON.parse(localStorage.getItem(KEY) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } };
  const write = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} };
  const day = () => new Date().toISOString().slice(0, 10);
  const fold = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  // (build_data.py's member_key(): the last word of the name that isn't a suffix, letters only.)
  const lastKey = (name) => fold(name).split(/\s+/).map((w) => w.replace(/[^a-z]/g, "")).filter((w) => w && !["jr", "sr", "ii", "iii", "iv"].includes(w)).pop() || "";
  const whole = (name) => fold(name).replace(/[^a-z]/g, "");
  const INDEX = {}, PIECES = {};
  const index = (st) => (INDEX[st] ||= fetch(`/${st}/data/status.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  const piece = (st, path) => (PIECES[path] ||= fetch(`/${st}/data/v/${path}`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  // The member's entry and bills now: {who: [slug, house, name, title] or null (not in office), bills: [{st, session, num,
  // key, last, stage}]}, or null when the files can't be read.
  async function lookUp(f) {
    const ix = await index(f.st);
    if (!ix) return null;
    const k = lastKey(f.name), out = { who: null, bills: [] };
    let got = 0;
    for (const [session, x] of Object.entries(ix).sort()) {
      if (!x || !x.l || !x.m) continue;
      const n = x.m.length / 8, i = BillFacts.hash(k) % n, p = await piece(f.st, `${session}.${x.m.slice(8 * i, 8 * i + 8)}.m${i}.json`);
      if (!p) return null;
      got++;
      const xs = p[k] || [];
      // (The same name, in the same house first; else the same page with the same first letter: someone else at the
      // address isn't them.)
      // (A governor is only the governor of that name; a member is never the governor's entry, as one elected governor.)
      const e = f.house === "G" ? xs.find((y) => y[1] === "G" && whole(y[2]) === whole(f.name))
        : xs.find((y) => whole(y[2]) === whole(f.name) && y[1] === f.house) || xs.find((y) => y[1] !== "G" && whole(y[2]) === whole(f.name))
        || xs.find((y) => y[1] !== "G" && y[0] === f.slug && fold(y[2])[0] === fold(f.name)[0]);
      if (!e) continue;
      if (!out.who || +session >= out.at) { out.who = e.slice(0, 4); out.at = +session; }
      for (const [num, last, stage] of e[4]) out.bills.push({ st: f.st, session: +session, num, key: `${f.st}:${session}:${num}`, last: last || "", stage });
    }
    return got ? out : null;
  }
  // What's new: {who, fresh (bills new to it or with a newer last action than when last opened), all, bills}, or null.
  async function news(id) {
    const f = read()[id], now = f && (await lookUp(f));
    if (!now) return null;
    // (Their page's address, house or title changed: kept, so their links and words are right.)
    if (now.who) {
      const [slug, house, name, title] = now.who;
      if (slug !== f.slug || house !== f.house || title !== f.title || name !== f.name) { const o = read(); if (o[id]) { o[id] = { ...o[id], slug, house, name, title }; write(o); } }
    }
    if (!f.known || typeof f.known !== "object") { await see(id, now); return { who: now.who, fresh: [], all: now.bills.length, bills: now.bills }; }
    const fresh = now.bills.filter((b) => !(b.key in f.known) || (b.last && b.last > (f.known[b.key] || "")));
    return { who: now.who, fresh, all: now.bills.length, bills: now.bills };
  }
  // Looked at: every bill there now, at its last action, is known.
  async function see(id, now) {
    const o = read(), f = o[id];
    if (!f) return;
    now ||= await lookUp(f);
    if (!now) return;
    o[id] = { ...f, seen: day(), known: Object.fromEntries(now.bills.map((b) => [b.key, b.last])) };
    write(o);
  }
  const idOf = (st, slug, house, name) => (house === "G" ? `${st}:${slug}:${lastKey(name)}` : `${st}:${slug}`);
  // Follows a member ({st, slug, house, name, title}): what they sponsor now is known.
  async function follow(m) {
    const o = read(), id = idOf(m.st, m.slug, m.house, m.name);
    o[id] = { st: m.st, slug: m.slug, house: m.house, name: m.name, title: m.title || "", since: o[id]?.since || day(), seen: day(), known: null };
    write(o);
    // (Which legislator, for the owner's readership page: their page is /<st>/<slug>/, 2026-12-18.)
    try { window.countUse?.(`followed-person/${m.st}/${m.slug || "governor"}`); } catch (e) {}
    await see(id);
    return id;
  }
  function unfollow(id) { const o = read(); delete o[id]; write(o); }
  // The follow for a member's page, if any (by its address when followed, or as it is now); a governor's, of that name.
  const find = (st, slug, name) => {
    const o = read();
    return Object.keys(o).find((id) => (o[id].house === "G" ? o[id].st === st && o[id].slug === slug && whole(o[id].name) === whole(name)
      : id === idOf(st, slug) || (o[id].st === st && o[id].slug === slug))) || "";
  };
  // For the bill emails (lists_pages/emails.js): each follow as "st|house|slug|name".
  const forEmails = () => Object.values(read()).map((f) => [f.st, f.house, f.slug, f.name].join("|"));
  return { KEY, read, follow, unfollow, news, see, find, lastKey, forEmails };
})();
