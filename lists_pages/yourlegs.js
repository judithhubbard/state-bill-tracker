// Your legislators (2026-12-13, the owner: "a clean page with my actual legislators"): who represents the visitor, in
// their home state and in Congress, for /your-legislators/ (yourlegislators.html: a card each) and Your bills' one line.
// Names, photos and contacts come from each place's data/seats.json (build_data.py's write_seats()); the visitor's
// districts from an address looked up (lists_pages/home.js: never the address) or what a state's page has chosen.
// ONE home state: the last address looked up (or a place chosen on /your-legislators/: abt:home); else the state of the
// senators chosen on Congress's page; else the state whose page had a place chosen most recently (abt:<st>:picked), so
// legislators picked on another state's page to try something don't take its place.
const YourLegs = (() => {
  const SEATS = {};
  const seatsOf = (st) => (SEATS[st] ||= fetch(`/${st}/data/seats.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  const readJson = (k) => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } };
  const get = (k) => { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } };
  const stOfName = (name) => Object.keys(NAMES).find((k) => k !== "us" && NAMES[k] === name) || "";
  const today = () => new Date().toISOString().slice(0, 10);

  async function homeState() {
    const h = Home.read();
    if (h?.st && NAMES[h.st] && h.st !== "us") return h.st;
    const u = readJson("abt:us:reps");
    if (u?.S) {
      const us = await seatsOf("us"), st = stOfName(us?.n?.S?.[u.S]);
      if (st) return st;
    }
    let best = "", when = -1;
    for (let i = 0; i < localStorage.length; i++) {
      const m = /^abt:([a-z]{2,3}):(reps|county)$/.exec(localStorage.key(i) || "");
      if (!m || m[1] === "us" || !NAMES[m[1]] || !get(m[0])) continue;
      const t = +get(`abt:${m[1]}:picked`) || 0;
      if (t > when) { best = m[1]; when = t; }
    }
    return best;
  }
  // A place chosen here: that state is home from now on (its county kept as the state's page keeps it).
  function choose(st, county) {
    Home.write({ st, county: county || "", at: today(), d: {} });
    try {
      if (county) { localStorage.setItem(`abt:${st}:county`, county); localStorage.removeItem(`abt:${st}:reps`); localStorage.setItem(`abt:${st}:picked`, String(Date.now())); }
    } catch (e) {}
  }

  // The visitor's districts in a state's maps for a session: {S, [low]}, or null. (tracker.html's homeReps() and myReps().)
  function stateDistricts(st, seats, session) {
    const h = Home.read(), x = h?.st === st ? h.d?.[Home.period(session)] : null, low = seats.low;
    if (x) {
      const s = Home.number(seats.n?.S, x.u), a = seats.one ? s : Home.number(seats.n?.[low], x.l);
      if (s && a) return { S: s, [low]: a };
    }
    const r = readJson(`abt:${st}:reps`);
    if (r?.S && (r[low] || r.A)) return { S: +r.S, [low]: +(r[low] || r.A) };
    const c = seats.c?.[get(`abt:${st}:county`)];
    return c && c[0] && c[1] ? { S: c[0], [low]: c[1] } : null;
  }
  // In Congress: the address's district, else the senators and representative chosen on Congress's page when they're this
  // state's, else only the state's senators.
  function usDistricts(st, us, session) {
    const h = Home.read(), x = h?.st === st ? h.d?.[Home.period(session)] : null;
    if (x?.cd) return { S: +x.cd.slice(0, 2), H: Home.cdNumber(x.cd) };
    const r = readJson("abt:us:reps");
    if (r?.S && us.n?.S?.[r.S] === NAMES[st]) return { S: +r.S, H: +r.H || 0 };
    const f = Object.keys(us.n?.S || {}).find((k) => us.n.S[k] === NAMES[st]);
    return f ? { S: +f, H: 0 } : null;
  }

  const PARTY = { D: "Democrat", R: "Republican", I: "Independent" };
  // A card's facts: {st, slug, house, title, name, href, office, place, party, photo, phone, email, form, elect}.
  function member(st, seats, h, p, elect) {
    const [slug, name, party, photo, phone, email, form, label] = p;
    const href = elect ? (slug ? `${slug.replace(/\/?$/, "/")}` : "") : `/${st}/${slug}/`;
    return { st, slug: elect ? "" : slug, house: h, title: seats.t?.[h] || "", name, href: href && !/^(https?:)?\//.test(href) ? `/${href}` : href,
      office: seats.w?.[h] || "", place: label || "", party: PARTY[party] || (party ? party : ""),
      photo: photo || "", phone: phone || "", email: email || "", form: form || "", elect };
  }
  function people(st, seats, d, houses) {
    return houses.flatMap((h) => (seats.m?.[h]?.[String(d[h])] || []).map((p) => member(st, seats, h, p, "")));
  }
  // Members-elect not among those serving, in the districts of the maps the next session was elected on.
  function elect(st, seats, d, houses) {
    const e = seats.e;
    if (!e?.m || !e.opens || e.opens <= today() || !d) return [];
    const day = new Date(`${e.opens}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
    const last = (n) => MemberFollow.lastKey(n);
    return houses.flatMap((h) => {
      const now = new Set((seats.m?.[h]?.[String(d.now[h])] || []).map(([, n]) => last(n)));
      return (e.m[h]?.[String(d.next[h])] || []).filter(([, n]) => !now.has(last(n))).map(([page, name, party]) => member(st, seats, h, [page, name, party], day));
    });
  }

  // Everything both pages show: {st, place, groups: [{label, cards, note}]}, or {st: ""} with nothing to go on.
  async function load() {
    const st = await homeState();
    if (!st) return { st: "", groups: [] };
    const [seats, us] = await Promise.all([seatsOf(st), seatsOf("us")]);
    const groups = [];
    if (seats) {
      const d = stateDistricts(st, seats, seats.s), low = seats.low;
      const houses = d ? ["S", low].filter((h, i, a) => a.indexOf(h) === i) : [];
      const cards = [];
      if (seats.g) cards.push({ st, slug: String(seats.g[2] || "").replace(/\/$/, ""), house: "G", title: st === "dc" ? "Mayor" : "Gov.", name: seats.g[0], href: `/${st}/${seats.g[2]}`, office: st === "dc" ? "Mayor" : "Governor", place: "", party: PARTY[seats.g[1]] || seats.g[1] || "", photo: seats.g[3] || "", phone: seats.g[4] || "", email: seats.g[6] || "", form: seats.g[5] || "", elect: "", gov: true });
      if (d) cards.push(...people(st, seats, d, houses));
      if (d && seats.e) cards.push(...elect(st, seats, { now: d, next: stateDistricts(st, seats, seats.e.s) || d }, houses));
      groups.push({ label: stName(st), cards, note: d ? "" : "Look up your address, or choose your county, to see your state legislators." });
    }
    if (us && st !== "us") {
      const d = usDistricts(st, us, us.s);
      if (d) {
        const houses = d.H ? ["S", "H"] : ["S"];
        const cards = people("us", us, d, houses);
        if (us.e) cards.push(...elect("us", us, { now: d, next: usDistricts(st, us, us.e.s) || d }, houses));
        groups.push({ label: "Congress", cards, note: d.H ? "" : "Look up your address to see your representative in the House." });
      }
    }
    const h = Home.read(), county = h?.st === st && h.county ? h.county : get(`abt:${st}:county`);
    const place = county ? `${/County|Parish|Borough|city|City/.test(county) ? county : `${county} County`}, ${stName(st)}` : stName(st);
    // (A city on the site that the place is in, Home.city(): "You're in New York City. See the City Council's bills ›".)
    return { st, place, groups, seats, city: Home.city(st, { counties: county ? [county] : [] }) };
  }
  return { seatsOf, homeState, choose, load, stOfName };
})();
