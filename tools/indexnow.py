#!/usr/bin/env python3
"""Tells Bing and the other IndexNow search engines which pages changed, after each upload (publish.yml; 2026-12-14,
the owner: yes). Google doesn't use IndexNow: it reads the sitemaps.

Usage: python3 tools/indexnow.py SITE_DIR RECORD.json

- Bill pages (/<st>/bill/<number>, as tools/sitemap.py lists them) whose last step is from the last 3 days and wasn't
  sent before with that date, and the state's main page when any of its bills changed.
- Legislators' and other people's pages (each state's data/people.json, which the Pages Function serves) whose content
  changed since last sent: a filed bill, a bill moving, a new committee (2026-12-29, the owner: Bing had found Berfield's
  page on December 15, when it was sent once, and never crawled it; bill pages, sent at each change, were). The record's
  "people" keeps each page's fingerprint; the first run after this sends every one (the resend, now that pages link them).
  Pages marked noindex ("Which legislator?") aren't sent.
- Every other page of sitemap-1.xml that's a file (issue pages, each session's "All bills" lists, the legislators lists,
  governors' pages, session and How pages) whose visible text changed since last sent (2026-12-29, the owner: they were
  sent once, on December 15, and never again). The fingerprint is the page's text without scripts, styles, tags and its
  "updated ..." time, so a publish that changes only code file names or that time doesn't send it; the record's
  "files" keeps each one. The first run after this sends every one.
- Once (when the record has no "pages"): every page of sitemap-1.xml (front page, states, legislators, issues).
The record (in deploy_log/, kept in its Actions cache) remembers what was sent, for 10 days, so a page goes once per
change, not once per publish. The key is the file static/<KEY>.txt, served at the site's root (build_site.sh copies
static/), as IndexNow asks: it isn't a secret. At most 10,000 addresses a request; a failure only shows in the log.
"""
import hashlib
import json
import os
import re
import sys
import urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "..", "static")
KEY = next(f[:-4] for f in os.listdir(STATIC) if re.fullmatch(r"[0-9a-f]{32}\.txt", f))
BASE = "https://statebilltracker.org/"
API = "https://api.indexnow.org/indexnow"
RECENT, KEEP, BATCH = 3, 10, 10000


def changed(site, sent, today):
    since = (today - timedelta(days=RECENT)).isoformat()
    out, states = {}, set()
    for st in sorted(os.listdir(site)):
        try:
            index = json.load(open(os.path.join(site, st, "data", "status.json")))
        except (OSError, ValueError):
            continue
        for session, one in sorted(index.items()):
            try:
                bills = json.load(open(os.path.join(site, st, "data", f"status_{session}.json")))["bills"]
            except (OSError, ValueError, KeyError):
                continue
            where = f"{BASE}{st}/bill/" + ("" if one.get("p") == "./" else f"{session}/")
            for n, row in bills.items():
                day = row[3] if len(row) > 3 and isinstance(row[3], str) else ""
                url = where + n
                if day >= since and day <= today.isoformat() and re.fullmatch(r"[A-Za-z]{1,7}\d{1,11}", n) \
                        and sent.get(url) != day:
                    out[url] = day
                    states.add(st)
    for st in states:
        out[f"{BASE}{st}/"] = today.isoformat()
    return out


def people_changed(site, prints):
    """{url: fingerprint} of the person pages whose content isn't the one last sent (prints: the record's "people")."""
    out = {}
    for st in sorted(os.listdir(site)):
        try:
            data = json.load(open(os.path.join(site, st, "data", "people.json")))
        except (OSError, ValueError):
            continue
        pages = {**{k: v for k, v in (data.get("m") or {}).items()}, **{k: v for k, v in (data.get("x") or {}).items()}}
        for slug, v in pages.items():
            if not re.fullmatch(r"[a-z0-9-]+", slug):
                continue
            if isinstance(v, str) and re.search(r'<meta name="robots" content="noindex', v):
                continue
            url = f"{BASE}{st}/{slug}/"
            fp = hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
            if prints.get(url) != fp:
                out[url] = fp
    return out


def visible(html):
    """A page's text as a reader sees it, without the parts that change at every publish ("updated Dec 29, 4:36 a.m.",
    code files' names, inline scripts)."""
    t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\bupdated [A-Z][a-z]{2} \d{1,2}(?:, \d{4})?,? \d{1,2}:\d{2}\s*[ap]\.m\.", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def files_changed(site, prints, skip):
    """{url: fingerprint} of sitemap-1.xml's pages that are files and whose text changed (prints: the record's "files")."""
    out = {}
    try:
        locs = re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(site, "sitemap-1.xml")).read())
    except OSError:
        return out
    for url in locs:
        if url in skip or not url.startswith(BASE):
            continue
        rel = url[len(BASE):]
        cands = [os.path.join(site, rel, "index.html")] if rel.endswith("/") or not rel else [os.path.join(site, rel), os.path.join(site, rel + ".html"), os.path.join(site, rel, "index.html")]
        path = next((c for c in cands if os.path.isfile(c)), None)
        if not path:
            continue  # (a person page, served from people.json: people_changed())
        try:
            text = visible(open(path, encoding="utf-8", errors="replace").read())
        except OSError:
            continue
        fp = hashlib.sha256(text.encode()).hexdigest()[:16]
        if prints.get(url) != fp:
            out[url] = fp
    return out


def post(urls):
    body = json.dumps({"host": "statebilltracker.org", "key": KEY, "keyLocation": f"{BASE}{KEY}.txt",
                       "urlList": urls}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json; charset=utf-8",
                                                          "User-Agent": "statebilltracker.org"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status


def main(site, record_path):
    today = date.today()
    try:
        record = json.load(open(record_path))
    except (OSError, ValueError):
        record = {}
    sent = {u: d for u, d in record.get("sent", {}).items() if d >= (today - timedelta(days=KEEP)).isoformat()}
    todo = changed(site, sent, today)
    prints = record.get("people") or {}
    people = people_changed(site, prints)
    fprints = record.get("files") or {}
    files = files_changed(site, fprints, set(people))
    urls = list(dict.fromkeys(list(todo) + list(people) + list(files)))
    if not record.get("pages"):
        try:
            urls += [u for u in re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(site, "sitemap-1.xml")).read())
                     if u not in todo]
        except OSError:
            pass
    ok = 0
    for k in range(0, len(urls), BATCH):
        part = urls[k:k + BATCH]
        try:
            status = post(part)
        except Exception as e:  # (a refusal or a timeout: tried again next publish)
            print(f"IndexNow: {len(part)} addresses not sent ({e})")
            break
        print(f"IndexNow: sent {len(part)} addresses (HTTP {status})")
        ok += len(part)
        for u in part:
            if u in todo:
                sent[u] = todo[u]
            if u in people:
                prints[u] = people[u]
            if u in files:
                fprints[u] = files[u]
    if ok == len(urls):
        record["pages"] = record.get("pages") or today.isoformat()
    record["sent"] = sent
    record["people"] = prints
    record["files"] = fprints
    os.makedirs(os.path.dirname(os.path.abspath(record_path)), exist_ok=True)
    json.dump(record, open(record_path, "w"))
    print(f"IndexNow: {len(todo)} changed bill and state pages, {len(people)} changed person pages, {len(files)} other changed pages, {ok} of {len(urls)} sent")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
