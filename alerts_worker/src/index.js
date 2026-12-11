// State Bill Tracker: the bill emails (notes/email-alerts.md). At most one email a day, only when a starred bill moved.
//   POST /emails/signup {email, bills}      asks for a confirming email; the answer is the same whoever asks
//   GET  /emails/confirm?t=                 that email's button: the page then POSTs the token, and keeps a key in the browser
//   POST /emails/sync {key, add, remove}    a signed-up browser's changes to its stars; answers what its emails cover
//   POST /emails/list {key, slug, on}       emails about a list, or with no slug about the starred bills
//   GET, POST /emails/settings?k=           daily or weekly
//   GET, POST /emails/stop?k=&b=            stop emails about one bill
//   GET, POST /emails/unsubscribe?k=        delete the address and its list (also the mail app's one-click button)
// A bill is "ny:2025:S120". Opening a link alone changes nothing (mail scanners open links): each page has a button, or
// POSTs from its script.
import { confirmMail, alertMail, page, esc } from "./mail.js";

const SITE = "https://statebilltracker.org";
const DAY = 864e5;
const BILL = /^[a-z]{2}:\d{4}:[A-Z]{1,7}\d{1,6}$/;
const EMAIL = /^[^\s@<>"',;:\\()[\]]{1,64}@[a-z0-9-]+(?:\.[a-z0-9-]+)+$/;
const MAX_BILLS = 300, MAX_LISTS = 30;
const SLUG = /^[a-z0-9][a-z0-9-]{0,60}$/;
const slugList = (x) => [...new Set((Array.isArray(x) ? x : []).filter((s) => typeof s === "string" && SLUG.test(s)))].slice(0, MAX_LISTS);

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
const random = (n) => hex(crypto.getRandomValues(new Uint8Array(n)));
const sha = async (s) => hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)));
async function sign(env, s) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.LINK_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(s))).slice(0, 32);
}
const keyFor = async (env, id) => `${id}.${await sign(env, id)}`;
// The person a link's key belongs to, or null (they unsubscribed, or it's not a real key).
async function personOf(env, key) {
  const [id, sig] = String(key || "").split(".");
  if (!/^[0-9a-f]{20}$/.test(id || "") || !sig) return null;
  const want = await sign(env, id);
  let diff = sig.length ^ want.length;
  for (let i = 0; i < want.length; i++) diff |= want.charCodeAt(i) ^ (sig.charCodeAt(i) || 0);
  return diff ? null : env.DB.prepare("SELECT * FROM people WHERE id = ?").bind(id).first();
}
const allowed = (env, email) => { const a = (env.ALLOW || "").toLowerCase().split(/\s+/).filter(Boolean); return a.includes("*") || a.includes(email); };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const html = (title, body, status = 200) => new Response(page(title, body), { status, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'" } });
const billList = (x, max = MAX_BILLS) => [...new Set((Array.isArray(x) ? x : []).filter((b) => typeof b === "string" && BILL.test(b)))].slice(0, max);
// Counts a use of k and says whether it's over its limit for the hours given.
async function over(env, k, limit, hours) {
  const r = await env.DB.prepare("INSERT INTO hits (k, n, expires) VALUES (?1, 1, ?2) ON CONFLICT (k) DO UPDATE SET n = CASE WHEN expires < ?3 THEN 1 ELSE n + 1 END, expires = CASE WHEN expires < ?3 THEN ?2 ELSE expires END RETURNING n")
    .bind(k, Date.now() + hours * 36e5, Date.now()).first();
  return r.n > limit;
}
async function send(env, mails, idem) {
  const r = await fetch("https://api.resend.com/emails/batch", { method: "POST", body: JSON.stringify(mails),
    headers: { Authorization: `Bearer ${env.RESEND_KEY}`, "Content-Type": "application/json", ...(idem ? { "Idempotency-Key": idem } : {}) } });
  if (!r.ok) throw new Error(`Resend answered ${r.status}`);
}
const addBills = (env, id, bills, since) => bills.map((b) => env.DB.prepare("INSERT OR IGNORE INTO bills (person, bill, since) SELECT ?1, ?2, ?3 WHERE (SELECT COUNT(*) FROM bills WHERE person = ?1) < ?4").bind(id, b, since, MAX_BILLS));
const addLists = (env, id, slugs, since) => slugs.map((s) => env.DB.prepare("INSERT OR IGNORE INTO lists (person, slug, since) SELECT ?1, ?2, ?3 WHERE (SELECT COUNT(*) FROM lists WHERE person = ?1) < ?4").bind(id, s, since, MAX_LISTS));
// What a person's emails cover: their starred bills or not, and which lists.
const covers = async (env, p) => ({ stars: !!p.stars, lists: (await env.DB.prepare("SELECT slug FROM lists WHERE person = ?").bind(p.id).all()).results.map((x) => x.slug) });
// A list read from the lists Worker, into the tables. A list that can't be read keeps what it had; one that's gone (hidden
// or deleted) has no bills. Bills on it the first time aren't "added".
async function readList(env, slug, day, now) {
  const r = await env.LISTS.fetch(`https://state-lists/lists/${slug}`, { headers: { "User-Agent": "statebilltracker-admin (emails)" } });
  if (!r.ok && r.status !== 404) return;
  const l = r.ok ? await r.json() : { title: "", bills: [] };
  const bills = billList((l.bills || []).map((b) => { const c = String(b).replace(/^[-+]/, ""); return l.state === "all" ? c : `${l.state}:${l.session}:${c}`; }), 500);
  const first = !(await env.DB.prepare("SELECT 1 x FROM list_info WHERE slug = ?").bind(slug).first());
  await env.DB.batch([
    env.DB.prepare("INSERT OR IGNORE INTO list_bills (slug, bill, added) SELECT ?1, value, ?3 FROM json_each(?2)").bind(slug, JSON.stringify(bills), first ? 0 : now),
    env.DB.prepare("DELETE FROM list_bills WHERE slug = ?1 AND bill NOT IN (SELECT value FROM json_each(?2))").bind(slug, JSON.stringify(bills)),
    env.DB.prepare("INSERT INTO list_info (slug, title, day) VALUES (?1, ?2, ?3) ON CONFLICT (slug) DO UPDATE SET title = CASE WHEN ?2 = '' THEN title ELSE ?2 END, day = ?3").bind(slug, l.title || "", day),
  ]);
}
const gone = () => html("Link expired", "<h1>This link has expired</h1><p>If you unsubscribed, you’re all set: we no longer have your address.</p>", 404);

// Emails about a list (or, with no slug, the starred bills) turned on or off.
async function turn(env, p, slug, on, now) {
  if (!slug) {
    p.stars = on ? 1 : 0;
    await env.DB.prepare("UPDATE people SET stars = ? WHERE id = ?").bind(p.stars, p.id).run();
    // (Off: the starred bills themselves aren't kept.)
    if (!on) await env.DB.prepare("DELETE FROM bills WHERE person = ?").bind(p.id).run();
  } else if (on) {
    await readList(env, slug, isoDay(now), now);
    await env.DB.batch(addLists(env, p.id, [slug], now));
  } else await env.DB.prepare("DELETE FROM lists WHERE person = ? AND slug = ?").bind(p.id, slug).run();
}
async function handle(req, env) {
  const url = new URL(req.url), path = url.pathname.replace(/\/$/, ""), post = req.method === "POST", now = Date.now();
  if (post && req.headers.get("Origin") && req.headers.get("Origin") !== SITE && path !== "/emails/unsubscribe") return json({ error: "Not allowed." }, 403);

  if (path === "/emails/signup" && post) {
    const b = await req.json().catch(() => ({})), email = String(b.email || "").trim().toLowerCase(), bills = billList(b.bills), lists = slugList(b.lists);
    if (email.length > 200 || !EMAIL.test(email)) return json({ error: "That doesn’t look like an email address." }, 400);
    const ip = await sha(`${env.LINK_SECRET}${req.headers.get("CF-Connecting-IP") || ""}`), who = await sha(`${env.LINK_SECRET}${email}`);
    if (await over(env, `i${ip}`, 10, 24) || await over(env, `e${who}`, 3, 24)) return json({ error: "Too many tries today. Please try again tomorrow." }, 429);
    if (!allowed(env, email)) return json({ ok: true });
    const t = random(20);
    await env.DB.prepare("INSERT INTO asks (hash, email, bills, expires) VALUES (?, ?, ?, ?)").bind(await sha(t), email, JSON.stringify({ bills, lists, stars: !lists.length }), now + 7 * DAY).run();
    await send(env, [confirmMail(email, lists.length ? -1 : bills.length, `${SITE}/emails/confirm?t=${t}`)]);
    return json({ ok: true });
  }

  if (path === "/emails/confirm") {
    if (!post) return html("Your bill emails", `<h1>Your bill emails</h1><p id="m">One moment…</p><script>
const say = (t) => { document.getElementById("m").textContent = t; };
fetch("/emails/confirm", { method: "POST", body: JSON.stringify({ t: new URLSearchParams(location.search).get("t") }) }).then((r) => r.json()).then((d) => {
  if (!d.key) return say("This link has expired. You can ask for a new one on Your bills.");
  // (Its bills join this browser's stars, so they're the same on every device.)
  const have = [];
  for (const b of d.stars ? d.bills : []) {
    const [st, s, n] = b.split(":"), k = "abt:" + st + ":watch";
    let o = {}; try { o = JSON.parse(localStorage.getItem(k)) || {}; } catch (e) {}
    if (!(s + ":" + n in o)) { o[s + ":" + n] = { seen: new Date().toISOString().slice(0, 10), stance: null }; try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} }
    have.push(b);
  }
  try { localStorage.setItem("abt-emails", JSON.stringify({ key: d.key, sent: d.stars ? have : [], stars: d.stars, lists: d.lists })); } catch (e) {}
  history.replaceState(null, "", "/emails/confirm");
  document.getElementById("m").innerHTML = "You’re signed up. We’ll email you when a bill moves.<br><br><a class='b' href='/your-bills/'>See your bills</a>";
}).catch(() => say("Something went wrong. Please try the link again."));
</script><noscript>Please turn on JavaScript and reload this page.</noscript>`);
    const b = await req.json().catch(() => ({}));
    const ask = await env.DB.prepare("SELECT * FROM asks WHERE hash = ? AND expires > ?").bind(await sha(String(b.t || "")), now).first();
    if (!ask || !allowed(env, ask.email)) return json({ error: "expired" }, 404);
    await env.DB.prepare("INSERT OR IGNORE INTO people (id, email, created, last_sent, stars) VALUES (?, ?, ?, ?, 0)").bind(random(10), ask.email, now, now).run();
    const p = await env.DB.prepare("SELECT * FROM people WHERE email = ?").bind(ask.email).first();
    // (The link works for an hour after it's first opened, so a mail scanner that opens it first doesn't use it up.)
    const what = JSON.parse(ask.bills);
    await env.DB.batch([...(what.stars ? [env.DB.prepare("UPDATE people SET stars = 1 WHERE id = ?").bind(p.id), ...addBills(env, p.id, what.bills, now)] : []), ...addLists(env, p.id, what.lists, now), env.DB.prepare("UPDATE asks SET expires = MIN(expires, ?) WHERE hash = ?").bind(now + 36e5, ask.hash)]);
    const rows = await env.DB.prepare("SELECT bill FROM bills WHERE person = ?").bind(p.id).all();
    for (const s of what.lists) await readList(env, s, isoDay(now), now).catch(() => {});
    if (what.stars) p.stars = 1;
    return json({ key: await keyFor(env, p.id), ...(await covers(env, p)), bills: rows.results.map((x) => x.bill) });
  }

  if (path === "/emails/sync" && post) {
    const b = await req.json().catch(() => ({})), p = await personOf(env, b.key);
    if (!p) return json({ error: "gone" }, 404);
    const add = p.stars ? billList(b.add) : [];
    // (Starred again: its emails start again too.)
    const todo = [...addBills(env, p.id, add, now), ...add.map((x) => env.DB.prepare("DELETE FROM mutes WHERE person = ? AND bill = ?").bind(p.id, x)), ...billList(b.remove).map((x) => env.DB.prepare("DELETE FROM bills WHERE person = ? AND bill = ?").bind(p.id, x))];
    if (todo.length) await env.DB.batch(todo);
    return json({ ok: true, ...(await covers(env, p)) });
  }

  if (path === "/emails/list" && post) {
    const b = await req.json().catch(() => ({})), p = await personOf(env, b.key), slug = String(b.slug || "");
    if (!p) return json({ error: "gone" }, 404);
    if (slug && !SLUG.test(slug)) return json({ error: "No such list." }, 400);
    await turn(env, p, slug, !!b.on, now);
    return json({ ok: true, ...(await covers(env, p)) });
  }

  const k = url.searchParams.get("k") || "";
  if (["/emails/settings", "/emails/stop", "/emails/unsubscribe"].includes(path)) {
    const p = await personOf(env, k);
    if (!p) return post && path === "/emails/unsubscribe" ? new Response("OK") : gone();
    const form = (action, inner) => `<form method="post" action="${esc(action)}">${inner}</form>`, q = encodeURIComponent(k);
    if (path === "/emails/unsubscribe") {
      if (!post) return html("Unsubscribe", `<h1>Unsubscribe?</h1><p>We’ll stop emailing <b>${esc(p.email)}</b> and delete the address. Your stars stay in your browser.</p>${form(`/emails/unsubscribe?k=${q}`, "<button>Unsubscribe and delete my email</button>")}`);
      await env.DB.batch([...["bills", "lists", "mutes"].map((x) => env.DB.prepare(`DELETE FROM ${x} WHERE person = ?`).bind(p.id)), env.DB.prepare("DELETE FROM asks WHERE email = ?").bind(p.email), env.DB.prepare("DELETE FROM people WHERE id = ?").bind(p.id)]);
      return html("Unsubscribed", "<h1>You’re unsubscribed</h1><p>We’ve deleted your address.</p><p><a href='/your-bills/'>Your bills</a></p><script>try { localStorage.removeItem('abt-emails') } catch (e) {}</script>");
    }
    if (path === "/emails/stop") {
      const bill = url.searchParams.get("b") || "";
      if (!BILL.test(bill)) return gone();
      const [st, , n] = bill.split(":"), name = esc(`${st.toUpperCase()} ${n}`);
      if (!post) return html("Stop emails", `<h1>Stop emails about ${name}?</h1><p>It stays on your list.</p>${form(`/emails/stop?k=${q}&b=${encodeURIComponent(bill)}`, "<button>Stop emails about this bill</button>")}`);
      await env.DB.prepare("INSERT OR IGNORE INTO mutes (person, bill) VALUES (?, ?)").bind(p.id, bill).run();
      // (And under its other number, where it has two.)
      await env.DB.prepare("INSERT OR IGNORE INTO mutes (person, bill) SELECT ?1, b.bill FROM info a JOIN info b ON substr(b.bill, 1, 8) = substr(a.bill, 1, 8) AND json_extract(b.json, '$.n') = json_extract(a.json, '$.n') WHERE a.bill = ?2").bind(p.id, bill).run();
      return html("Stopped", `<h1>No more emails about ${name}</h1><p><a href="/emails/settings?k=${q}">Your email settings</a></p>`);
    }
    let said = "";
    if (post) {
      const f = await req.formData();
      if (f.has("off")) { await turn(env, p, String(f.get("off")), false, now); said = "<p role='status'><b>Stopped.</b></p>"; }
      else {
      const o = f.get("often") === "w" ? "w" : "d";
      await env.DB.prepare("UPDATE people SET often = ? WHERE id = ?").bind(o, p.id).run();
      p.often = o; said = "<p role='status'><b>Saved.</b></p>";
      }
    }
    const n = (await env.DB.prepare("SELECT COUNT(*) n FROM bills WHERE person = ?").bind(p.id).first()).n;
    const ls = (await env.DB.prepare("SELECT l.slug, i.title FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE l.person = ? ORDER BY i.title").bind(p.id).all()).results;
    const offRow = (slug, name) => form(`/emails/settings?k=${q}`, `<input type="hidden" name="off" value="${esc(slug)}"><p class="row"><span>${name}</span><button class="quiet" aria-label="Stop emails about ${esc(name.replace(/<[^>]+>/g, ""))}">Stop</button></p>`);
    const about = (p.stars ? offRow("", `Your starred bills (${n})`) : "") + ls.map((l) => offRow(l.slug, `<a href="/list/${esc(l.slug)}/">${esc(l.title || "A list")}</a>`)).join("");
    const radio = (v, t, d) => `<label><input type="radio" name="often" value="${v}"${p.often === v ? " checked" : ""}> <span><b>${t}</b><br><small>${d}</small></span></label>`;
    return html("Your bill emails", `<h1>Your bill emails</h1><p>Sent to <b>${esc(p.email)}</b></p>${said}${form(`/emails/settings?k=${q}`, `<fieldset><legend>How often</legend>${radio("d", "Daily", "Only on days a bill moves")}${radio("w", "Weekly", "Mondays. You could miss a hearing.")}</fieldset><button>Save</button>`)}
<h2>Emails about</h2>${about || "<p>Nothing now.</p>"}<p><a href="/your-bills/">See your bills</a></p><p><a href="/emails/unsubscribe?k=${q}">Unsubscribe and delete my email</a></p>`);
  }
  return html("Not found", "<h1>Not found</h1>", 404);
}

// ---- The morning ----
const eastern = (t) => new Date(t - 5 * 36e5);
const isoDay = (t) => eastern(t).toISOString().slice(0, 10);
const TERMINAL = { law: 1, veto: 1, gov: 1 };
// One state's news for the bills people follow: new steps into the table, and each bill's facts for its email.
async function readState(env, st, today, now) {
  const want = (await env.DB.prepare("SELECT DISTINCT bill FROM follows WHERE bill LIKE ?").bind(`${st}:%`).all()).results.map((x) => x.bill);
  const done = (n, held) => env.DB.prepare("INSERT INTO states (st, day, n, held) VALUES (?1, ?2, ?3, ?4) ON CONFLICT (st) DO UPDATE SET day = ?2, n = ?3, held = ?4").bind(st, today, n, held);
  const r = await fetch(`${SITE}/${st}/data/moves.json`, { headers: { "Cache-Control": "no-cache" } });
  const was = await env.DB.prepare("SELECT * FROM states WHERE st = ?").bind(st).first();
  if (!r.ok) return done(was ? was.n : 0, 0).run();
  const all = await r.json();
  let n = 0;
  for (const s of Object.values(all)) for (const b of Object.values(s.bills)) n += b.m.length;
  // (A bad data day: many times the usual news. Nothing is taken in until it settles or someone looks: the same file the
  // next morning is let through, since its count is then the usual one.)
  if (was && n > 400 && n > was.n * 3) return done(n, 1).run();
  const steps = [], infos = [], old = [], had = {};
  for (const x of (await env.DB.prepare("SELECT * FROM info WHERE bill LIKE ?").bind(`${st}:%`).all()).results) had[x.bill] = JSON.parse(x.json);
  for (const key of want) {
    const [, s, num] = key.split(":"), ses = all[s];
    if (!ses) continue;
    const x = ses.bills[num] || Object.values(ses.bills).find((b) => (b.o || []).includes(num));
    if (!x) continue;
    // (Just matched with its other house's bill: that bill's older steps aren't news.)
    const fresh = had[key] && !(had[key].o || []).length && (x.o || []).length;
    for (const [kind, day, words] of x.m) (fresh && day < isoDay(now - 2 * DAY) ? old : steps).push([`${key}|${kind}|${TERMINAL[kind] ? "" : day}${kind === "pass" ? words : ""}`, key, kind, day, words]);
    for (const [when, comm] of x.a || []) steps.push([`${key}|agenda|${comm}|${when.slice(0, 10)}`, key, "agenda", when.slice(0, 10), comm]);
    infos.push([key, JSON.stringify({ o: x.o || [], n: x.n, t: x.t, x: x.x || null, d: x.d || "", a: x.a || [], u: `${SITE}/${st}/bill/${ses.p === "./" ? "" : `${s}/`}${num}` })]);
  }
  const put = (list, seen) => env.DB.prepare("INSERT OR IGNORE INTO steps (key, bill, kind, day, words, seen) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]'), json_extract(value, '$[2]'), json_extract(value, '$[3]'), json_extract(value, '$[4]'), ?2 FROM json_each(?1)").bind(JSON.stringify(list), seen);
  await env.DB.batch([
    put(old, 1), put(steps, now),
    env.DB.prepare("INSERT OR REPLACE INTO info (bill, json) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]') FROM json_each(?1)").bind(JSON.stringify(infos)),
    done(n, 0),
  ]);
}
// Each person's email for the morning, or null when none of their bills moved.
async function mailFor(env, p, today) {
  // (A step before the bill was starred isn't news to them; an agenda's day is ahead.)
  const rows = (await env.DB.prepare("SELECT s.* FROM steps s JOIN follows b ON b.bill = s.bill WHERE b.person = ?1 AND s.seen > ?2 AND s.seen > b.since AND (s.kind <> 'agenda' OR s.day >= ?3) ORDER BY s.day").bind(p.id, p.last_sent, today).all()).results;
  // (Bills their lists' authors added since the last email, and not already followed some other way.)
  const added = (await env.DB.prepare("SELECT x.bill, i.title FROM lists l JOIN list_bills x ON x.slug = l.slug JOIN list_info i ON i.slug = l.slug JOIN people p ON p.id = l.person WHERE l.person = ?1 AND x.added > ?2 AND x.added > l.since AND NOT EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill) ORDER BY i.title, x.bill").bind(p.id, p.last_sent).all()).results;
  if (!rows.length && !added.length) return null;
  const since = Object.fromEntries((await env.DB.prepare("SELECT bill, since FROM follows WHERE person = ?").bind(p.id).all()).results.map((x) => [x.bill, isoDay(x.since)]));
  const by = new Map();
  for (const s of rows) if (s.kind === "agenda" || s.day >= since[s.bill]) by.set(s.bill, [...(by.get(s.bill) || []), s]);
  if (!by.size && !added.length) return null;
  const keys = [...by.keys()], info = {};
  for (let i = 0; i < keys.length; i += 90) {
    const part = keys.slice(i, i + 90);
    for (const x of (await env.DB.prepare(`SELECT * FROM info WHERE bill IN (${part.map(() => "?").join(",")})`).bind(...part).all()).results) info[x.bill] = JSON.parse(x.json);
  }
  const list = [];
  for (const b of keys.filter((b) => info[b])) {
    // (A bill followed under both its numbers is one.)
    const [st, s] = b.split(":"), same = list.find((x) => x.st === st && x.s === s && x.n === info[b].n);
    if (same) { same.keys.push(b); same.steps.push(...by.get(b).filter((y) => !same.steps.some((z) => z.kind === y.kind && z.day === y.day && z.words === y.words))); }
    else list.push({ key: b, keys: [b], st, s, ...info[b], steps: by.get(b) });
  }
  // (Which lists a bill is on, for one that isn't starred.)
  const on = (await env.DB.prepare("SELECT x.bill, i.title FROM lists l JOIN list_bills x ON x.slug = l.slug JOIN list_info i ON i.slug = l.slug JOIN people p ON p.id = l.person WHERE l.person = ?1 AND NOT (p.stars = 1 AND EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill))").bind(p.id).all()).results;
  for (const b of list) b.lists = [...new Set(on.filter((x) => b.keys.includes(x.bill)).map((x) => x.title).filter(Boolean))];
  if (!list.length && !added.length) return null;
  const lists = (await env.DB.prepare("SELECT i.title FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE l.person = ? ORDER BY l.since").bind(p.id).all()).results.map((x) => x.title);
  return alertMail(p.email, list, await keyFor(env, p.id), today, added, { often: p.often, stars: p.stars, lists });
}
export async function morning(env, now = Date.now()) {
  const today = isoDay(now), monday = eastern(now).getUTCDay() === 1;
  const stale = (await env.DB.prepare("SELECT DISTINCT l.slug FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE i.day IS NULL OR i.day <> ? LIMIT 15").bind(today).all()).results;
  // (A list that can't be read today is tried for the first half hour, then left as it was.)
  if (stale.length && new Date(now).getUTCHours() === 11 && new Date(now).getUTCMinutes() < 30) { for (const { slug } of stale) await readList(env, slug, today, now).catch(() => {}); return; }
  const sts = (await env.DB.prepare("SELECT DISTINCT substr(bill, 1, 2) st FROM follows WHERE substr(bill, 1, 2) NOT IN (SELECT st FROM states WHERE day = ?) LIMIT 8").bind(today).all()).results;
  if (sts.length) { for (const { st } of sts) await readState(env, st, today, now).catch(() => {}); return; }
  const start = Date.parse(`${today}T05:00:00Z`);
  const key = `sent${today}`, used = (await env.DB.prepare("SELECT n FROM hits WHERE k = ?").bind(key).first())?.n || 0, room = Math.min(20, (+env.DAILY_CAP || 95) - used);
  if (room <= 0) return;
  // (Those with news, longest since their last email first. A state held today keeps its news for another day: none was taken in.)
  const ready = (await env.DB.prepare("SELECT p.* FROM people p WHERE p.last_sent < ?1 AND (p.often = 'd' OR ?2 = 1) AND (EXISTS (SELECT 1 FROM follows b JOIN steps s ON s.bill = b.bill WHERE b.person = p.id AND s.seen > p.last_sent AND s.seen > b.since) OR EXISTS (SELECT 1 FROM lists l JOIN list_bills x ON x.slug = l.slug WHERE l.person = p.id AND x.added > p.last_sent AND x.added > l.since)) ORDER BY p.last_sent LIMIT ?3").bind(start, monday ? 1 : 0, room).all()).results;
  const mails = [], ids = [];
  for (const p of ready) {
    if (!allowed(env, p.email)) continue;
    const m = await mailFor(env, p, today);
    ids.push(p.id);
    if (m) mails.push(m);
  }
  if (mails.length) await send(env, mails, await sha(`${today}${ids.join()}`));
  if (ids.length) await env.DB.batch([...ids.map((id) => env.DB.prepare("UPDATE people SET last_sent = ? WHERE id = ?").bind(now, id)),
    env.DB.prepare("INSERT INTO hits (k, n, expires) VALUES (?1, ?2, ?3) ON CONFLICT (k) DO UPDATE SET n = n + ?2").bind(key, mails.length, now + 2 * DAY)]);
  else await env.DB.batch([
    env.DB.prepare("DELETE FROM asks WHERE expires < ?").bind(now), env.DB.prepare("DELETE FROM hits WHERE expires < ?").bind(now),
    env.DB.prepare("DELETE FROM steps WHERE seen < ? AND day < ?").bind(now - 60 * DAY, isoDay(now - 30 * DAY)), env.DB.prepare("DELETE FROM info WHERE bill NOT IN (SELECT bill FROM follows)"),
    env.DB.prepare("DELETE FROM list_info WHERE slug NOT IN (SELECT slug FROM lists)"), env.DB.prepare("DELETE FROM list_bills WHERE slug NOT IN (SELECT slug FROM lists)")]);
}

export default {
  async fetch(req, env) {
    try { return await handle(req, env); } catch (e) { return new URL(req.url).pathname.match(/signup|sync/) || req.method === "POST" ? json({ error: "Something went wrong. Please try again." }, 500) : html("Something went wrong", "<h1>Something went wrong</h1><p>Please try again.</p>", 500); }
  },
  async scheduled(event, env, ctx) { ctx.waitUntil(morning(env, event.scheduledTime)); },
};
