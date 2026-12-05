// Each bill's own page (2026-11-24, link previews; 2026-11-28, a real page search engines can index, the owner's choice):
// /<st>/bill/<number> (the bill in the state's main page's session, else the newest other session that has it) and
// /<st>/bill/<session>/<number>. The page shows the bill's number and title, where it is (the state page's own words),
// "What it does", its sponsors and main steps. It is the state's own tracker page (the bill's session's), served at the
// bill's address with the bill open on its own (tracker.html's soloOn(): the same view as /ny/#S7421&share), and with the
// bill's words written into the page for search engines, in the frame the tracker shows while it loads (#frameLoad): no
// extra click (2026-11-28, the owner: a separate page with "Open in the tracker" was one click too many). Until 2026-11-28
// it redirected to /ny/#S7421&share at once, so search engines indexed nothing (they ignore what follows "#"). If the
// state's page can't be read, a small page of its own with the same words and "Open in the tracker" (billPage()).
//
// It's the site's Cloudflare Pages Function in advanced mode: build_site.sh puts this file at the top of the built site as
// _worker.js, with __ROOT__ (the site's address) and __NAMES__ (each folder's name) filled in, and _routes.json sends it
// only /*/bill/* (every other address is served from the files as before, and costs no Function request). It reads the
// site's own files (env.ASSETS, no Function request): the state's data/status.json (its sessions, each with its status
// pieces' hashes "h" and its bill-page pieces' "s"), the bill's status piece (build_data.py's write_status_shards():
// piece FNV-1a(number) % pieces, as lists_pages/status.js's statusOf()) and its bill-page piece (seo_record(): title,
// "What it does", sponsors, steps). Each page is kept in Cloudflare's cache under the state's status.json version, so a
// new publish makes new pages and a page is never older than the site.
const ROOT = __ROOT__;
const NAMES = __NAMES__;
// The shared page script's name(s), so a new script makes new cached pages (tools/bill_worker.py).
const BUILD = __BUILD__;
// The lists Worker's address (state-lists), for shared lists' previews (listPage()).
const LISTS = __LISTS__;
const NUM = /^\/([a-z]{2})\/bill\/(?:(\d{4})\/)?([A-Za-z]{1,7}\d{1,6}[A-Za-z]?)\/?$/;
// (Browsers: a few minutes. Cloudflare's cache: a day, under a key that changes with each publish.)
const CACHE = "public, max-age=300";
const KEEP = "public, max-age=300, s-maxage=86400";

const baseNum = (n) => n.replace(/(\d)[A-Z]$/, "$1");
// A long sentence cut at a word, with "…".
const cut = (s, n) => { s = String(s || "").replace(/\s+([.,;:)])/g, "$1").replace(/\s+/g, " ").trim(); if (s.length <= n) return s; s = s.replace(/ ?\([^()]{16,}\)/g, "").replace(/\s+([.,;:])/g, "$1"); if (s.length <= n) return s; const c = s.slice(0, n); const i = c.lastIndexOf(" "); return (i > n * 0.6 ? c.slice(0, i) : c).replace(/[,;:.\s]+$/, "") + "…"; };
function fnv(s) {
  let h = 0x811c9dc5;
  for (const c of new TextEncoder().encode(s)) h = Math.imul(h ^ c, 0x01000193) >>> 0;
  return h;
}
const hash = (num) => fnv(baseNum(num));
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const fmtDay = (d) => {
  const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || "");
  return m ? `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+m[2] - 1]} ${+m[3]}, ${m[1]}` : "";
};
// 1234 -> "1,234", as toLocaleString("en-US") writes it, without loading the locale data: that cost about 10 ms of CPU
// on an isolate's first request, the free plan's whole allowance (measured 2026-11-29 in workerd).
const commas = (n) => Number.isInteger(n) ? String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",") : n.toLocaleString("en-US");
// "S7421" -> "S 7421" (as the site's other lists write numbers).
const spaced = (n) => String(n || "").replace(/^([A-Z]+)(\d)/, "$1 $2");

async function json(env, origin, path) {
  const r = await env.ASSETS.fetch(new Request(origin + path));
  return r.ok ? r.json() : null;
}

