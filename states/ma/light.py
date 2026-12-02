"""Light history for MA (states/light.py, states/LIGHT.md): the 190th to 192nd General Courts (2017-18 to 2021-22); Open States has no 189th (2015-16). The Legislature's API needs each bill's history for "passed one house". From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ma/light_bulk.json."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
import json, os, re
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ma", session, data)
    return O.fetch("ma", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ma", session, data, P)  # (settle() runs after it: states/light.py)
    recs, parties = O.records("ma", session, data, P)
    return [r for r in recs if kept(r, session)], parties


# Open States' files hold every docket filing (HD1049, SD2821: 7,693 of 2019-20's 15,625 records, most of them the same
# bill again under its docket number) and the orders, reports and study orders numbered as bills ("Extension Order
# H.4831", "Study Order"). The full sessions keep only bills and resolves numbered H or S, and the proposals for
# constitutional amendments (states/ma/convert.py's load_session()); so do these (2026-12-01). LegiScan's 2015-16 titles
# drop "An Act", so there only the numbers are read.
def kept(r, session):
    import re
    from states.ma.convert import PROPOSAL
    num = (r.get("nums") or [""])[0]
    if not re.match(r"[HS]\d+$", num):
        return False
    t = r.get("title") or ""
    return session in LEGISCAN or bool(re.match(r"(?:An Act|Resolve)\b", t, re.I) or PROPOSAL.match(t)
                                       or "const" in (r.get("topics") or []))


# ---- What LegiScan leaves at the governor's desk (2026-11-30, the owner: not "no decision recorded" when the state's own
# record says): 21 bills of the 189th General Court (2015-16) "laid before the Governor" with no outcome in LegiScan. The
# Legislature's own API gives the session laws (GET /api/SessionLaws/<year>: each chapter with its original bill, approval
# and day) and, for a bill not among them, its history (/GeneralCourts/<n>/Documents/<bill>/DocumentHistoryActions:
# "Governor returned with veto", "Pocket vetoed", "returned ... with recommendation of amendment"). Checked by hand that
# day: 14 laws, 3 vetoes (S 1951, S 1963, S 2073), a pocket veto (H 4750), one returned with amendments and never acted on
# again (H 3183). Saved into states/ma/light_outcomes_<session>.json, so later rewrites ask nothing.
API = "https://malegislature.gov/api"
# (The governor's amendments, returned for the General Court to take up: "returned with recommendation of amendment", "returned
# to the House an amendment", "returned to Senate with amendment, see S3106" (2021-22). A bill the court never acted on again
# died there.)
AMEND = r"recommendation of amendment|Governor returned\b.*\bamendment"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"


def _get(url, max_time=300):
    # (curl with a whole-request limit: urllib's timeout is per read, and a connection that trickled held a sweep for an
    # hour, 2026-12-01.)
    import subprocess, time
    for attempt in range(3):
        try:
            r = subprocess.run(["curl", "-sS", "--fail", "-m", str(max_time), "-A", AGENT, "-H", "Accept: application/json",
                                url], capture_output=True, timeout=max_time + 30)
            if r.returncode == 0:
                return json.loads(r.stdout)
            print(f"ma: {url}: {r.stderr.decode('utf-8', 'replace').strip()}", flush=True)
        except Exception as e:
            print(f"ma: {url}: {e}", flush=True)
        time.sleep(15 * (attempt + 1))
    return None


def _iso(s):
    from datetime import datetime
    for f in ("%b %d %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(" ".join((s or "").replace(",", ", ").split()).replace(", ,", ","), f).date().isoformat()
        except ValueError:
            pass
    return ""


def _session_laws(session, known):
    """Every chapter of the session's two years from the API's session laws, by the bill it came from (OriginBill):
    {num: [chapter, day, approval, "Acts"/"Resolves", year, title, sponsor]}, kept in the outcomes file. None when the API
    fails (it often drops connections)."""
    laws = known.get("laws")
    if laws is not None and all(len(v) >= 7 for v in laws.values()):
        return laws
    laws = {}
    for y in (session, session + 1):
        got = _get(f"{API}/SessionLaws/{y}")
        if got is None:
            print(f"ma {session}: session laws {y} unreadable", flush=True)
            return None
        for c in got:
            ob = c.get("OriginBill") or {}
            num = ob.get("BillNumber") if isinstance(ob, dict) else None
            if not num:
                continue
            m = re.search(r"(\w+ \d{1,2}, \d{4})", c.get("Status") or "")
            day = _iso(c.get("ApprovedDate") or (m.group(1) if m else ""))
            if day and day[:4] < str(c.get("Year") or y):
                # (Chapters 288 and 289 of the Acts of 2020, H5187 and H5189, "Passed over veto, January 5, 2001": the
                # overrides of January 5, 2021. A day before the chapter's own year is that month and day of the next.)
                day = f"{int(c.get('Year') or y) + 1}{day[4:]}"
            laws[num] = [c.get("ChapterNumber"), day, c.get("ApprovalType") or "", c.get("Type") or "", c.get("Year") or y,
                         " ".join((ob.get("Title") or c.get("Title") or "").split()),
                         " ".join(((ob.get("PrimarySponsor") or {}).get("Name") or "").split())]
    known["laws"] = laws
    return laws


def _history(court, b, hist):
    """A bill's history from the API ([[day, action], ...]), kept in the outcomes file; None when the API fails."""
    if b not in hist:
        got = _get(f"{API}/GeneralCourts/{court}/Documents/{b}/DocumentHistoryActions", 60)
        if got is None:
            return None
        hist[b] = [[(x.get("Date") or "")[:10], " ".join((x.get("Action") or "").split())] for x in got]
    return hist[b]


