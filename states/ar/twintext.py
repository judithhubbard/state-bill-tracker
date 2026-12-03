#!/usr/bin/env python3
"""Arkansas's possible identical House and Senate bills, read in full as introduced for convert.py's twins() (2026-12-02,
as Ohio's twintext.py: states/twins.py's page_hash()).

The files name no companion bills, and one House and one Senate bill can share a subtitle while their texts differ (the
generic "TO AMEND THE LAW CONCERNING ..." of two different bills; appropriations, left out). So a House or Senate bill
whose subtitle (the record's title) one bill of the other house shares, a group of at most `GROUP` bills with both houses
in it (`possible()`), has its text as introduced read once from the BLR's file server (webftp.blr.arkansas.gov, the
server fetch.py and billtext.py read; no robots.txt): the bill's folder (?folder=Bills/2025R/Public/HB1427) lists each
version, the oldest the text as introduced (HB1427_020620251350.pdf); a bill with no folder yet that was never amended
has only its Public/HB1427.pdf. The text is kept as a hash of its numbered lines from "For An Act To Be Entitled" on
(the heading with its number and sponsors, the page footers with the drafting code and the number, left out; other
bills it names counted as one word) in data/ar/<biennium>/<session>/twins.json: {"HB1427": {"file": "HB1427_0206...pdf",
"full": "...", "latest": ..., "now": ..., "checked": "2026-12-02"}}: an amended bill's latest version is hashed too ("now"),
so two twins that both passed both houses amended join only when their texts as passed are the same. A bill's folder is
listed again only after a step newer than its "checked" day, and a version is read only once. About 100 bills a
regular session, two or three requests each; at most `minutes` a run, a second apart (fetch.py's request()).

Usage: python3 states/ar/twintext.py [minutes]   (every session convert.py keeps, the newest first)
"""
import json, os, re, sys, time, urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.twins import page_hash

SERVER = "https://webftp.blr.arkansas.gov/"
GROUP = 4  # a subtitle shared by more bills than this is generic, not a pair's
START = r"\bFor An Act To Be Entitled\b|\bAN ACT\b"
# A version's file: HB1427_020620251350.pdf (month, day, year, hour, minute).
VERSION = re.compile(r"_(\d\d)(\d\d)(\d{4})(\d\d)(\d\d)\.pdf$", re.I)
# An amendment adopted: the bill's text as it stands is no longer the text as introduced.
AMENDED = re.compile(r"engrossed|as amended", re.I)
# A sponsor's signature on a text as passed ("/s/Beck" on HB 1657 of 2025, "/s/B. Davis" on its twin SB 530): left out.
SIGNED = re.compile(r"^/s/")


def norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def path(session):
    from states.ar import billtext
    return os.path.join(billtext.session_dir(session), "twins.json")