// {session, one (the session's status.json entry), row, num} for a bill, or null: the session asked for, else the state's
// main page's session, then the others, newest first.
async function find(env, origin, st, ix, session, num) {
  const order = session ? [session] : [
    ...Object.keys(ix).filter((s) => ix[s].p === "./"),
    ...Object.keys(ix).filter((s) => ix[s].p !== "./").sort().reverse()];
  for (const s of order) {
    const one = ix[s];
    if (!one || !one.h) continue;
    const n = one.h.length / 8;
    const piece = (k) => json(env, origin, `/${st}/data/v/${s}.${one.h.slice(8 * k, 8 * k + 8)}.t${k}.json`);
    let p = await piece(hash(num) % n);
    if (!p) continue;
    const lead = p.bills[num] ? num : p.alias && p.alias[num];
    if (!lead) continue;
    if (!p.bills[lead]) p = await piece(hash(lead) % n);
    if (p && p.bills[lead]) return { session: s, one, row: p.bills[lead], num: lead };
  }
  return null;
}

// The bill page's record (build_data.py's seo_record()): [full title or "", "What it does", prime sponsors, co-sponsors'
// count, [[day, step]]], or null.
async function details(env, origin, st, bill) {
  const s = bill.one.s;
  if (!s) return null;
  const m = s.length / 8, k = hash(bill.num) % m;
  const p = await json(env, origin, `/${st}/data/v/${bill.session}.${s.slice(8 * k, 8 * k + 8)}.p${k}.json`);
  return (p && p[bill.num]) || null;
}

const STYLE = `:root { --ink: #132a2e; --ink2: #46575c; --bg: #f5f7f8; --sheet: #fff; --rule: #dbe3e5; --navy: #00777e; --on: #fff; color-scheme: light dark; }
@media (prefers-color-scheme: dark) { :root { --ink: #e4eded; --ink2: #a2b3b5; --bg: #0f1515; --sheet: #172020; --rule: #2a3637; --navy: #4cc3be; --on: #0f1515; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 760px; margin: 0 auto; padding: 22px max(18px, env(safe-area-inset-left, 0px)) 48px; }
a { color: var(--navy); }
nav { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14.5px; font-weight: 600; }
nav a { text-decoration: none; }
nav a:hover { text-decoration: underline; }
.where { margin: 26px 0 4px; font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--ink2); }
h1 { margin: 0 0 10px; font-size: 27px; line-height: 1.25; }
h1 .num { display: block; font: 700 15px/1.4 ui-monospace, "SF Mono", Menlo, monospace; color: var(--ink2); margin-bottom: 4px; }
.status { margin: 0 0 18px; color: var(--ink2); }
.status b { color: var(--ink); }
.btn { display: inline-block; padding: 10px 18px; border-radius: 8px; background: var(--navy); color: var(--on); font-weight: 700; text-decoration: none; }
.btn:hover { filter: brightness(1.08); }
.btnline { margin: 0 0 8px; }
.btnwhy { margin: 0 0 26px; font-size: 14.5px; color: var(--ink2); }
section { border-top: 1px solid var(--rule); padding: 14px 0 4px; }
h2 { margin: 0 0 8px; font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ink2); }
section p { margin: 0 0 10px; }
ol { list-style: none; padding: 0; margin: 0 0 10px; }
ol li { display: grid; grid-template-columns: 8.5em minmax(0, 1fr); gap: 12px; padding: 3px 0; }
ol time { color: var(--ink2); font-variant-numeric: tabular-nums; }
.issue { background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; padding: 10px 14px; margin: 0 0 18px; }
footer { margin-top: 30px; padding-top: 14px; border-top: 1px solid var(--rule); font-size: 14px; color: var(--ink2); }
@media (max-width: 480px) { h1 { font-size: 23px; } ol li { grid-template-columns: 7.2em minmax(0, 1fr); } }`;