def settle(session, recs, data):
    # (Kept in the repository, not the run's scratch folder: the API often drops connections, 2026-11-30.)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"light_outcomes_{session}.json")
    try:
        known = json.load(open(path))
    except (OSError, ValueError):
        known = {}
    if session not in LEGISCAN:
        recs[:] = [r for r in recs if kept(r, session)]  # (files written before the filter, 2026-12-01)
    court = 189 + (session - 2015) // 2
    laws = _session_laws(session, known)
    if laws is None:
        print(f"ma {session}: bills stay as the source left them", flush=True)
        return
    hist = known.setdefault("history", {})
    n = 0
    for r in [r for r in recs if r.get("stage") == 4]:
        if any(k in laws for k in r.get("nums") or []):
            continue  # (a law: join_laws() below)
        h = _history(court, (r.get("nums") or [""])[0], hist)
        last = next(((d, a) for d, a in reversed(h or []) if re.search(r"veto|" + AMEND, a, re.I)), None)
        if not last:
            continue
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        d, a = last
        if re.search(AMEND, a, re.I):
            r["stage"] = 3  # returned with amendments, never acted on again: it died there, not on the desk
        else:
            r["stage"], kd[6] = 6, d or kd[6]
        r["keyDates"] = kd
        n += 1
    joined = join_laws(session, recs, laws, hist, court)
    def save():
        tmp = path + ".tmp"
        json.dump(known, open(tmp, "w"))
        os.replace(tmp, path)
    save()
    # (LegiScan's 2015-16 histories are whole; its laws were 627 of the session laws' 641, its vetoes as the histories'.)
    vetoed = vetoes(session, recs, laws, known, court, save) if session not in LEGISCAN else None
    save()
    left = sum(1 for r in recs if r.get("stage") == 4)
    print(f"ma {session}: {n} vetoes and returns from the histories; chapters {joined}; vetoes {vetoed}; "
          f"{left} still at the governor's desk", flush=True)


# ---- Every chapter of the session laws on its bill (2026-12-01, the owner: "if something isn't easy but it is important
# we need to keep trying"). Open States' histories stop short for many bills (2019-20: H140, the conversion therapy ban,
# chapter 15 of 2019, ends with the House's passage) and its files lack some bills altogether (2017-18's ends at H4969 and
# S2674; 2019-20's lacks 73 laws' bills, mostly late new drafts): 260 laws in 2019-20's file, 541 chapters in the session
# laws. A chapter's OriginBill is the bill as enacted (in the 193rd General Court's full copy every one of the 461 is a bill
# whose history ends with the signing, none a draft that led elsewhere), so its record becomes the law. A bill the file
# lacks is found through its own history: "New draft of H3133" (a committee's redraft), followed back to a draft
# the file has, which takes the law's number first and its title, as convert.py's records carry a new draft's numbers;
# failing that, a record of its own from the session laws' title and sponsor.
# (The wordings, 2017-22: "New draft of H4979", "Recommended new draft (Tarr) for S2662", "Substituted for H4676" (a new
# bill put in place of the old on the floor), "Reported on a part of H4231" (a supplementary budget from the governor's).)
DRAFT_OF = re.compile(r"\b(?:new draft (?:\([^)]*\) )?(?:of|for)|substituted for|reported on a part of) "
                      r"((?:[HS]\d+)(?:(?:,|,? and) [HS]\d+)*)", re.I)


