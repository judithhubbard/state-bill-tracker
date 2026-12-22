// Feedback to the site (lists_worker/src/index.js, 2026-12-22): anyone may send a testimonial or an idea from /feedback/,
// only the owner reads it (the admin token), the spam checks hold, and no address is kept with it.
// Usage: node test/lists_feedback_check.mjs   (no network: the Worker's KV is a stand-in)
import assert from "node:assert/strict";

const ROOT = new URL("..", import.meta.url).pathname;
const worker = (await import(ROOT + "lists_worker/src/index.js")).default;
let failed = 0;
async function check(name, fn) {
  try { await fn(); console.log(`ok   ${name}`); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message.split("\n").join("\n     ")}`); }
}
function store() {
  const kv = new Map();
  const env = { ADMIN_TOKEN: "admintoken", LISTS: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => void kv.set(k, v), delete: async (k) => void kv.delete(k), list: async () => ({ keys: [], list_complete: true }) } };
  const call = async (method, path, { body, admin, ip = "203.0.113.5" } = {}) => {
    const headers = { "Content-Type": "application/json", "CF-Connecting-IP": ip, ...(admin ? { Authorization: `Bearer ${admin}` } : {}) };
    const r = await worker.fetch(new Request(`https://w.test${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined }), env, { waitUntil() {} });
    return { status: r.status, body: await r.json().catch(() => ({})) };
  };
  return { kv, call, saved: () => JSON.parse(kv.get("feedback") || "null") };
}
const GOOD = { kind: "use", message: "I check it every morning for my committee's bills.", name: "Sam Lee", role: "Legislative aide", state: "nc", email: "sam@example.org", quote: true };

await check("a testimonial is kept, without the sender's address", async () => {
  const { call, saved, kv } = await store();
  const r = await call("POST", "/feedback", { body: GOOD });
  assert.equal(r.status, 201, JSON.stringify(r.body));
  const x = saved().items[0];
  assert.deepEqual([x.kind, x.message, x.name, x.role, x.state, x.email, x.quote, x.read], ["use", GOOD.message, "Sam Lee", "Legislative aide", "nc", "sam@example.org", true, false]);
  assert.ok(!JSON.stringify(saved()).includes("203.0.113.5"));
  for (const k of kv.keys()) assert.ok(!k.includes("203.0.113.5"), k);
});

await check("an idea; may-quote needs a name; an unknown state is dropped, not refused", async () => {
  const { call, saved } = await store();
  assert.equal((await call("POST", "/feedback", { body: { kind: "idea", message: "Add hearing videos.", quote: true, state: "zz" } })).status, 201);
  const x = saved().items[0];
  assert.deepEqual([x.kind, x.quote, x.state], ["idea", false, ""]);
});

await check("the hidden field filled in: answered, kept nowhere; refused: empty, too long, links, a bad email", async () => {
  const { call, saved } = await store();
  assert.equal((await call("POST", "/feedback", { body: { ...GOOD, website: "http://spam.example" } })).status, 200);
  assert.equal(saved(), null);
  for (const b of [{ ...GOOD, message: " " }, { ...GOOD, message: "x".repeat(2001) }, { ...GOOD, message: "https://a.example https://b.example" },
    { ...GOOD, name: "www.spam.example" }, { ...GOOD, email: "nope" }]) assert.equal((await call("POST", "/feedback", { body: b })).status, 400, JSON.stringify(b));
  assert.equal(saved(), null);
});

await check("five a day from one address; another address still can", async () => {
  const { call } = await store();
  for (let i = 0; i < 5; i++) assert.equal((await call("POST", "/feedback", { body: GOOD })).status, 201);
  assert.equal((await call("POST", "/feedback", { body: GOOD })).status, 429);
  assert.equal((await call("POST", "/feedback", { body: GOOD, ip: "198.51.100.7" })).status, 201);
});

await check("only the admin token reads, marks read and deletes", async () => {
  const { call } = await store();
  await call("POST", "/feedback", { body: GOOD });
  assert.equal((await call("GET", "/admin/feedback")).status, 401);
  assert.equal((await call("GET", "/admin/feedback", { admin: "wrong" })).status, 401);
  const g = await call("GET", "/admin/feedback", { admin: "admintoken" });
  assert.equal(g.status, 200);
  assert.equal(g.body.unread, 1);
  const id = g.body.items[0].id;
  assert.equal((await call("PUT", "/admin/feedback", { admin: "admintoken", body: { read: [id] } })).body.unread, 0);
  assert.equal((await call("DELETE", `/admin/feedback/${id}`, { admin: "admintoken" })).body.items.length, 0);
});

console.log(failed ? `${failed} failing` : "Feedback: all good");
process.exit(failed ? 1 : 0);
