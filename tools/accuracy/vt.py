"""Vermont: the Legislature's own API (states/vt/fetch_api.py's server and key, VT_API_KEY or ~/.vt_api_key, sent as
"Authorization: Bearer", never printed).

bulk(): one request, the same bill/list?Biennium=<second year> every download run makes (about 1 MB): each bill's last
recorded action and its day, which houses passed it, a veto, its Act number. So every bill is compared, at the cost of
one request. official() (bill/id, one request) is the fallback: the bill's whole history."""
import json, re

PACE = 2.0
API = "https://legislature.vermont.gov/api/v1"
ROUTINE = re.compile(r"^Read first time and referred|^Rep\. .* added as|^Senator .* added as", re.I)


def headers(ctx):
    k = ctx.key("VT_API_KEY", "~/.vt_api_key")
    if not k:
        raise RuntimeError("no Vermont API key (VT_API_KEY)")
    return {"Authorization": f"Bearer {k}", "Accept": "application/json"}


def biennium(session):
    return str(int(session) + 1)  # 2025-26 is "2026"


def mdy(s):
    try:
        m, d, y = (int(x) for x in (s or "").split("/"))
        return f"{y:04d}-{m:02d}-{d:02d}"
    except ValueError:
        return ""


def ours(number):
    """"H.141" -> "H141"."""
    return (number or "").replace(".", "").replace(" ", "").upper()


def stage_of(b):
    if b.get("ActNo"):
        return 5
    if (b.get("Vetoed") or "").lower().startswith("y"):
        return 6
    p = b.get("Passed") or ""
    return 3 if p == "Both" else 2 if p in ("House", "Senate") else 0


def flat(answer):
    out = []
    for g in answer.get("bills") or []:
        out.extend(g if isinstance(g, list) else [g])
    return [b for b in out if isinstance(b, dict) and b.get("BillNumber")]


def from_list(b):
    last = b.get("LastRecordedAction") or {}
    return {"last": mdy(last.get("StatusDate")), "words": re.sub(r"[\[\]]", "", last.get("MostRecentStatus") or ""),
            "stage": stage_of(b),
            "url": f"https://legislature.vermont.gov/bill/status/{b.get('Biennium')}/{b.get('BillNumber')}"}


def bulk(session, ctx):
    d = json.loads(ctx.get(f"{API}/bill/list?Biennium={biennium(session)}", headers=headers(ctx), timeout=120))
    return {ours(b["BillNumber"]): from_list(b) for b in flat(d) if re.match(r"[HS]\.\d+$", b["BillNumber"])}


def official(session, num, ctx):
    m = re.match(r"([HS])(\d+)$", num)
    if not m:
        return None
    try:
        d = json.loads(ctx.get(f"{API}/bill/id?Biennium={biennium(session)}&billId={m.group(1)}.{m.group(2)}",
                               headers=headers(ctx)))
    except Exception as e:
        if getattr(e, "code", None) in (400, 404):
            return None
        raise
    bills = flat(d)
    return from_list(bills[0]) if bills else None
