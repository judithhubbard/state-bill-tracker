// The bill emails in the pages (notes/email-alerts.md; alerts_worker/ sends them): the "Email me updates" link, and a
// signed-up browser's stars kept in step with its emails. Public since 2026-12-15 (the owner); before, only a browser
// that had opened /your-bills/?emails=test saw it.
const BillEmails = (() => {
  const KEY = "abt-emails", TEST = "abt-emails-test";   // KEY: {key, sent: [starred bills the Worker has], stars: emails cover them (missing: yes), lists: [slugs they cover], msent: [legislators followed the Worker has]}
  const get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const put = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) {} };
  const rec = () => { try { const o = JSON.parse(get(KEY)); return o && o.key ? o : null; } catch (e) { return null; } };
  const site = location.hostname === "statebilltracker.org";
  if (/[?&]emails=test\b/.test(location.search)) put(TEST, "1");
  const shown = () => site;
  // Every starred bill in this browser, "ny:2025:S120".
  function stars() {
    const out = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const m = /^abt:([a-z]{2,3}):watch$/.exec(localStorage.key(i));
        if (m) for (const k of Object.keys(JSON.parse(localStorage.getItem(m[0])) || {})) if (/^\d{4}:[A-Z]+\d+$/.test(k)) out.push(`${m[1]}:${k}`);
      }
    } catch (e) { return null; }
    return out;
  }
  // The legislators followed in this browser (lists_pages/memberfollow.js, where the page has it; else null: not sent).
  const members = () => (typeof MemberFollow === "undefined" ? null : MemberFollow.forEmails());
  function sync() {
    const r = rec(), now = site && r && r.stars !== false && stars();
    if (!now) return;
    const was = r.sent || [], add = now.filter((b) => !was.includes(b)), remove = was.filter((b) => !now.includes(b));
    // (Their bills go with the starred bills' emails, 2026-12-12: followed while those are on.)
    const ms = members(), mwas = r.msent || [], madd = ms ? ms.filter((m) => !mwas.includes(m)) : [], mremove = ms ? mwas.filter((m) => !ms.includes(m)) : [];
    if (!add.length && !remove.length && !madd.length && !mremove.length) return;
    fetch("/emails/sync", { method: "POST", keepalive: true, body: JSON.stringify({ key: r.key, add, remove, madd, mremove }) }).then((x) => {
      if (x.ok) return x.json().then((d) => put(KEY, JSON.stringify({ key: r.key, sent: d.stars === false ? [] : now, stars: d.stars, lists: d.lists, msent: d.stars === false ? [] : ms || mwas })));
      else if (x.status === 404) put(KEY, null);   // (unsubscribed, here or elsewhere)
    }).catch(() => {});
  }
  // The link, for a line of small text (Starred, or with slug that list's): "" where it isn't shown; "Email settings" where
  // its emails are on (quiet: nothing then, as in a starred bill's own panel, where every bill would say it again).
  function link(slug = "", quiet = false) {
    if (!shown()) return "";
    const r = rec(), on = r && (slug ? (r.lists || []).includes(slug) : r.stars !== false);
    if (on && quiet) return "";
    return on ? `<a href="/emails/settings?k=${encodeURIComponent(r.key)}">Email settings</a>` : `<button type="button" class="linkish" data-emailme="${String(slug).replace(/[^a-z0-9-]/g, "")}" aria-expanded="false">Email me updates</button>`;
  }
  // Already signed up: the list (or the starred bills) turned on, no form.
  async function turnOn(btn, slug) {
    const r = rec();
    btn.disabled = true;
    try {
      const x = await fetch("/emails/list", { method: "POST", body: JSON.stringify({ key: r.key, slug, on: true }) }), d = await x.json();
      if (x.status === 404) { put(KEY, null); btn.disabled = false; return; }   // (unsubscribed: the next click asks for an address)
      if (!d.ok) throw new Error();
      put(KEY, JSON.stringify({ key: r.key, sent: r.sent && r.stars !== false ? r.sent : [], stars: d.stars, lists: d.lists, msent: r.msent && r.stars !== false ? r.msent : [] }));
      sync();
      const s = document.createElement("span"); s.setAttribute("role", "status"); s.innerHTML = `Emails on · ${link(slug)}`;
      btn.replaceWith(s);
    } catch (e) { btn.disabled = false; btn.textContent = "Couldn’t turn on emails. Try again."; }
  }
  // (label: the line over the address, when the place says it better; focus: not when the box opens by itself.)
  // (o: a bill's quiet row, ask() below: no line over the address but a note under it, o.note; the input named by o.aria;
  // the bill, o.extra ("nj:2026:S413"), sent with the starred bills; o.done(email) once the sign-up is in.)
  function form(box, slug, label = "", focus = true, o = null) {
    const input = (basis, aria) => `<input id="emailmeto" type="email" required autocomplete="email" placeholder="Your email"${aria ? ` aria-label="${aria.replace(/"/g, "&quot;")}"` : ""} style="flex:1 1 ${basis}px;min-width:0;min-height:40px;box-sizing:border-box;padding:0 12px;font:inherit;font-size:16px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px">`;
    box.innerHTML = o
      ? `<form class="emailme" style="width:100%;max-width:460px;margin:0"><span style="display:flex;flex-wrap:wrap;gap:8px">${input(150, o.aria)}<button class="btn act-btn" style="min-height:40px">Email me</button></span><p class="emnote" style="margin:6px 0 0;font-size:13.5px;color:var(--ink-2)">${o.note}</p><p role="status" style="margin:4px 0 0"></p></form>`
      : `<form class="emailme" style="max-width:460px;margin:8px 0 16px"><label style="display:block;font-size:14px;margin:0 0 6px" for="emailmeto">${label || `Email me when ${slug ? "a bill on this list" : "a bill on your watchlist"} moves, at most one email per day.`}</label><span style="display:flex;flex-wrap:wrap;gap:8px">${input(220)}<button class="btn act-btn" style="min-height:40px">Email me</button></span><p role="status" style="margin:8px 0 0"></p></form>`;
    const f = box.firstChild, say = f.querySelector("[role=status]");
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const b = f.querySelector("button"), email = f.querySelector("input").value;
      b.disabled = true; say.textContent = "";
      try {
        const bills = [...new Set([...(stars() || []), ...(o && o.extra ? [o.extra] : [])])];
        const r = await fetch("/emails/signup", { method: "POST", body: JSON.stringify(slug ? { email, lists: [slug] } : { email, bills, members: members() || [] }) }), d = await r.json();
        if (d.ok) {
          try { window.countUse?.(slug ? "emails/signed up/list" : o ? "emails/signed up/bill" : "emails/signed up/stars"); } catch (err) {}
          if (o && o.done) { o.done(email); return; }
          const p = document.createElement("p"); p.textContent = `Check your email: we sent ${email} a link to confirm.`; p.setAttribute("role", "status"); box.replaceChildren(p); return;
        }
        say.textContent = d.error || "Something went wrong. Please try again.";
      } catch (err) { say.textContent = "Something went wrong. Please try again."; }
      b.disabled = false;
    });
    if (focus) f.querySelector("input").focus();
  }
  // The address box shown at once, with no link to open it (after a bill is starred from "Did you send it?", 2026-12-17,
  // the owner): true if shown, false where emails aren't offered or this browser already has them.
  function offer(box, label) {
    if (!shown() || rec() || !box) return false;
    form(box, "", label, false);
    return true;
  }
  // A bill's "Email me when it moves" (tracker.html's billMail(), 2026-12-30, the owner): the address box with the note
  // under it; the bill goes with the sign-up and o.done(email) stars it.
  function ask(box, o) { if (shown() && box) form(box, "", "", true, o); }
  // Where this browser stands: null where emails aren't offered, "" not signed up, "on" its starred bills' emails on,
  // "off" signed up (for a list, say) with those off.
  function state() { if (!shown()) return null; const r = rec(); return !r ? "" : r.stars !== false ? "on" : "off"; }
  // Turns the starred bills' emails on for a browser signed up with them off; true once done.
  async function starsOn() {
    const r = rec();
    if (!r) return false;
    try {
      const x = await fetch("/emails/list", { method: "POST", body: JSON.stringify({ key: r.key, slug: "", on: true }) });
      if (x.status === 404) { put(KEY, null); return false; }
      const d = await x.json();
      if (!d.ok) return false;
      put(KEY, JSON.stringify({ key: r.key, sent: [], stars: d.stars, lists: d.lists, msent: [] }));
      return d.stars !== false;
    } catch (e) { return false; }
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("[data-emailme]"), slug = b && b.dataset.emailme;
    if (!b) return;
    if (rec()) return turnOn(b, slug);
    const near = b.closest("[data-emailarea]"), box = (near && near.querySelector(".emailbox")) || document.getElementById("emailbox");
    if (!box) return;
    const open = !box.firstChild;
    for (const x of document.querySelectorAll(".emailbox")) x.replaceChildren();
    b.setAttribute("aria-expanded", String(open));
    if (open) form(box, slug);
  });
  if (site) {
    setTimeout(sync, 3000);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") sync(); });
  }
  return { link, sync, offer, ask, state, starsOn };
})();