def _law(r, ch):
    from stages import STAGE_LABEL
    chapter, day = ch[0], ch[1]
    kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
    kd[5] = day or kd[5]
    r["stage"], r["passedS"], r["passedA"], r["passedIn"] = 5, True, True, None
    r["keyDates"] = kd
    r["chapter"] = int(chapter) if str(chapter or "").isdigit() else None
    if day and (r.get("last") or "") < day:
        r["last"] = day
    for v in r.get("vers") or []:
        v["statusDesc"] = STAGE_LABEL[5]


def _new_record(num, ch, h, session):
    import importlib
    from states import light_settle as LS
    days = sorted(d for d, _ in h or [] if d)
    r = LS.record(importlib.import_module("states.ma.profile"), num, ch[5] or num, 5, ch[1], ch[6], ch[0],
                  days[0] if days else "")
    _law(r, ch)
    return r


def join_laws(session, recs, laws, hist, court):
    """Each chapter on its record; returns what was done, counted."""
    by = {}
    for r in recs:
        for k in r.get("nums") or []:
            by.setdefault(k, r)
    order = sorted(laws, key=lambda b: (int(laws[b][4] or 0), laws[b][3] != "Acts",
                                        int(laws[b][0]) if str(laws[b][0]).isdigit() else 0))
    owner = {}  # id(record) -> the chapter's bill it holds
    for b in order:
        r = by.get(b)
        if r is not None and r.get("stage") == 5 and id(r) not in owner:
            owner[id(r)] = b
    done = {"already": 0, "record": 0, "draft": 0, "new": 0, "unread": 0}
    for b in order:
        ch = laws[b]
        r = by.get(b)
        if r is not None and owner.get(id(r)) == b and r.get("stage") == 5:
            done["already"] += 1
            if str(ch[0]).isdigit():
                r["chapter"] = int(ch[0])
            if ch[1]:
                kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
                kd[5] = kd[5] or ch[1]
                r["keyDates"] = kd
            continue
        if r is not None and id(r) in owner:
            print(f"ma {session}: {b} (chapter {ch[0]} of {ch[4]}) is on a record that holds {owner[id(r)]}", flush=True)
            continue
        if r is None:
            # The bill isn't in the file: its history back to a draft the file has.
            seen, todo, found = set(), [b], None
            while todo and not found and len(seen) < 6:
                x = todo.pop(0)
                if x in seen:
                    continue
                seen.add(x)
                h = _history(court, x, hist)
                if h is None:
                    done["unread"] += 1
                    break
                for _, a in h:
                    for m in DRAFT_OF.finditer(a):
                        for y in re.findall(r"[HS]\d+", m.group(1)):
                            if y in by and id(by[y]) not in owner and by[y].get("stage") != 5:
                                found = found or y
                            elif y not in by and y not in seen:
                                todo.append(y)
            if found:
                r = by[found]
                r["nums"] = [b] + [k for k in r["nums"] if k != b]
                r["title"] = ch[5] or r.get("title")
                done["draft"] += 1
            else:
                r = _new_record(b, ch, hist.get(b), session)
                recs.append(r)
                done["new"] += 1
            by[b] = r
        else:
            done["record"] += 1
        owner[id(r)] = b
        _law(r, ch)
    return done


# ---- Every veto (2026-12-01). The same short histories hide vetoes: 2019-20's file had 2 vetoed bills, both overridden
# (chapters of 2020), while the climate bill S2995, vetoed on January 14, 2021, isn't in the file at all. The API lists no
# vetoes, so every bill and resolve in the General Court's document list that the session laws don't name has its history
# read once, three at a time, as fetch.py reads them (robots.txt bars nothing), and the governor's lines are kept in
# the outcomes file ("governor": {bill: [[day, line], ...]}; "swept": the bills read), so a rewrite asks nothing again. A
# bill whose last governor's line is a veto ("Governor returned with veto", "Vetoed by the Governor", "Pocket vetoed") is
# vetoed; one returned with amendments the court never took up again passed both houses (stage 3). A vetoed bill the file
# lacks gets a record of its own from the document list's title and sponsor.
VETO = re.compile(r"^(?:Governor returned\b.*\bwith veto\b|Vetoed by the Governor|Pocket vetoed)", re.I)
GOV_LINE = re.compile(VETO.pattern + "|" + AMEND, re.I)


