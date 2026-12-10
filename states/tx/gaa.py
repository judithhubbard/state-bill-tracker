#!/usr/bin/env python3
"""Texas: the bills the final state budget sets money aside for (2026-12-10).

The final General Appropriations Act's Article IX has sections headed "Contingency for House Bill 33. Contingent upon the
enactment of House Bill 33, or similar legislation relating to ..., the Trusteed Programs Within the Office of the
Governor is appropriated $20,000,000 ...": 86 in 2025's act. Each names its bills, so no matching is needed. The act's
PDF (10 MB, listed in the budget bill's history as "Enrolled", in June of an odd year) is read once, with pdftotext, into
data/tx/<code>/gaa.json {"docs": {"F": {"url", "bill"}}, "found": {"F": ["HB33", ...]}}. The houses' own versions name only
one or two bills (measured on 2025's), so a bill still moving gets no line; a law named gets one (tracker.html). The section's dollars aren't totalled: they run to pages,
by agency, year and fund, some of them cuts. A section with no dollars ("may use existing funds") isn't counted.

Usage: python3 states/tx/gaa.py [session]   (fetch.py runs it)   |   --file PDF   prints what one PDF says
"""
import glob, json, os, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.tx import profile as P

HEAD = re.compile(r"^\s*(?:Sec\. [\dA-Z]+\.\d+\.|\d+\.)?\s*Contingency for ((?:House|Senate) [^.]{3,160})\.", re.M)
NEXT = re.compile(r"^\s*Sec\. [\dA-Z]+\.\d+\.", re.M)
BILL = re.compile(r"\b(House|Senate)\s+Bill(?:\s+No\.)?\s+(\d{1,4})\b")
# "Contingent on enactment of Senate Bill 16, House Bill 5337, or similar legislation relating to ..."
NAMED = re.compile(r"\bContingent\s+(?:up)?on\s+(?:the\s+)?(?:enactment|passage)\s+of\s+(.{5,200}?)(?:similar\s+legislation|relating\s+to|,?\s+by\s+the)", re.S | re.I)


def bills_of(text):
    """{"HB33": True (money set aside)} from a version's text."""
    out = {}
    heads = list(HEAD.finditer(text))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        n = NEXT.search(text, m.end())
        body = text[m.end():min(end, n.start() if n else end, m.end() + 20000)]
        # (The bills the section's own sentence names; its heading's where the sentence isn't read. They differ by a slip
        # in one of 86: "Contingency for Senate Bill 2148. Contingent on enactment of Senate Bill 2418".)
        c = NAMED.search(body[:600])
        in_head = {("H" if h == "House" else "S") + "B" + n_ for h, n_ in BILL.findall(re.sub(r"\s+", " ", m.group(1)))}
        in_body = {("H" if h == "House" else "S") + "B" + n_ for h, n_ in BILL.findall(re.sub(r"\s+", " ", c.group(1)))} if c else set()
        if in_head and in_body and not in_head & in_body:
            continue  # (which bill it means isn't clear)
        if not re.search(r"\$\s?\d", body):
            continue
        for b in in_head | in_body:
            out[b] = True
    return out


def to_text(pdf):
    return subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, timeout=300).stdout.decode("utf-8", "replace")


def versions(code):
    """(the budget bill, {stage: PDF address}) from its bill history; (None, {}) before it's filed or in a special session."""
    for f in sorted(glob.glob(os.path.join(P.DATA, code, "billhistory", "?B 1.xml"))):
        try:
            t = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        if not re.match(r"General Appropriations", t.findtext("caption") or ""):
            continue
        own = os.path.basename(f)[0]
        want = {"Enrolled": "F"}  # (the houses' own versions name one or two: 2025's)
        a = t.find("billtext/docTypes/bill")
        got = {}
        for v in (a.iter("version") if a is not None else []):
            st, u = want.get((v.findtext("versionDescription") or "").strip()), (v.findtext("WebPDFURL") or "").strip()
            if st and u:
                got[st] = re.sub(r"^http:", "https:", u)
        # (A budget that never passed both houses in this bill: 2025's HB 1. The one with more versions is the year's.)
        if got:
            return (own + "B1", got)
    return None, {}


def path(code):
    return os.path.join(P.DATA, code, "gaa.json")


def load(session):
    try:
        return json.load(open(path(P.code_of(session))))
    except (OSError, ValueError):
        return {}


def main(session):
    code = P.code_of(session)
    bill, got = versions(code)
    if not got:
        return
    d = load(session) or {"docs": {}, "found": {}}
    for stage, url in got.items():
        if (d["docs"].get(stage) or {}).get("url") == url:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            pdf = os.path.join(tmp, "gaa.pdf")
            r = subprocess.run(["curl", "-sS", "-f", "--max-time", "300", "-A",
                                "statebilltracker.org (a free, nonpartisan bill tracker)", "-o", pdf, url], capture_output=True)
            if r.returncode:
                print(f"budget {code} {stage}: not read ({url})")
                continue
            t = to_text(pdf)
        if len(t) < 500000:  # (the whole act runs to 4.8 million characters)
            print(f"budget {code} {stage}: too short ({len(t)} characters)")
            continue
        found = sorted(bills_of(t))
        d["docs"][stage] = {"url": url, "bill": bill}
        d["found"][stage] = found
        print(f"budget {code} {stage}: money set aside for {len(found)} bills")
        json.dump(d, open(path(code), "w"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--file"]:
        print(sorted(bills_of(to_text(sys.argv[2]))))
    else:
        from datetime import datetime
        main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now().year))
