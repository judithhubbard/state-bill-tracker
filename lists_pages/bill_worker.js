// Each bill's own page (2026-11-24, link previews; 2026-11-28, a real page search engines can index, the owner's choice):
// /<st>/bill/<number> (the bill in the state's main page's session, else the newest other session that has it) and
// /<st>/bill/<session>/<number>. The page shows the bill's number and title, where it is (the state page's own words),
// "What it does", its sponsors and main steps. It is the state's own tracker page (the bill's session's), served at the
// bill's address with the bill open on its own (tracker.html's soloOn(): the same view as /ny/#S7421&share), and with the
// bill's words written into the page for search engines, in the frame the tracker shows while it loads (#frameLoad): no
// extra click (2026-11-28, the owner: a separate page with "Open in the tracker" was one click too many). Until 2026-11-28
// it redirected to /ny/#S7421&share at once, so search engines indexed nothing (they ignore what follows "#"). If the
// state's page can't be read, a small page of its own with the same words and "Open in the tracker" (billPage()).
//
// It's the site's Cloudflare Pages Function in advanced mode: build_site.sh puts this file at the top of the built site as
// _worker.js, with __ROOT__ (the site's address) and __NAMES__ (each folder's name) filled in, and _routes.json sends it
// /*/bill/* (and, since 2026-12-09, the rest of each state's folder but its data: personPage(); every other address is
// served from the files as before, and costs no Function request). It reads the
// site's own files (env.ASSETS, no Function request): the state's data/status.json (its sessions, each with its status
// pieces' hashes "h" and its bill-page pieces' "s"), the bill's status piece (build_data.py's write_status_shards():
// piece FNV-1a(number) % pieces, as lists_pages/status.js's statusOf()) and its bill-page piece (seo_record(): title,
// "What it does", sponsors, steps). Each page is kept in Cloudflare's cache under the state's status.json version, so a
// new publish makes new pages and a page is never older than the site.
const ROOT = __ROOT__;
const NAMES = __NAMES__;
// The shared page script's name(s), so a new script makes new cached pages (tools/bill_worker.py).
const BUILD = __BUILD__;
// The lists Worker's address (state-lists), for shared lists' previews (listPage()).
const LISTS = __LISTS__;
// The visit counter's tag (site_meta.counter(); "" before launch), for the pages made here from nothing: a group's lists,
// /by/<group>, sent no count until 2026-12-30 (the counting audit).
const COUNTER = __COUNTER__;
// (Nebraska's amendments, LR5CA, and Michigan's lettered joint resolutions, HJRA, too: tracker.html's HASH_NUM.)
// ---- The shared part: from here to its end (below), also the stored bill page's script (tools/bill_worker.py), which
// runs it in the browser with a stand-in for env.ASSETS. So nothing here may use what only a Worker has. ----
const NUM = /^\/([a-z]{2,3})\/bill\/(?:(\d{4})\/)?([A-Za-z]{1,7}\d{1,11}[A-Za-z]{0,2}|[A-Za-z]{1,4}JR[A-Za-z])\/?$/;
// (Browsers: a few minutes. Cloudflare's cache: a day, under a key that changes with each publish.)
const CACHE = "public, max-age=300";
const KEEP = "public, max-age=300, s-maxage=86400";

const baseNum = (n) => n.replace(/(\d)[A-Z]$/, "$1");
// A long sentence cut at a word, with "…".
const cut = (s, n) => { s = String(s || "").replace(/\s+([.,;:)])/g, "$1").replace(/\s+/g, " ").trim(); if (s.length <= n) return s; s = s.replace(/ ?\([^()]{16,}\)/g, "").replace(/\s+([.,;:])/g, "$1"); if (s.length <= n) return s; const c = s.slice(0, n); const i = c.lastIndexOf(" "); return (i > n * 0.6 ? c.slice(0, i) : c).replace(/[,;:.\s]+$/, "") + "…"; };
function fnv(s) {
  let h = 0x811c9dc5;
  for (const c of new TextEncoder().encode(s)) h = Math.imul(h ^ c, 0x01000193) >>> 0;
  return h;
}
const hash = (num) => fnv(baseNum(num));
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const fmtDay = (d) => {
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || "");
  return m ? `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+m[2] - 1]} ${+m[3]}, ${m[1]}` : "";
};
// 1234 -> "1,234", as toLocaleString("en-US") writes it, without loading the locale data: that cost about 10 ms of CPU
// on an isolate's first request, the free plan's whole allowance (measured 2026-11-29 in workerd).
const commas = (n) => Number.isInteger(n) ? String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",") : n.toLocaleString("en-US");
// "S7421" -> "S 7421" (as the site's other lists write numbers).
// A special session's "HBXC1" is "HB 1 (3rd special session)": billfacts.js's specialOf().
const special = (st, n) => { const m = /^([A-Z]{2,})X([A-I])(\d+)$/.exec(String(n || "")), k = m && m[2].charCodeAt(0) - 64; return m ? `${st === "ms" ? m[1].replace(/^[HS](?=JR$)/, "") : m[1].replace(/^([HS])\1$/, "$1")} ${m[3]} (${k}${{ 1: "st", 2: "nd", 3: "rd" }[k] || "th"} special session)` : ""; };
const spaced = (n) => String(n || "").replace(/^([A-Z]+)(\d)/, "$1 $2");

// The bill named as people search for it (2026-12-05, the owner: "New York S9408 (2025–26)", "U.S. Congress H.R. 2317
// (119th Congress)"): the state's name, the number without its amendment letter (Congress's in its official style), and
// the session as the state's pages write it (status.json's "y", P.session_label(); the year where a state's file is
// older than that).
const US_TYPES = { HR: ["H.R.", "Bill"], S: ["S.", "Bill"], HRES: ["H.Res.", "Resolution"], SRES: ["S.Res.", "Resolution"],
  HJRES: ["H.J.Res.", "Joint resolution"], SJRES: ["S.J.Res.", "Joint resolution"],
  HCONRES: ["H.Con.Res.", "Concurrent resolution"], SCONRES: ["S.Con.Res.", "Concurrent resolution"] };
