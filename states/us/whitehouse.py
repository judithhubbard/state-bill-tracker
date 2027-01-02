"""The President's signings and vetoes from the White House's own statements (2026-12-17, the owner: H.R. 185 of the
119th was vetoed Dec 16, and Congress.gov still showed it "Presented to President" the next day).

The White House posts each one the same day as a statement in "Briefings & Statements": "Congressional Bill H.R. 185
Vetoed", "Congressional Bills H.R. 973, H.R. 1190, ... and H.R. 1155 Signed into Law". Congress's own record (GovInfo's
BILLSTATUS, the Congress.gov API) adds the veto or signature only once the message reaches the House or the enrolled bill
comes back, a day or more later. This reads the statements' titles and dates and keeps them in
data/us/<congress>/whitehouse.json, {"HR185": {"what": "vetoed", "date": "2026-12-16", "url": ..., "title": ...}};
convert.py's white_house() adds the action to a bill whose record doesn't yet show one, said as from the White House, and
drops it once Congress's record has its own.

At the end of a session it signs in batches and the title gives only a count ("President Trump Signed 103 Congressional
Bills Into Law and Issued 3 Vetoes", December 30, 2026): the bills are then read from the statement's own page, one to a
paragraph, those signed first and those vetoed under their own line (batch_of(), 2027-01-02: 178 bills in three such
statements had been passed over, H.R. 2306 of the 119th among them). Such a page often doesn't say which day each was
signed; its entries carry "posted": true, and the day is the statement's.

Sources (whitehouse.gov's robots.txt bars only its search, /*?s=, checked 2026-12-17): the news sitemap
(news-sitemap.xml, about 8 KB, the last two days' posts with titles and times) every run, and the statements' feed
(briefings-statements/feed/, about 400 KB, the last 30) once a day, for any gap. The day is the post's in Washington's
time (a veto posted 11:58 p.m. Dec 16 is Dec 16). Never holds the run back.
"""
import html, json, os, re, time, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

SITE = "https://www.whitehouse.gov"
ET_ZONE = ZoneInfo("America/New_York")
TITLE = re.compile(r"^Congressional (?:Bill|Bills|Joint Resolution|Joint Resolutions)\b(.*?)\b(Signed into Law|Vetoed)\s*$", re.I)
NUM = re.compile(r"(?<![A-Za-z.])(H\.\s?J\.\s?Res\.|S\.\s?J\.\s?Res\.|H\.\s?R\.|S\.)\s?(\d+)", re.I)
READER = 2  # raise it when this file learns a new kind of title: the whole feed is then read again at once
BATCH = re.compile(r"^(?:President\b.*?\b)?(?:Signed|Issued|Vetoed)\b.*?\b(?:Congressional (?:Bills?|Joint Resolutions?)|Veto(?:es)?)\b", re.I)
COUNTS = re.compile(r"\b(\d+)\s+(?:Congressional|Veto)", re.I)
LEAD = re.compile(r"^(H\.\s?J\.\s?Res\.|S\.\s?J\.\s?Res\.|H\.\s?R\.|S\.)\s?(\d+)\b", re.I)
KIND = {"HJRES": "HJRES", "SJRES": "SJRES", "HR": "HR", "S": "S"}


def bills_of(title):
    """("vetoed" or "signed", ["HR185", ...]) for a statement's title, else None."""
    m = TITLE.match(html.unescape(title).strip())
    if not m:
        return None
    nums = [KIND[re.sub(r"[\s.]", "", k).upper()] + n for k, n in NUM.findall(m.group(1))]
    return ("vetoed" if m.group(2).lower() == "vetoed" else "signed"), nums


def batch_of(page):
    """[(bill, "signed" or "vetoed", day or None)] from a batch statement's page: each bill's own paragraph, under the
    line that says what was done ("The President signed into law:", "President Trump issued vetoes for the following
    legislation:"). The day is the one that line names ("On Wednesday, December 30, 2026, the President signed ...")."""
    out, what, day = [], None, None
    for x in re.findall(r"<(?:p|li)(?:\s[^>]*)?>(.*?)</(?:p|li)>", page, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x)).replace("\xa0", " ")).strip()
        m = LEAD.match(t)
        if m and what:
            out.append((KIND[re.sub(r"[\s.]", "", m.group(1)).upper()] + m.group(2), what, day))
        elif t.endswith(":") and re.search(r"\bsigned\b.*\binto law|\bveto(?:es|ed)?\b", t, re.I):
            what = "vetoed" if re.search(r"\bveto", t, re.I) else "signed"
            d = re.search(r"\b([A-Z][a-z]+ \d{1,2}, 20\d\d)", t)
            try:
                day = datetime.strptime(d.group(1), "%B %d, %Y").date().isoformat() if d else None
            except ValueError:
                day = None
    return out


def _day(when):
    return when.astimezone(ET_ZONE).date().isoformat()


