// The header's "Your bills" count (2026-12-21, the owner's approved design; built 2026-12-22): a small gold number on
// "Your bills" in every page's header, how many starred bills have news since they were last opened (and the new bills
// of the legislators followed, as Your bills counts them). Only the pages that load the bills can work it out, so they
// save it in the browser (abt:yoursnews, site-wide: {by: {<st>: n}, people: n, t}) and every page shows the saved sum:
// the front page (every place's starred bills), Your bills (all of them, and the people), a state's page (its own
// state, and the people). Seeing the bills there brings it down. Gone at 0. The header isn't sticky (the owner).
// Loaded by every page with the header (build_site.sh / the generators inline it); YoursNum.save() from the pages above.
var YoursNum = (function () {
  "use strict";
  var KEY = "abt:yoursnews";
  function read() { try { var d = JSON.parse(localStorage.getItem(KEY) || "{}"); return d && typeof d === "object" ? d : {}; } catch (e) { return {}; } }
  function total(d) {
    var n = +d.people || 0;
    for (var k in d.by || {}) n += +d.by[k] || 0;
    return n;
  }
  function style() {
    if (document.getElementById("ynum-css")) return;
    var s = document.createElement("style");
    s.id = "ynum-css";
    s.textContent = ".ynum{display:inline-block;margin-left:5px;min-width:9px;padding:1px 6px;border-radius:999px;background:#f0a00c;color:#132a2e;"
      + "font:700 11px/1.35 system-ui,-apple-system,'Segoe UI',sans-serif;text-align:center;vertical-align:1px;text-decoration:none}"
      + "@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .ynum{background:#f2b53e}}:root[data-theme=dark] .ynum{background:#f2b53e}";
    document.head.appendChild(s);
  }
  // (The header's own link only: its words are just "Your bills", in the page's navigation; not "← Your bills" or a
  // link in a sentence.)
  function links() {
    return Array.prototype.filter.call(document.querySelectorAll('a[href$="your-bills/"]'), function (a) {
      var words = Array.prototype.filter.call(a.childNodes, function (c) { return !(c.classList && c.classList.contains("ynum")); })
        .map(function (c) { return c.textContent; }).join("").trim();
      return words === "Your bills" && !!a.closest("nav, .sitenav, .back, header");
    });
  }
  function show(n) {
    if (n == null) n = total(read());
    if (n) style();
    links().forEach(function (a) {
      var s = a.querySelector(".ynum");
      if (!n) { if (s) s.remove(); a.removeAttribute("aria-label"); return; }
      if (!s) { s = document.createElement("span"); s.className = "ynum"; a.appendChild(s); }
      s.textContent = n > 99 ? "99+" : String(n);
      a.setAttribute("aria-label", "Your bills, " + n + " new");
    });
  }
  // save({by: {nj: 2}}): those places' counts (others kept); save({by: {...}, all: true}): every place's at once;
  // save({people: 3}): the followed legislators' new bills.
  function save(part) {
    var d = read();
    if (part.by) d.by = part.all ? part.by : Object.assign(d.by || {}, part.by);
    if (part.people != null) d.people = part.people;
    d.t = Date.now();
    try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {}
    show(total(d));
    return total(d);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { show(); });
  else show();
  // (Another tab's change: seeing bills on Your bills lowers the number on the page left open.)
  window.addEventListener("storage", function (e) { if (e.key === KEY) show(); });
  return { KEY: KEY, read: read, total: total, show: show, save: save };
})();
