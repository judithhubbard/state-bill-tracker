"""Mississippi: the bill's history file on billstatus.ls.state.ms.us (states/ms/fetch.py's server and path,
/<year>/pdf/history/HB/HB0001.xml), one request a bill. Its actions are "MM/DD (H) words" with no year: the session's,
moved to the next year when a line comes months before the one above it (states/ms/convert.py's dated()). The server
omits its intermediate certificate, so, as the download does, GlobalSign's is added to the system's certificates (in a
temporary file here: nothing is written to data/). No robots.txt; the download keeps a second between requests."""
import os, re, ssl, tempfile, threading, urllib.request
import xml.etree.ElementTree as ET
from datetime import date

PACE = 1.0
SITE = "https://billstatus.ls.state.ms.us"
INTERMEDIATE = "http://secure.globalsign.com/cacert/gsrsaovsslca2018.crt"
SYSTEM_CAS = ["/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt"]
# Lines the converter doesn't show as steps.
ROUTINE = re.compile(r"^(?:Transmitted To|Enrolled Bill Signed|Returned For Concurrence|Title Suff|"
                     r"Immediate Release|Motion to Reconsider Tabled)", re.I)
_CONTEXT, _LOCK = [], threading.Lock()


def context(ctx):
    with _LOCK:
        if not _CONTEXT:
            ctx.tick()
            req = urllib.request.Request(INTERMEDIATE, headers={"User-Agent": "statebilltracker.org"})
            with urllib.request.urlopen(req, timeout=60) as r:
                pem = ssl.DER_cert_to_PEM_cert(r.read())
            system = next((p for p in SYSTEM_CAS if os.path.exists(p)), None)
            f = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
            f.write((open(system).read() if system else "") + "\n" + pem)
            f.close()
            c = ssl.create_default_context(cafile=f.name)
            if not system:
                c.load_default_certs()
            _CONTEXT.append(c)
        return _CONTEXT[0]


def official(session, num, ctx):
    m = re.fullmatch(r"(HB|SB|HC|SC)(\d+)", num)
    if not m:
        return None
    url = f"{SITE}/{session}/pdf/history/{m.group(1)}/{m.group(1)}{int(m.group(2)):04d}.xml"
    try:
        body = ctx.get(url, binary=True, context=context(ctx))
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    root = ET.fromstring(body)
    lines, year, prev = [], int(session), None
    for a in root.iter("ACTION"):
        d = re.sub(r"\s+", " ", a.findtext("ACT_DESC") or "").strip()
        dm = re.match(r"(\d\d)/(\d\d)\s+(?:\(([HS])\)\s*)?(.*)$", d)
        if not dm:
            if lines:
                lines.append([lines[-1][0], d])
            continue
        try:
            day = date(year, int(dm.group(1)), int(dm.group(2)))
        except ValueError:
            continue
        if prev and (prev - day).days > 150:
            year += 1
            day = date(year, day.month, day.day)
        prev = day
        lines.append([day.isoformat(), dm.group(4)])
    # DISPOSITION ("Law", "Vetoed"): the outcome as the Legislature records it; a partial veto is a "Law" (HB 1924 of 2026:
    # "Partially Vetoed By Governor", the House overrode, the Senate sustained: the rest of the law stands).
    disp = (root.findtext("BACKGROUND/DISPOSITION") or "").strip()
    stage = 5 if disp.lower() == "law" else 6 if disp.lower().startswith("veto") else None
    return {"lines": lines, "stage": stage, "disposition": disp,
            "url": f"{SITE}/{session}/pdf/history/{m.group(1)}/{m.group(1)}{int(m.group(2)):04d}.xml"}
