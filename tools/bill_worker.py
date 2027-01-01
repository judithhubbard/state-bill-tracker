"""Writes the bill links' (and issue feeds') Pages Function into the built site (build_site.sh): DIR/_worker.js from lists_pages/bill_worker.js
with the site's address and each folder's name filled in, DIR/_routes.json giving it each state's folder (bill and legislators' pages), /issues/*.xml, /list/* and /by/*, and each state's
link preview card (tools/cards/<st>.png, made by tools/state_cards.sh) at DIR/cards/. Usage: python3 tools/bill_worker.py DIR"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import site_meta  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California", "co": "Colorado",
         "ct": "Connecticut", "dc": "District of Columbia", "de": "Delaware", "fl": "Florida", "ga": "Georgia", "hi": "Hawaii",
         "id": "Idaho", "il": "Illinois", "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana",
         "me": "Maine", "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi",
         "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire", "nj": "New Jersey",
         "nm": "New Mexico", "ny": "New York", "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma",
         "or": "Oregon", "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota",
         "tn": "Tennessee", "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington",
         "wv": "West Virginia", "wi": "Wisconsin", "wy": "Wyoming", "us": "Congress", "nyc": "New York City", "chi": "Chicago", "sea": "Seattle", "mke": "Milwaukee"}


def main(out):
    src = open(os.path.join(HERE, "..", "lists_pages", "bill_worker.js"), encoding="utf-8").read()
    src = src.replace("const ROOT = __ROOT__;", f"const ROOT = {json.dumps(site_meta.root())};", 1) \
             .replace("const NAMES = __NAMES__;", f"const NAMES = {json.dumps(NAMES)};", 1)
    # The shared page script's name (its hash changes with tracker.html): part of each cached page's key, so a change to
    # the page alone reaches the bill pages too (2026-12-04: they kept the old script for a day, until the state's data
    # changed).
    import glob
    build = ",".join(sorted(os.path.basename(f) for f in glob.glob(os.path.join(out, "assets", "app.*.js"))))
    src = src.replace("const BUILD = __BUILD__;", f"const BUILD = {json.dumps(build)};", 1)
    # The lists Worker, for shared lists' own addresses (/list/<slug>) and their previews.
    api = os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev").rstrip("/")
    src = src.replace("const LISTS = __LISTS__;", f"const LISTS = {json.dumps(api)};", 1)
    src = src.replace("const COUNTER = __COUNTER__;", f"const COUNTER = {json.dumps(site_meta.counter())};", 1)
    assert "= __" not in src, "bill_worker.js: a placeholder wasn't filled in"
    open(os.path.join(out, "_worker.js"), "w", encoding="utf-8").write(src)
    with open(os.path.join(out, "_routes.json"), "w") as f:
        # (And each issue's feed for one state, /issues/<id>/<st>.xml, made from the issue's by-state.txt; the issue's own
        # feed.xml is a file: 2026-12-01, issues_site.py's feeds().)
        # (And each shared list's own address, /list/<slug>, with its preview: listPage(), 2026-12-05.)
        # (And a group's lists, /by/<group>, and each one's short address, /by/<group>/<short>: groupPage(), listPage(),
        # 2026-12-08, a mock.)
        # (And legislators' pages, /<st>/<slug>/, from each state's data/people.json: personPage(), 2026-12-09. So each
        # state's folder, /<st>/* (which takes in its bill pages), less what is surely a file: its data, the session pages
        # by their .html names, icons, the watchlist and the governor's page. A rule ending in "/" or "/*" also takes the
        # address without it, and "*" spans slashes (wrangler's isRoutingRuleMatch(), as Pages does), so no rule can pick
        # out one-segment addresses; the state's own page, /<st>/, and a session's, /<st>/2023, reach the Function and are
        # passed on to the files. 52 + 4 includes and 9 excludes: Pages allows 100 rules.)
        # (/robots.txt: Pages' own address says "Disallow: /" there, lists_pages/bill_worker.js; 2026-12-27.)
        include = [f"/{st}/*" for st in NAMES] + ["/issues/*.xml", "/list/*", "/by/*", "/sitemap-lists.xml", "/robots.txt"]
        # (A place's rules, /ny/rules/ and each rule's page, are files: issues_site.py's place_rules(), 2026-12-31.)
        exclude = ["/issues/*/feed.xml", "/*/data/*", "/*/20*.html", "/*.ico", "/*.png", "/*/watchlist/*", "/*/governor/*",
                   "/us/president/*", "/dc/mayor/*", "/*/rules/*"]
        assert len(include) + len(exclude) <= 100
        json.dump({"version": 1, "include": include, "exclude": exclude}, f)
    stored_pages(out, src)
    os.makedirs(os.path.join(out, "cards"), exist_ok=True)
    for st in NAMES:
        card = os.path.join(HERE, "cards", f"{st}.png")
        if os.path.exists(card):
            shutil.copyfile(card, os.path.join(out, "cards", f"{st}.png"))


# The stored bill page (2026-12-16, the owner): a copy of each state's page at /<st>/data/billpage/ (a file, outside the
# Function's routes: "/*/data/*"), which Cloudflare's rewrite rule (docs/hosting.md) gives every bill address but search
# engines' and link previews', so ordinary visits, Cloudflare's Early Hints probes and scrapers posing as browsers don't
# run the Function, which the free plan counts (100,000 a day). Its head starts with <base href="/<st>/"> (the address
# stays /<st>/bill/<number>) and a script that does what the Function's page does: opens the tracker on the bill alone
# (html.solo, data-bill-page, "#<number>&share"), and shows the bill's words in the loading frame from the same two small
# files (the Function's shared part, run here with fetch() for env.ASSETS), so they appear about as soon as the Function's.
# A bill of an older session goes to that session's page.
RUN = r"""
const IX = null;
const m = NUM.exec(location.pathname);
if (!m || !NAMES[m[1]]) return;
const [, st, session, raw] = m;
const name = NAMES[st], num = baseNum(raw.toUpperCase());
const sp = new URLSearchParams(location.search);
const issue = /^[a-z0-9-]{1,40}$/.test(sp.get("issue") || "") ? sp.get("issue") : "";
const want = (n) => `#${n}&share${issue ? `&issue=${issue}` : ""}`;
const de = document.documentElement;
// (The page's canonical link is the state page's, /<st>/, copied with it: the bill's own address instead, as the Function's
// page has it. The visit counter reads it for the page's path: every bill page was counted as its state's front page
// until 2026-12-17, and H.R. 185, posted that day, showed no visits of its own.)
const ownUrl = ROOT + location.pathname.replace(/^\//, "");
const fixCanon = () => { const l = document.querySelector('link[rel="canonical"]'); if (l && l.getAttribute("href") !== ownUrl) l.setAttribute("href", ownUrl); return !!l; };
if (!fixCanon()) {
  const mc = new MutationObserver(() => { if (fixCanon()) mc.disconnect(); });
  mc.observe(de, { childList: true, subtree: true });
  document.addEventListener("DOMContentLoaded", () => { mc.disconnect(); fixCanon(); });
}
de.classList.add("solo");
de.setAttribute("data-bill-page", "");
const fresh = !location.hash;
if (fresh) try { history.replaceState(null, "", location.pathname + location.search + want(num)); } catch (e) { /* kept */ }
const env = { ASSETS: { fetch: (r) => fetch(r) } }, origin = location.origin;
const st0 = document.createElement("style");
st0.textContent = FRAME_STYLE;
(document.head || de).appendChild(st0);
(async () => {
  // (The state's sessions are in the page (IX, written with it from data/status.json), and a bill of the main session
  // has its status piece and its record piece fetched at once: one wait instead of three. Else as the Function does.)
  const ix = IX || await json(env, origin, `/${st}/data/status.json`);
  if (!ix) return;
  const cur = Object.keys(ix).find((s) => ix[s].p === "./"), one = cur && ix[cur];
  let bill = null, det = null;
  if (one && one.h && one.s && (!session || session === cur)) {
    const k = hash(num) % (one.h.length / 8), kp = hash(num) % (one.s.length / 8);
    const [tp, pp] = await Promise.all([
      json(env, origin, `/${st}/data/v/${cur}.${one.h.slice(8 * k, 8 * k + 8)}.t${k}.json`).catch(() => null),
      json(env, origin, `/${st}/data/v/${cur}.${one.s.slice(8 * kp, 8 * kp + 8)}.p${kp}.json`).catch(() => null)]);
    if (tp && tp.bills && tp.bills[num]) { bill = { session: cur, one, row: tp.bills[num], num }; det = (pp && pp[num]) || null; }
  }
  if (!bill) bill = await find(env, origin, st, ix, session, num);
  if (!bill) return;
  if (bill.one.p !== "./") { location.replace(`/${st}/${bill.one.p}${location.search}${want(bill.num)}`); return; }
  if (fresh && bill.num !== num && !de.classList.contains("ready")) try { history.replaceState(null, "", location.pathname + location.search + want(bill.num)); } catch (e) { /* kept */ }
  if (!det) det = await details(env, origin, st, bill).catch(() => null);
  const parts = billParts({ st, name, bill, det });
  document.title = naming(st, name, bill, det).pageTitle;
  const show = () => {
    const el = document.getElementById("frameLoad");
    if (el && !de.classList.contains("ready")) el.innerHTML = `<article class="ssr">${parts.top}\n<p class="loadnote">Opening it in the tracker&hellip;</p>${parts.rest}</article>`;
  };
  // (As soon as the frame is in the page: DOMContentLoaded waits for the tracker's own scripts.)
  if (document.getElementById("frameLoad")) show();
  else {
    const mo = new MutationObserver(() => { if (document.getElementById("frameLoad")) { mo.disconnect(); show(); } });
    mo.observe(de, { childList: true, subtree: true });
    document.addEventListener("DOMContentLoaded", () => { mo.disconnect(); show(); });
  }
})().catch(() => {});
"""


def stored_pages(out, src):
    a = src.index("// ---- The shared part")
    b = src.index("// ---- The end of the shared part. ----")
    shared = src[a:b]
    assert "HTMLRewriter" not in shared and "caches." not in shared, "the shared part uses what only a Worker has"
    consts = "\n".join(line for line in src.split("\n") if line.startswith(("const ROOT = ", "const NAMES = ")))
    body = f"(function () {{\n{consts}\n{shared}\n{RUN}\n}})();"
    assert "</script" not in body.lower(), "the stored bill page's script would end early"
    script_of = f"<script>{body}</script>"
    n = 0
    for st in NAMES:
        page = os.path.join(out, st, "index.html")
        if not os.path.exists(page):
            continue
        html = open(page, encoding="utf-8").read()
        try:
            ix = json.dumps(json.load(open(os.path.join(out, st, "data", "status.json"))), separators=(",", ":"))
        except (OSError, ValueError):
            ix = "null"
        script = script_of.replace("const IX = null;", f"const IX = {ix};", 1)
        i = html.index("<head>") + len("<head>")
        os.makedirs(os.path.join(out, st, "data", "billpage"), exist_ok=True)
        with open(os.path.join(out, st, "data", "billpage", "index.html"), "w", encoding="utf-8") as f:
            # (First in the head: a script after a stylesheet waits for it, and the fonts' sheet took 0.2 s.)
            f.write(html[:i] + f'\n<base href="/{st}/">\n{script}\n' + html[i:])
        n += 1
    print(f"stored bill pages: {n} states")


if __name__ == "__main__":
    main(sys.argv[1])
