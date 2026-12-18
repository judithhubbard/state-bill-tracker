#!/usr/bin/env python3
"""Each committee's address for written testimony, from the committee's own page on the Legislature's site, for the
states whose agendas (LegiScan's calendars) carry no notice text: Vermont and Rhode Island (2026-12-03, the owner: "yes";
notes/testimony-systems.md). The bill panel's "Or email the committee" row drafts a message to it (profile.js's testify).

- Vermont: legislature.vermont.gov's menu lists the House and Senate committees (/committee/detail/<year>/<id>); each
  page names its Committee Assistant with a mailto: link ("Nate.Biscotti@vtleg.gov"). The Legislature's "Information for
  Witnesses" sheet: send written comments to the Committee Assistant as a PDF at least 24 hours ahead; they are posted
  on the committee's page. robots.txt: Crawl-delay 30 (one page every 31 s).
- Rhode Island: www.rilegislature.gov/Pages/CommitteeListView.aspx lists the committees (CommitteeMembers.aspx for the
  House, SenateCommitteeMembers.aspx for the Senate); each page's "Clerk: ... | Email: HouseJudiciary@rilegislature.gov"
  (the Senate's committees share slegislation@rilegislature.gov). The General Assembly's "Important information on
  written testimony" (SiteAssets/WrittenTestimony.pdf): send it to the committee's address with your name, the bill and
  your viewpoint; it is posted on the website. robots.txt bars only testimony and agenda PDFs. One page every 5 s.

Each committee's page is read once a week (only on GitHub), within --minutes; a page that fails keeps the last address,
and the first refusal (403, 429) stops the run. Into data/<st>/committee_emails.json: {"H": {name: [address, read day]},
"S": {...}}. match() puts {"email"} on the agenda entries of convert.py's agendas().

Usage: python3 states/committee_emails.py vt|ri [--minutes 8]
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
SITES = {
    "vt": {"list": "https://legislature.vermont.gov/", "base": "https://legislature.vermont.gov", "delay": 31,
           "domain": r"@(?:vtleg\.gov|leg\.state\.vt\.us)$"},
    "ri": {"list": "https://www.rilegislature.gov/Pages/CommitteeListView.aspx", "base": "https://www.rilegislature.gov", "delay": 5,
           "domain": r"@rilegislature\.gov$"},
}
EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"


def path(st):
    return os.path.join(HERE, "data", st, "committee_emails.json")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def committees(st, page):
    """[(house, name, url)] from the list page."""
    out = []
    if st == "vt":
        # The menu: "House Committees" ... "Senate Committees" ... "Committee Types". Panels (ethics, harassment) hear no bills.
        h = page.find("<h4>House Committees</h4>"); s = page.find("<h4>Senate Committees</h4>", h); e = page.find("<h4>", s + 10)
        for house, part in (("H", page[h:s]), ("S", page[s:e])):
            for u, name in re.findall(r'href="(/committee/detail/\d{4}/\d+)">([^<]+)</a>', part):
                name = html.unescape(name).strip()
                if not re.search(r"\b(?:Panel|Ethics)\b", name):
                    out.append((house, name, SITES[st]["base"] + u))
    else:
        for u, name in re.findall(r'href="(/Pages/(?:Senate)?CommitteeMembers\.aspx\?[^"]+)">([^<]+)', page):
            house = "S" if u.startswith("/Pages/Senate") else "H"
            out.append((house, html.unescape(name).strip(), SITES[st]["base"] + html.unescape(u).replace(" ", "%20")))
    return out


def address(st, page):
    """The committee's address on its page, or None."""
    if st == "vt":
        m = re.search(r'href="mailto:(' + EMAIL + r')"[^>]*>\s*<strong>[^<]*</strong>\s*<em>\s*,\s*Committee Assistant', page, re.I)
    else:
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
        m = re.search(r"Clerk:.{0,120}?Email:\s*(" + EMAIL + ")", html.unescape(text))
    # (Only the Legislature's own domain: House Small Business's page printed "@rillegislature.gov" on 2026-12-03, a
    # typo that would bounce; such a committee gets no row until the page is fixed.)
    return m.group(1) if m and re.search(SITES[st]["domain"], m.group(1), re.I) else None


