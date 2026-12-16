// Private suggestions to a list's author (2026-12-09, the owner). On a shared list's page (/list/<slug>, /by/<group>/<short>)
// a visitor gets "Suggest a bill or a change ›", which opens a short form under the list's actions: the suggestion, the state
// it's about (required: the author weighs where it comes from), a bill number, a name and an email for a reply (each
// optional). It goes to the lists Worker (POST /lists/<slug>/suggest) and only the list's editors read it: in the list's tab
// on Your bills and on the list's page in a browser that holds its key, "3 new suggestions" opens them, each with Mark read
// and Delete (GET, PUT and DELETE /lists/<slug>/suggestions with X-Edit-Key). build_site.sh puts this in list.html and
// yourbills.html after common.js (api(), esc(), stName(), NAMES, editKeyFor(), countUse()); its styles are suggest.css.
const Suggest = (() => {
  const MAX = 1000;
  // ---- The visitor's form ----
  // The states to choose from: Congress, then the states and DC by name.
  const stateOptions = (pick) => `<option value="">Choose…</option>`
    + ["us", ...Object.keys(NAMES).filter((s) => s !== "us").sort((a, b) => stName(a).localeCompare(stName(b)))]
      .map((s) => `<option value="${s}"${s === pick ? " selected" : ""}>${esc(stName(s))}</option>`).join("");
  const link = () => '<button type="button" class="linkish sg-open" data-sg="open" aria-expanded="false">Suggest a bill or a change<span aria-hidden="true"> ›</span></button>';
  function formHtml(l) {
    const id = (n) => `sg-${n}`;
    return `<form class="sg-form" novalidate>
<label for="${id("msg")}">Your suggestion</label>
<textarea id="${id("msg")}" name="message" rows="4" maxlength="${MAX}" required></textarea>
<div class="sg-two">
  <div><label for="${id("st")}">State</label><select id="${id("st")}" name="state" required>${stateOptions(l.state !== "all" ? l.state : "")}</select></div>
  <div><label for="${id("bill")}">Bill number <span class="sg-opt">(optional)</span></label><input type="text" id="${id("bill")}" name="bill" maxlength="20" autocomplete="off" placeholder="HB 1234"></div>
</div>
<label for="${id("name")}">Your name <span class="sg-opt">(optional)</span></label>
<input type="text" id="${id("name")}" name="name" maxlength="80" autocomplete="name">
<label for="${id("mail")}">Email, if you&rsquo;d like a reply</label>
<input type="email" id="${id("mail")}" name="email" maxlength="120" autocomplete="email" aria-describedby="${id("mailnote")}">
<p class="sg-note" id="${id("mailnote")}">Only the list&rsquo;s author sees it.</p>
<div class="sg-hp" aria-hidden="true"><label>Leave this empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
<p class="sg-err err" role="alert" hidden></p>
<div class="sg-go"><button type="submit" class="btn primary">Send</button><button type="button" class="linkish" data-sg="cancel">Cancel</button></div>
</form>`;
  }
  // The link (or, once sent, "Sent to the list's author."), in `box`, for a visitor to list `l`.
  function drawLink(box, l) {
    if (!box) return;
    box.dataset.slug = l.slug;
    box.hidden = false;
    box.innerHTML = link();
    box.onclick = (e) => {
      const b = e.target.closest("[data-sg]");
      if (!b) return;
      if (b.dataset.sg === "open" && b.getAttribute("aria-expanded") !== "true") {
        box.innerHTML = `${link().replace('aria-expanded="false"', 'aria-expanded="true"')}${formHtml(l)}`;
        box.querySelector("form").onsubmit = (ev) => { ev.preventDefault(); send(box, l); };
        box.querySelector("textarea")?.focus();
        countUse("list/suggest opened");
        return;
      }
      // (The link again, or Cancel: the form closes.)
      drawLink(box, l);
      box.querySelector(".sg-open")?.focus();
    };
  }
  async function send(box, l) {
    const f = box.querySelector("form"), err = f.querySelector(".sg-err"), go = f.querySelector('button[type="submit"]');
    const v = Object.fromEntries([...new FormData(f)].map(([k, x]) => [k, String(x).trim()]));
    const say = (t, el) => { err.textContent = t; err.hidden = !t; if (el) el.focus(); };
    if (!v.message) return say("Write your suggestion.", f.message);
    if (!v.state) return say("Choose the state it's about.", f.state);
    if (v.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.email)) return say("That email doesn't look right.", f.email);
    say("");
    go.disabled = true; go.textContent = "Sending…";
    try {
      await api(`/lists/${encodeURIComponent(l.slug)}/suggest`, { method: "POST", body: JSON.stringify(v) });
      box.innerHTML = '<p class="sg-sent" role="status" tabindex="-1">Sent to the list&rsquo;s author.</p>';
      box.querySelector(".sg-sent").focus();
      countUse("list/suggestion sent");
    } catch (e) {
      go.disabled = false; go.textContent = "Send";
      say(e.status === 400 || e.status === 429 ? e.message : "It couldn't be sent just now. Try again in a moment.");
    }
  }

  // ---- The author's suggestions ----
  // The key this browser holds for a list: made with the list editor or Your bills (common.js's editKeyFor()), or shared
  // from a state's Watchlist tab (abt:<st>:published:<session>).
  function keyOf(l) {
    const k = editKeyFor(l.slug);
    if (k || l.state === "all") return k;
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const n = localStorage.key(i) || "";
        if (!n.startsWith(`abt:${l.state}:published:`)) continue;
        const p = JSON.parse(localStorage.getItem(n) || "null");
        if (p?.slug === l.slug && p.editKey) return p.editKey;
      }
    } catch (e) {}
    return "";
  }
  const GOT = new Map(), OPEN = new Set(), ASKED = new Map();   // slug -> {items, unread}; inboxes open; slug -> the request
  const BOX = new Map(), HEARD = [];                            // slug -> [box, list] drawn; what to tell when a count changes
  const told = () => { for (const f of HEARD) try { f(); } catch (e) {} };
  const day = (iso) => { const t = new Date(iso); return isNaN(t) ? "" : t.toLocaleDateString("en-US", { month: "short", day: "numeric", ...(t.getFullYear() !== new Date().getFullYear() ? { year: "numeric" } : {}) }); };
  // ("Add to the list" where this page can change the list: Your bills, which holds its key (named.js). 2026-12-16, the
  // owner: the weekly county check, tools/county_resolutions.py, suggests the bills a county's resolution names.)
  const addable = (slug) => typeof NamedLists !== "undefined" && !!NamedLists.read?.()[slug];
  const ADDED = new Set();   // suggestions whose bill was added in this visit
  // A suggested bill's site record: its code ("ny:2025:S10309"), from any of the numbers given ("A11024 S10309"), the
  // newest session first; "" when none is found.
  async function codeOf(st, bill) {
    const nums = String(bill || "").toUpperCase().replace(/[.\-]/g, "").split(/\s+/).map((n) => n.replace(/^([A-Z]+)\s*(\d+)[A-Z]?$/, "$1$2")).filter(Boolean);
    const ix = await statusIndex(), sessions = Object.keys(ix?.[st] || {}).sort().reverse();
    for (const s of sessions) for (const n of nums) {
      const r = await statusOf(st, s, n);
      if (r?.bills?.[n]) return `${st}:${s}:${n}`;
      const lead = r && Object.keys(r.bills || {})[0];
      if (lead && r.alias?.[n] === lead) return `${st}:${s}:${lead}`;
    }
    return "";
  }
  function itemHtml(x, title, slug) {
    const facts = [day(x.at), esc(stName(x.state || "")), x.bill ? esc(x.bill) : "", x.name ? esc(x.name) : ""].filter(Boolean).join('<span aria-hidden="true"> · </span>');
    const mail = x.email ? `<a href="mailto:${esc(x.email)}?subject=${esc(encodeURIComponent(`Your suggestion for “${title}”`))}">${esc(x.email)}</a>` : "";
    return `<li class="sg-item${x.read ? "" : " sg-new"}">${x.read ? "" : '<span class="sg-dot" aria-hidden="true"></span><span class="wr-vh">New. </span>'}`
      + `<p class="sg-facts">${facts}${mail ? `<span aria-hidden="true"> · </span>${mail}` : ""}</p><p class="sg-text">${esc(x.message)}</p>`
      + `<p class="sg-acts">${ADDED.has(x.id) ? '<span class="sg-done">Added</span>' : x.bill && addable(slug) ? `<button type="button" class="linkish sg-add" data-sgadd="${esc(x.id)}">Add to the list</button>` : ""}${x.read ? "" : `<button type="button" class="linkish" data-sgread="${esc(x.id)}">Mark read</button>`}<button type="button" class="linkish sg-del" data-sgdel="${esc(x.id)}">Delete</button></p></li>`;
  }
  function drawInbox(box, l) {
    const s = GOT.get(l.slug);
    if (!s || !s.items.length) { box.innerHTML = ""; box.hidden = true; return; }
    const open = OPEN.has(l.slug), n = s.items.length;
    const label = s.unread ? `${s.unread} new suggestion${s.unread === 1 ? "" : "s"}` : `${n} suggestion${n === 1 ? "" : "s"}`;
    box.hidden = false;
    box.innerHTML = `<button type="button" class="linkish sg-open${s.unread ? " sg-has" : ""}" data-sgtoggle aria-expanded="${open}">${s.unread ? '<span class="sg-dot" aria-hidden="true"></span>' : ""}${label}</button>`
      + (open ? `<ol class="sg-items">${s.items.map((x) => itemHtml(x, l.title || "your list", l.slug)).join("")}</ol>`
        + (s.unread > 1 ? '<p class="sg-acts"><button type="button" class="linkish" data-sgall>Mark all read</button></p>' : "") : "");
  }
  // The suggestions for list `l` (its key: `key`) in `box`: nothing when there are none. Asked of the Worker once a visit.
  async function inbox(box, l, key, count = "list") {
    if (!box || !key) return;
    box.dataset.slug = l.slug;
    BOX.set(l.slug, [box, l]);
    box.onclick = async (e) => {
      const t = e.target.closest("[data-sgtoggle]");
      if (t) {
        if (OPEN.has(l.slug)) OPEN.delete(l.slug); else { OPEN.add(l.slug); countUse(`${count}/suggestions opened`); }
        drawInbox(box, l);
        box.querySelector("[data-sgtoggle]")?.focus();
        return;
      }
      // A suggested bill added to the list (its suggestion then read).
      const ad = e.target.closest("[data-sgadd]");
      if (ad) {
        const x = GOT.get(l.slug)?.items.find((y) => y.id === ad.dataset.sgadd);
        if (!x) return;
        ad.textContent = "Adding…";
        const code = await codeOf(x.state, x.bill);
        if (!code || !NamedLists.add(l.slug, code)) { ad.textContent = code ? "The list is full" : "Not found on the site"; return; }
        ADDED.add(x.id);
        countUse(`${count}/suggestion added`);
        if (!x.read) {
          try { GOT.set(l.slug, await api(`/lists/${encodeURIComponent(l.slug)}/suggestions`, { method: "PUT", headers: { "X-Edit-Key": key }, body: JSON.stringify({ read: [x.id] }) })); told(); } catch (err) {}
        }
        drawInbox(box, l);
        box.querySelector("[data-sgtoggle]")?.focus();
        return;
      }
      const r = e.target.closest("[data-sgread], [data-sgdel], [data-sgall]");
      if (!r) return;
      const path = `/lists/${encodeURIComponent(l.slug)}/suggestions`, headers = { "X-Edit-Key": key };
      try {
        const got = r.dataset.sgdel ? await api(`${path}/${encodeURIComponent(r.dataset.sgdel)}`, { method: "DELETE", headers })
          : await api(path, { method: "PUT", headers, body: JSON.stringify(r.hasAttribute("data-sgall") ? { all: true } : { read: [r.dataset.sgread] }) });
        GOT.set(l.slug, got);
        told();
        countUse(`${count}/suggestion ${r.dataset.sgdel ? "deleted" : "read"}`);
        drawInbox(box, l);
        (box.querySelector(".sg-items [data-sgread], .sg-items [data-sgdel]") || box.querySelector("[data-sgtoggle]"))?.focus();
      } catch (err) { r.textContent = "Try again"; }
    };
    if (!ASKED.has(l.slug)) ASKED.set(l.slug, api(`/lists/${encodeURIComponent(l.slug)}/suggestions`, { headers: { "X-Edit-Key": key } }).then((s) => { GOT.set(l.slug, s); told(); }).catch(() => {}));
    if (GOT.has(l.slug)) drawInbox(box, l);
    await ASKED.get(l.slug);
    if (box.isConnected) drawInbox(box, l);
  }
  // The box under a list's actions (after .lactbox in `top`), made once.
  function boxIn(top) {
    if (!top) return null;
    let b = top.querySelector(":scope > .sg");
    if (!b) {
      b = document.createElement("div"); b.className = "sg"; b.hidden = true;
      const after = top.querySelector(":scope > .lactbox");
      if (after) after.after(b); else top.append(b);
    }
    return b;
  }
  // Unread suggestions to a list (once asked), for Your bills' column; listen(f): f() whenever a count may have changed.
  const unread = (slug) => GOT.get(slug)?.unread || 0;
  const listen = (f) => HEARD.push(f);
  // A list's suggestions opened (from the column's "3 new suggestions"): its box, or null if it isn't drawn.
  function show(slug) {
    const [box, l] = BOX.get(slug) || [];
    if (!box?.isConnected) return null;
    OPEN.add(slug);
    drawInbox(box, l);
    return box;
  }
  const line = (slug) => { const n = unread(slug); return n ? `${n} new suggestion${n === 1 ? "" : "s"}` : ""; };
  return { drawLink, inbox, keyOf, boxIn, unread, listen, show, line };
})();
