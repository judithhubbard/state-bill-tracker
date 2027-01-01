// State Bill Tracker: the bill emails (notes/email-alerts.md). At most one email a day, only when a starred bill moved.
//   POST /emails/signup {email, bills}      asks for a confirming email; the answer is the same whoever asks
//   GET  /emails/confirm?t=                 that email's button: the page then POSTs the token, and keeps a key in the browser
//   POST /emails/sync {key, add, remove, madd, mremove}  a signed-up browser's changes to its stars (and to the
//                                           legislators it follows); answers what its emails cover
//   POST /emails/list {key, slug, on}       emails about a list, or with no slug about the starred bills
//   GET, POST /emails/settings?k=           daily or weekly
//   GET, POST /emails/stop?k=&b=            stop emails about one bill
//   GET, POST /emails/unsubscribe?k=        delete the address and its list (also the mail app's one-click button)
//   POST /emails/signin {k}                 the settings page's "Sign in on this browser"
//   POST /emails/resend                     Resend's webhook: bounces, spam complaints and suppressed addresses stop at once
//   GET  /emails/stats                      counts only, for the owner's readership page (tools/readership.py): needs
//                                           "Authorization: Bearer <STATS_KEY>"; 404 while the secret STATS_KEY isn't set
// (Signing up again with an address already signed up sends a sign-in email instead of a confirming one.)
// A bill is "ny:2025:S120". Opening a link alone changes nothing (mail scanners open links): each page has a button, or
// POSTs from its script.
import { confirmMail, alertMail, newSubscriberMail, shortMail, capMail, page, esc } from "./mail.js";

