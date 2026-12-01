"""Light history for New York (states/light.py, states/LIGHT.md): the 2015-16 session, the one before the full sessions
(which start with 2017, data/bills_2017.json.gz). From the Senate's OpenLegislation API, the same bulk list
fetch_bills.py reads for the current session (/api/3/bills/2015?full=true, 100 bills a request, a second apart: about 270
requests, 26,612 records with resolutions, about 2 GB with the bills' full text, which the API's list can't leave out).
Each page is slimmed at once (fetch_bills.slim(), so the converter reads it as it reads 2017) and kept in the scratch
folder, so a run that stops resumes (LIGHT_KEEP). The converter (states/ny/convert.py's load_session()) decides stages,
chapters, vetoes, committees and topics exactly as for the full sessions.

"What it does": the record's summary is the API's own summary, as on the full sessions' pages; where it has none, the
Senate sponsor's memo (PURPOSE and SUMMARY OF PROVISIONS, fetch_bills.memo_text()) is the `what`. The Assembly's memos
come from nyassembly.gov a page a bill (states/ny/memos.py) and aren't read here.

Sponsors' parties: the seat each sponsor held in 2015-16 (data/seat_parties.json, from the Open States people archive,
as build_data.py's _parties() for past sessions), else a surname with one party in that house.

    python3 states/light.py ny 2015
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from datetime import datetime

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REAL = os.path.join(HERE, "data")
SOURCE = "New York State Senate OpenLegislation API (legislation.nysenate.gov/api/3/bills/<session>?full=true)"
SESSIONS = [2015]
PAGE = 100
PAUSE = 1.0


def _fb():
    """fetch_bills.py's functions (slim(), memo_of(), memo_text()). It reads its session from sys.argv when imported, so
    the import sees no arguments."""
    if "fetch_bills" in sys.modules:
        return sys.modules["fetch_bills"]
    argv = sys.argv
    sys.argv = [argv[0]]
    try:
        sys.path.insert(0, HERE)
        import fetch_bills
    finally:
        sys.argv = argv
    return fetch_bills


def _get(session, offset, key):
    q = urllib.parse.urlencode({"key": key, "limit": PAGE, "offset": offset, "full": "true"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(f"https://legislation.nysenate.gov/api/3/bills/{session}?{q}", timeout=300) as r:
                d = json.load(r)
            if d.get("success") is not False:
                return d
        except Exception as e:
            # (The error names the address, which carries the key: say only what kind it was.)
            print(f"  ny {session}: retry {attempt + 1} at offset {offset} ({type(e).__name__})", flush=True)
        time.sleep(10 * (attempt + 1))
    return None


def fetch(session, data):
    """The session's bills into data/bills_<session>.json and the Senate memos' "What it does" into
    data/texts_<session>.json; True when every page was read."""
    FB = _fb()
    pages = os.path.join(data, "pages")
    os.makedirs(pages, exist_ok=True)
    total, offset = None, 1
    while total is None or offset <= total:
        path = os.path.join(pages, f"{offset:06d}.json")
        if os.path.exists(path):
            d = json.load(open(path))
        else:
            raw = _get(session, offset, FB.KEY)
            if raw is None:
                print(f"ny {session}: page at offset {offset} failed five times", flush=True)
                return False
            items = raw["result"]["items"]
            d = {"total": raw["total"], "bills": [FB.slim(b) for b in items],
                 "memos": {b["basePrintNo"] + (b.get("activeVersion") or ""): FB.memo_of(b) for b in items}}
            with open(path + ".tmp", "w") as f:
                json.dump(d, f)
            os.replace(path + ".tmp", path)
            time.sleep(PAUSE)
        total = d["total"]
        if offset == 1 or offset // PAGE % 20 == 0:
            print(f"  ny {session}: {min(offset + PAGE - 1, total)} of {total}", flush=True)
        offset += PAGE
    bills, memos = [], {}
    for name in sorted(os.listdir(pages)):
        if name.endswith(".json"):
            d = json.load(open(os.path.join(pages, name)))
            bills += d["bills"]
            memos.update(d["memos"])
    if len({b["printNo"] for b in bills}) < total:
        print(f"ny {session}: {len(bills)} records read of {total}", flush=True)
        return False
    with open(os.path.join(data, f"bills_{session}.json"), "w") as f:
        json.dump({"session": session, "fetched": datetime.now().strftime("%Y-%m-%d %H:%M"), "bills": bills}, f)
    # The Senate sponsors' memos, as fetch_bills.write_texts() reads them (no Assembly memos here).
    vocab = {w.lower() for m in memos.values() if m for w in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*", m)}
    vocab |= {f"{a}-{b}" for w in vocab if w.count("-") > 1 for a, b in zip(w.split("-"), w.split("-")[1:])}
    texts = {n: {"statement": t, "label": "From the Senate sponsor's memo."}
             for n, t in ((n, FB.memo_text(m, vocab)) for n, m in memos.items() if m) if t}
    with open(os.path.join(data, f"texts_{session}.json"), "w") as f:
        json.dump(texts, f, ensure_ascii=False)
    print(f"ny {session}: {len(bills)} records, {len(texts)} Senate memos", flush=True)
    return True


def parties(session, recs):
    """{(house, sponsor): "D"/"R"} from the seats the sponsors held (data/seat_parties.json), as build_data.py's
    _parties() does for sessions with no contacts file."""
    from fetch_contacts import name_key
    history = json.load(open(os.path.join(REAL, "seat_parties.json")))
    by_last = defaultdict(set)
    for seat, holders in history.items():
        for h in holders:
            if name_key(h["last"]).split():
                by_last[(seat[0], name_key(h["last"]).split()[-1])].add(h["party"])
    held = lambda h: (not h["start"] or h["start"] <= str(session + 1)) and (not h["end"] or h["end"] >= str(session))
    out = {}
    for r in recs:
        for v in r["vers"]:
            if not v.get("sponsor"):
                continue
            house, last = v["p"][0], name_key(v["sponsor"]).split()[-1]
            code = next((h["party"] for h in history.get(f"{house}:{v.get('district')}", [])
                         if held(h) and name_key(h["last"]).split()[-1:] == [last]), None)
            if not code and len(by_last.get((house, last), ())) == 1:
                code = next(iter(by_last[(house, last)]))
            if code:
                out[(house, v["sponsor"])] = code
    return out


def records(session, data, P):
    """The converter's records for the session (read from the scratch folder: P.DATA points there), with parties."""
    import importlib
    sys.modules.pop("states.ny.convert", None)
    C = importlib.import_module("states.ny.convert")
    recs = C.load_session(session)[0]
    # A law whose veto date is another version's: the API's "same as" links join S1555 of 2015 (mute swans, vetoed
    # 2015-11-20) with its 2016 reintroduction S6630/A9289 (chapter 457), and a law with a veto date reads as a veto
    # overridden (no New York veto was overridden in 2015-16). The record stays the law; the veto date goes.
    for r in recs:
        if r["stage"] == 5 and r["keyDates"][6]:
            acted = lambda pat: {v["p"] for v in r["vers"] if any(re.match(pat, a[1]) for a in v["actions"])}
            if not acted(r"SIGNED CHAP") & acted(r"VETOED MEMO|POCKET VETO"):
                print(f"ny {session}: {r['nums']}: a law with another version's veto; veto date left out", flush=True)
                r["keyDates"][6], r["veto"] = "", None
    return recs, parties(session, recs)
