"""Wyoming: each bill's fiscal note from the Legislative Service Office (2026-12-03, notes/fiscal-notes-survey.md). The
note comes with the introduced bill, and the API fetch.py reads gives it whole (data/wy/<year>/bills/<HB0010>.json:
"fiscalNote", the PDF's path, "2025/Fiscal/HB0001.pdf"; "fiscalNoteHTML", its text). Every HB and SF has one (2025:
539). It's written for the bill as introduced and not again.

The headline is the note's first line after "FISCAL NOTE", where the LSO states its finding:
  "No fiscal impact." / "No significant fiscal or personnel impact."  -> "No cost to the state" / "No significant ..."
  a first line saying the impact is indeterminate                     -> "Its cost couldn't be estimated"
  one "This bill contains an appropriation of $X from the general fund to ..." and no table of other effects
                                                                      -> "Appropriates about $X from the general fund"
Anything else (tables moving money between funds, "up to", mixed findings) gets the link alone. 2025: about 41% no
effect, 22% indeterminate, 4% an appropriation. Read by hand against 20 notes of 2025: 14 lines, all right.
"""
import glob, html, json, os, re

from states import fiscal_common as F
from states.wy import profile as P

BY = "Legislative Service Office"
NOFX = re.compile(r"^No (significant )?fiscal (?:or personnel )?impact\.?$", re.I)
APPROP = re.compile(r"^This bill contains an appropriation of \$([\d,]+) from (?:the )?([A-Za-z][A-Za-z .&'()-]+?) "
                    r"(?:\([A-Z]+\) )?to (?:the )?(.+?)\.", re.I)


def text(h):
    h = re.sub(r"<(br|/p|/tr|/div|/li|/h\d)[^>]*>", "\n", h or "", flags=re.I)
    h = re.sub(r"</t[dh]>", " | ", h, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n[\s|]*\n+", "\n", t)


def headline(t):
    i = t.find("FISCAL NOTE")
    if i < 0:
        return ""
    lines = [l.strip(" |") for l in t[i + 11:].split("\n") if l.strip(" |")]
    first = lines[0] if lines else ""
    m = NOFX.match(first)
    if m:
        return F.line("minimal" if m.group(1) else "none")
    if re.search(r"indetermin", first, re.I):
        return "Its cost couldn't be estimated"
    ap = [APPROP.match(l) for l in lines[:6]]
    ap = [a for a in ap if a]
    if len(ap) == 1 and not re.search(r"NON-ADMINISTRATIVE|indetermin|up to", t, re.I):
        fund = ap[0].group(2).strip()
        if fund.isupper():  # ("WATER DEVELOPMENT ACCOUNT III" -> "the water development account III")
            fund = "the " + " ".join(w if re.fullmatch(r"[IVX]+", w) else w.lower() for w in fund.split())
        elif not fund.lower().startswith("the "):
            fund = "the " + fund[0].lower() + fund[1:] if re.fullmatch(r"general fund", fund, re.I) else "the " + fund
        return f"Appropriates about {F.dollars(int(ap[0].group(1).replace(',', '')))} from {fund}"
    return ""


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            b = json.load(open(f))
        except (OSError, ValueError):
            continue
        k = re.match(r"([A-Z]+)0*(\d+)$", os.path.basename(f)[:-5])
        if not k or not b.get("fiscalNote"):
            continue
        c = headline(text(b.get("fiscalNoteHTML")))
        out[f"{k.group(1)}{k.group(2)}"] = F.note("https://wyoleg.gov/" + b["fiscalNote"].lstrip("/"), BY, c, "as introduced" if c else "")
    return out
