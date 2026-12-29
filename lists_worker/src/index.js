// State Bill Tracker: shared watchlists.
//
// Anyone can share their watchlist: the site creates a list with a random address and keeps it in step with the
// visitor's stars (updates need the private edit key the creator's browser keeps). Anyone with the address can read it
// and follow it. A group with an invite code (issued by the site's owner) can also give its list a readable address, an
// introduction and notes on each bill; revoking the code hides the group's lists. The owner can hide or delete any list.
//
// KV keys:  code:<code>    -> { group, active, created }
//           list:<slug>    -> { slug, state, session, title, bills, sides, sections, intro, notes, group, code, hidden, editHash,
//                             created, updated }
//           A list holds one state's bills of one session ("A1234", "-S55" to oppose), or, with state "all" (session 0),
//           bills from any states and sessions, each written "<state>:<session>:<number>": "nj:2026:A1234", "-ny:2025:S55",
//           "us:2025:HR1" (Congress). Notes are keyed by the bill without its sign.
//           sides: 1 (lists saved since 2026-12-06): "+" in front means support and no sign no side; without it (older
//           lists) no sign meant support (the site reads them so: lists_pages/common.js's sideOf()).
//           sections: [{title, first}] (2026-12-06): headings, each before the bill `first` (its code without sign).
//           order: "author" (2026-12-06): the author arranged the bills by hand; else the site orders each section by progress.
//           short, gslug (2026-12-08, a mock): a group's list's own short name and its group's slug; its address is then
//           /by/<gslug>/<short> (the site's Function, lists_pages/bill_worker.js), and /list/<slug> forwards there.
//           views:<slug>   -> { total, days: { "2026-10-23": n, ... last 30 days } }  (group lists only: KV allows few writes)
//           by:<gslug>     -> { group, lists: [slug, ...], names: { <short>: slug } }: a group's lists (its /by/<gslug> page) and
//                             every short name its lists have had; a list's old short names keep pointing at it, so their
//                             addresses forward to its current one. A name another of the group's lists still holds is taken.
//           code:<code> may also hold slug (the group's slug, from its name: slugify(group), unless the owner gave one).
//           rate:<ip>:<day> -> lists created from one address that day (expires after two days)
//           suggest:<slug> -> { items: [{ id, at, message, bill, state, name, email, read }], day, n } (2026-12-09): private
//                             suggestions to the list's author, newest first, at most MAX_SUGGESTIONS; day, n: how many came
//                             that day (at most MAX_SUGGEST_DAY a list). Read, marked read and deleted only with the list's edit key.
//           rate:sg:<slug>:<ip>:<day> -> suggestions sent to one list from one address that day (the address hashed;
//                             expires after two days). No address is kept with a suggestion, hashed or not.
//
// GET /lists/<slug>/feed is the list's RSS feed (src/feed.js), read from the site's own status files.

import { feed } from "./feed.js";

const ALLOWED_ORIGINS = ["https://statebilltracker.org", "https://www.statebilltracker.org", "https://statebilltracker.pages.dev"];
const allowed = (o) => !!o && (ALLOWED_ORIGINS.includes(o) || /^https:\/\/[a-z0-9-]+\.statebilltracker\.pages\.dev$/.test(o) || /^http:\/\/(localhost|127\.0\.0\.1):\d+$/.test(o));
const SLUG_RE = /^[a-z0-9][a-z0-9-]{0,60}$/;
// A group list's short name (/by/<group>/<short>): lowercase letters, digits and hyphens, 1 to 40, no hyphen at either end.
const SHORT_RE = /^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$/;
const GROUP_RE = /^[a-z0-9][a-z0-9-]{0,59}$/;
const STATE_RE = /^[a-z]{2,3}$/;
const BILL_RE = /^[-+]?[A-Z]{1,7}\d{1,11}$/; // a bill number without spaces or amendment letter; "-" in front means oppose, "+" support
// A bill in a list across states: state code, session (its first year), number; "-" in front means oppose.
const CROSS_RE = /^([-+]?)([a-z]{2,3}):(\d{4}):([A-Z]{1,7}\d{1,11})$/;
const ALL = "all";
const STATES = new Set(("al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or pa "
  + "ri sc sd tn tx ut vt va wa wv wi wy us dc nyc chi sea").split(" "));  // (dc, nyc and chi since 2026-12-22, sea since 2026-12-23: a list across places with one of their bills was refused)
