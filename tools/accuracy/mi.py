"""Michigan: the bill's own status file on the Legislature's file server (states/mi/fetch.py's server and files), one
request a bill: /documents/<2025-2026>/status/<house|senate>/xml/<2025-HB-4001.xml>. The file's name has the year the
bill was introduced: taken from the download's saved copy (data/mi/<session>/<house>/), else tried for each year of the
session. A Public Act number makes it a law; the history's own words give a veto or presentment to the governor.
Pace: the Legislature's Automated Data Collection Policy allows one request a second; this waits two."""
import glob, os, re
import xml.etree.ElementTree as ET

PACE = 2.0
SITE = "https://www.legislature.mi.gov"
ROUTINE = re.compile(r"^(?:bill )?electronically reproduced|^printed bill filed|^filed with secretary of state|"
                     r"^assigned PA|^roll call # ?\d+ ?(?:yeas|$)|^(?:rep\.|sen\.) .* (?:added|removed) as|"
                     r"co-?sponsor", re.I)


def official(session, num, ctx):
    m = re.match(r"([HS])(B|JR)(\d+|[A-Z]+)$", num)
    if not m:
        return None
    s = int(session)
    sess = f"{s}-{s + 1}"
    house = "house" if m.group(1) == "H" else "senate"
    kind = f"{m.group(1)}{m.group(2)}"
    # (Senate files are padded to four digits: "2025-SB-0235.xml"; joint resolutions are lettered.)
    n = f"{int(m.group(3)):04d}" if m.group(3).isdigit() else m.group(3)
    saved = glob.glob(ctx.path(sess, house, f"*-{kind}-{n}.xml"))
    years = [os.path.basename(saved[0])[:4]] if saved else [str(s), str(s + 1)]
    import urllib.error
    body = None
    for y in years:
        url = f"{SITE}/documents/{sess}/status/{house}/xml/{y}-{kind}-{n}.xml"
        try:
            body = ctx.get(url, binary=True, timeout=60)
            break
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    if body is None:
        return None
    root = ET.fromstring(body)
    lines = []
    for it in root.iter("HistoryItem"):
        d = (it.findtext("historydate") or it.findtext("journal/date") or "")[:10]
        t = " ".join((it.findtext("historyaction") or "").split())
        if d and t:
            lines.append([d, t])
    pa = (root.findtext("publicact/panumber") or "").strip()
    out = {"lines": lines, "url": f"{SITE}/Bills/Bill?ObjectName={y}-{kind}-{n}"}
    if pa:
        out["stage"] = 5
    return out
