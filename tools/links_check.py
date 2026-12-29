#!/usr/bin/env python3
"""The links to other sites, checked weekly (links-check.yml; 2026-12-29, the owner's yes). Legislatures redesign their
sites, often at a session's start, and the accuracy check reads the data, not the links visitors click.

For every place on the live site (/status.json), a sample that changes each week:
  - BILLS bills of the main session (its bill sitemap): the legislature's page for each, as the site's bill page names
    it (its JSON-LD "sameAs", the same address the opened bill's "Official page" uses).
  - MEMBERS members of the main session (the state page's list part): their official page, contact form and photo.
Each address once, as a visitor's browser would ask (GET, redirects followed), robots.txt obeyed for our name
(statebilltracker.org; a disallowed address is counted, not asked) and its Crawl-delay kept, at most one request every 2
seconds to a host, hosts in parallel.

  FAIL  404 or 410, or a link that now lands on the site's front page or a "not found" page.
  LOOK  401, 403 or 429 (a bot block: never worked around, CLAUDE.md), 5xx twice, or no answer: often passing trouble.

Usage: python3 tools/links_check.py [st ...]   (BILLS=4 MEMBERS=3 per place; SITE=another site)"""
import collections, gzip, hashlib, json, os, random, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
import urllib.robotparser
from datetime import date

SITE = os.environ.get("SITE", "https://statebilltracker.org").rstrip("/")
UA = "statebilltracker.org"
N_BILLS = int(os.environ.get("BILLS", "4"))
N_MEMBERS = int(os.environ.get("MEMBERS", "3"))
GAP = 2.0
GROUPED = {"refuses programs", "its certificate chain is incomplete (browsers fill it in)", "no answer to GitHub's computers"}
NOT_FOUND = re.compile(r"(?:^|[/_-])(?:404|not-?found|page-?not-?found|error)(?:[/._-]|$)", re.I)


