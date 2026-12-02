"""Indiana: the General Assembly's API (states/in/fetch.py's server, api.iga.in.gov; the key in the x-api-key header,
INDIANA_API_KEY or ~/.indiana_api_key, a User-Agent starting "iga-api-client-" as the API asks), one request a bill:
/<year>/bills/<hb1001>/actions (the download reads every action of the session at once, /<year>/bill-actions).
recent(): one request, the session's actions since that day (/<year>/bill-actions?minDate=...)."""
import re

PACE = 1.2  # (the download: 0.6 seconds apart)
API = "https://api.iga.in.gov"
AGENT = "iga-api-client-statebilltracker (statebilltracker.org; contact via github.com/judithhubbard)"
# Authors, sponsors and paperwork that states/in/convert.py doesn't show as steps.
ROUTINE = re.compile(r"^(?:Co)?authored by|^(?:First |Second |Third )?(?:Co-?)?[Ss]ponsor|^(?:Senate|House) (?:co)?sponsor|"
                     r"added as (?:co)?(?:author|sponsor)|removed as (?:co)?(?:author|sponsor)|"
                     r"^Representative .* added|^Senator .* added|motion .* (?:filed|prevailed)$|"
                     r"^Amendment #\d+ \(.*\) (?:prevailed|failed|withdrawn|ruled out)|^Rules suspended|"
                     r"^Returned to the (?:House|Senate)|conference committee report \d+ filed|"
                     r"^Signed by the (?:President|Speaker)|Pro Tempore|^Advisors|^Conferees", re.I)


def headers(ctx):
    k = ctx.key("INDIANA_API_KEY", "~/.indiana_api_key")
    if not k:
        raise RuntimeError("no INDIANA_API_KEY")
    return {"x-api-key": k, "User-Agent": AGENT, "Accept": "application/json"}


def call(ctx, path):
    import urllib.error
    try:
        return ctx.json(API + path, headers=headers(ctx))
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):  # 403 "does not exist" is this API's not-found
            return None
        raise RuntimeError(f"{path}: HTTP {e.code}") from None


def official(session, num, ctx):
    m = re.match(r"(HB|SB|HJ|SJ)(\d+)$", num)
    if not m:
        return None
    d = call(ctx, f"/{int(session)}/bills/{m.group(1).lower()}{int(m.group(2)):04d}/actions")
    items = (d or {}).get("items")
    if not items:
        return None
    lines = [[(a.get("date") or "")[:10], a.get("description") or ""]
             for a in sorted(items, key=lambda a: ((a.get("date") or "")[:10], int(a.get("sequence") or 0)))]
    return {"lines": lines, "url": f"https://iga.in.gov/legislative/{int(session)}/bills/"
                                   f"{'house' if m.group(1)[0] == 'H' else 'senate'}/{int(m.group(2))}"}


def recent(session, ctx, since):
    d = call(ctx, f"/{int(session)}/bill-actions?minDate={since}")
    out = []
    for a in (d or {}).get("items") or []:
        m = re.match(r"(HB|SB|HJ|SJ)0*(\d+)$", ((a.get("billName") or {}).get("billName") or ""))
        if m and m.group(1) + m.group(2) not in out:
            out.append(m.group(1) + m.group(2))
    return out
