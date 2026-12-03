"""Kentucky: the Legislative Research Commission's fiscal notes, link only (2026-12-03, notes/fiscal-notes-survey.md).
Each bill's record page (data/ky/<year>/bills/HB1.html, already downloaded by fetch.py) lists its "Fiscal Impact
Statements": the bill's own (apps.legislature.ky.gov/recorddocuments/note/26RS/hb1/FN.pdf) and each committee
substitute's or amendment's (.../HCS1FN.pdf). Only the fiscal notes ("FN": the LRC's "Fiscal Note Statement") are
linked, not the other statements (local mandate "LM", corrections impact "CI", actuarial analysis "AA", health mandate
"HM", state employee health plan "SP"). Few bills have one: 2-6% of a session's bills.

The newest note on a version the bill took: the bill's own, or a committee substitute's or amendment's when a house
passed the bill with it ("3rd reading, passed 79-17 with Committee Substitute (1)", in the house that wrote it; the bill
is followed from house to house by "received in Senate"/"received in House"), the last such on the page. Notes on
substitutes and amendments never adopted are left out. No headline: the notes' "STATE FISCAL IMPACT: YES / NO" boxes
are checkboxes that pdftotext can't read, and the rest is prose.
"""
import glob, html, os, re

from states import fiscal_common as F
from states.ky import profile as P

BY = "Legislative Research Commission"
NOTE = re.compile(r'href="(https://apps\.legislature\.ky\.gov/recorddocuments/note/\w+/\w+/((?:[HS](?:CS|FA|CA)\d+)?)FN\.pdf)"', re.I)
WORD = {"CS": r"Committee Substitutes?", "FA": r"floor amendments?", "CA": r"committee amendments?"}
NAME = {"CS": "committee substitute", "FA": "floor amendment", "CA": "committee amendment"}


def adopted(page, bill):
    """{(house letter, kind, number)} of the substitutes and amendments a house passed the bill with."""
    house, out = bill[0], set()
    for li in re.findall(r"<li>(.*?)</li>", page, re.S):
        a = html.unescape(re.sub(r"<[^>]+>", "", li)).strip()
        m = re.search(r"received in (House|Senate)", a)
        if m:
            house = m[1][0]
            continue
        if not re.search(r"\bpassed\b.*\bwith\b|\bconcurred in\b", a, re.I):
            continue
        # (A concurrence is in the other house's amendments: "concurred in House amendment Committee Substitute (1)".)
        here = ("S" if house == "H" else "H") if re.search(r"\bconcurred in\b", a, re.I) else house
        for kind, word in WORD.items():
            for nums in re.findall(rf"(?:(House|Senate) )?{word} \(([^)]*)\)", a, re.I):
                h = nums[0][:1] or here
                for n in re.findall(r"\d+", nums[1]):  # ("(1-title)": a title amendment, HCA1)
                    out.add((h, kind, n))
    return out


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.html")):
        bill = os.path.basename(f)[:-5]
        page = open(f, encoding="utf-8", errors="replace").read()
        found = NOTE.findall(page)
        if not found:
            continue
        took = adopted(page, bill)
        pick = None
        for url, amend in found:
            if not amend:
                pick = (url, "as introduced")
                continue
            m = re.match(r"([HS])(CS|FA|CA)(\d+)", amend.upper())
            if m and (m[1], m[2], m[3]) in took:
                pick = (url, f"with the {'House' if m[1] == 'H' else 'Senate'} {NAME[m[2]]} ({m[3]})")
        if pick:
            out[bill] = F.note(pick[0], BY, version=pick[1])
    return out
