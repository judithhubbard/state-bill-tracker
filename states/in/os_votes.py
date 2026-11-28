#!/usr/bin/env python3
"""Indiana's floor votes member by member, from Open States' bulk files (2026-11-28).

The General Assembly's API (states/in/fetch.py) gives each roll call's tally only: its PDF link redirects to iga.in.gov,
which answers automated requests with the website's script page, not the PDF (the journals' PDFs the same). Open States
reads those PDFs; its public-domain bulk JSON files carry each vote's members, and each vote's source is the roll call's
own PDF ("https://iga.in.gov/pdf-documents/124/2025/house/bills/HB1001/rollcalls/HB1001.402_S.pdf"), so a vote joins
our roll call exactly: bill, roll-call number and the house that voted ("HB1001.402_S"; the action reads "Roll Call 402").

The bulk files cost no API requests (Open States' free API allows 250 a day, already shared by Arizona, Hawaii, Iowa
and the daily cross-check). Their names are listed at open.pluralpolicy.com/data/session-json/, which needs the owner's
login (states/openstates_bulk.py); they go in states/in/bulk.json by session year: {"2025": "IN_2025_json_<id>.zip"}.
A live session's file is rebuilt with a new name: put the new name in bulk.json and it's read again.

Writes data/in/<year>/os_votes.json: {"bulk": file name, "done": day, "votes": {"HB1001.402_S": {"yes": n, "no": n,
"names": {"no": [...], "excused": [...], "not voting": [...], "yes": [...]}}}}, read by states/in/convert.py.
Usage: python3 states/in/os_votes.py
"""
import io, json, os, re, sys, zipfile
from datetime import date

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
from states import openstates_bulk as B  # noqa: E402

SOURCE = re.compile(r"/rollcalls/([A-Z]+\d+)\.(\d+)_([HS])\.pdf", re.I)


def votes_of(bills):
    """{"HB1079|H|2025-02-20|76|11": {"yes", "no", "names"}}. The bulk files carry no source links (only the API's records
    do), so a vote is joined by bill, house, day and tally (2026-11-28: joining by the roll-call PDF found none). Two votes
    alike in all of these are left out (None): which is which can't be told."""
    out = {}
    for b in bills:
        bill = re.sub(r"\s+", "", b.get("identifier") or "").upper()
        for v in b.get("votes") or []:
            h = {"lower": "H", "upper": "S"}.get(v.get("organization__classification") or "")
            day = (v.get("start_date") or "")[:10]
            counts = {(c.get("option") or "").lower(): int(c.get("value") or 0) for c in v.get("counts") or []}
            if not (bill and h and day):
                continue
            key = f"{bill}|{h}|{day}|{counts.get('yes', 0)}|{counts.get('no', 0)}"
            names = {}
            for x in v.get("votes") or []:
                names.setdefault((x.get("option") or "").lower(), []).append(x.get("voter_name") or "")
            out[key] = None if key in out else {"yes": counts.get("yes", 0), "no": counts.get("no", 0), "names": names}
    return {k: v for k, v in out.items() if v}


def main():
    files = B.load(os.path.join(ROOT, "states", "in", "bulk.json"), {})
    if not files:
        print("Indiana: no Open States bulk files named in states/in/bulk.json; members' votes not read", flush=True)
        return
    for year, name in sorted(files.items()):
        path = os.path.join(ROOT, "data", "in", year, "os_votes.json")
        if (B.load(path, {}) or {}).get("bulk") == name and (B.load(path, {}) or {}).get("join") == "day":
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(B.fetch(name)))
            bills = json.loads(z.read(next(n for n in z.namelist() if n.endswith("_bills.json"))))
        except Exception as e:
            print(f"Indiana {year}: {name} unreadable ({type(e).__name__}: {e}); tried again next run", flush=True)
            continue
        got = votes_of(bills)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        B.save({"bulk": name, "join": "day", "done": date.today().isoformat(), "votes": got}, path)
        print(f"Indiana {year}: {len(got)} roll calls with members' votes from {name}", flush=True)


if __name__ == "__main__":
    main()
