#!/usr/bin/env python3
"""Maine's floor roll calls by member from the Legislature's own PDFs, the same evening (2026-12-18), for the roll calls
Open States' bulk file doesn't have yet (it's rebuilt about once a day: states/me/openstates_source.py). Read in Maine's
own job before openstates_source.py, whose build() adds each saved roll call Open States lacks to the session's folder
(`merge()` below); once Open States has a roll call, its copy is the one kept.

Sources (legislature.maine.gov; robots.txt bars only the bill search pages and LawMakerWeb, which isn't opened):
- the House: the list of roll calls, /house/Documents/RollCalls?Legislature=132 (number, date, paper "LD 2116", motion),
  and the list of their PDFs, /house/Documents/RollCallPDF?Legislature=132 (/house/Repository/Documents/132/RollCalls/
  020.699.132R2.pdf: the legislative day, the roll call's number, the Legislature and session). A PDF lists every member
  as "Abdi, M.H." with Y (yea), N (nay), X (absent) or E (excused), and "Mr. Speaker"; read with pdftotext -raw.
- the Senate: /132nd-roll-calls ("# 955 (4-14-26) LD 307 - "title" (Motion: ENACTMENT)", linking /uploads/visual_edit/
  roll-call-955-ld-307.pdf). A PDF is a table of last names with an X under Yea, Nay, Abs or Exc; read with pdftotext
  -bbox, each X going to the column whose heading is nearest.
Each PDF's own totals (YES/NO/NV/EXC; YEA/NAY/ABSENT/EXCUSED) must equal its members' marks, else it isn't kept.

Only roll calls on LDs, of the sitting Legislature, that Open States' saved tables don't have, and only PDFs not read
before (data/me/rollcalls_<session>.json). The House and Senate lists are read each run while the Legislature is
meeting (January to June, or a roll call in the last ten days), else once a day. 2 s between requests.
Usage: python3 states/me/rollcalls.py [--minutes N] [--legislature 132]
"""
import html, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.me import profile as P

SITE = "https://legislature.maine.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
GAP = 2.0
HOUSE_LIST = SITE + "/house/Documents/RollCalls?Legislature={leg}"
HOUSE_PDFS = SITE + "/house/Documents/RollCallPDF?Legislature={leg}"
SENATE_LIST = SITE + "/{nth}-roll-calls"
VERSION = 1


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def path_of(key):
    return os.path.join(P.DATA, f"rollcalls_{key}.json")


def load(key):
    try:
        d = json.load(open(path_of(key), encoding="utf-8"))
        return d if d.get("version") == VERSION else {"version": VERSION, "calls": {}}
    except (OSError, ValueError):
        return {"version": VERSION, "calls": {}}


def save(key, d):
    os.makedirs(P.DATA, exist_ok=True)
    body = json.dumps(d, ensure_ascii=False, sort_keys=True, indent=0)
    try:
        if open(path_of(key), encoding="utf-8").read() == body:
            return
    except OSError:
        pass
    with open(path_of(key) + ".tmp", "w", encoding="utf-8") as f:
        f.write(body)
    os.replace(path_of(key) + ".tmp", path_of(key))


class Stop(Exception):
    pass


class Getter:
    def __init__(self):
        self.last, self.errors = 0.0, 0

    def __call__(self, url, binary=False):
        time.sleep(max(0.0, self.last + GAP - time.time()))
        self.last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=90) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                raise Stop(f"{url}: HTTP {e.code}")
            if e.code == 404:
                return None
            self.errors += 1
        except Exception as e:
            print(f"me roll calls: {url}: {type(e).__name__}", flush=True)
            self.errors += 1
        else:
            return body if binary else body.decode("utf-8", "replace")
        if self.errors >= 3:
            raise Stop("three failed requests")
        return None


