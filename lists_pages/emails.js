// The bill emails in the pages (notes/email-alerts.md; alerts_worker/ sends them): the "Email me updates" link, and a
// signed-up browser's stars kept in step with its emails. Not public yet (2026-12-10): nothing shows, and nothing is
// sent, in a browser that hasn't opened /your-bills/?emails=test.
const BillEmails = (() => {
  const KEY = "abt-emails", TEST = "abt-emails-test";   // KEY: {key, sent: [bills the Worker has]}
  const get = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const put = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch (e) {} };
  const rec = () => { try { const o = JSON.parse(get(KEY)); return o && o.key ? o : null; } catch (e) { return null; } };
  const site = location.hostname === "statebilltracker.org";
  if (/[?&]emails=test\b/.test(location.search)) put(TEST, "1");
  const shown = () => site && !!(get(TEST) || rec());
  // Every starred bill in this browser, "ny:2025:S120".
  function stars() {
    const out = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const m = /^abt:([a-z]{2}):watch$/.exec(localStorage.key(i));
        if (m) for (const k of Object.keys(JSON.parse(localStorage.getItem(m[0])) || {})) if (/^\d{4}:[A-Z]+\d+$/.test(k)) out.push(`${m[1]}:${k}`);
      }
    } catch (e) { return null; }
    return out;
  }
  function sync() {
    const r = rec(), now = site && r && stars();
    if (!now) return;
    const was = r.sent || [], add = now.filter((b) => !was.includes(b)), remove = was.filter((b) => !now.includes(b));
    if (!add.length && !remove.length) return;
    fetch("/emails/sync", { method: "POST", keepalive: true, body: JSON.stringify({ key: r.key, add, remove }) }).then((x) => {
      if (x.ok) put(KEY, JSON.stringify({ key: r.key, sent: now }));
      else if (x.status === 404) put(KEY, null);   // (unsubscribed, here or elsewhere)
    }).catch(() => {});
  }
  // The link, for a line of small text: "" where it isn't shown.
  function link() {
    if (!shown()) return "";
    const r = rec();
    return r ? `<a href="/emails/settings?k=${encodeURIComponent(r.key)}">Email settings</a>` : '<button type="button" class="linkish" data-emailme aria-expanded="false">Email me updates</button>';
  }
  function form(box) {
    box.innerHTML = '<form class="emailme" style="max-width:460px;margin:8px 0 16px"><label style="display:block;font-size:14px;margin:0 0 6px" for="emailmeto">At most one email a day, only when a bill moves</label><span style="display:flex;flex-wrap:wrap;gap:8px"><input id="emailmeto" type="email" required autocomplete="email" placeholder="Your email" style="flex:1 1 220px;min-width:0;min-height:40px;box-sizing:border-box;padding:0 12px;font:inherit;font-size:16px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px"><button class="btn">Email me</button></span><p role="status" style="margin:8px 0 0"></p></form>';
    const f = box.firstChild, say = f.querySelector("[role=status]");
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const b = f.querySelector("button"), email = f.querySelector("input").value;
      b.disabled = true; say.textContent = "";
      try {
        const r = await fetch("/emails/signup", { method: "POST", body: JSON.stringify({ email, bills: stars() || [] }) }), d = await r.json();
        if (d.ok) { const p = document.createElement("p"); p.textContent = `Check your email: we sent ${email} a link to confirm.`; p.setAttribute("role", "status"); box.replaceChildren(p); return; }
        say.textContent = d.error || "Something went wrong. Please try again.";
      } catch (err) { say.textContent = "Something went wrong. Please try again."; }
      b.disabled = false;
    });
    f.querySelector("input").focus();
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("[data-emailme]"), box = b && document.getElementById("emailbox");
    if (!box) return;
    const open = !box.firstChild;
    b.setAttribute("aria-expanded", String(open));
    if (open) form(box); else box.replaceChildren();
  });
  if (site) {
    setTimeout(sync, 3000);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") sync(); });
  }
  return { link, sync };
})();