function head({ title, desc, url, image, name, robots = "" }) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
${robots}<link rel="canonical" href="${esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="State Bill Tracker">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${esc(url)}">
${image ? `<meta property="og:image" content="${esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${esc(name)} · State Bill Tracker">
<meta name="twitter:image" content="${esc(image)}">
` : ""}<meta name="twitter:card" content="${image ? "summary_large_image" : "summary"}">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}">
<link rel="icon" href="/favicon.ico" sizes="any">
<style>${STYLE}</style>
</head>
<body>
<div class="wrap">
<nav aria-label="Site"><a href="/">&larr; State Bill Tracker</a><a href="/your-bills/">Your bills</a><a href="/about/">About</a></nav>`;
}

// The bill's words: the block with where it is and its title, and the sections. Shared by the tracker page's frame.
function billParts({ st, name, bill, det }) {
  const [full, short, , last, news, , , , , , , label, , other] = bill.row;
  const title = (det && det[0]) || short;
  const what = det && det[1] ? det[1].split("\n").map((p) => `<p>${esc(p)}</p>`).join("") : "";
  const spons = det && det[2] && det[2].length ? det[2] : [];
  const cos = (det && det[3]) || 0;
  const steps = (det && det[4]) || [];
  const nums = [full, other].filter(Boolean).map(spaced).join(" / ");
  const where = label || news || "";
  const sponsLine = spons.length
    ? `${esc(spons.join(", "))}${cos > 0 ? `, with ${commas(cos)} co-sponsor${cos === 1 ? "" : "s"}` : ""}.` : "";
  const past = bill.one.p !== "./";
  const top = `<p class="where"><a href="/${st}/" style="color: inherit; text-decoration: none">${esc(name)}</a>${past ? ` · ${esc(String(bill.session))} session` : ""}</p>
<h1><span class="num">${esc(nums)}</span>${esc(title)}</h1>
<p class="status">${where ? `<b>${esc(where)}</b>` : ""}${last ? `${where ? " · " : ""}last action ${esc(fmtDay(last))}` : ""}</p>`;
  const rest = `${what ? `<section><h2>What it does</h2>${what}</section>` : ""}
