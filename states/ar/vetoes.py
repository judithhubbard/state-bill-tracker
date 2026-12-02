#!/usr/bin/env python3
"""Arkansas governor's veto letters, from the governor's newsroom (governor.arkansas.gov; robots.txt: "User-agent: *",
"Disallow:"). Each letter is a post of its own, /news_post/sanders-veto-letter-for-hb1189/ (a line-item veto:
/news_post/sanders-line-item-veto-letter-for-hb1265/), listed in the site's news_post-sitemap.xml. The letter is the
post's text: "To President Pro Tempore Hester and Speaker Shepherd:", the letter, "Sincerely, Sarah Huckabee Sanders".
2023: HB 1189, HB 1622, SB 509 vetoed and HB 1176 line-item vetoed; 2025: HB 1889, HB 1961, SB 451 and HB 1265's item.
(Governor Hutchinson's letters, to 2022, aren't on this site; the light history's VetoBook.pdf covers them.)

fetch() reads the sitemap once a day and each veto letter it lists that isn't saved yet, once, a request every 2
seconds, into data/ar/vetoes/<slug>.json ({"url", "read", "day", "title", "paras"}); a failed request is tried again
next run, and nothing here holds the run back. messages() reads them: {(year, "HB1189"): {"text", "url", "kind", "day"}}.

Usage: python3 states/ar/vetoes.py [--fetch]
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.ar import profile as P

SITE = "https://governor.arkansas.gov/"
SITEMAP = SITE + "news_post-sitemap.xml"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
POST = re.compile(r"<loc>(https://governor\.arkansas\.gov/news_post/([a-z0-9-]*veto-letter[a-z0-9-]*)/?)</loc>", re.I)


def _get(url):
    time.sleep(2)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError):
        return None


def _load():
    try:
        return json.load(open(INDEX, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def post_parts(t):
    """A post's HTML -> (day, title, [paragraphs]): the post content's paragraphs (a <br> starts a new one)."""
    m = re.search(r'(?s)elementor-widget-theme-post-content.*?<div class="elementor-widget-container">(.*?)</div>', t)
    if not m:
        return "", "", []
    body = re.sub(r"(?i)<br\s*/?>|</p>", "\n", m.group(1))
    body = html.unescape(re.sub(r"<[^>]+>", "", body)).replace("\xa0", " ")
    paras = [re.sub(r"\s+", " ", x).strip() for x in body.split("\n")]
    title = html.unescape((re.search(r"<title>([^<]*)</title>", t) or [None, ""])[1]).split(" - ")[0].strip()
    pub = re.search(r'"datePublished":"(\d{4}-\d\d-\d\d)', t) or re.search(r'article:published_time" content="(\d{4}-\d\d-\d\d)', t)
    return (pub.group(1) if pub else ""), title, [p for p in paras if p]


def fetch(minutes=3):
    stop = time.time() + minutes * 60
    index = _load()
    today = date.today().isoformat()
    if index.get("checked") != today:
        t = _get(SITEMAP)
        if t:
            index["checked"] = today
            index["posts"] = sorted({u for u, _ in POST.findall(t)} | set(index.get("posts") or []))
            _save(INDEX, index)
    got = failed = 0
    for url in index.get("posts") or []:
        slug = url.rstrip("/").rsplit("/", 1)[1]
        path = os.path.join(FOLDER, f"{slug}.json")
        if os.path.exists(path) or time.time() > stop:
            continue
        t = _get(url)
        day, title, paras = post_parts(t or "")
        if not paras:
            failed += 1
            continue
        _save(path, {"url": url, "read": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "day": day,
                     "title": title, "paras": paras})
        got += 1
    print(f"veto letters: {got} new" + (f", {failed} not read (tried again next run)" if failed else ""), flush=True)


def _bill(t):
    m = re.search(r"\b(House|Senate)\s+Bill\s+(?:No\.\s*)?(\d+)", t or "")
    if m:
        return f"{m.group(1)[0]}B{int(m.group(2))}"
    m = re.search(r"\b([HS])B\s*0*(\d+)\b", t or "", re.I)
    return f"{m.group(1).upper()}B{int(m.group(2))}" if m else None


def reasons(paras):
    """The letter's paragraphs from after the salutation ("To President Pro Tempore Hester and Speaker Shepherd:") to
    before "Sincerely,"."""
    start = next((i + 1 for i, p in enumerate(paras) if re.match(r"(?:To|Dear) .{0,120}[:,]$", p)), 0)
    out = []
    for p in paras[start:]:
        if re.match(r"(?:Sincerely|Respectfully)\b", p, re.I):
            break
        out.append(p)
    return out


def messages():
    """{(year, "HB1189"): {"text", "url", "kind", "day"}}."""
    out = {}
    for name in sorted(os.listdir(FOLDER)) if os.path.isdir(FOLDER) else []:
        if not name.endswith(".json") or name == "index.json":
            continue
        d = json.load(open(os.path.join(FOLDER, name), encoding="utf-8"))
        body = reasons(d["paras"])
        bill = _bill(d.get("title")) or _bill(" ".join(body[:1])) or _bill(name.replace("-", " "))
        if not bill or not body or not d.get("day"):
            continue
        # (HB 1176 of 2023's post is titled a "Veto Letter"; its text vetoes one line of an appropriation.)
        kind = "line-item" if re.search(r"line[- ]item", d.get("title", "") + name, re.I) or re.search(
            r"my disapproval of Section \d+, Page \d+", body[0]) else "absolute"
        out[(int(d["day"][:4]), bill)] = {"text": L.cut(body), "url": d["url"], "kind": kind, "day": d["day"]}
    return out


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch(minutes=10)
    for (y, b), m in sorted(messages().items()):
        print(y, b, m["kind"], m["day"], len(m["text"]), m["text"][:200].replace("\n", " | "))