def strip(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def ld_of(paper):
    """"LD 2116" -> "2116"; other papers (orders, nominations) -> None."""
    m = re.fullmatch(r"LD\s*0*(\d+)", (paper or "").strip(), re.I)
    return m.group(1) if m else None


# ---------------------------------------------------------------- the lists

def house_list(page):
    """{"699": {"date": "2026-03-30", "paper": "LD 2116", "motion": "ACC MAJ OTP AS AMENDED REP"}} from the House's list."""
    out = {}
    for row in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(tds) < 5:
            continue
        n, day, paper, _title, motion = (strip(x) for x in tds[:5])
        m = re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", day)
        if not (n.isdigit() and m):
            continue
        out[str(int(n))] = {"date": f"{m.group(3)}-{m.group(1)}-{m.group(2)}", "paper": paper, "motion": motion}
    return out


def house_pdfs(page, leg):
    """{"699": url} from the House's list of PDFs (only this Legislature's files: the 132nd's list also holds
    "001.001.133R1.pdf")."""
    out = {}
    for href in re.findall(r'href="(/house/Repository/Documents/\d+/RollCalls/[^"]+\.pdf)"', page, re.I):
        m = re.search(r"/(\d+)\.(\d+)\.(\d+)[RS]\d\.pdf$", href, re.I)
        if m and int(m.group(3)) == leg and int(m.group(2)):
            out[str(int(m.group(2)))] = SITE + html.unescape(href)
    return out


def senate_list(page):
    """{"955": {"date": "2026-04-14", "paper": "LD 307", "motion": "ENACTMENT", "pdf": url}} from the Senate's page (a
    roll call with two PDFs, one a corrected copy: the corrected one, else the first)."""
    out = {}
    for p in re.findall(r"<p\b[^>]*>(.*?)</p>", page, re.S):
        hrefs = re.findall(r'href="([^"]+\.pdf)"', p, re.I)
        t = strip(p)
        m = re.match(r"#\s*(\d+)\s*\((\d{1,2})-(\d{1,2})-(\d{2,4})\)\s*([A-Z]{2}\s*\d+)\s*-\s*(.*)$", t)
        if not (hrefs and m):
            continue
        y = int(m.group(4))
        y = y + 2000 if y < 100 else y
        motion = re.search(r"\(Motion:\s*(.+?)\)\s*$", m.group(6))
        href = next((h for h in hrefs if "correct" in h.lower()), hrefs[0])
        out[str(int(m.group(1)))] = {"date": f"{y:04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}",
                                     "paper": re.sub(r"\s+", " ", m.group(5)), "motion": motion.group(1).strip() if motion else "",
                                     "pdf": href if href.startswith("http") else SITE + html.unescape(href)}
    return out


# ---------------------------------------------------------------- the PDFs

def pdftotext(data, *args):
    try:
        return subprocess.run(["pdftotext", *args, "-enc", "UTF-8", "-", "-"], input=data, capture_output=True,
                              timeout=120).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return None


CODE = {"Y": "Yea", "N": "Nay", "X": "Absent", "E": "Excused"}


def house_pdf(data):
    """A House roll call PDF -> {"n", "ld", "date", "motion", "yes", "no", "absent", "excused", "result", "votes":
    [["Y", "Abdi, M.H."], ...]}, or None when unreadable or its totals don't match its members' marks."""
    t = pdftotext(data, "-raw")
    if not t:
        return None
    head = re.search(r"ROLL CALL NO\.\s*(\d+)", t)
    ld = re.search(r"^LD\s*(\d+)\b", t, re.M)
    day = re.search(r"DATE:\s*(\d{1,2})/(\d{1,2})/(\d{4})", t)
    motion = re.search(r"MOTION:\s*(.+?)\s+VOTES REQUIRED", t)
    tot = re.search(r"YES:\s*(\d+)\s+NO:\s*(\d+)\s+NV:\s*(\d+)\s+EXC DAY:\s*(\d+)\s+EXC VOTE:\s*(\d+)", t)
    res = re.search(r"MOTION:\s*(PREVAILS|FAILS)", t)
    vacant = re.search(r"VACANT:\s*(\d+)", t)
    if not (head and day and tot):
        return None
    votes = []
    body = t[tot.end():]
    body = body[body.find("\n") + 1:]
    for line in body.split("\n"):
        line = line.strip()
        if re.match(r"EXCUSED|RESTRICTED|VACANT|^\d+$", line) or not line:
            if re.match(r"EXCUSED|RESTRICTED|VACANT", line):
                break
            continue
        parts = re.split(r"(?:^|\s)([YNXE])\s+(?=[A-Z])", line)
        if len(parts) < 3:
            # (a name that ran onto the next line: "Schmersal-Burgess," then "T.L.")
            if votes and votes[-1][1].endswith(","):
                votes[-1][1] += " " + line
            continue
        for code, name in zip(parts[1::2], parts[2::2]):
            votes.append([code, name.strip()])
    counts = {c: sum(1 for v in votes if v[0] == c) for c in CODE}
    y, n, nv, exd, exv = (int(x) for x in tot.groups())
    if (counts["Y"], counts["N"], counts["X"] + counts["E"]) != (y, n, nv + exd + exv):
        return None
    return {"n": head.group(1), "ld": ld.group(1) if ld else None,
            "date": f"{day.group(3)}-{int(day.group(1)):02d}-{int(day.group(2)):02d}",
            "motion": motion.group(1).strip() if motion else "", "yes": y, "no": n, "absent": counts["X"], "excused": counts["E"],
            "vacant": int(vacant.group(1)) if vacant else 0, "result": {"PREVAILS": 1, "FAILS": 0}.get(res.group(1)) if res else None, "votes": votes}


MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september",
                                      "october", "november", "december"), 1)}