${sponsLine ? `<section><h2>Sponsors</h2><p>${sponsLine}</p></section>` : ""}
${steps.length ? `<section><h2>Steps so far</h2><ol>${steps.map(([d, t]) => `<li><time datetime="${esc(d)}">${esc(fmtDay(d))}</time><span>${esc(t)}</span></li>`).join("")}</ol></section>` : ""}`;
  return { top, rest, title, nums, what: det && det[1] ? String(det[1]).split("\n")[0] : "", steps };
}

// The bill's words in the tracker page's loading frame (tracker.html's #frameLoad, shown until the page is ready; then the
// tracker's own view of the bill takes its place), in the page's own colors.
const FRAME_STYLE = `.frameload .ssr { color: var(--ink); max-width: 760px; font-size: 16px; line-height: 1.55; }
.ssr .where { margin: 0 0 4px; font-size: 12.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-2); }
.ssr h1 { margin: 0 0 8px; font-size: 24px; line-height: 1.25; }
.ssr h1 .num { display: block; font: 700 14px/1.4 ui-monospace, "SF Mono", Menlo, monospace; color: var(--ink-2); margin-bottom: 4px; }
.ssr .status { margin: 0 0 14px; color: var(--ink-2); }
.ssr .status b { color: var(--ink); }
.ssr section { border-top: 1px solid var(--rule); padding: 10px 0 2px; }
.ssr h2 { margin: 0 0 6px; font-size: 12.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-2); }
.ssr section p { margin: 0 0 8px; }
.ssr ol { list-style: none; padding: 0; margin: 0 0 8px; }
.ssr ol li { display: grid; grid-template-columns: 8.5em minmax(0, 1fr); gap: 12px; padding: 2px 0; }
.ssr ol time { color: var(--ink-2); font-variant-numeric: tabular-nums; }
.ssr .issue { border: 1px solid var(--rule); border-radius: 8px; padding: 8px 12px; margin: 0 0 14px; }
.ssr .loadnote { margin: 0 0 16px; font-size: 14px; color: var(--ink-2); }
@media (max-width: 480px) { .ssr h1 { font-size: 21px; } .ssr ol li { grid-template-columns: 7.2em minmax(0, 1fr); } }`;

// The state's tracker page for the bill: its session's page (the index, or 2023.html), from the site's own files, with the
// bill's title, description, canonical address and preview tags in its head, schema.org's Legislation, the page opened on
// the bill on its own (html.solo, and "#S7421&share" set before the tracker's script reads the address; the tracker then
// shows /ny/bill/S7421 again: soloAddress()), a <base> so its files load from /ny/, and the bill's words in its loading
// frame. Null when the page can't be read.
async function trackerPage(env, origin, { st, name, bill, det, issue, issueLine, canon, title: ogTitle, desc }) {
  const p = bill.one.p === "./" ? "" : bill.one.p.replace(/\.html$/, "");
  let res = await env.ASSETS.fetch(new Request(`${origin}/${st}/${p}`));
  const loc = res.headers.get("location");
  if (res.status >= 300 && res.status < 400 && loc) res = await env.ASSETS.fetch(new Request(new URL(loc, `${origin}/${st}/`).href));
  if (!res.ok || !/text\/html/.test(res.headers.get("content-type") || "")) return null;
  const parts = billParts({ st, name, bill, det });
  const first = parts.steps.length ? parts.steps[0][0] : "";
  const ld = { "@context": "https://schema.org", "@type": "Legislation", name: parts.title, legislationIdentifier: parts.nums,
    legislationJurisdiction: name, url: canon, ...(parts.what ? { abstract: cut(parts.what, 500) } : {}),
    ...(first ? { legislationDate: first } : {}), ...(bill.row[3] ? { dateModified: bill.row[3] } : {}) };
  const want = `#${bill.num}&share${issue ? `&issue=${issue}` : ""}`;
  const early = `<base href="/${st}/"><script>if(!location.hash)try{history.replaceState(null,"",location.pathname+location.search+${JSON.stringify(want)})}catch(e){}</script>`;
  const frame = `<article class="ssr">${parts.top}\n${issueLine}<p class="loadnote">Opening it in the tracker&hellip;</p>${parts.rest}</article>`;
  let canonSeen = false;
  const set = (attr, v) => ({ element(e) { e.setAttribute(attr, v); } });
  const gone = { element(e) { e.remove(); } };
  return new HTMLRewriter()
    .on("html", { element(e) { e.setAttribute("class", `${e.getAttribute("class") || ""} solo`.trim()); } })
    .on("head", { element(e) {
      e.prepend(early, { html: true });
      e.onEndTag((end) => {
        end.before(`${canonSeen ? "" : `<link rel="canonical" href="${esc(canon)}">`}<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script><style>${FRAME_STYLE}</style>`, { html: true });
      });
    } })
    .on("title", { element(e) { e.setInnerContent(ogTitle); } })
    .on('meta[name="description"]', set("content", desc))
    .on('link[rel="canonical"]', { element(e) { canonSeen = true; e.setAttribute("href", canon); } })
    .on('meta[property="og:title"]', set("content", ogTitle))
    .on('meta[property="og:description"]', set("content", desc))
    .on('meta[property="og:url"]', set("content", canon))
    .on('meta[name="twitter:title"]', set("content", ogTitle))
    .on('meta[name="twitter:description"]', set("content", desc))
    // (Bill previews have no picture, a compact card: 2026-11-24, the owner.)
    .on('meta[name="twitter:card"]', set("content", "summary"))
    .on('meta[property^="og:image"]', gone)
    .on('meta[name="twitter:image"]', gone)
    .on("#frameLoad", { element(e) { e.setInnerContent(frame, { html: true }); } })
    .transform(res);
}