def vetoes(session, recs, laws, known, court, save):
    import importlib, time
    from stages import STAGE_LABEL
    from states.ma.convert import PROPOSAL
    P = importlib.import_module("states.ma.profile")
    swept = set(known.get("swept") or [])
    gov = known.setdefault("governor", {})
    docs = known.get("documents")
    if not known.get("sweptAll"):
        if docs is None:
            got = _get(f"{API}/GeneralCourts/{court}/Documents")
            if got is None:
                print(f"ma {session}: document list unreadable; vetoes as the source left them", flush=True)
                return None
            docs = {}
            for d in got:
                b, t = d.get("BillNumber") or "", " ".join((d.get("Title") or "").split())
                if re.match(r"[HS]\d+$", b) and (re.match(r"(?:An Act|Resolve)\b", t, re.I) or PROPOSAL.match(t)):
                    docs[b] = [t, " ".join(((d.get("PrimarySponsor") or {}).get("Name") or "").split())]
            known["documents"] = docs
        todo = [b for b in sorted(docs, key=lambda b: (b[0], int(b[1:]))) if b not in laws and b not in swept]
        print(f"ma {session}: reading {len(todo)} bills' histories for vetoes", flush=True)
        from concurrent.futures import ThreadPoolExecutor
        def one(b):
            time.sleep(0.1)
            return b, _get(f"{API}/GeneralCourts/{court}/Documents/{b}/DocumentHistoryActions", 60)
        # (Three at a time, as fetch.py reads the current court's histories: about a second each.)
        pool = ThreadPoolExecutor(3)
        for i, (b, got) in enumerate(pool.map(one, todo)):
            if got is None:
                continue
            lines = [[(x.get("Date") or "")[:10], " ".join((x.get("Action") or "").split())] for x in got]
            g = [x for x in lines if GOV_LINE.search(x[1])]
            if g:
                gov[b] = g
            swept.add(b)
            if i % 250 == 249:
                known["swept"] = sorted(swept)
                save()
                print(f"ma {session}: {i + 1} of {len(todo)}", flush=True)
        known["swept"] = sorted(swept)
        if all(b in swept or b in laws for b in docs):
            known["sweptAll"] = True
            known["titles"] = {b: docs[b] for b in gov if b in docs}
            known.pop("documents", None)  # (titles kept only for the bills with a governor's line)
    titles = known.get("titles") or docs or {}
    by = {}
    for r in recs:
        for k in r.get("nums") or []:
            by.setdefault(k, r)
    done = {"veto": 0, "returned": 0, "newVeto": 0}
    for b, lines in sorted(gov.items()):
        if b in laws:
            continue
        r = by.get(b)
        if r is not None and (r.get("stage") == 5 or any(k in laws for k in r.get("nums") or [])):
            continue
        d, a = lines[-1]
        if r is None:
            if not VETO.search(a):
                continue
            t, sponsor = (titles.get(b) or [b, ""])[:2]
            from states import light_settle as LS
            r = LS.record(P, b, t, 6, d, sponsor)
            recs.append(r)
            by[b] = r
            done["newVeto"] += 1
            continue
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        if VETO.search(a):
            r["stage"], kd[6], kd[5] = 6, d or kd[6], ""
            r["chapter"] = None
            done["veto"] += 1
        elif (r.get("stage") or 0) < 3 or r.get("stage") in (4, 6):
            r["stage"] = 3  # returned with amendments, never taken up again
            kd[6] = ""
            done["returned"] += 1
        else:
            continue
        r["passedS"] = r["passedA"] = True
        r["passedIn"] = None
        if d and (r.get("last") or "") < d:
            r["last"] = d
        r["keyDates"] = kd
        for v in r.get("vers") or []:
            v["statusDesc"] = STAGE_LABEL[r["stage"]]
    return done
