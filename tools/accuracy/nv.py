"""Nevada: the bill's Overview tab on NELIS (states/nv/fetch.py's request, with curl as the download does:
/App/NELIS/REL/<83rd2025>/Bill/FillSelectedBillTab?selectedTab=Overview&billKey=<key>), one request a bill, its "Bill
History" region read as states/nv/convert.py reads it. NELIS wants its own bill key, which only the bill lists give: it's
taken from the download's saved list (data/nv/<year>/list.json; keys never change), else the type's list (one request
a run). robots.txt bars only reports,
exhibits and a few other folders, not these; no crawl delay; the download keeps a second between requests."""
import html, json, re, threading
from datetime import datetime

PACE = 1.0
SITE = "https://www.leg.state.nv.us"
# Lines the converter leaves out of the steps it shows (paperwork, notices, the next session's return).
ROUTINE = re.compile(r"^(?:Prefiled\.|Fiscal Note|From printer|To printer|Exemption effective|Notice of eligibility|"
                     r"Reprinted|Enrolled and delivered to Governor)", re.I)
_LISTS, _LOCK = {}, threading.Lock()


def session_name(year):
    n = 83 + (int(year) - 2025) // 2
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}{year}"


def text(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def day(s):
    s = text(s)
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%A, %B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def keys(session, ctx):
    with _LOCK:
        if session not in _LISTS:
            try:
                _LISTS[session] = {k: v.get("key") for k, v in
                                   (json.load(open(ctx.path(str(session), "list.json"))).get("bills") or {}).items()}
            except (OSError, ValueError):
                _LISTS[session] = {}
        return _LISTS[session]


def listed(session, kind, ctx):
    """A bill the saved list doesn't have yet (prefiled since): its type's list, as the download reads it, once a run."""
    sess, got = session_name(session), {}
    page = ctx.curl(f"{SITE}/App/NELIS/REL/{sess}/HomeBill/BillsTab?Page=1&Filters.DisplayTitles=True"
                    f"&Filters.PageSize=2147483647&SelectedBillTypes={kind}", extra=("--compressed",))
    for m in re.finditer(rf'<a id="([A-Z]+\d+)\*?" href="/App/NELIS/REL/{sess}/Bill/(\d+)/Overview">', page):
        got[m.group(1)] = int(m.group(2))
    with _LOCK:
        _LISTS[session].update(got)
        _LISTS[session][f"listed:{kind}"] = True


def veto_fix():
    try:
        from states.nv.convert import VETO_FIX
        return VETO_FIX
    except Exception:
        return {}


def official(session, num, ctx):
    key = keys(session, ctx).get(num)
    kind = re.match(r"[A-Z]+", num).group(0)
    if not key and not keys(session, ctx).get(f"listed:{kind}"):
        listed(session, kind, ctx)
        key = keys(session, ctx).get(num)
    if not key:
        return None
    sess = session_name(session)
    page = ctx.curl(f"{SITE}/App/NELIS/REL/{sess}/Bill/FillSelectedBillTab?selectedTab=Overview&billKey={key}",
                    extra=("--compressed",))
    if "cf-chl" in page or "<title>Just a moment" in page:
        raise RuntimeError("a Cloudflare challenge page")
    m = re.search(r"<!--\s*#region Bill History\s*-->(.*?)<!--\s*#endregion\s*-->", page, re.S)
    if not m:
        return None
    lines = [[day(d), text(a.replace("\n", " "))] for d, a in
             re.findall(r'data-th="Date">([^<]*)</td>\s*<td class="col" data-th="Action">(.*?)</td>', m.group(1), re.S)]
    lines = [l for l in lines if l[0]]
    # A veto NELIS's records miss, documented in states/nv/convert.py's VETO_FIX (SB 99 of 2025): added as the converter
    # adds it, so a record known to be wrong there isn't reported as our mistake.
    fix = veto_fix().get((int(session), num))
    if fix and not any(re.search(r"\bvetoed\b", w, re.I) for _, w in lines):
        lines.append([fix[0], "Vetoed by the Governor. (" + fix[1] + ")"])
    return {"lines": lines,
            "url": f"{SITE}/App/NELIS/REL/{sess}/Bill/{key}/Overview"}