// The fallback: a small page of the bill's own, when the state's page can't be read.
function billPage({ st, name, bill, det, issueLine, canon, to, title: ogTitle, desc }) {
  const [full, short, , last, news, , , , , , , label, , other] = bill.row;
  const title = (det && det[0]) || short;
  const what = det && det[1] ? det[1].split("\n").map((p) => `<p>${esc(p)}</p>`).join("") : "";
  const spons = det && det[2] && det[2].length ? det[2] : [];
  const cos = (det && det[3]) || 0;
  const steps = (det && det[4]) || [];
  const nums = [full, other].filter(Boolean).map(spaced).join(" / ");
  const where = label || news || "";
  const sponsLine = spons.length
    ? `${esc(spons.join(", "))}${cos > 0 ? `, with ${commas(cos)} co-sponsor${cos === 1 ? "" : "s"}` : ""}.` : "";
  const past = bill.one.p !== "./";
  return `${head({ title: ogTitle, desc, url: canon, image: "", name })}
<p class="where"><a href="/${st}/" style="color: inherit; text-decoration: none">${esc(name)}</a>${past ? ` · ${esc(String(bill.session))} session` : ""}</p>
<h1><span class="num">${esc(nums)}</span>${esc(title)}</h1>
<p class="status">${where ? `<b>${esc(where)}</b>` : ""}${last ? `${where ? " · " : ""}last action ${esc(fmtDay(last))}` : ""}</p>
${issueLine}<p class="btnline"><a class="btn" href="${esc(to)}">Open in the tracker &rsaquo;</a></p>
<script>try{var s=new URLSearchParams(location.search).get("side");if(/^(support|oppose)$/.test(s||""))document.querySelector(".btnline a").href+="&side="+s}catch(e){}</script>
<p class="btnwhy">Follow it, see who decides next, and write to them.</p>
${what ? `<section><h2>What it does</h2>${what}</section>` : ""}
${sponsLine ? `<section><h2>Sponsors</h2><p>${sponsLine}</p></section>` : ""}
${steps.length ? `<section><h2>Steps so far</h2><ol>${steps.map(([d, t]) => `<li><time datetime="${esc(d)}">${esc(fmtDay(d))}</time><span>${esc(t)}</span></li>`).join("")}</ol></section>` : ""}
<footer><a href="/${st}/">All ${esc(name)} bills</a> · From the legislature's own records, as State Bill Tracker publishes them.</footer>
</div>
</body>
</html>
`;
}

function missingPage({ st, name, raw, image }) {
  return `${head({ title: `${name} bills · State Bill Tracker`, desc: `No ${raw} on file for ${name}: see every bill there.`,
                   url: `${ROOT}${st}/`, image, name, robots: `<meta name="robots" content="noindex">\n` })}
<h1 style="margin-top: 26px">No ${esc(raw)} on file for ${esc(name)}</h1>
<p>It may be from a session this site doesn't cover, or not yet in the records.</p>
<p class="btnline"><a class="btn" href="/${st}/">See every ${esc(name)} bill &rsaquo;</a></p>
</div>
</body>
</html>
`;
}

// An issue's feed for one state (2026-12-01): /issues/<id>/<st>.xml, from the issue's by-state.txt (issues_site.py's
// feeds(): a first line of JSON giving each part's bytes after it, then the channel's head with {{NAME}} and {{ST}} and
// each state's items), so only that state's part is decoded. A state with no bills on the issue yet gets a feed with no
// items (someone can follow it before its first bill); an unknown issue, a 404. (_routes.json sends /issues/*.xml here,
// all but each issue's own feed.xml, a file.)
const FEED = /^\/issues\/([a-z0-9-]{1,40})\/([a-z]{2})\.xml$/;
async function stateFeed(env, url, id, st) {
  const r = await env.ASSETS.fetch(new Request(`${url.origin}/issues/${id}/by-state.txt`));
  const raw = r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  const nl = raw ? raw.indexOf(10) : -1;
  let index = null;
  try { index = nl > 0 ? JSON.parse(new TextDecoder().decode(raw.subarray(0, nl))) : null; } catch (e) { index = null; }
  if (!index || !index.head) return new Response("No such feed.\n", { status: 404, headers: { "content-type": "text/plain; charset=utf-8", "cache-control": CACHE } });
  const part = (k) => (index[k] ? new TextDecoder().decode(raw.subarray(nl + 1 + index[k][0], nl + 1 + index[k][1])) : "");
  const body = part("head").replaceAll("{{NAME}}", NAMES[st]).replaceAll("{{ST}}", st) + part(st) + "</channel>\n</rss>\n";
  return new Response(body, { headers: { "content-type": "application/rss+xml; charset=utf-8", "cache-control": "public, max-age=600", "access-control-allow-origin": "*" } });
}

