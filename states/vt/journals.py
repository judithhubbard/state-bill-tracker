#!/usr/bin/env python3
"""Vermont's floor roll calls member by member, from the House and Senate Journals (2026-12-18, the owner's approval;
replacing LegiScan's roll calls).

The Legislature's API (states/vt/fetch_api.py) gives each bill's roll calls as tallies only ("RollCallVotes": chamber,
day, "Which was agreed to on a Roll Call [Passed -- Needed 69 of 138 to Pass -- Yeas = 87, Nays = 51]"); the journal of
that day prints the names: /Documents/<biennium>/Docs/JOURNAL/hj250206.pdf (the House, February 6, 2025, biennium 2025-26)
and sj250225.pdf (the Senate). robots.txt allows /Documents/ ("Crawl-delay: 30"; states/vt/site.py).

- The House: "... was decided in the affirmative. Yeas, 87. Nays, 51." then "Those who voted in the affirmative are:",
  "Those who voted in the negative are:" and "Those members absent with leave of the House and not voting are:", each a
  list of "Surname of Town" in three columns ("Morgan, L. of Milton" where two share a surname and town; a town too long
  for its column runs onto the next line: "Burkhardt of South" / "Burlington"; "*" marks a member who explained the vote).
- The Senate: "... was agreed to on a roll call, Yeas 18, Nays 12." then "Those Senators who voted in the affirmative were:
  Baruth, Bongartz, ... White." and "... in the negative were: ...", surnames only ("Ram Hinsdale"), and those absent.
Each list's length has to equal its tally, or the roll call isn't used (`parse()` keeps the problem).

Only the journals of the days the API names a roll call are read (about 90 a biennium for each house together), newest
first, one request every 30.5 seconds within --minutes. A journal is kept as text (data/vt/journals/<biennium>/
hj250206.txt.gz, pdftotext's reading order, which reads the columns one after another), with its Last-Modified in
file_times.json. Journals are sometimes reissued months later, so each is asked again with If-Modified-Since (a 304 when
unchanged): weekly for its first 60 days, monthly for a year, then yearly; and weekly while a roll call the API names
that day isn't found in it (a journal posted before the day's last pages, or one the API dates differently), for 90
days. A journal not posted yet (404) is asked again after 12 hours for its first two weeks, then weekly.

roll_calls(biennium) -> {("H", "2025-02-06"): [{"bill", "yeas", "nays", "yes", "no", "absent", "ok", "why"}]}, names as
printed; `match()` ties each to the Legislature's members (states/vt/members.py) by surname and town.
Usage: python3 states/vt/journals.py [--minutes 8] [biennium ...]
"""
import glob, gzip, json, os, re, subprocess, sys, tempfile, time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.vt import profile as P
from states.vt import site as SITE

FOLDER = os.path.join(P.DATA, "journals")
API = os.path.join(P.DATA, "api")
TALLY = re.compile(r"Yeas\s*=\s*(\d+),\s*Nays\s*=\s*(\d+)")
DAY = 86400


def _mdy(s):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def name_of(house, day):
    """("H", "2025-02-06") -> "hj250206"."""
    return ("hj" if house == "H" else "sj") + day[2:4] + day[5:7] + day[8:10]


def api_calls(biennium):
    """The roll calls the API lists: [(bill number "H.141", house, day, FullStatus without brackets, yeas, nays)]."""
    out = []
    for f in sorted(glob.glob(os.path.join(API, str(biennium), "bills", "*.json"))):
        try:
            b = json.load(open(f, encoding="utf-8")).get("bill") or {}
        except (OSError, ValueError):
            continue
        for r in b.get("RollCallVotes") or []:
            h = {"House": "H", "Senate": "S"}.get(r.get("Chamber"))
            day = _mdy(r.get("StatusDate"))
            full = re.sub(r"\s+", " ", (r.get("FullStatus") or "").replace("[", "").replace("]", "")).strip()
            m = TALLY.search(full)
            if h and day and m:
                out.append((b.get("BillNumber"), h, day, full, int(m.group(1)), int(m.group(2))))
    return out


def wanted(biennium):
    """{(house, day)} of the journals with a roll call the API names."""
    return {(h, d) for _, h, d, _, _, _ in api_calls(biennium)}


