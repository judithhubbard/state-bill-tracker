"""Congress: each bill's newest cost estimate from the Congressional Budget Office (2026-12-03,
notes/fiscal-notes-survey.md). The BILLSTATUS files convert.py reads list them (<cboCostEstimates><item>: pubDate,
title, url, description: "As ordered reported by the House Committee on Homeland Security on February 26, 2025"); the
119th Congress: 1,155 of 16,732 bills. CBO writes one when a committee reports a bill. cbo.gov answers scripts with a
bot check (even /robots.txt), so the estimates aren't read: the link alone, with when it was written.
"""
import re, zipfile
import xml.etree.ElementTree as ET
from datetime import date

from states import fiscal_common as F
from states.us import convert as C
from states.us import profile as P


def _when(desc, day):
    """"As ordered reported by the House Committee on Homeland Security on February 26, 2025" -> "as ordered reported
    by the House Homeland Security Committee"; else "Mar 3, 2025"."""
    d = re.sub(r"\s+on\s+[A-Z][a-z]+ \d{1,2}, \d{4}\.?$", "", (desc or "").strip())
    d = re.sub(r"\bCommittee on (?:the )?([A-Z][\w,'’ &-]+?)$", r"\1 Committee", d)
    if d and len(d) < 90 and re.match(r"As (?:ordered reported|reported|passed|introduced|enacted|amended)", d):
        return d[0].lower() + d[1:]
    try:
        y, m, dd = (int(x) for x in day[:10].split("-"))
        return date(y, m, dd).strftime("%b %-d, %Y")
    except ValueError:
        return ""


def notes(session):
    congress = P.congress_of(session)
    out = {}
    files = C.bill_files(congress)
    zips = {}
    try:
        for n, (zp, name) in sorted(files.items()):
            if zp:
                if zp not in zips:
                    zips[zp] = zipfile.ZipFile(zp)
                data = zips[zp].read(name)
            else:
                data = open(name, "rb").read()
            if b"<cboCostEstimates>" not in data:
                continue
            try:
                b = ET.fromstring(data).find("bill")
            except ET.ParseError:
                continue
            if b is None or b.findtext("type") not in C.PREFIX:
                continue
            items = [(i.findtext("pubDate") or "", i.findtext("url") or "", i.findtext("description") or "")
                     for i in b.findall("cboCostEstimates/item") if i.findtext("url")]
            if items:
                day, url, desc = max(items)
                out[C.PREFIX[b.findtext("type")] + b.findtext("number")] = F.note(
                    url, "Congressional Budget Office", kind="Cost estimate", version=_when(desc, day))
    finally:
        for z in zips.values():
            z.close()
    return out
