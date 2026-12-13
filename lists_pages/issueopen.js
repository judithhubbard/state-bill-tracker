// The issue pages' bills open in place (2026-12-04, the owner: as on Your bills and shared lists), put inside each issue
// page by issues_site.py after embed.js's Opener. A row's number is a button (issues_site.py's num_button(); the whole row
// is its target): a bill from a session on this site opens the state's own bill panel below the row, drawn by the state's
// page in a frame (Opener: one frame per session page at #embed=<session>, loaded when one of its rows is first pointed
// at or opened, then moved under whichever of its bills is open); a bill from the older records (data-x: the light
// history, 2015-2022, with no page here) opens a short panel from the row itself, with the legislature's link. The
// panel beside the map lists the same bills: clicking one there scrolls to its row and opens it.
// (A state's name, from its heading in the list: Opener's frames and links name it. common.js's on the lists pages.)
const stName = (st) => (document.getElementById(st)?.firstChild?.textContent || st.toUpperCase()).trim();
(() => {
  const known = new Set();
  // (A row's bill number, without the state's name the views put before it: issueviews.js's copy().)
  const numText = (btn) => [...btn.childNodes].filter((n) => !n.classList?.contains("rst")).map((n) => n.textContent).join("").trim();
  // (The row's id in the list; a view's copy has its own, "s~...", "l~...", for its box.)
  const baseId = (id) => id.replace(/^[a-z]+~/, "");
  // The row's box (an <li class="emb"> after it, made the first time) and what Opener needs to open it.
  function prep(btn) {
    const li = btn.closest("li"), id = btn.dataset.open;
    if (!document.getElementById(`emb-${id}`)) {
      const box = document.createElement("li");
      box.className = "emb"; box.id = `emb-${id}`; box.hidden = true;
      li.after(box);
    }
    if (li.dataset.x || known.has(id)) return li;
    known.add(id);
    const st = li.dataset.st, [session, num] = li.dataset.k.split("|");
    const href = new URL(btn.dataset.h, location.href), page = href.pathname;
    // (mine: the card as Your bills shows it, with the visitor's side, their lists and their log: 2026-12-04, the owner.)
    // (issue: a long "What it does" in parts puts the part on this issue first, where the row knows it: data-at, "offset|words".)
    const fol = document.getElementById("ifollow"), at = li.dataset.at;
    const issue = at && fol ? { id: fol.dataset.issue, name: fol.dataset.name, at } : null;
    Opener.row(id, { st, session, page, full: num, href: href.pathname + href.hash, name: `${stName(st)} ${numText(btn)}`, mine: true, issue });
    return li;
  }
  // A bill from the older records (2026-12-04, the owner: it opens here too, never straight to the legislature's site):
  // a short panel from its light record (build_data.py's light_facts(), in this issue's light.json, read once): what it
  // does, its sponsor and party, its first committees, its steps with their days and its chapter, then the legislature's
  // page. Its title, status and the line that matched are already in the row above.
  // (A big issue's facts are one file per state, light/<st>.json: issues_site.py's write_light(), #idata's data-light.)
  const FACTS = {};
  const split = document.getElementById("idata")?.dataset.light === "split";
  // (A state's own page is a folder down: #idata's data-base, "../".)
  const base = document.getElementById("idata")?.dataset.base || "";
  const facts = (st) => (FACTS[split ? st : ""] ||= fetch(base + (split ? `light/${st}.json` : "light.json")).then((r) => (r.ok ? r.json() : {})).catch(() => ({})));
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (d) => (d && /^\d{4}-\d\d-\d\d/.test(d) ? `${MON[+d.slice(5, 7) - 1]} ${+d.slice(8, 10)}, ${d.slice(0, 4)}` : "");
  // (Where the lower house is the Assembly.)
  const ASSEMBLY = new Set(["ca", "ny", "nv", "wi", "nj"]);
  const PARTY = { D: "Democrat", R: "Republican", B: "both parties" };
  function litePanel(btn, li, x) {
    const st = li.dataset.st, lower = ASSEMBLY.has(st) ? "Assembly" : "House";
    const h = btn.dataset.h, p = li.dataset.p, out = [];
    if (x.w) out.push(`<p class="lw">${esc(x.w)}${x.w.length >= 600 ? "…" : ""}</p>`);
    // (The official title, when the row leads with what the bill would do instead: issues_site.py's data-title.)
    if (li.dataset.title) out.push(`<p class="lnote">Official title: ${esc(li.dataset.title)}</p>`);
    const facts = [];
    if (x.s) {
      const more = (x.p > 1 ? x.p - 1 : 0) + (x.co || 0);
      facts.push(["Sponsor", `${esc(x.s)}${PARTY[p] && p !== "B" ? ` (${PARTY[p]})` : ""}${more ? `, with ${more} other${more === 1 ? "" : "s"}${p === "B" ? " from both parties" : ""}` : ""}`]);
    }
    if (x.c?.length) facts.push([`Committee${x.c.length > 1 ? "s" : ""}`, x.c.map(([hs, n]) => `${esc(n)}${hs === "H" || hs === "A" ? ` (${lower})` : hs === "S" ? " (Senate)" : ""}`).join("; ")]);
    const [intro, passS, passA, deliv, signed, vetoed] = x.d || [];
    // (The law's day is "Became law": the older records don't say whether the governor signed it, and in some states many
    // laws aren't signed: Oklahoma's and Texas's without the signature, Kentucky's over a veto.)
    const steps = [[intro, "Introduced"], [passS, "Passed the Senate"], [passA, `Passed the ${lower}`], [deliv, "Sent to the governor"],
      [signed, "Became law"], [vetoed, "Vetoed"]].filter(([d]) => d).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
    if (steps.length) facts.push(["Steps", steps.map(([d, w]) => `${w} ${day(d)}`).join(" · ")]);
    if (x.ch) facts.push(["Law", `Chapter ${esc(x.ch)}`]);
    if (facts.length) out.push(`<dl>${facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>`);
    out.push(`<p class="lnote">From the older records (2015–2022), which keep a bill's summary, sponsor and days, not its votes or text.`
      + (h ? ` <a href="${esc(h)}" target="_blank" rel="noopener">The bill on the legislature's site ↗</a>` : "") + "</p>");
    return `<div class="lite">${out.join("")}</div>`;
  }
  async function lite(btn, li) {
    const box = document.getElementById(`emb-${btn.dataset.open}`), open = btn.getAttribute("aria-expanded") !== "true";
    box.hidden = !open;
    btn.setAttribute("aria-expanded", String(open));
    if (!open || box.firstChild) return;
    countUse("issue/older bill opened");
    box.innerHTML = `<p class="eload">Loading…</p>`;
    box.innerHTML = litePanel(btn, li, (await facts(li.dataset.st))[baseId(btn.dataset.open)] || {});
  }
  function toggle(btn) {
    const li = prep(btn);
    if (li.dataset.x) return lite(btn, li);
    if (btn.getAttribute("aria-expanded") === "true") Opener.close(btn.dataset.open);
    else { Opener.open(btn.dataset.open); countUse("issue/bill opened"); }
  }
  document.addEventListener("click", (e) => {
    const btn = e.target.closest("ul.bills button.rowbtn");
    if (btn) { toggle(btn); return; }
    // (The panel beside the map: a bill there opens in the list.)
    const go = e.target.closest("#pstate a[data-go]");
    if (!go) return;
    e.preventDefault();
    const b = document.querySelector(`ul.bills button.rowbtn[data-open="${CSS.escape(go.dataset.go)}"]`);
    if (!b) return;
    if (b.getAttribute("aria-expanded") !== "true") toggle(b);
    b.closest("li").scrollIntoView({ behavior: "smooth", block: "start" });
    b.focus({ preventScroll: true });
  });
  // Pointing at a row (or reaching it with the keyboard) starts its state's page loading, and the bill's details.
  const warm = (e) => {
    const btn = e.target.closest?.("ul.bills li:not([data-x]) > button.rowbtn") || e.target.closest?.("ul.bills li:not([data-x])")?.querySelector(":scope > button.rowbtn");
    if (btn) { prep(btn); Opener.warm(btn.dataset.open); }
  };
  for (const ev of ["pointerover", "focusin", "touchstart"]) document.addEventListener(ev, warm, { passive: true });
})();