def _times(biennium):
    try:
        return json.load(open(os.path.join(FOLDER, str(biennium), "file_times.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_times(biennium, t):
    path = os.path.join(FOLDER, str(biennium), "file_times.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(t, f, indent=0, sort_keys=True)
    os.replace(path + ".tmp", path)


def text_path(biennium, name):
    return os.path.join(FOLDER, str(biennium), f"{name}.txt.gz")


def journal_text(biennium, name):
    try:
        with gzip.open(text_path(biennium, name), "rt", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def pdf_text(pdf):
    """The PDF's text in reading order (pdftotext without -layout reads each column through)."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        try:
            return subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True,
                                  timeout=300).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            return ""


def due(biennium, house, day, t, missing, now):
    """Why the journal should be asked for now ("new", "missing", "recheck"), or None."""
    name = name_of(house, day)
    have = os.path.exists(text_path(biennium, name))
    age = (date.fromtimestamp(now) - date.fromisoformat(day)).days
    if not have:
        miss = t.get(name + ":miss") or 0
        if miss and now - miss < (DAY / 2 if age <= 14 else 7 * DAY):
            return None
        return "new"
    checked = t.get(name + ":checked") or 0
    if missing and age <= 90 and now - checked > 7 * DAY:
        return "missing"
    every = 7 * DAY if age <= 60 else 30 * DAY if age <= 400 else 365 * DAY
    return "recheck" if now - checked > every else None


def fetch(bienniums, minutes=8):
    stop = time.time() + minutes * 60
    now = time.time()
    today = date.today().isoformat()
    new, missing_, checks = [], [], []
    for bien in bienniums:
        t = _times(bien)
        unfound = set(unmatched(bien))
        for h, day in wanted(bien):
            if day > today:
                continue
            why = due(bien, h, day, t, (h, day) in unfound, now)
            if why == "new":
                new.append((day, bien, h))
            elif why == "missing":
                missing_.append((day, bien, h))
            elif why == "recheck":
                checks.append((t.get(name_of(h, day) + ":checked") or 0, day, bien, h))
    # New journals first, newest first; then the ones missing a roll call, newest first; then the rechecks, the longest
    # unchecked first.
    order = [(b, h, d, "new") for d, b, h in sorted(new, reverse=True)] + \
            [(b, h, d, "missing") for d, b, h in sorted(missing_, reverse=True)] + \
            [(b, h, d, "recheck") for _, d, b, h in sorted(checks)]
    got = same = missing = 0
    try:
        for bien, h, day, why in order:
            if not SITE.left(stop):
                break
            t = _times(bien)
            name = name_of(h, day)
            since = t.get(name + ":lm") if why != "new" else None
            status, body, lm = SITE.get(f"/Documents/{bien}/Docs/JOURNAL/{name}.pdf", since=since)
            if status == 200 and body and body[:4] == b"%PDF":
                txt = pdf_text(body)
                if txt.strip():
                    path = text_path(bien, name)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    if txt != journal_text(bien, name):
                        with gzip.open(path + ".tmp", "wt", encoding="utf-8") as f:
                            f.write(txt)
                        os.replace(path + ".tmp", path)
                        got += 1
                    else:
                        same += 1
                    t[name + ":lm"] = lm
                    t[name + ":checked"] = int(time.time())
                    t.pop(name + ":miss", None)
            elif status == 304:
                t[name + ":checked"] = int(time.time())
                same += 1
            elif status == 404:
                t[name + ":miss"] = int(time.time())
                missing += 1
            _save_times(bien, t)
    except SITE.Refused as e:
        print(f"vt journals: {e}; stopping for this run", file=sys.stderr)
    left = max(0, len(order) - got - same - missing)
    print(f"vt journals: {got} read, {same} unchanged, {missing} not posted yet; {left} left for later runs", file=sys.stderr)


# ---- Reading a journal ----

NOISE = re.compile(r"^(?:\d+|\*|JOURNAL OF THE (?:HOUSE|SENATE)|(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY),? .*\d{4}"
                   r"|Printed on 100% Recycled Paper)$")
HOUSE_LIST = re.compile(r"^(?:Those|The)(?: members?)? (?:who voted in the (affirmative|negative)|(?:members? )?absent with leave of"
                        r" the House and not voting)\s+(?:are|were|is|was):\s*(.*)$")
SENATE_LIST = re.compile(r"(?:Those Senators|The Senator) (?:who voted in the (affirmative|negative)|[^:.]*?(?:absent|not voting)[^:.]*?)"
                         r"\s+(?:are|were|is|was):")
# A tie the Lieutenant Governor broke: "There being a tie, the Secretary took the casting vote of the President, who
# voted “Nay”." (H.772 of 2026, 15-16 in the API: 15 senators each way.)
CASTING = re.compile(r"casting vote of the President,? who\s+voted\s+[“\"']?(Yea|Nay)", re.I)
H_TALLY = re.compile(r"Yea?s,?\s*(\d+)\.\s*Nays[.,]?\s*(\d+)\.")
S_TALLY = re.compile(r"Yea?s,?\s*(\d+)\s*,?\s*Nays[.,]?\s*(\d+)\b")  # ("Yeas 16 , Nays 13 (3/4ths ...", "Yeas, 29 Nays 0 (")
BILL = re.compile(r"(?<![A-Za-z.])([HS])\.\s?(\d{1,4})\b")


def _bill_before(lines, i):
    """The bill whose business a roll call is in: the last "H. 141" heading (a line of its own) or "S. 68. An act ..."
    before it, else the last bill named."""
    named = None
    for j in range(i, -1, -1):
        s = lines[j].strip()
        m = re.fullmatch(r"([HS])\.\s?(\d{1,4})\.?", s) or re.match(r"([HS])\.\s?(\d{1,4})\.\s+An act\b", s)
        if m:
            return f"{m.group(1)}.{int(m.group(2))}"
        if not named:
            m = BILL.search(s)
            if m:
                named = f"{m.group(1)}.{int(m.group(2))}"
    return named


def parse(txt, house):
    """The journal's roll calls: [{"bill", "yeas", "nays", "yes", "no", "absent", "ok", "why"}]."""
    lines = (txt or "").replace("\f", "\n").split("\n")
    return _parse_house(lines) if house == "H" else _parse_senate(lines)


def _parse_house(lines):
    out = []
    i = 0
    cur = None
    while i < len(lines):
        s = lines[i].strip()
        m = HOUSE_LIST.match(s)
        if m:
            kind = {"affirmative": "yes", "negative": "no"}.get(m.group(1) or "", "absent")
            if kind == "yes" or cur is None:
                tm = None
                for j in range(i - 1, max(-1, i - 12), -1):
                    tm = H_TALLY.search(" ".join(x.strip() for x in lines[j:i]))
                    if tm:
                        break
                cur = {"bill": _bill_before(lines, i), "yeas": int(tm.group(1)) if tm else None,
                       "nays": int(tm.group(2)) if tm else None, "yes": [], "no": [], "absent": []}
                out.append(cur)
            names, pending = [], []
            rest = m.group(2).strip()
            if rest and not re.match(r"(?i)None\.?$", rest):
                names.append(rest)
            i += 1
            while i < len(lines):
                s = lines[i].strip()
                if HOUSE_LIST.match(s) or re.match(r"^(?:Rep\.|Reps\.|Pending|Thereupon|The |Which |On motion|Speaker|“|\")", s):
                    break
                if not s or NOISE.match(s):
                    i += 1
                    continue
                if re.match(r"(?i)None\.?$", s):
                    i += 1
                    continue
                if NAME.match(s) and len(s) <= 45:
                    names.append(s)
                    if names[-1].rstrip(" *").endswith(" of") or _partial(names[-1]):
                        pending.append(len(names) - 1)
                elif names and len(s) <= 30 and (names[-1].rstrip(" *").endswith(" of") or TAIL.match(s)):
                    # The rest of a town a column wrapped: after its name, or at the top of the next column (pdftotext
                    # reads "Krasnow of South" at a column's foot and "Burlington" a few lines on, H.955 of 2026). It goes
                    # to the latest name still waiting for one; a list's count of names never changes.
                    k = len(names) - 1 if names[-1].rstrip(" *").endswith(" of") else (pending[-1] if pending else None)
                    if k is not None:
                        names[k] = names[k].rstrip(" *") + " " + s
                        if k in pending:
                            pending.remove(k)
                else:
                    break  # (a line that isn't a name: the list has ended)
                i += 1
            cur[kind] = [re.sub(r"\s*\*\s*$", "", n).strip() for n in names]
            if kind == "absent":
                cur = None
            continue
        i += 1
    for r in out:
        _check(r)
    return out


# A member as the House lists them: "Scheu of Middlebury", "Morgan, L. of Milton", "Waters Evans of Charlotte",
# "Carris-Duncan of" (the town on the next line), "O'Brien of Tunbridge *".
NAME = re.compile(r"^[A-Z][A-Za-z'’\-]+(?: [A-Z][A-Za-z'’\-]+)?(?:, [A-Z]\.)? of(?: [A-Z].*)?$")
# Words a town's name continues after when its column wrapped it ("South" / "Burlington", "St. Albans" / "Town"), and
# what can follow them.
PARTIAL = ("South", "North", "East", "West", "St. Albans", "Rutland", "Barre", "Newport", "St.", "Grand", "Fair", "Isle")
TAIL = re.compile(r"^(?:Burlington|Town|City|Junction|Montpelier|Albans(?: Town| City)?|Hero|Haven|Isle|Johnsbury|"
                  r"Isle La Motte|Windsor|Hartland|Fairfield|Ryegate|Wallingford|Bennington|Londonderry|Hampton|"
                  r"Woodstock|Hero|Barnet|Dummerston|Haven|Reading|Calais|Burke|Poultney|Pownal|Brookfield|Dorset)"
                  r"\s*\*?$")


def _partial(name):
    return name.rstrip(" *").endswith(PARTIAL)


def _sname(n):
    """A senator's name as a list prints it, without "*" (an explanation of vote follows) or "(presiding)"."""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)|\*", " ", n)).strip()


def _parse_senate(lines):
    text = "\n".join(l for l in (x.strip() for x in lines) if not NOISE.match(l))
    out = []
    cur = None
    for m in SENATE_LIST.finditer(text):
        kind = {"affirmative": "yes", "negative": "no"}.get(m.group(1) or "", "absent")
        tail = text[m.end():]
        end = tail.find(".")
        # (A list ends with a period; "Ram Hinsdale" has none. Initials, "Morgan, L.", would: none in the Senate since 2023.)
        names = [_sname(n) for n in tail[:end if end >= 0 else len(tail)].split(",")]
        if any(len(n.split()) > 3 for n in names):
            # A list whose period was left off ("The Senator absent and not voting was: Morley" then "Adjournment",
            # 2026-02-11): it ends at the first line not ending with a comma.
            cut = re.search(r"\S[^,\n]*\n", tail.lstrip())
            seg = tail.lstrip()[:cut.end()] if cut else ""
            names = [_sname(n) for n in seg.split(",")]
        names = [n for n in names if n and not re.fullmatch(r"(?i)None", n)]
        if kind == "yes" or cur is None:
            before = text[max(0, m.start() - 600):m.start()]
            tms = list(S_TALLY.finditer(before))
            tm = tms[-1] if tms else None
            pre = text[:m.start()].split("\n")
            cur = {"bill": _bill_before(pre, len(pre) - 1), "yeas": int(tm.group(1)) if tm else None,
                   "nays": int(tm.group(2)) if tm else None, "yes": [], "no": [], "absent": []}
            out.append(cur)
        cur[kind] = names
        # A page break can strand a list's last names after its period ("..., Williams." then "Brock, Hardy," at the
        # next page's top, H.951 of 2026 in the Senate): kept aside, and used by _check() only if they make it add up.
        if end >= 0:
            nxt = next((c for c in re.split(r"\n\s*\n", tail[end + 1:end + 300]) if c.strip()), "")
            if re.fullmatch(r"\s*(?:[A-Z][A-Za-z'\- ]+,\s*)*[A-Z][A-Za-z'\- ]+[,.]?\s*", nxt):
                cur.setdefault("spill", {})[kind] = [x.strip() for x in nxt.strip().rstrip(",.").split(",") if x.strip()]
        c = CASTING.search(tail[:end + 400] if end >= 0 else tail[:400])
        if kind == "no" and c and cur.get("yeas") is not None and cur["yeas"] == cur["nays"]:
            cur["casting"] = "yes" if c.group(1).lower() == "yea" else "no"
            cur["yeas" if cur["casting"] == "yes" else "nays"] += 1
        if kind == "absent":
            cur = None
    for r in out:
        _check(r)
    return out


def _check(r):
    for kind, extra in (r.pop("spill", None) or {}).items():
        want = {"yes": r.get("yeas"), "no": r.get("nays")}.get(kind)
        if want is not None and len(r[kind]) + len(extra) + (r.get("casting") == kind) == want:
            r[kind] = r[kind] + extra
    why = []
    if r["yeas"] is None:
        why.append("no tally")
    else:
        # (The President's casting vote breaks a Senate tie: no senator's name for it.)
        cast = r.get("casting")
        if len(r["yes"]) + (cast == "yes") != r["yeas"]:
            why.append(f"{len(r['yes'])} yeas listed of {r['yeas']}")
        if len(r["no"]) + (cast == "no") != r["nays"]:
            why.append(f"{len(r['no'])} nays listed of {r['nays']}")
    r["ok"], r["why"] = not why, "; ".join(why)


_PARSED = {}


def roll_calls(biennium):
    """{(house, day): [roll calls]} for every saved journal of the biennium."""
    if biennium not in _PARSED:
        out = {}
        for f in sorted(glob.glob(os.path.join(FOLDER, str(biennium), "[hs]j*.txt.gz"))):
            name = os.path.basename(f)[:-7]
            h = "H" if name.startswith("hj") else "S"
            day = f"20{name[2:4]}-{name[4:6]}-{name[6:8]}"
            out[(h, day)] = parse(journal_text(biennium, name), h)
        _PARSED[biennium] = out
    return _PARSED[biennium]


def find(biennium, bill, house, day, yeas, nays):
    """The journal's roll call for one the API names (its bill, house, day and tally), or None: the same tally that day,
    the bill's own where two share it."""
    calls = [r for r in roll_calls(biennium).get((house, day), []) if r["yeas"] == yeas and r["nays"] == nays]
    if len(calls) > 1:
        calls = [r for r in calls if r["bill"] == bill] or calls
    return calls[0] if calls else None


def unmatched(biennium):
    """[(house, day)] of the API's roll calls whose journal is saved but has no usable roll call with that tally."""
    out = []
    saved = roll_calls(biennium)
    for bill, h, day, _, y, n in api_calls(biennium):
        if (h, day) in saved:
            r = find(biennium, bill, h, day, y, n)
            if not r or not r["ok"]:
                out.append((h, day))
    return out


# ---- Members ----

def _norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower().replace("saint ", "st").replace("st. ", "st"))


class Names:
    """Ties journal names to the biennium's members (states/vt/members.py): "Scheu of Middlebury" by surname and town,
    "Morgan, L. of Milton" with the first name's initial, a senator by surname (with an initial where printed)."""

    def __init__(self, biennium):
        from states.vt import members as M
        self.people = M.members(biennium)

    def __call__(self, house, printed):
        s = re.sub(r"\s+", " ", printed).strip(" *")
        m = re.match(r"(.+?)(?:,\s*([A-Z])\.)?(?: of (.+))?$", s)
        last, initial, town = m.group(1), m.group(2), m.group(3)
        pool = [p for p in self.people if p["house"] == house and _norm(p["last"]) == _norm(last)]
        if not pool:
            # (A surname the list writes with more or less: "Ram Hinsdale" / "Hinsdale", "Bos-Lun".)
            pool = [p for p in self.people if p["house"] == house and (_norm(last).endswith(_norm(p["last"])) or _norm(p["last"]).endswith(_norm(last)))]
        if town and len(pool) > 1:
            pool = [p for p in pool if _norm(p["town"]) == _norm(town)] or \
                   [p for p in pool if _norm(town).startswith(_norm(p["town"])) or _norm(p["town"]).startswith(_norm(town))] or pool
        if initial and len(pool) > 1:
            pool = [p for p in pool if re.sub(r'^"', "", p["first"])[:1].upper() == initial] or pool
        return pool[0] if len(pool) == 1 else None


def compare(biennium):
    """The journals' roll calls against LegiScan's saved copy (data/vt/legiscan/, the source until 2026-12-18): for
    each roll call the API names, whether the journal gave it, whether LegiScan has it (same house, day and tally), and
    member by member (yes, no, or not voting) where both do."""
    from states.vt import convert as C
    session = int(biennium) - 1
    names = Names(biennium)
    ls_map = C._legiscan_map(session)
    calls = api_calls(biennium)
    saved = roll_calls(biennium)
    n = {"API roll calls": len(calls), "journal read": 0, "journal roll call found": 0, "LegiScan has it": 0, "both": 0,
         "the same, member by member": 0, "member votes compared": 0, "member votes the same": 0,
         "journal names not matched": 0, "LegiScan names not matched": 0}
    differ, lost, unnamed = [], [], []
    for bill, h, day, full, y, no in calls:
        if (h, day) in saved:
            n["journal read"] += 1
        j = find(biennium, bill, h, day, y, no)
        ok = bool(j and j["ok"])
        if (h, day) in saved and not ok:
            lost.append(f"{bill} {h} {day} {y}-{no}: " + (j["why"] if j else "no roll call with that tally"))
        n["journal roll call found"] += ok
        ls = C.legiscan_calls(session).get((h, day, y, no))
        n["LegiScan has it"] += bool(ls)
        mine = {}
        for kind in ("yes", "no", "absent") if ok else ():
            for printed in j[kind]:
                m = names(h, printed)
                if m:
                    mine[m["id"]] = kind
                else:
                    n["journal names not matched"] += 1
                    unnamed.append(f"{h} {day}: {printed}")
        if not (ok and ls):
            continue
        n["both"] += 1
        theirs = {}
        for v in ls.get("votes") or []:
            pid = ls_map.get(v["people_id"])
            if not pid:
                n["LegiScan names not matched"] += 1
                continue
            theirs[pid[1:]] = {"Yea": "yes", "Nay": "no"}.get(v.get("vote_text"), "absent")
        keys = set(mine) | set(theirs)
        same = sum(1 for k in keys if mine.get(k, "absent") == theirs.get(k, "absent"))
        n["member votes compared"] += len(keys)
        n["member votes the same"] += same
        if same == len(keys):
            n["the same, member by member"] += 1
        else:
            who = [f"{k}: journal {mine.get(k, '-')}, LegiScan {theirs.get(k, '-')}" for k in sorted(keys)
                   if mine.get(k, "absent") != theirs.get(k, "absent")]
            differ.append(f"{bill} {h} {day} {y}-{no}: " + "; ".join(who[:6]))
    n["unnamed"] = unnamed[:10]
    return n, differ, lost


def checks(session):
    """test/data_check.py's check_journals(): [(level, message)] for a session (its first year). LOOK: how many of the
    API's roll calls the journals named, and how they compare with LegiScan's saved copy. FAIL: a saved journal whose roll
    call didn't read (its names don't add up to the tally: a new way of printing it, docs/data-traps.md), or names no
    member matched, beyond 2% of those read."""
    bi = str(int(session) + 1)
    out = []
    counts, differ, lost = compare(bi)
    if not counts["API roll calls"]:
        return out
    out.append(("LOOK", f"{session}: journals: {counts['journal roll call found']} of {counts['API roll calls']} roll calls "
                        f"named member by member ({counts['journal read']} with their journal saved); LegiScan's saved copy "
                        f"has {counts['LegiScan has it']}; both {counts['both']}, the same member by member "
                        f"{counts['the same, member by member']} ({counts['member votes the same']} of "
                        f"{counts['member votes compared']} members' votes)"))
    if lost:
        level = "FAIL" if len(lost) > max(1, 0.02 * counts["journal read"]) else "LOOK"
        out.append((level, f"{session}: journals: {len(lost)} roll calls not read from a saved journal: {'; '.join(lost[:4])}"))
    if differ:
        out.append(("LOOK", f"{session}: journals: {len(differ)} roll calls differ from LegiScan's copy: {'; '.join(differ[:3])}"))
    loose = counts["journal names not matched"]
    if loose:
        named = counts["member votes compared"] or 1
        out.append(("FAIL" if loose > 0.02 * named else "LOOK", f"{session}: journals: {loose} names matched no member "
                                                                 f"(e.g. {'; '.join(counts['unnamed'][:4])})"))
    return out


if __name__ == "__main__" and "--compare" in sys.argv:
    for bien in [a for a in sys.argv[1:] if a.isdigit()] or ["2026"]:
        counts, differ, lost = compare(bien)
        print(f"Biennium {bien}:")
        for k, v in counts.items():
            if k != "unnamed":
                print(f"  {k}: {v}")
        for x in counts["unnamed"]:
            print("  no member:", x)
        for x in differ:
            print("  differs:", x)
        for x in lost:
            print("  not read from the journal:", x)
    sys.exit(0)

if __name__ == "__main__":
    args = sys.argv[1:]
    mins = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 8
    from states.vt import fetch_api as F
    want = [a for a in args if a.isdigit()] or [b for b, _ in F.bienniums()]
    fetch(want, mins)
