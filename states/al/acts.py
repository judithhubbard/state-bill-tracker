#!/usr/bin/env python3
"""Act numbers for a year read from Open States (2026-12-18, the owner's go-ahead of 2026-12-18): Open States' copy of
Alabama's bills has no Act numbers (ALISON's history said only "Enacted"), but its records link each law's last fiscal
note, "Fiscal Note: Enacted" (https://alaleg.gov/files/pdf/SearchableInstruments/2026RS/FiscalNotes/FN-1198PL3-5.pdf,
from the Legislative Services Agency's Fiscal Division), whose first sentence names the Act: "Senate Bill 173 (Act
2026-532) as enacted, beginning October 1, 2026, provides ...". 197 of 2026's 1,046 bills had one (about half of the
laws: the Fiscal Division writes a note on a bill only when it's asked to, so local bills and many others have none).

Each one is read once (pdftotext), a second apart, into data/al/<year>/acts.json: {"bills": {"SB173": {"act":
"2026-532", "url": ...}}, "asked": {"SB173": "2026-12-18"}}; a note that names no Act, or answers 404, is asked again
after a week (the PDF can be replaced). alaleg.gov has no robots.txt and serves these files to programs; its /graphql
endpoint, which refuses programs, isn't used. openstates_source.py gives the bill the Act number when its history has
none, so the law shows "Act 2026-532" and links the Secretary of State's act page (arc-sos.state.al.us bars all
programs in its robots.txt: linked, never read).

Not a source of Act numbers: the Legislature's "Executive Amendments" page (alaleg.gov/legislation-and-laws/
executive-amendments) lists the bills the governor returned with an amendment and links the governor's message
(".../2026RS/ExecutiveAMDT-HB95.pdf"), which comes before the Act and names none.

Usage: python3 states/al/acts.py YEAR [--check]   (--check: compare with the official copy's Act numbers, 2023-26)
"""
import glob, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

if __name__ == "__main__":
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

from states.al import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
NOTE = "Fiscal Note: Enacted"
ACT = re.compile(r"\b(?:House|Senate)\s+(?:Bill|Joint\s+Resolution)\s+(\d+)\s*\(?\s*Act\s*(?:No\.\s*)?\(?(\d{4})\s*-\s*(\d+)\s*\)?", re.I)
# (Written several ways: "Senate Bill 173 (Act 2026-532)", "House Bill 236 (Act2026-600)", "House Bill 341 Act
# 2026-603", "Senate Bill 364 Act (2026-611)".)
RETRY_DAYS = 7


def path(year):
    return os.path.join(P.DATA, str(year), "acts.json")


def load(year):
    try:
        with open(path(year), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def act_of(text, num):
    """The fiscal note's text and the bill ("SB173") -> "2026-532", or None (the note must name this bill)."""
    t = re.sub(r"\s+", " ", text or "")
    for m in ACT.finditer(t):
        if m.group(1) == re.sub(r"\D", "", num):
            return f"{m.group(2)}-{int(m.group(3))}"
    return None


def wanted(year):
    """{"SB173": url} for each Open States record linking an enacted fiscal note."""
    out = {}
    for f in sorted(glob.glob(os.path.join(P.DATA, str(year), "openstates", "*.json"))):
        try:
            b = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        num = re.sub(r"\s+", "", b.get("identifier") or "")
        for d in b.get("documents") or []:
            if (d.get("note") or "").strip() == NOTE:
                url = next((l.get("url") for l in d.get("links") or [] if l.get("url")), None)
                if url and url.startswith("https://alaleg.gov/files/"):
                    out[num] = url
    return out


def fetch(year, out_of_time=lambda: False, limit=None):
    """Reads the enacted fiscal notes not read yet; returns how many were read."""
    if not shutil.which("pdftotext"):
        print(f"{year} Act numbers: pdftotext isn't installed", flush=True)
        return 0
    data = load(year)
    bills, asked = data.setdefault("bills", {}), data.setdefault("asked", {})
    today = date.today()
    todo = [(k, u) for k, u in wanted(year).items()
            if not (k in bills and bills[k].get("url") == u)
            and not (k in asked and asked[k] > (today - timedelta(days=RETRY_DAYS)).isoformat())]
    if limit is not None:
        todo = todo[:limit]
    got = 0
    for k, url in todo:
        if out_of_time():
            break
        time.sleep(1)
        asked[k] = today.isoformat()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                pdf = r.read()
        except urllib.error.HTTPError:
            continue
        except Exception:  # noqa: BLE001 (tried again after a week)
            continue
        if pdf[:5] != b"%PDF-":
            continue
        try:
            t = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=pdf, capture_output=True,
                               timeout=60).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            continue
        act = act_of(t, k)
        if act and act.startswith(f"{year}-"):
            bills[k] = {"act": act, "url": url}
            got += 1
    if todo:
        os.makedirs(os.path.dirname(path(year)), exist_ok=True)
        with open(path(year) + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=0, sort_keys=True)
        os.replace(path(year) + ".tmp", path(year))
    print(f"{year} Act numbers: {got} read from enacted fiscal notes this run, {len(bills)} on file", flush=True)
    return got


def numbers(year):
    """{"SB173": "2026-532"} from data/al/<year>/acts.json."""
    return {k: v["act"] for k, v in (load(year).get("bills") or {}).items() if v.get("act")}


def check(year):
    """The Act numbers read here against the official copy's (bills.json's actNbr, 2023-26)."""
    try:
        official = {b["instrumentNbr"]: b.get("actNbr") for b in
                    json.load(open(os.path.join(P.DATA, str(year), "bills.json"), encoding="utf-8"))["bills"]}
    except (OSError, ValueError, KeyError):
        print("no official copy to compare with")
        return
    mine = numbers(year)
    same = [k for k, a in mine.items() if official.get(k) == a]
    differ = [(k, a, official.get(k)) for k, a in mine.items() if official.get(k) != a]
    laws = sum(1 for a in official.values() if a)
    print(f"{year}: {len(mine)} Act numbers from enacted fiscal notes; {len(same)} the same as the official copy's, "
          f"{len(differ)} differ; the official copy has {laws} bills with an Act number")
    for d in differ:
        print("  ", d)


if __name__ == "__main__":
    y = int(sys.argv[1])
    if "--check" not in sys.argv[2:] or "--fetch" in sys.argv[2:]:
        fetch(y)
    if "--check" in sys.argv[2:]:
        check(y)
