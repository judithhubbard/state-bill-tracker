// The bill emails' Worker (alerts_worker/), run here on a database in memory, with the email service and the site's
// data made up: nothing is sent. Usage: node test/alerts_check.mjs [--show]   (needs Node 22.5 or later; skipped otherwise)
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
let sqlite;
try { sqlite = await import("node:sqlite"); } catch (e) { console.log("alerts_check: skipped (this Node has no sqlite)"); process.exit(0); }
const root = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "alerts"));
fs.writeFileSync(path.join(tmp, "package.json"), '{"type":"module"}');
for (const f of ["index.js", "mail.js"]) fs.copyFileSync(path.join(root, "alerts_worker/src", f), path.join(tmp, f));
const W = await import(path.join(tmp, "index.js"));
const db = new sqlite.DatabaseSync(":memory:");
db.exec(fs.readFileSync(path.join(root, "alerts_worker/schema.sql"), "utf8"));
const stmt = (sql, args = []) => ({ sql, args, bind: (...a) => stmt(sql, a),
  all: async () => ({ results: go(sql, args) }), first: async () => go(sql, args)[0] || null, run: async () => go(sql, args) });
function go(sql, args) {
  // (D1's ?1 may be used twice: sqlite takes them by name.)
  const p = db.prepare(sql);
  if (/\?\d/.test(sql)) return p.all(Object.fromEntries(args.map((a, i) => [`?${i + 1}`, a])));
  return p.all(...args);
}
const env = { LINK_SECRET: "test", LISTS: { fetch: async (u) => { const l = lists[String(u).split("/").pop()]; return l ? new Response(JSON.stringify(l)) : new Response("", { status: 404 }); } }, ALLOW: "ann@example.com", DAILY_CAP: "95", DB: { prepare: (s) => stmt(s), batch: async (a) => { for (const x of a) await x.run(); } } };
let sent = [], files = {}, mfiles = {}, rfiles = {};
const lists = { earth: { title: "Earth list", state: "all", bills: ["-ny:2025:S500", "+us:2025:HR1"] }, ohio: { title: "Ohio", state: "oh", session: 2025, bills: ["HB7"] } };
globalThis.fetch = async (u, o) => {
  if (String(u).includes("resend")) { sent.push(...JSON.parse(o.body)); return new Response("{}"); }
  const st = String(u).match(/org\/(..)\/data/)[1];
  // (A state's status index and its member pieces, for the legislators followed: build_data.py's write_members().)
  if (/\/data\/refiled\.json$/.test(u)) return rfiles[st] ? new Response(JSON.stringify(rfiles[st])) : new Response("", { status: 404 });
  if (/\/data\/status\.json$/.test(u)) return mfiles[st] ? new Response(JSON.stringify(mfiles[st].index)) : new Response("", { status: 404 });
  if (/\/data\/v\//.test(u)) { const x = mfiles[st]?.pieces[String(u).split("/").pop()]; return x ? new Response(JSON.stringify(x)) : new Response("", { status: 404 }); }
  return files[st] ? new Response(JSON.stringify(files[st])) : new Response("", { status: 404 });
};
const call = (p, body, o = {}) => W.default.fetch(new Request(`https://statebilltracker.org${p}`, { method: body === undefined ? "GET" : "POST", headers: { "CF-Connecting-IP": o.ip || "1", ...(o.headers || {}) }, body: typeof body === "object" && !(body instanceof FormData) ? JSON.stringify(body) : body }), env);
let bad = 0;
const ok = (x, what) => { if (!x) { bad++; console.log("FAIL", what); } };
const D = 864e5, iso = (t) => new Date(t).toISOString().slice(0, 10);

// Sign up, only an allowed address, then confirm.
ok((await call("/emails/signup", { email: "nobody@example.com", bills: [] })).status === 200 && !sent.length, "an address not on the test's list gets nothing");
ok((await call("/emails/signup", { email: "not an address", bills: [] })).status === 400, "a bad address");
await call("/emails/signup", { email: "Ann@Example.com", bills: ["ny:2025:S120", "us:2025:HR1", "bad"] });
ok(sent.length === 1 && sent[0].to[0] === "ann@example.com" && sent[0].html.includes("2 bills on your watchlist"), "the confirming email");
const t = /t=([0-9a-f]+)/.exec(sent[0].text)[1];
ok(db.prepare("SELECT COUNT(*) n FROM people").get().n === 0, "nobody is signed up before confirming");
ok((await call(`/emails/confirm?t=${t}`)).status === 200 && db.prepare("SELECT COUNT(*) n FROM people").get().n === 0, "opening the link alone changes nothing");
const c = await (await call("/emails/confirm", { t })).json();
ok(c.key && c.bills.length === 2, "confirmed");
ok((await call("/emails/confirm", { t: "x" })).status === 404, "a made-up link");
// The morning after tomorrow.
const t0 = Date.now(), day = (k) => Date.parse(`${iso(t0 + k * D)}T11:00:00Z`);
const run = async (k) => { for (let i = 0; i < 12; i++) await W.morning(env, day(k) + i * 3e5); };
files.ny = { 2025: { p: "./", bills: { S120: { n: "S120B", t: "Prohibits ending heat service & power in extreme weather", m: [["pass", iso(t0 - 5 * D), "Passed the Senate"]], x: ["floor", "A vote of the full Assembly"] } } } };
sent = [];
await run(1);
ok(!sent.length, "a step from before the bill was starred isn't sent");
files.ny[2025].bills.S120 = { n: "S120B", t: "Prohibits ending heat service & power in extreme weather", m: [["gov", iso(t0 + D), "Sent to the governor"]], x: ["gov", "The governor signs or vetoes it"], d: iso(t0 + 12 * D) };
files.us = { 2025: { p: "./", bills: { HR1: { n: "HR1", t: "A bill", m: [], x: ["comm", "A vote in the House Rules Committee"], a: [[`${iso(t0 + 9 * D)}T10:30`, "House Rules"]] } } } };
await run(2);
ok(sent.length === 1, `one email for two bills (${sent.length})`);
const m = sent[0] || { subject: "", text: "", html: "", headers: {} };
if (process.argv.includes("--show")) console.log(m.subject + "\n\n" + m.text);
const out = process.argv.find((a) => a.startsWith("--html="));
if (out) fs.writeFileSync(out.slice(7), m.html);
ok(m.subject === "NY S 120B is on the governor’s desk, and 1 more", `subject: ${m.subject}`);
ok(m.html.includes("heat service &amp; power") && m.html.includes("Write to the governor") && m.html.includes("/ny/bill/S120?contact") && m.html.includes("Rules Committee agenda") && m.headers["List-Unsubscribe"], "the email's parts");
await run(2); await run(3);
ok(sent.length === 1, "no step is sent twice");
// A bad data day.
files.ny[2025].bills.S120.m.push(["veto", iso(t0 + 3 * D), "The governor vetoed it"]);
for (let i = 1; i < 700; i++) files.ny[2025].bills[`A${i}`] = { n: `A${i}`, t: "x", m: [["pass", iso(t0 + 3 * D), "Passed the Assembly"]] };
await run(4);
ok(sent.length === 1, "a state with far more news than usual is held a day");
await run(5);
ok(sent.length === 2, "and let through once it's the usual");
// Two bills matched as one: one entry, and the other number's older steps aren't news.
await call("/emails/sync", { key: c.key, add: ["ny:2025:S700", "ny:2025:A700"], remove: [] });
db.prepare("UPDATE bills SET since = ? WHERE bill LIKE '%700'").run(t0 - 9 * D);
const B = files.ny[2025].bills, step7 = ["pass", iso(t0 + 1 * D), "Passed the Senate"];
B.S700 = { n: "S700", t: "Twin", m: [step7], x: ["floor", "x"] }; B.A700 = { n: "A700", t: "Twin", m: [], x: ["floor", "x"] };
await run(6);
sent = sent.slice(0, 2);
delete B.A700; B.S700 = { n: "S700", t: "Twin", m: [step7, ["comm", iso(t0 + 6 * D), "Approved by committee"]], x: ["floor", "x"], o: ["A700"] };
await run(7);
ok(sent.length === 3 && (sent[2].html.match(/Twin/g) || []).length === 1 && !sent[2].text.includes("Passed the Senate"), `matched bills are one entry: ${sent[2]?.text}`);
await call("/emails/sync", { key: c.key, add: [], remove: ["ny:2025:S700", "ny:2025:A700"] });
sent = sent.slice(0, 2); delete B.S700;
// Unstarring, stopping, settings, unsubscribing.
// A list: on, a step on one of its bills (named for the list), a bill added to it, off.
ok((await (await call("/emails/list", { key: c.key, slug: "earth", on: true })).json()).lists.join() === "earth", "a list on");
await call("/emails/list", { key: c.key, slug: "ohio", on: true });
ok(db.prepare("SELECT COUNT(*) n FROM list_bills WHERE bill = 'oh:2025:HB7'").get().n === 1, "a one-state list's bills");
files.ny[2025].bills.S500 = { n: "S500", t: "A list's bill", m: [["comm", iso(t0 + 9 * D), "Approved by committee"]], x: ["floor", "A vote of the full Senate"] };
await run(9);
ok(sent.length === 3 && sent[2].text.includes("NY S 500 (on Earth list)"), "a list's bill moved");
ok(!/oppos/i.test(sent[2]?.text), "no side in it");
lists.earth.bills.push("ny:2025:S501");
await run(10);
ok(sent.length === 4 && sent[3].subject === "A bill was added to Earth list" && sent[3].html.includes("NY S 501"), `a bill added to a list (${sent[3]?.subject})`);
await run(11);
ok(sent.length === 4, "said once");
ok((await (await call(`/emails/settings?k=${encodeURIComponent(c.key)}`)).text()).includes("Earth list"), "settings name the list");
const off = new FormData(); off.set("off", "earth");
await call(`/emails/settings?k=${encodeURIComponent(c.key)}`, off);
ok(db.prepare("SELECT group_concat(slug) s FROM lists").get().s === "ohio", "a list off");
await call("/emails/sync", { key: c.key, add: ["nj:2026:A5"], remove: ["us:2025:HR1"] });
ok(db.prepare("SELECT group_concat(bill) b FROM (SELECT bill FROM bills ORDER BY bill)").get().b === "nj:2026:A5,ny:2025:S120", "a browser's stars");
ok((await call("/emails/sync", { key: `${c.key.slice(0, -1)}${c.key.endsWith("0") ? 1 : 0}`, add: [] })).status === 404, "a made-up key");
const k = encodeURIComponent(c.key);
ok((await (await call(`/emails/stop?k=${k}&b=ny:2025:S120`)).text()).includes("Stop emails about NY S120") && db.prepare("SELECT COUNT(*) n FROM mutes").get().n === 0, "stop: the page alone changes nothing");
await call(`/emails/stop?k=${k}&b=ny:2025:S120`, "");
ok(db.prepare("SELECT COUNT(*) n FROM mutes").get().n === 1, "stop");
const f = new FormData(); f.set("often", "w");
ok((await (await call(`/emails/settings?k=${k}`, f)).text()).includes("Saved") && db.prepare("SELECT often FROM people").get().often === "w", "weekly");
await call(`/emails/unsubscribe?k=${k}`);
ok(db.prepare("SELECT COUNT(*) n FROM people").get().n === 1, "unsubscribe: opening it alone changes nothing");
await call(`/emails/unsubscribe?k=${k}`, "List-Unsubscribe=One-Click");
ok(["people", "bills", "asks", "lists", "mutes"].every((x) => db.prepare(`SELECT COUNT(*) n FROM ${x}`).get().n === 0), "unsubscribed: everything deleted");
ok((await call(`/emails/settings?k=${k}`)).status === 404, "an old link");
// Signing up from a list: that list, and not the stars.
await call("/emails/signup", { email: "ann@example.com", bills: ["ny:2025:S1"], lists: ["earth"] }, { ip: "7" });
const c2 = await (await call("/emails/confirm", { t: /t=([0-9a-f]+)/.exec(sent[sent.length - 1].text)[1] })).json();
ok(c2.stars === false && c2.lists.join() === "earth" && !c2.bills.length, "signed up from a list");
await call("/emails/sync", { key: c2.key, add: ["ny:2025:S1"] });
ok(db.prepare("SELECT COUNT(*) n FROM bills").get().n === 0, "its stars aren't sent");
await call("/emails/list", { key: c2.key, slug: "", on: true }); await call("/emails/sync", { key: c2.key, add: ["ny:2025:S1"] });
ok(db.prepare("SELECT COUNT(*) n FROM bills").get().n === 1, "until they're turned on");
// Signing in on another browser: the same address again gets a sign-in email; its click joins that browser's stars.
env.ALLOW = "ann@example.com bob@example.com";
const tok = () => /t=([0-9a-f]+)/.exec(sent[sent.length - 1].text)[1];
const bobBills = () => db.prepare("SELECT group_concat(bill) b FROM (SELECT b.bill FROM bills b JOIN people p ON p.id = b.person WHERE p.email = 'bob@example.com' ORDER BY b.bill)").get().b || "";
await call("/emails/signup", { email: "bob@example.com", bills: ["ny:2025:S900"] }, { ip: "20" });
ok(sent[sent.length - 1].subject === "Confirm your bill emails", "a new address: the confirming email");
const cb = await (await call("/emails/confirm", { t: tok() })).json();
await call("/emails/signup", { email: "bob@example.com", bills: ["ny:2025:S901"] }, { ip: "21" });
const si1 = sent[sent.length - 1];
ok(si1.subject === "Sign in to your bill emails" && si1.text.includes("the bill on its watchlist to your emails") && si1.text.includes("Yes, sign me in"), `an address signed up already: a sign-in email (${si1.subject})`);
ok(bobBills() === "ny:2025:S900", "the other browser's bill waits for the click");
const cs = await (await call("/emails/confirm", { t: tok() })).json();
ok(cs.again && cs.key === cb.key && bobBills() === "ny:2025:S900,ny:2025:S901", "signed in: both browsers' bills");
ok((await (await call(`/emails/confirm?t=${tok()}`)).text()).includes("You’re signed in on this browser"), "the page's words for signing in");
const kb = encodeURIComponent(cb.key);
ok((await (await call(`/emails/settings?k=${kb}`)).text()).includes("Sign in on this browser"), "settings: sign in on this browser");
const sb = await (await call("/emails/signin", { k: cb.key })).json();
ok(sb.key === cb.key && sb.bills.length === 2 && sb.again, "settings' sign-in");
ok((await call("/emails/signin", { k: "0123456789abcdef0123.x" })).status === 404, "settings' sign-in with a made-up key");
// A meeting moved, then gone from the agenda: said once each, to those told of it.
const N = files.ny[2025].bills, bobSent = () => sent.filter((x) => x.to[0] === "bob@example.com" && /S 90\d/.test(x.subject));
N.S900 = { n: "S900", t: "A hearing bill", m: [], x: ["comm", "A vote in the Senate Health Committee"], a: [[`${iso(t0 + 25 * D)}T10:00`, "Senate Health"]] };
await run(20);
ok(bobSent().length === 1 && bobSent()[0].text.includes("Senate Health Committee agenda"), "a meeting");
N.S900.a = [[`${iso(t0 + 27 * D)}T14:00`, "Senate Health"]];
await run(21);
const mv = bobSent()[1] || { subject: "", text: "" };
ok(/S 900 has a new date/.test(mv.subject) && mv.text.includes("It’s now on the Senate Health Committee agenda for") && mv.text.includes(" at 2 p.m., not "), `moved: ${mv.subject} ${mv.text.split("\n")[2]}`);
// (Ann stars it only now: she wasn't told of the meeting, so its going isn't news to her.)
await call("/emails/sync", { key: c2.key, add: ["ny:2025:S900"] });
db.prepare("UPDATE bills SET since = ? WHERE bill = 'ny:2025:S900' AND person = (SELECT id FROM people WHERE email = 'ann@example.com')").run(day(21) + 36e5 * 4);
delete N.S900;
await run(22);
const gn = bobSent()[2] || { subject: "", text: "" };
ok(/S 900 is no longer on an agenda/.test(gn.subject) && (gn.text.match(/no longer/g) || []).length === 1 && gn.text.includes("It’s no longer on the Senate Health Committee agenda for"), `off: ${gn.subject}`);
ok(!sent.some((x) => x.to[0] === "ann@example.com" && x.text.includes("NY S 900")), "not to someone who wasn't told of it");
await run(23);
ok(bobSent().length === 3, "said once");
// Many meetings gone at once in a state: held, not said.
N.S903 = { n: "S903", t: "x", m: [], a: [] };
for (let i = 0; i < 12; i++) N[`S95${i}`] = { n: `S95${i}`, t: "x", m: [], a: [[`${iso(t0 + 40 * D)}T10:00`, `Committee ${i}`]] };
await call("/emails/sync", { key: cb.key, add: Object.keys(N).filter((k) => /^S95/.test(k)).map((k) => `ny:2025:${k}`) });
await run(24);
const before = sent.length;
for (let i = 0; i < 12; i++) delete N[`S95${i}`];
await run(25);
ok(sent.length === before, "a state's meetings all gone at once aren't said");
await call("/emails/sync", { key: cb.key, remove: Array.from({ length: 12 }, (_, i) => `ny:2025:S95${i}`) });
// Died when the session ended: the number alone in "e", said once.
await call("/emails/sync", { key: cb.key, add: ["ny:2025:S902"] });
files.ny[2025].e = [iso(t0 + 26 * D), "S902 A902"];
await run(26);
const died = sent[sent.length - 1];
ok(died.to[0] === "bob@example.com" && died.subject === "NY S 902 died when the session ended" && died.text.includes("A bill you follow died when the New York session ended") && !died.html.includes("Write to"), `died with the session: ${died.subject}`);
const n0 = sent.length;
await run(27);
ok(sent.length === n0, "said once");
delete files.ny[2025].e;
// A legislator followed (2026-12-12): their bills when first read aren't news; a new one is, and a step on one says whose.
const myrie = (bills) => ({ index: { 2025: { l: true, m: "abcd1234" }, 2023: { l: false } }, pieces: { "2025.abcd1234.m0.json": { myrie: [["myrie", "S", "Zellnor Myrie", "Sen.", bills]] } } });
mfiles.ny = myrie([["S800", iso(t0), 1]]);
await call("/emails/sync", { key: cb.key, madd: ["ny|S|myrie|Zellnor Myrie", "bad|member"] });
ok(db.prepare("SELECT group_concat(member) m FROM members").get().m === "ny|S|myrie|Zellnor Myrie", "a legislator followed");
const m0 = sent.length;
await run(28);
ok(sent.length === m0 && db.prepare("SELECT COUNT(*) n FROM member_bills WHERE added = 0").get().n === 1, "their bills when first read aren't news");
mfiles.ny = myrie([["S800", iso(t0 + 29 * D), 2], ["S801", iso(t0 + 29 * D), 1]]);
N.S800 = { n: "S800", t: "A senator's bill", m: [["comm", iso(t0 + 29 * D), "Approved by committee"]], x: ["floor", "A vote of the full Senate"] };
await run(29);
const mm = sent[sent.length - 1] || { subject: "", text: "", html: "" };
ok(sent.length === m0 + 1 && mm.text.includes("NY S 800 (by Sen. Zellnor Myrie)") && mm.text.includes("New bill by Sen. Zellnor Myrie: NY S 801") && mm.text.includes("bills by Sen. Zellnor Myrie"), `a legislator's bills: ${mm.subject}\n${mm.text}`);
await run(30);
ok(sent.length === m0 + 1, "said once");
mfiles.ny = myrie([["S800", iso(t0 + 29 * D), 2], ["S801", iso(t0 + 29 * D), 1], ["S802", iso(t0 + 31 * D), 1]]);
await run(31);
const m2 = sent[sent.length - 1] || { subject: "" };
ok(sent.length === m0 + 2 && m2.subject === "A new bill by Sen. Zellnor Myrie", `only a new bill: ${m2.subject}`);
ok((await (await call(`/emails/settings?k=${encodeURIComponent(cb.key)}`)).text()).includes("Bills by Sen. Zellnor Myrie"), "settings name the legislator");
await call("/emails/sync", { key: cb.key, mremove: ["ny|S|myrie|Zellnor Myrie"] });
ok(!db.prepare("SELECT COUNT(*) n FROM members").get().n, "unfollowed");
// A governor followed (2026-12-14): the bills sent to them; one reaching the desk is news ("Sent to Gov. …"), and then its
// decision as a step; never "by" the governor; someone else with the office's page isn't them.
const hochul = (bills, name = "Kathy Hochul") => ({ index: { 2025: { l: true, m: "abcd1234" } }, pieces: { "2025.abcd1234.m0.json": { [name.split(" ").pop().toLowerCase()]: [["governor", "G", name, "Gov.", bills]] } } });
mfiles.ny = hochul([["S810", iso(t0 + 31 * D), 4]]);
await call("/emails/sync", { key: cb.key, madd: ["ny|G|governor|Kathy Hochul"] });
const g0 = sent.length;
await run(32);
ok(sent.length === g0 && db.prepare("SELECT COUNT(*) n FROM member_bills WHERE member = 'ny|G|governor|Kathy Hochul'").get().n === 1, "the desk when first read isn't news");
mfiles.ny = hochul([["S810", iso(t0 + 31 * D), 4], ["S811", iso(t0 + 33 * D), 4]]);
await run(33);
const gm = sent[sent.length - 1] || { subject: "", text: "" };
ok(sent.length === g0 + 1 && gm.subject === "A bill was sent to Gov. Kathy Hochul" && gm.text.includes("Sent to Gov. Kathy Hochul: NY S 811") && gm.text.includes("the bills sent to Gov. Kathy Hochul"), `a bill sent to the governor: ${gm.subject}\n${gm.text}`);
N.S810 = { n: "S810", t: "A bill on the desk", m: [["law", iso(t0 + 34 * D), "Signed by the governor"]], x: [] };
await run(34);
const gl = sent[sent.length - 1] || { subject: "", text: "" };
ok(sent.length === g0 + 2 && /S 810/.test(gl.subject) && !gl.text.includes("(by Gov."), `the governor's decision: ${gl.subject}\n${gl.text}`);
ok((await (await call(`/emails/settings?k=${encodeURIComponent(cb.key)}`)).text()).includes("Bills sent to Gov. Kathy Hochul"), "settings name the governor");
mfiles.ny = hochul([["S810", iso(t0 + 34 * D), 5]], "Kevin Hochul");
db.prepare("UPDATE member_info SET day = '' WHERE member = 'ny|G|governor|Kathy Hochul'").run();
await run(35);
ok(!db.prepare("SELECT COUNT(*) n FROM member_bills WHERE member = 'ny|G|governor|Kathy Hochul'").get().n, "a new governor isn't the one followed");
await call("/emails/sync", { key: cb.key, mremove: ["ny|G|governor|Kathy Hochul"] });
delete N.S810;
delete N.S800; delete mfiles.ny;
// Resend's webhook: only signed calls; a hard bounce deletes the address and keeps it out of sign-ups.
const crypto = await import("node:crypto");
env.RESEND_WEBHOOK = `whsec_${Buffer.from("a test secret").toString("base64")}`;
const hook = (ev, o = {}) => {
  const body = JSON.stringify(ev), id = "msg_1", ts = String(o.ts || Math.floor(Date.now() / 1000));
  const sig = crypto.createHmac("sha256", Buffer.from("a test secret")).update(`${id}.${ts}.${body}`).digest("base64");
  return call("/emails/resend", body, { headers: { "svix-id": id, "svix-timestamp": ts, "svix-signature": `v1,${o.bad ? "x" : ""}${sig}` } });
};
const bounce = (type) => ({ type: "email.bounced", data: { to: ["bob@example.com"], bounce: { type } } });
ok((await hook(bounce("Permanent"), { bad: true })).status === 401 && bobBills(), "a webhook call not signed by Resend");
ok((await hook(bounce("Permanent"), { ts: Math.floor(Date.now() / 1000) - 3600 })).status === 401, "an old webhook call");
ok((await hook(bounce("Transient"))).status === 200 && bobBills(), "a bounce that may pass changes nothing");
ok((await hook(bounce("Permanent"))).status === 200 && !db.prepare("SELECT COUNT(*) n FROM people WHERE email = 'bob@example.com'").get().n, "a hard bounce deletes the address");
ok(!JSON.stringify(db.prepare("SELECT * FROM blocked").all()).includes("bob@"), "the block keeps a hash, not the address");
const n1 = sent.length;
ok((await call("/emails/signup", { email: "bob@example.com", bills: [] }, { ip: "22" })).status === 200 && sent.length === n1, "a bounced address gets nothing again");
await hook({ type: "email.complained", data: { to: ["Ann <ann@example.com>"] } });
ok(!db.prepare("SELECT COUNT(*) n FROM people WHERE email = 'ann@example.com'").get().n, "a spam complaint deletes the address");
env.ALLOW = "ann@example.com";
// Too many tries.
for (let i = 0; i < 4; i++) await call("/emails/signup", { email: "ann@example.com", bills: [] }, { ip: "9" });
ok((await call("/emails/signup", { email: "ann@example.com", bills: [] }, { ip: "8" })).status === 429, "too many tries");
// The morning's limits said out loud (shortfall(), 2026-12-22): someone with news, the day's cap used up, a list unread.
{
  const k = 40, now = day(k), today = iso(now);
  db.exec("DELETE FROM people; DELETE FROM bills; DELETE FROM lists; DELETE FROM steps; DELETE FROM hits");
  db.prepare("INSERT INTO people (id, email, created, often, last_sent, stars) VALUES ('p1', 'cy@example.com', 0, 'd', 0, 1)").run();
  db.prepare("INSERT INTO bills (person, bill, since) VALUES ('p1', 'ny:2025:S9', 0)").run();
  db.prepare("INSERT INTO steps (key, bill, kind, day, words, seen) VALUES ('s9', 'ny:2025:S9', 'pass', ?, 'Passed', ?)").run(today, now);
  db.prepare("INSERT INTO states (st, day, n) VALUES ('ny', ?, 1) ON CONFLICT (st) DO UPDATE SET day = excluded.day").run(today);
  db.prepare("INSERT INTO lists (person, slug, since) VALUES ('p1', 'gone-list', 0)").run();
  db.prepare("INSERT INTO hits (k, n, expires) VALUES (?, 95, ?)").run(`sent${today}`, now + D);
  sent = [];
  await W.morning(env, Date.parse(`${today}T13:00:00Z`));
  ok(!sent.length, "the cap used up: no email");
  await W.morning(env, Date.parse(`${today}T13:55:00Z`));
  const note = sent[0] || { text: "", to: [] };
  ok(sent.length === 1 && note.to[0] === "statebilltracker@gmail.com" && /1 person with news got no email/.test(note.text) && /1 followed list wasn't read/.test(note.text), `the note to the site's inbox (${sent.length}: ${note.text})`);
  ok(!/cy@/.test(note.text), "the note names nobody");
  await W.morning(env, Date.parse(`${today}T13:59:00Z`));
  ok(sent.length === 1, "one note a day");
  ok(db.prepare("SELECT n FROM hits WHERE k = ?").get(`short${today}:people`)?.n === 1, "kept for the readership page");
}
// The executive's letter posted after the veto (2026-12-27, the owner): news once, the morning it first shows; not when it
// comes with the veto itself, and not the first morning a bill is read.
{
  db.exec("DELETE FROM people; DELETE FROM bills; DELETE FROM lists; DELETE FROM steps; DELETE FROM hits; DELETE FROM info; DELETE FROM states");
  db.prepare("INSERT INTO people (id, email, created, often, last_sent, stars) VALUES ('p2', 'ann@example.com', 0, 'd', 0, 1)").run();
  for (const b of ["S9", "S10"]) db.prepare("INSERT INTO bills (person, bill, since) VALUES ('p2', ?, 0)").run(`ny:2025:${b}`);
  const L = "The governor’s veto letter is posted";
  files = { ny: { 2025: { p: "./", bills: { S9: { n: "S9", t: "Nine", m: [["veto", iso(t0 + 40 * D), "The governor vetoed it"]] }, S10: { n: "S10", t: "Ten", m: [], x: ["gov", "x"] } } } } };
  await run(45);
  sent = [];
  files.ny[2025].bills.S9.v = L;
  await run(46);
  const e = sent[0] || { subject: "", text: "" };
  ok(sent.length === 1 && e.subject === "NY S 9 has its veto letter" && e.text.includes(`${L},`), `the letter's email: ${e.subject} | ${e.text.slice(0, 200)}`);
  await run(47);
  ok(sent.length === 1, "the letter is told once");
  files.ny[2025].bills.S10 = { n: "S10", t: "Ten", m: [["veto", iso(t0 + 48 * D), "The governor vetoed it"]], v: L };
  await run(48);
  const f = sent[1] || { subject: "", text: "" };
  ok(sent.length === 2 && /vetoed/.test(f.subject) && !f.text.includes(L), `a letter with the veto is the veto's email: ${f.subject}`);
}
// The cap on sign-up emails (40 a day in all): past it, people are asked to try tomorrow, and the site's inbox gets
// one note that day (2026-12-29).
{
  env.ALLOW = "*"; sent.length = 0;
  // (One IPv6 network counts as one address: 10 a day from it, whichever of its addresses they come from.)
  const v6 = [];
  for (let i = 0; i < 12; i++) v6.push((await call("/emails/signup", { email: `q${i}@example.com`, bills: [] }, { ip: `2001:db8:1:2:${i}::1` })).status);
  ok(v6.filter((c) => c === 200).length === 10 && v6.slice(10).every((c) => c === 429), `an IPv6 network counted as one address (${v6.join(" ")})`);
  sent.length = 0;
  const codes = [];
  for (let i = 0; i < 45; i++) codes.push((await call("/emails/signup", { email: `p${i}@example.com`, bills: [] }, { ip: `9.9.9.${i}` })).status);
  const notes = sent.filter((m) => /reached today's cap/.test(m.subject)), asks = sent.filter((m) => /Confirm your bill emails/.test(m.subject));
  ok(notes.length === 1 && notes[0].to[0] === "statebilltracker@gmail.com", `one note to the inbox when the cap is reached (${notes.length})`);
  ok(asks.length <= 40 && codes.filter((c) => c === 429).length === 45 - asks.length, `sign-ups past the cap turned away (${asks.length} sent)`);
  env.ALLOW = "ann@example.com";
}
// Bills that died with their session, several at once (2027-01-01): one notice, with the titles from the status pieces (this one's first number by way of its
// other house's), none for a piece that can't be read, and no "Stop emails"; other news in the same email comes first.
for (const x of ["people", "bills", "lists", "members", "mutes", "steps", "info", "states", "hits"]) db.exec(`DELETE FROM ${x}`);
db.prepare("INSERT INTO people (id, email, created) VALUES ('zed', 'zed@example.com', 1)").run();
const follow = (...xs) => { for (const x of xs) db.prepare("INSERT INTO bills VALUES ('zed', ?, ?)").run(x, t0); };
env.ALLOW = "zed@example.com"; files = { ny: { 2025: { p: "./", bills: {} } }, us: { 2025: { p: "./", bills: {} } } };
const fnv = (s) => { let h = 0x811c9dc5; for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 0x01000193) >>> 0; return h; };
const gone_ = ["S910", "A911", "S912", "A913", "S914"], H = ["aaaaaaaa", "bbbbbbbb", "cccccccc", "dddddddd", "eeeeeeee", "ffffffff", "99999999"], piece = (x) => fnv(x) % 7;
const P = H.map(() => ({ bills: {}, alias: {} })), into = (x, title) => { P[piece(x)].bills[x] = [`${x}A`, title, 0, "", "Died in committee"]; };
into("S910", 'Enacts the "clean \\ water & air" act'); into("A911", "Second"); into("S912", `Third ${"word ".repeat(40)}`.slice(0, 140)); into("S999", "By way of its twin"); P[piece("A913")].alias.A913 = "S999";
mfiles.ny = { index: { 2025: { l: false, h: H.join("") } }, pieces: Object.fromEntries(P.map((x, i) => [`2025.${H[i]}.t${i}.json`, x])) };
follow(...gone_.map((x) => `ny:2025:${x}`));
files.ny[2025].e = [iso(t0 + 79 * D), gone_.join(" ")];
const nDied0 = sent.length;
await run(80);
const many = sent[sent.length - 1];
if (process.argv.includes("--show")) console.log(many.subject + "\n\n" + many.text);
ok(sent.length === nDied0 + 1 && many.subject === "5 bills you follow died when the New York session ended", `one notice: ${many.subject}`);
ok(many.html.includes("clean \\ water &amp; air") && many.text.includes("NY A 913: By way of its twin") && many.text.includes("NY S 914\n") && !/Stop emails/.test(many.html + many.text), `titles: ${many.text}`);
ok(/S 912: Third (word )+word…\n/.test(many.text), "a cut title ends at a whole word");
await run(81);
ok(sent.length === nDied0 + 1, "said once");
follow("ny:2025:S915", "ny:2025:S916", "us:2025:HR77");
files.ny[2025].e[1] += " S915"; files.ny[2025].bills.S916 = { n: "S916", t: "Moving", m: [["pass", iso(t0 + 82 * D), "Passed the Senate"]], x: ["floor", "x"] };
files.us[2025].e = [iso(t0 + 81 * D), "HR77"]; mfiles.ny = null;
await run(82);
const mix = sent[sent.length - 1];
ok(sent.length === nDied0 + 2 && mix.subject === "NY S 916 passed the Senate, and 2 more" && mix.text.indexOf("S 916") < mix.text.indexOf("S 915") && mix.text.includes("when the 119th Congress ended") && mix.text.includes("NY S 915\n"), `with other news, and no pieces to read: ${mix.subject} ${mix.text}`);
// Filed again (2027-01-01): "is back as" where the legislature's record says so, "may be back as" where the site matched them;
// not to someone following the new one already, and instead of saying that the old one died.
const last = () => sent[sent.length - 1];
follow("ny:2025:A920", "ny:2023:S921", "ny:2025:S922", "ny:2027:S5", "us:2025:HR9");
files.ny[2025].e = [iso(t0 + 83 * D), "A920"]; files.ny[2025].bills = {};
rfiles = { ny: { 2027: { "2025:A920": ["A3", 1, 1] } }, us: {} };
P[piece("A3")].bills.A3 = ["A3", "Enacts the filter act", 0, "", "", "", "", "", [], "", "", "", "", "", "", "D", "", [["Ann Lee", "D", ""], ["Bo Ray", "D", ""]]];
mfiles.ny = { index: { 2025: { h: H.join("") }, 2027: { l: true, h: H.join("") } }, pieces: Object.fromEntries(P.flatMap((x, i) => [[`2025.${H[i]}.t${i}.json`, x], [`2027.${H[i]}.t${i}.json`, x]])) };
const nBack = sent.length;
await run(84);
if (process.argv.includes("--show")) console.log(last().subject + "\n\n" + last().text);
ok(sent.length === nBack + 1 && last().subject === "NY A 920 is back as A 3", `back: ${last().subject}`);
ok(last().text.includes("NY A 920 from last session is back as A 3. Enacts the filter act (Ann Lee)\nhttps://statebilltracker.org/ny/bill/2027/A3") && !/died/.test(last().text), `back's words: ${last().text}`);
await run(85);
ok(sent.length === nBack + 1, "filed again is said once");
rfiles.ny[2027]["2023:S921"] = ["S4", 0, 0]; rfiles.ny[2027]["2025:S922"] = ["S5", 1, 1]; rfiles.us = { 2027: { "2025:HR9": ["HR2", 0, 1] } };
await run(86);
ok(sent.length === nBack + 2 && last().subject === "2 bills you follow may be back" && last().text.includes("NY S 921 from the 2023 session may be back as S 4.") && last().text.includes("Congress HR 9 from the last Congress may be back as HR 2.") && !last().text.includes("S 922"), `matched by the site: ${last().subject} ${last().text}`);
fs.rmSync(tmp, { recursive: true });
console.log(bad ? `alerts_check: ${bad} FAILED` : "alerts_check: OK");
process.exit(bad ? 1 : 0);