const SITE = "https://statebilltracker.org";
const DAY = 864e5;
const BILL = /^[a-z]{2,3}:\d{4}:[A-Z]{1,7}\d{1,11}$/;
const EMAIL = /^[^\s@<>"',;:\\()[\]]{1,64}@[a-z0-9-]+(?:\.[a-z0-9-]+)+$/;
const MAX_BILLS = 300, MAX_LISTS = 30;
const SLUG = /^[a-z0-9][a-z0-9-]{0,60}$/;
// A legislator followed (lists_pages/memberfollow.js's forEmails()): "st|house|slug|name", "ny|S|myrie|Zellnor Myrie"; a
// governor (the President, DC's Mayor) is house "G" with their page's folder, "ny|G|governor|Kathy Hochul" (2026-12-14):
// their "bills" are those sent to them (build_data.py's write_members()), so a bill reaching the desk is news, and its
// decision a step of a bill followed (the follows view takes in member_bills).
const MEMBER = /^[a-z]{2,3}\|[A-Z]\|[a-z0-9][a-z0-9-]{0,60}\|[^|<>"]{1,80}$/;
const MAX_MEMBERS = 50;
const memberList = (x) => [...new Set((Array.isArray(x) ? x : []).filter((m) => typeof m === "string" && MEMBER.test(m)))].slice(0, MAX_MEMBERS);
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
  return same(sig, want) ? env.DB.prepare("SELECT * FROM people WHERE id = ?").bind(id).first() : null;
}
// Two strings compared in the same time whatever they hold.
function same(a, b) {
  let diff = a.length ^ b.length;
  for (let i = 0; i < b.length; i++) diff |= b.charCodeAt(i) ^ (a.charCodeAt(i) || 0);
  return !diff;
}
// An address and everything about it deleted (unsubscribing, or Resend's word that it bounced or called an email spam).
async function forget(env, email) {
  const p = await env.DB.prepare("SELECT id FROM people WHERE email = ?").bind(email).first();
  await env.DB.batch([...(p ? ["bills", "lists", "mutes", "members"].map((x) => env.DB.prepare(`DELETE FROM ${x} WHERE person = ?`).bind(p.id)) : []),
    env.DB.prepare("DELETE FROM asks WHERE email = ?").bind(email), env.DB.prepare("DELETE FROM people WHERE email = ?").bind(email)]);
}
// Whether a webhook call is Resend's: signed as Svix signs ("svix-id.svix-timestamp.body", HMAC-SHA256 with the secret
// RESEND_WEBHOOK, "whsec_" and base64; svix-signature "v1,<base64> ..."), within five minutes.
async function fromResend(env, h, body, now) {
  const secret = env.RESEND_WEBHOOK || "", id = h.get("svix-id") || "", ts = h.get("svix-timestamp") || "", sigs = h.get("svix-signature") || "";
  if (!/^whsec_[A-Za-z0-9+/=]+$/.test(secret) || !id || !/^\d{9,11}$/.test(ts) || Math.abs(now / 1000 - +ts) > 300) return false;
  const k = await crypto.subtle.importKey("raw", Uint8Array.from(atob(secret.slice(6)), (c) => c.charCodeAt(0)), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const want = btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(`${id}.${ts}.${body}`)))));
  return sigs.split(" ").some((x) => x.startsWith("v1,") && same(x.slice(3), want));
}
const allowed = (env, email) => { const a = (env.ALLOW || "").toLowerCase().split(/\s+/).filter(Boolean); return a.includes("*") || a.includes(email); };
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const html = (title, body, status = 200) => new Response(page(title, body), { status, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'" } });
const billList = (x, max = MAX_BILLS) => [...new Set((Array.isArray(x) ? x : []).filter((b) => typeof b === "string" && BILL.test(b)))].slice(0, max);
// Counts a use of k and says whether it's over its limit for the hours given.
// A day's tally kept 400 days in hits (sent<day>: bill emails; mail<day>: confirming and sign-in emails; unsub<day>), for
// /emails/stats. (Counts only: nothing about who.)
const tally = (env, k, n, now) => env.DB.prepare("INSERT INTO hits (k, n, expires) VALUES (?1, ?2, ?3) ON CONFLICT (k) DO UPDATE SET n = n + ?2").bind(k, n, now + 400 * DAY);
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
const addMembers = (env, id, ms, since) => ms.map((m) => env.DB.prepare("INSERT OR IGNORE INTO members (person, member, since) SELECT ?1, ?2, ?3 WHERE (SELECT COUNT(*) FROM members WHERE person = ?1) < ?4").bind(id, m, since, MAX_MEMBERS));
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
// A legislator's bills in their state's live sessions, read from the site's member files (build_data.py's write_members(),
// found as lists_pages/memberfollow.js finds them: by last name, then the same name, else the same page), into the tables.
// Files that can't be read keep what it had; a member not found (out of office) has no bills. Bills theirs the first time
// aren't "added". got: this run's files, so a state's index is read once.
const fold = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const lastKey = (name) => fold(name).split(/\s+/).map((w) => w.replace(/[^a-z]/g, "")).filter((w) => w && !["jr", "sr", "ii", "iii", "iv"].includes(w)).pop() || "";
const whole = (name) => fold(name).replace(/[^a-z]/g, "");
const fnv = (s) => { let h = 0x811c9dc5; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 0x01000193) >>> 0; return h; };
async function readMember(env, member, day, now, got = new Map()) {
  const [st, house, slug, name] = member.split("|");
  const file = (u) => { if (!got.has(u)) got.set(u, fetch(`${SITE}/${st}/data/${u}`, { headers: { "Cache-Control": "no-cache" } }).then((r) => (r.ok ? r.json() : null)).catch(() => null)); return got.get(u); };
  const ix = await file("status.json");
  if (!ix) return;
  const k = lastKey(name), bills = [];
  let who = "";
  for (const [session, x] of Object.entries(ix).sort()) {
    if (!x || !x.l || !x.m) continue;
    const n = x.m.length / 8, i = fnv(k) % n, p = await file(`v/${session}.${x.m.slice(8 * i, 8 * i + 8)}.m${i}.json`);
    if (!p) return;
    const xs = p[k] || [];
    // (As memberfollow.js: a governor only by the full name, a member never the governor's entry.)
    const e = house === "G" ? xs.find((y) => y[1] === "G" && whole(y[2]) === whole(name))
      : xs.find((y) => whole(y[2]) === whole(name) && y[1] === house) || xs.find((y) => y[1] !== "G" && whole(y[2]) === whole(name)) || xs.find((y) => y[1] !== "G" && y[0] === slug && fold(y[2])[0] === fold(name)[0]);
    if (!e) continue;
    who = `${e[3] ? `${e[3]} ` : ""}${e[2]}`;
    for (const [num] of e[4]) bills.push(`${st}:${session}:${num}`);
  }
  const list = billList(bills, 2000);
  const first = !(await env.DB.prepare("SELECT 1 x FROM member_info WHERE member = ?").bind(member).first());
  await env.DB.batch([
    env.DB.prepare("INSERT OR IGNORE INTO member_bills (member, bill, added) SELECT ?1, value, ?3 FROM json_each(?2)").bind(member, JSON.stringify(list), first ? 0 : now),
    env.DB.prepare("DELETE FROM member_bills WHERE member = ?1 AND bill NOT IN (SELECT value FROM json_each(?2))").bind(member, JSON.stringify(list)),
    env.DB.prepare("INSERT INTO member_info (member, name, day) VALUES (?1, ?2, ?3) ON CONFLICT (member) DO UPDATE SET name = CASE WHEN ?2 = '' THEN name ELSE ?2 END, day = ?3").bind(member, who || name, day),
  ]);
}
// A page's script that signs this browser in (the confirming link, or the settings page's button): POSTs body to url, keeps
// the key, and adds the emails' starred bills to this browser's stars, so they're the same on every device. (This
// browser's own stars join the emails on the site's next sync: lists_pages/emails.js.)
const joinJs = (url, body) => `
const say = (t) => { document.getElementById("m").textContent = t; };
fetch(${JSON.stringify(url)}, { method: "POST", body: JSON.stringify(${body}) }).then((r) => r.json()).then((d) => {
  if (!d.key) return say("This link has expired. You can ask for a new one on Your bills.");
  const have = [];
  for (const b of d.stars ? d.bills : []) {
    const [st, s, n] = b.split(":"), k = "abt:" + st + ":watch";
    let o = {}; try { o = JSON.parse(localStorage.getItem(k)) || {}; } catch (e) {}
    if (!(s + ":" + n in o)) { o[s + ":" + n] = { seen: new Date().toISOString().slice(0, 10), stance: null }; try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} }
    have.push(b);
  }
  try { localStorage.setItem("abt-emails", JSON.stringify({ key: d.key, sent: d.stars ? have : [], stars: d.stars, lists: d.lists })); } catch (e) {}
  if (location.pathname === "/emails/confirm") history.replaceState(null, "", "/emails/confirm");
  document.getElementById("m").innerHTML = (d.again ? "You’re signed in on this browser. Its watchlist is in your emails now." : "You’re signed up. We’ll email you when a bill moves.") + "<br><br><a class='b' href='/your-bills/'>See your bills</a>";
}).catch(() => say("Something went wrong. Please try again."));`;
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

  // Resend's webhook: an address that bounced for good, called an email spam, or that Resend won't send to (suppressed) is
  // stopped at once: deleted as unsubscribing does, and kept out of sign-ups by a hash of it (blocked), not the address.
  if (path === "/emails/resend" && post) {
    const body = await req.text();
    if (!(await fromResend(env, req.headers, body, now))) return json({ error: "Not allowed." }, 401);
    let ev = {};
    try { ev = JSON.parse(body); } catch (e) {}
    const d = ev.data || {}, stop = ev.type === "email.complained" || ev.type === "email.suppressed" || (ev.type === "email.bounced" && (d.bounce?.type || "Permanent") === "Permanent");
    if (stop) for (const to of Array.isArray(d.to) ? d.to : []) {
      const email = (/<([^>]+)>/.exec(String(to)) || [, String(to)])[1].trim().toLowerCase();
      if (!EMAIL.test(email)) continue;
      await forget(env, email);
      await env.DB.prepare("INSERT OR IGNORE INTO blocked (who, why, day) VALUES (?, ?, ?)").bind(await sha(`${env.LINK_SECRET}${email}`), ev.type.slice(6), isoDay(now)).run();
    }
    return json({ ok: true });
  }

  if (path === "/emails/stats" && req.method === "GET") return stats(req, env, now);

  if (path === "/emails/signup" && post) {
    const b = await req.json().catch(() => ({})), email = String(b.email || "").trim().toLowerCase(), bills = billList(b.bills), lists = slugList(b.lists);
    if (email.length > 200 || !EMAIL.test(email)) return json({ error: "That doesn’t look like an email address." }, 400);
    // (An IPv6 address counted by its network, the first four groups: one person holds millions of addresses in it.
    // 2026-12-29, the security review.)
    const addr = req.headers.get("CF-Connecting-IP") || "", net = addr.includes(":") ? addr.split(":").slice(0, 4).join(":") : addr;
    const ip = await sha(`${env.LINK_SECRET}${net}`), who = await sha(`${env.LINK_SECRET}${email}`);
    if (await over(env, `i${ip}`, 10, 24) || await over(env, `e${who}`, 3, 24)) return json({ error: "Too many tries today. Please try again tomorrow." }, 429);
    // (An address that bounced or called an email spam gets nothing again; the answer is the same.)
    if (!allowed(env, email) || await env.DB.prepare("SELECT 1 x FROM blocked WHERE who = ?").bind(who).first()) return json({ ok: true });
    // (An address already signed up, from another browser: a sign-in email. Its click joins this browser's stars, so a
    // stranger can't add bills to someone's list.)
    // (At most 40 sign-up and sign-in emails a day in all: Resend's free plan sends 100 a day, these included, so a run
    // of made-up sign-ups could otherwise use the day up and stop the morning's bill emails. 2026-12-29.)
    // (Each turned away is counted, short<day>:signups, for the readership page; the first one of the day sends the site's
    // inbox a note, so the owner can weigh a paid plan against made-up sign-ups: 2026-12-29, the owner.)
    if (await over(env, "signups", 40, 24)) {
      const today = isoDay(now);
      await tally(env, `short${today}:signups`, 1, now).run();
      if (!(await over(env, "signupnote", 1, 24))) {
        const asked = (await env.DB.prepare("SELECT n FROM hits WHERE k = ?").bind(`mail${today}`).first())?.n || 0;
        const joined = (await env.DB.prepare("SELECT COUNT(*) n FROM people WHERE created >= ?").bind(now - DAY).first())?.n || 0;
        await send(env, [capMail(asked, joined)]).catch(() => {});
      }
      return json({ error: "Too many sign-ups today. Please try again tomorrow." }, 429);
    }
    const again = !!(await env.DB.prepare("SELECT 1 x FROM people WHERE email = ?").bind(email).first());
    const t = random(20);
    await env.DB.prepare("INSERT INTO asks (hash, email, bills, expires) VALUES (?, ?, ?, ?)").bind(await sha(t), email, JSON.stringify({ bills, lists, stars: !lists.length, again, members: lists.length ? [] : memberList(b.members) }), now + 7 * DAY).run();
    await send(env, [confirmMail(email, lists.length ? -1 : bills.length, `${SITE}/emails/confirm?t=${t}`, again)]);
    await tally(env, `mail${isoDay(now)}`, 1, now).run();
    return json({ ok: true });
  }

  if (path === "/emails/confirm") {
    if (!post) return html("Your bill emails", `<h1>Your bill emails</h1><p id="m">One moment…</p><script>${joinJs("/emails/confirm", "{ t: new URLSearchParams(location.search).get('t') }")}</script><noscript>Please turn on JavaScript and reload this page.</noscript>`);
    const b = await req.json().catch(() => ({}));
    const ask = await env.DB.prepare("SELECT * FROM asks WHERE hash = ? AND expires > ?").bind(await sha(String(b.t || "")), now).first();
    if (!ask || !allowed(env, ask.email)) return json({ error: "expired" }, 404);
    const made = await env.DB.prepare("INSERT OR IGNORE INTO people (id, email, created, last_sent, stars) VALUES (?, ?, ?, ?, 0)").bind(random(10), ask.email, now, now).run();
    const p = await env.DB.prepare("SELECT * FROM people WHERE email = ?").bind(ask.email).first();
    // (A new subscriber: a short note to the site's own inbox, 2026-12-17, the owner. What they signed up for and how many
    // there are now; not the address, which Resend's log has.)
    if (made.meta?.changes) {
      const w = JSON.parse(ask.bills), all = await env.DB.prepare("SELECT COUNT(*) n FROM people").first();
      const got = [w.stars ? `${(w.bills || []).length} starred bill${(w.bills || []).length === 1 ? "" : "s"}` : "", (w.lists || []).length ? `${w.lists.length} list${w.lists.length === 1 ? "" : "s"}` : ""].filter(Boolean).join(" and ") || "updates";
      await send(env, [newSubscriberMail(got, all.n)]).catch(() => {});
    }
    // (The link works for an hour after it's first opened, so a mail scanner that opens it first doesn't use it up.)
    const what = JSON.parse(ask.bills);
    await env.DB.batch([...(what.stars ? [env.DB.prepare("UPDATE people SET stars = 1 WHERE id = ?").bind(p.id), ...addBills(env, p.id, what.bills, now)] : []), ...addLists(env, p.id, what.lists, now), ...(what.stars ? addMembers(env, p.id, memberList(what.members), now) : []), env.DB.prepare("UPDATE asks SET expires = MIN(expires, ?) WHERE hash = ?").bind(now + 36e5, ask.hash)]);
    const rows = await env.DB.prepare("SELECT bill FROM bills WHERE person = ?").bind(p.id).all();
    for (const s of what.lists) await readList(env, s, isoDay(now), now).catch(() => {});
    if (what.stars) p.stars = 1;
    return json({ key: await keyFor(env, p.id), ...(await covers(env, p)), bills: rows.results.map((x) => x.bill), again: !!what.again });
  }

  // The settings page's "Sign in on this browser": its private link is the proof, as for its other buttons.
  if (path === "/emails/signin" && post) {
    const b = await req.json().catch(() => ({})), p = await personOf(env, b.k);
    if (!p) return json({ error: "expired" }, 404);
    const rows = await env.DB.prepare("SELECT bill FROM bills WHERE person = ?").bind(p.id).all();
    return json({ key: await keyFor(env, p.id), ...(await covers(env, p)), bills: rows.results.map((x) => x.bill), again: true });
  }

  if (path === "/emails/sync" && post) {
    const b = await req.json().catch(() => ({})), p = await personOf(env, b.key);
    if (!p) return json({ error: "gone" }, 404);
    const add = p.stars ? billList(b.add) : [];
    // (Starred again: its emails start again too.)
    const todo = [...addBills(env, p.id, add, now), ...add.map((x) => env.DB.prepare("DELETE FROM mutes WHERE person = ? AND bill = ?").bind(p.id, x)), ...billList(b.remove).map((x) => env.DB.prepare("DELETE FROM bills WHERE person = ? AND bill = ?").bind(p.id, x)),
      // (Legislators followed in this browser, while its starred bills' emails are on: each one's bills join the emails.)
      ...(p.stars ? addMembers(env, p.id, memberList(b.madd), now) : []), ...memberList(b.mremove).map((x) => env.DB.prepare("DELETE FROM members WHERE person = ? AND member = ?").bind(p.id, x))];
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
      await forget(env, p.email);
      await tally(env, `unsub${isoDay(now)}`, 1, now).run();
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
      else if (f.has("offm")) { await env.DB.prepare("DELETE FROM members WHERE person = ? AND member = ?").bind(p.id, String(f.get("offm"))).run(); said = "<p role='status'><b>Stopped.</b></p>"; }
      else {
      const o = f.get("often") === "w" ? "w" : "d";
      await env.DB.prepare("UPDATE people SET often = ? WHERE id = ?").bind(o, p.id).run();
      p.often = o; said = "<p role='status'><b>Saved.</b></p>";
      }
    }
    const n = (await env.DB.prepare("SELECT COUNT(*) n FROM bills WHERE person = ?").bind(p.id).first()).n;
    const ls = (await env.DB.prepare("SELECT l.slug, i.title FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE l.person = ? ORDER BY i.title").bind(p.id).all()).results;
    const ms = (await env.DB.prepare("SELECT m.member, i.name FROM members m LEFT JOIN member_info i ON i.member = m.member WHERE m.person = ? ORDER BY m.since").bind(p.id).all()).results;
    const offRow = (slug, name, field = "off") => form(`/emails/settings?k=${q}`, `<input type="hidden" name="${field}" value="${esc(slug)}"><p class="row"><span>${name}</span><button class="quiet" aria-label="Stop emails about ${esc(name.replace(/<[^>]+>/g, ""))}">Stop</button></p>`);
    const about = (p.stars ? offRow("", `Your watchlist (${n})`) : "") + ls.map((l) => offRow(l.slug, `<a href="/list/${esc(l.slug)}/">${esc(l.title || "A list")}</a>`)).join("")
      + ms.map((m) => { const [st, house, slug, name] = m.member.split("|"); return offRow(m.member, `<a href="/${esc(st)}/${esc(slug)}/">${house === "G" ? "Bills sent to" : "Bills by"} ${esc(m.name || name)}</a>`, "offm"); }).join("");
    const radio = (v, t, d) => `<label><input type="radio" name="often" value="${v}"${p.often === v ? " checked" : ""}> <span><b>${t}</b><br><small>${d}</small></span></label>`;
    return html("Your bill emails", `<h1>Your bill emails</h1><p>Sent to <b>${esc(p.email)}</b></p>${said}${form(`/emails/settings?k=${q}`, `<fieldset><legend>How often</legend>${radio("d", "Daily", "Only on days a bill moves")}${radio("w", "Weekly", "Mondays. You could miss a hearing.")}</fieldset><button>Save</button>`)}
<h2>Emails about</h2>${about || "<p>Nothing now.</p>"}
<p id="m" hidden><button class="quiet" type="button" id="si">Sign in on this browser</button><br><small>Its watchlist joins your emails, and your emails’ bills join its watchlist.</small></p><script>(() => {
  const k = new URLSearchParams(location.search).get("k"), m = document.getElementById("m");
  let here = ""; try { here = (JSON.parse(localStorage.getItem("abt-emails")) || {}).key || ""; } catch (e) {}
  if (here === k) return;
  m.hidden = false;
  document.getElementById("si").addEventListener("click", () => { ${joinJs("/emails/signin", "{ k }")} });
})();</script><p><a href="/your-bills/">See your bills</a></p><p><a href="/emails/unsubscribe?k=${q}">Unsubscribe and delete my email</a></p>`);
  }
  return html("Not found", "<h1>Not found</h1>", 404);
}

