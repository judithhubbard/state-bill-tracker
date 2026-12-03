"""New York: which bills go on to Finance or Ways and Means after their policy committee, and the timeline that follows
(2026-12-02, the owner approved notes/ny-money-routing.md's recommendation; tracker.html's moneyAhead()).

From the finished sessions' raw bills (data/bills_<session>.json): each printed bill in its own house, followed through
its committees; the first time it left a committee other than Finance, Ways and Means or Rules, did it go to the money
committee afterwards, before passing its house? Senate bills count only when they left January to May (in June Senate
committees report to Rules, which sends them to the floor). By house, committee and the bill's money signal (signal()).

route_facts(session) -> {"years": [first, last year], "avg": {house: [bills, went]}, "comm": {"<house>:<committee key>":
[bills, went, bills with the signal, went, bills without, went]} (committees with 40 or more), "after": {house: [money
bills that passed both houses on or after that year's budget's day, all such bills]}, "june": {house: [of those, passed
in June]}, "comp": {house: [bills whose other house's companion was already in its money committee when they left their
first committee, went]}}: build_data.py puts it in the stats part as DATA.moneyRoute. Each bill's signal goes in its shard
(money.by_bill()'s "s").
"""
import hashlib, json, os, re
from collections import defaultdict

from .convert import read_session, sessions as all_sessions

SENT = re.compile(r"^(?:REPORTED (?:AND )?|COMMITTEE DISCHARGED AND )?(?:REFERRED|COMMITTED|RECOMMITTED|AMEND(?: \(T\))? AND RECOMMIT|REFERENCE CHANGED) TO (.+?)(?: \d+[A-Z]?)?$")
FLOOR = re.compile(r"^(?:1ST REPORT CAL|RULES REPORT CAL|ADVANCED TO THIRD READING|ORDERED TO THIRD READING|REPORTED$)")
NOT_FIRST = {"finance", "waysmeans", "rules"}
MONEY = {"S": "finance", "A": "waysmeans"}
ROUTE_MIN = 40

# What the bill does (its title, summary and act clause), in the order the tip names them; then the laws it amends.
SIGNALS = [
    ("program", r"\b(?:establish|creat)\w*\b[^.;]{0,80}\bprograms?\b|\bprograms? (?:is|are) (?:hereby )?(?:established|created)"),
    ("body", r"\b(?:establish|creat)\w*\b[^.;]{0,60}\b(?:office|commission|council|task force|board)\b"),
    ("fund", r"\bfunds?\b(?! ?(?:raising|raiser))"),
    ("grants", r"\bgrants?\b"),
    ("credit", r"\btax credits?\b|\bcredit against (?:the )?(?:personal income |corporate )?tax"),
    ("reimburse", r"\breimburs"),
    ("aid", r"\bstate aid\b|\bstate share\b"),
    ("pension", r"\bpensions?\b|\bretirement\b|\bservice credit\b"),
    ("rates", r"\bmedicaid\b|\bmedical assistance\b|\bpayment rates?\b"),
]
SIGNAL_RE = [(k, re.compile(p, re.I)) for k, p in SIGNALS]
MONEY_LAWS = {"S": ["R & SS L", "St Fin L", "Soc Serv L", "Tax L", "Ment Hyg L", "Ec Dev L", "Eld L", "Priv Hous Fin L", "UDC Act"]}
MONEY_LAWS["A"] = MONEY_LAWS["S"] + ["RPT L", "Hway L", "Gen Muni L", "Pub Auth L"]


def ckey(n):
    """tracker.html's commKey()."""
    return re.sub(r"[^a-z]", "", (n or "").lower().replace("and", ""))


def signal(house, title, summary, act, law_code):
    """The bill's money signal: a word ("program", "fund" ...), "law:<lawCode abbreviation>", or ""."""
    text = " ".join(filter(None, [title, summary, act]))
    for k, rx in SIGNAL_RE:
        if rx.search(text):
            return k
    for law in MONEY_LAWS[house]:
        if re.search(r"(?:^|[,;] )" + re.escape(law) + r"(?=$|[;,])", law_code or ""):
            return f"law:{law}"
    return ""


def first_exit(b):
    """(committee key, the day it left, went on to the money committee) for a raw bill's first exit from a policy
    committee in its own house, or None."""
    house, comm, ex = b["chamber"], None, None
    for a in b["actions"]:
        if (a.get("chamber") or house) != house:
            continue
        t = a["text"]
        if t.startswith(("PASSED", "REPASSED")):
            break
        m = SENT.match(t)
        if m:
            to = ckey(m.group(1))
            if not ex and comm and comm not in NOT_FIRST and re.match(r"^(?:REPORTED|COMMITTEE DISCHARGED)", t):
                ex = (comm, a["date"])
            if ex and to == MONEY[house[0]]:
                return (ex[0], ex[1], True)
            comm = to
            continue
        if comm and FLOOR.match(t):
            if not ex and comm not in NOT_FIRST:
                ex = (comm, a["date"])
            comm = None
    return (ex[0], ex[1], False) if ex else None


def _acts(b):
    return b["actions"]["items"] if isinstance(b.get("actions"), dict) else (b.get("actions") or [])


def _bills(raw):
    bills = raw["bills"]
    return list(bills.values() if isinstance(bills, dict) else bills)