def load(session):
    try:
        with open(path(session), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(session, cache):
    os.makedirs(os.path.dirname(path(session)), exist_ok=True)
    with open(path(session) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, separators=(",", ":"))
    os.replace(path(session) + ".tmp", path(session))


def amended(x):
    return any(AMENDED.search(a.get("Action") or "") for a in x.get("actions") or [])


def possible(session):
    """{measure: the bill's file record} for House and Senate bills (not appropriations) whose subtitle (spacing, case and
    punctuation aside) one bill of the other house shares, in a group of at most GROUP."""
    from states.ar import convert as C
    by, bills = {}, C.all_bills(session)
    for m, x in bills.items():
        sub = C.text(x.get("Bill Subtitle"))
        if m[:2] in ("HB", "SB") and x.get("Bill Type", "B") == "B" and norm(sub) and not C.is_appropriation(sub):
            by.setdefault(norm(sub), []).append(m)
    return {m: bills[m] for ms in by.values() if len(ms) <= GROUP and {m[0] for m in ms} == {"H", "S"} for m in ms}


def text_hash(lines):
    """The hash of a PDF's numbered lines (pdftotext -layout) from START on; None when there's too little."""
    from states.ar import billtext as B
    body = []
    for l in lines:
        l = l.replace("\f", "")
        if not l.strip() or B.FOOTER.match(l):
            continue
        m = B.LINE.match(l)
        if m and (m.group(2) or "").strip() and not SIGNED.match(m.group(2).strip()):
            body.append(m.group(2).strip())
    return page_hash("\n".join(body), START)


def _order(files):
    """A bill folder's PDFs, oldest first: by the time in each name (else the listing's)."""
    from datetime import datetime
    def key(n):
        m = VERSION.search(n)
        if m:
            return f"{m.group(3)}{m.group(1)}{m.group(2)}{m.group(4)}{m.group(5)}"
        try:  # (the listing's "<date> <time> <size>")
            return datetime.strptime(files[n].rsplit(None, 1)[0], "%m/%d/%Y %I:%M:%S %p").strftime("%Y%m%d%H%M")
        except (ValueError, AttributeError):
            return "9"
    return sorted((n for n in files if n.lower().endswith(".pdf")), key=key)


def last_action(x):
    return max(((a.get("Action Datetime") or "")[:10] for a in x.get("actions") or []), default="")


def fetch(sessions, minutes=4, request=None, listing=None):
    """Read the possible twins' texts, the newest session first, for at most `minutes`: each bill's folder listed again
    when it has a step since it was last listed ("checked"); its text as introduced (the oldest version) hashed once
    ("full"), and, for an amended bill, its latest version too ("now", read again when the latest file changes: the
    converter joins two that both passed both houses amended only when their latest texts are the same). request(url,
    label) and listing(folder) are fetch.py's. Returns how many are left."""
    from datetime import date
    from states.ar import billtext as B, convert as C
    until = time.time() + 60 * minutes
    left = 0

    def read(where, label):
        body = request(SERVER + "Home/FTPDocument?path=" + urllib.parse.quote_plus(where), label)
        if not body or not body.startswith(b"%PDF"):
            return False
        try:
            return text_hash(B.pdf_lines(body))
        except Exception:  # noqa: BLE001
            return None
    for s in sorted(sessions, reverse=True):
        sid = C.P.session_id(s)
        cache = load(s)
        todo = [(m, x) for m, x in sorted(possible(s).items())
                if (cache.get(m) or {}).get("checked", "") <= last_action(x)]
        n = 0
        for m, x in todo:
            if time.time() > until:
                break
            e = dict(cache.get(m) or {})
            got = listing(f"Bills/{sid}/Public/{m}")
            names = _order(got[0]) if got else []
            if names:
                first, latest = f"Bills/{sid}/Public/{m}/{names[0]}", f"Bills/{sid}/Public/{m}/{names[-1]}"
            elif not amended(x):
                names = [f"{m}.pdf"]  # (no folder, never amended: the text as it stands is the text as introduced)
                first = latest = f"Bills/{sid}/Public/{m}.pdf"
            else:
                continue
            if e.get("file") != names[0] or "full" not in e:
                h = read(first, f"{sid} {m} as introduced")
                if h is False:
                    continue
                e.update(file=names[0], full=h)
            if len(names) > 1 and e.get("latest") != names[-1]:
                h = read(latest, f"{sid} {m} as it stands")
                if h is False:
                    continue
                e.update(latest=names[-1], now=h)
            elif len(names) == 1:
                e.update(latest=names[0], now=e["full"])
            e["checked"] = date.today().isoformat()
            cache[m] = e
            n += 1
            if n % 20 == 0:
                save(s, cache)
        if n:
            save(s, cache)
        left += len(todo) - n
        print(f"{sid} possible twins' texts: {n} read, {len(todo) - n} left ({len(cache)} kept)", flush=True)
        if time.time() > until:
            break
    return left


if __name__ == "__main__":
    from states.ar import convert as C, fetch as F
    fetch(C.sessions(), float(sys.argv[1]) if len(sys.argv) > 1 else 4, F.request, F.listing)
