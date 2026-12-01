#!/usr/bin/env python3
"""Virginia's budget amendments (2026-12-01, the owner: notes/budget-and-bills.md's recommendation 4), from the
Legislative Information System's State Budget site, budget.lis.virginia.gov (the Division of Legislative Automated
Systems; no robots.txt: /robots.txt answers its 404 page). Saved as data/va/<session>1/BUDGET_AMENDMENTS.json:

  {"index": {"HB30/Introduced/MR": session type, ...}, "fetched": {list: day}, "lists": {list: [row, ...]},
   "texts": {"<list>/<item>/<number>": the amendment's text}}

A list is one budget bill's amendments at one stage: "MR" members' requests (filed by the deadline in mid-January,
public about a week later), "CA" the money committee's amendments (its budget, reported about the fourth Sunday of a
46-day session and the sixth of a 60-day one), "FR"/"FA" floor requests and the floor's, "CR" the conference report.
A row: {patron, item, num, title, fy1, fy2} as the list shows it (the patron is the member's last name, as the House's
and Senate's lists group them; committee lists have none). The text (what it changes, and the "Explanation") is read
in batches through the site's own report page (the "Create a Report" button: a short address from
webservice.aspx/MakeMiniUrl, then /amendmentreport/<short>), about 12 amendments a request, and kept: a member's request
can't be changed once it's public ("No changes can be made to member requests after they are made publicly
available", the House Appropriations Committee's budget process page).

The site's web service (BudgetPortalWebService, linked from /developers) answers the bills but returns empty amendment
lists (checked 2026-12-01), so the pages are read. Gentle: two seconds between requests; while a session runs, each
list once a day; a finished session once.

Usage: python3 states/va/budget.py [session ...]   (fetch.py runs it for the current and next sessions)
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.va import profile as P

SITE = "https://budget.lis.virginia.gov"
UA = "statebilltracker.org data fetch"
# The stages read: members' requests, each money committee's budget, the floor's, the conference report.
KINDS = ("MR", "CA", "FA", "CR")
PAUSE = 2
MAX_URL = 190


def _get(url, data=None, kind=None):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **({"Content-Type": kind} if kind else {})})
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read().decode("utf-8", "replace")
            time.sleep(PAUSE)
            return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                time.sleep(PAUSE)
                return None
            print(f"  retry {attempt + 1}: {url}: {e}", file=sys.stderr)
        except Exception as e:
            print(f"  retry {attempt + 1}: {url}: {e}", file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def path(session):
    return os.path.join(P.DATA, f"{session}1", "BUDGET_AMENDMENTS.json")


def load(session):
    try:
        return json.load(open(path(session)))
    except (OSError, ValueError):
        return {"index": {}, "fetched": {}, "lists": {}, "texts": {}}


def index(session):
    """The amendment lists of a year's sessions: {"HB30/Introduced/MR": 1, ...} (1 the regular session; a special
    session's are kept only for the regular session's budget bills: 2026's conference report on HB 30 came in Special
    Session I)."""
    out = {}
    for t in (1, 2):
        page = _get(f"{SITE}/amendments/{session}/{t}/")
        if not page:
            continue
        for b, v, k in re.findall(rf"href='/amendments/{session}/{t}/([HS]B\d+)/(\w+)/(\w+)/'", page):
            if k in KINDS and (t == 1 or any(x.startswith(b + "/") for x in out)):
                out.setdefault(f"{b}/{v}/{k}", t)
    return out


ROW = re.compile(r"<td class=\"td-name\" colspan=\"6\"><input[^>]*>([^<]*)</td>|<td class=\"child\"><a class='anchor' "
                 r"href=\"([^\"]*)\">([^<]*)</a></td>\s*<td class=\"num\"><a[^>]*>([^<]*)</a></td>\s*<td "
                 r"class=\"td-description\">(.*?)</td>\s*<td class=\"right td-fysmall\">([^<]*)</td>\s*<td "
                 r"class=\"right td-fysmall\">([^<]*)</td>", re.S)


def read_list(page):
    rows, patron = [], None
    for m in ROW.finditer(page):
        if m[1] is not None:
            patron = html.unescape(m[1]).strip()
            continue
        rows.append({"patron": patron, "item": html.unescape(m[3]).strip(), "num": html.unescape(m[4]).strip().lstrip("#"),
                     "title": re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m[5]))).strip(),
                     "fy1": m[6].strip(), "fy2": m[7].strip()})
    return rows


def plain(h):
    h = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", h)
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return "\n".join(x for x in (re.sub(r"[ \t\xa0]+", " ", l).strip() for l in t.split("\n")) if x)


def read_report(page):
    """An /amendmentreport/ page's amendments: {"<item>/<number>": text} (each starts "Chief Patron: ..." or with its
    title, and ends with its explanation)."""
    t = plain(page)
    i = t.find("Report for:")
    lines = (t[i:] if i >= 0 else t).split("\n")[1:]
    # Each amendment: its patrons ("Chief Patron: ..."), its title, then "Item 124 #36h" twice; its text runs to the
    # next one's first line. The page's sidebar ("Session") follows the last.
    heads = []
    for j in range(1, len(lines) - 1):
        m = re.fullmatch(r"Item ([\w.-]+) #(\w+)", lines[j])
        if m and lines[j + 1] == lines[j] and not re.fullmatch(r"Item [\w.-]+ #\w+", lines[j - 1]):
            s = j - 1
            while s > 0 and re.match(r"(Chief |Co-)?Patrons?\b", lines[s - 1]):
                s -= 1
            heads.append((s, f"{m[1]}/{m[2]}"))
    out = {}
    for k, (s, key) in enumerate(heads):
        body = lines[s:heads[k + 1][0] if k + 1 < len(heads) else len(lines)]
        if "Session" in body:
            body = body[:body.index("Session")]
        out[key] = "\n".join(body).strip()
    return out


def texts(lst, rows, have, stop=None):
    """Read the texts of a list's amendments not in `have`, a batch at a time, through the site's report page (until
    `stop`, a time.time(); the rest wait for the next run)."""
    want = [r for r in rows if f"{lst}/{r['item']}/{r['num']}" not in have]
    got = 0
    base = f"{SITE}/amendmentreport/{SESSION_PATH[lst]}/{lst}/"
    ids = lambda part: ",".join(f"{x['item']}|{x['num']}" for x in part)
    batches, part = [], []
    for r in want:
        # (The short address is made only for addresses up to about 195 characters, and the server refuses longer
        # ones: about 12 amendments a request. One it won't shorten is split in two.)
        if part and len(base + ids(part + [r]) + "/") > MAX_URL:
            batches.append(part)
            part = []
        part.append(r)
    if part:
        batches.append(part)
    while batches:
        if stop and time.time() > stop:
            break
        part = batches.pop(0)
        long = base + ids(part) + "/"
        try:
            short = json.loads(_get(f"{SITE}/webservice.aspx/MakeMiniUrl", json.dumps({"_url": long}).encode(),
                                    "application/json; charset=utf-8"))["d"]
            if "|" in short:
                if len(part) > 1:
                    batches[:0] = [part[:len(part) // 2], part[len(part) // 2:]]
                else:
                    print(f"  no short address for {long}", file=sys.stderr)
                continue
            page = _get(short if short.startswith("http") else SITE + short)
        except (RuntimeError, ValueError, KeyError) as e:
            # (A report the server fails on: its amendments wait for the next run.)
            print(f"  {e}", file=sys.stderr)
            continue
        found = read_report(page or "")
        for r in part:
            k = f"{r['item']}/{r['num']}"
            if k in found:
                have[f"{lst}/{k}"] = found[k]
                got += 1
    return got


SESSION_PATH = {}


def main(session, today=None, minutes=10):
    """Read a session's lists (each once a day while the session runs; a finished session's until every text is in)
    and the texts of amendments not read yet, for up to `minutes` (the rest wait for the next run)."""
    today = today or datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    now = P.session_of(int(today[:4]))
    stop = time.time() + minutes * 60
    d = load(session)
    if d["lists"] and d.get("complete"):
        return d
    idx = index(session)
    if not idx:
        print(f"budget amendments {session}: none published yet")
        return d
    d["index"] = idx
    # Members' requests first, then the committees', the conference report's and the floor's.
    for lst, t in sorted(idx.items(), key=lambda x: KINDS.index(x[0].rsplit("/", 1)[1])):
        SESSION_PATH[lst] = f"{session}/{t}"
        if time.time() > stop:
            break
        # (A list read after July 1 of its year, when the budget is long settled, isn't read again.)
        settled = d["fetched"].get(lst, "") >= f"{session}-07-01"
        if (d["fetched"].get(lst) != today and not settled) or lst not in d["lists"]:
            rows = read_list(_get(f"{SITE}/amendments/{session}/{t}/{lst}/") or "")
            if rows or lst not in d["lists"]:
                d["lists"][lst] = rows
            d["fetched"][lst] = today
        n = texts(lst, d["lists"][lst], d["texts"], stop)
        print(f"budget amendments {session} {lst}: {len(d['lists'][lst])} listed, {n} texts read")
        _save(session, d)
    # A finished or settled session whose every listed amendment has its text: not read again.
    d["complete"] = (session < now or today >= f"{session}-07-01") and all(f"{l}/{r['item']}/{r['num']}" in d["texts"] for l, rs in d["lists"].items() for r in rs)
    _save(session, d)
    return d


def _save(session, d):
    p = path(session)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p + ".tmp", "w"), ensure_ascii=False)
    os.replace(p + ".tmp", p)


if __name__ == "__main__":
    for s in map(int, sys.argv[1:]):
        main(s, minutes=600)
