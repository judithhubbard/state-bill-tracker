#!/usr/bin/env python3
"""Download Georgia's bills from the General Assembly's SOAP web services
(http://webservices.legis.ga.gov/GGAServices/<Service>/Service.svc, plain HTTP; each service's ?singleWsdl lists
its operations; www.legis.ga.gov's robots.txt has no rules).

- Each regular session's legislation list (GetLegislationForSession: every HB, SB, HR and SR with its caption) into
  data/ga/<year>/legislation.json (year = the session's first year: 2025 for 2025-2026).
- Each House and Senate bill's detail (GetLegislationDetail: sponsors in order, committees, status history with
  dates, the long title as Summary, footnotes, act or veto number, versions, and its floor votes' listings) into
  data/ga/<year>/bills/<HB123>.json; also the House and Senate resolutions proposing amendments to the state
  Constitution (their captions end "- CA": data/ga/<year>/bills/<HR18>.json). Other resolutions are left out. A finished session's are read once; the current
  one's every run (the service has no change feed; about 2,300 bills, a few minutes).
- Each vote the bills list (GetVote: every member's vote, by member id) into data/ga/<year>/votes/<id>.json, once.
- The members (GetMembersBySession, then GetMember for addresses, phones, emails, titles and committee roles) and
  committees (GetCommitteesBySession, then GetCommitteeForSession for members and roles) into members.json and
  committees.json; a finished session's once.
- The governor's veto messages: gov.georgia.gov posts one PDF a year, "Veto Messages and Signing Statement" (every veto
  with its reasons), linked from /executive-action/legislation/vetoed-legislation/<year> (robots.txt bars only /core/,
  /profiles/, /admin/ and the like). `veto_messages()` reads the index, each year's page until its PDF is there, and the
  PDF once, as text (pdftotext -layout), into data/ga/vetoes/<year>.txt. Never holds the copy back.
- Special sessions ("2026 Special Session", their bills "HB 1EX"): specials() reads each one's bills and votes the same
  way into data/ga/<its code>/ ("2026EX"), shown with their General Assembly's (convert.py's specials()). Read until 75
  days after the last step, then left alone; never holds the copy back.
Three requests at a time. Usage: python3 states/ga/fetch.py [first_year]   (default: the shared window's first session, states/window.py: from 2023-24 until 2029)
"""
import html, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

BASE = "http://webservices.legis.ga.gov/GGAServices"
NS = "http://www.legis.ga.gov/2009/01/01/services/"
NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"
# Each service's SOAPAction prefix (Session's actions are bare names).
ACTIONS = {"Session": "", "Legislation": NS + "LegislationSearch/", "Votes": NS + "VoteFinder/",
           "Members": NS + "MemberFinder/", "Committees": NS + "CommitteeFinder/"}
# Elements that hold a list (the WSDL's ArrayOf... types). "Legislation" is a list in a range and text in a vote listing.
LISTS = {"Authors", "CommitteeAssigned", "CommitteeMemberships", "Committees", "Days", "DocumentTypes", "Images",
         "Legislation", "LegislationTypes", "Members", "Page", "SessionContexts", "SessionsInService", "Sponsors",
         "StatusConstraints", "StatusHistory", "SubCommittees", "SubcommitteeMemberships", "Subjects", "Versions",
         "Votes", "Years"}
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ga"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
YEAR = date.today().year
CURRENT = YEAR if YEAR % 2 else YEAR - 1
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else W.first_session()
INCOMPLETE = set()


def tag(el):
    return el.tag.rsplit("}", 1)[-1]


def plain(el, many=False):
    """An element as JSON: nil -> None, text -> str, a list element -> list, else a dict."""
    kids = list(el)
    if el.get(NIL) == "true":
        return None
    if many or (tag(el) in LISTS and (kids or not (el.text or "").strip())):
        return [plain(k) for k in kids]
    if not kids:
        return (el.text or "").strip()
    return {tag(k): plain(k) for k in kids}


