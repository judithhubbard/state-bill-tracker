"""South Dakota: the Legislature's JSON API (states/sd/fetch.py's server, sdlegislature.gov/api/, no key; robots.txt bars
only /pdfviewer and logos), one request a bill: Bills/ActionLog/<BillId> (the bill's own action log, as the site's bill
page reads it; the download reads every bill's at once, Bills/BillStatus/<session id>). The bill ids come from the
download's saved list (data/sd/<year>/bills.json), else one request for the session's list (Bills/Session/<id>), and
the session id from data/sd/sessions.json, else one request (Sessions). recent(): from the bills' own action logs is
too costly per bill, so none (the sample takes bills our record shows moving)."""
import json, os, re

PACE = 2.0  # (the download: a second apart)
API = "https://sdlegislature.gov/api/"
ROUTINE = re.compile(r"^Scheduled for hearing|^Motion to amend|^Deferred to|hearing (?:canceled|cancelled)", re.I)
_ids, _sessions = {}, {}


def sessions(ctx):
    if not _sessions:
        try:
            _sessions.update({int(k): int(v) for k, v in json.load(open(ctx.path("sessions.json"))).items()})
        except (OSError, ValueError):
            pass
        if not _sessions:
            for s in ctx.json(API + "Sessions", headers={"Accept": "application/json"}) or []:
                y = str(s.get("Year") or "")
                if y.isdigit() and not s.get("SpecialSession"):
                    _sessions[int(y)] = int(s["SessionId"])
    return _sessions


def bill_ids(session, ctx):
    if session not in _ids:
        rows = None
        try:
            rows = json.load(open(ctx.path(str(session), "bills.json")))
        except (OSError, ValueError):
            pass
        if not rows:
            sid = sessions(ctx).get(int(session))
            rows = ctx.json(API + f"Bills/Session/{sid}", headers={"Accept": "application/json"}) if sid else []
        _ids[session] = {f"{b['BillType']}{b['BillNumberOnly']}": b["BillId"] for b in rows or []}
    return _ids[session]


def official(session, num, ctx):
    bid = bill_ids(session, ctx).get(num)
    if not bid:
        return None
    log = ctx.json(API + f"Bills/ActionLog/{bid}", headers={"Accept": "application/json"})
    lines = []
    for a in log or []:
        words = a.get("StatusText") or a.get("Description") or ""
        comm = (a.get("AssignedCommittee") or {}).get("FullName") if isinstance(a.get("AssignedCommittee"), dict) else ""
        if comm and words.rstrip().endswith(" to"):
            words += " " + comm
        v = a.get("Vote")
        if isinstance(v, dict) and v.get("Yeas") is not None:
            words += f" ({v['Yeas']}-{v.get('Nays', 0)})"
        lines.append([(a.get("ActionDate") or "")[:10], words])
    return {"lines": lines, "url": f"https://sdlegislature.gov/Session/Bill/{bid}"}
