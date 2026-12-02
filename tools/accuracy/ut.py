"""Utah: the Legislature's developer API (states/ut/fetch.py's server, glen.le.utah.gov; UTAH_API_TOKEN or
~/.utah_api_token, the last part of each address, so no address or error text carrying it is ever reported), one request
a bill: bills/<2026GS>/<HB0001>/<token> (its actionHistoryList with vote tallies; lastAction). Not le.utah.gov (its
10-second crawl delay is the download's, for member votes). recent(): one request, the session's bill list with each
bill's updatetime (the download's own change list)."""
import re

PACE = 2.0  # (the download: about a second apart)
API = "https://glen.le.utah.gov"
# Lines states/ut/convert.py keeps as paperwork, or staff steps that aren't the bill's progress.
ROUTINE = re.compile(r"Bill Numbered|Publicly Distributed|fiscal analysis|LFA/|Fiscal Note|to Printing|"
                     r"Received from (?:House|Senate)|Enrolling|Draft of Enrolled|Enrolled Bill Returned|"
                     r"Received from Legislative Research|Legislative Research and General Counsel|"
                     r"Bill Received from|Sent to (?:House|Senate)$|Clerk of the|Secretary of the Senate", re.I)


def code(num):
    m = re.match(r"([A-Z]+)(\d+)$", num)
    return f"{m.group(1)}{int(m.group(2)):04d}" if m else None


def call(ctx, route):
    tok = ctx.key("UTAH_API_TOKEN", "~/.utah_api_token")
    if not tok:
        raise RuntimeError("no UTAH_API_TOKEN")
    import urllib.error
    try:
        return ctx.json(f"{API}/{route}/{tok}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise RuntimeError(f"{route}: HTTP {e.code}") from None
    except Exception as e:  # never pass on text that might quote the address
        raise RuntimeError(f"{route}: {type(e).__name__}") from None


def day(s):
    s = (s or "").strip()
    m = re.match(r"(\d+)/(\d+)/(\d{4})", s)
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else s[:10]


def official(session, num, ctx):
    c = code(num)
    if not c:
        return None
    b = call(ctx, f"bills/{int(session)}GS/{c}")
    if not isinstance(b, dict) or not b.get("billNumber"):
        return None
    lines = []
    for a in b.get("actionHistoryList") or []:
        w = a.get("description") or ""
        if a.get("voteStr"):
            w += f" ({a['voteStr']})"
        lines.append([day(a.get("actionDate")), w])
    if not lines and b.get("lastAction"):
        lines = [[day(b.get("lastActionDate")), b["lastAction"]]]
    return {"lines": lines, "url": f"https://le.utah.gov/~{int(session)}/bills/static/{c}.html"}


def recent(session, ctx, since):
    listing = call(ctx, f"bills/{int(session)}GS/billlist")
    if isinstance(listing, dict):
        listing = listing.get("bills")
    out = []
    for b in listing or []:
        if day(b.get("updatetime")) >= since:
            m = re.match(r"([A-Z]+)0*(\d+)$", b.get("number") or "")
            if m:
                out.append(m.group(1) + m.group(2))
    return out
