"""Texas: the Legislature's FTP site (ftp.legis.state.tx.us, the source the Texas Legislative Council asks programs to
use instead of its website), one request a bill: /bills/<89R>/billhistory/house_bills/HB00100_HB00199/HB 123.xml, the
per-bill history file the download saves (states/tx/fetch.py). Through curl, as the download reads it. The stage is
read from the lines (generic: signed, vetoed, filed without signature, sent to the governor)."""
import html, re, urllib.parse

PACE = 1.0
FTP = "ftp://ftp.legis.state.tx.us/bills"
KINDS = {"HB": "house_bills", "SB": "senate_bills", "HJR": "house_joint_resolutions", "SJR": "senate_joint_resolutions"}
# Paperwork our converter doesn't show (effective dates come dated in the future and are dropped anyway).
ROUTINE = re.compile(r"^Filed$|^Received from the (?:House|Senate)$|^Read first time$|Reported enrolled|"
                     r"^Recorded vote|^Record vote|Statement\(s\) of vote|^Co-?author authorized|^Coauthor|"
                     r"^Sponsor|^Cosponsor|^Joint author|^Committee report (?:printed|sent)|^Comm\. report sent|"
                     r"^Laid before|^Senate rule|^Placed on General State Calendar|^Considered in Calendars|"
                     r"^Reported from committee as substituted|^Testimony taken|^Left pending|Effective",
                     re.I)


def code_of(session):
    return f"{(int(session) - 1847) // 2}R"


def path_of(session, num):
    m = re.match(r"(HB|SB|HJR|SJR)(\d+)$", num)
    if not m:
        return None
    k, n = m.group(1), int(m.group(2))
    lo = 1 if n < 100 else n // 100 * 100
    hi = 99 if n < 100 else lo + 99
    group = f"{k}{lo:05d}_{k}{hi:05d}"
    return f"{FTP}/{code_of(session)}/billhistory/{KINDS[k]}/{group}/{urllib.parse.quote(f'{k} {n}.xml')}"


def parse(body):
    lines = []
    for a in re.findall(r"<action>(.*?)</action>", body, re.S):
        d = re.search(r"<date>([^<]*)</date>", a)
        w = re.search(r"<description>([^<]*)</description>", a)
        c = re.search(r"<comment>([^<]*)</comment>", a)
        words = html.unescape((w.group(1) if w else "").strip())
        if c and c.group(1).strip():
            words += " " + html.unescape(c.group(1).strip())
        lines.append([d.group(1) if d else "", words])
    return lines


DOWN = []  # (a connection that failed: the server isn't answering; not tried again for every bill)


def official(session, num, ctx):
    url = path_of(session, num)
    if not url:
        return None
    if DOWN:
        raise DOWN[0]
    try:
        body = ctx.curl(url, extra=["--connect-timeout", "20"])
    except RuntimeError as e:
        if re.match(r"curl (9|19|78)\b", str(e)):  # no such file or folder
            return None
        if re.match(r"curl (6|7|28)\b", str(e)):
            DOWN.append(e)
        raise
    if "<billhistory" not in body:
        return None
    m = re.match(r"(HB|SB|HJR|SJR)(\d+)$", num)
    # ("Transmitted to the Governor" early in a session is a local bill's notice for the governor's comment, not its
    # delivery, which reads "Sent to the Governor".)
    lines = [l for l in parse(body) if not re.match(r"Transmitted to the Governor", l[1], re.I)]
    return {"lines": lines,
            "url": f"https://capitol.texas.gov/BillLookup/History.aspx?LegSess={code_of(session)}&Bill={m.group(1)}{m.group(2)}"}
