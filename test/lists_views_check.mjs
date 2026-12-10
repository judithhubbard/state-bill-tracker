// A group list's "opened N times" (lists_worker/src/index.js, countsAsView, 2026-12-09): a person's read counts; the
// list's editors (X-Edit-Key), the site's owner (the admin token), our scripts (User-Agent statebilltracker-admin), the
// link previews and programs (no Accept-Language, a bot's or a library's User-Agent) don't. The answer is the same either way.
// Usage: node test/lists_views_check.mjs   (no network: the Worker's KV is a stand-in; the token below is a test value)
import assert from "node:assert/strict";

const ROOT = new URL("..", import.meta.url).pathname;
const worker = (await import(ROOT + "lists_worker/src/index.js")).default;
let failed = 0;
async function check(name, fn) {
  try { await fn(); console.log(`ok   ${name}`); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message.split("\n").join("\n     ")}`); }
}
async function sha256(s) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)); return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join(""); }

const SLUG = "abc234defg", PLAIN = "xyz234defg";
const BROWSER = { "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15", "Accept-Language": "en-US,en;q=0.9" };
async function store() {
  const list = (slug, code) => ({ slug, state: "all", session: 0, title: "A list", bills: ["nj:2026:A1"], code, hidden: false, updated: "2026-01-01T00:00:00.000Z" });
  const kv = new Map([
    [`list:${SLUG}`, JSON.stringify({ ...list(SLUG, "GRP1"), group: "A group", gslug: "a-group", short: "earth", editHash: await sha256("key") })],
    [`list:${PLAIN}`, JSON.stringify({ ...list(PLAIN, ""), editHash: await sha256("key2") })],
    ["code:GRP1", JSON.stringify({ group: "A group", slug: "a-group", active: true })],
    ["by:a-group", JSON.stringify({ group: "A group", names: { earth: SLUG } })],
  ]);
  const env = { ADMIN_TOKEN: "test-admin-token", LISTS: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => void kv.set(k, v), delete: async (k) => void kv.delete(k), list: async () => ({ keys: [], list_complete: true }) } };
  const get = async (path, headers) => {
    const waits = [];
    const r = await worker.fetch(new Request(`https://w.test${path}`, { headers }), env, { waitUntil: (p) => waits.push(p) });
    await Promise.all(waits);
    return { status: r.status, body: await r.json() };
  };
  return { kv, get, views: (s = SLUG) => JSON.parse(kv.get(`views:${s}`) || "null")?.total || 0 };
}

await check("a person's read counts, at /lists/<slug> and at /by/<group>/<short>", async () => {
  const { get, views } = await store();
  assert.equal((await get(`/lists/${SLUG}`, BROWSER)).status, 200);
  assert.equal(views(), 1);
  assert.equal((await get(`/by/a-group/earth`, BROWSER)).status, 200);
  assert.equal(views(), 2);
});

await check("not counted: the editors, the owner's token, our scripts, previews, programs and bots", async () => {
  const { get, views } = await store();
  const cases = {
    "edit key": { ...BROWSER, "X-Edit-Key": "key" },
    "admin token": { ...BROWSER, Authorization: "Bearer test-admin-token" },
    "admin User-Agent": { ...BROWSER, "User-Agent": "statebilltracker-admin" },
    "link preview": { ...BROWSER, "X-Link-Preview": "1" },
    "no Accept-Language": { "User-Agent": BROWSER["User-Agent"] },
    "no User-Agent": { "Accept-Language": "en" },
    "Googlebot": { ...BROWSER, "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)" },
    "headless Chrome": { ...BROWSER, "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/120.0.0.0 Safari/537.36" },
    "Python": { ...BROWSER, "User-Agent": "Python-urllib/3.12" },
    "curl": { "User-Agent": "curl/8.4.0", "Accept": "*/*" },
  };
  for (const [name, h] of Object.entries(cases)) {
    assert.equal((await get(`/lists/${SLUG}`, h)).status, 200, name);
    assert.equal((await get(`/by/a-group/earth`, h)).status, 200, name);
    assert.equal(views(), 0, `${name} was counted`);
  }
});

await check("a wrong edit key or a wrong token still counts as a person's read", async () => {
  const { get, views } = await store();
  await get(`/lists/${SLUG}`, { ...BROWSER, "X-Edit-Key": "wrong" });
  await get(`/lists/${SLUG}`, { ...BROWSER, Authorization: "Bearer wrong" });
  await get(`/lists/${SLUG}`, { ...BROWSER, "X-Edit-Key": "key2" });
  assert.equal(views(), 3);
});

await check("the answer is the same whoever reads it", async () => {
  const { get } = await store();
  const a = (await get(`/lists/${SLUG}`, BROWSER)).body;
  for (const h of [{ ...BROWSER, "X-Edit-Key": "key" }, { "User-Agent": "statebilltracker-admin" }, {}, { ...BROWSER, Authorization: "Bearer test-admin-token" }])
    assert.deepEqual((await get(`/lists/${SLUG}`, h)).body, a);
  assert.ok(!("views" in a) && !("editHash" in a) && !("code" in a), "nothing private in the answer");
});

await check("lists without a group aren't counted at all", async () => {
  const { get, views } = await store();
  assert.equal((await get(`/lists/${PLAIN}`, BROWSER)).status, 200);
  assert.equal(views(PLAIN), 0);
});

await check("the editors' view count reads the people's openings only", async () => {
  const { get } = await store();
  await get(`/lists/${SLUG}`, BROWSER);
  await get(`/lists/${SLUG}`, { "User-Agent": "statebilltracker-admin" });
  const r = await get(`/lists/${SLUG}/views`, { "X-Edit-Key": "key" });
  assert.equal(r.status, 200);
  assert.equal(r.body.total, 1);
  assert.equal(r.body.week, 1);
});

if (failed) { console.log(`${failed} failed.`); process.exit(1); }
console.log("List views: only people's reads count, not editors, the owner, scripts or bots.");