// ---- The morning ----
const eastern = (t) => new Date(t - 5 * 36e5);
const isoDay = (t) => eastern(t).toISOString().slice(0, 10);
const TERMINAL = { law: 1, veto: 1, gov: 1, ended: 1 };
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
  const steps = [], infos = [], old = [], had = {}, moved = [], offs = [];
  for (const x of (await env.DB.prepare("SELECT * FROM info WHERE bill LIKE ?").bind(`${st}:%`).all()).results) had[x.bill] = JSON.parse(x.json);
  // (The meetings already taken in that are still ahead: [committee, day] by bill. A moved one's words are "committee|old day";
  // the day it moved from is done with.)
  const ahead = {}, known = (await env.DB.prepare("SELECT bill, kind, day, words FROM steps WHERE bill LIKE ? AND kind IN ('agenda', 'moved') AND day > ?").bind(`${st}:%`, today).all()).results;
  const left = new Set(known.filter((r) => r.kind === "moved").map((r) => `${r.bill}|${r.words}`));
  for (const r of known) if (!left.has(`${r.bill}|${r.words}|${r.day}`)) (ahead[r.bill] ||= []).push([r.kind === "moved" ? r.words.slice(0, r.words.lastIndexOf("|")) : r.words, r.day]);
  for (const key of want) {
    const [, s, num] = key.split(":"), ses = all[s];
    if (!ses) continue;
    const x = ses.bills[num] || Object.values(ses.bills).find((b) => (b.o || []).includes(num));
    // A meeting told of that's gone from the bill's agendas before its day: the same committee on another day is "moved";
    // else it's "off". (A canceled meeting drops out of the agendas, and so does a bill taken off one: the data can't tell
    // which, so the email says only that it's no longer on that agenda. A bill with no meetings ahead and no recent steps
    // isn't in moves.json at all: write_moves().) Another entry on the same day is the same meeting under a new name.
    const now_ = ((x && x.a) || []).map(([w, c]) => [c, w.slice(0, 10)]);
    for (const [comm, day] of ahead[key] || []) {
      if (now_.some(([, d]) => d === day)) continue;
      const to = now_.filter(([c, d]) => c === comm && d > today).map(([, d]) => d).sort()[0];
      if (to) moved.push([`${key}|agenda|${comm}|${to}`, key, "moved", to, `${comm}|${day}`]);
      else offs.push([`${key}|off|${comm}|${day}`, key, "off", day, comm]);
    }
    if (!x) {
      // (Died with its session: only its number is in the file, "e": [day, "S1 S2 ..."]; its title is the one already had, else
      // endedTitles()'s; "tt": looked for once.)
      if (ses.e && ` ${ses.e[1]} `.includes(` ${num} `)) {
        const h = had[key] || {};
        steps.push([`${key}|ended|`, key, "ended", ses.e[0], "Died when the session ended"]);
        infos.push([key, JSON.stringify({ o: h.o || [], n: h.n || num, t: h.t || "", ...(h.tt ? { tt: 1, ...(h.lead ? { lead: h.lead } : {}) } : {}), x: null, d: "", a: [], u: `${SITE}/${st}/bill/${ses.p === "./" ? "" : `${s}/`}${num}` })]);
      }
      continue;
    }
    // (Just matched with its other house's bill: that bill's older steps aren't news.)
    const fresh = had[key] && !(had[key].o || []).length && (x.o || []).length;
    for (const [kind, day, words] of x.m) (fresh && day < isoDay(now - 2 * DAY) ? old : steps).push([`${key}|${kind}|${TERMINAL[kind] ? "" : day}${kind === "pass" ? words : ""}`, key, kind, day, words]);
    for (const [when, comm] of x.a || []) steps.push([`${key}|agenda|${comm}|${when.slice(0, 10)}`, key, "agenda", when.slice(0, 10), comm]);
    // (The executive's letter, "v" (build_data.py's write_moves(): "The governor’s veto letter is posted"), news when it
    // wasn't there the morning before; 2026-12-27, the owner. Not when it came with the signing or veto itself, the same
    // email's news already (taken in as seen), nor for a bill not read before, nor one read before "v" was kept (no "v" at
    // all: the first morning would have told of every letter already posted).)
    if (x.v && had[key] && had[key].v === "") {
      const with_ = x.m.some(([kind, day]) => (kind === "law" || kind === "veto") && day >= isoDay(now - 2 * DAY));
      (with_ ? old : steps).push([`${key}|memo|`, key, "memo", today, x.v]);
    }
    infos.push([key, JSON.stringify({ o: x.o || [], v: x.v || "", n: x.n, t: x.t, x: x.x || null, d: x.d || "", a: x.a || [], u: `${SITE}/${st}/bill/${ses.p === "./" ? "" : `${s}/`}${num}` })]);
  }
  // A followed bill of a session that's over, filed again under a new number (2027-01-01, the owner; build_data.py's
  // write_refiled()): news once. The words are {s, n: the new one, k: 1 when the legislature's own record names the earlier
  // bill, l: 1 when that's last session's}; its title and sponsor come from refiledTitles(). The file is searched as text.
  const again = await fetch(`${SITE}/${st}/data/refiled.json`, { headers: { "Cache-Control": "no-cache" } }).then((r) => (r.ok ? r.text() : "")).catch(() => "");
  const back = [], bare = [];
  for (const key of again ? want : []) {
    const [, s, num] = key.split(":"), at = again.indexOf(`"${s}:${num}":[`);
    if (at < 0) continue;
    try {
      const [n, k, l] = JSON.parse(again.slice(again.indexOf("[", at), again.indexOf("]", at) + 1)), to = (/"(\d{4})":\{[^{]*$/.exec(again.slice(0, at)) || [])[1];
      if (!to) continue;
      back.push([`${key}|refiled|${to}`, key, "refiled", today, JSON.stringify({ s: to, n, k, l })]);
      bare.push([key, JSON.stringify({ o: [], n: num, t: "", tt: 1, x: null, d: "", a: [], u: `${SITE}/${st}/bill/${s}/${num}` })]);
    } catch (e) {}
  }
  const put = (list, seen) => env.DB.prepare("INSERT OR IGNORE INTO steps (key, bill, kind, day, words, seen) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]'), json_extract(value, '$[2]'), json_extract(value, '$[3]'), json_extract(value, '$[4]'), ?2 FROM json_each(?1)").bind(JSON.stringify(list), seen);
  // (Many meetings gone at once is more likely a failed agenda download than cancelations: none are said, and they're looked
  // at again the next morning. A moved meeting goes in before the plain new one, which has the same key.)
  const told = Object.values(ahead).reduce((n, x) => n + x.length, 0);
  if (offs.length >= 10 && offs.length * 2 > told) offs.length = 0;
  await env.DB.batch([
    put(old, 1), put(moved, now), put(offs, now), put(steps, now), put(back, now),
    env.DB.prepare("INSERT OR REPLACE INTO info (bill, json) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]') FROM json_each(?1)").bind(JSON.stringify(infos)),
    env.DB.prepare("INSERT OR IGNORE INTO info (bill, json) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]') FROM json_each(?1)").bind(JSON.stringify(bare)),
    done(n, 0),
  ]);
}
// Bills' rows in the site's status pieces (build_data.py's write_status_shards()), a few pieces a round, so a session's end
// never runs a round out of time. items: [{num, ...}] of one session; mark() saves the ones about to be looked for, before
// their pieces are read, so a piece that can't be read never holds the emails back. A piece is searched as text, not parsed
// (180 KB each). Returns [[item, its row or null, its record's first number when that's another ("A8835": "S104")]].
const PIECES = 5;
async function findRows(st, s, items, mark) {
  const file = (u) => fetch(`${SITE}/${st}/data/${u}`, { headers: { "Cache-Control": "no-cache" } }).then((r) => (r.ok ? r.text() : "")).catch(() => "");
  let h = "";
  try { h = JSON.parse(await file("status.json"))[s].h || ""; } catch (e) {}
  const n = Math.floor(h.length / 8), at = (num) => fnv(num.replace(/(\d)[A-Z]$/, "$1")) % n, text = {};
  const read = async (i) => { text[i] = await file(`v/${s}.${h.slice(8 * i, 8 * i + 8)}.t${i}.json`); };
  const pieces = n ? [...new Set(items.map((m) => at(m.num)))].slice(0, PIECES) : [], now_ = n ? items.filter((m) => pieces.includes(at(m.num))) : items;
  await mark(now_);
  await Promise.all(pieces.map(read));
  const row = (num) => {
    const x = text[at(num)] || "", i = x.indexOf(`"${num}":[`);
    if (i < 0) return null;
    let depth = 0, str = false;
    for (let j = x.indexOf("[", i); j < x.length; j++) {
      const c = x[j];
      if (str) { if (c === "\\") j++; else if (c === '"') str = false; continue; }
      if (c === '"') str = true;
      else if (c === "[") depth++;
      else if (c === "]" && !--depth) { try { return JSON.parse(x.slice(x.indexOf("[", i), j + 1)); } catch (e) { return null; } }
    }
    return null;
  };
  const out = [];
  for (const m of now_) {
    const own = row(m.num), lead = own ? "" : (new RegExp(`"${m.num}":"([A-Z]+\\d+[A-Z]?)"`).exec(text[at(m.num)] || "") || [])[1] || "";
    if (lead && !(at(lead) in text)) await read(at(lead));
    out.push([m, own || (lead ? row(lead) : null), lead]);
  }
  return out;
}
// (A row's title is cut at 140 characters, mid-word: end it at a whole one.)
const wholeWords = (t) => (t.length < 140 ? t : `${t.replace(/\s+\S*$/, "").replace(/[,;:]$/, "")}…`);
const ofSession = (rows) => { const g = rows[0].at; return [...g.split(":"), rows.filter((r) => r.at === g)]; };
// The titles of bills that died with their session this morning and came without one (2027-01-01, the owner: eleven bills
// by number alone weren't useful), each looked for once ("tt"). Returns whether it did anything.
async function endedTitles(env, start) {
  const rows = (await env.DB.prepare("SELECT i.bill, i.json FROM info i JOIN steps s ON s.bill = i.bill WHERE s.kind = 'ended' AND s.seen >= ?1 AND json_extract(i.json, '$.t') = '' AND json_extract(i.json, '$.tt') IS NULL ORDER BY i.bill").bind(start).all()).results;
  if (!rows.length) return false;
  const [st, s, mine] = ofSession(rows.map((r) => ({ bill: r.bill, at: r.bill.split(":").slice(0, 2).join(":"), num: r.bill.split(":")[2], x: JSON.parse(r.json) })));
  const put = (list) => env.DB.prepare("INSERT OR REPLACE INTO info (bill, json) SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]') FROM json_each(?1)").bind(JSON.stringify(list.map((m) => [m.bill, JSON.stringify(m.x)]))).run();
  const got = await findRows(st, s, mine, (xs) => { for (const m of xs) m.x.tt = 1; return put(xs); });
  for (const [m, r, lead] of got) { if (r) m.x.t = wholeWords(r[1]); if (lead) m.x.lead = lead; }
  await put(got.map(([m]) => m));
  return true;
}
// The same for the new versions of bills filed again: title and lead sponsor, into the step's words.
async function refiledTitles(env, start) {
  const rows = (await env.DB.prepare("SELECT key, bill, words FROM steps WHERE kind = 'refiled' AND seen >= ?1 AND json_extract(words, '$.tt') IS NULL ORDER BY key").bind(start).all()).results;
  if (!rows.length) return false;
  const [st, s, mine] = ofSession(rows.map((r) => { const x = JSON.parse(r.words); return { key: r.key, at: `${r.bill.split(":")[0]}:${x.s}`, num: x.n, x }; }));
  const put = (list) => env.DB.prepare("UPDATE steps SET words = (SELECT json_extract(value, '$[1]') FROM json_each(?1) WHERE json_extract(value, '$[0]') = steps.key) WHERE key IN (SELECT json_extract(value, '$[0]') FROM json_each(?1))").bind(JSON.stringify(list.map((m) => [m.key, JSON.stringify(m.x)]))).run();
  const got = await findRows(st, s, mine, (xs) => { for (const m of xs) m.x.tt = 1; return put(xs); });
  // (A row's eighteenth item: its sponsors, [[name, party, page], ...], the lead first.)
  for (const [m, r] of got) if (r) { m.x.t = wholeWords(r[1]); m.x.by = ((r[17] || [])[0] || [])[0] || ""; }
  await put(got.map(([m]) => m));
  return true;
}
// Each person's email for the morning, or null when none of their bills moved.
async function mailFor(env, p, today) {
  // (A step before the bill was starred isn't news to them; a meeting's day is ahead, and one since gone from the agenda
  // isn't said; a meeting gone ("off") is said only to those told of it.)
  const rows = (await env.DB.prepare(`SELECT s.* FROM steps s JOIN follows b ON b.bill = s.bill WHERE b.person = ?1 AND s.seen > ?2 AND s.seen > b.since
    AND (s.kind NOT IN ('agenda', 'moved', 'off') OR s.day >= ?3)
    AND (s.kind NOT IN ('agenda', 'moved') OR NOT EXISTS (SELECT 1 FROM steps o WHERE o.kind = 'off' AND o.bill = s.bill AND o.day = s.day AND (o.words = s.words OR substr(s.words, 1, length(o.words) + 1) = o.words || '|')))
    AND (s.kind <> 'off' OR EXISTS (SELECT 1 FROM steps g WHERE g.bill = s.bill AND g.kind IN ('agenda', 'moved') AND g.day = s.day AND (g.words = s.words OR substr(g.words, 1, length(s.words) + 1) = s.words || '|') AND g.seen <= ?2 AND g.seen > b.since))
    ORDER BY s.day`).bind(p.id, p.last_sent, today).all()).results;
  // (Bills their lists' authors added since the last email, and not already followed some other way.)
  let added = (await env.DB.prepare("SELECT x.bill, i.title FROM lists l JOIN list_bills x ON x.slug = l.slug JOIN list_info i ON i.slug = l.slug JOIN people p ON p.id = l.person WHERE l.person = ?1 AND x.added > ?2 AND x.added > l.since AND NOT EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill) ORDER BY i.title, x.bill").bind(p.id, p.last_sent).all()).results;
  // (Bills a legislator they follow introduced since the last email (or that became theirs), not already followed some
  // other way: "New bills by Sen. Zellnor Myrie: NY S 120".)
  const fresh = (await env.DB.prepare("SELECT x.bill, i.name title, m.member FROM members m JOIN member_bills x ON x.member = m.member JOIN member_info i ON i.member = m.member JOIN people q ON q.id = m.person WHERE m.person = ?1 AND x.added > ?2 AND x.added > m.since AND NOT (q.stars = 1 AND EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill)) ORDER BY i.name, x.bill").bind(p.id, p.last_sent).all()).results;
  // (by: 1 a legislator's new bill, 2 a bill sent to a governor followed.)
  added = [...added, ...fresh.map(({ member, ...x }) => ({ ...x, by: member.split("|")[1] === "G" ? 2 : 1 }))];
  if (!rows.length && !added.length) return null;
  const since = Object.fromEntries((await env.DB.prepare("SELECT bill, since FROM follows WHERE person = ?").bind(p.id).all()).results.map((x) => [x.bill, isoDay(x.since)]));
  const by = new Map();
  // (Filed again: not when they follow the new one already, and then it isn't also "New bill by Sen. ...".)
  const backAs = new Set();
  for (let i = rows.length - 1; i >= 0; i--) if (rows[i].kind === "refiled") {
    const x = JSON.parse(rows[i].words), to = `${rows[i].bill.split(":")[0]}:${x.s}:${x.n}`;
    if (since[to] && !added.some((a) => a.bill === to)) rows.splice(i, 1);
    else { rows[i].to = x; backAs.add(to); }
  }
  added = added.filter((a) => !backAs.has(a.bill));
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
    const [st, s] = b.split(":"), same = list.find((x) => x.st === st && x.s === s && (x.n === info[b].n || (info[b].lead || b.split(":")[2]) === (x.lead || x.key.split(":")[2])));
    if (same) { same.keys.push(b); same.steps.push(...by.get(b).filter((y) => !same.steps.some((z) => z.kind === y.kind && z.day === y.day && z.words === y.words))); }
    else list.push({ key: b, keys: [b], st, s, ...info[b], steps: by.get(b) });
  }
  // (Which lists a bill is on, for one that isn't starred.)
  const on = (await env.DB.prepare("SELECT x.bill, i.title FROM lists l JOIN list_bills x ON x.slug = l.slug JOIN list_info i ON i.slug = l.slug JOIN people p ON p.id = l.person WHERE l.person = ?1 AND NOT (p.stars = 1 AND EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill))").bind(p.id).all()).results;
  for (const b of list) b.lists = [...new Set(on.filter((x) => b.keys.includes(x.bill)).map((x) => x.title).filter(Boolean))];
  // (And whose bill it is, for a legislator's bill that isn't starred: "By Sen. Zellnor Myrie"; not a governor's, house "G".)
  const mine = (await env.DB.prepare("SELECT x.bill, i.name FROM members m JOIN member_bills x ON x.member = m.member JOIN member_info i ON i.member = m.member JOIN people p ON p.id = m.person WHERE m.person = ?1 AND substr(m.member, 4, 1) <> 'G' AND NOT (p.stars = 1 AND EXISTS (SELECT 1 FROM bills b WHERE b.person = ?1 AND b.bill = x.bill))").bind(p.id).all()).results;
  for (const b of list) b.by = [...new Set(mine.filter((x) => b.keys.includes(x.bill)).map((x) => x.name).filter(Boolean))];
  if (!list.length && !added.length) return null;
  const lists = (await env.DB.prepare("SELECT i.title FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE l.person = ? ORDER BY l.since").bind(p.id).all()).results.map((x) => x.title);
  const ms = (await env.DB.prepare("SELECT m.member, i.name FROM members m LEFT JOIN member_info i ON i.member = m.member WHERE m.person = ? ORDER BY m.since").bind(p.id).all()).results;
  const gov = (x) => x.member.split("|")[1] === "G", nameOf = (x) => x.name || x.member.split("|")[3] || "";
  const members = ms.filter((x) => !gov(x)).map(nameOf), govs = ms.filter(gov).map(nameOf);
  // ("Chip in" at the end of at most one email a week per person (2026-12-17, the owner): the hits table keeps when it
  // last went, as the sign-up limits do.)
  const chip = !(await over(env, `c${p.id}`, 1, 6.5 * 24));
  return alertMail(p.email, list, await keyFor(env, p.id), today, added, { often: p.often, stars: p.stars, lists, members, govs, chip });
}
// The owner's readership page (tools/readership.py, 2026-12-18): counts only, never an address or a bill list of one person.
async function stats(req, env, now) {
  const want = env.STATS_KEY || "", got = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!want) return json({ error: "Not found." }, 404);
  if (!same(await sha(got), await sha(want))) return json({ error: "Not allowed." }, 401);
  const all = async (q, ...a) => (await env.DB.prepare(q).bind(...a).all()).results;
  const one = async (q, ...a) => await env.DB.prepare(q).bind(...a).first();
  return json({
    day: isoDay(now), cap: +env.DAILY_CAP || 95, open: (env.ALLOW || "").split(/\s+/).includes("*"),
    people: await one("SELECT COUNT(*) n, COALESCE(SUM(often = 'd'), 0) daily, COALESCE(SUM(often = 'w'), 0) weekly, COALESCE(SUM(stars), 0) stars FROM people"),
    joined: await all("SELECT date(created / 1000, 'unixepoch') day, COUNT(*) n FROM people GROUP BY day ORDER BY day"),
    // (Different addresses not yet subscribed: a confirmed ask stays in asks until it expires, so the plain count had the
    // new subscribers in it too: 3 for 1, 2026-12-21.)
    waiting: (await one("SELECT COUNT(DISTINCT email) n FROM asks WHERE expires > ? AND email NOT IN (SELECT email FROM people)", now)).n,
    follow: await one("SELECT (SELECT COUNT(*) FROM bills) bills, (SELECT COUNT(DISTINCT person) FROM bills) bill_people, (SELECT COUNT(DISTINCT person) FROM lists) list_people, (SELECT COUNT(DISTINCT slug) FROM lists) lists, (SELECT COUNT(DISTINCT person) FROM members) member_people, (SELECT COUNT(DISTINCT member) FROM members) members, (SELECT COUNT(DISTINCT bill) FROM follows) followed"),
    tallies: await all("SELECT k, n FROM hits WHERE k LIKE 'sent%' OR k LIKE 'mail%' OR k LIKE 'unsub%' OR k LIKE 'short%' ORDER BY k"),
    blocked: await all("SELECT day, why, COUNT(*) n FROM blocked GROUP BY day, why ORDER BY day"),
    // (The mornings that ran to their last round, newest first: shortfall()'s warned<day>, for check_site.py's daily
    // check that the emails still go out. 2026-12-23.)
    rounds: (await all("SELECT substr(k, 7) day FROM hits WHERE k LIKE 'warned%' ORDER BY k DESC LIMIT 7")).map((r) => r.day),
  });
}