def call(service, op, many=False, timeout=180, **params):
    """One SOAP call; returns the operation's result as JSON, None if the service says there's none, False on failure."""
    body = "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in params.items())
    env = (f'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>'
           f'<{op} xmlns="{NS}">{body}</{op}></s:Body></s:Envelope>').encode()
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"{BASE}/{service}/Service.svc", data=env, headers={
                "User-Agent": AGENT, "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": f'"{ACTIONS[service]}{op}"'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                root = ET.fromstring(r.read())
            res = root.find(f".//{{{NS}}}{op}Result")
            return None if res is None else plain(res, many)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print(f"{service}/{op}: refused ({e.code}); stopping")
                sys.exit(1)
            time.sleep(10 * (attempt + 1))
        except Exception:
            time.sleep(10 * (attempt + 1))
    return False


def save(path, data):
    json.dump(data, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)


SPECIALS = {}  # "2026EX" -> the web service's session id, for the special sessions (session_ids() fills it)


def session_ids():
    """{2025: 1033, ...} for the regular sessions ("2025-2026 Regular Session")."""
    out = {}
    for s in call("Session", "GetSessions", many=True) or []:
        d = s.get("Description") or ""
        if d.endswith(" Regular Session") and d[:4].isdigit():
            out[int(d[:4])] = int(s["Id"])
        m = re.match(r"(\d{4}) .*Special Session$", d)
        if m and re.fullmatch(m.group(1) + r"EX\d*", s.get("Library") or ""):
            SPECIALS[s["Library"]] = int(s["Id"])
    return out


def specials():
    """Each special session's bills and votes since the first General Assembly kept (module docstring). One read in full
    75 days after its last step (the governor has 40 days) is left alone."""
    for code, sid in sorted(SPECIALS.items(), reverse=True):
        if int(code[:4]) < FIRST:
            continue
        folder = os.path.join(DATA, code)
        if os.path.exists(os.path.join(folder, "finished")):
            continue
        index = call("Legislation", "GetLegislationForSession", many=True, timeout=600, SessionId=sid)
        if not index:
            print(f"{code}: no legislation list", flush=True)
            continue
        # ("HB 1EX" -> HB1.json)
        bills = {re.sub(r"EX\d*$", "", x["Description"].replace(" ", "")): x["Id"] for x in index
                 if x["Description"].split(" ")[0] in ("HB", "SB") or is_amendment(x)}
        for sub in ("bills", "votes"):
            os.makedirs(os.path.join(folder, sub), exist_ok=True)
        save(os.path.join(folder, "legislation.json"), index)
        got = {}

        def one(item):
            d = call("Legislation", "GetLegislationDetail", LegislationId=item[1])
            if d:
                save(os.path.join(folder, "bills", f"{item[0]}.json"), d)
                got[item[0]] = d

        pool_map(one, sorted(bills.items()))
        votes = {v["VoteId"] for d in got.values() for v in d.get("Votes") or [] if v.get("VoteId")}
        todo = sorted(v for v in votes if not os.path.exists(os.path.join(folder, "votes", f"{v}.json")))

        def vote(vid):
            d = call("Votes", "GetVote", VoteId=vid)
            if d:
                save(os.path.join(folder, "votes", f"{vid}.json"), d)
            return bool(d)

        voted = sum(pool_map(vote, todo))
        last = max([(h.get("Date") or "")[:10] for d in got.values() for h in d.get("StatusHistory") or []
                    if h.get("Code") != "EFF"], default="")
        done = len(got) == len(bills) and voted == len(todo) and last and \
            last < (date.today() - timedelta(days=75)).isoformat()
        if done:
            open(os.path.join(folder, "finished"), "w").write(date.today().isoformat() + "\n")
        print(f"{code}: {len(got)} of {len(bills)} special session bills read, {voted} of {len(todo)} votes, last step {last}"
              + ("; finished" if done else ""), flush=True)


def is_amendment(x):
    """A House or Senate resolution proposing an amendment to the state Constitution: its caption ends "- CA"
    ("Right to Register and Vote; clarify -CA"). convert.py checks its long title too (one ratifies a federal amendment)."""
    return x["Description"].split(" ")[0] in ("HR", "SR") and bool(re.search(r"\bCA\s*$", x.get("Caption") or ""))


def pool_map(fn, items):
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(fn, items))