def _get(url, agent):
    req = urllib.request.Request(url, headers={"User-Agent": agent})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def posts(agent, feed=False):
    """[(title, url, day)] from the news sitemap, and the feed too when feed is true."""
    out = []
    s = _get(f"{SITE}/news-sitemap.xml", agent)
    for u in re.findall(r"<url>(.*?)</url>", s, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", u)
        t = re.search(r"<news:title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</news:title>", u, re.S)
        d = re.search(r"<news:publication_date>(.*?)</news:publication_date>", u)
        if loc and t and d:
            out.append((t.group(1), loc.group(1).strip(), _day(datetime.fromisoformat(d.group(1).strip()))))
    if feed:
        time.sleep(1)
        s = _get(f"{SITE}/briefings-statements/feed/", agent)
        for it in re.findall(r"<item>(.*?)</item>", s, re.S):
            t = re.search(r"<title>(.*?)</title>", it, re.S)
            loc = re.search(r"<link>(.*?)</link>", it)
            d = re.search(r"<pubDate>(.*?)</pubDate>", it)
            if loc and t and d:
                out.append((t.group(1), loc.group(1).strip(), _day(parsedate_to_datetime(d.group(1).strip()))))
    return out


def message(page):
    """A statement page's veto message -> (signer's line, day, [paragraphs]) or None."""
    ps = [html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\xa0", " ").strip() for x in re.findall(r"<p(?:\s[^>]*)?>(.*?)</p>", page, re.S)]
    i = next((k for k, x in enumerate(ps) if re.fullmatch(r"TO THE (?:HOUSE OF REPRESENTATIVES|SENATE):", x)), None)
    j = next((k for k, x in enumerate(ps) if i is not None and k > i and re.match(r"THE WHITE HOUSE,?$", x)), None)
    if i is None or j is None or j + 1 >= len(ps):
        return None
    body = [x for x in ps[i + 1:j] if x]
    signer = body.pop() if body and body[-1].isupper() else ""
    try:
        day = datetime.strptime(ps[j + 1].rstrip("."), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None
    return signer, day, body


def fetch(folder, agent):
    """Adds new statements to folder/whitehouse.json. Returns how many bills were new."""
    path = os.path.join(folder, "whitehouse.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    meta = have.pop("_read", {})
    today = datetime.now(timezone.utc).date().isoformat()
    read = f"{today} {READER}"
    feed = meta.get("feed") != read
    # Statements that look like a signing or veto and couldn't be read, {address: {"title", "day"}}, until they can be:
    # test/data_check.py's check_desk() fails on a new one, so it isn't only a line in the download's log (2027-01-02).
    unread = meta.setdefault("unread", {})
    new = 0
    for title, url, day in posts(agent, feed):
        got = bills_of(title)
        name = html.unescape(title).strip()
        if not got and BATCH.match(name):
            if url in meta.get("batches", []):
                continue
            try:
                time.sleep(1)
                rows = batch_of(_get(url, agent))
            except Exception as x:  # noqa: BLE001
                print(f"White House statements: {name!r} not read ({type(x).__name__})")
                unread[url] = {"title": name, "day": day}
                continue
            said = sum(int(c) for c in COUNTS.findall(name))
            if len(rows) != said or not rows:
                print(f"White House statements: LOOK: {name!r} gave {len(rows)} bills")
                unread[url] = {"title": name, "day": day}
            else:
                unread.pop(url, None)
            for n, what, on in rows:
                new += n not in have
                have[n] = {"what": what, "date": on or day, "url": url, "title": name, "batch": True}
                if not on:
                    have[n]["posted"] = True
            if rows and len(rows) == said:
                meta.setdefault("batches", []).append(url)
            continue
        if not got:
            if re.search(r"\b(?:signed|veto)", name, re.I) and re.search(r"\b(?:bills?|resolutions?|into law)\b", name, re.I):
                print(f"White House statements: LOOK: {name!r} may be a signing or veto, not read")
                unread[url] = {"title": name, "day": day}
            continue
        unread.pop(url, None)
        what, nums = got
        for n in nums:
            if n not in have:
                new += 1
            have[n] = {"what": what, "date": day, "url": url, "title": html.unescape(title).strip()}
    if feed:
        meta["feed"] = read
    # Each veto's statement page, once: it is the veto message itself ("TO THE HOUSE OF REPRESENTATIVES: ..."), read by
    # convert.py's veto_message() until the House prints it as a document.
    for n, e in have.items():
        page = os.path.join(folder, "whitehouse", f"{n}.html")
        if e.get("what") != "vetoed" or e.get("batch") or os.path.exists(page):  # (a batch's messages are PDFs)
            continue
        try:
            time.sleep(1)
            s = _get(e["url"], agent)
        except Exception as x:  # noqa: BLE001
            print(f"White House statements: {n}'s page not read ({type(x).__name__})")
            continue
        if re.search(r"TO THE (?:HOUSE OF REPRESENTATIVES|SENATE):", s):
            os.makedirs(os.path.dirname(page), exist_ok=True)
            open(page, "w").write(s)
    os.makedirs(folder, exist_ok=True)
    have["_read"] = meta
    tmp = path + ".tmp"
    json.dump(have, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, path)
    print(f"White House statements: {len(have) - 1} bills signed or vetoed on record, {new} new")
    return new


if __name__ == "__main__":
    for t in ["Congressional Bill H.R. 185 Vetoed", "Congressional Bills H.R. 973, H.R. 1190, H.R. 2478, H.R. 5235, H.R. 9496, and H.R. 1155 Signed into Law",
              "Congressional Bill S. 1520 Signed into Law", "Congressional Joint Resolution H.J.Res. 61 Signed into Law", "Presidential Message on Hanukkah"]:
        print(t, "->", bills_of(t))
