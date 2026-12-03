// Mock 2 (2026-12-02, the owner's redesign): "What changed since it was introduced" in a New York bill's panel,
// behind ?diff=b. Leads with a plain list of what changed (original vs. current), then a switch between the changed
// passages marked (struck old, blue new) and clean (as they read now), then each amendment's own changes, folded.
// RECS: {"S2047": {all: diff, steps: [diff, ...]}} from tools/version_diff.py's record().
// Test hooks: ?mode=clean or ?mode=marked forces the switch; ?step=1 opens the first amendment's fold.
(function () {
  if (!/[?&]diff=b\b/.test(location.search)) return;
  const RECS = __RECS__;
  const css = `
  :root { --vd-add: #dcecfb; --vd-add-line: #3b82c4; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --vd-add: #1b3a57; --vd-add-line: #6aa9de; } }
  :root[data-theme="dark"] { --vd-add: #1b3a57; --vd-add-line: #6aa9de; }
  .vdiff { font-size: 15px; line-height: 1.5; }
  .vdiff .vd-list { margin: 2px 0 12px; padding: 0 0 0 18px; }
  .vdiff .vd-list li { margin: 3px 0; color: var(--ink); }
  .vdiff .vd-list li.vd-big { font-weight: 600; list-style: none; margin-left: -18px; }
  .vdiff .vd-bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 4px 0 6px; font-size: 13px; color: var(--ink-2); }
  .vdiff .vd-bar .seg { margin: 0; }
  .vdiff .vd-sec { margin: 12px 0 0; }
  .vdiff .vd-h { font-size: 13px; color: var(--ink-2); margin: 0 0 2px; }
  .vdiff .vd-h b { color: var(--ink); font-weight: 600; }
  .vdiff .vd-w { font-size: 13px; color: var(--ink-2); margin: 8px 0 2px; }
  .vdiff .vd-p { margin: 0; color: var(--ink-2); overflow-wrap: anywhere; }
  .vdiff ins { text-decoration: none; color: var(--ink); background: var(--vd-add); box-shadow: inset 0 -2px 0 var(--vd-add-line); padding: 0 1px; }
  .vdiff del { color: var(--ink-2); text-decoration: line-through; }
  .vdiff .vd-new { color: var(--ink); background: var(--vd-add); border-left: 3px solid var(--vd-add-line); padding: 4px 8px; margin: 2px 0; overflow-wrap: anywhere; }
  .vdiff .vd-gone { color: var(--ink-2); text-decoration: line-through; border-left: 3px solid var(--refer); padding: 4px 8px; margin: 2px 0; overflow-wrap: anywhere; }
  .vdiff .vd-goneclean { display: none; color: var(--ink-2); font-style: italic; margin: 2px 0; }
  .vdiff.vd-clean del, .vdiff.vd-clean .vd-gonesec { display: none; }
  .vdiff .vd-goneclean { margin-top: 12px; }
  .vdiff.vd-clean .vd-goneclean { display: block; }
  .vdiff.vd-clean ins { background: none; box-shadow: none; padding: 0; color: var(--ink); }
  .vdiff.vd-clean .vd-new { background: none; border-left-color: var(--rule); }
  .vdiff.vd-clean .vd-p { color: var(--ink); }
  .vdiff .vd-more { font-size: 14px; }
  .vdiff .vd-foot { font-size: 13px; color: var(--ink-2); margin-top: 12px; }
  .vdiff .vd-steps { margin-top: 14px; }
  .vdiff .vd-steps h5 { font-size: 13px; color: var(--ink-2); font-weight: 600; margin: 0 0 2px; }
  .vdiff details.vd-step { border-top: 1px solid var(--rule); padding: 6px 0; }
  .vdiff details.vd-step:last-child { border-bottom: 1px solid var(--rule); }
  .vdiff details.vd-step > summary { cursor: pointer; font-size: 14px; color: var(--ink); }
  .vdiff details.vd-step > summary b { font-weight: 600; }
  .vdiff details.vd-step .vd-list { margin-top: 6px; }
  `;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const E = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const [y, m, d] = iso.split("-").map(Number); return `${MON[m - 1]} ${d}, ${y}`; };
  const clip = (s, tag) => {
    const w = s.split(" ");
    if (w.length <= 70) return `<${tag}>${E(s)}</${tag}>`;
    return `<${tag}>${E(w.slice(0, 60).join(" "))}</${tag}><span class="vd-rest" hidden> <${tag}>${E(w.slice(60).join(" "))}</${tag}></span>`
      + ` <button type="button" class="linkbtn vd-more">Show more</button>`;
  };
  const list = (items, big) => `<ul class="vd-list">${big ? `<li class="vd-big">${E(big)}</li>` : ""}${items.map((s) => `<li>${E(s)}</li>`).join("")}</ul>`;
  // The changed passages; marked and clean are the same markup, told apart by .vd-clean on the box.
  function passages(d) {
    let h = "";
    const gone = d.x.filter((x) => x[0] === "r").map((x) => x[2]);
    for (const [kind, nw, old, head, parts, about] of d.x) {
      const lab = kind === "r" ? `Section ${old}, taken out` : `Section ${nw}${kind === "a" ? ", added" : ""}`;
      // (a section's opening words aren't a heading when the passage starts with them)
      const sub = about.startsWith("“") ? "" : ` · ${E(about)}`;
      if (kind === "r") {
        h += `<div class="vd-sec vd-gonesec"><p class="vd-h"><b>${lab}</b>${sub}</p><div class="vd-gone">${E(parts)}</div></div>`;
        if (old === gone[gone.length - 1]) {
          h += `<p class="vd-goneclean">${gone.length === 1 ? `Section ${old} of the original was` : `Sections ${gone.slice(0, -1).join(", ")} and ${old} of the original were`} taken out.</p>`;
        }
        continue;
      }
      h += `<div class="vd-sec"><p class="vd-h"><b>${lab}</b>${sub}</p>`;
      if (kind === "a") h += `<div class="vd-new">${clip(parts, "span")}</div>`;
      else {
        h += `<p class="vd-p">`;
        for (const p of parts) {
          if (Array.isArray(p)) {
            if (p[0]) h += ` <del>${E(p[0])}</del>`;
            if (p[1]) h += ` ${clip(p[1], "ins")}`;
            h += " ";
          } else if (p && p.w) h += `</p><p class="vd-w">In ${E(p.w)}</p><p class="vd-p">`;
          else h += E(p);
        }
        h += `</p>`;
      }
      h += `</div>`;
    }
    return h;
  }
  const bracketNote = (d) => /"[^"]*\[[a-z][^"]*"/i.test(JSON.stringify(d.x)) ? " Words in [brackets] are current law the bill would delete." : "";
  function fold(base, rec, many) {
    const a = rec.all, steps = rec.steps, cur = base + a.v;
    const big = a.big ? `${base}${a.big}` : (a.w ? cur : null);
    const name = (v) => `${base}${v}`;
    const forced = (location.search.match(/[?&]mode=(clean|marked)\b/) || [])[1];
    const clean = forced ? forced === "clean" : !!big;
    const n = steps.length;
    const hint = `${n === 1 ? `1 amendment, ${day(a.d)}` : `${n} amendments, the last ${day(a.d)}`}${big ? ` · Largely rewritten in ${big}` : ""}`;
    let h = `<div class="vdiff${clean ? " vd-clean" : ""}">`;
    h += list(a.s, big ? `Largely rewritten in ${big} (${day((steps.find((s) => name(s.v) === big) || a).d)}).` : "");
    h += `<div class="vd-bar"><span class="seg" role="group" aria-label="How to show the changes">`
      + `<button type="button" data-vdmode="marked" aria-pressed="${!clean}">Changes marked</button>`
      + `<button type="button" data-vdmode="clean" aria-pressed="${clean}">Clean</button></span>`
      + `<span>${clean ? "The changed passages as they read now." : "Struck: taken out. Blue: added."}</span></div>`;
    h += passages(a);
    h += `<p class="vd-foot">Compared with ${base} as introduced (${day(rec.first)}). Unchanged text is left out.${bracketNote(a)}`
      + ` <a href="https://www.nysenate.gov/legislation/bills/2025/${base}/amendment/${a.v}" target="_blank" rel="noopener">Full text of ${cur} ›</a></p>`;
    if (n > 1) {
      h += `<div class="vd-steps"><h5>Each amendment</h5>`;
      for (let i = n - 1; i >= 0; i--) {
        const s = steps[i];
        h += `<details class="vd-step"><summary><b>${name(s.v)}</b>, ${day(s.d)}: ${E(s.l)}</summary>`
          + list(s.s, s.w ? `Largely rewritten.` : "") + passages(s) + `</details>`;
      }
      h += `</div>`;
    }
    h += `</div>`;
    return `<details class="pfold vdfold"><summary><span class="pfn">What changed since it was introduced</span><span class="pfh"> · ${E(hint)}</span></summary><div class="pfb">${h}</div></details>`;
  }
  function add(el) {
    if (el.querySelector(".vdfold")) return;
    let nums;
    try { nums = BILLS[+el.dataset.idx].nums.map((x) => String(x).replace(/[A-Z]$/, "")); } catch (e) { return; }
    const base = nums.find((x) => RECS[x]);
    if (!base || !RECS[base].all) return;
    const hist = [...el.querySelectorAll("details.pfold > summary .pfn")].find((s) => s.textContent === "History");
    if (!hist) return;
    hist.closest("details.pfold").insertAdjacentHTML("afterend", fold(base, RECS[base], nums.length > 1));
    const f = el.querySelector(".vdfold");
    if (/[?&]open=1\b/.test(location.search)) f.open = true;
    if (/[?&]step=1\b/.test(location.search)) { const s = f.querySelector(".vd-step"); if (s) s.open = true; }
  }
  document.addEventListener("click", (e) => {
    const more = e.target.closest(".vdiff .vd-more");
    if (more) { more.previousElementSibling.hidden = false; more.remove(); return; }
    const b = e.target.closest("[data-vdmode]");
    if (!b) return;
    const box = b.closest(".vdiff"), clean = b.dataset.vdmode === "clean";
    box.classList.toggle("vd-clean", clean);
    box.querySelectorAll("[data-vdmode]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    b.closest(".vd-bar").lastElementChild.textContent = clean ? "The changed passages as they read now." : "Struck: taken out. Blue: added.";
  });
  new MutationObserver(() => document.querySelectorAll("details.bill[data-idx]").forEach((el) => { if (el.querySelector(".detail details.pfold")) add(el); }))
    .observe(document.documentElement, { childList: true, subtree: true });
})();