// Who has news and is due an email (since ?1, the day's start; ?2: 1 on Mondays, when the weekly ones are due).
const HAS_NEWS = "p.last_sent < ?1 AND (p.often = 'd' OR ?2 = 1) AND (EXISTS (SELECT 1 FROM follows b JOIN steps s ON s.bill = b.bill WHERE b.person = p.id AND s.seen > p.last_sent AND s.seen > b.since) OR EXISTS (SELECT 1 FROM lists l JOIN list_bills x ON x.slug = l.slug WHERE l.person = p.id AND x.added > p.last_sent AND x.added > l.since) OR EXISTS (SELECT 1 FROM members m JOIN member_bills x ON x.member = m.member WHERE m.person = p.id AND x.added > p.last_sent AND x.added > m.since))";

// The limits, said out loud (2026-12-22, the owner: "Can we make it not quiet?"). At the morning's last round, once a day:
// what didn't get done (lists or legislators followed but not read today, states whose news wasn't taken in, people with
// news who got no email: the daily cap or the morning ran out) goes to the site's inbox, and into hits as short<day>:<what>
// for the readership page. Nothing about who.
async function shortfall(env, today, now) {
  const first = await env.DB.prepare("INSERT INTO hits (k, n, expires) VALUES (?1, 1, ?2) ON CONFLICT (k) DO NOTHING RETURNING n").bind(`warned${today}`, now + 400 * DAY).first();
  if (!first) return;
  const n = async (q, ...a) => (await env.DB.prepare(q).bind(...a).first())?.n || 0;
  const start = Date.parse(`${today}T05:00:00Z`), monday = eastern(now).getUTCDay() === 1;
  const short = {
    // (Only what was followed before its reading closed, 11:30 and 11:45 UTC: one followed later is read tomorrow, not short;
    // 2026-12-24, a senator-elect followed at 12:05 was reported as "ran out of room".)
    lists: await n("SELECT COUNT(DISTINCT l.slug) n FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE (i.day IS NULL OR i.day <> ?1) AND l.since < ?2", today, Date.parse(`${today}T11:30:00Z`)),
    legislators: await n("SELECT COUNT(DISTINCT m.member) n FROM members m LEFT JOIN member_info i ON i.member = m.member WHERE (i.day IS NULL OR i.day <> ?1) AND m.since < ?2", today, Date.parse(`${today}T11:45:00Z`)),
    states: await n("SELECT COUNT(DISTINCT substr(bill, 1, 2)) n FROM follows WHERE substr(bill, 1, 2) NOT IN (SELECT st FROM states WHERE day = ?)", today),
    people: await n(`SELECT COUNT(*) n FROM people p WHERE ${HAS_NEWS}`, start, monday ? 1 : 0),
  };
  const sent = (await env.DB.prepare("SELECT n FROM hits WHERE k = ?").bind(`sent${today}`).first())?.n || 0;
  const left = Object.entries(short).filter(([, v]) => v > 0);
  if (!left.length) return;
  await env.DB.batch(left.map(([k, v]) => tally(env, `short${today}:${k}`, v, now)));
  await send(env, [shortMail(short, sent, +env.DAILY_CAP || 95)]).catch(() => {});
}