def senate_pdf(data):
    """A Senate roll call PDF -> the same shape as house_pdf()'s, names as the PDF writes them ("Talbot Ross")."""
    t = pdftotext(data, "-bbox")
    if not t:
        return None
    words = [(float(a), float(b), float(c), html.unescape(w)) for a, b, c, w in
             re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>', t)]
    text = " ".join(w for *_, w in words)
    day = re.search(r"DATE:\s*([A-Z][a-z]+)\.?\s+(\d{1,2}),\s*(\d{4})", text)
    # (Each total on its own: the words of a line can come in another order, "ABSENT: 0 Yea Nay Abs Exc EXCUSED: 2".)
    tot = [re.search(rf"\b{w}:\s*(\d+)", text) for w in ("YEA", "NAY", "ABSENT", "EXCUSED")]
    tot = tot if all(tot) else None
    res = re.search(r"MOTION:\s*(PREVAILS|FAILS)", text)
    ld = re.search(r"\bLD\s*(\d+)\b", text)
    q = re.search(r"Question:\s*(.+?)\s+YEA:", text)
    n = re.search(r"ROLL CALL\s*#\s*(\d+)", text)
    if not (day and tot and day.group(1).lower() in MONTHS):
        return None
    heads = [(w, (a + c) / 2, b) for a, b, c, w in words if w in ("Yea", "Nay", "Abs", "Exc")]
    if len(heads) < 4:
        return None
    top = min(b for _, _, b in heads)
    rows = {}
    for a, b, c, w in words:
        if b <= top + 2:
            continue
        rows.setdefault(round(b), []).append((a, c, w))
    votes = []
    for y_ in sorted(rows):
        row = sorted(rows[y_])
        # (The totals share the last row of names: "Harrington X TOTALS => 21 13 0 1".)
        end = next((i for i, (*_, w) in enumerate(row) if w.startswith("TOTALS")), None)
        if end is not None:
            row = row[:end]
        # (Each name, then its X under one of the four headings; a name with no mark, a vacant seat, is left out.)
        name, cur = [], None
        for a, c, w in row:
            if w != "X":
                name.append(w)
                continue
            if name:
                cur = [None, " ".join(name)]
                votes.append(cur)
                name = []
            if cur is not None and cur[0] is None:
                col = min(heads, key=lambda h: abs(h[1] - (a + c) / 2))[0]
                cur[0] = {"Yea": "Y", "Nay": "N", "Abs": "X", "Exc": "E"}[col]
        if end is not None:
            break
    votes = [v for v in votes if v[0]]
    counts = {c: sum(1 for v in votes if v[0] == c) for c in CODE}
    y, nn, ab, ex = (int(m.group(1)) for m in tot)
    if (counts["Y"], counts["N"], counts["X"], counts["E"]) != (y, nn, ab, ex):
        return None
    return {"n": n.group(1) if n else None, "ld": ld.group(1) if ld else None,
            "date": f"{day.group(3)}-{MONTHS[day.group(1).lower()]:02d}-{int(day.group(2)):02d}",
            "motion": q.group(1).strip() if q else "", "yes": y, "no": nn, "absent": ab, "excused": ex,
            "result": {"PREVAILS": 1, "FAILS": 0}.get(res.group(1)) if res else None, "votes": votes}


# ---------------------------------------------------------------- members

def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def roster_match(roster, house, name, speaker=None):
    """A roll call's name -> the member's id, or None. roster: [(id, house "H"/"S", family name, given name)]. "Abdi, M.H."
    (House: last name, initials), "Talbot Ross" (Senate: last name; "Moore, M." where two share it); "Mr. Speaker" /
    "Madam Speaker" is `speaker` (the Speaker's id)."""
    if re.match(r"(?:Mr\.|Madam)\s+(?:Speaker|President)", name, re.I):
        return speaker
    last, _, inits = name.partition(",")
    key = norm(last)
    first = norm(inits)[:1]
    mine = [r for r in roster if r[1] == house]
    hits = [r for r in mine if norm(r[2]) == key]
    if not hits:
        parts = {norm(x) for x in re.split(r"[- ]", last) if norm(x)}
        hits = [r for r in mine if parts & {norm(x) for x in re.split(r"[- ]", r[2] or "") if norm(x)}]
    if len(hits) > 1 and first:
        hits = [r for r in hits if norm(r[3])[:1] == first] or hits
    return hits[0][0] if len(hits) == 1 else None


# ---------------------------------------------------------------- the download

def sitting(today=None):
    """The session key of the Legislature sitting today: a Legislature convenes in early December of an even year."""
    today = today or date.today()
    return today.year + 1 if today.year % 2 == 0 and today.month == 12 else P.session_of(today.year)


def known(key):
    """{("H", "699"), ("S", "955")}: the roll calls the source's saved records have for the Legislature (the
    Legislature's own services' since 2026-12-30, states/me/official_source.py; else Open States' saved tables)."""
    if P.SOURCE == "official":
        from states.me import official_source as OF
        raw = OF.read_json(OF.raw_path(key))
        if raw and raw.get("rollcalls"):
            items = {k for k, it in (raw.get("items") or {}).items() if it.get("LDNum")}
            rcs = [r for r in raw["rollcalls"].values() if str(r.get("LegislativeItemID")) in items and r.get("Chamber") in ("H", "S")]
            return ({(r["Chamber"], str(r.get("SerialNumber"))) for r in rcs},
                    max(((r.get("RollcallDateTime") or "")[:10] for r in rcs), default=""))
    from states.me import openstates_source as OS
    t = OS.read_json(OS.tables_path(key)) or {}
    out = set()
    for v in (t.get("votes") or {}).values():
        h = {"lower": "H", "upper": "S"}.get(v.get("org"))
        m = re.search(r"(\d+)", v.get("identifier") or "")
        if h and m:
            out.add((h, str(int(m.group(1)))))
    return out, max((v.get("date") or "" for v in (t.get("votes") or {}).values()), default="")


def fetch(minutes=4, leg=None):
    deadline = time.time() + minutes * 60
    key = 2025 + 2 * (leg - 132) if leg else sitting()
    leg = P.legislature(key)
    d = load(key)
    calls = d.setdefault("calls", {})
    # (A PDF that couldn't be read, by its address: not read again unless the address changes, a corrected copy.)
    bad = d.setdefault("bad", {})
    have, newest = known(key)
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    meeting = now.month <= 6 or newest >= (now.date() - timedelta(days=10)).isoformat() or \
        max((c.get("date") or "" for c in calls.values()), default="") >= (now.date() - timedelta(days=10)).isoformat()
    if not meeting and d.get("listed", "")[:10] == now.date().isoformat():
        print(f"me roll calls {leg}: lists read today already (not meeting)", flush=True)
        return
    get = Getter()
    lists = {}
    try:
        page = get(HOUSE_LIST.format(leg=leg))
        lists["H"] = house_list(page) if page else {}
        page = get(SENATE_LIST.format(nth=ordinal(leg)))
        lists["S"] = senate_list(page) if page else {}
        d["listed"] = now.isoformat(timespec="seconds")
        wanted = [(h, n, x) for h, rows in lists.items() for n, x in rows.items()
                  if ld_of(x["paper"]) and (h, n) not in have and f"{h}{n}" not in calls]
        print(f"me roll calls {leg}: House {len(lists['H'])}, Senate {len(lists['S'])} listed; {len(have)} in Open States' "
              f"file; {len(wanted)} on LDs to read", flush=True)
        # (Open States' file should hold most roll calls up to its newest day: if it holds few of them, its numbers are
        # written some new way, and every PDF would be read again. Stop and say so instead.)
        older = {(h, n) for h, rows in lists.items() for n, x in rows.items() if ld_of(x["paper"]) and x["date"] < newest}
        if len(older) >= 20 and len(older & have) < len(older) / 2:
            print(f"me roll calls {leg}: Open States' file has only {len(older & have)} of the {len(older)} roll calls on LDs "
                  f"before {newest}: its numbers aren't read right (known()); nothing read", flush=True)
            wanted = []
        pdfs = {}
        if any(h == "H" for h, _, _ in wanted):
            page = get(HOUSE_PDFS.format(leg=leg))
            pdfs = house_pdfs(page, leg) if page else {}
        n_read = 0
        for h, n, x in sorted(wanted, key=lambda w: (w[2]["date"], int(w[1]))):
            if time.time() > deadline:
                print(f"me roll calls {leg}: out of time; the rest next run", flush=True)
                break
            url = x.get("pdf") if h == "S" else pdfs.get(n)
            if not url or bad.get(f"{h}{n}") == url:
                continue
            data = get(url, binary=True)
            if not data or not data.startswith(b"%PDF"):
                continue
            got = (senate_pdf if h == "S" else house_pdf)(data)
            if not got or (got["n"] and str(int(got["n"])) != n) or (got["ld"] and got["ld"] != ld_of(x["paper"])):
                print(f"me roll calls {leg}: {h} {n} ({url}) unreadable or not the one listed; skipped", flush=True)
                bad[f"{h}{n}"] = url
                continue
            got.update({"house": h, "n": n, "ld": ld_of(x["paper"]), "date": got["date"] or x["date"],
                        "motion": x["motion"] or got["motion"], "pdf": url})
            calls[f"{h}{n}"] = got
            n_read += 1
        print(f"me roll calls {leg}: {n_read} read", flush=True)
    except Stop as e:
        print(f"me roll calls {leg}: stopped ({e}); the rest next run", flush=True)
    # (Roll calls Open States has had for a month are no longer needed here.)
    month = (now.date() - timedelta(days=30)).isoformat()
    for k in [k for k, c in calls.items() if (c["house"], c["n"]) in have and c["date"] < month]:
        del calls[k]
    save(key, d)


# ---------------------------------------------------------------- the merge (openstates_source.build())

def history_line(c):
    """The roll call's line as the Legislature's history writes it (Open States' copy, a day later, has the same)."""
    if c["house"] == "H":
        vacant = f" - Vacant {c['vacant']}" if c.get("vacant") else ""
        return f"ROLL CALL NO. {c['n']} (Yeas {c['yes']} - Nays {c['no']} - Absent {c['absent']} - Excused {c['excused']}{vacant})"
    return f"Roll Call Ordered Roll Call Number {c['n']} Yeas {c['yes']} - Nays {c['no']} - Excused {c['excused']} - Absent {c['absent']}"


def merge(key, bills, vote_files, os_votes, roster, speaker, person):
    """Adds the saved roll calls of the Legislature starting in `key` that Open States' tables (os_votes: their roll calls
    as {(house, number)} and {(house, date, LD, yeas, nays)}) don't have to the session's records: a vote file each, the
    bill's "votes" entry, and its history line when the history lacks it. bills: {"LD2116": record}; roster and speaker as
    roster_match() takes them; person(pid, house, name) makes the person's file. Returns the number added."""
    by_num, by_tally = os_votes
    leg = P.legislature(key)
    n = 0
    for k, c in sorted(load(key).get("calls", {}).items(), key=lambda kv: (kv[1]["date"], int(kv[1]["n"]))):
        h, ld = c["house"], c["ld"]
        b = bills.get(f"LD{ld}")
        if not b or (h, c["n"]) in by_num or (h, c["date"], ld, c["yes"], c["no"]) in by_tally:
            continue
        rid = 1_000_000 * leg + (600_000 if h == "S" else 500_000) + int(c["n"])
        members = []
        for code, name in c["votes"]:
            pid = roster_match(roster, h, name, speaker) or f"me:{h}:{name}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"Y": 1, "N": 2}.get(code, 3), "vote_text": CODE.get(code, "Absent")})
        roll = {"roll_call_id": rid, "bill_id": b.get("bill_id"), "date": c["date"], "desc": f"{c['motion']} RC #{c['n']}",
                "yea": c["yes"], "nay": c["no"], "nv": 0, "absent": c["absent"] + c["excused"],
                "total": c["yes"] + c["no"] + c["absent"] + c["excused"],
                "passed": c["result"] if c["result"] is not None else int(c["yes"] > c["no"]), "chamber": h, "chamber_id": 0,
                "identifier": f"{h}-RC {c['n']}", "state_link": c["pdf"], "source": "legislature"}
        vote_files[rid] = dict(roll, votes=members)
        b["votes"] = sorted((b.get("votes") or []) + [roll], key=lambda r: (r.get("date") or "", r["roll_call_id"]))
        hist = b.setdefault("history", [])
        said = any(a.get("chamber") == h and a.get("date") == c["date"] and
                   re.search(rf"ROLL CALL (?:NO\.|Number)\s*{c['n']}V?\b", a.get("action") or "", re.I) for a in hist)
        if not said:
            hist.append({"date": c["date"], "action": history_line(c), "chamber": h, "chamber_id": 0, "importance": 0})
            hist.sort(key=lambda a: a.get("date") or "")  # (stable: the line goes after the day's others)
            b["status_date"] = max(b.get("status_date") or "", c["date"])
        n += 1
    return n


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 4
    leg = int(argv[argv.index("--legislature") + 1]) if "--legislature" in argv else None
    fetch(minutes, leg)


if __name__ == "__main__":
    main(sys.argv[1:])
