"""Florida's House committee votes, member by member, from the House's own vote pages (2026-12-10):

    www.flhouse.gov/Sections/Committees/billvote.aspx?VoteId=75445&IsPCB=0

the page a bill's page links as "See Votes": the bill ("CS/HB 4005", "PCS for HB 243"), the action ("Favorable With
Committee Substitute"), the committee or subcommittee, the meeting's day, each member's vote (Y, N, or - for one who didn't
vote) and the totals. (The Senate's pages have Senate committees' votes only, and Open States' House committee votes of 2026
are tallies.) robots.txt, read again 2026-12-10, bars /Sections/Bills/bills.aspx and /Sections/Documents/loaddoc.aspx, which
aren't read; not /Sections/Committees/. Two seconds apart, as the House's other pages (fetch.py's DELAYS).

The numbers run on from one vote to the next, across sessions (2026's regular session: 74,901 to about 77,300, of which
two in five are a roll call); a few in a row can hold nothing. Each run reads on from where the last one stopped, for
MINUTES at most, until AHEAD numbers in a row hold nothing. Kept in data/fl/house_votes.json: {"at": the last number read,
"asked": when the numbers past it were last tried, "again": {number: when it was found empty}, "votes": {number: {"bill",
"action", "committee", "day", "yes", "no", "missed", "members": [[name, "Y"|"N"|"-"]]}}}. A number empty beside this week's
votes is asked once more a day later. Amendments ("Amendment", "Adopted", "Adopted Without Objection") and a vote the page
shows no members for ("no member vote data available": a committee substitute's, the vote having been taken on the "PCS for
HB 243") have no members and aren't kept.

The years before FIRST (2023-2025, which Open States' files gave as well) are read backwards, BACK_MINUTES a run, from
"back" (the lowest number read) until a vote from before the window's first session (states/window.py) or BACK_FLOOR; then
"back_done" is set. convert.py prefers these to Open States' copies (official first).
"""
import html, json, os, re, time
from datetime import date, datetime

from states.fl import profile as P

FIRST = 74900  # a vote of April 22, 2025; 2026's first are in the fall of 2025 (2024 and 2025 are named in Open States' files)
AHEAD = 60     # numbers in a row with no page: nothing newer yet (gaps of 7 and 12 seen in 2026)
HOURS = 10     # between looks for new ones
MINUTES = 20
BACK_MINUTES = 15  # each run's look back below FIRST (2026-12-19), until a vote older than the window's first session
BACK_FLOOR = 60000  # never below this (VoteId 68000 is March 2023)
PATH = os.path.join(P.DATA, "house_votes.json")


def load():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def parse(page):
    """A vote's page -> its record, or None for a page that isn't a vote's."""
    def label(name):
        m = re.search(rf'id="ctl00_MainContent_lbl{name}"[^>]*>(.*?)</span>', page, re.S)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip() if m else ""

    day = re.match(r"(\d+)/(\d+)/(\d{4})", label("Date"))
    if not label("BillName") or not day:
        return None
    out = {"bill": label("BillName"), "action": label("Action"), "committee": label("Committee"),
           "day": f"{day.group(3)}-{int(day.group(1)):02d}-{int(day.group(2)):02d}", "members": []}
    for key, name in (("yes", "Yeas"), ("no", "Nays"), ("missed", "Missed")):
        out[key] = int(label(name)) if label(name).isdigit() else None
    for code, name in re.findall(r'<div role="row" class="(?:yes|no|non)-vote">.*?aria-hidden="true">\s*([^<\s]+)\s*</span>\s*'
                                 r'</span>\s*<span role="gridcell">([^<]+)</span>', page, re.S):
        out["members"].append([re.sub(r"\s+", " ", html.unescape(name)).strip(), code])
    return out


