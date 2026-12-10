// The lists Worker's GET /by (2026-12-10), behind /sitemap-lists.xml: groups' visible lists only, never a list shared by
// its link alone, a hidden one, or a revoked group's. Usage: node test/lists_sitemap_check.mjs   (no network)
import assert from "node:assert/strict";
const worker = (await import(new URL("../lists_worker/src/index.js", import.meta.url).pathname)).default;
const L = (slug, code, more = {}) => JSON.stringify({ slug, code, title: "t", bills: [], hidden: false, ...more });
const kv = new Map(Object.entries({
  "code:G": JSON.stringify({ group: "G", active: true }), "code:R": JSON.stringify({ group: "R", active: false }),
  "list:one": L("one", "G", { gslug: "g", short: "earth" }), "list:two": L("two", "G"), "list:hid": L("hid", "G", { hidden: true }),
  "list:rev": L("rev", "R"), "list:anon": L("anon", ""),
  "by:g": JSON.stringify({ group: "G", lists: ["one", "two", "hid", "gone"], names: { earth: "one" } }),
  "by:r": JSON.stringify({ group: "R", lists: ["rev"], names: {} }),
}));
const LISTS = { get: async (k) => kv.get(k) ?? null,
  list: async ({ prefix, cursor }) => { const ks = [...kv.keys()].filter((k) => k.startsWith(prefix)); // (a page each)
    const i = +(cursor || 0); return { keys: ks.slice(i, i + 1).map((name) => ({ name })), list_complete: i + 1 >= ks.length, cursor: String(i + 1) }; } };
const r = await worker.fetch(new Request("https://w.test/by"), { LISTS }, { waitUntil() {} });
assert.equal(r.status, 200);
assert.deepEqual((await r.json()).pages, ["by/g", "by/g/earth", "list/two"]);
console.log("lists_sitemap_check: ok");
