// Suggestions to a list's author (lists_worker/src/index.js, 2026-12-09): anyone may send one, only the list's editors read
// them, and the spam checks hold (the hidden field, links, the limits a day). No address is kept with a suggestion.
// Usage: node test/lists_suggest_check.mjs   (no network: the Worker's KV is a stand-in)
import assert from "node:assert/strict";

const ROOT = new URL("..", import.meta.url).pathname;
const worker = (await import(ROOT + "lists_worker/src/index.js")).default;
let failed = 0;
async function check(name, fn) {
  try { await fn(); console.log(`ok   ${name}`); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message.split("\n").join("\n     ")}`); }
}
async function sha256(s) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join(""); }

const SLUG = "abc234defg";
async function store() {
  const kv = new Map([[`list:${SLUG}`, JSON.stringify({ slug: SLUG, state: "all", session: 0, title: "A list", bills: ["nj:2026:A1"], editHash: await sha256("key"),
    code: "", hidden: false, updated: "2026-01-01T00:00:00.000Z" })]]);
  const env = { LISTS: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => void kv.set(k, v), delete: async (k) => void kv.delete(k), list: async () => ({ keys: [], list_complete: true }) } };
  const call = async (method, path, { body, key, ip = "203.0.113.5" } = {}) => {
    const headers = { "Content-Type": "application/json", "CF-Connecting-IP": ip, ...(key ? { "X-Edit-Key": key } : {}) };
    const r = await worker.fetch(new Request(`https://w.test${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined }), env, { waitUntil() {} });
    return { status: r.status, body: await r.json().catch(() => ({})) };
  };
  return { kv, call, saved: () => JSON.parse(kv.get(`suggest:${SLUG}`) || "null") };
}
const GOOD = { message: "Have a look at this one.", state: "ca", bill: "AB 12", name: "Sam", email: "sam@example.org" };

await check("a suggestion is kept for the list, without the sender's address", async () => {
  const { call, saved, kv } = await store();
  const r = await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD });
  assert.equal(r.status, 201, JSON.stringify(r.body));
  const s = saved();
  assert.equal(s.items.length, 1);
  const x = s.items[0];
  assert.deepEqual([x.message, x.state, x.bill, x.name, x.email, x.read], [GOOD.message, "ca", "AB 12", "Sam", "sam@example.org", false]);
  assert.ok(!JSON.stringify(s).includes("203.0.113.5"), "no address with the suggestion");
  for (const k of kv.keys()) assert.ok(!k.includes("203.0.113.5"), `no raw address in a key: ${k}`);
});

await check("the hidden field (honeypot) filled in: answered, kept nowhere", async () => {
  const { call, saved } = await store();
  const r = await call("POST", `/lists/${SLUG}/suggest`, { body: { ...GOOD, website: "http://spam.example" } });
  assert.equal(r.status, 200);
  assert.equal(saved(), null);
});

await check("refused: no message, no state, too long, too many links, a bad email", async () => {
  const { call, saved } = await store();
  for (const b of [{ ...GOOD, message: "  " }, { ...GOOD, state: "" }, { ...GOOD, state: "zz" }, { ...GOOD, message: "x".repeat(1001) },
    { ...GOOD, message: "see https://a.example and https://b.example" }, { ...GOOD, name: "www.spam.example" }, { ...GOOD, email: "not an email" }]) {
    const r = await call("POST", `/lists/${SLUG}/suggest`, { body: b });
    assert.equal(r.status, 400, JSON.stringify(b));
  }
  assert.equal(saved(), null);
  assert.equal((await call("POST", `/lists/${SLUG}/suggest`, { body: { ...GOOD, message: "One link: https://a.example", state: "dc" } })).status, 201, "one link and DC are fine");
  assert.equal((await call("POST", `/lists/nosuchlist/suggest`, { body: GOOD })).status, 404);
});

await check("five a day from one address to one list; another address still can", async () => {
  const { call, saved } = await store();
  for (let i = 0; i < 5; i++) assert.equal((await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD })).status, 201);
  assert.equal((await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD })).status, 429);
  assert.equal((await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD, ip: "198.51.100.7" })).status, 201);
  assert.equal(saved().items.length, 6);
});

await check("a cap a day for each list, whatever the address", async () => {
  const { call } = await store();
  let last = 0;
  for (let i = 0; i < 41; i++) last = (await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD, ip: `10.0.0.${i}` })).status;
  assert.equal(last, 429);
});

await check("only the list's editors read, mark read and delete them", async () => {
  const { call } = await store();
  await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD });
  await call("POST", `/lists/${SLUG}/suggest`, { body: { ...GOOD, message: "Second" } });
  assert.equal((await call("GET", `/lists/${SLUG}/suggestions`)).status, 403);
  assert.equal((await call("GET", `/lists/${SLUG}/suggestions`, { key: "wrong" })).status, 403);
  const list = (await call("GET", `/lists/${SLUG}`)).body;
  assert.ok(!JSON.stringify(list).includes("sam@example.org"), "never in the public list");
  const r = await call("GET", `/lists/${SLUG}/suggestions`, { key: "key" });
  assert.equal(r.status, 200);
  assert.equal(r.body.unread, 2);
  assert.equal(r.body.items[0].message, "Second", "newest first");
  const [a, b] = r.body.items.map((x) => x.id);
  assert.equal((await call("PUT", `/lists/${SLUG}/suggestions`, { body: { read: [a] } })).status, 403);
  assert.equal((await call("PUT", `/lists/${SLUG}/suggestions`, { body: { read: [a] }, key: "key" })).body.unread, 1);
  assert.equal((await call("DELETE", `/lists/${SLUG}/suggestions/${b}`)).status, 403);
  const d = await call("DELETE", `/lists/${SLUG}/suggestions/${b}`, { key: "key" });
  assert.deepEqual(d.body.items.map((x) => x.id), [a]);
  assert.equal(d.body.unread, 0);
});

await check("at most 200 kept, the newest", async () => {
  const { call, kv, saved } = await store();
  kv.set(`suggest:${SLUG}`, JSON.stringify({ items: Array.from({ length: 200 }, (_, i) => ({ id: `old${i}`, message: "old", read: true })), day: "", n: 0 }));
  await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD });
  const s = saved();
  assert.equal(s.items.length, 200);
  assert.equal(s.items[0].message, GOOD.message);
  assert.equal(s.items[199].id, "old198");
});

await check("deleting the list deletes its suggestions", async () => {
  const { call, saved } = await store();
  await call("POST", `/lists/${SLUG}/suggest`, { body: GOOD });
  assert.equal((await call("DELETE", `/lists/${SLUG}`, { key: "key" })).status, 200);
  assert.equal(saved(), null);
});

if (failed) { console.log(`${failed} failed.`); process.exit(1); }
console.log("Suggestions to a list's author: kept private, spam checks hold.");