def budget_days(raw):
    """{year: the day most of the governor's budget bills had passed both houses}, from a session's raw bills (the Senate's
    budget bills first published on the year's earliest budget day, each joined to its Assembly print by "same as")."""
    by = {b["printNo"]: b for b in _bills(raw) if b.get("budget")}
    out = {}
    for y in sorted({(b.get("publishDate") or "")[:4] for b in by.values()} - {""}):
        mine = [b for b in by.values() if (b.get("publishDate") or "").startswith(y)]
        first = min(b["publishDate"] for b in mine)
        core = [b for b in mine if b["publishDate"] == first and b["chamber"] == "SENATE"]
        done = []
        for b in core:
            prints = [b] + [by[s] for s in b.get("sameAs") or [] if s in by]
            ds = {h: [a["date"] for p in prints for a in _acts(p) if a["text"] in (f"PASSED {h}", f"REPASSED {h}") and a["date"].startswith(y)]
                  for h in ("SENATE", "ASSEMBLY")}
            if ds["SENATE"] and ds["ASSEMBLY"]:
                done.append(max(min(ds["SENATE"]), min(ds["ASSEMBLY"])))
        if core and len(done) * 2 > len(core):
            out[y] = sorted(done)[len(core) // 2]
    return out


def _past_files(session):
    from . import profile as P
    out = []
    for s in all_sessions():
        if s < session:
            p = os.path.join(P.DATA, f"bills_{s}.json")
            out.append(p if os.path.exists(p) else p + ".gz")
    return out


def route_facts(session):
    """route_facts_(), kept between builds (about 7 seconds): in BUILD_CACHE/ny/ (build_data.py's), keyed by the past
    sessions' files and this file's code, so a day's New York build doesn't work it out again."""
    h = hashlib.sha256(open(__file__, "rb").read())
    for p in _past_files(session):
        h.update(p.encode())
        if os.path.exists(p):
            h.update(hashlib.sha256(open(p, "rb").read()).digest())
    key = h.hexdigest()[:16]
    base = os.environ.get("BUILD_CACHE")
    cache = None if base == "off" else os.path.join(base or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".build-cache"), "ny", f"route_{session}.json")
    if cache and os.path.exists(cache):
        try:
            c = json.load(open(cache))
            if c.get("key") == key:
                return c["facts"]
        except (OSError, ValueError):
            pass
    facts = route_facts_(session)
    if cache:
        try:
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            json.dump({"key": key, "facts": facts}, open(cache, "w"))
        except OSError:
            pass
    return facts


def route_facts_(session):
    past = [s for s in all_sessions() if s < session]
    cells, avg = defaultdict(lambda: [0] * 6), defaultdict(lambda: [0, 0])
    after, june = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    comp = defaultdict(lambda: [0, 0])
    years = []
    for s in past:
        try:
            raw = read_session(s)
        except (OSError, ValueError):
            continue
        years.append(s)
        bdays = budget_days(raw)
        # The first day each bill was sent to its own house's money committee (for its companion's line).
        to_money = {}
        for b in _bills(raw):
            for a in _acts(b):
                m = SENT.match(a["text"])
                if m and (a.get("chamber") or b["chamber"]) == b["chamber"] and ckey(m.group(1)) == MONEY[b["chamber"][0]]:
                    to_money[b["printNo"]] = a["date"]
                    break
        for b in _bills(raw):
            if b.get("resolution") or b.get("budget"):
                continue
            b = {**b, "actions": _acts(b)}
            h = b["chamber"][0]
            own = [a for a in b["actions"] if (a.get("chamber") or b["chamber"]) == b["chamber"]]
            # The timeline: a bill sent to its own house's money committee that passed both houses (2020's session ran
            # into July: left out, as in the note).
            if any((m := SENT.match(a["text"])) and ckey(m.group(1)) == MONEY[h] for a in own):
                ms = {m["type"] for m in b.get("milestones") or []}
                ps = [a["date"] for a in b["actions"] if re.match(r"^(?:RE)?PASSED (?:SENATE|ASSEMBLY)$", a["text"])]
                if {"PASSED_SENATE", "PASSED_ASSEMBLY"} <= ms and ps:
                    d = max(ps)
                    if bdays.get(d[:4]) and d[:4] != "2020":
                        after[h][1] += 1
                        after[h][0] += d >= bdays[d[:4]]
                        june[h][1] += 1
                        june[h][0] += d[5:7] == "06"
            x = first_exit(b)
            if not x or (h == "S" and x[1][5:7] > "05"):
                continue
            comm, day, went = x
            # The other house's companion already in its money committee by then.
            if any(to_money.get(o, "9999") <= day for o in b.get("sameAs") or []):
                comp[h][0] += 1
                comp[h][1] += went
            sig = bool(signal(h, b.get("title"), b.get("summary"), b.get("actClause"), b.get("lawCode")))
            c = cells[f"{h}:{comm}"]
            c[0] += 1
            c[1] += went
            c[2 if sig else 4] += 1
            c[3 if sig else 5] += went
            avg[h][0] += 1
            avg[h][1] += went
    return {"years": [years[0], years[-1] + 1] if years else [], "avg": dict(avg),
            "comm": {k: v for k, v in sorted(cells.items()) if v[0] >= ROUTE_MIN},
            "after": dict(after), "june": dict(june), "comp": dict(comp)}


def bill_signals(recs):
    """{record index: {"S": signal, "A": signal}} (each house's version's signal; only those with one)."""
    out = {}
    for i, r in enumerate(recs):
        if r.get("budget"):
            continue
        sig = {}
        for v in r["vers"]:
            h = v["p"][0]
            if h not in sig:
                s = signal(h, r["title"], r["summary"], r.get("act"), r.get("lawCode"))
                if s:
                    sig[h] = s
        if sig:
            out[i] = sig
    return out