// A shared list's own address, /list/<slug> (2026-12-05, the owner: its link previews show the list, as /list/#<slug>
// can't: what follows "#" never reaches a server). The list page (list/index.html, lists_pages/list.html, which reads the
// slug from the address either way) with the list's title, how many bills and where, and its state's card (one state's
// bills; else the site's card) in its preview tags. The list is read from the lists Worker (its public view; the
// X-Link-Preview header keeps it out of a group list's view count) and kept a few minutes in Cloudflare's cache, as lists
// change. A list that isn't there (or is hidden): the same page, which says so, with status 404 and the site's own tags.
// (_routes.json sends /list/* here; /list/ itself, the old /list/#<slug> links, is passed on to the file.)
const LIST = /^\/list\/([a-z0-9][a-z0-9-]{0,60})\/?$/;
const LIST_CACHE = "public, max-age=300";
async function listData(slug) {
  const cache = caches.default;
  const key = new Request(`https://list-preview.invalid/${slug}`);
  const hit = await cache.match(key).catch(() => null);
  if (hit) return hit.json();
  let r;
  try { r = await fetch(`${LISTS}/lists/${encodeURIComponent(slug)}`, { headers: { "X-Link-Preview": "1" } }); } catch (e) { return { error: true }; }
  const out = r.ok ? await r.json().catch(() => ({ error: true })) : r.status === 404 ? { missing: true } : { error: true };
  if (!out.error) await cache.put(key, new Response(JSON.stringify(out), { headers: { "content-type": "application/json", "cache-control": LIST_CACHE } })).catch(() => {});
  return out;
}
// "New York", "New York and Congress", "New York, Ohio and Texas", "5 states".
function places(sts) {
  const n = sts.map((s) => NAMES[s] || s.toUpperCase());
  if (n.length > 3) return `${sts.length} states`;
  return n.length < 2 ? n.join("") : `${n.slice(0, -1).join(", ")} and ${n[n.length - 1]}`;
}
function listTags(l, slug) {
  const codes = Array.isArray(l.bills) ? l.bills : [];
  const sts = l.state === "all"
    ? [...new Set(codes.map((b) => String(b).replace(/^-/, "").split(":")[0]).filter((s) => /^[a-z]{2}$/.test(s)))].sort()
    : [l.state];
  const n = codes.length, title = String(l.title || "").trim() || "A shared list of bills";
  const where = sts.length ? ` in ${places(sts)}` : "";
  const group = String(l.group || "").trim();
  const intro = String(l.intro || "").trim();
  const desc = `${commas(n)} bill${n === 1 ? "" : "s"}${where}${group ? `, from ${group}` : ""}. `
    + (intro ? cut(intro, 180) : "See where each one is and what's next.");
  const one = sts.length === 1 && NAMES[sts[0]] ? sts[0] : "";
  return { title, desc, url: `${ROOT}list/${slug}`, image: one ? `${ROOT}cards/${one}.png` : "", alt: `${one ? NAMES[one] : "Shared list"} · State Bill Tracker` };
}
async function listPage(env, url, slug) {
  const page = await env.ASSETS.fetch(new Request(`${url.origin}/list/`));
  if (!page.ok) return page;
  const l = await listData(slug);
  const headers = { "content-type": "text/html; charset=utf-8", "cache-control": l.error ? "no-store" : LIST_CACHE };
  if (l.missing || l.error) return new Response(page.body, { status: l.missing ? 404 : 200, headers });
  const t = listTags(l, slug);
  const set = (v) => ({ element(e) { e.setAttribute("content", v); } });
  let rw = new HTMLRewriter()
    .on("title", { element(e) { e.setInnerContent(`${t.title} · State Bill Tracker`); } })
    .on('meta[name="description"]', set(t.desc))
    .on('meta[property="og:title"]', set(t.title))
    .on('meta[property="og:description"]', set(t.desc))
    .on('meta[property="og:url"]', set(t.url))
    .on('meta[name="twitter:title"]', set(t.title))
    .on('meta[name="twitter:description"]', set(t.desc));
  if (t.image) rw = rw.on('meta[property="og:image"]', set(t.image)).on('meta[name="twitter:image"]', set(t.image)).on('meta[property="og:image:alt"]', set(t.alt));
  return rw.transform(new Response(page.body, { status: 200, headers }));
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const fm = FEED.exec(url.pathname);
    if (fm) return NAMES[fm[2]] ? stateFeed(env, url, fm[1], fm[2]) : env.ASSETS.fetch(request);
    const lm = LIST.exec(url.pathname);
    if (lm && LISTS) return listPage(env, url, lm[1]);
    const m = NUM.exec(url.pathname);
    if (!m || !NAMES[m[1]]) return env.ASSETS.fetch(request);
    // (?side=oppose, a link shared with the sharer's side (tracker.html's billLink(b, side)): left out of the cache key, the
    // canonical address and the preview, which stay neutral; the tracker reads it from the address, which the early
    // script keeps, 2026-11-29.)
    // (?issue=vouchers: a bill on an issue through one of its sections, shared from that issue: its page and preview name
    // the section, from the issue's parts.json, and the tracker opens with the issue's box; 2026-11-25, the owner.)
    const issue = /^[a-z0-9-]{1,40}$/.test(url.searchParams.get("issue") || "") ? url.searchParams.get("issue") : "";
    const [, st, session, raw] = m;
    const name = NAMES[st], num = baseNum(raw.toUpperCase());
    // The state's sessions, and the version of its data: a cached page is kept only for the same version.
    const idxRes = await env.ASSETS.fetch(new Request(`${url.origin}/${st}/data/status.json`));
    const idxText = idxRes.ok ? await idxRes.text() : "";
    const ix = idxText ? JSON.parse(idxText) : null;
    const cache = caches.default;
    const key = new Request(`${url.origin}${url.pathname}?v=${fnv(idxText + BUILD).toString(36)}${issue ? `&issue=${issue}` : ""}`);
    const hit = await cache.match(key);
    if (hit) return hit;
    const bill = ix ? await find(env, url.origin, st, ix, session, num).catch(() => null) : null;
    let html;
    if (bill) {
      const det = await details(env, url.origin, st, bill).catch(() => null);
      const [full, short, , last, news, , , , , , , label] = bill.row;
      const title = (det && det[0]) || short;
      const where = label || news || "";
      let t = `${full}: ${cut(title, 110)} · ${name}`;
      let d = [where, last && `last action ${fmtDay(last)}`].filter(Boolean).join(" · ") + ". See where it is, who decides next, and what to ask them.";
      // The bill's own address: its session in it unless it's the state's main page's.
      let canon = `${ROOT}${st}/bill/${bill.one.p === "./" ? "" : `${bill.session}/`}${bill.num}`;
      let to = `/${st}/${bill.one.p === "./" ? "" : bill.one.p}#${bill.num}&share`;
      let issueLine = "";
      const part = issue ? await json(env, url.origin, `/issues/${issue}/parts.json`).catch(() => null) : null;
      const sec = part && part.bills && part.bills[`${st}:${bill.session}:${bill.num}`];
      if (sec) {
        const shortName = String(part.short || part.name || issue);
        t = `${full} · ${shortName[0].toUpperCase()}${shortName.slice(1)} section: ${cut(sec, 140)}`;
        d = `${where || "On the issue"}. One part of a larger bill: ${cut(title, 160)}.`;
        canon += `?issue=${issue}`;
        to += `&issue=${issue}`;
        issueLine = `<p class="issue"><b>On ${esc(shortName)}:</b> ${esc(sec)}</p>\n`;
      }
      const page = await trackerPage(env, url.origin, { st, name, bill, det, issue: sec ? issue : "", issueLine, canon, title: t, desc: d }).catch(() => null);
      // (Read whole, so the page can be kept under the publish's key.)
      html = page ? await page.text() : billPage({ st, name, bill, det, issueLine, canon, to, title: t, desc: d });
    } else {
      html = missingPage({ st, name, raw: raw.toUpperCase(), image: `${ROOT}cards/${st}.png` });
    }
    const res = new Response(html, { status: bill ? 200 : 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": bill ? KEEP : CACHE } });
    if (bill) await cache.put(key, res.clone()).catch(() => {});
    if (bill) res.headers.set("cache-control", CACHE);
    return res;
  },
};