def session(year, sid):
    folder = os.path.join(DATA, str(year))
    live = year >= CURRENT
    # The whole list is slow the first time the server builds it (once more than two minutes).
    index = call("Legislation", "GetLegislationForSession", many=True, timeout=600, SessionId=sid)
    # The next session, listed before it convenes: its folder (which the converter shows) waits for its first bill.
    if not begun(year) and not os.path.exists(folder) and not any(
            x["Description"].split(" ")[0] in ("HB", "SB") for x in index or []):
        print(f"{year}: listed, no bills prefiled yet")
        return
    for sub in ("bills", "votes"):
        os.makedirs(os.path.join(folder, sub), exist_ok=True)
    if not index:
        print(f"{year}: no legislation list; kept the last copy")
        # Only a list never read holds Georgia off the site; a failed refresh keeps the last copy.
        if not os.path.exists(os.path.join(folder, "legislation.json")):
            INCOMPLETE.add(f"{year}:list")
        try:
            index = json.load(open(os.path.join(folder, "legislation.json")))
        except (OSError, ValueError):
            return
    else:
        save(os.path.join(folder, "legislation.json"), index)
    bills = {x["Description"].replace(" ", ""): x["Id"] for x in index
             if x["Description"].split(" ")[0] in ("HB", "SB") or is_amendment(x)}

    def one(item):
        num, lid = item
        path = os.path.join(folder, "bills", f"{num}.json")
        if os.path.exists(path) and not live:
            return True
        d = call("Legislation", "GetLegislationDetail", LegislationId=lid)
        if not d:
            return False
        save(path, d)
        return True

    got = sum(pool_map(one, sorted(bills.items())))
    # A bill whose refresh failed keeps its last copy (2 of 2,288 failed on 2026-11-08 and took Georgia off the site):
    # only bills never read make the copy incomplete.
    if any(not os.path.exists(os.path.join(folder, "bills", f"{num}.json")) for num in bills):
        INCOMPLETE.add(f"{year}:bills")
    print(f"{year}: {got} of {len(bills)} bills read", flush=True)

    votes = set()
    for num in bills:
        try:
            d = json.load(open(os.path.join(folder, "bills", f"{num}.json")))
        except (OSError, ValueError):
            continue
        votes.update(v["VoteId"] for v in d.get("Votes") or [] if v.get("VoteId"))
    todo = sorted(v for v in votes if not os.path.exists(os.path.join(folder, "votes", f"{v}.json")))

    def vote(vid):
        d = call("Votes", "GetVote", VoteId=vid)
        if not d:
            return False
        save(os.path.join(folder, "votes", f"{vid}.json"), d)
        return True

    vgot = sum(pool_map(vote, todo))  # votes not read now are read on a later run; they don't hold the site
    print(f"{year}: {len(votes)} votes ({vgot} of {len(todo)} read now)", flush=True)

    people(year, sid, folder, live)


def people(year, sid, folder, live):
    """Members and committees, each with its details."""
    for name, lister, op, key in (("members", "GetMembersBySession", "GetMember", "MemberId"),
                                  ("committees", "GetCommitteesBySession", "GetCommitteeForSession", "CommitteeId")):
        path = os.path.join(folder, f"{name}.json")
        if os.path.exists(path) and not live:
            continue
        service = "Members" if name == "members" else "Committees"
        listing = call(service, lister, many=True, SessionId=sid)
        if not listing:
            print(f"{year}: no {name} list; kept the last copy")
            if not os.path.exists(path):
                INCOMPLETE.add(f"{year}:{name}")
            continue
        extra = {"SessionId": sid} if name == "committees" else {}
        details = pool_map(lambda x: call(service, op, **{key: x["Id"]}, **extra), listing)
        out = []
        try:
            last = {e["listing"]["Id"]: e["detail"] for e in json.load(open(path)) if e.get("detail")}
        except (OSError, ValueError, KeyError, TypeError):
            last = {}
        for x, d in zip(listing, details):
            d = d or last.get(x["Id"])  # a failed detail keeps the last copy's
            if not d:
                INCOMPLETE.add(f"{year}:{name}")
            out.append({"listing": x, "detail": d or None})
        save(path, out)
        print(f"{year}: {len(out)} {name}", flush=True)


GOV = "https://gov.georgia.gov"


