#!/usr/bin/env python3
"""Virginia's fiscal impact statements (2026-12-01): whether the Department of Planning and Budget says a bill needs a
budget amendment. Each DPB statement (FiscalImpactStatements.csv's refids ending "F122"; the State Corporation
Commission's are F171, the Sentencing Commission's F160, Taxation's F161) opens with "Budget Amendment Necessary: Yes"
or "No" and "Items Impacted: 60, 62 (Compensation Board), 291 (DMAS) in HB30". The statements are PDFs on the LIS's
file store (lis.blob.core.windows.net/files/<n>.PDF); each is read once (pdftotext) and kept in
data/va/<session>1/FIS.json: {url: {"need": "Yes" | "No" | other words, "items": "...", "published": "1/20/2026"}}.

Only each bill's newest DPB statement is read (a later version's statement has a new address). 2026: 1,578 bills had
one; the first came 1-8 weeks after the bill was filed (107 by the members' budget amendment deadline of January 16).

Usage: python3 states/va/fis.py [session ...]   (fetch.py runs it for the current and next sessions)
"""
import csv, json, os, re, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.va import profile as P

DPB = "F122"


def path(session):
    return os.path.join(P.DATA, f"{session}1", "FIS.json")


def load(session):
    try:
        return json.load(open(path(session)))
    except (OSError, ValueError):
        return {}


def newest(session):
    """{bill: the URL of its newest DPB statement}, from FiscalImpactStatements.csv (the file store numbers files in
    order, so the highest is the newest)."""
    f = os.path.join(P.DATA, f"{session}1", "FiscalImpactStatements.csv")
    if not os.path.exists(f):
        return {}
    out = {}
    with open(f, encoding="utf-8", errors="replace") as fh:
        for r in csv.reader(fh, skipinitialspace=True):
            if len(r) < 3 or not r[1].strip().endswith(DPB):
                continue
            bill, url = re.sub(r"^([A-Z]+)0*(\d+)$", r"\1\2", r[0].strip()), r[2].strip()
            n = int(re.sub(r"\D", "", url.rsplit("/", 1)[-1]) or 0)
            if bill not in out or n > out[bill][0]:
                out[bill] = (n, url)
    return {b: u for b, (n, u) in out.items()}


def read(text):
    t = re.sub(r"[ \t]+", " ", text)
    need = re.search(r"Budget Amendment Necessary:\s*([A-Za-z][^\n]*?)(?:\s{2,}|\s+Items Impacted|\n|$)", text)
    items = re.search(r"Items Impacted:\s*(.*?)(?:\n\s*Explanation:|\n\s*\n|\n\s*Fiscal Summary)", t, re.S)
    pub = re.search(r"PUBLISHED:\s*(\d+/\d+/\d{4})", t)
    word = (need[1].strip() if need else "")
    word = "Yes" if re.match(r"Yes\b", word) else "No" if re.match(r"No\b", word) else word
    return {"need": word, "items": re.sub(r"\s+", " ", items[1]).strip() if items else "",
            "published": pub[1] if pub else ""}


def main(session, minutes=10):
    have, want = load(session), newest(session)
    todo = [u for u in want.values() if u not in have]
    stop = time.time() + minutes * 60
    got = 0
    for url in todo:
        if time.time() > stop:
            break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
            with urllib.request.urlopen(req, timeout=60) as r:
                pdf = r.read()
        except Exception as e:
            print(f"  {url}: {e}", file=sys.stderr)
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(pdf)
            tmp.flush()
            try:
                text = subprocess.run(["pdftotext", "-layout", tmp.name, "-"], capture_output=True, text=True, timeout=60).stdout
            except (OSError, subprocess.SubprocessError) as e:
                print(f"  pdftotext: {e}", file=sys.stderr)
                break
        have[url] = read(text)
        got += 1
        if got % 200 == 0:
            _save(session, have)
        time.sleep(0.3)
    if got:
        _save(session, have)
    print(f"fiscal impact statements {session}: {len(want)} bills, {got} read, {len(todo) - got} left")


def _save(session, have):
    os.makedirs(os.path.dirname(path(session)), exist_ok=True)
    json.dump(have, open(path(session) + ".tmp", "w"))
    os.replace(path(session) + ".tmp", path(session))


def needs(session):
    """{bill: {"need", "items", "published"}} for bills whose newest DPB statement has been read."""
    have = load(session)
    return {b: have[u] for b, u in newest(session).items() if u in have}


if __name__ == "__main__":
    for s in map(int, sys.argv[1:]):
        main(s, minutes=600)