const MAX_BILLS = 500;
const MAX_TITLE = 60;        // anyone's list
const MAX_GROUP_TITLE = 120; // a group's
const MAX_INTRO = 3000;
const MAX_NOTE = 1000;
const MAX_SECTIONS = 50;     // headings on one list
const MAX_CREATES = 10;      // new lists a day from one address
const MIN_UPDATE_GAP = 10e3; // milliseconds between saves of one list (the site saves a minute after the last change)
// Suggestions to a list's author (2026-12-09): the form's limits, a few a day from one address and a cap a day for each list
// (KV's free plan allows 1,000 writes a day; each suggestion is two).
const MAX_SUGGESTIONS = 200, MAX_SUGGEST_DAY = 40, MAX_SUGGEST_IP = 5;
const MAX_MESSAGE = 1000, MAX_NAME = 80, MAX_EMAIL = 120, MAX_BILL = 20;
const EMAIL_RE = /^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$/;
const LINKS = (s) => (String(s).match(/https?:\/\/|www\.|\[url|<a\s/gi) || []).length;
// Where a suggested bill comes from: the site's states, DC and Congress.
const SUGGEST_STATES = new Set([...STATES, "dc"]);

const enc = new TextEncoder();
async function sha256(s) {
  const d = await crypto.subtle.digest("SHA-256", enc.encode(s));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function randomToken(n) {
  const alphabet = "abcdefghijkmnpqrstuvwxyz23456789"; // no look-alike characters
  const bytes = crypto.getRandomValues(new Uint8Array(n));
  return [...bytes].map((b) => alphabet[b % alphabet.length]).join("");
}
// Compares two strings in constant time, for tokens.
function same(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function corsHeaders(req) {
  const origin = req.headers.get("Origin");
  return {
    "Access-Control-Allow-Origin": allowed(origin) ? origin : ALLOWED_ORIGINS[0],
    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Edit-Key, Authorization",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}
const reply = (req, body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", ...corsHeaders(req) } });
const fail = (req, status, message) => reply(req, { error: message }, status);

// The list fields a client may set, checked. Introductions and notes only for a group's list (group true).
function cleanList(body, group) {
  const title = String(body?.title || "").trim().replace(/\s+/g, " ").slice(0, group ? MAX_GROUP_TITLE : MAX_TITLE);
  const state = String(body?.state || "").toLowerCase();
  const cross = state === ALL;
  if (!cross && !STATE_RE.test(state)) return { error: "Unknown state." };
  const raw = Array.isArray(body?.bills) ? body.bills.map((b) => String(b).replace(/\s+/g, "")) : [];
  if (raw.length > MAX_BILLS) return { error: `A list can have at most ${MAX_BILLS} bills.` };
  let bills;
  if (cross) {
    // "NJ:2026:a1234" is written "nj:2026:A1234"; a state not on the site, or a session out of range, is refused.
    bills = [];
    for (const b of raw) {
      const m = CROSS_RE.exec(b.replace(/^([-+]?)([^:]*):([^:]*):(.*)$/, (_, o, st, y, n) => `${o}${st.toLowerCase()}:${y}:${n.toUpperCase()}`));
      if (!m || !STATES.has(m[2]) || +m[3] < 2009 || +m[3] > 2099) return { error: "Bills must look like nj:2026:A1234." };
      bills.push(`${m[1]}${m[2]}:${m[3]}:${m[4]}`);
    }
  } else {
    bills = raw.map((b) => b.toUpperCase());
    if (bills.some((b) => !BILL_RE.test(b))) return { error: "Bills must look like HB1234 or S1234." };
  }
  // One entry per bill (the first, if a bill came both supported and opposed).
  const seen = new Set();
  bills = bills.filter((b) => { const k = b.replace(/^[-+]/, ""); if (seen.has(k)) return false; seen.add(k); return true; });
  const session = cross ? 0 : Number(body?.session);
  if (!cross && (!Number.isInteger(session) || session < 2009 || session > 2099)) return { error: "Unknown session." };
  // Plain text only; the site escapes it when showing it.
  const intro = group ? String(body?.intro || "").trim().slice(0, MAX_INTRO) : "";
  const notes = {};
  if (group) {
    const plain = new Set(bills.map((b) => b.replace(/^[-+]/, "")));
    for (const [k, v] of Object.entries(body?.notes && typeof body.notes === "object" ? body.notes : {})) {
      const key = cross ? String(k).replace(/^([^:]*):([^:]*):(.*)$/, (_, st, y, n) => `${st.toLowerCase()}:${y}:${n.toUpperCase()}`) : String(k).toUpperCase();
      const text = String(v || "").trim().slice(0, MAX_NOTE);
      if (plain.has(key) && text) notes[key] = text;
    }
  }
  // Sides and headings only when sent (an older page sends neither: its list keeps its headings, publicPut()).
  const out = { title, bills, state, session, intro, notes, sides: body?.sides === 1 ? 1 : 0 };
  if (Array.isArray(body?.sections)) out.sections = cleanSections(body.sections, bills, group);
  // (order: "author", the author arranged the bills by hand: the site keeps that order inside the sections. Kept when not sent.)
  if (body && "order" in body) out.order = body.order === "author" ? "author" : "";
  return out;
}
// Headings: plain text, as long as a list's title, each before a bill on the list, one a bill, at most MAX_SECTIONS.
function cleanSections(raw, bills, group) {
  const on = new Set(bills.map((b) => b.replace(/^[-+]/, ""))), at = new Set(), out = [];
  for (const s of raw.slice(0, MAX_SECTIONS)) {
    const title = String(s?.title || "").trim().replace(/\s+/g, " ").slice(0, group ? MAX_GROUP_TITLE : MAX_TITLE);
    const first = String(s?.first || "").replace(/^([^:]*):([^:]*):(.*)$/, (_, st, y, n) => `${st.toLowerCase()}:${y}:${n.toUpperCase()}`);
    if (title && on.has(first) && !at.has(first)) { at.add(first); out.push({ title, first }); }
  }
  return out;
}
// A save from a copy that had lost what the list holds (2026-12-09: the owner's "Earth and environment bills" came back
// with no headings and its 4 unsided bills as support, from a browser that had just been given the list's key):
// - sent without headings (a page from before them), or with none while the list's headings are still before its bills
//   and the person didn't take the last one off (dropSections, the editor's): the list keeps those headings;
// - every bill with no side (3 or more) turned to support at once, in a list that keeps sides: those keep no side.
function guardSave(l, fields, body) {
  const kept = Array.isArray(l.sections) && l.sections.length ? cleanSections(l.sections, fields.bills, !!l.code) : [];
  if (kept.length && (!fields.sections || (!fields.sections.length && body?.dropSections !== true))) fields.sections = kept;
  else if (!fields.sections && l.sections) fields.sections = kept;
  if (l.sides && fields.sides && Array.isArray(l.bills)) {
    const none = new Set(l.bills.filter((c) => !/^[-+]/.test(c)));
    const turned = fields.bills.filter((c) => c.startsWith("+") && none.has(c.slice(1)));
    const still = fields.bills.filter((c) => none.has(c));
    if (turned.length >= 3 && !still.length) fields.bills = fields.bills.map((c) => (c.startsWith("+") && none.has(c.slice(1)) ? c.slice(1) : c));
  }
}
// A suggestion's fields, checked: {fields} or {error}. Plain text only (the site escapes it when showing it).
function cleanSuggestion(body) {
  const line = (v, n) => String(v ?? "").replace(/[\u0000-\u001f\u007f\s]+/g, " ").trim().slice(0, n);
  const message = String(body?.message ?? "").replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, "").trim();
  if (!message) return { error: "Write your suggestion." };
  if (message.length > MAX_MESSAGE) return { error: `Keep it under ${MAX_MESSAGE.toLocaleString("en-US")} characters.` };
  const state = String(body?.state || "").toLowerCase();
  if (!SUGGEST_STATES.has(state)) return { error: "Choose a state." };
  const bill = line(body?.bill, MAX_BILL), name = line(body?.name, MAX_NAME), email = line(body?.email, MAX_EMAIL);
  if (bill && !/^[A-Za-z0-9 .-]+$/.test(bill)) return { error: "A bill number has letters and numbers only, like HB 1234." };
  if (email && !EMAIL_RE.test(email)) return { error: "That email doesn't look right." };
  // (One link is fine, a bill's page say; more reads as spam. None in the name.)
  if (LINKS(message) > 1 || LINKS(name)) return { error: "Please include at most one link." };
  return { fields: { message, state, bill, name, email } };
}
// ---- Feedback to the site (2026-12-22, the owner: testimonials, and ideas): POST /feedback from /feedback/ {kind: "use" |
// "idea", message, name, role, state, email, quote (may quote it on the site with the name), website (the robots' field)};
// only the owner reads it, on /admin/ (GET /admin/feedback; PUT {"read": [ids]} or {"all": true}; DELETE
// /admin/feedback/<id>). Kept in "feedback", newest first, at most MAX_FEEDBACK. ----
const MAX_FEEDBACK = 1000, MAX_FEEDBACK_DAY = 100, MAX_FEEDBACK_IP = 5, MAX_ROLE = 120;
function cleanFeedback(body) {
  const line = (v, n) => String(v ?? "").replace(/[\u0000-\u001f\u007f\s]+/g, " ").trim().slice(0, n);
  const kind = body?.kind === "idea" ? "idea" : "use";
  const message = String(body?.message ?? "").replace(/\r\n?/g, "\n").replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, "").trim();
  if (!message) return { error: kind === "idea" ? "Write your idea." : "Write how you use it." };
  if (message.length > 2 * MAX_MESSAGE) return { error: `Keep it under ${(2 * MAX_MESSAGE).toLocaleString("en-US")} characters.` };
  const state = String(body?.state || "").toLowerCase();
  const name = line(body?.name, MAX_NAME), role = line(body?.role, MAX_ROLE), email = line(body?.email, MAX_EMAIL);
  if (email && !EMAIL_RE.test(email)) return { error: "That email doesn't look right." };
  if (LINKS(message) > 1 || LINKS(name) || LINKS(role)) return { error: "Please include at most one link." };
  return { fields: { kind, message, name, role, state: SUGGEST_STATES.has(state) ? state : "", email, quote: body?.quote === true && !!name } };
}
const feedbackOf = async (env) => (await getJSON(env, "feedback")) || { items: [], day: "", n: 0 };

const suggestionsOf = async (env, slug) => (await getJSON(env, `suggest:${slug}`)) || { items: [], day: "", n: 0 };
const inboxView = (s) => ({ items: s.items, unread: s.items.filter((x) => !x.read).length });

function slugify(title) {
  return title.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 50) || "list";
}
// (by: the list's own address under its group, "by/<gslug>/<short>", when it has a short name; gslug: its group's slug.)
const publicView = (l) => ({ slug: l.slug, state: l.state, session: l.session, title: l.title, group: l.group || "", bills: l.bills,
  ...(l.gslug ? { gslug: l.gslug } : {}), ...(l.short && l.gslug ? { short: l.short, by: `by/${l.gslug}/${l.short}` } : {}),
  ...(l.sides ? { sides: 1 } : {}), ...(l.order === "author" ? { order: "author" } : {}), sections: l.sections || [], intro: l.intro || "", notes: l.notes || {}, updated: l.updated });

async function getJSON(env, key) { return JSON.parse((await env.LISTS.get(key)) || "null"); }
// Counts one opening of a group's list. KV can drop a count when two land at once; close enough for a rough tally.
async function countView(env, slug) {
  const v = (await getJSON(env, `views:${slug}`)) || { total: 0, days: {} };
  const day = new Date().toISOString().slice(0, 10);
  v.total += 1;
  v.days[day] = (v.days[day] || 0) + 1;
  for (const d of Object.keys(v.days).sort().slice(0, -30)) delete v.days[d];
  await env.LISTS.put(`views:${slug}`, JSON.stringify(v));
}
// Whether a read of a list counts as an opening (2026-12-09). Only group lists are counted, and not reads by: the site's
// link previews (X-Link-Preview), the list's editors (a valid X-Edit-Key), the site's owner (the admin token in
// Authorization), our own scripts (User-Agent "statebilltracker-admin", or any naming statebilltracker), or programs
// rather than people: no User-Agent, a bot's or a library's, or no Accept-Language (every browser's fetch sends one).
const NOT_A_PERSON = /statebilltracker|bot\b|bot\/|crawl|spider|slurp|facebookexternalhit|embedly|headless|lighthouse|curl|wget|python|httpie|go-http|java\/|okhttp|axios|node|undici|deno|bun\/|libwww|scrapy|postman|insomnia/i;
async function countsAsView(req, env, l) {
  if (!l?.code || req.headers.get("X-Link-Preview")) return false;
  const ua = req.headers.get("User-Agent") || "";
  if (!ua || NOT_A_PERSON.test(ua) || !req.headers.get("Accept-Language")) return false;
  const token = (req.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (token && env.ADMIN_TOKEN && same(token, env.ADMIN_TOKEN)) return false;
  return !same(await sha256(req.headers.get("X-Edit-Key") || ""), l.editHash);
}
function viewSummary(v) {
  const days = v?.days || {}, cut = new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10);
  return { total: v?.total || 0, week: Object.entries(days).filter(([d]) => d > cut).reduce((s, [, n]) => s + n, 0) };
}
// ---- Group addresses: /by/<gslug> and /by/<gslug>/<short> ----
// The group's slug for a list made with a code: kept on the list once known, else the code's (its slug, or its name's).
async function groupSlug(env, l) {
  if (!l?.code) return "";
  if (l.gslug) return l.gslug;
  const c = await getJSON(env, `code:${l.code}`);
  return c ? c.slug || slugify(c.group) : "";
}
const groupIndex = async (env, g) => (await getJSON(env, `by:${g}`)) || { group: "", lists: [], names: {} };
// A list joins its group's index (made with a code, or when it first gets a short name).
async function joinGroup(env, l) {
  const g = await groupSlug(env, l);
  if (!g) return "";
  const ix = await groupIndex(env, g);
  if (!ix.group) ix.group = l.group || "";
  if (!ix.lists.includes(l.slug)) { ix.lists.push(l.slug); await env.LISTS.put(`by:${g}`, JSON.stringify(ix)); }
  return g;
}
// Sets (or clears, with "") a group list's short name: unique in its group; the list's earlier names keep forwarding.
// Returns {short, gslug, by} or {error, status}.
async function setShort(env, l, raw) {
  if (!l.code) return { error: "Only a group's list has a short address.", status: 400 };
  const short = String(raw ?? "").trim().toLowerCase();
  if (short && !SHORT_RE.test(short)) return { error: "Use lowercase letters, numbers and hyphens (up to 40), starting and ending with a letter or number.", status: 400 };
  const g = await groupSlug(env, l);
  if (!g) return { error: "This list's group code isn't on file.", status: 400 };
  const ix = await groupIndex(env, g);
  if (short) {
    const holder = ix.names[short];
    if (holder && holder !== l.slug) {
      const other = await getJSON(env, `list:${holder}`);
      // (Taken while the other list is still stored: its old links lead to it. A deleted list's names are free.)
      if (other) return { error: `Another of your group's lists uses “${short}”. Pick another name.`, status: 409 };
    }
    ix.names[short] = l.slug;
  }
  if (!ix.group) ix.group = l.group || "";
  if (!ix.lists.includes(l.slug)) ix.lists.push(l.slug);
  await env.LISTS.put(`by:${g}`, JSON.stringify(ix));
  l.gslug = g;
  if (short) l.short = short; else delete l.short;
  await env.LISTS.put(`list:${l.slug}`, JSON.stringify(l));
  return { short: l.short || "", gslug: g, by: l.short ? `by/${g}/${l.short}` : "" };
}
// A deleted list leaves its group's index, and its short names are free again.
async function leaveGroup(env, l) {
  const g = l && (await groupSlug(env, l));
  if (!g) return;
  const ix = await getJSON(env, `by:${g}`);
  if (!ix) return;
  ix.lists = ix.lists.filter((s) => s !== l.slug);
  for (const [k, v] of Object.entries(ix.names)) if (v === l.slug) delete ix.names[k];
  await env.LISTS.put(`by:${g}`, JSON.stringify(ix));
}
// A group's slug for a new code: its name's, or the one the owner gave, made unique against another group's.
async function newGroupSlug(env, group, want) {
  const base = (want && GROUP_RE.test(want) ? want : slugify(group)).slice(0, 50);
  let s = base;
  for (let n = 2; ; n++) {
    const ix = await getJSON(env, `by:${s}`);
    if (!ix || !ix.group || ix.group === group) return s;
    s = `${base}-${n}`;
  }
}
// The first line of an introduction, for the group's page.
const firstLine = (t) => String(t || "").trim().split(/\n/)[0].trim();

// A list that moved (2026-12-16, the owner: a list made again with a group's invite code gets a new address, and its
// old one, already shared, must keep working): moved:<old slug> -> the new slug, kept when the old list is deleted with
// ?moved=<new slug> (the list's editor, or the owner's DELETE /admin/lists/<slug>?moved=). Reading the old address
// gives the new list (its slug, and its short address, which the site's /list/<slug> forwards to); a list that moved
// again is followed, a few steps at most. The old list's pending suggestions go with it. (Stored {"to": slug, "at"}.)
async function movedList(env, slug) {
  for (let i = 0, s = slug; i < 4; i++) {
    const v = await env.LISTS.get(`moved:${s}`);
    // (The first one, of 2026-12-16, was the bare slug.)
    s = v && v[0] === "{" ? JSON.parse(v).to : v;
    if (!s || !SLUG_RE.test(s)) return null;
    const l = await getJSON(env, `list:${s}`);
    if (l) return l;
  }
  return null;
}
// (to: the new list's slug: a group's list that exists. Returns false when it isn't one.)
async function markMoved(env, old, to) {
  if (!to || !SLUG_RE.test(to) || to === old) return false;
  const l = await getJSON(env, `list:${to}`);
  if (!l || !l.code) return false;
  const sg = await env.LISTS.get(`suggest:${old}`);
  if (sg && !(await env.LISTS.get(`suggest:${to}`))) await env.LISTS.put(`suggest:${to}`, sg);
  // (JSON like every other record: the backup's export reads each one as JSON.)
  await env.LISTS.put(`moved:${old}`, JSON.stringify({ to, at: new Date().toISOString() }));
  return true;
}
async function codeActive(env, code) { const c = await getJSON(env, `code:${code}`); return c && c.active ? c : null; }
// A list is shown unless the owner hid it or its group's code was revoked.
async function visible(env, l) { return !!l && !l.hidden && (!l.code || !!(await codeActive(env, l.code))); }

// ---- The owner's readership page (2026-12-18, tools/readership.py): readership.yml puts it here each morning (PUT
// /admin/readership with the admin token, below); GET /admin/readership/ shows it to a browser that gave the password
// (the READERSHIP_PASSWORD secret, chosen by the owner) and keeps a cookie for 30 days. Not on the public Pages site.
// Ten wrong passwords an hour from one address, then a wait. ----
const RS_PAGE = "readership:page";
function rsForm(msg) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Readership</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:22rem;margin:18vh auto;padding:0 1rem;color:#222;background:#fafaf8}
@media (prefers-color-scheme:dark){body{color:#eee;background:#1b1b1b}input{background:#2a2a2a;color:#eee;border-color:#555}}
h1{font-size:1.4rem;margin:0 0 1rem}input{width:100%;box-sizing:border-box;font:inherit;padding:.55rem .7rem;border:1px solid #bbb;border-radius:6px}
button{margin-top:.8rem;font:inherit;padding:.5rem 1.1rem;border:0;border-radius:6px;background:#2d5b8c;color:#fff;cursor:pointer}p{color:#a33;margin:.6rem 0 0}</style></head>
<body><p><a href="/admin/">Shared lists</a> · <b>Readership</b></p><h1>Readership</h1><form method="post" action="/admin/readership/"><label for="pw">Password</label>
<input id="pw" name="password" type="password" autocomplete="current-password" autofocus required>
<button type="submit">Open</button>${msg ? `<p>${msg}</p>` : ""}</form></body></html>`;
}
function rsHtml(body, status = 200, extra = {}) {
  return new Response(body, { status, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
    "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'self'; frame-ancestors 'none'",
    ...extra } });
}
async function readershipPage(req, env) {
  if (!env.READERSHIP_PASSWORD) return rsHtml("Not set up yet.", 404);
  const want = await sha256(`${env.READERSHIP_PASSWORD}|readership`);
  const cookie = (req.headers.get("Cookie") || "").split(/;\s*/).find((c) => c.startsWith("rs="))?.slice(3) || "";
  if (req.method === "POST") {
    const ip = req.headers.get("CF-Connecting-IP") || "?", hour = new Date().toISOString().slice(0, 13);
    const rk = `rate:rs:${ip}:${hour}`, tries = Number((await env.LISTS.get(rk)) || 0);
    if (tries >= 10) return rsHtml(rsForm("Too many tries. Wait an hour."), 429);
    const pw = String((await req.formData()).get("password") || "");
    if (!same(await sha256(`${pw}|readership`), want)) {
      await env.LISTS.put(rk, String(tries + 1), { expirationTtl: 3700 });
      return rsHtml(rsForm("That isn't the password."), 401);
    }
    return new Response(null, { status: 303, headers: { Location: "/admin/readership/", "Cache-Control": "no-store",
      "Set-Cookie": `rs=${want}; Path=/admin/readership; Max-Age=2592000; HttpOnly; Secure; SameSite=Strict` } });
  }
  if (req.method !== "GET") return rsHtml("Not allowed.", 405);
  if (!same(cookie, want)) return rsHtml(rsForm(""));
  const page = await env.LISTS.get(RS_PAGE);
  if (!page) return rsHtml("The page hasn't been built yet: it's made each morning.", 404);
  // (The page's own script, the time-span buttons (tools/readership.py, 2026-12-22), may run, and only it: allowed by its
  // SHA-256 in the policy. The policy without it blocked the buttons: they did nothing on the site.)
  const hashes = [];
  for (const m of page.matchAll(/<script>([\s\S]*?)<\/script>/g)) {
    const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(m[1])));
    hashes.push(`'sha256-${btoa(String.fromCharCode(...d))}'`);
  }
  return rsHtml(page, 200, hashes.length ? { "Content-Security-Policy":
    `default-src 'none'; script-src ${hashes.join(" ")}; style-src 'unsafe-inline'; img-src data:; form-action 'self'; frame-ancestors 'none'` } : {});
}

export default {
  async fetch(req, env, ctx) {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders(req) });
    const url = new URL(req.url);
    const parts = url.pathname.split("/").filter(Boolean);
    try {
      // ---- The owner's admin page (/manage): plain HTML; it asks for the admin key, keeps it in that browser, and calls
      // the admin requests below with it. The page itself holds nothing private. ----
      // (One home for the owner's pages since 2026-12-22, the owner: /admin/, beside /admin/readership/; /manage forwards.)
      if (parts[0] === "manage" && req.method === "GET") return new Response(null, { status: 301, headers: { Location: "/admin/" } });
      if (parts[0] === "admin" && !parts[1] && req.method === "GET") {
        return new Response(ADMIN_PAGE, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
          "X-Robots-Tag": "noindex", "Content-Security-Policy": "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'" } });
      }
      if (parts[0] === "admin" && parts[1] === "readership" && req.method !== "PUT") return await readershipPage(req, env);
      // ---- "Saved in this browser" (Your bills, 2026-12-18, the owner): one browser's bills and settings, locked in that
      // browser with a key only its link carries (after "#", never sent here), kept 15 minutes for another device to
      // fetch: POST /copy {iv, data} (base64url) -> {id}; GET /copy/<id> -> {iv, data}. Unreadable here; a few dozen a day
      // from one address; at most 300 KB. ----
      if (parts[0] === "copy" && ((parts.length === 1 && req.method === "POST") || (parts.length === 2 && req.method === "GET"))) {
        if (req.method === "GET") {
          const v = /^[a-z2-9]{10}$/.test(parts[1]) ? await env.LISTS.get(`copy:${parts[1]}`) : null;
          return v ? reply(req, JSON.parse(v)) : fail(req, 404, "This link has run out. Make a new one on your other device.");
        }
        const text = await req.text();
        if (text.length > 300000) return fail(req, 413, "That's too much to copy at once.");
        let b = null;
        try { b = JSON.parse(text); } catch (e) {}
        if (!b || typeof b.iv !== "string" || typeof b.data !== "string" || !/^[A-Za-z0-9_-]{16}$/.test(b.iv) || !/^[A-Za-z0-9_-]{20,}$/.test(b.data))
          return fail(req, 400, "Couldn't save the copy.");
        const ip = await sha256(`cp:${req.headers.get("CF-Connecting-IP") || "unknown"}`), day = new Date().toISOString().slice(0, 10);
        const n = Number((await env.LISTS.get(`rate:${ip}:${day}`)) || 0);
        if (n >= 30) return fail(req, 429, "Too many copies today. Try again tomorrow.");
        await env.LISTS.put(`rate:${ip}:${day}`, String(n + 1), { expirationTtl: 2 * 86400 });
        const id = randomToken(10);
        await env.LISTS.put(`copy:${id}`, JSON.stringify({ iv: b.iv, data: b.data }), { expirationTtl: 900 });
        return reply(req, { id });
      }
      // ---- Admin: the site's owner, with the admin token. ----
      if (parts[0] === "feedback" && !parts[1] && req.method === "POST") {
        const body = await req.json().catch(() => null);
        if (String(body?.website ?? "").trim()) return reply(req, { sent: true });
        const c = cleanFeedback(body);
        if (c.error) return fail(req, 400, c.error);
        const ip = await sha256(`fb:${req.headers.get("CF-Connecting-IP") || "unknown"}`), day = new Date().toISOString().slice(0, 10);
        const rk = `rate:fb:${ip}:${day}`, n = Number((await env.LISTS.get(rk)) || 0);
        if (n >= MAX_FEEDBACK_IP) return fail(req, 429, "Thanks! That's plenty for one day. Try again tomorrow.");
        const f = await feedbackOf(env);
        if (f.day !== day) { f.day = day; f.n = 0; }
        if (f.n >= MAX_FEEDBACK_DAY) return fail(req, 429, "Many people wrote today. Try again tomorrow.");
        f.n += 1;
        f.items = [{ id: randomToken(10), at: new Date().toISOString(), ...c.fields, read: false }, ...f.items].slice(0, MAX_FEEDBACK);
        await env.LISTS.put("feedback", JSON.stringify(f));
        await env.LISTS.put(rk, String(n + 1), { expirationTtl: 2 * 86400 });
        return reply(req, { sent: true }, 201);
      }
      if (parts[0] === "admin") {
        const token = (req.headers.get("Authorization") || "").replace(/^Bearer /, "");
        if (!env.ADMIN_TOKEN || !same(token, env.ADMIN_TOKEN)) return fail(req, 401, "Not authorized.");
        if (parts[1] === "feedback") {
          const f = await feedbackOf(env);
          if (req.method === "GET" && !parts[2]) return reply(req, inboxView(f));
          if (req.method === "PUT" && !parts[2]) {
            const body = await req.json().catch(() => ({}));
            const ids = new Set(Array.isArray(body?.read) ? body.read.map(String) : []);
            for (const x of f.items) if (body?.all === true || ids.has(x.id)) x.read = true;
            await env.LISTS.put("feedback", JSON.stringify(f));
            return reply(req, inboxView(f));
          }
          if (req.method === "DELETE" && parts[2] && !parts[3]) {
            f.items = f.items.filter((x) => x.id !== parts[2]);
            await env.LISTS.put("feedback", JSON.stringify(f));
            return reply(req, inboxView(f));
          }
          return fail(req, 405, "Not allowed.");
        }
        // Everything kept (lists, codes, view counts; not the daily rate counters), for the daily backup
        // (tools/lists_backup.py), a page at a time: ?cursor= the last page's "cursor", until it's null. (One request
        // may make at most 1,000 KV calls on the free plan, so 200 keys a page, not all of them at once.)
        if (parts[1] === "export" && req.method === "GET") {
          const out = {};
          const page = await env.LISTS.list({ cursor: url.searchParams.get("cursor") || undefined, limit: 200 });
          // (Not the readership page: it isn't JSON, and it's remade each morning.)
          for (const k of page.keys) if (!k.name.startsWith("rate:") && !k.name.startsWith("copy:") && k.name !== RS_PAGE) out[k.name] = await getJSON(env, k.name);
          return reply(req, { exported: new Date().toISOString(), keys: out, cursor: page.list_complete ? null : page.cursor });
        }
        // The group pages' index for lists made before it (2026-12-08): POST /admin/by-backfill[?cursor=...][&dry=1], a page
        // of 200 stored keys at a time (the free plan's 1,000 KV calls a request), until "cursor" is null
        // (lists_admin.py by-backfill). Each group list joins its group's by:<gslug> ("lists"; its short name, if it has
        // one, in "names") and keeps its gslug. Safe to run again: it only adds what's missing. dry=1 changes nothing.
        if (parts[1] === "by-backfill" && req.method === "POST") {
          const dry = url.searchParams.get("dry") === "1";
          const page = await env.LISTS.list({ prefix: "list:", cursor: url.searchParams.get("cursor") || undefined, limit: 200 });
          const codes = new Map(), groups = new Map(), touched = new Set(), added = [];
          for (const k of page.keys) {
            const l = await getJSON(env, k.name);
            if (!l || !l.code) continue;
            if (!codes.has(l.code)) codes.set(l.code, await getJSON(env, `code:${l.code}`));
            const c = codes.get(l.code);
            const g = l.gslug || (c ? c.slug || slugify(c.group) : "");
            if (!g) continue;
            if (!groups.has(g)) groups.set(g, await groupIndex(env, g));
            const ix = groups.get(g);
            if (!ix.group) { ix.group = l.group || (c && c.group) || ""; touched.add(g); }
            if (!ix.lists.includes(l.slug)) { ix.lists.push(l.slug); touched.add(g); added.push({ slug: l.slug, gslug: g }); }
            if (l.short && !ix.names[l.short]) { ix.names[l.short] = l.slug; touched.add(g); }
            if (!l.gslug) { l.gslug = g; if (!dry) await env.LISTS.put(k.name, JSON.stringify(l)); }
          }
          if (!dry) for (const g of touched) await env.LISTS.put(`by:${g}`, JSON.stringify(groups.get(g)));
          return reply(req, { dry, added, groups: [...touched], cursor: page.list_complete ? null : page.cursor });
        }
        if (parts[1] === "codes" && req.method === "POST") {
          const body = await req.json().catch(() => ({}));
          const group = String(body.group || "").trim().slice(0, 100);
          if (!group) return fail(req, 400, "Give the group's name.");
          const code = randomToken(10);
          // (slug: the group's address, /by/<slug>: its name's unless given; a group given a second code keeps its slug.)
          const slug = await newGroupSlug(env, group, String(body.slug || "").trim().toLowerCase());
          await env.LISTS.put(`code:${code}`, JSON.stringify({ group, slug, active: true, created: new Date().toISOString() }));
          return reply(req, { code, group, slug });
        }
        if (parts[1] === "codes" && req.method === "GET") {
          const out = [];
          for (const k of (await env.LISTS.list({ prefix: "code:" })).keys) out.push({ code: k.name.slice(5), ...(await getJSON(env, k.name)) });
          return reply(req, out);
        }
        if (parts[1] === "codes" && parts[2] && req.method === "DELETE") {
          const c = await getJSON(env, `code:${parts[2]}`);
          if (!c) return fail(req, 404, "No such code.");
          c.active = false;
          await env.LISTS.put(`code:${parts[2]}`, JSON.stringify(c));
          return reply(req, { revoked: parts[2], group: c.group });
        }
        if (parts[1] === "lists" && req.method === "GET") {
          const out = [];
          let cursor;
          do {
            const page = await env.LISTS.list({ prefix: "list:", cursor });
            for (const k of page.keys) {
              const l = await getJSON(env, k.name);
              if (l) out.push({ slug: l.slug, ...(l.short && l.gslug ? { by: `by/${l.gslug}/${l.short}` } : {}), state: l.state, states: [...new Set(l.bills.map((b) => String(b).replace(/^[-+]/, "").split(":")[0]).filter(Boolean))], title: l.title, group: l.group || "", bills: l.bills.length, hidden: !!l.hidden, updated: l.updated,
                ...(l.code ? { views: viewSummary(await getJSON(env, `views:${l.slug}`)) } : {}) });
            }
            cursor = page.list_complete ? null : page.cursor;
          } while (cursor);
          return reply(req, out);
        }
        // Hide a list (it stays stored, and can be shown again): PUT /admin/lists/<slug> {"hidden": true}; a group list's
        // short name: {"short": "earth"} ("" clears it; its earlier names keep forwarding).
        if (parts[1] === "lists" && parts[2] && req.method === "PUT") {
          const l = await getJSON(env, `list:${parts[2]}`);
          if (!l) return fail(req, 404, "No such list.");
          const body = await req.json().catch(() => ({}));
          if ("short" in body) {
            const r = await setShort(env, l, body.short);
            if (r.error) return fail(req, r.status, r.error);
          }
          if ("hidden" in body || !("short" in body)) {
            l.hidden = !!body.hidden;
            await env.LISTS.put(`list:${parts[2]}`, JSON.stringify(l));
          }
          return reply(req, { slug: l.slug, hidden: !!l.hidden, short: l.short || "" });
        }
        if (parts[1] === "lists" && parts[2] && req.method === "DELETE") {
          const to = url.searchParams.get("moved");
          if (to && !(await markMoved(env, parts[2], to))) return fail(req, 400, "The new list must be a group's list that exists.");
          await leaveGroup(env, await getJSON(env, `list:${parts[2]}`)).catch(() => {});
          await env.LISTS.delete(`list:${parts[2]}`);
          await env.LISTS.delete(`views:${parts[2]}`);
          await env.LISTS.delete(`suggest:${parts[2]}`);
          return reply(req, { deleted: parts[2] });
        }
        // The readership page, from readership.yml each morning: PUT /admin/readership with the page's HTML.
        if (parts[1] === "readership" && req.method === "PUT") {
          const text = await req.text();
          if (!text.startsWith("<!") || text.length > 5_000_000) return fail(req, 400, "Not a page.");
          await env.LISTS.put(RS_PAGE, text);
          return reply(req, { saved: text.length });
        }
        // When each state's sources last answered (2026-12-17, "When the site last checked"): publish.yml gathers every
        // download job's data/<st>/sources.json and puts the whole set here, PUT /admin/checks {"at", "states": {st: {...}}}.
        // One KV write a publish; GET /checks below serves it.
        if (parts[1] === "checks" && !parts[2] && req.method === "PUT") {
          const body = await req.json();
          if (!body || typeof body.states !== "object") return fail(req, 400, "No states.");
          const text = JSON.stringify({ at: String(body.at || new Date().toISOString()), states: body.states });
          if (text.length > 400000) return fail(req, 413, "Too big.");
          await env.LISTS.put("checks", text);
          return reply(req, { saved: Object.keys(body.states).length });
        }
        return fail(req, 404, "Unknown admin request.");
      }

      // ---- When each state's sources last answered, for the opened bill's "Checked ..." line, the state page's tip and
      // the Data status page (2026-12-17). Read only when one of those is shown, not on every page: cached at the edge
      // for 5 minutes, so most reads cost no KV read. ----
      if (parts[0] === "checks" && !parts[1] && req.method === "GET") {
        const cache = caches.default, key = new Request("https://checks.internal/checks");
        let hit = await cache.match(key);
        if (!hit) {
          const text = (await env.LISTS.get("checks")) || JSON.stringify({ at: null, states: {} });
          hit = new Response(text, { headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=300" } });
          ctx.waitUntil(cache.put(key, hit.clone()));
        }
        return new Response(hit.body, { status: 200, headers: { "Content-Type": "application/json",
          "Cache-Control": "public, max-age=300", ...corsHeaders(req) } });
      }

      // For an uptime checker: the Worker answers and can read its storage.
      if (parts[0] === "health" && req.method === "GET") {
        await env.LISTS.get("health");
        return reply(req, { ok: true });
      }
      // ---- Every group's page and visible lists, as site addresses, for the sitemap (2026-12-10): a group with none to
      // show is left out. ----
      if (parts[0] === "by" && !parts[1] && req.method === "GET") {
        const pages = [];
        for (let cursor; ;) {
          const page = await env.LISTS.list({ prefix: "by:", cursor });
          for (const k of page.keys) {
            const g = k.name.slice(3), ix = await getJSON(env, k.name), own = [];
            for (const s of ix?.lists || []) {
              const l = await getJSON(env, `list:${s}`);
              if (await visible(env, l)) own.push(l.short && l.gslug === g ? `by/${g}/${l.short}` : `list/${l.slug}`);
            }
            if (own.length) pages.push(`by/${g}`, ...own);
          }
          if (page.list_complete) break;
          cursor = page.cursor;
        }
        return reply(req, { pages });
      }
      // ---- A group's lists, /by/<gslug> (its page: the site's Function): the visible ones, newest change first. ----
      if (parts[0] === "by" && parts[1] && !parts[2] && req.method === "GET") {
        const g = parts[1];
        const ix = GROUP_RE.test(g) && (await getJSON(env, `by:${g}`));
        if (!ix) return fail(req, 404, "No such group.");
        const lists = [];
        for (const s of ix.lists) {
          const l = await getJSON(env, `list:${s}`);
          if (!(await visible(env, l))) continue;
          lists.push({ slug: l.slug, title: l.title, intro: firstLine(l.intro), bills: l.bills.length, updated: l.updated,
            ...(l.short && l.gslug === g ? { short: l.short, by: `by/${g}/${l.short}` } : {}) });
        }
        if (!lists.length) return fail(req, 404, "This group has no lists to show.");
        lists.sort((a, b) => String(b.updated || "").localeCompare(String(a.updated || "")));
        return reply(req, { group: ix.group, gslug: g, lists });
      }
      // ---- A group's list by its short name, /by/<gslug>/<short>: as GET /lists/<slug>. An earlier name answers the
      // list too; its "by" is the current address, where the site forwards. ----
      if (parts[0] === "by" && parts[1] && parts[2] && !parts[3] && req.method === "GET") {
        const ix = GROUP_RE.test(parts[1]) && SHORT_RE.test(parts[2]) && (await getJSON(env, `by:${parts[1]}`));
        const slug = ix && ix.names[parts[2]];
        const l = slug && (await getJSON(env, `list:${slug}`));
        if (!(await visible(env, l))) return fail(req, 404, "This list isn't available.");
        if (await countsAsView(req, env, l)) ctx.waitUntil(countView(env, slug).catch(() => {}));
        return reply(req, { ...publicView(l), gslug: await groupSlug(env, l) });
      }
      if (parts[0] !== "lists") return fail(req, 404, "Not found.");
      const slug = parts[1];

      // ---- A list's feed (RSS), for newsletters and Slack: anyone (src/feed.js). Not counted as a view. ----
      if (slug && parts[2] === "feed" && !parts[3] && req.method === "GET") {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!(await visible(env, l))) return new Response("This list isn't available.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8" } });
        return feed(req, env, ctx, l);
      }

      // ---- How often a group's list was opened: its editors only. ----
      if (slug && parts[2] === "views" && req.method === "GET") {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!l || !same(await sha256(req.headers.get("X-Edit-Key") || ""), l.editHash)) return fail(req, 403, "That edit key doesn't match this list.");
        return reply(req, viewSummary(await getJSON(env, `views:${slug}`)));
      }

      // ---- Read a list: anyone. A group's list counts each opening by a person other than its editors and the
      // site's owner (countsAsView). ----
      if (slug && !parts[2] && req.method === "GET") {
        if (!SLUG_RE.test(slug)) return fail(req, 404, "No such list.");
        const l = (await getJSON(env, `list:${slug}`)) || (await movedList(env, slug));
        if (!(await visible(env, l))) return fail(req, 404, "This list isn't available.");
        // (The site's link previews read it too, for /list/<slug>'s preview tags (lists_pages/bill_worker.js): not an opening.)
        if (await countsAsView(req, env, l)) ctx.waitUntil(countView(env, slug).catch(() => {}));
        // (A group's list names its group's slug, for "A list by <group>"'s link to /by/<gslug>.)
        return reply(req, l.code ? { ...publicView(l), gslug: await groupSlug(env, l) } : publicView(l));
      }

      // ---- Suggestions to a list's author (2026-12-09): anyone may send one (POST /lists/<slug>/suggest); only the list's
      // editors read them (GET /lists/<slug>/suggestions), mark them read (PUT .../suggestions {"read": [ids]} or
      // {"all": true}) and delete one (DELETE .../suggestions/<id>). Never shown to anyone else. ----
      if (slug && parts[2] === "suggest" && !parts[3] && req.method === "POST") {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!(await visible(env, l))) return fail(req, 404, "This list isn't available.");
        const body = await req.json().catch(() => null);
        // (The hidden field only a robot fills in: answered as if sent, kept nowhere.)
        if (String(body?.website ?? "").trim()) return reply(req, { sent: true });
        const c = cleanSuggestion(body);
        if (c.error) return fail(req, 400, c.error);
        const ip = await sha256(`sg:${req.headers.get("CF-Connecting-IP") || "unknown"}`), day = new Date().toISOString().slice(0, 10);
        const rk = `rate:sg:${slug}:${ip}:${day}`, n = Number((await env.LISTS.get(rk)) || 0);
        if (n >= MAX_SUGGEST_IP) return fail(req, 429, "That's enough suggestions for one day. Try again tomorrow.");
        const s = await suggestionsOf(env, slug);
        if (s.day !== day) { s.day = day; s.n = 0; }
        if (s.n >= MAX_SUGGEST_DAY) return fail(req, 429, "This list has had many suggestions today. Try again tomorrow.");
        s.n += 1;
        s.items = [{ id: randomToken(10), at: new Date().toISOString(), ...c.fields, read: false }, ...s.items].slice(0, MAX_SUGGESTIONS);
        await env.LISTS.put(`suggest:${slug}`, JSON.stringify(s));
        await env.LISTS.put(rk, String(n + 1), { expirationTtl: 2 * 86400 });
        return reply(req, { sent: true }, 201);
      }
      if (slug && parts[2] === "suggestions" && ["GET", "PUT", "DELETE"].includes(req.method)) {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!l) return fail(req, 404, "No such list.");
        if (!same(await sha256(req.headers.get("X-Edit-Key") || ""), l.editHash)) return fail(req, 403, "That edit key doesn't match this list.");
        const s = await suggestionsOf(env, slug);
        if (req.method === "GET" && !parts[3]) return reply(req, inboxView(s));
        if (req.method === "PUT" && !parts[3]) {
          const body = await req.json().catch(() => ({}));
          const ids = new Set(Array.isArray(body?.read) ? body.read.map(String) : []);
          let changed = false;
          for (const x of s.items) if (!x.read && (body?.all === true || ids.has(x.id))) { x.read = true; changed = true; }
          if (changed) await env.LISTS.put(`suggest:${slug}`, JSON.stringify(s));
          return reply(req, inboxView(s));
        }
        if (req.method === "DELETE" && parts[3] && !parts[4]) {
          const before = s.items.length;
          s.items = s.items.filter((x) => x.id !== parts[3]);
          if (s.items.length !== before) await env.LISTS.put(`suggest:${slug}`, JSON.stringify(s));
          return reply(req, inboxView(s));
        }
        return fail(req, 405, "Not allowed.");
      }

      // ---- A group list's short name: its editors (PUT /lists/<slug>/short {"short": "earth"}; "" clears it). ----
      if (slug && parts[2] === "short" && !parts[3] && req.method === "PUT") {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!l) return fail(req, 404, "No such list.");
        if (!same(await sha256(req.headers.get("X-Edit-Key") || ""), l.editHash)) return fail(req, 403, "That edit key doesn't match this list.");
        if (l.code && !(await codeActive(env, l.code))) return fail(req, 403, "This group's invite code has been revoked.");
        const r = await setShort(env, l, (await req.json().catch(() => ({}))).short);
        return r.error ? fail(req, r.status, r.error) : reply(req, r);
      }

      // ---- Create a list: anyone (a few a day from one address), or a group with an active invite code. ----
      if (!slug && req.method === "POST") {
        const body = await req.json().catch(() => null);
        const code = String(body?.code || "").trim().toLowerCase();
        const c = code ? await codeActive(env, code) : null;
        if (code && !c) return fail(req, 403, "That invite code isn't valid.");
        if (!c) {
          const ip = await sha256(req.headers.get("CF-Connecting-IP") || "unknown"), day = new Date().toISOString().slice(0, 10);
          const n = Number((await env.LISTS.get(`rate:${ip}:${day}`)) || 0);
          if (n >= MAX_CREATES) return fail(req, 429, "Too many new lists today. Try again tomorrow.");
          await env.LISTS.put(`rate:${ip}:${day}`, String(n + 1), { expirationTtl: 2 * 86400 });
        }
        const fields = cleanList(body, !!c);
        if (fields.error) return fail(req, 400, fields.error);
        // A group's list gets an address from its name; anyone else's a random one.
        let s;
        if (c && fields.title) {
          const base = slugify(fields.title);
          s = base;
          for (let n = 2; await env.LISTS.get(`list:${s}`); n++) s = `${base}-${n}`;
        } else {
          do s = randomToken(10); while (await env.LISTS.get(`list:${s}`));
        }
        const editKey = randomToken(24), now = new Date().toISOString();
        const made = { slug: s, ...fields, group: c ? c.group : "", code: c ? code : "", hidden: false,
          editHash: await sha256(editKey), created: now, updated: now };
        await env.LISTS.put(`list:${s}`, JSON.stringify(made));
        // (A group's list goes on its group's page, /by/<gslug>.)
        const gslug = c ? await joinGroup(env, made) : "";
        return reply(req, { slug: s, editKey, group: c ? c.group : "", ...(gslug ? { gslug } : {}) }, 201);
      }

      // ---- Update or delete a list: needs its edit key (and a group's code still active). ----
      if (slug && (req.method === "PUT" || req.method === "DELETE")) {
        const l = SLUG_RE.test(slug) && (await getJSON(env, `list:${slug}`));
        if (!l) return fail(req, 404, "No such list.");
        if (!same(await sha256(req.headers.get("X-Edit-Key") || ""), l.editHash)) return fail(req, 403, "That edit key doesn't match this list.");
        if (l.code && !(await codeActive(env, l.code))) return fail(req, 403, "This group's invite code has been revoked.");
        if (req.method === "DELETE") { await markMoved(env, slug, url.searchParams.get("moved")).catch(() => {}); await leaveGroup(env, l).catch(() => {}); await env.LISTS.delete(`list:${slug}`); await env.LISTS.delete(`views:${slug}`); await env.LISTS.delete(`suggest:${slug}`); return reply(req, { deleted: slug }); }
        if (Date.now() - Date.parse(l.updated) < MIN_UPDATE_GAP) return fail(req, 429, "Saved a moment ago; try again shortly.");
        const body = await req.json().catch(() => null);
        const fields = cleanList(body, !!l.code);
        if (fields.error) return fail(req, 400, fields.error);
        if (fields.state !== l.state) return fail(req, 400, "A list stays in its state.");
        guardSave(l, fields, body);
        Object.assign(l, fields, { updated: new Date().toISOString() });
        if (!l.sides) delete l.sides;
        await env.LISTS.put(`list:${slug}`, JSON.stringify(l));
        return reply(req, publicView(l));
      }
      return fail(req, 405, "Not allowed.");
    } catch (e) {
      return fail(req, 500, "Something went wrong.");
    }
  },
};

// The admin page: shared lists (newest change first) with View, Hide/Show and Delete, and invite codes for groups.
const ADMIN_PAGE = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Shared lists · State Bill Tracker</title>
<style>
:root { --paper: #f6f8fb; --sheet: #fff; --ink: #14213d; --ink-2: #4a5878; --rule: #d9dfe9; --navy: #1d3b78; --red: #a3302a; color-scheme: light; }
@media (prefers-color-scheme: dark) { :root { --paper: #0f1626; --sheet: #172036; --ink: #e6ebf5; --ink-2: #a3b0c9; --rule: #2c3852; --navy: #8fb0f0; --red: #ef8a80; color-scheme: dark; } }
body { margin: 0; background: var(--paper); color: var(--ink); font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 24px 16px 60px; }
main { max-width: 900px; margin: 0 auto; }
h1 { font-size: 24px; margin: 0 0 4px; } h2 { font-size: 18px; margin: 28px 0 8px; }
.muted { color: var(--ink-2); font-size: 13px; }
input { font: inherit; padding: 6px 8px; border: 1px solid var(--rule); border-radius: 6px; background: var(--sheet); color: var(--ink); }
button { font: inherit; font-size: 14px; padding: 5px 10px; border: 1px solid var(--navy); border-radius: 6px; background: var(--sheet); color: var(--navy); cursor: pointer; }
button.del { border-color: var(--red); color: var(--red); }
table { width: 100%; border-collapse: collapse; background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-size: 13px; color: var(--ink-2); font-weight: 600; }
tr.hid td { opacity: .55; }
td.acts { white-space: nowrap; } td.acts button { margin: 0 4px 4px 0; }
a { color: var(--navy); }
.wrap { overflow-x: auto; }
#msg { min-height: 1.5em; }
</style></head><body><main>
<p class="muted"><b>Shared lists</b> · <a href="/admin/readership/">Readership</a></p>
<h1>Shared lists</h1>
<p class="muted">Watchlists people have shared from State Bill Tracker. Hide a list to take it off the site (you can show it again); Delete removes it for good.</p>
<form id="login" hidden><p><label>Admin password <input type="password" id="key" autocomplete="current-password" size="40"></label> <button>Open</button></p></form>
<p id="msg" class="muted"></p>
<div id="app" hidden>
  <h2>Feedback <span class="muted" id="fbcount"></span></h2>
  <p class="muted">From statebilltracker.org/feedback/. "May quote" means the writer agreed to be quoted on the site with their name.</p>
  <div class="wrap"><table><thead><tr><th>Feedback</th><th>From</th><th>Sent</th><th></th></tr></thead><tbody id="fbrows"></tbody></table></div>
  <h2>Lists</h2>
  <div class="wrap"><table><thead><tr><th>List</th><th>State</th><th>Bills</th><th>Changed</th><th></th></tr></thead><tbody id="rows"></tbody></table></div>
  <h2>Invite codes for groups</h2>
  <p class="muted">A group with a code can give its list a name in the address, an introduction and notes on each bill. Revoking a code hides the group's lists.</p>
  <form id="newcode"><p><label>Group name <input id="group" size="36" placeholder="e.g. League of Women Voters of Ohio"></label> <button>Make a code</button></p></form>
  <div class="wrap"><table><thead><tr><th>Code</th><th>Group</th><th>Made</th><th></th></tr></thead><tbody id="codes"></tbody></table></div>
  <p class="muted"><button type="button" id="logout">Forget the password on this computer</button></p>
</div>
<script>
const SITE = "https://statebilltracker.org/";
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
let KEY = "";
// (Kept for this tab only, and the old saved copy removed: any script on the site could read localStorage. 2026-12-29.)
try { KEY = sessionStorage.getItem("adminKey") || ""; localStorage.removeItem("adminKey"); } catch (e) {}
const msg = (t) => { document.getElementById("msg").textContent = t; };
async function call(method, path, body) {
  const r = await fetch(path, { method, headers: { Authorization: "Bearer " + KEY, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  const d = await r.json().catch(() => ({}));
  if (r.status === 401) { showLogin("That password didn't work."); throw new Error("401"); }
  if (!r.ok) throw new Error(d.error || "Something went wrong.");
  return d;
}
function showLogin(t) { document.getElementById("login").hidden = false; document.getElementById("app").hidden = true; msg(t || ""); }
async function load() {
  msg("Loading…");
  const [lists, codes, fb] = await Promise.all([call("GET", "/admin/lists"), call("GET", "/admin/codes"), call("GET", "/admin/feedback").catch(() => ({ items: [], unread: 0 }))]);
  const e_ = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  document.getElementById("fbcount").textContent = fb.items.length ? fb.unread + " new of " + fb.items.length : "none yet";
  document.getElementById("fbrows").innerHTML = fb.items.map((x) => '<tr class="' + (x.read ? "hid" : "") + '"><td><b>' + (x.kind === "idea" ? "Idea" : "How they use it") + '</b>' + (x.quote ? ' · <b>may quote</b>' : "") + '<br>' + e_(x.message).replace(/\n/g, "<br>") + '</td><td>' + [x.name, x.role, x.state.toUpperCase(), x.email ? '<a href="mailto:' + e_(x.email) + '">' + e_(x.email) + '</a>' : ""].filter(Boolean).map((v, i) => i === 3 ? v : e_(v)).join("<br>") + '</td><td>' + e_(x.at.slice(0, 10)) + '</td><td class="acts">' + (x.read ? "" : '<button data-fbread="' + x.id + '">Mark read</button>') + '<button class="del" data-fbdel="' + x.id + '">Delete</button></td></tr>').join("");
  document.getElementById("login").hidden = true; document.getElementById("app").hidden = false;
  lists.sort((a, b) => (b.updated || "").localeCompare(a.updated || ""));
  document.getElementById("rows").innerHTML = lists.length ? lists.map((l) => '<tr class="' + (l.hidden ? "hid" : "") + '"><td><b>' + esc(l.title || "(no title)") + "</b>"
    + (l.group ? '<br><span class="muted">' + esc(l.group) + "</span>" : "") + (l.views ? '<br><span class="muted">opened ' + l.views.total + " times, " + l.views.week + " this week</span>" : "")
    + (l.hidden ? '<br><span class="muted">Hidden</span>' : "") + "</td><td>" + (l.state === "all" ? ((l.states || []).length === 1 ? esc(l.states[0].toUpperCase()) : (l.states || []).length ? esc(l.states.map((x) => x.toUpperCase()).join(", ")) : "Several") : esc((l.state || "").toUpperCase())) + "</td><td>" + l.bills + "</td><td>" + esc((l.updated || "").slice(0, 10)) + '</td><td class="acts">'
    + '<a href="' + SITE + (l.by ? esc(l.by) : "list/" + esc(l.slug)) + '" target="_blank" rel="noopener">View</a> '
    + '<button type="button" data-hide="' + esc(l.slug) + '" data-to="' + (l.hidden ? "0" : "1") + '">' + (l.hidden ? "Show" : "Hide") + "</button>"
    + '<button type="button" class="del" data-del="' + esc(l.slug) + '" data-title="' + esc(l.title) + '">Delete</button></td></tr>').join("")
    : '<tr><td colspan="5" class="muted">No shared lists yet.</td></tr>';
  codes.sort((a, b) => (b.created || "").localeCompare(a.created || ""));
  document.getElementById("codes").innerHTML = codes.length ? codes.map((c) => "<tr><td><code>" + esc(c.code) + "</code></td><td>" + esc(c.group) + (c.active ? "" : ' <span class="muted">(revoked)</span>') + "</td><td>"
    + esc((c.created || "").slice(0, 10)) + '</td><td class="acts">' + (c.active ? '<button type="button" class="del" data-revoke="' + esc(c.code) + '" data-group="' + esc(c.group) + '">Revoke</button>' : "") + "</td></tr>").join("")
    : '<tr><td colspan="4" class="muted">No codes yet.</td></tr>';
  msg(lists.length + " shared list" + (lists.length === 1 ? "" : "s") + ".");
}
document.getElementById("login").addEventListener("submit", (e) => {
  e.preventDefault(); KEY = document.getElementById("key").value.trim();
  try { sessionStorage.setItem("adminKey", KEY); } catch (err) {}
  load().catch((err) => { if (err.message !== "401") msg(err.message); });
});
document.getElementById("logout").addEventListener("click", () => { try { localStorage.removeItem("adminKey"); sessionStorage.removeItem("adminKey"); } catch (e) {} KEY = ""; showLogin("Forgotten on this computer."); });
document.getElementById("newcode").addEventListener("submit", async (e) => {
  e.preventDefault(); const g = document.getElementById("group").value.trim(); if (!g) return;
  try { const r = await call("POST", "/admin/codes", { group: g }); document.getElementById("group").value = ""; await load(); msg("Code for " + r.group + ": " + r.code + ". Send it to them; they enter it when they share their list."); } catch (err) { if (err.message !== "401") msg(err.message); }
});
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-hide], button[data-del], button[data-revoke], button[data-fbread], button[data-fbdel]");
  if (!b) return;
  try {
    if (b.dataset.fbread) await call("PUT", "/admin/feedback", { read: [b.dataset.fbread] });
    if (b.dataset.fbdel) { if (!confirm("Delete this feedback for good?")) return; await call("DELETE", "/admin/feedback/" + b.dataset.fbdel); }
    if (b.dataset.hide) await call("PUT", "/admin/lists/" + b.dataset.hide, { hidden: b.dataset.to === "1" });
    if (b.dataset.del) { if (!confirm("Delete “" + b.dataset.title + "” for good? This can't be undone.")) return; await call("DELETE", "/admin/lists/" + b.dataset.del); }
    if (b.dataset.revoke) { if (!confirm("Revoke the code for " + b.dataset.group + "? Their lists will be hidden.")) return; await call("DELETE", "/admin/codes/" + b.dataset.revoke); }
    await load();
  } catch (err) { if (err.message !== "401") msg(err.message); }
});
if (KEY) load().catch((err) => { if (err.message !== "401") msg(err.message); }); else showLogin();
</script></main></body></html>`;
