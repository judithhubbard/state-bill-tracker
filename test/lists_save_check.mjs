// What a named list's save sends (lists_pages/named.js) and what the lists Worker keeps (lists_worker/src/index.js).
// 2026-12-09: the owner pasted her list's key into Your bills' "Have a list's key?"; Your bills kept the list without its
// sections, sides and order and with a signature in another form, so the next page sent it straight back: its 11
// headings gone and its 4 unsided bills turned to support. These checks keep that from happening again.
// Usage: node test/lists_save_check.mjs   (no network: fetch and the Worker's KV are stand-ins)
import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const ROOT = new URL("..", import.meta.url).pathname;
let failed = 0;
// (Objects made inside the stand-in page come from another realm: compared as JSON.)
const eq = (a, b, m) => assert.equal(JSON.stringify(a), JSON.stringify(b), m);
async function check(name, fn) {
  try { await fn(); console.log(`ok   ${name}`); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message.split("\n").join("\n     ")}`); }
}

// ---- The page side: named.js in a stand-in page ----
function page(server) {
  const store = new Map(), sent = [];
  const localStorage = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  const fetch = async (url, o = {}) => {
    if ((o.method || "GET") === "PUT") { sent.push(JSON.parse(o.body)); return { ok: true, status: 200, json: async () => ({}) }; }
    return { ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(server)) };
  };
  const ctx = { localStorage, fetch, setTimeout: (f) => { Promise.resolve().then(f); return 0; }, clearTimeout: () => {}, addEventListener: () => {},
    document: { querySelectorAll: () => [], head: { appendChild: () => {} }, createElement: () => ({}), addEventListener: () => {} }, CSS: { escape: (s) => s }, Date, JSON, Promise, console };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(readFileSync(ROOT + "lists_pages/named.js", "utf8"), ctx);
  return { NL: ctx.NamedLists, store, sent, lists: () => JSON.parse(store.get("abt:lists") || "{}") };
}
const settle = () => new Promise((r) => setTimeout(r, 20));

// A group's list like the owner's: sides kept, headings, some bills with no side.
const SERVER = {
  slug: "i3mzzr4vd2", state: "all", session: 0, title: "Earth and environment bills I'm watching", group: "A group", sides: 1,
  bills: ["+ca:2025:AB1", "il:2025:SB2842", "-ny:2025:S55", "mo:2027:HB41", "+nj:2026:A9", "sd:2025:HB1052", "tx:2027:HB529"],
  sections: [{ title: "Water", first: "ca:2025:AB1" }, { title: "Air", first: "nj:2026:A9" }],
  intro: "Why these", notes: { "ca:2025:AB1": "good" }, updated: "2026-12-09T01:00:00.000Z",
};
const UNSIDED = ["il:2025:SB2842", "mo:2027:HB41", "sd:2025:HB1052", "tx:2027:HB529"];

await check("a list taken from the Worker is kept whole and not sent back", async () => {
  const { NL, store, sent } = page(SERVER);
  const l = NL.fromWorker(SERVER, { slug: SERVER.slug, editKey: "k" });
  store.set("abt:lists", JSON.stringify({ [SERVER.slug]: l }));
  const p = NL.payload(NL.read()[SERVER.slug]);
  eq(p.sections, SERVER.sections);
  eq(p.bills, SERVER.bills, "unsided bills stay unsided");
  assert.equal(NL.sig(p), l.saved, "nothing to send");
  NL.setApi("https://api.test"); await settle();
  assert.equal(sent.length, 0);
});

await check("a copy kept in the old form (Your bills' key box) is rebuilt from the Worker, never sent as it stands", async () => {
  const { NL, store, sent, lists } = page(SERVER);
  const p = { title: SERVER.title, bills: SERVER.bills, intro: SERVER.intro, notes: SERVER.notes };
  store.set("abt:lists", JSON.stringify({ [SERVER.slug]: { slug: SERVER.slug, editKey: "k", ...p, group: SERVER.group, saved: JSON.stringify([p.title, p.bills, p.intro, p.notes]), updated: SERVER.updated } }));
  assert.ok(NL.stale(NL.read()[SERVER.slug]));
  eq(NL.read()[SERVER.slug].bills, SERVER.bills, "no side read as support");
  NL.setApi("https://api.test"); await settle();
  assert.equal(sent.length, 0, "nothing changed here: nothing sent");
  const now = lists()[SERVER.slug];
  eq(now.sections, SERVER.sections);
  eq(now.bills, SERVER.bills);
  assert.ok(!NL.stale(now));
});

await check("a change made to an old-form copy goes out with the list's headings and sides", async () => {
  const { NL, store, sent } = page(SERVER);
  const p = { title: SERVER.title, bills: SERVER.bills, intro: SERVER.intro, notes: SERVER.notes };
  store.set("abt:lists", JSON.stringify({ [SERVER.slug]: { slug: SERVER.slug, editKey: "k", ...p, bills: [...p.bills, "wa:2025:HB7"], group: SERVER.group, saved: JSON.stringify([p.title, p.bills, p.intro, p.notes]) } }));
  NL.setApi("https://api.test"); await settle(); await settle();
  assert.equal(sent.length, 1);
  eq(sent[0].sections, SERVER.sections);
  eq(sent[0].bills, [...SERVER.bills, "wa:2025:HB7"]);
  for (const c of UNSIDED) assert.ok(sent[0].bills.includes(c), `${c} keeps no side`);
});

await check("a newer copy on the Worker replaces an unchanged one; changes here wait to be sent", async () => {
  const { NL } = page(SERVER);
  const mine = NL.fromWorker({ ...SERVER, sections: [] }, { slug: SERVER.slug, editKey: "k" });
  const m = NL.merge(mine, SERVER);
  eq(m.sections, SERVER.sections);
  assert.equal(NL.merge({ ...mine, title: "Changed here" }, SERVER), null);
  assert.equal(NL.merge(NL.fromWorker(SERVER, {}), SERVER), null);
});

await check("Your bills keeps a pasted key's list with NamedLists.fromWorker", async () => {
  const yb = readFileSync(ROOT + "lists_pages/yourbills.html", "utf8");
  const fn = yb.slice(yb.indexOf("async function connectNamed"), yb.indexOf("async function connectNamed") + 600);
  assert.match(fn, /NamedLists\.fromWorker\(/);
  assert.doesNotMatch(yb, /saved: JSON\.stringify\(\[p\.title, p\.bills, p\.intro, p\.notes\]\)/);
});

// ---- The Worker side ----
const worker = (await import(ROOT + "lists_worker/src/index.js")).default;
async function sha256(s) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join(""); }
async function put(stored, body) {
  const kv = new Map([[`list:${stored.slug}`, JSON.stringify({ ...stored, editHash: await sha256("key"), code: "", updated: "2026-01-01T00:00:00.000Z" })]]);
  const env = { LISTS: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => void kv.set(k, v), delete: async (k) => void kv.delete(k), list: async () => ({ keys: [], list_complete: true }) } };
  const r = await worker.fetch(new Request(`https://w.test/lists/${stored.slug}`, { method: "PUT", headers: { "X-Edit-Key": "key", "Content-Type": "application/json" }, body: JSON.stringify(body) }), env, {});
  assert.equal(r.status, 200, await r.clone().text());
  return JSON.parse(kv.get(`list:${stored.slug}`));
}
const STORED = { ...SERVER, group: "" , notes: {}, intro: "" };
const bodyOf = (o) => ({ state: "all", sides: 1, title: STORED.title, bills: STORED.bills, intro: "", notes: {}, sections: STORED.sections, order: "", ...o });

await check("Worker: a save with no headings keeps the list's headings", async () => {
  eq((await put(STORED, bodyOf({ sections: [] }))).sections, STORED.sections);
  const b = bodyOf({}); delete b.sections;
  eq((await put(STORED, b)).sections, STORED.sections);
});
await check("Worker: taking the last heading off (dropSections) is kept", async () => {
  eq((await put(STORED, bodyOf({ sections: [], dropSections: true }))).sections, []);
});
await check("Worker: headings whose bills went go with them", async () => {
  eq((await put(STORED, bodyOf({ bills: ["il:2025:SB2842"], sections: [] }))).sections, []);
});
await check("Worker: every unsided bill turned to support at once keeps no side", async () => {
  const l = await put(STORED, bodyOf({ bills: STORED.bills.map((c) => (/^[-+]/.test(c) ? c : "+" + c)) }));
  eq(l.bills, STORED.bills);
});
await check("Worker: one bill given support is kept", async () => {
  const bills = STORED.bills.map((c) => (c === "il:2025:SB2842" ? "+" + c : c));
  eq((await put(STORED, bodyOf({ bills }))).bills, bills);
});

if (failed) { console.log(`${failed} failed.`); process.exit(1); }
console.log("Lists' saves keep sections and sides.");
