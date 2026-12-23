// Where the visitor lives, for "Your legislators" (2026-12-13, the owner: one list of a visitor's state and federal
// legislators, which handles different years). In each state's page script (build_data.py, with watchrows.js) and in Your
// bills (build_site.sh). Kept in this browser under abt:home (site-wide):
//   {st: "ny", fips: 36, county: "Tompkins County", at: day looked up,
//    d: {<first session of a map>: {u: upper district, l: lower district, cd: congressional district's GEOID}}}
// Districts only, as the Census geocoder names them (its BASENAME, "46", "Belknap 1"; the GEOID "3619"): never the
// address. Each state page turns them into its own numbers (tracker.html's censusDistrict()), and a past session's page
// reads the districts of the maps it was elected on (PERIODS): an address looked up once gives the legislators of every
// session the site keeps, before and after redistricting.
const Home = (() => {
  const KEY = "abt:home";
  // The Census geocoder's vintages and the first session elected on each one's maps (checked 2026-12-13: Current_Current
  // has the 2026 state legislative districts and the 120th Congress's; ACS2025 the 2024 ones and the 119th's; ACS2023 the
  // 2022 ones and the 118th's; ACS2021 the 2018 ones and the 116th's, which the 117th kept). A state that holds its
  // elections in odd years (New Jersey, Virginia, Louisiana, Mississippi) uses the maps of the year before its session.
  const PERIODS = [[2027, "Current_Current"], [2025, "ACS2025_Current"], [2023, "ACS2023_Current"], [2019, "ACS2021_Current"]];
  const period = (session) => String((PERIODS.find(([y]) => +session >= y) || PERIODS[PERIODS.length - 1])[0]);
  const read = () => { try { const o = JSON.parse(localStorage.getItem(KEY) || "null"); return o && typeof o === "object" && o.st ? o : null; } catch (e) { return null; } };
  const write = (o) => { try { if (o) localStorage.setItem(KEY, JSON.stringify(o)); else localStorage.removeItem(KEY); } catch (e) {} };
  // The geocoder answers in JSONP, so it works from a static page.
  let seq = 0;
  function jsonp(url, ms = 15000) {
    return new Promise((resolve, reject) => {
      const cb = `abtHome${Date.now()}${seq++}`, s = document.createElement("script");
      const end = () => { clearTimeout(timer); delete window[cb]; s.remove(); };
      const timer = setTimeout(() => { end(); reject(new Error("timeout")); }, ms);
      window[cb] = (data) => { end(); resolve(data); };
      s.onerror = () => { end(); reject(new Error("unavailable")); };
      s.src = `${url}&format=jsonp&callback=${cb}`;
      document.head.appendChild(s);
    });
  }
  const layer = (g, re) => { const k = Object.keys(g || {}).find((x) => re.test(x)); return k && g[k][0] ? g[k][0] : null; };
  // An address looked up: {st, fips, county: {NAME, BASENAME}, d: {period: {u, l, cd}}, geo: {period: geographies}}, or
  // null when it isn't found. "unavailable" when the geocoder doesn't answer at all.
  async function lookUp(address) {
    const url = (v) => `https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress?address=${encodeURIComponent(address)}&benchmark=Public_AR_Current&vintage=${v}&layers=all`;
    return answer(await Promise.all(PERIODS.map(([, v]) => jsonp(url(v)).then((x) => x?.result?.addressMatches?.[0]?.geographies || null, () => undefined))));
  }
  // The same for a place on the map ("Use my location", 2026-12-15, the owner): the browser's latitude and longitude go
  // only to the geocoder's coordinates lookup, rounded to about 10 meters; nothing but the districts is kept.
  async function lookUpAt(lat, lon) {
    const url = (v) => `https://geocoding.geo.census.gov/geocoder/geographies/coordinates?x=${(+lon).toFixed(4)}&y=${(+lat).toFixed(4)}&benchmark=Public_AR_Current&vintage=${v}&layers=all`;
    return answer(await Promise.all(PERIODS.map(([, v]) => jsonp(url(v)).then((x) => x?.result?.geographies || null, () => undefined))));
  }
  function answer(got) {
    if (got.every((g) => g === undefined)) return "unavailable";
    const now = got.find(Boolean);
    const st = layer(now, /^States$/);
    if (!st?.STUSAB) return null;
    // (place: the city, town or village it's in, as the Census names it, "New York city", "Chicago city": for a city on
    // the site, city(); not an address.)
    const out = { st: st.STUSAB.toLowerCase(), fips: +st.STATE, county: layer(now, /^Counties$/) || {}, place: layer(now, /^Incorporated Places$/)?.NAME || "", d: {}, geo: {} };
    PERIODS.forEach(([y], i) => {
      const g = got[i];
      if (!g) return;
      out.geo[y] = g;
      out.d[y] = { u: layer(g, /Legislative Districts - Upper/)?.BASENAME || "", l: layer(g, /Legislative Districts - Lower/)?.BASENAME || "", cd: layer(g, /Congressional Districts/)?.GEOID || "" };
    });
    return out;
  }
  // Keeps an address's districts (never the address). Districts picked by hand earlier, on its state's page and Congress's
  // (abt:<st>:reps), give way to it; a page that looked it up keeps its own pick again right after (tracker.html's setReps()).
  function keep(found) {
    if (!found || typeof found !== "object") return;
    write({ st: found.st, fips: found.fips, county: found.county?.NAME || "", place: found.place || "", at: new Date().toISOString().slice(0, 10), d: found.d });
    try { localStorage.removeItem(`abt:${found.st}:reps`); localStorage.removeItem("abt:us:reps"); } catch (e) {}
  }
  // A congressional district's GEOID as Congress's page numbers it: the state's FIPS code times 100 plus the district
  // (at large, and the District's delegate, 98: 0). states/us/profile.js's lookupDistricts() does the same.
  const cdNumber = (geoid) => (/^\d{4}$/.test(geoid || "") ? (+geoid.slice(0, 2)) * 100 + (+geoid.slice(2) === 98 ? 0 : +geoid.slice(2)) : 0);
  // A district as the Census names it, as a state numbers it: by its district names when the house has them (Alaska's
  // Senate letters, Minnesota's 12A, New Hampshire's "Belknap 1"), else its number. tracker.html's distKey() and
  // censusDistrict() are the same.
  const distKey = (x) => String(x || "").toLowerCase().replace(/[^a-z0-9]/g, "").replace(/(^|\D)0+(?=\d)/g, "$1");
  function number(names, base) {
    if (!base) return 0;
    if (names && Object.keys(names).length) return +(Object.keys(names).find((d) => distKey(names[d]) === distKey(base)) || 0) || 0;
    return /^\d+$/.test(base) ? +base : 0;
  }
  // The cities the site covers, each inside a state (the owner, 2026-12-23: a visitor whose place is in one is pointed to
  // its council's bills, on the state's page and Your legislators). place: the Census's name for it (an address looked
  // up); counties: when it's exactly those counties (New York City's five), a county picked is enough; town: the town
  // picked from a state's list. Add a city here when it's added to the site.
  const CITIES = [
    { code: "nyc", st: "ny", name: "New York City", place: "New York city", counties: ["Bronx", "Kings", "New York", "Queens", "Richmond"] },
    { code: "chi", st: "il", name: "Chicago", place: "Chicago city", town: "Chicago" },
    { code: "sea", st: "wa", name: "Seattle", place: "Seattle city", town: "Seattle city" },
  ];
  // The city the visitor is in, in state st: {code, name}, or null. got: {counties: [...], town} picked on the page; an
  // address looked up in that state counts first.
  function city(st, got = {}) {
    const h = read(), base = (c) => String(c || "").replace(/ County$/, "");
    for (const c of CITIES) {
      if (c.st !== st) continue;
      if (h?.st === st && h.place) { if (h.place === c.place) return c; continue; }
      const cs = (got.counties || []).map(base);
      if (c.counties && cs.length && cs.every((x) => c.counties.includes(x))) return c;
      if (c.town && got.town === c.town) return c;
    }
    return null;
  }
  return { KEY, PERIODS, period, read, write, lookUp, lookUpAt, keep, cdNumber, number, city, CITIES };
})();
