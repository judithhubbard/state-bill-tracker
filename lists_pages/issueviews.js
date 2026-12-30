// The issue pages' three views and their bar (2026-12-04, the owner's structure), put inside each issue page by
// issues_site.py after issueopen.js. The bar (issue_bar()) stays in view as the page scrolls: This session | Laws
// passed | All years, then the choices every view follows (the outcome, the state, the sponsors' party; the year only in
// All years) and the issue's topics as buttons with counts. The page's own script, apply(), filters the All years list,
// the map and the table, and calls IV.draw(), which draws the other two views from the same list's rows:
// - This session: the bills of each state's current session (and next session's prefiled ones), data-g (issues_site.py's
//   now_group()): Passed a committee, In committee, Became law this session (the owner's names, 2026-12-04); the visitor's state first, then the furthest
//   along, then the latest action. A group shows its first few; "Show all" lists the rest by state.
// - Laws passed: every law on the issue, by state, the states with the newest law first, each state's laws newest first.
// Congress is in the same lists, by its name. The visitor's state is the one chosen here ("Show my state first"), else
// the one they last used on the site (abt:laststate); "No state" turns it off (abt:issuefirst = "-").
// Without scripts the bar stays hidden and All years (the map, the table and every bill by state) shows.
const IV = (() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const bar = $("#ibar"), data = $("#idata");
  if (!bar || !data) return null;
  const ALLPAGE = data.dataset.year === "all";
  // A state's own page, /issues/<id>/<st>/ (2026-12-13): its rows don't name the state, and nothing goes "by state".
  const ONE = $("#ifollow")?.dataset.st || "";
  const FEW = 5;
  // (Every state on the site, DC and Congress, for the "your state first" choice; #idata's data-names.)
  let ALLN = {};
  try { ALLN = JSON.parse(data.dataset.names || "{}"); } catch (e) {}
  const NAMES = { ...ALLN, ...Object.fromEntries($$("section.st h3[id]").map((h) => [h.id, h.firstChild.textContent.trim()])) };
  const name = (st) => NAMES[st] || st.toUpperCase();
  const store = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; };
  // The visitor's state: chosen here, else the last one used on the site; "-" for none.
  function mine() {
    const c = store("abt:issuefirst");
    if (c === "-") return "";
    const st = c || store("abt:laststate") || "";
    return NAMES[st] ? st : "";
  }
  const rows = () => $$("#v-all section.st li[data-stage]");
  // The bar's choices, as apply() reads them (TOPIC is the page's).
  function passes(li, topic = TOPIC, anyState = false) {
    const o = $("#outcome").value, q = anyState ? "" : $("#stsel").value, pv = $("#party").value, s = +li.dataset.stage;
    // (data-out: not in the year All years shows, issueyear.js; set only in All years.)
    return !li.dataset.out && textOk(li) && (!topic || li.dataset.f.split(" ").includes(topic.slice(2))) && (!o || (o === "law" && s === 5) || (o === "moving" && s >= 1 && s <= 4))
      && (!q || li.dataset.st === q) && (!pv || li.dataset.p === pv);
  }
  let VIEW = "";
  function view() {
    const h = location.hash.slice(1);
    if (!ALLPAGE) return "all";
    // (#all-2025: All years showing one year, lists_pages/issueyear.js; #all-2025-ca, at California's bills.)
    return h === "laws" ? h : /^all(-\d{4}(-[a-z]{2,3})?)?$/.test(h) ? "all" : "session";
  }
  // A row for a view: the list's own row, copied, its ids its own (prefix "s~", "l~"), the state named before its number.
  function copy(li, pre, label) {
    const c = li.cloneNode(true);
    c.classList.remove("hidden");
    const b = c.querySelector("button.rowbtn");
    if (b) {
      b.dataset.open = `${pre}~${b.dataset.open}`;
      b.setAttribute("aria-controls", `emb-${b.dataset.open}`);
      b.setAttribute("aria-expanded", "false");
      if (label) b.insertAdjacentHTML("afterbegin", `<span class="rst${li.dataset.st === "us" ? " us" : ""}">${esc(name(li.dataset.st))}</span>`);
      // (The number's link laid over it keeps the state's name's place too, unseen; and the button's spoken name says
      // the state: issues_site.py's num_button().)
      const nl = c.querySelector(":scope > .numl");
      if (label && nl) { nl.insertAdjacentHTML("afterbegin", `<span class="rst" aria-hidden="true">${esc(name(li.dataset.st))}</span>`); if (b.hasAttribute("aria-label")) b.setAttribute("aria-label", `${name(li.dataset.st)} ${b.getAttribute("aria-label")}`); }
    }
    return c;
  }
  const date = (li) => li.dataset.d || "";
  function list(lis, pre, label) {
    const ul = document.createElement("ul");
    ul.className = "bills";
    for (const li of lis) ul.append(copy(li, pre, label && !ONE));
    return ul;
  }
  function byState(lis, pre, me) {
    const by = new Map();
    for (const li of lis) { if (!by.has(li.dataset.st)) by.set(li.dataset.st, []); by.get(li.dataset.st).push(li); }
    const order = [...by.keys()].sort((a, b) => (b === me) - (a === me) || name(a).localeCompare(name(b)));
    const box = document.createElement("div");
    for (const st of order) {
      box.insertAdjacentHTML("beforeend", `<h3 class="vst">${esc(name(st))} <small>${by.get(st).length}</small></h3>`);
      box.append(list(by.get(st), pre, false));
    }
    return box;
  }
  const OPENED = new Set();
  function session(box, lis, me) {
    const order = (a, b) => (b.dataset.st === me) - (a.dataset.st === me) || +b.dataset.stage - +a.dataset.stage || date(b).localeCompare(date(a));
    const groups = [["d", ONE === "us" ? "On the President\u2019s desk" : "On the governor\u2019s desk", ""], ["m", "Passed a committee", "Out of a committee and still alive"],
                    ["w", "In committee", ""], ["p", "Prefiled for next session", ""], ["l", "Became law this session", ""], ["v", "Sent to the voters", "Constitutional amendments and other measures that passed the legislature and go to a statewide vote."], ["t", "Vetoed", ""]];
    const n = lis.length;
    // (Its groups in a column beside the bills, each with its count and a link to it, as on Your bills; narrower than
    // 1000px, "Jump to a group" above them. 2026-12-15, the owner: the laws were four groups down, after 192 bills in
    // committee, with no sign of them.)
    box.innerHTML = "";
    const main = document.createElement("div");
    main.className = "vmain";
    main.append(firstLine(me, lis.some((li) => li.dataset.st === me)));
    if (!n) { main.insertAdjacentHTML("beforeend", `<p class="vnone">No bills ${filtered() ? "match these choices" : "on this issue"} this session.</p>`); box.append(main); return; }
    if (!lis.some((li) => !"xovt".includes(li.dataset.g))) main.insertAdjacentHTML("beforeend", `<p class="vnone">None of this session's bills on this issue is still moving.</p>`);
    for (const [g, head, note] of groups) {
      const these = lis.filter((li) => li.dataset.g === g).sort(order);
      if (!these.length) continue;
      const sec = document.createElement("section");
      sec.className = "vgrp";
      sec.id = `vg-${g}`;
      sec.innerHTML = `<h2>${head} <small>${these.length}</small></h2>`;
      const all = OPENED.has(g) || these.length <= FEW + 1, one = ONE || new Set(these.map((li) => li.dataset.st)).size === 1;
      sec.append(all && these.length > FEW + 1 && !one ? byState(these, `s${g}`, me) : list(all ? these : these.slice(0, FEW), `s${g}`, true));
      if (!all) sec.insertAdjacentHTML("beforeend", `<button type="button" class="vmore" data-g="${g}">Show all ${these.length}${one ? "" : ", by state"}</button>`);
      main.append(sec);
    }
    const out = lis.filter((li) => li.dataset.g === "x").sort((a, b) => date(b).localeCompare(date(a)));
    if (out.length) {
      const d = document.createElement("details");
      d.className = "vgrp vout";
      d.id = "vg-x";
      d.open = OPENED.has("x");
      d.innerHTML = `<summary><h2>Won\u2019t pass this session <small>${out.length}</small></h2></summary><p class="vnote">Floor votes are over, or the bill died, was voted down or was withdrawn.</p>`;
      d.append(out.length > FEW + 1 && !ONE ? byState(out, "sx", me) : list(out, "sx", true));
      d.addEventListener("toggle", () => { if (d.open) OPENED.add("x"); else OPENED.delete("x"); });
      main.append(d);
    }
    sideNav(box, main);
  }

  // The column and the phone's menu, from the groups drawn in main (two or more).
  function sideNav(box, main, label = "This session") {
    const secs = $$(":scope > .vgrp", main).map((s) => [s.id, s.querySelector("h2").firstChild.textContent.trim().replace(/ (?:this session|for next session)$/, ""), s.querySelector("h2 small")?.textContent || ""]);
    if (secs.length < 2) { box.append(main); return; }
    const lay = document.createElement("div");
    lay.className = "vlay";
    lay.innerHTML = `<nav class="vcol" aria-label="${esc(label)}"><p class="yl-sh">${esc(label)}</p><div class="yl-secl">${secs.map(([id, t, c]) => `<button type="button" class="yl-sec" data-jump="${id}"><span class="yl-st">${esc(t)}</span><span class="yl-sn">${esc(c)}</span></button>`).join("")}</div></nav>`;
    const sel = document.createElement("select");
    sel.className = "secsel vjump";
    const to = label === "Years" ? "Jump to a year" : "Jump to a group";
    sel.setAttribute("aria-label", to);
    sel.innerHTML = `<option value="">${to}\u2026</option>${secs.map(([id, t, c]) => `<option value="${id}">${esc(t)} (${esc(c)})</option>`).join("")}`;
    main.prepend(sel);
    lay.append(main);
    box.append(lay);
    spy();
  }
  // Goes to a group (opening "Didn't pass"), its heading just under the bar.
  function jump(id) {
    const g = document.getElementById(id);
    if (!g) return;
    if (g.tagName === "DETAILS") { g.open = true; OPENED.add("x"); }
    scrollTo({ top: g.getBoundingClientRect().top + scrollY - bar.offsetHeight - 8 });
    countOnce("issue/jumped to a group");
    spy();
  }
  // The group in view, marked in the column; the column just under the bar.
  function spy() {
    const col = $(".iview:not([hidden]) .vcol");
    if (!col) return;
    col.style.top = `${bar.offsetHeight + 12}px`;
    let at = "";
    for (const s of $$(".iview:not([hidden]) .vgrp")) if (s.getBoundingClientRect().top <= bar.offsetHeight + 40) at = s.id;
    for (const b of $$(".yl-sec", col)) { const on = b.dataset.jump === at; b.classList.toggle("on", on); if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); }
  }
  // A state's own page, All years and Laws passed (2026-12-30, the owner: All years lost This session's column and summary,
  // and the page reflowed): the bills by year, newest first (a law by the year it became law, a bill by the year it was
  // introduced), each year a group in the column, as This session's groups are.
  function byYears(box, lis, pre, what, yearOf) {
    box.innerHTML = "";
    const main = document.createElement("div");
    main.className = "vmain";
    if (!lis.length) { main.innerHTML = `<p class="vnone">No ${what} ${filtered() ? "match these choices" : "on this issue yet"}.</p>`; box.append(main); return; }
    const by = new Map();
    for (const li of lis) { const y = yearOf(li) || "?"; if (!by.has(y)) by.set(y, []); by.get(y).push(li); }
    const rank = (li) => (li.dataset.stage === "5" ? 9 : +li.dataset.stage);
    for (const y of [...by.keys()].sort((a, b) => b.localeCompare(a))) {
      const these = by.get(y).sort((a, b) => rank(b) - rank(a) || date(b).localeCompare(date(a)));
      const sec = document.createElement("section");
      sec.className = "vgrp";
      sec.id = `vy-${pre}-${y}`;
      sec.innerHTML = `<h2>${esc(y)} <small>${these.length}</small></h2>`;
      sec.append(list(these, `${pre}${y}`, false));
      main.append(sec);
    }
    sideNav(box, main, "Years");
  }
  function laws(box, lis, me) {
    box.innerHTML = "";
    const by = new Map();
    for (const li of lis) { if (!by.has(li.dataset.st)) by.set(li.dataset.st, []); by.get(li.dataset.st).push(li); }
    for (const v of by.values()) v.sort((a, b) => date(b).localeCompare(date(a)));
    const order = [...by.keys()].sort((a, b) => (b === me) - (a === me) || date(by.get(b)[0]).localeCompare(date(by.get(a)[0])));
    box.append(firstLine(me, by.has(me)));
    if (!order.length) { box.insertAdjacentHTML("beforeend", `<p class="vnone">No laws ${filtered() ? "match these choices" : "on this issue yet"}.</p>`); return; }
    for (const st of order) {
      if (!ONE) box.insertAdjacentHTML("beforeend", `<h3 class="vst">${esc(name(st))} <small>${by.get(st).length}</small></h3>`);
      box.append(list(by.get(st), "l", false));
    }
  }
  const filtered = () => !!(TOPIC || $("#iq")?.value.trim() || $("#outcome").value || $("#stsel").value || $("#party").value);
  // "Showing Oregon first · change", or, with no state known, a quiet offer to choose one.
  function firstLine(me, has) {
    const p = document.createElement("p");
    // (Nothing to put first on a state's own page, /issues/<id>/<st>/: #ifollow's data-st.)
    if ($("#stsel").value || $("#ifollow")?.dataset.st) return p;
    p.className = "vfirst";
    const opts = Object.keys(NAMES).sort((a, b) => name(a).localeCompare(name(b)))
      .map((s) => `<option value="${s}"${s === me ? " selected" : ""}>${esc(name(s))}</option>`).join("");
    p.innerHTML = (me ? `${has ? `Showing ${esc(name(me))} first` : `Nothing from ${esc(name(me))} here`} · ` : "")
      + `<label><span class="vlink">${me ? "change" : "Show my state first"}</span><select class="vpick" aria-label="Your state, shown first"><option value="-">No state</option>${opts}</select></label>`;
    if (!me) p.querySelector(".vpick").value = "";
    return p;
  }
  function chips() {
    const box = $("#chips");
    if (!box) return;
    // ("Court rulings" only on an issue with a law in court: issues_site.py's bill_items().)
    const court = $('button[data-t="f:court"]', box);
    if (court && !rows().some((li) => li.dataset.f.split(" ").includes("court"))) court.remove();
    const base = VIEW === "session" ? rows().filter((li) => li.dataset.g) : VIEW === "laws" ? rows().filter((li) => li.dataset.stage === "5") : rows();
    for (const b of $$("button", box)) {
      const k = base.filter((li) => passes(li, b.dataset.t)).length;
      b.querySelector("small").textContent = k.toLocaleString();
      b.setAttribute("aria-pressed", String(b.dataset.t === TOPIC));
      b.classList.toggle("z", !k && b.dataset.t !== TOPIC);
    }
  }
  // The counts sentence under the description says what the view shows (2026-12-04, the owner); in All years the panel
  // beside the map says it, so the description stands alone (the page's own sentence, "Since 2015, 15 states considered
  // 193 bills ...", is still in the page without scripts and in the link previews' description).
  const facts = $(".lede .facts"), FACTS = facts?.textContent || "";
  const pl = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;
  function where(lis) {
    const sts = new Set(lis.map((li) => li.dataset.st)), n = [...sts].filter((s) => s !== "us").length;
    if (ONE) return ONE === "us" ? "in Congress" : `in ${name(ONE)}`;
    if (sts.size === 1) return [...sts][0] === "us" ? "in Congress" : `in ${name([...sts][0])}`;
    return `in ${pl(n, "state")}${sts.has("us") ? " and Congress" : ""}`;
  }
  // This session's bills by outcome as one bar (the owner's "Counts 1", 2026-12-04), its parts and key links to the groups.
  const SUMK = [["l", "became law"], ["d", "on the governor\u2019s desk"], ["m", "passed a committee"], ["w", "in committee"], ["p", "prefiled"], ["v", "sent to the voters"], ["t", "vetoed"], ["x", "won\u2019t pass this session"]];
  // "Current sessions", an explained word naming the years each place's session covers: "California and Washington
  // 2025–26, Tennessee 2026, Congress 2025–26" (#idata's data-spans; 2026-12-04, the owner).
  let SPANS = {};
  try { SPANS = JSON.parse(data.dataset.spans || "{}"); } catch (e) {}
  function spansTerm(lis) {
    const by = new Map();
    for (const st of new Set(lis.map((li) => li.dataset.st))) {
      const sp = SPANS[st] || "";
      if (!by.has(sp)) by.set(sp, []);
      by.get(sp).push(st);
    }
    const and = (xs) => (xs.length > 1 ? `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}` : xs[0]);
    const tip = [...by.entries()].sort((a, b) => b[1].length - a[1].length)
      .map(([sp, sts]) => `${and(sts.sort((a, b) => (a === "us") - (b === "us") || name(a).localeCompare(name(b))).map(name))} ${sp}`.trim()).join(", ") + ".";
    // (A state's own page: one place, one session.)
    return `<span class="iterm" tabindex="0" aria-description="${esc(tip)}">${ONE ? "Current session" : "Current sessions"}<span class="itip-t" aria-hidden="true">${esc(tip)}</span></span>`;
  }
  function summary(lis, k) {
    let box = $("#isum");
    if (!box) { box = document.createElement("div"); box.id = "isum"; box.className = "isum"; $(".lede").after(box); }
    box.hidden = VIEW !== "session" || !lis.length;
    if (box.hidden) return;
    // (Bills whose words became law inside another bill are with the laws, "Passed as part of ...": counted in the key.)
    const inside = lis.filter((li) => li.dataset.g === "l" && li.dataset.stage !== "5").length;
    box.innerHTML = `<p class="sh">${spansTerm(lis)}: <b>${pl(lis.length, "bill")}</b> ${where(lis)}</p>`
      + `<div class="sbar" role="img" aria-label="${SUMK.map(([g, w]) => `${k(g)} ${w}`).join(", ")}">${SUMK.filter(([g]) => k(g)).map(([g, w]) => `<span data-g="${g}" class="k-${g}" style="flex-grow:${k(g)}" title="${k(g).toLocaleString()} ${w}"></span>`).join("")}</div>`
      + `<p class="skey">${SUMK.filter(([g]) => k(g)).map(([g, w]) => `<a href="#" data-g="${g}"><i class="k-${g}"></i><b>${k(g).toLocaleString()}</b> ${w}${g === "l" && inside ? ` <span class="inl">(${inside} inside another bill)</span>` : ""}</a>`).join("")}</p>`;
  }
  // All years on a state's page: how its bills ended, as one bar ("Since 2015: 26 bills in Virginia"), like This session's.
  const SUMA = [["l", "became law"], ["v", "sent to the voters"], ["m", "still moving"], ["t", "vetoed"], ["x", "didn\u2019t become law"]];
  function summaryAll(lis) {
    let box = $("#isum");
    if (!box) { box = document.createElement("div"); box.id = "isum"; box.className = "isum"; $(".lede").after(box); }
    box.hidden = !lis.length;
    if (box.hidden) return;
    const g = (li) => (li.dataset.stage === "5" ? "l" : li.dataset.stage === "6" ? "t" : li.dataset.g === "v" ? "v" : li.dataset.g && "dmwp".includes(li.dataset.g) ? "m" : "x");
    const k = (c) => lis.filter((li) => g(li) === c).length;
    const yr = typeof YSEL !== "undefined" && YSEL !== "all" ? `In ${YSEL}` : `Since ${$("#yearSel option[value]:last-child")?.textContent || "2015"}`;
    box.innerHTML = `<p class="sh">${esc(yr)}: <b>${pl(lis.length, "bill")}</b> ${where(lis)}</p>`
      + `<div class="sbar" role="img" aria-label="${SUMA.map(([c, w]) => `${k(c)} ${w}`).join(", ")}">${SUMA.filter(([c]) => k(c)).map(([c, w]) => `<span class="k-${c}" style="flex-grow:${k(c)};cursor:default" title="${k(c).toLocaleString()} ${w}"></span>`).join("")}</div>`
      + `<p class="skey">${SUMA.filter(([c]) => k(c)).map(([c, w]) => `<span><i class="k-${c}"></i><b>${k(c).toLocaleString()}</b> ${w}</span>`).join("")}</p>`;
  }
  function sentence(me) {
    if (!facts) return;
    if (VIEW !== "session" && !(VIEW === "all" && ONE) && $("#isum")) $("#isum").hidden = true;
    if (VIEW === "session") {
      const lis = rows().filter((li) => li.dataset.g && passes(li)), k = (g) => lis.filter((li) => li.dataset.g === g).length;
      const one = $("#stsel").value;
      summary(lis, k);
      // (With bills, the summary box above says what they are; this line only says when there are none. Its sentence for
      // bills, "This session: 12 passed a committee, 40 in committee, ...", could no longer show: removed 2026-12-06.)
      facts.textContent = lis.length ? "" : one ? `This session: no bills from ${name(one)}${filtered() && (TOPIC || $("#outcome").value || $("#party").value) ? " that match" : ""}.` : `This session: no bills${filtered() ? " that match" : " on this issue"} yet.`;
    } else if (VIEW === "laws") {
      const lis = rows().filter((li) => li.dataset.stage === "5" && passes(li));
      facts.textContent = lis.length ? `Since ${$("#yearSel option[value]:last-child")?.textContent || "2015"}, ${pl(lis.length, "law")} ${where(lis)}, newest first.` : "No laws yet.";
    } else {
      facts.textContent = "";  // (All years: the panel beside the map says it; the page's own sentence stays for link previews.)
      if (ONE) summaryAll(rows().filter((li) => passes(li)));  // (a state's page has no map: the bar says it)
    }
  }
  // All years with one state chosen: that state's bills by the year each was introduced, beside the map (instead of the
  // country's counts), laws in green (2026-12-04, the owner).
  function oneState() {
    const st = $("#stsel").value, panel = $("#panel");
    let box = $("#vone");
    if (!box && panel) { box = document.createElement("div"); box.id = "vone"; box.className = "panel vone"; panel.after(box); }
    if (!box) return;
    box.hidden = !st;
    if (panel) panel.hidden = !!st;
    if (!st) return;
    const lis = rows().filter((li) => passes(li)), by = {};
    for (const li of lis) {
      const y = li.dataset.y || (li.dataset.d || "").slice(0, 4);
      if (!y) continue;
      by[y] ||= [0, 0];
      by[y][0]++;
      if (li.dataset.stage === "5") by[y][1]++;
    }
    const years = Object.keys(by).sort(), max = Math.max(1, ...Object.values(by).map((x) => x[0]));
    box.innerHTML = `<h3>${esc(name(st))}</h3><p>${pl(lis.length, "bill")} on this issue, ${lis.filter((li) => li.dataset.stage === "5").length} became law. <button type="button" class="linkish vall">Every state</button></p>`
      + (years.length ? `<div class="yb">${years.map((y) => `<div class="ybr"><span class="ybl">${y}</span><span class="ybt"><i style="width:${(100 * (by[y][0] - by[y][1])) / max}%"></i><i class="l" style="width:${(100 * by[y][1]) / max}%"></i></span><span class="ybn">${by[y][0]}${by[y][1] ? ` · ${by[y][1]} law${by[y][1] === 1 ? "" : "s"}` : ""}</span></div>`).join("")}</div>` : "");
  }
  function draw() {
    VIEW = view();
    for (const a of $$(".ivw a")) {
      const on = (a.dataset.v || "session") === VIEW && (a.dataset.v || ALLPAGE);
      if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    }
    $("#v-session").hidden = VIEW !== "session";
    $("#v-laws").hidden = VIEW !== "laws";
    // (A state's page: All years drawn by year in its own box, the page's list kept as the rows' source, hidden.)
    let yv = $("#v-years");
    if (ONE && !yv) { yv = document.createElement("div"); yv.id = "v-years"; yv.className = "iview"; $("#v-all").before(yv); }
    $("#v-all").hidden = VIEW !== "all" || !!ONE;
    if (yv) yv.hidden = VIEW !== "all";
    $(".yrw").hidden = VIEW !== "all";
    const me = mine();
    if (VIEW === "session") session($("#v-session"), rows().filter((li) => li.dataset.g && passes(li)), me);
    if (VIEW === "laws") {
      const ls = rows().filter((li) => li.dataset.stage === "5" && passes(li));
      if (ONE) byYears($("#v-laws"), ls, "l", "laws", (li) => (li.dataset.d || "").slice(0, 4)); else laws($("#v-laws"), ls, me);
    }
    if (VIEW === "all" && ONE) byYears(yv, rows().filter((li) => passes(li)), "a", "bills", (li) => li.dataset.y || (li.dataset.d || "").slice(0, 4));
    else if (VIEW === "all") oneState();
    else { const pn = $("#panel"), vo = $("#vone"); if (pn) pn.hidden = true; if (vo) vo.hidden = true; }
    chips();
    sentence(me);
    recolor();
    heading();
  }
  // The map at the top right in every view (2026-12-04, the owner): shaded by the view's own count, its choices applied
  // but the state's (the chosen state is outlined): This session's bills, Laws passed's laws; All years keeps apply()'s
  // (the page's year). A click sets the State choice (the page's own script).
  function recolor() {
    if (VIEW === "all") return;
    const q = $("#stsel").value, by = {};
    for (const li of rows()) {
      if (VIEW === "session" ? !li.dataset.g : li.dataset.stage !== "5") continue;
      if (!passes(li, TOPIC, true)) continue;
      const x = (by[li.dataset.st] ||= [0, 0, 0]), s = +li.dataset.stage;
      x[0]++;
      if (s === 5) x[1]++;
      else if (s >= 1 && s <= 6) x[2]++;
    }
    // (Shaded by how far the bills got, a law outlining the tile, as the page's own map: issues_site.py's reach_class().)
    for (const a of $$(".tiles a[data-st]")) {
      const [n, l, f] = by[a.dataset.st] || [0, 0, 0];
      a.className = (a.dataset.st === "us" ? "fed " : "") + (l ? "h2 lawo" : f ? "h2" : n ? "h1" : "h0") + (a.dataset.st === "dc" ? " cdot" : "")
        + (a.dataset.st === q ? " on" : "");
      for (const old of a.querySelectorAll(".lawn, .pbar")) old.remove();
      const w = VIEW === "laws" ? pl(n, "law") : `${pl(n, "bill")}${f ? `, ${f} passed a committee` : ""}${l ? `, ${l} became law` : ""}`;
      a.title = `${a.dataset.name}: ${w}`;
      a.setAttribute("aria-label", `${a.dataset.st.toUpperCase()}, ${a.dataset.name}: ${w}`);
    }
  }
  // With one state chosen, the page's heading and title name it ("Earthquakes · California"), with a way back.
  const H1 = $("h1"), H1T = H1?.textContent || "", TITLE = document.title;
  function heading() {
    const q = $("#stsel").value;
    if (!H1) return;
    H1.innerHTML = q ? `${esc(H1T)} <span class="h1st">· ${esc(name(q))}</span><button type="button" class="h1x">All states</button>` : esc(H1T);
    document.title = q ? `${H1T} · ${name(q)} · State Bill Tracker` : typeof IY !== "undefined" && IY ? IY.title() : TITLE;
    fitAll();
  }
  bar.hidden = false;
  addEventListener("hashchange", () => { draw(); countOnce(`issue/view/${VIEW}`); });
  $("#chips")?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-t]");
    if (!b) return;
    TOPIC = TOPIC === b.dataset.t ? "" : b.dataset.t;
    countOnce(`issue/topic/${TOPIC || "all"}`);
    apply();
  });
  document.addEventListener("change", (e) => {
    if (!e.target.matches(".vpick")) return;
    store("abt:issuefirst", e.target.value || "-");
    countOnce("issue/my state chosen");
    draw();
  });
  document.addEventListener("click", (e) => {
    if (e.target.closest("button.vall, button.h1x")) { $("#stsel").value = ""; fitAll(); apply(); return; }
    const m = e.target.closest("button.vmore");
    if (m) { OPENED.add(m.dataset.g); draw(); return; }
    if (e.target.closest(".ivw a[data-v]") && e.target.closest("a").getAttribute("href") === location.hash) e.preventDefault();
  });
  // The sentence's menus are as wide as their chosen words.
  function fit(sel) {
    const m = document.createElement("span");
    m.style.cssText = `position:absolute;visibility:hidden;white-space:nowrap;font:${getComputedStyle(sel).font}`;
    m.textContent = sel.options[sel.selectedIndex]?.text || "";
    document.body.append(m);
    sel.style.width = `${Math.ceil(m.getBoundingClientRect().width) + 20}px`;
    m.remove();
  }
  function fitAll() { for (const s of document.querySelectorAll(".fsent select")) fit(s); }
  bar.addEventListener("change", (e) => { if (e.target.matches(".fsent select")) fit(e.target); });
  // (Each group's link in This session's bar: a part or its key scrolls to the group, and opens "Didn't pass".)
  document.addEventListener("click", (e) => {
    // (The bar's parts are plain spans, clickable with a mouse: links inside role="img" failed axe-core's nested-interactive,
    // 2026-12-23. The key below has the same links for the keyboard and screen readers.)
    const a = e.target.closest(".isum a[data-g], .isum .sbar [data-g]");
    if (!a) return;
    e.preventDefault();
    const g = $(`#vg-${a.dataset.g}`);
    if (!g) return;
    if (g.tagName === "DETAILS") { g.open = true; OPENED.add("x"); }
    g.scrollIntoView({ behavior: "smooth", block: "start" });
  });
  document.addEventListener("click", (e) => { const b = e.target.closest(".vcol [data-jump]"); if (b) jump(b.dataset.jump); });
  document.addEventListener("change", (e) => { if (e.target.matches(".vjump") && e.target.value) { const id = e.target.value; e.target.value = ""; jump(id); } });
  let SPY = 0;
  addEventListener("scroll", () => { if (!SPY && $(".iview:not([hidden]) .vcol")) SPY = requestAnimationFrame(() => { SPY = 0; spy(); }); }, { passive: true });
  // The bar's Follow: the button beside the title (lists_pages/issuefollow.js), shown here once the title is out of view.
  $(".ibfol").addEventListener("click", () => $("#ifollow button.fb")?.click());
  const stuck = () => bar.classList.toggle("stuck", bar.getBoundingClientRect().top <= 0.5 && scrollY > 40);
  addEventListener("scroll", stuck, { passive: true });
  stuck();
  // The map moves to the top right (or under the bar on a phone); one map for every view, so no Map|Chart switch.
  const mw = $(".mapwrap"), ihr = $("#ihr"), narrow = matchMedia("(max-width: 699.98px)");
  const placeMap = () => { if (mw && ihr) { if (narrow.matches) bar.after(mw); else ihr.append(mw); } };
  placeMap();
  narrow.addEventListener?.("change", placeMap);
  if ($(".views")) $(".views").hidden = true;
  if (typeof CHART !== "undefined" && CHART) { CHART = false; setChart(); }
  draw();
  fitAll();
  addEventListener("pageshow", fitAll);
  return { draw };
})();