def fetch(url, timeout=40, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Accept": "*/*"})
    return urllib.request.urlopen(req, timeout=timeout)


def ours(path):
    with fetch(SITE + path, 60) as r:
        body = r.read()
    return gzip.decompress(body) if path.endswith(".gz") else body


def sample(st, sessions, rng):
    """[(kind, label, url)] for one place."""
    out = []
    main = next((s for s, v in sessions.items() if v.get("p") == "./"), None)
    if not main:
        return out
    try:
        locs = re.findall(r"<loc>([^<]+)</loc>", ours(f"/sitemap-bills-{st}-{main}.xml").decode())
    except Exception:
        locs = []
    for loc in rng.sample(locs, min(N_BILLS, len(locs))):
        try:
            page = ours(urllib.parse.urlparse(loc).path).decode("utf-8", "replace")
        except Exception:
            continue
        m = re.search(r'"sameAs":"(https?://[^"]+)"', page)
        if m:
            out.append(("bill page", loc.rsplit("/bill/", 1)[-1], m.group(1)))
    try:
        front = ours(f"/{st}/").decode("utf-8", "replace")
        part = re.search(r'data/v/[0-9a-z.]+\.list\.json(?:\.gz)?', front)
        legs = json.loads(ours(f"/{st}/{part.group(0)}")).get("legislators") or [] if part else []
    except Exception:
        legs = []
    for leg in rng.sample(legs, min(N_MEMBERS, len(legs))):
        for field, kind in (("url", "official page"), ("form", "contact form"), ("image", "photo")):
            u = leg.get(field)
            if isinstance(u, str) and u.startswith("http"):
                out.append((kind, leg.get("name") or "", u))
    return out


class Host:
    def __init__(self, base):
        self.base, self.lock, self.next = base, threading.Lock(), 0.0
        self.rp, self.delay = urllib.robotparser.RobotFileParser(), GAP
        try:
            with fetch(base + "/robots.txt", 20) as r:
                self.rp.parse(r.read().decode("utf-8", "replace").splitlines())
            self.delay = max(GAP, min(float(self.rp.crawl_delay(UA) or 0), 30))
        except urllib.error.HTTPError as e:
            # (No robots.txt: everything allowed. One refused to us: taken as everything barred.)
            self.rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        except Exception:
            self.rp.parse([])

    def wait(self):
        with self.lock:
            now = time.time()
            t = max(now, self.next)
            self.next = t + self.delay
        time.sleep(max(0, t - now))


def check(url, host):
    """(verdict, note): "ok", "FAIL", "LOOK" or "robots"."""
    if not host.rp.can_fetch(UA, url):
        return "robots", "robots.txt"
    for attempt in (1, 2):
        host.wait()
        try:
            with fetch(url) as r:
                final = r.geturl()
                r.read(2048)
            a, b = urllib.parse.urlparse(url), urllib.parse.urlparse(final)
            if b.path.strip("/") == "" and a.path.strip("/") != "" and not b.query:
                return "FAIL", f"now lands on the front page ({final})"
            if NOT_FOUND.search(b.path) and not NOT_FOUND.search(a.path):
                return "FAIL", f"now lands on a not-found page ({final})"
            return "ok", ""
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return "FAIL", f"HTTP {e.code}"
            if e.code in (401, 403, 429):
                return "LOOK", "refuses programs"
            if e.code >= 500 and attempt == 1:
                time.sleep(10)
                continue
            return "LOOK", f"HTTP {e.code}"
        except Exception as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(getattr(e, "reason", e)):
                # (Illinois's servers leave out the intermediate certificate; browsers fetch it, so visitors' links work:
                # states/il/fetch.py.)
                return "LOOK", "its certificate chain is incomplete (browsers fill it in)"
            if attempt == 1:
                time.sleep(10)
                continue
            return "LOOK", "no answer to GitHub's computers"
    return "LOOK", "no answer"


def main(only):
    week = date.today().isocalendar()
    status = json.loads(ours("/status.json"))
    places = sorted(only or status)
    items = []
    for st in places:
        rng = random.Random(int(hashlib.sha256(f"{st}{week[0]}-{week[1]}".encode()).hexdigest()[:8], 16))
        items += [(st, *x) for x in sample(st, status.get(st) or {}, rng)]
    seen, todo = set(), []
    for it in items:
        if it[3] not in seen:
            seen.add(it[3])
            todo.append(it)
    by_host = collections.defaultdict(list)
    for it in todo:
        u = urllib.parse.urlparse(it[3])
        by_host[f"{u.scheme}://{u.netloc}"].append(it)
    results = []
    lock = threading.Lock()

    def run(base, its):
        h = Host(base)
        for it in its:
            v, note = check(it[3], h)
            with lock:
                results.append((*it, v, note))

    threads = [threading.Thread(target=run, args=(b, its)) for b, its in by_host.items()]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    count = collections.Counter(r[4] for r in results)
    print(f"Links check, week {week[0]}-W{week[1]:02d}: {len(places)} places, {len(results)} links on {len(by_host)} sites: "
          + ", ".join(f"{n} {k}" for k, n in sorted(count.items())))
    lines, blocked = [], collections.Counter()
    for st, kind, label, url, v, note in sorted(results, key=lambda r: (r[4] != "FAIL", r[0], r[1])):
        if v == "LOOK" and note in GROUPED:
            blocked[(urllib.parse.urlparse(url).netloc, note)] += 1  # (one line a site, not one a link: the same every week)
        elif v in ("FAIL", "LOOK"):
            lines.append((v, f"{st} {kind} ({label}): {note}: {url}"))
    lines += [("LOOK", f"{h}: {why}; {n} link{'s' if n > 1 else ''} not checked") for (h, why), n in sorted(blocked.items())]
    for v, m in lines:
        print(f"{v} {m}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and lines:
        with open(summary, "a") as fh:
            fh.write("### Links to other sites\n\n" + "\n".join(f"- {'**FAIL**' if v == 'FAIL' else 'LOOK'} {m}" for v, m in lines) + "\n\n")
    return 1 if count["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