def gov_get(path, binary=False):
    """A page (text) or file (bytes) from the governor's site, or None; two seconds between requests."""
    time.sleep(2)
    try:
        req = urllib.request.Request(GOV + path, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            return data if binary else data.decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        print(f"veto messages: {path}: {e}", flush=True)
        return None


def veto_messages(first):
    """Each year's "Veto Messages" PDF from the governor's site (see the module's docstring), once."""
    if not shutil.which("pdftotext"):
        print("veto messages: pdftotext isn't installed", flush=True)
        return
    folder = os.path.join(DATA, "vetoes")
    want = [y for y in range(first, YEAR + 1) if not os.path.exists(os.path.join(folder, f"{y}.txt"))]
    if not want:
        return
    index = gov_get("/executive-action/legislation/vetoed-legislation")
    if not index:
        return
    pages = {}
    for href in dict.fromkeys(re.findall(r'href="(/executive-action/legislation/vetoed-legislation/[^"#?]+)"', index)):
        m = re.search(r"/(\d{4})(?:-vetoed-legislation)?$", href)  # "/2025", "/2022-vetoed-legislation" (not special sessions)
        if m:
            pages[int(m.group(1))] = href
    got = 0
    for y in want:
        if y not in pages:
            continue
        page = gov_get(pages[y])
        links = [html.unescape(h) for h in re.findall(r'href="(/document/[^"]*veto-messages[^"]*/download)"', page or "")]
        if not links:
            continue  # not posted yet (it comes after the governor's last day to act, in May)
        pdf = gov_get(links[0], binary=True)
        if not pdf or pdf[:5] != b"%PDF-":
            continue
        try:
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=pdf, capture_output=True,
                               timeout=120).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            continue
        if "VETO" in t:
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, f"{y}.txt"), "w", encoding="utf-8") as f:
                f.write(t)
            got += 1
    print(f"veto messages: {got} of {len(want)} years read now", flush=True)


def begun(year):
    """Whether a session has convened (the second Monday of January of its first year)."""
    return date.today() >= date(year, 1, 1 + (0 - date(year, 1, 1).weekday()) % 7 + 7)


def main():
    os.makedirs(DATA, exist_ok=True)
    ids = session_ids()
    if not ids:
        sys.exit("No session list from the Session service")
    save(os.path.join(DATA, "sessions.json"), ids)
    # From November of an even year, the next session too, once the Session service lists it (bills are prefiled
    # after the general election); a session not begun never holds Georgia back (below).
    nxt = [CURRENT + 2] if date.today().month >= 11 and YEAR % 2 == 0 else []
    for y in list(range(FIRST, CURRENT + 1, 2)) + nxt:
        if y in ids:
            session(y, ids[y])
        elif y in nxt:
            print(f"{y}: not listed yet")
        else:
            print(f"{y}: no regular session listed")
            INCOMPLETE.add(f"{y}:session")
    sys.path.insert(0, os.path.normpath(os.path.join(DATA, "..", "..")))
    # House committee meetings and agendas, from the House Budget & Research Office's Daily Report (states/ga/daily.py;
    # never www.legis.ga.gov's gated schedule). Never holds Georgia back.
    from states.ga import daily
    if os.path.isdir(os.path.join(DATA, str(CURRENT))):
        try:
            daily.run(os.path.join(DATA, str(CURRENT)), YEAR)
        except Exception as e:
            print(f"daily report: failed ({e!r}); kept the last copy", flush=True)
    # "What it does" quoted from the texts of bills the Daily Report never summarized (states/ga/billtext.py; at most 10
    # minutes a run, through daily.py's get() and its relay). Never holds Georgia back.
    from states.ga import billtext
    billtext.run([y for y in range(FIRST, CURRENT + 1, 2) if os.path.isdir(os.path.join(DATA, str(y)))], minutes=10)
    from states.ga import contacts
    try:
        contacts.main(CURRENT)
    except (SystemExit, OSError) as e:
        print(e)
    # An earlier session's own member list, once (2026-12-06): without it its roll calls name former members "H?Jones",
    # and two Joneses or Taylors on one roll call became one (2023's HB 76, "128-31" naming 30 noes on the live site,
    # 126 such votes).
    for y in range(FIRST, CURRENT, 2):
        if os.path.exists(os.path.join(DATA, str(y), "members.json")) and not os.path.exists(os.path.join(DATA, f"contacts_{y}.json")):
            try:
                contacts.main(y)
            except (SystemExit, OSError, ValueError) as e:
                print(f"contacts {y}: {e}")
    try:  # never holds the copy back (call() exits on a refusal)
        specials()
    except (Exception, SystemExit) as e:  # noqa: BLE001
        print(f"special sessions: failed ({type(e).__name__}: {e})", flush=True)
    try:  # never holds the copy back
        veto_messages(FIRST)
    except Exception as e:  # noqa: BLE001
        print(f"veto messages: failed ({type(e).__name__}: {e})", flush=True)
    marker = os.path.join(DATA, "incomplete")
    # A session not yet begun (listed early, members not named yet) is read when it's there but never holds Georgia back.
    undone = {g for g in INCOMPLETE if begun(int(g.split(":")[0]))}
    undone = set(W.not_yet(undone, DATA))  # (nor one that has opened with nothing listed yet: states/window.py)
    if undone:
        open(marker, "w").write(" ".join(sorted(undone)) + "\n")
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()