const usType = (n) => { const m = /^([A-Z]+)(\d+)$/.exec(baseNum(String(n || ""))); return m && US_TYPES[m[1]] ? [US_TYPES[m[1]][0], m[2], US_TYPES[m[1]][1]] : null; };
// (The cities' numbers as their tracker shows them, billfacts.js's numText(): New York City's "Int 124", Chicago's
// "O2023-0005270".)
const cityNum = (st, n) => (st === "nyc" ? n.replace(/^INT(\d)/, "Int $1") : st === "chi" ? n.replace(/^O(\d{4})(\d+)$/, "O$1-$2") : st === "sea" ? n.replace(/^CB(\d)/, "CB $1") : st === "mke" ? n.replace(/^F(\d)/, "File $1") : n);
const billName = (st, n) => { const u = st === "us" && usType(n); return u ? `${u[0]} ${u[1]}` : special(st, n) || cityNum(st, baseNum(String(n || ""))); };
const placeOf = (st, name) => (st === "us" ? "U.S. Congress" : name);
const ordinal = (n) => `${n}${n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"}`;
const spanOf = (st, bill) => (st === "us" ? `${ordinal(Math.floor((+bill.session - 1789) / 2) + 1)} Congress` : String(bill.one.y || bill.session));
// The title without the words that start most of them ("Relates to a prohibition on chatbot toys" -> "Prohibition on
// chatbot toys"), for the page's <title> only.
const plainTitle = (t) => {
  const s = String(t || "").trim().replace(/\.$/, "");
  const r = s.replace(/^(?:an act |a bill )?(?:relat(?:es|ing) to|concerning|regarding|in relation to)\s+(?:the |an? )?/i, "")
    .replace(/^an? (?:joint |concurrent )?resolution\s+/i, "");
  return r.length >= 12 && r !== s ? r[0].toUpperCase() + r.slice(1) : s;
};
// The title cut to fit about 105 characters with the bill's number (a name only a little longer is kept whole). The
// site's name isn't added (2026-12-10): Google shows it above, and previews have og:site_name.
const fitTitle = (t, head) => { const room = Math.max(65, 100 - head.length); return t.length <= room + 12 ? t : cut(t, room); };
// The first sentence of "What it does", for the description, and the next while there's room ("Amends the Gasoline
// Storage Act." says little alone). A period after an initial or an abbreviation ("the La. ...", "Janet L. ...", "U.S.")
// doesn't end one.
const ABBR = /(?:^|[\s(])(?:[A-Z]|[A-Z]\.[A-Z]|La|No|Nos|St|Sec|Secs|Dr|Mr|Mrs|Ms|Jr|Sr|Inc|Co|Corp|vs?|Art|Ch|Dept|Gov|Sen|Rep|Stat|Rev|Pub|Res|et al|etc|i\.e|e\.g|Jan|Feb|Aug|Sept|Oct|Nov|Dec)\.$/;
const firstSentence = (w, room = 170) => {
  const s = plainWhat(w), ends = [];
  for (const m of s.matchAll(/[.;](?=\s+[A-Z(“"]|\s*$)/g)) {
    const at = m.index + 1;
    if (at >= 30 && !(m[0] === "." && ABBR.test(s.slice(0, at)))) ends.push(at);
  }
  if (!ends.length) return s;
  let k = 0;
  while (k + 1 < ends.length && ends[k] < 100 && ends[k + 1] <= room) k++;
  return s.slice(0, ends[k]).replace(/;$/, ".");
};
// Its opening words that say nothing (2026-12-10): "H.B. 33 includes the following notable provisions: —" (Texas),
// "A BILL FOR AN ACT to amend the Indiana Code concerning education", "AN ACT to amend Tennessee Code Annotated, Title 39,
// relative to road rage", "AN ACT relating to elections; ...".
const plainWhat = (w) => {
  let s = String(w || "").replace(/^[\s•\-–—]+/, "").trim();
  s = s.replace(/^(?:(?:the |this )?(?:bill|act)|[HS]\.?\s?[BJ]\.?(?:\s?R\.?)?\s?\d+) (?:includes|contains|makes) the following [^:.]{0,60}:\s*[•\-–—\s]*/i, "");
  s = s.replace(/^(?:an act|a bill for an act|a bill) to amend (?:the Indiana Code|Tennessee Code Annotated,[^;]{0,160}?,?) (?:concerning|relative to) /i, "Relating to ");
  s = s.replace(/^(?:an act|a bill for an act|a bill),? (?=(?:relating|relative|concerning|providing|regarding|making|generally|establishing|creating)\b|to\b)/i, "");
  return s ? s[0].toUpperCase() + s.slice(1) : s;
};
// The day of a bill's latest action as the page says it: its latest news (the status row's 13th column, a day when it
// isn't the last action's: billfacts.js's newsDay(), not paperwork or a change of sponsors), else its last action's day
// (2026-12-06: Congress's HR 1849 of 2025 said "last action Feb 4, 2026", the day a new first sponsor was named).
const actionDay = (row) => (row[12] && row[12] !== "-" ? row[12] : row[3]);
// Short forms people search by, added after the long form a title spells out when the title doesn't already use them
// ("Tompkins county industrial development agency (IDA)": 2026-12-15, the owner searched "Tompkins County IDA bill").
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
const withShort = (s, st) => {
  let out = String(s || "");
  for (const [re, short] of shortsFor(st)) {
    if (new RegExp(`\\b${short.replace("&", "\\&")}\\b`).test(out)) continue;
    out = out.replace(re, (m, i, all) => (all.slice(i + m.length).startsWith(" (") || !notFederal(all, i) ? m : `${m} (${short})`));
  }
  return out;
};
// The bill's names, title and description for its page (bill page and fallback alike).
function naming(st, name, bill, det) {
  const [full, short, , , news, , , , , , , label, , other] = bill.row, last = actionDay(bill.row);
  const title = withShort((det && det[0]) || short, st);
  const lead = `${placeOf(st, name)} ${billName(st, full)}`;
  const head = `${lead} (${spanOf(st, bill)})`;
  const twin = other ? (st === "us" ? billName(st, other) : other) : "";
  // (The page's title, what Google shows: a short label first, "NY A2889 (2017–18)", "U.S. H.R. 10835 (2025–26)", so the
  // bill's own name fits in the 60 or so characters Google shows; the page's heading keeps the long one. 2026-12-16, the
  // owner: "U.S. Congress H.R. 10835 (119th Congress): Advanced ..." left one word of the name.)
  const bn = billName(st, full), sp = / \((\d\w+ special session)\)$/.exec(bn);
  const tag = `${st === "us" ? "U.S." : st === "chi" ? "Chicago" : st === "sea" ? "Seattle" : st === "mke" ? "Milwaukee" : st.toUpperCase()} ${sp ? bn.slice(0, sp.index) : bn} (${bill.one.y || bill.session}${sp ? `, ${sp[1]}` : ""})`;
  const pageTitle = `${tag}: ${fitTitle(plainTitle(title), tag)}`;
  const where = String(label || news || "").replace(/\.$/, "");
  const what = det && det[1] ? withShort(firstSentence(String(det[1]).split("\n")[0]), st) : "";
  // ("Status: Became law (last action Dec 14, 2026).": the word people search with, 2026-12-15, the owner.)
  const desc = `Status: ${where || "In the legislature"}${last ? ` (last action ${fmtDay(last)})` : ""}.${twin ? ` Also ${twin}.` : ""} `
    // (No summary: the whole title, which the page's title may have cut.)
    + (what ? cut(what, 170) : `${title ? `${cut(String(title).trim().replace(/\.$/, ""), 130).replace(/([^…])$/, "$1.")} ` : ""}See where it is and who decides next.`);
  return { lead, head, twin, title, pageTitle, desc };
}

// schema.org's Legislation for the bill (2026-12-05; Google shows nothing special for it, so it says only what the record
// shows): its number and title, the state, its status words, its dates (legislationDate only once it's law: the day it
// became law), its prime sponsors, "What it does" and the legislature's own page for it (sameAs: build_data.py's
// write_status(), the profile's billUrl).
function legislation({ st, name, bill, det, canon, n }) {
  const [full, , stage, last, , , kind] = bill.row;
  const steps = (det && det[4]) || [];
  const intro = (steps.find((x) => x[1] === "Introduced") || [])[0] || "";
  const law = stage === 5 ? (steps.filter((x) => /^Became law/.test(x[1])).pop() || [])[0] || "" : "";
  const u = st === "us" && usType(full);
  const what = det && det[1] ? String(det[1]).split("\n")[0] : "";
  return { "@context": "https://schema.org", "@type": "Legislation", "@id": canon, url: canon,
    name: n.title, alternateName: [n.lead, ...(n.twin ? [`${placeOf(st, name)} ${n.twin}`] : [])],
    legislationIdentifier: billName(st, full),
    legislationType: kind === "const" ? "Constitutional amendment" : u ? u[2] : "Bill",
    legislationJurisdiction: st === "us" ? { "@type": "Country", name: "United States" }
      : { "@type": st === "dc" ? "AdministrativeArea" : "State", name },
    ...(bill.row[11] || bill.row[4] ? { creativeWorkStatus: String(bill.row[11] || bill.row[4]) } : {}),
    ...(intro ? { dateCreated: intro } : {}), ...(law ? { legislationDate: law } : {}),
    ...(last ? { legislationDateVersion: last, dateModified: last } : {}),
    ...(det && det[2] && det[2].length ? { sponsor: det[2].map((p) => ({ "@type": "Person", name: p })) } : {}),
    ...(what ? { abstract: cut(what, 500) } : {}),
    ...(det && det[5] ? { sameAs: det[5] } : {}),
    inLanguage: "en" };
}

// The bill's place in the site (State Bill Tracker > the state > the bill), which search results show as breadcrumbs
// (2026-12-14), beside its Legislation record, as one graph.
function withCrumbs(ld, st, name) {
  const { "@context": ctx, ...item } = ld;
  const home = new URL(ld.url).origin + "/";
  return { "@context": ctx, "@graph": [item, { "@type": "BreadcrumbList", itemListElement: [
    { "@type": "ListItem", position: 1, name: "State Bill Tracker", item: home },
    { "@type": "ListItem", position: 2, name, item: `${home}${st}/` },
    { "@type": "ListItem", position: 3, name: ld.legislationIdentifier, item: ld.url }] }] };
}

async function json(env, origin, path) {
  const r = await env.ASSETS.fetch(new Request(origin + path));
  return r.ok ? r.json() : null;
}

// {session, one (the session's status.json entry), row, num} for a bill, or null: the session asked for, else the state's
// main page's session, then the others, newest first.
async function find(env, origin, st, ix, session, num) {
  const order = session ? [session] : [
    ...Object.keys(ix).filter((s) => ix[s].p === "./"),
    ...Object.keys(ix).filter((s) => ix[s].p !== "./").sort().reverse()];
  for (const s of order) {
    const one = ix[s];
    if (!one || !one.h) continue;
    const n = one.h.length / 8;
    const piece = (k) => json(env, origin, `/${st}/data/v/${s}.${one.h.slice(8 * k, 8 * k + 8)}.t${k}.json`);
    let p = await piece(hash(num) % n);
    if (!p) continue;
    const lead = p.bills[num] ? num : p.alias && p.alias[num];
    if (!lead) continue;
    if (!p.bills[lead]) p = await piece(hash(lead) % n);
    if (p && p.bills[lead]) return { session: s, one, row: p.bills[lead], num: lead };
  }
  return null;
}

// The bill page's record (build_data.py's seo_record()): [full title or "", "What it does", prime sponsors, co-sponsors'
// count, [[day, step]]], or null.
async function details(env, origin, st, bill) {
  const s = bill.one.s;
  if (!s) return null;
  const m = s.length / 8, k = hash(bill.num) % m;
  const p = await json(env, origin, `/${st}/data/v/${bill.session}.${s.slice(8 * k, 8 * k + 8)}.p${k}.json`);
  return (p && p[bill.num]) || null;
}

const STYLE = `:root { --ink: #132a2e; --ink2: #46575c; --bg: #f5f7f8; --sheet: #fff; --rule: #dbe3e5; --navy: #00777e; --on: #fff; color-scheme: light dark; }
@media (prefers-color-scheme: dark) { :root { --ink: #e4eded; --ink2: #a2b3b5; --bg: #0f1515; --sheet: #172020; --rule: #2a3637; --navy: #4cc3be; --on: #0f1515; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 760px; margin: 0 auto; padding: 22px max(18px, env(safe-area-inset-left, 0px)) 48px; }
a { color: var(--navy); }
nav { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14.5px; font-weight: 600; }
nav a { text-decoration: none; }
nav a:hover { text-decoration: underline; }
.where { margin: 26px 0 4px; font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--ink2); }
h1 { margin: 0 0 10px; font-size: 27px; line-height: 1.25; }
h1 .num { display: block; font: 700 15px/1.4 ui-monospace, "SF Mono", Menlo, monospace; color: var(--ink2); margin-bottom: 4px; }
.status { margin: 0 0 18px; color: var(--ink2); }
.status b { color: var(--ink); }
.btn { display: inline-block; padding: 10px 18px; border-radius: 8px; background: var(--navy); color: var(--on); font-weight: 700; text-decoration: none; }
.btn:hover { filter: brightness(1.08); }
.btnline { margin: 0 0 8px; }
.btnwhy { margin: 0 0 26px; font-size: 14.5px; color: var(--ink2); }
section { border-top: 1px solid var(--rule); padding: 14px 0 4px; }
h2 { margin: 0 0 8px; font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ink2); }
section p { margin: 0 0 10px; }
ol { list-style: none; padding: 0; margin: 0 0 10px; }
ol li { display: grid; grid-template-columns: 8.5em minmax(0, 1fr); gap: 12px; padding: 3px 0; }
ol time { color: var(--ink2); font-variant-numeric: tabular-nums; }
.issue { background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; padding: 10px 14px; margin: 0 0 18px; }
footer { margin-top: 30px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 14px; color: var(--ink2); }
@media (max-width: 480px) { h1 { font-size: 23px; } ol li { grid-template-columns: 7.2em minmax(0, 1fr); } }`;

function head({ title, desc, url, canonical = "", image, name, robots = "" }) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
${robots}<link rel="canonical" href="${esc(canonical || url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="State Bill Tracker">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${esc(url)}">
${image ? `<meta property="og:image" content="${esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${esc(name)} · State Bill Tracker">
<meta name="twitter:image" content="${esc(image)}">
` : ""}<meta name="twitter:card" content="${image ? "summary_large_image" : "summary"}">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}">
<link rel="icon" href="/favicon.ico" sizes="any">
<style>${STYLE}</style>
</head>
<body>
<div class="wrap">
<nav aria-label="Site"><a href="/">&larr; State Bill Tracker</a><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></nav>`;
}

// "Coming up" (2026-12-16, the owner): the bill's committee meetings and floor days still to come, from its record's
// seventh item (build_data.py's status_inputs(): [[when, committee, kind, note]]), worded as the tracker words them
// (tracker.html's meetHead(), floorWords()): "Hearing: Senate Finance Committee", "Markup (committee vote): ...", "On the
// agenda: ...", "House floor vote", "On the House calendar" (a calendar listing bills that can come up that day: its days
// run together as one line, "Dec 16 – Dec 18"). "Still to come": from today in Hawaii's time, so no state's day is cut
// short. (A Worker has no time zones: the day and time are read from the text as the legislature wrote them.)
const WEEKDAY = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const today = () => new Date(Date.now() - 10 * 3600e3).toISOString().slice(0, 10);
const meetDay = (w, day = true) => {
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(w || "");
  return m ? `${day ? `${WEEKDAY[new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay()]}, ` : ""}${MONTH[+m[2] - 1]} ${+m[3]}` : "";
};
const meetTime = (w, st) => {
  const m = /T(\d\d):(\d\d)/.exec(w || "");
  return m && m[1] + m[2] !== "0000" ? `${+m[1] % 12 || 12}:${m[2]} ${+m[1] < 12 ? "AM" : "PM"}${st === "us" ? " ET" : ""}` : "";
};
function comingUp(st, det) {
  const from = today();
  const list = ((det && det[6]) || []).filter((x) => Array.isArray(x) && String(x[0]).slice(0, 10) >= from);
  const out = [];
  for (const [when, comm, kind, note] of list) {
    let words;
    if (kind === "floor") {
      const house = String(comm).replace(/ floor$/i, "");
      words = note === "listed" ? `On the ${house} calendar` : /^(Legislature|Council)$/.test(house) ? "Floor vote" : `${house} floor vote`;
      const prev = out.find((x) => x.listed && x.words === words);
      if (note === "listed" && prev) { prev.last = when; continue; }
      out.push({ when, words, listed: note === "listed" });
      continue;
    }
    const head = { markup: "Markup (committee vote)", hearing: "Hearing" }[kind] || "On the agenda";
    words = `${head}: ${/committee\b/i.test(comm) ? comm : `${comm} Committee`}`;
    out.push({ when, words });
  }
  if (!out.length) return "";
  return `<section><h2>Coming up</h2><ol>${out.slice(0, 6).map((x) => {
    const day = x.last && x.last.slice(0, 10) !== x.when.slice(0, 10)
      ? `${meetDay(x.when, false)}–${x.last.slice(5, 7) === x.when.slice(5, 7) ? +x.last.slice(8, 10) : meetDay(x.last, false)}` : meetDay(x.when);
    const time = x.last ? "" : meetTime(x.when, st);
    return `<li><time datetime="${esc(x.when.slice(0, 10))}">${esc(day)}</time><span>${esc(x.words)}${time ? `, ${esc(time)}` : ""}</span></li>`;
  }).join("")}</ol></section>`;
}

// The bill's words: the block with where it is and its title, and the sections. Shared by the tracker page's frame.
function billParts({ st, name, bill, det }) {
  const [full, short, , , news, , , , , , , label, , other] = bill.row, last = actionDay(bill.row);
  const title = (det && det[0]) || short;
  const what = det && det[1] ? det[1].split("\n").map((p) => `<p>${esc(p)}</p>`).join("") : "";
  const spons = det && det[2] && det[2].length ? det[2] : [];
  const cos = (det && det[3]) || 0;
  const steps = (det && det[4]) || [];
  const nums = [full, other].filter(Boolean).map(spaced).join(" / ");
  const where = label || news || "";
  // (Each sponsor with a page here is a link to it: the status row's sponsors, [[name, party, "kelles/"], ...] (build_data.py's
  // status_sponsors()). 2026-12-21, the owner: Search Console found legislators' pages only in the sitemap, "Referring
  // page: None detected", and left them "Discovered - currently not indexed".)
  const pages = new Map((Array.isArray(bill.row[17]) ? bill.row[17] : []).filter((x) => Array.isArray(x) && x[2]).map((x) => [x[0], x[2]]));
  const sponsName = (p) => (pages.get(p) && /^[a-z0-9-]+\/$/.test(pages.get(p)) ? `<a href="/${st}/${pages.get(p)}">${esc(p)}</a>` : esc(p));
  // (No second period after a name ending in one, "John Zaccaro Jr.": 2026-12-28.)
  const sponsBody = spons.length ? `${spons.map(sponsName).join(", ")}${cos > 0 ? `, with ${commas(cos)} co-sponsor${cos === 1 ? "" : "s"}` : ""}` : "";
  const sponsLine = sponsBody && sponsBody + (/\.(<\/a>)?$/.test(sponsBody) ? "" : ".");
  // (The heading names the bill as the page's title does: "New York S9408 (2025–26) · also A11144B".)
  const n = naming(st, name, bill, det);
  const top = `<p class="where"><a href="/${st}/" style="color: inherit; text-decoration: none">${esc(placeOf(st, name))}</a></p>
<h1><span class="num">${esc(n.head)}${n.twin ? ` · also ${esc(n.twin)}` : ""}</span>${esc(title)}</h1>
<p class="status">${where ? `<b>${esc(where)}</b>` : ""}${last ? `${where ? " · " : ""}last action ${esc(fmtDay(last))}` : ""}</p>`;
  const rest = `${comingUp(st, det)}
${what ? `<section><h2>What it does</h2>${what}</section>` : ""}
${sponsLine ? `<section><h2>Sponsors</h2><p>${sponsLine}</p></section>` : ""}
${steps.length ? `<section><h2>Steps so far</h2><ol>${steps.map(([d, t]) => `<li><time datetime="${esc(d)}">${esc(fmtDay(d))}</time><span>${esc(t)}</span></li>`).join("")}</ol></section>` : ""}`;
  return { top, rest, title, nums, what: det && det[1] ? String(det[1]).split("\n")[0] : "", steps };
}

// The bill's words in the tracker page's loading frame (tracker.html's #frameLoad, shown until the page is ready; then the
// tracker's own view of the bill takes its place), in the page's own colors.
const FRAME_STYLE = `.frameload .ssr { color: var(--ink); max-width: 760px; font-size: 16px; line-height: 1.55; }
.ssr .where { margin: 0 0 4px; font-size: 12.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-2); }
.ssr h1 { margin: 0 0 8px; font-size: 24px; line-height: 1.25; }
.ssr h1 .num { display: block; font: 700 14px/1.4 ui-monospace, "SF Mono", Menlo, monospace; color: var(--ink-2); margin-bottom: 4px; }
.ssr .status { margin: 0 0 14px; color: var(--ink-2); }
.ssr .status b { color: var(--ink); }
.ssr section { border-top: 1px solid var(--rule); padding: 10px 0 2px; }
.ssr h2 { margin: 0 0 6px; font-size: 12.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-2); }
.ssr section p { margin: 0 0 8px; }
.ssr ol { list-style: none; padding: 0; margin: 0 0 8px; }
.ssr ol li { display: grid; grid-template-columns: 8.5em minmax(0, 1fr); gap: 12px; padding: 2px 0; }
.ssr ol time { color: var(--ink-2); font-variant-numeric: tabular-nums; }
.ssr .issue { border: 1px solid var(--rule); border-radius: 8px; padding: 8px 12px; margin: 0 0 14px; }
.ssr .loadnote { margin: 0 0 16px; font-size: 14px; color: var(--ink-2); }
@media (max-width: 480px) { .ssr h1 { font-size: 21px; } .ssr ol li { grid-template-columns: 7.2em minmax(0, 1fr); } }`;

// ---- The end of the shared part. ----

// The state's tracker page for the bill: its session's page (the index, or 2023.html), from the site's own files, with the
// bill's title, description, canonical address and preview tags in its head, schema.org's Legislation, the page opened on
// the bill on its own (html.solo, and "#S7421&share" set before the tracker's script reads the address; the tracker then
// shows /ny/bill/S7421 again: soloAddress()), a <base> so its files load from /ny/, and the bill's words in its loading
// frame. Null when the page can't be read.
async function trackerPage(env, origin, { st, name, bill, det, issue, issueLine, canon, title: ogTitle, desc }) {
  const p = bill.one.p === "./" ? "" : bill.one.p.replace(/\.html$/, "");
  let res = await env.ASSETS.fetch(new Request(`${origin}/${st}/${p}`));
  const loc = res.headers.get("location");
  if (res.status >= 300 && res.status < 400 && loc) res = await env.ASSETS.fetch(new Request(new URL(loc, `${origin}/${st}/`).href));
  if (!res.ok || !/text\/html/.test(res.headers.get("content-type") || "")) return null;
  const parts = billParts({ st, name, bill, det });
  const self = canon.replace(/\?.*$/, "");  // (canonical: the bill's own address, without ?issue=)
  const ld = withCrumbs(legislation({ st, name, bill, det, canon: self, n: naming(st, name, bill, det) }), st, name);
  const want = `#${bill.num}&share${issue ? `&issue=${issue}` : ""}`;
  const early = `<base href="/${st}/"><script>if(!location.hash)try{history.replaceState(null,"",location.pathname+location.search+${JSON.stringify(want)})}catch(e){}</script>`;
  const frame = `<article class="ssr">${parts.top}\n${issueLine}<p class="loadnote">Opening it in the tracker&hellip;</p>${parts.rest}</article>`;
  let canonSeen = false;
  const set = (attr, v) => ({ element(e) { e.setAttribute(attr, v); } });
  const gone = { element(e) { e.remove(); } };
  return new HTMLRewriter()
    // (data-bill-page: the tracker keeps this page's title, tracker.html's start.)
    .on("html", { element(e) { e.setAttribute("class", `${e.getAttribute("class") || ""} solo`.trim()); e.setAttribute("data-bill-page", ""); } })
    // (The bill's title is the page's one main heading: the site's name above it a div that looks the same, as on a
    // legislator's page; Bing's scan, 2027-01-01.)
    .on(".mast h1", { element(e) { e.tagName = "div"; e.setAttribute("class", "h1"); } })
    .on("head", { element(e) {
      e.prepend(early, { html: true });
      e.onEndTag((end) => {
        end.before(`${canonSeen ? "" : `<link rel="canonical" href="${esc(self)}">`}<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script><style>${FRAME_STYLE}</style>`, { html: true });
      });
    } })
    .on("title", { element(e) { e.setInnerContent(ogTitle); } })
    .on('meta[name="description"]', set("content", desc))
    .on('link[rel="canonical"]', { element(e) { canonSeen = true; e.setAttribute("href", self); } })
    .on('meta[property="og:title"]', set("content", ogTitle))
    .on('meta[property="og:description"]', set("content", desc))
    .on('meta[property="og:url"]', set("content", canon))
    .on('meta[name="twitter:title"]', set("content", ogTitle))
    .on('meta[name="twitter:description"]', set("content", desc))
    // (Bill previews have no picture, a compact card: 2026-11-24, the owner; asked again 2026-12-14 with the state card
    // shown: still no, the picture puts too much space between the post and the bill's name.)
    .on('meta[name="twitter:card"]', set("content", "summary"))
    .on('meta[property^="og:image"]', gone)
    .on('meta[name="twitter:image"]', gone)
    .on("#frameLoad", { element(e) { e.setInnerContent(frame, { html: true }); } })
    .transform(res);
}

// The fallback: a small page of the bill's own, when the state's page can't be read.
function billPage({ st, name, bill, det, issueLine, canon, to, title: ogTitle, desc }) {
  const parts = billParts({ st, name, bill, det });
  const ld = withCrumbs(legislation({ st, name, bill, det, canon: canon.replace(/\?.*$/, ""), n: naming(st, name, bill, det) }), st, name);
  return `${head({ title: ogTitle, desc, url: canon, canonical: canon.replace(/\?.*$/, ""), image: "", name }).replace("</head>", `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>\n</head>`)}
${parts.top}
${issueLine}<p class="btnline"><a class="btn" href="${esc(to)}">Open in the tracker &rsaquo;</a></p>
<script>try{var s=new URLSearchParams(location.search).get("side");if(/^(support|oppose)$/.test(s||""))document.querySelector(".btnline a").href+="&side="+s}catch(e){}</script>
<p class="btnwhy">Follow it, see who decides next, and write to them.</p>
${parts.rest}
<footer><a href="/${st}/">All ${esc(name)} bills</a> · From the legislature's own records, as State Bill Tracker publishes them.</footer>
</div>
</body>
</html>
`;
}

function missingPage({ st, name, raw, image }) {
  return `${head({ title: `${name} bills · State Bill Tracker`, desc: `No ${raw} on file for ${name}: see every bill there.`,
                   url: `${ROOT}${st}/`, image, name, robots: `<meta name="robots" content="noindex">\n` })}
<h1 style="margin-top: 26px">No ${esc(raw)} on file for ${esc(name)}</h1>
<p>It may be from a session this site doesn't cover, or not yet in the records.</p>
<p class="btnline"><a class="btn" href="/${st}/">See every ${esc(name)} bill &rsaquo;</a></p>
</div>
</body>
</html>
`;
}

// An issue's feed for one state (2026-12-01): /issues/<id>/<st>.xml, from the issue's by-state.txt (issues_site.py's
// feeds(): a first line of JSON giving each part's bytes after it, then the channel's head with {{NAME}} and {{ST}} and
// each state's items), so only that state's part is decoded. A state with no bills on the issue yet gets a feed with no
// items (someone can follow it before its first bill); an unknown issue, a 404. (_routes.json sends /issues/*.xml here,
// all but each issue's own feed.xml, a file.)
const FEED = /^\/issues\/([a-z0-9-]{1,40})\/([a-z]{2,3})\.xml$/;
async function stateFeed(env, url, id, st) {
  const r = await env.ASSETS.fetch(new Request(`${url.origin}/issues/${id}/by-state.txt`));
  const raw = r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  const nl = raw ? raw.indexOf(10) : -1;
  let index = null;
  try { index = nl > 0 ? JSON.parse(new TextDecoder().decode(raw.subarray(0, nl))) : null; } catch (e) { index = null; }
  if (!index || !index.head) return new Response("No such feed.\n", { status: 404, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": CACHE } });
  const part = (k) => (index[k] ? new TextDecoder().decode(raw.subarray(nl + 1 + index[k][0], nl + 1 + index[k][1])) : "");
  const body = part("head").replaceAll("{{NAME}}", NAMES[st]).replaceAll("{{ST}}", st) + part(st) + "</channel>\n</rss>\n";
  return new Response(body, { headers: { "content-type": "application/rss+xml; charset=utf-8", "cache-control": "public, max-age=600", "access-control-allow-origin": "*" } });
}

// A shared list's own address, /list/<slug> (2026-12-05, the owner: its link previews show the list, as /list/#<slug>
// can't: what follows "#" never reaches a server). The list page (list/index.html, lists_pages/list.html, which reads the
// slug from the address either way) with the list's title, how many bills and where, and its state's card (one state's
// bills; else the site's card) in its preview tags. The list is read from the lists Worker (its public view; the
// X-Link-Preview header keeps it out of a group list's view count) and kept a few minutes in Cloudflare's cache, as lists
// change. A list that isn't there (or is hidden): the same page, which says so, with status 404 and the site's own tags.
// (_routes.json sends /list/* here; /list/ itself, the old /list/#<slug> links, is passed on to the file.)
const LIST = /^\/list\/([a-z0-9][a-z0-9-]{0,60})\/?$/;
// A group's list by its short name, /by/<group>/<short>, and the group's own page, /by/<group> (2026-12-08, a mock).
const BY_LIST = /^\/by\/([a-z0-9][a-z0-9-]{0,59})\/([a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?)\/?$/;
const BY_GROUP = /^\/by\/([a-z0-9][a-z0-9-]{0,59})\/?$/;
const LIST_CACHE = "public, max-age=300";
// (path: the Worker's address for it, /lists/<slug>, /by/<group>/<short> or /by/<group>.)
async function listData(slug, path = `/lists/${encodeURIComponent(slug)}`) {
  const cache = caches.default;
  const key = new Request(`https://list-preview.invalid${path}`);
  const hit = await cache.match(key).catch(() => null);
  if (hit) return hit.json();
  let r;
  try { r = await fetch(`${LISTS}${path}`, { headers: { "X-Link-Preview": "1" } }); } catch (e) { return { error: true }; }
  const out = r.ok ? await r.json().catch(() => ({ error: true })) : r.status === 404 ? { missing: true } : { error: true };
  if (!out.error) await cache.put(key, new Response(JSON.stringify(out), { headers: { "content-type": "application/json", "cache-control": LIST_CACHE } })).catch(() => {});
  return out;
}
// "New York", "New York and Congress", "New York, Ohio and Texas", "5 states".
function places(sts) {
  const n = sts.map((s) => NAMES[s] || s.toUpperCase());
  if (n.length > 3) return `${sts.length} states`;
  return n.length < 2 ? n.join("") : `${n.slice(0, -1).join(", ")} and ${n[n.length - 1]}`;
}
function listTags(l, slug) {
  const codes = Array.isArray(l.bills) ? l.bills : [];
  const sts = l.state === "all"
    ? [...new Set(codes.map((b) => String(b).replace(/^[-+]/, "").split(":")[0]).filter((s) => /^[a-z]{2,3}$/.test(s)))].sort()
    : [l.state];
  const n = codes.length, title = String(l.title || "").trim() || "A shared list of bills";
  const where = sts.length ? ` in ${places(sts)}` : "";
  const group = String(l.group || "").trim();
  const intro = String(l.intro || "").trim();
  const desc = `${commas(n)} bill${n === 1 ? "" : "s"}${where}${group ? `, from ${group}` : ""}. `
    + (intro ? cut(intro, 180) : "See where each one is and what's next.");
  const one = sts.length === 1 && NAMES[sts[0]] ? sts[0] : "";
  // (A group's list with a short name: its own address, /by/<group>/<short>, in the preview and as the canonical one.)
  return { title, desc, url: l.by ? `${ROOT}${l.by}` : `${ROOT}list/${slug}`, image: one ? `${ROOT}cards/${one}.png` : "", alt: `${one ? NAMES[one] : "Shared list"} · State Bill Tracker` };
}
// (A group's list with a short name, asked for at /list/<slug> or at an earlier short name: forwarded to its address,
// /by/<group>/<short>, with the query kept. A temporary 302 for now (2026-12-08, the owner): a browser keeps a 301 for
// good, and a list's short name can still change or be cleared. The page reads the list's slug from
// <meta name="list-slug">.)
const forward = (url, by) => new Response(null, { status: 302, headers: { location: `/${by}${url.search}`, "cache-control": LIST_CACHE } });
async function listPage(env, url, slug, by = null) {
  const l = by ? await listData("", `/by/${by[0]}/${by[1]}`) : await listData(slug);
  if (l.by && (!by || l.by !== `by/${by[0]}/${by[1]}`)) return forward(url, l.by);
  const page = await env.ASSETS.fetch(new Request(`${url.origin}/list/`));
  if (!page.ok) return page;
  const headers = { "content-type": "text/html; charset=utf-8", "cache-control": l.error ? "no-store" : LIST_CACHE };
  // (The lists Worker unreachable: 503 at a group list's address, so a search engine keeps the page it has.)
  if (l.missing || l.error) return new Response(page.body, { status: l.missing ? 404 : by ? 503 : 200, headers });
  const t = listTags(l, l.slug || slug);
  const set = (v) => ({ element(e) { e.setAttribute("content", v); } });
  let rw = new HTMLRewriter()
    .on("head", { element(e) { e.append(`<meta name="list-slug" content="${esc(l.slug || slug)}">${l.by || l.gslug ? `<link rel="canonical" href="${esc(t.url)}">` : ""}`, { html: true }); } })
    // (A group's list is on its public "Lists by" page: search engines may list it, the owner, 2026-12-10. Any other
    // list, shared by its link alone, keeps list.html's noindex.)
    .on('meta[name="robots"]', { element(e) { if (l.gslug) e.remove(); } })
    .on("h1#title", { element(e) { if (l.gslug) e.setInnerContent(t.title); } })
    .on("title", { element(e) { e.setInnerContent(`${t.title} · State Bill Tracker`); } })
    .on('meta[name="description"]', set(t.desc))
    .on('meta[property="og:title"]', set(t.title))
    .on('meta[property="og:description"]', set(t.desc))
    .on('meta[property="og:url"]', set(t.url))
    .on('meta[name="twitter:title"]', set(t.title))
    .on('meta[name="twitter:description"]', set(t.desc));
  if (t.image) rw = rw.on('meta[property="og:image"]', set(t.image)).on('meta[name="twitter:image"]', set(t.image)).on('meta[property="og:image:alt"]', set(t.alt));
  return rw.transform(new Response(page.body, { status: 200, headers }));
}

// A group's page, /by/<group>: its lists (title, the introduction's first line, how many bills, when it changed), newest
// change first, each linking to its address. From the lists Worker's /by/<group> (its visible lists), kept a few minutes.
async function groupPage(env, url, g) {
  const d = await listData("", `/by/${g}`);
  if (d.error) return new Response("The lists couldn't be loaded just now. Try again in a moment.\n", { status: 503, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" } });
  if (d.missing || !Array.isArray(d.lists)) return env.ASSETS.fetch(new Request(`${url.origin}/404.html`)).then((r) => new Response(r.body, { status: 404, headers: { "content-type": "text/html; charset=utf-8" } }));
  const n = d.lists.length, group = String(d.group || g);
  const title = `Lists by ${group}`;
  const desc = `${n} list${n === 1 ? "" : "s"} of bills from ${group}, on State Bill Tracker.`;
  const rows = d.lists.map((l) => {
    const href = l.by ? `/${l.by}` : `/list/${l.slug}`;
    return `<li><a class="lt" href="${esc(href)}">${esc(l.title || "Untitled list")}</a>`
      + (l.intro ? `<p>${esc(cut(l.intro, 160))}</p>` : "")
      + `<p class="meta">${commas(l.bills)} bill${l.bills === 1 ? "" : "s"}${l.updated ? ` · updated ${esc(fmtDay(l.updated))}` : ""}</p></li>`;
  }).join("\n");
  const html = `${head({ title: `${title} · State Bill Tracker`, desc, url: `${ROOT}by/${g}`, image: "", name: group })
    .replace("</style>", `${GROUP_STYLE}</style>`).replace("</head>", `${COUNTER}</head>`)}
<p class="where">Shared lists</p>
<h1>${esc(title)}</h1>
<ul class="lists">
${rows}
</ul>
<footer>Each list's bills show where they are and what's next. <a href="/your-bills/">Your bills</a> · <a href="/about/">About</a></footer>
</div>
</body>
</html>
`;
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": LIST_CACHE } });
}
// /sitemap-lists.xml (2026-12-10): the groups' pages and their lists, for search engines (tools/sitemap.py names it in
// sitemap.xml). From the lists Worker's /by, kept an hour.
async function listsSitemap() {
  const cache = caches.default, key = new Request(`${ROOT}sitemap-lists.xml`);
  const hit = await cache.match(key).catch(() => null);
  if (hit) return hit;
  let d = null;
  try { const r = await fetch(`${LISTS}/by`, { headers: { "X-Link-Preview": "1" } }); if (r.ok) d = await r.json(); } catch (e) { /* below */ }
  if (!Array.isArray(d?.pages)) return new Response("Try again later.\n", { status: 503, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" } });
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${
    d.pages.map((p) => `<url><loc>${esc(`${ROOT}${p}`)}</loc></url>\n`).join("")}</urlset>\n`;
  const out = new Response(xml, { headers: { "content-type": "application/xml; charset=utf-8", "cache-control": "public, max-age=3600" } });
  await cache.put(key, out.clone()).catch(() => {});
  return out;
}
const GROUP_STYLE = `
.lists { list-style: none; margin: 6px 0 0; padding: 0; }
.lists li { padding: 14px 0; border-top: 1px solid var(--rule); }
.lists li:last-child { border-bottom: 1px solid var(--rule); }
.lists .lt { font-size: 19px; font-weight: 700; text-decoration: none; }
.lists .lt:hover { text-decoration: underline; }
.lists p { margin: 4px 0 0; }
.lists .meta { font-size: 14.5px; color: var(--ink2); }
:root[data-theme="dark"] { --ink: #e4eded; --ink2: #a2b3b5; --bg: #0f1515; --sheet: #172020; --rule: #2a3637; --navy: #4cc3be; --on: #0f1515; }`;

// Legislators' pages, /<st>/<slug>/ (2026-12-09: about 8,240 files, 45% of the site, under Cloudflare Pages' 20,000 a
// deployment). build_data.py writes a state's members' pages (and its "Which Smith?", moved and former members' pages)
// into one file, <st>/data/people.json (person_pages.py), and this puts each page together at its address: byte for byte
// the file it was (the member's name, id and address in the gaps of the state's one page). _routes.json sends each state's
// folder here, but its data, session pages, watchlist and governor's page (tools/bill_worker.py); any other address in
// the folder (/ny/, /ny/2023, a name that isn't a member's) is passed to the files as before. As Pages did for the folders:
// /ny/kelles and /ny/kelles/index.html are forwarded (308) to /ny/kelles/, and /ny/kelles// is the page too. The parsed
// file is kept while its ETag is the same, so a warm isolate reads only the file's headers.
const PERSON = /^\/([a-z]{2,3})\/([a-z0-9][a-z0-9-]*)(\/+|\/index\.html|\/index)?$/;
const PEOPLE = new Map();
async function people(env, origin, st) {
  const r = await env.ASSETS.fetch(new Request(`${origin}/${st}/data/people.json`));
  if (!r.ok) { if (r.body) await r.body.cancel(); return null; }
  const tag = r.headers.get("etag") || "";
  const kept = PEOPLE.get(st);
  if (kept && tag && kept.tag === tag) { if (r.body) await r.body.cancel(); return kept; }
  let data;
  try { data = await r.json(); } catch (e) { return null; }
  PEOPLE.set(st, { tag, data });
  return { tag, data };
}
// The page at the address, from people.json (person_pages.py's page_of()), or null.
function pageOf(data, slug) {
  if (data.x && Object.prototype.hasOwnProperty.call(data.x, slug)) return data.x[slug];
  const e = data.m && Object.prototype.hasOwnProperty.call(data.m, slug) ? data.m[slug] : null;
  if (!e) return null;
  const [vals, pat] = Array.isArray(e) ? [e, data.i] : [e.v, e.i];
  const t = data.t;
  let out = t[0];
  for (let k = 0; k < pat.length; k++) out += vals[pat.charCodeAt(k) - 48] + t[k + 1];
  return out;
}
// Cloudflare's load-time counter (Web Analytics): Pages puts it in the pages it serves from files, not in one put together
// here, so these lost it (2026-12-10). The token is the one in every page's source, not a secret.
const BEACON = `<!-- Cloudflare Pages Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "d1a4606c77ea4b88955b84122d033660"}'></script><!-- Cloudflare Pages Analytics -->`;
function withBeacon(html, host) {
  const at = /^(www\.)?statebilltracker\.org$/.test(host) ? html.lastIndexOf("</body>") : -1;
  return at < 0 ? html : html.slice(0, at) + BEACON + html.slice(at);
}
async function personPage(request, env, url, st, slug, tail) {
  const file = await people(env, url.origin, st);
  const html = file ? pageOf(file.data, slug) : null;
  if (html === null) return env.ASSETS.fetch(request);
  if (!/^\/+$/.test(tail)) return new Response(null, { status: 308, headers: { location: `/${st}/${slug}/${url.search}` } });
  // (The headers Pages gives an HTML file: checked on each visit, with an ETag for a 304. The page is people.json's and
  // the address's alone, so its ETag is made from theirs, not from the page's 40 KB: 0.35 ms less.)
  const headers = { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=0, must-revalidate",
    "access-control-allow-origin": "*", "referrer-policy": "strict-origin-when-cross-origin", "x-content-type-options": "nosniff" };
  if (file.tag) {
    headers.etag = `"${fnv(`${file.tag} ${slug}`).toString(36)}"`;
    if ((request.headers.get("if-none-match") || "").split(/\s*,\s*/).includes(headers.etag)) return new Response(null, { status: 304, headers });
  }
  return new Response(request.method === "HEAD" ? null : withBeacon(html, url.hostname), { headers });
}

// Pages this Function writes may be framed only by the site's own pages (embed.js's frames), as _headers says for the
// files (2026-12-29, the security review: a hostile page framing a list's editor to trick a click).
const FRAME = "frame-ancestors 'self'";
export default {
  async fetch(request, env) {
    const res = await answer(request, env);
    if (!(res.headers.get("content-type") || "").startsWith("text/html") || res.headers.has("content-security-policy")) return res;
    const out = new Response(res.body, res);
    out.headers.set("content-security-policy", FRAME);
    return out;
  },
};
async function answer(request, env) {
  {
    const url = new URL(request.url);
    // (Pages' own address sends what the Function answers to the site's: ClaudeBot and GPTBot read bill pages there,
    // where the stored copies and crawler rules (statebilltracker.org's zone) don't apply, so each was a run of this
    // Function: 513,000 in a day, 2026-12-27. Only that address: preview deployments' (<hash>.statebilltracker.pages.dev)
    // still answer; files the Function doesn't take (data, scripts) are served there as before.)
    // (And its robots.txt asks every crawler to stay off: the redirect alone still cost a run for each request, 46,000 an
    // hour the morning after; ClaudeBot and GPTBot obey robots.txt. Elsewhere the file itself.)
    if (url.pathname === "/robots.txt") {
      if (url.hostname.endsWith(".pages.dev")) return new Response("User-agent: *\nDisallow: /\n", { headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "public, max-age=3600" } });
      return env.ASSETS.fetch(request);
    }
    if (url.hostname === "statebilltracker.pages.dev") {
      return new Response(null, { status: 301, headers: { location: `https://statebilltracker.org${url.pathname}${url.search}`, "cache-control": "public, max-age=86400" } });
    }
    const fm = FEED.exec(url.pathname);
    if (fm) return NAMES[fm[2]] ? stateFeed(env, url, fm[1], fm[2]) : env.ASSETS.fetch(request);
    if (url.pathname === "/sitemap-lists.xml" && LISTS) return listsSitemap();
    const lm = LIST.exec(url.pathname);
    if (lm && LISTS) return listPage(env, url, lm[1]);
    const bl = BY_LIST.exec(url.pathname);
    if (bl && LISTS) return listPage(env, url, "", [bl[1], bl[2]]);
    const bg = BY_GROUP.exec(url.pathname);
    if (bg && LISTS) return groupPage(env, url, bg[1]);
    const m = NUM.exec(url.pathname);
    if (!m || !NAMES[m[1]]) {
      const pm = PERSON.exec(url.pathname);
      if (pm && NAMES[pm[1]] && (request.method === "GET" || request.method === "HEAD")) return personPage(request, env, url, pm[1], pm[2], pm[3] || "");
      return env.ASSETS.fetch(request);
    }
    // (?side=oppose, a link shared with the sharer's side (tracker.html's billLink(b, side)): left out of the cache key, the
    // canonical address and the preview, which stay neutral; the tracker reads it from the address, which the early
    // script keeps, 2026-11-29.)
    // (?issue=vouchers: a bill on an issue through one of its sections, shared from that issue: its page and preview name
    // the section, from the issue's parts.json, and the tracker opens with the issue's box; 2026-11-25, the owner.)
    // (?static=1: the stored bill page, tools/bill_worker.py's copy of the state's page at /<st>/data/billpage/, which
    // shows the bill's words from the same files in the browser (the part of this file between "The shared part" and
    // its end). Visitors get it once Cloudflare's rewrite rule sends bill addresses there, and only search engines and
    // link previews come here: this is for trying it on a preview, 2026-12-16.)
    if (url.searchParams.get("static") === "1") return env.ASSETS.fetch(new Request(`${url.origin}/${m[1]}/data/billpage/`));
    const issue = /^[a-z0-9-]{1,40}$/.test(url.searchParams.get("issue") || "") ? url.searchParams.get("issue") : "";
    const [, st, session, raw] = m;
    const name = NAMES[st], num = baseNum(raw.toUpperCase());
    // The state's sessions, and the version of its data: a cached page is kept only for the same version.
    const idxRes = await env.ASSETS.fetch(new Request(`${url.origin}/${st}/data/status.json`));
    const idxText = idxRes.ok ? await idxRes.text() : "";
    const ix = idxText ? JSON.parse(idxText) : null;
    const cache = caches.default;
    const key = new Request(`${url.origin}${url.pathname}?v=${fnv(idxText + BUILD).toString(36)}&d=${today()}${issue ? `&issue=${issue}` : ""}`);
    const hit = await cache.match(key);
    if (hit) return hit;
    const bill = ix ? await find(env, url.origin, st, ix, session, num).catch(() => null) : null;
    let html;
    if (bill) {
      const det = await details(env, url.origin, st, bill).catch(() => null);
      const [, , , , news, , , , , , , label] = bill.row;
      const n = naming(st, name, bill, det);
      const title = n.title, where = label || news || "";
      // ("New York S9408 (2025–26): Prohibition on chatbot toys"; "Became law (last action Nov 24,
      // 2026). Also A11144B. Prohibits the manufacture ...": the form people search for, 2026-12-05.)
      let t = n.pageTitle;
      let d = n.desc;
      // The bill's own address: its session in it unless it's the state's main page's.
      let canon = `${ROOT}${st}/bill/${bill.one.p === "./" ? "" : `${bill.session}/`}${bill.num}`;
      let to = `/${st}/${bill.one.p === "./" ? "" : bill.one.p}#${bill.num}&share`;
      let issueLine = "";
      const part = issue ? await json(env, url.origin, `/issues/${issue}/parts.json`).catch(() => null) : null;
      const sec = part && part.bills && part.bills[`${st}:${bill.session}:${bill.num}`];
      if (sec) {
        const shortName = String(part.short || part.name || issue);
        t = `${n.head} · ${shortName[0].toUpperCase()}${shortName.slice(1)} section: ${cut(sec, 120)}`;
        d = `${where || "On the issue"}. One part of a larger bill: ${cut(title, 160)}.`;
        canon += `?issue=${issue}`;
        to += `&issue=${issue}`;
        issueLine = `<p class="issue"><b>On ${esc(shortName)}:</b> ${esc(sec)}</p>\n`;
      }
      const page = await trackerPage(env, url.origin, { st, name, bill, det, issue: sec ? issue : "", issueLine, canon, title: t, desc: d }).catch(() => null);
      // (Read whole, so the page can be kept under the publish's key.)
      html = page ? await page.text() : billPage({ st, name, bill, det, issueLine, canon, to, title: t, desc: d });
    } else {
      html = missingPage({ st, name, raw: raw.toUpperCase(), image: `${ROOT}cards/${st}.png` });
    }
    const res = new Response(html, { status: bill ? 200 : 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": bill ? KEEP : CACHE } });
    if (bill) await cache.put(key, res.clone()).catch(() => {});
    if (bill) res.headers.set("cache-control", CACHE);
    return res;
  }
}