def fetch(minutes=MINUTES):
    """The votes since the last one read. A block (401, 403, a challenge) stops them."""
    from states.fl import fetch as F  # (not at the top: it reads the command line, and convert.py needs only votes())
    data = load()
    data.setdefault("votes", {})
    at = data.setdefault("at", FIRST)
    now = datetime.now()
    try:
        if (now - datetime.fromisoformat(data.get("asked") or "2000-01-01")).total_seconds() < HOURS * 3600:
            back(data)  # (the older years go on every run)
            return
    except ValueError:
        pass
    stop, n, got, gap = time.time() + minutes * 60, at, 0, []
    again = data.setdefault("again", {})
    recent = lambda day: (date.today() - date.fromisoformat(day)).days <= 7

    def ask(n):
        """The number's vote, False when it holds none, None when the site didn't answer."""
        page = F.request(F.HOUSE, f"/Sections/Committees/billvote.aspx?VoteId={n}&IsPCB=0", f"House vote {n}",
                         must="flhouse.gov", tries=2)
        return None if page is None else (parse(page) if isinstance(page, str) else None) or False

    try:
        for k, when in list(again.items()):
            if (now - datetime.fromisoformat(when)).total_seconds() < 20 * 3600 or F.out_of_time():
                continue
            v = ask(int(k))
            if v and v["members"]:
                data["votes"][k] = v
                got += 1
            if v is not None:
                del again[k]
        while len(gap) < AHEAD and time.time() < stop and not F.out_of_time():
            n += 1
            v = ask(n)
            if v is None:  # tried again next run (three runs; then passed over)
                tried = data.get("failed") or [0, 0]
                data["failed"] = [n, tried[1] + 1 if tried[0] == n else 1]
                if data["failed"][1] < 3:
                    break
            if not v:
                gap.append(n)
                continue
            if recent(v["day"]):
                again.update({str(x): now.isoformat(timespec="minutes") for x in
                              gap + ([n] if not v["members"] and v["action"].startswith(("Favorable", "Unfavorable")) else [])})
            gap, data["at"] = [], n
            if v["members"]:
                data["votes"][str(n)] = v
                got += 1
                if got % 50 == 0:
                    F.save(data, PATH)
        if len(gap) >= AHEAD:
            data["asked"] = now.isoformat(timespec="minutes")
    except F.Refused as e:
        print(f"House committee votes: refused ({e})", flush=True)
    finally:
        F.save(data, PATH)
    print(f"House committee votes: {got} read, up to number {data['at']}" + ("" if len(gap) >= AHEAD else "; the rest next run"), flush=True)
    back(data)


def back(data, minutes=BACK_MINUTES):
    """The older votes, read downwards from "back" (see the docstring). A failure stops this run's look; tried next run."""
    from states.fl import fetch as F
    from states import window as W
    if data.get("back_done"):
        return
    oldest = W.first_year()  # (Florida meets every year)
    stop, n, got = time.time() + minutes * 60, data.get("back", FIRST), 0
    try:
        while time.time() < stop and not F.out_of_time():
            if n - 1 < BACK_FLOOR:
                data["back_done"] = True
                break
            page = F.request(F.HOUSE, f"/Sections/Committees/billvote.aspx?VoteId={n - 1}&IsPCB=0", f"House vote {n - 1}",
                             must="flhouse.gov", tries=2)
            if page is None:
                break
            v = parse(page) if isinstance(page, str) else None
            n -= 1
            data["back"] = n
            if not v:
                continue
            if year(v) < oldest:
                data["back_done"] = True
                break
            if v["members"]:
                data["votes"][str(n)] = v
                got += 1
                if got % 50 == 0:
                    F.save(data, PATH)
    except F.Refused as e:
        print(f"House committee votes, older years: refused ({e})", flush=True)
    finally:
        F.save(data, PATH)
    print(f"House committee votes, older years: {got} read, down to number {data.get('back', FIRST)}"
          + ("; done" if data.get("back_done") else "; more next run"), flush=True)


# ---- for convert.py ------------------------------------------------------------------------------------------------

BILL = re.compile(r"(?:^|/|\s)(HB|HJR|SB|SJR)\s*(\d+)([A-Z])?$")
_BY = {}


def year(v):
    """The regular session a vote's day is in: committees meet from the fall before it."""
    return int(v["day"][:4]) + (int(v["day"][5:7]) >= 8)


def votes(code, key):
    """A bill's House committee votes ("2026" or a special session's "2026D", "HB4005"), newest first. Only votes whose
    members' count is the printed total, and only on reporting the bill."""
    if not _BY:
        _BY[None] = []
        for n, v in sorted(load().get("votes", {}).items(), key=lambda x: -int(x[0])):
            m = BILL.search(v["bill"])
            # ("PCB GOS 26-03", a committee's own bill before it has a number, isn't tied to one.)
            if not m or not re.match(r"Favorable|Unfavorable|Reported Favorabl", v["action"], re.I):
                continue
            count = [sum(1 for _, c in v["members"] if c == x) for x in "YN"]
            if count != [v["yes"], v["no"]] or len(v["members"]) != v["yes"] + v["no"] + (v["missed"] or 0):
                continue
            session = f"{v['day'][:4]}{m.group(3)}" if m.group(3) else str(year(v))
            _BY.setdefault((session, f"{m.group(1)}{int(m.group(2))}"), []).append(v)
    m = re.match(r"([A-Z]+)(\d+)", key)
    return _BY.get((str(code), f"{m.group(1)}{int(m.group(2))}"), []) if m else []