export async function morning(env, now = Date.now()) {
  const today = isoDay(now), monday = eastern(now).getUTCDay() === 1;
  // (The last round of the morning, 13:55 UTC: say what's left undone, if anything.)
  if (new Date(now).getUTCHours() === 13 && new Date(now).getUTCMinutes() >= 55) return shortfall(env, today, now);
  const stale = (await env.DB.prepare("SELECT DISTINCT l.slug FROM lists l LEFT JOIN list_info i ON i.slug = l.slug WHERE i.day IS NULL OR i.day <> ? LIMIT 15").bind(today).all()).results;
  // (A list that can't be read today is tried for the first half hour, then left as it was.)
  if (stale.length && new Date(now).getUTCHours() === 11 && new Date(now).getUTCMinutes() < 30) { for (const { slug } of stale) await readList(env, slug, today, now).catch(() => {}); return; }
  // (Then the legislators followed, each one's bills, before their states' news is taken in: until 11:45.)
  const staleM = (await env.DB.prepare("SELECT DISTINCT m.member FROM members m LEFT JOIN member_info i ON i.member = m.member WHERE i.day IS NULL OR i.day <> ? LIMIT 12").bind(today).all()).results;
  if (staleM.length && new Date(now).getUTCHours() === 11 && new Date(now).getUTCMinutes() < 45) { const got = new Map(); for (const { member } of staleM) await readMember(env, member, today, now, got).catch(() => {}); return; }
  const sts = (await env.DB.prepare("SELECT DISTINCT substr(bill, 1, 2) st FROM follows WHERE substr(bill, 1, 2) NOT IN (SELECT st FROM states WHERE day = ?) LIMIT 8").bind(today).all()).results;
  if (sts.length) { for (const { st } of sts) await readState(env, st, today, now).catch(() => {}); return; }
  const start = Date.parse(`${today}T05:00:00Z`);
  // (Until 13:00 UTC; after that the emails go with the titles they have.)
  if (new Date(now).getUTCHours() < 13 && (await endedTitles(env, start).catch(() => false) || await refiledTitles(env, start).catch(() => false))) return;
  const key = `sent${today}`, used = (await env.DB.prepare("SELECT n FROM hits WHERE k = ?").bind(key).first())?.n || 0, room = Math.min(20, (+env.DAILY_CAP || 95) - used);
  if (room <= 0) return;
  // (Those with news, longest since their last email first. A state held today keeps its news for another day: none was taken in.)
  const ready = (await env.DB.prepare(`SELECT p.* FROM people p WHERE ${HAS_NEWS} ORDER BY p.last_sent LIMIT ?3`).bind(start, monday ? 1 : 0, room).all()).results;
  const mails = [], ids = [];
  for (const p of ready) {
    if (!allowed(env, p.email)) continue;
    const m = await mailFor(env, p, today);
    ids.push(p.id);
    if (m) mails.push(m);
  }
  if (mails.length) await send(env, mails, await sha(`${today}${ids.join()}`));
  if (ids.length) await env.DB.batch([...ids.map((id) => env.DB.prepare("UPDATE people SET last_sent = ? WHERE id = ?").bind(now, id)),
    tally(env, key, mails.length, now)]);
  else await env.DB.batch([
    env.DB.prepare("DELETE FROM asks WHERE expires < ?").bind(now), env.DB.prepare("DELETE FROM hits WHERE expires < ?").bind(now),
    env.DB.prepare("DELETE FROM steps WHERE seen < ? AND day < ?").bind(now - 60 * DAY, isoDay(now - 30 * DAY)), env.DB.prepare("DELETE FROM info WHERE bill NOT IN (SELECT bill FROM follows)"),
    env.DB.prepare("DELETE FROM list_info WHERE slug NOT IN (SELECT slug FROM lists)"), env.DB.prepare("DELETE FROM list_bills WHERE slug NOT IN (SELECT slug FROM lists)"),
    env.DB.prepare("DELETE FROM member_info WHERE member NOT IN (SELECT member FROM members)"), env.DB.prepare("DELETE FROM member_bills WHERE member NOT IN (SELECT member FROM members)")]);
}

export default {
  async fetch(req, env) {
    try { return await handle(req, env); } catch (e) { return new URL(req.url).pathname.match(/signup|sync/) || req.method === "POST" ? json({ error: "Something went wrong. Please try again." }, 500) : html("Something went wrong", "<h1>Something went wrong</h1><p>Please try again.</p>", 500); }
  },
  async scheduled(event, env, ctx) { ctx.waitUntil(morning(env, event.scheduledTime)); },
};
