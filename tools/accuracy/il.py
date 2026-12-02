"""Illinois: the General Assembly's public file repository (https://ftp.ilga.gov/, the place it asks programs to use;
www.ilga.gov turns them away), one request a bill: /Legislation/<GA>/BillStatus/XML/<GA>00HB0012.xml, the bill status
file the download saves. Its robots.txt asks for 10 seconds between requests; the download may be reading at the same
time, so this waits 20. The server leaves out its intermediate certificate: states/il/fetch.py's ca_bundle() (data/il/
ca.pem) is used with curl, as the download does. The stage is read from the lines (generic: signed, vetoed, sent to the
governor)."""
import html, os, re, subprocess, sys

PACE = 20.0
REPO = "https://ftp.ilga.gov"
KIND = {"HB": "HB", "SB": "SB", "HJRCA": "HC", "SJRCA": "SC"}
# What isn't a step on our pages: sponsors added or removed, the Rules Committee's automatic re-referrals at deadlines
# are steps (kept), filed amendments aren't.
ROUTINE = re.compile(r"Co-Sponsor|Chief Co-Sponsor|Sponsor Removed|Amendment No\. \d+ Filed|"
                     r"Amendment No\. \d+ Referred to|Amendment No\. \d+ Rules Refers|Prefiled with|"
                     r"Fiscal Note|Note Requested|Note Filed|Correctional Note|Balanced Budget Note|"
                     r"Judicial Note|Pension Note|State Mandates|Home Rule Note|Housing Affordability|"
                     r"Land Conveyance|Racial Impact|Public Act \. \. \. \. \.|Effective Date", re.I)


def bundle():
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        argv, sys.argv = sys.argv, sys.argv[:1]  # (fetch.py reads its first argument as a year)
        try:
            from states.il import fetch as F
        finally:
            sys.argv = argv
        return F.ca_bundle()
    except Exception:
        return None


def official(session, num, ctx):
    m = re.match(r"(HB|SB|HJRCA|SJRCA)(\d+)$", num)
    if not m:
        return None
    ga = (int(session) - 1817) // 2
    url = f"{REPO}/Legislation/{ga}/BillStatus/XML/{ga}00{KIND[m.group(1)]}{int(m.group(2)):04d}.xml"
    ca = bundle()
    for attempt in range(2):
        try:
            body = ctx.curl(url, extra=(["--cacert", ca] if ca else []))
            break
        except RuntimeError as e:
            if str(e).startswith("curl 22"):  # (--fail: the server answered 404)
                return None
            if attempt:  # (a dropped TLS connection now and then: once more, after the pause)
                raise
    if "<actions>" not in body:
        return None
    acts = body[body.find("<actions>"):body.find("</actions>")]
    lines = [[d, html.unescape(re.sub(r"<[^>]+>", "", a)).strip()]
             for d, _, a in re.findall(r"<statusdate>([^<]*)</statusdate>\s*<chamber>([^<]*)</chamber>\s*<action>(.*?)</action>", acts, re.S)]
    return {"lines": lines,
            "url": f"https://www.ilga.gov/legislation/BillStatus.asp?DocNum={int(m.group(2))}&GAID=18&DocTypeID={m.group(1)}&SessionID=114&GA={ga}"}