def main(st, minutes):
    site = SITES[st]
    try:
        have = json.load(open(path(st)))
    except (OSError, ValueError):
        have = {}
    stop, today = time.time() + minutes * 60, date.today()
    # (Vermont's job runs its readers one after another, each its own process: the crawl delay counts from the start.)
    if st == "vt":
        time.sleep(site["delay"])
    try:
        listed = committees(st, get(site["list"]))
    except Exception as e:
        print(f"committee emails ({st}): the list failed ({e}); kept the last copy")
        return
    if not listed:
        print(f"committee emails ({st}): no committees on the list page; kept the last copy")
        return
    got = 0
    for house, name, url in listed:
        old = (have.get(house) or {}).get(name)
        if old and old[1] > (today - timedelta(days=7)).isoformat():
            continue
        if time.time() + site["delay"] > stop:
            break
        time.sleep(site["delay"])
        try:
            a = address(st, get(url))
        except urllib.error.HTTPError as e:
            print(f"committee emails ({st}): {url}: {e}; stopped, kept what was read")
            if e.code in (401, 403, 429):
                break
            continue
        except Exception as e:
            print(f"committee emails ({st}): {url}: {e}")
            continue
        if a:
            have.setdefault(house, {})[name] = [a, today.isoformat()]
            got += 1
        else:
            (have.get(house) or {}).pop(name, None)
            print(f"committee emails ({st}): no address of the Legislature's on {house} {name}'s page")
    # (Committees no longer listed go: a new session's committees replace the last.)
    names = {(h, n) for h, n, _ in listed}
    for h in list(have):
        have[h] = {n: v for n, v in have[h].items() if (h, n) in names}
    os.makedirs(os.path.dirname(path(st)), exist_ok=True)
    with open(path(st) + ".tmp", "w") as f:
        json.dump(have, f, indent=1, sort_keys=True)
    os.replace(path(st) + ".tmp", path(st))
    print(f"committee emails ({st}): {got} read, {sum(len(v) for v in have.values())} kept")


def key(name):
    n = html.unescape(name).lower().replace("&", " and ")
    n = re.sub(r"^(?:house|senate|assembly)\s+", "", n.strip())
    return [w for w in re.findall(r"[a-z]+", n) if w not in ("and", "committee", "on", "the", "of")]


def lookup(st, house_name):
    """The address for an agenda's committee ("House Judiciary", LegiScan's "Senate Artificial Intelligence & Emerging
    Technol", "House Innovation, Internet, & Technology" for the page's "Innovation and Technology"), or None."""
    try:
        have = json.load(open(path(st)))
    except (OSError, ValueError):
        return None
    m = re.match(r"(House|Senate)\s+", house_name or "")
    if not m:
        return None
    rows = (have.get(m.group(1)[0]) or {}).items()
    want = key(house_name)
    rows = [(n, v) for n, v in rows if re.search(SITES[st]["domain"], v[0], re.I)]
    exact = [v[0] for n, v in rows if key(n) == want]
    if exact:
        return exact[0]
    # (A name LegiScan cut short, or one with a word more: one committee only.)
    j = " ".join(want)
    near = [v[0] for n, v in rows if " ".join(key(n)).startswith(j) or set(key(n)) <= set(want)]
    return near[0] if len(near) == 1 else None


def match(st, out):
    """Adds {"email": address} to each committee meeting's entry in agendas()'s {bill: [[name, when, ...], ...]}."""
    cache = {}
    for entries in out.values():
        for e in entries:
            if len(e) > 2 and not isinstance(e[2], dict):
                continue
            if e[0] not in cache:
                cache[e[0]] = lookup(st, e[0])
            if cache[e[0]]:
                if e and isinstance(e[-1], dict):
                    e[-1].setdefault("email", cache[e[0]])
                else:
                    e.append({"email": cache[e[0]]})
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    mins = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 8
    for st in [a for a in args if a in SITES]:
        main(st, mins)
