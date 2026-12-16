// Starred bills in this browser and where each bill is, in one copy: the front page (home.html) and the list pages
// (/your-bills/, /list/, the list editor, ahead of common.js) have it put inside them by build_site.sh, after billfacts.js.
// Each state's page keeps its watchlist in this browser under "abt:<st>:watch" (New York's too, since moveNewYork()):
// {"2025:SB12": {seen: the date of the last action seen, stance}}, keyed by session and the number without its amendment
// letter (older entries are just the date). Where each bill is comes from the state's data/status_<session>.json
// (build_data.py's write_status()): {page, live, bills: {number: [full number, title, stage, last action's date, its
// latest news in plain words (as the state's page says it after "New:"), committee, kind, the day sent to the governor, meetings, flags, later version, status words, latest day with
// news, its second number (New York's same-as bill)]}, alias: {other number: number}}, read in pieces (statusOf()).
const WKEY = (st) => `abt:${st}:watch`;
const baseNum = (n) => n.replace(/(\d)[A-Z]$/, "$1");
const spaced = (n) => n.replace(/^([A-Z]+)(\d)/, "$1 $2");
// A bill number as shown ("HB 1005"; Maine's "HLD307" is "LD 307"): billfacts.js's, put before this file.
const numText = BillFacts.numText;
function readWatch(st) {
  try { const o = JSON.parse(localStorage.getItem(WKEY(st)) || "{}"); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; } catch (e) { return {}; }
}
function writeWatch(st, o) { try { localStorage.setItem(WKEY(st), JSON.stringify(o)); } catch (e) {} }
// (An entry that is just the day seen, from before sides were kept: no side, as any star; 2026-12-06, it read as support.)
const entryOf = (v) => (typeof v === "string" ? { seen: v, stance: null } : v || {});
// The pages read the status file in pieces (build_data.py's write_status_shards()): /status.json names each state's
// sessions' pieces ({st: {session: {p: page, l: live, h: an 8-character hash per piece, f: the session's facts}}}), and a
// bill is in piece BillFacts.hash(number) of data/v/<session>.<hash>.t<k>.json ({bills, alias}); an alias's record may be
// in another piece. The whole file is the fallback (a state or session /status.json doesn't name, or a piece gone after
// a deploy). statusOf(st, session, num) answers {page, live, bills, alias} holding at least that bill, or null.
const STATUS = {}, PIECES = {};
let STATUS_INDEX;
const statusIndex = () => (STATUS_INDEX ||= fetch("/status.json").then((r) => (r.ok ? r.json() : null)).catch(() => null));
const wholeStatus = (st, session) => (STATUS[`${st}/${session}`] ||= fetch(`/${st}/data/status_${session}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
const pieceOf = (num, n) => BillFacts.hash(num) % n;
async function statusOf(st, session, num) {
  const index = await statusIndex();
  if (!index || !index[st]) return wholeStatus(st, session);
  const ix = index[st][session];
  if (!ix) return null;
  const n = ix.h.length / 8;
  const piece = (k) => (PIECES[`${st}/${session}/${k}`] ||= fetch(`/${st}/data/v/${session}.${ix.h.slice(8 * k, 8 * k + 8)}.t${k}.json`)
    .then((r) => (r.ok ? r.json() : null)).catch(() => null));
  const p = await piece(pieceOf(num, n));
  if (!p) return wholeStatus(st, session);
  const out = { session: +session, page: ix.p, live: ix.l, bills: p.bills, alias: p.alias };
  const lead = !p.bills[num] && p.alias[num];
  if (!lead || p.bills[lead]) return out;
  const q = await piece(pieceOf(lead, n));
  if (!q) return wholeStatus(st, session);
  return { ...out, bills: q.bills[lead] ? { [lead]: q.bills[lead] } : {} };
}
// A status row's parts by name. label: the status words, as the bill's state page words them (BillFacts.words(), run by
// the build); news: the latest day with news (an action that isn't paperwork; the row leaves it out when it's the last
// action's day, and writes "-" when there's none); flags: see build_data.py's write_status(); into: the omnibus bill its
// contents are now in, whose own row places it on /your-bills/ (onelist.js).
function rowOf(r) {
  // (action: the latest news in the state page's own words, billfacts.js's latestNews(), run by the build.)
  // (party: the sponsors' party, build_data.py's sponsor_class(), "D", "R", "B"; status files from before 2026-12-06 have none.)
  // (odds: the step's odds as the opened bill says them, billfacts.js's oddsLine() run by the build; 2026-12-08.)
  // (sp: the sponsors, [[name, party letter, their page in the state's folder or ""]], build_data.py's status_sponsors();
  // the line under the title, 2026-12-09.)
  const [full, title, stage, last, action, comm, kind, deliv, meets, flags, later, label, news, other, into, party, odds, sp] = r;
  return { full, title, stage, last, action, comm, kind, deliv, meets: meets || [], flags: flags || "", later: Array.isArray(later) ? later : null,
    label: label || "", news: news === "-" ? "" : news || last || "", other: other || "", into: into || "", party: party || "", odds: odds || "",
    sp: Array.isArray(sp) ? sp : [] };
}
const fmtDay = (d) => (d ? new Date(`${d}T12:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "");
// Finding a bill by number or words, in search/<st>.json (search_site.py): the front page's "Find a bill" and the list
// editor's search share these.
const BillSearch = (() => {
  const fold = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const STOP = new Set("a an the of to and or for in on by with at from as is be into its it this that act bill relating relates concerning regarding".split(" "));
  // Two-letter codes that are also everyday words count as a state only when typed in capitals ("IN", "OR").
  const WORDY = new Set(["in", "or", "me", "hi", "ok", "de", "la", "pa", "ma", "co", "al", "id", "oh", "us", "ga", "mo", "ne", "nd", "md"]);
  // A bill number split into its letters and its number without leading zeros or the amendment letter ("S1234A" -> S, 1234).
  // (Also Nebraska's "LR5CA", two letters after the number, and Michigan's lettered joint resolutions, "HJRA" -> HJR, A:
  // 2026-12-15, the site check's search found neither.)
  const numParts = (n) => {
    const s = String(n).toUpperCase().replace(/[^A-Z0-9]/g, "");
    const m = s.match(/^([A-Z]*?)0*(\d+)(?:[A-Z]{1,2})?$/) || s.match(/^([HS]JR)([A-Z]{1,2})$/);
    return m ? [m[1], m[2]] : null;
  };
  const stem = (w) => (w.length > 4 && w.endsWith("s") && !w.endsWith("ss") ? w.slice(0, -1) : w);
  // A search file's bill row made searchable: its title folded (low) and its numbers' parts (np).
  // Short forms people search by, for the long forms titles spell out ("tompkins ida" finds "Tompkins county industrial
  // development agency", 2026-12-15): the same list as the bill pages' and the state search's (test/check.sh).
  const SHORT_FORMS = [
    [/industrial development agenc(?:y|ies)/i, "IDA"], [/metropolitan transportation authority/i, "MTA"],
    [/state university of new york/i, "SUNY"], [/city university of new york/i, "CUNY"],
    [/new york city housing authority/i, "NYCHA"], [/long island power authority/i, "LIPA"],
    [/energy research and development authority/i, "NYSERDA"], [/department of environmental conservation/i, "DEC"],
    [/department of motor vehicles/i, "DMV"], [/emergency medical services?/i, "EMS"],
    [/driving while intoxicated/i, "DWI"], [/driving under the influence/i, "DUI"],
    [/payments? in lieu of tax(?:es|ation)?/i, "PILOT"], [/local development corporations?/i, "LDC"],
    [/supplemental nutrition assistance program/i, "SNAP"], [/temporary assistance for needy families/i, "TANF"],
    [/individualized education (?:program|plan)s?/i, "IEP"], [/electric vehicles?/i, "EV"],
    [/artificial intelligence/i, "AI"], [/per- ?and polyfluoroalkyl substances/i, "PFAS"],
    [/automated external defibrillators?/i, "AED"], [/pharmacy benefits? managers?/i, "PBM"],
    [/accessory dwelling units?/i, "ADU"], [/earned income tax credit/i, "EITC"],
    [/children's health insurance program/i, "CHIP"], [/limited liability compan(?:y|ies)/i, "LLC"],
    [/department of natural resources/i, "DNR"],
  ];
  // The same per state (2026-12-16): its agencies' own short forms ("TxDOT", "CalPERS", "PennDOT"), after the list above;
  // the three copies must match (test/check.sh).
  const STATE_SHORT_FORMS = {
    ak: [[/department of transportation and public facilities/i, "DOT&PF"]], al: [[/department of transportation/i, "ALDOT"]],
    ar: [[/department of transportation/i, "ARDOT"]], az: [[/department of transportation/i, "ADOT"], [/corporation commission/i, "ACC"]],
    ca: [[/department of transportation/i, "Caltrans"], [/public employees'? retirement system/i, "CalPERS"],
      [/state teachers'? retirement system/i, "CalSTRS"], [/air resources board/i, "CARB"], [/public utilities commission/i, "CPUC"],
      [/environmental quality act/i, "CEQA"], [/department of forestry and fire protection/i, "CAL FIRE"]],
    co: [[/department of transportation/i, "CDOT"], [/public utilities commission/i, "PUC"]],
    ct: [[/department of transportation/i, "CTDOT"], [/department of energy and environmental protection/i, "DEEP"]],
    de: [[/department of transportation/i, "DelDOT"], [/department of natural resources and environmental control/i, "DNREC"]],
    fl: [[/department of transportation/i, "FDOT"], [/department of children and famil(?:y|ies)/i, "DCF"],
      [/department of environmental protection/i, "DEP"]],
    ga: [[/department of transportation/i, "GDOT"]], hi: [[/department of transportation/i, "HDOT"]],
    ia: [[/department of transportation/i, "Iowa DOT"]], id: [[/transportation department|department of transportation/i, "ITD"]],
    il: [[/department of transportation/i, "IDOT"], [/chicago transit authority/i, "CTA"], [/regional transportation authority/i, "RTA"]],
    in: [[/department of transportation/i, "INDOT"]], ks: [[/department of transportation/i, "KDOT"]],
    ky: [[/transportation cabinet/i, "KYTC"]], la: [[/department of transportation and development/i, "DOTD"]],
    ma: [[/department of transportation/i, "MassDOT"], [/massachusetts bay transportation authority/i, "MBTA"]],
    md: [[/department of transportation/i, "MDOT"]], me: [[/department of transportation/i, "MaineDOT"]],
    mi: [[/department of transportation/i, "MDOT"], [/department of environment, great lakes,? and energy/i, "EGLE"]],
    mn: [[/department of transportation/i, "MnDOT"]], mo: [[/department of transportation/i, "MoDOT"]],
    ms: [[/department of transportation/i, "MDOT"]], mt: [[/department of transportation/i, "MDT"]],
    nc: [[/department of transportation/i, "NCDOT"]], nd: [[/department of transportation/i, "NDDOT"]],
    ne: [[/department of transportation/i, "NDOT"]], nh: [[/department of transportation/i, "NHDOT"]],
    nj: [[/department of transportation/i, "NJDOT"], [/department of environmental protection/i, "DEP"], [/board of public utilities/i, "BPU"],
      [/economic development authority/i, "EDA"]],
    nm: [[/department of transportation/i, "NMDOT"]], nv: [[/department of transportation/i, "NDOT"]],
    ny: [[/department of transportation/i, "NYSDOT"], [/public service commission/i, "PSC"],
      [/office of children and family services/i, "OCFS"], [/environmental quality review/i, "SEQRA"]],
    oh: [[/department of transportation/i, "ODOT"], [/public utilities commission/i, "PUCO"]],
    ok: [[/department of transportation/i, "ODOT"]], or: [[/department of transportation/i, "ODOT"]],
    pa: [[/department of transportation/i, "PennDOT"], [/state system of higher education/i, "PASSHE"],
      [/public utility commission/i, "PUC"], [/department of environmental protection/i, "DEP"]],
    ri: [[/department of transportation/i, "RIDOT"]], sc: [[/department of transportation/i, "SCDOT"]],
    sd: [[/department of transportation/i, "SDDOT"]], tn: [[/department of transportation/i, "TDOT"]],
    tx: [[/department of transportation/i, "TxDOT"], [/commission on environmental quality/i, "TCEQ"],
      [/electric reliability council/i, "ERCOT"], [/education agency/i, "TEA"], [/health and human services commission/i, "HHSC"],
      [/department of criminal justice/i, "TDCJ"]],
    ut: [[/department of transportation/i, "UDOT"]], va: [[/department of transportation/i, "VDOT"], [/state corporation commission/i, "SCC"]],
    vt: [[/agency of transportation/i, "VTrans"]], wa: [[/department of transportation/i, "WSDOT"],
      [/utilities and transportation commission/i, "UTC"]],
    wi: [[/department of transportation/i, "WisDOT"]], wv: [[/division of highways/i, "WVDOH"]], wy: [[/department of transportation/i, "WYDOT"]],
  };
  // (A federal agency's name isn't the state's: "U.S. Department of Transportation".)
  const notFederal = (text, i) => !/(?:U\.\s?S\.|United States|federal)\s*$/i.test(text.slice(Math.max(0, i - 16), i));
  const shortsFor = (st) => [...SHORT_FORMS, ...(STATE_SHORT_FORMS[st] || [])];
  // (st: the search file's state, for its own short forms.)
  function prepRow(r, st) {
    const shorts = shortsFor(st).filter(([re]) => re.test(String(r[1] || ""))).map(([, s]) => s.toLowerCase()).join(" ");
    r.low = " " + fold(String(r[1] || "")).replace(/[^a-z0-9]+/g, " ") + " " + (shorts ? shorts + " " : "");
    r.np = [r[0], ...(Array.isArray(r[4]) ? r[4] : [])].map((n) => [n, numParts(n)]).filter((x) => x[1]);
    return r;
  }
  // Bill numbers in text: letters (dots and spaces allowed) followed by digits, or digits alone. [numbers, the rest].
  function numbersIn(text) {
    const nums = [];
    let rest = text.replace(/\b((?:[A-Za-z]\.?\s?){0,6}?)\s*(\d{1,5}[A-Za-z]{0,2})\b/g, (all, letters, digits) => {
      const p = numParts(letters.replace(/[.\s]/g, "") + digits);
      if (p) nums.push(p);
      return " ";
    });
    // (Michigan's lettered joint resolutions: "HJR A", "SJRB".)
    rest = rest.replace(/\b([HhSs][Jj][Rr])\s?([A-Za-z]{1,2})\b/g, (all, kind, letter) => { nums.push([kind.toUpperCase(), letter.toUpperCase()]); return " "; });
    return [nums, rest];
  }
  // How well a bill's numbers match: 3 exactly, 2 the same number with letters written another way ("HB" for "H", "LD"
  // for Maine's "HLD"), 1 the number alone (no letters typed). [score, the number that matched].
  function numScore(r, nums) {
    let best = 0, which = null;
    for (const [n, [P, D]] of r.np) for (const [qp, qd] of nums) {
      if (D !== qd) continue;
      const s = !qp ? 1 : P === qp ? 3 : P.replace(/B$/, "") === qp.replace(/B$/, "") || (qp.length >= 2 && P.replace(/X[A-I]$/, "").endsWith(qp)) ? 2 : 0;
      if (s > best) { best = s; which = n; }
    }
    return [best, which];
  }
  return { fold, STOP, WORDY, numParts, stem, prepRow, numbersIn, numScore };
})();
