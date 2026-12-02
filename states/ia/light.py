"""Iowa's light history (states/light.py, states/LIGHT.md): the General Assemblies before the shared window (the 86th,
2015-16, to the 89th, 2021-22), from Open States' bulk JSON files (public domain), the same files and reader
(states/openstates_bulk.py's fetch() and api_shape()) that made 2023-24's first copy, into <year>/openstates/, which
convert.py reads when a General Assembly has no history pages. Never legis.iowa.gov: its bot check ends a run after
about 45 requests, and its history pages are one request a bill.

A file's name carries an id listed only on open.pluralpolicy.com/data/session-json/ (the owner's login), so each session
needs its name in states/ia/light_bulk.json, {"2015": "IA_2015-2016_json_<id>.zip"}, before it's read: a separate file
from bulk.json, whose every entry the daily download imports into the live data. One request a session."""
import io, json, os, re, sys, zipfile
from datetime import date
from states import window as W

SOURCE = "Open States bulk JSON (data.openstates.org/json/latest/, public domain), as Iowa's 2023-24"
HERE = os.path.dirname(os.path.abspath(__file__))
# Two-year General Assemblies, named by their first year.
SESSIONS = [y for y in range(2015, W.first_session()) if y % 2]
# The 86th (2015-16) from LegiScan's dataset (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States has no bulk
# file for it.
LEGISCAN = {2015}


def source(session):
    from states import legiscan_records as LR
    return LR.SOURCE if session in LEGISCAN else SOURCE


def records(session, data, P):
    """LegiScan's years; None for the others (the converter reads the Open States files)."""
    from states import legiscan_records as LR
    if session not in LEGISCAN:
        return None
    return LR.records("ia", session, data, P)  # (settle() runs after it: states/light.py)


# ---- What LegiScan leaves at the governor's desk (2026-11-30, the owner: not "no decision recorded" when the state's own
# record says): the 86th's last 34 bills sent to Governor Branstad (April 29 to May 13, 2016) have no outcome in LegiScan.
# Iowa's own "Disposition of Bills" lists (two pages, the same as states/ia/fetch.py's read_lists()) give each bill's last
# action ("Signed by Governor. ..."). Read only on GitHub (legis.iowa.gov's bot check; never from the owner's computer).
SITE = "https://www.legis.iowa.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"


def dispositions(session, data):
    """{bill: (last action, day)} from the General Assembly's two Disposition of Bills pages, saved once into
    <session>/disposition.json; {} when they can't be read (or off GitHub)."""
    import html, time, urllib.request
    path = os.path.join(data, str(session), "disposition.json")
    try:
        return {k: tuple(v) for k, v in json.load(open(path)).items()}
    except (OSError, ValueError):
        pass
    if not os.environ.get("GITHUB_ACTIONS"):
        print(f"ia {session}: Disposition of Bills not read (only on GitHub's runs: legis.iowa.gov's bot check)", flush=True)
        return {}
    ga = 86 + (session - 2015) // 2
    out = {}
    for house in ("H", "S"):
        try:
            req = urllib.request.Request(f"{SITE}/legislation/billTracking/billDisposition?ga={ga}&chamberID={house}",
                                         headers={"User-Agent": AGENT})
            page = urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace")
        except Exception as e:
            print(f"ia {session}: Disposition of Bills ({house}) unreadable: {e}", flush=True)
            return {}
        a = page.find('<table class="standard divideVert sortable"')
        table = page[a:page.find("</table>", max(a, 0)) + 8] if a >= 0 else ""
        for m in re.finditer(r"<tr>\s*<td><a[^>]*>([^<]+)</a></td>\s*<td[^>]*>(.*?)</td>\s*<td>([^<]*)</td>", table, re.S):
            last = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
            d = re.match(r"(\d\d)/(\d\d)/(\d{4})", m.group(3).strip())
            out[re.sub(r"\s+", "", m.group(1)).upper()] = (last, f"{d.group(3)}-{d.group(1)}-{d.group(2)}" if d else "")
        time.sleep(6)
    if out:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(out, open(path, "w"))
    print(f"ia {session}: Disposition of Bills: {len(out)} bills listed", flush=True)
    return out


def settle(session, recs, data):
    """Bills at the governor's desk (stage 4) take the outcome the Disposition of Bills states: signed or law without a
    signature (5, its day as the law's), vetoed (6). Others stay as they are."""
    if not any(r.get("stage") == 4 for r in recs or []):
        return
    disp = dispositions(session, data)
    n = 0
    for r in recs or []:
        if r.get("stage") != 4:
            continue
        last, day = next((disp[k] for k in r.get("nums") or [] if k in disp), ("", ""))
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        if re.search(r"\bSigned by Governor|\bwithout (?:the )?Governor.s signature|Became law", last, re.I):
            r["stage"], kd[5] = 5, day or kd[5]
            m = re.search(r"\bChapter (\d+)", last)
            if m:
                r["chapter"] = int(m.group(1))
        elif re.search(r"\bVetoed\b", last, re.I) and not re.search(r"item veto", last, re.I):
            r["stage"], kd[6] = 6, day or kd[6]
        else:
            continue
        r["keyDates"] = kd
        n += 1
    if disp:
        left = sum(1 for r in recs or [] if r.get("stage") == 4)
        print(f"ia {session}: {n} outcomes from the Disposition of Bills; {left} still with none", flush=True)


def fetch(session, data):
    if session in LEGISCAN:
        from states import legiscan_records as LR
        return LR.fetch("ia", session, data)
    from states import openstates_bulk as OB
    try:
        names = json.load(open(os.path.join(HERE, "light_bulk.json"), encoding="utf-8"))
    except (OSError, ValueError):
        names = {}
    name = names.get(str(session))
    if not name:
        print(f"ia {session}: no bulk file named in states/ia/light_bulk.json (the owner looks it up on "
              f"open.pluralpolicy.com/data/session-json/)", flush=True)
        return False
    try:
        z = zipfile.ZipFile(io.BytesIO(OB.fetch(name)))
        bills = json.loads(z.read(next(n for n in z.namelist() if n.endswith("_bills.json"))))
    except Exception as e:
        print(f"ia {session}: {name} unreadable ({type(e).__name__}: {e})", flush=True)
        return False
    folder = os.path.join(data, str(session))
    out = os.path.join(folder, "openstates")
    os.makedirs(out, exist_ok=True)
    keep = re.compile(OB.KEEP["ia"] + r" ?\d+$")
    n = 0
    for b in bills:
        if keep.match(b.get("identifier") or ""):
            OB.save(OB.api_shape(b), os.path.join(out, b["identifier"].replace(" ", "") + ".json"))
            n += 1
    OB.save({"complete": True, "bulk": name, "done": date.today().isoformat()}, os.path.join(folder, "openstates.json"))
    print(f"ia {session}: {n} bills from {name}", flush=True)
    return n > 0
