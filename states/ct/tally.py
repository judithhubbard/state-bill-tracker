#!/usr/bin/env python3
"""Connecticut's committee votes, member by member, from the committees' Vote Tally Sheets (www.cga.ct.gov; 2026-12-10).

Every committee vote is a roll call with a one-page PDF, /2025/TS/H/PDF/2025HB-07227-R00JUD-CV189-TS.PDF: the bill, the
committee's code and the committee's own vote number. robots.txt allows /<year>/; the web pages that list the sheets
(/asp/cgabillstatus/, /asp/menu/) are barred and never read. The list comes from the General Assembly's public FTP server
(anonymous, the one the bill files come from: ftp.cga.ct.gov), whose /2025/TS/H/pdf/ folder lists every sheet. A sheet:

    Bill No.:      HB07227         Amendment Letter:
    Chair:      STAFSTROM, S       Motion: WINFIELD, G         Second: FLEXER, M
    Action:      Joint Favorable
                       Voting        Yea         Nay           Abstain            Absent and Not Voting       Voice Vote
    TOTALS
                          37         36           1               0                        4
                                     yea   nay   abstain absent                             yea   nay   abstain absent
    Sen. Winfield G. S10               X                          Rep. Osborne M. 016                              X

A vote on the bill is one to report it ("Joint Favorable", "Joint Favorable Substitute", with a "Change of Reference" to
another committee), or a "Motion Failed" with no amendment letter. Amendments have a letter (and the file's committee code
ends in it: JUDA); "Vote to Draft", "Reserved for Subject Matter Public Hearing" and other steps aren't votes on the bill.

Kept in data/ct/<year>/tally.json: {"listed": {"h": when, "s": when}, "index": {file: the folder's date for it}, "sheets":
{file: {"stamp", "text"}}}. fetch() reads this year's list every few hours and each sheet once (again when the folder's
date changes: a correction), the newest years and votes first, for a few minutes a run.

Usage: python3 states/ct/tally.py [year ...]   (fetch.py calls fetch() each run)
"""
import json, os, re, subprocess, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ct import profile as P

FTP = "ftp://ftp.cga.ct.gov"
SITE = "https://www.cga.ct.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
LIST_HOURS = 5
NAME = re.compile(r"(\d{4})([HS][BJ])-(\d{5})-R(\d\d)([A-Z]+)-CV(\d+)-TS\.pdf$", re.I)


def path(y):
    return os.path.join(P.DATA, str(y), "tally.json")


def load(y):
    try:
        with open(path(y), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"listed": {}, "index": {}, "sheets": {}}


def save(y, data):
    os.makedirs(os.path.dirname(path(y)), exist_ok=True)
    with open(path(y) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(path(y) + ".tmp", path(y))


def _run(args):
    r = subprocess.run(["curl", "-sS", "-A", AGENT, "--connect-timeout", "20", "--max-time", "90", *args], capture_output=True)
    return r.returncode, r.stdout


def listing(y, h):
    """{file: "04-27-25 10:47AM"} in the year's folder of one house's bills; None when the FTP server doesn't answer."""
    rc, out = _run([f"{FTP}/{y}/TS/{h}/pdf/"])
    if rc:
        # (9 and 78: no such folder, a year with no sheets yet.)
        return {} if rc in (9, 78) else None
    found = {}
    for line in out.decode("latin-1").splitlines():
        w = line.split()
        if len(w) >= 4 and NAME.match(w[-1]):
            found[w[-1]] = f"{w[0]} {w[1]}"
    return found


def due(y, data, h, now):
    """Whether the year's folder is to be listed: this year's every LIST_HOURS hours; an earlier year's once, after it ended."""
    last = data["listed"].get(h)
    if not last:
        return True
    if y < now.year:
        return int(last[:4]) <= y
    return (now.replace(tzinfo=None) - datetime.fromisoformat(last)).total_seconds() > LIST_HOURS * 3600


def when(stamp):
    try:
        return datetime.strptime(stamp, "%m-%d-%y %I:%M%p").isoformat()
    except ValueError:
        return ""


def fetch(years, minutes=6):
    """The sheets of the given years not yet read, the newest first, for at most `minutes`."""
    from states.ct.fetch import ca_bundle
    from states.ct import convert as C
    ca = ca_bundle()
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    stop, got, bad, silent, left = time.time() + minutes * 60, 0, 0, 0, 0
    for y in sorted(years, reverse=True):
        data = load(y)
        for h in "hs":
            if silent >= 2 or time.time() > stop or not due(y, data, h, now):
                continue
            time.sleep(1)
            found = listing(y, h)
            if found is None:
                silent += 1
                continue
            # (A folder that lists nothing where it used to list sheets is a bad answer.)
            if found or not any(n[4].lower() == h for n in data["index"]):
                data["index"] = {**{n: s for n, s in data["index"].items() if n[4].lower() != h}, **found}
                data["listed"][h] = now.strftime("%Y-%m-%dT%H:%M")
                save(y, data)
        # Only a sheet that can be a vote on one of our bills: not an amendment's (its committee code ends in the
        # amendment's letter: JUDA), nor a nomination's or other resolution's.
        codes = {c.strip().upper() for c in C.committees(y)}
        bills = {r["bill_num"][:2] + r["bill_num"][2:].zfill(5) for r in C.rows(y, "bill_info")
                 if r.get("bill_num", "")[:2] in ("HB", "SB") or C.is_amendment(r.get("bill_num", ""), r.get("bill_title", ""))}
        todo = []
        for n, s in data["index"].items():
            m = NAME.match(n)
            if m.group(5).upper() in codes and m.group(2).upper() + m.group(3) in bills \
                    and (data["sheets"].get(n) or {}).get("stamp") != s:
                todo.append(n)
        todo.sort(key=lambda n: when(data["index"][n]), reverse=True)
        fresh = 0
        for k, n in enumerate(todo):
            if time.time() > stop or bad >= 8:
                left += len(todo) - k
                break
            time.sleep(1)
            rc, body = _run(["-f", "--cacert", ca, f"{SITE}/{y}/TS/{n[4].upper()}/PDF/{n}"])
            if rc or body[:4] != b"%PDF":
                bad += 1
                continue
            r = subprocess.run(["pdftotext", "-layout", "-", "-"], input=body, capture_output=True)
            if r.returncode:
                bad += 1
                continue
            text = r.stdout.decode("utf-8", "replace")
            data["sheets"][n] = {"stamp": data["index"][n], "text": "\n".join(x.rstrip() for x in text.splitlines())}
            got += 1
            fresh += 1
            if fresh % 100 == 0:
                save(y, data)
        if fresh:
            save(y, data)
    print(f"committee votes: {got} tally sheets read" + (f", {bad} failed" if bad else "")
          + (", a list the FTP server didn't give" if silent else "") + (f"; {left} for the next runs" if left else ""))


# ---- reading them ---------------------------------------------------------------------------------------------------

MEMBER = re.compile(r"\b(Sen|Rep)\.\s+(.+?)\s+(S\d{1,2}|\d{1,3})(?=\s|$)")
COLUMNS = ("Y", "N", "B", "A")  # yea, nay, abstain, absent and not voting


def parse(text):
    """A sheet's text -> {"bill", "letter", "action", "date", "yes", "no", "abstain", "absent", "voice", "members": [(house,
    district, "Winfield G.", code)], "ok": the names add up to the printed totals}, or None when it isn't a sheet."""
    bill = re.search(r"Bill No\.:\s*([HS][BJ])\s*0*(\d+)", text)
    day = re.search(r"Vote date:\s*(\d\d?)/(\d\d?)/(\d{4})", text)
    if not bill or not day:
        return None
    letter = re.search(r"Amendment Letter:[ \t]*(\S*)", text)
    action = re.search(r"^ *Action:[ \t]*(.*?)[ \t]*$", text, re.M)
    out = {"bill": f"{bill.group(1)}{int(bill.group(2))}", "letter": letter.group(1) if letter else "?",
           "action": re.sub(r"\s+", " ", action.group(1)) if action else "",
           "date": f"{day.group(3)}-{int(day.group(1)):02d}-{int(day.group(2)):02d}", "members": [], "voice": None, "ok": False}
    t = re.search(r"TOTALS([^\n]*\n(?:[^\n]*\n){0,4}?)[^\n]*\byea\s+nay\s+abstain\s+absent", text)
    nums = [int(x) for x in re.findall(r"\d+", t.group(1))] if t else []
    if len(nums) == 5 and nums[0] == nums[1] + nums[2]:
        out.update(zip(("yes", "no", "abstain", "absent"), nums[1:]))
    elif t and re.search(r"Passed|Failed", t.group(1)):
        out["voice"] = re.search(r"Passed|Failed", t.group(1)).group()
    heads = None
    for line in text.splitlines():
        spots = [m.start() + len(m.group()) / 2 for m in re.finditer(r"\b(?:yea|nay|abstain|absent)\b", line)]
        if len(spots) in (4, 8) and not MEMBER.search(line):
            heads = [spots[:4], spots[4:] or spots[:4]]
            continue
        found = list(MEMBER.finditer(line))
        if not found or not heads:
            continue
        for k, m in enumerate(found):
            end = found[k + 1].start() if k + 1 < len(found) else len(line)
            marks = [x.start() + .5 for x in re.finditer(r"(?<=\s)X(?=\s|$)", line[:end]) if x.start() >= m.end()]
            # (A member's marks are under the headings of their half of the sheet.)
            side = heads[0] if m.start() < heads[0][0] else heads[1]
            code = COLUMNS[min(range(4), key=lambda c: abs(side[c] - marks[0]))] if len(marks) == 1 else "?" if marks else ""
            out["members"].append(("S" if m.group(1) == "Sen" else "H", int(m.group(3).lstrip("S")), m.group(2), code))
    if "yes" in out:
        count = {c: sum(1 for x in out["members"] if x[3] == c) for c in COLUMNS}
        out["ok"] = (count["Y"], count["N"], count["B"], count["A"]) == (out["yes"], out["no"], out["abstain"], out["absent"]) \
            and all(x[3] in COLUMNS for x in out["members"])
    return out


def on_bill(v):
    """A vote on reporting the bill itself: "P" to report it favorably, "F" a motion that failed; None for another step."""
    if v["letter"]:
        return None
    if re.match(r"(?:Joint Favorable\b.*)?Motion Failed", v["action"], re.I):
        return "F"
    return "P" if re.match(r"Joint Favorable\b", v["action"], re.I) else None


def key(name):
    return re.sub(r"[^a-z]", "", name.lower())


_ODD = {}


def votes(session):
    """bill ("HB7227") -> [[committee's code, day, yes, no, [[seat or "H?Name", code]], result or None]]: the votes on
    reporting it, in order. A member is tied to the seat the sheet names only when this year's list has that surname in it
    (a member who left mid-session shares the seat with the one who followed)."""
    from states.ct import convert as C
    data = load(session)
    if not data["sheets"]:
        return {}
    codes = {c.strip().upper(): c for c in C.committees(session)}
    seats = {}
    for h, name, d, _ in C.legislators(session).values():
        seats.setdefault((h, d), []).append(key(name))
    out, odd, seen = {}, [], set()
    for n, s in data["sheets"].items():
        m, v = NAME.match(n), parse(s["text"])
        if not v or m.group(5).upper() not in codes:
            odd.append((n, "unreadable" if not v else "no such committee"))
            continue
        num = f"{m.group(2).upper()}{int(m.group(3))}"
        kind = on_bill(v)
        if not kind:
            if not v["letter"] and not re.match(r"Vote to Draft|Reserved for Subject|Change of Reference|Raise", v["action"], re.I):
                odd.append((n, f"action {v['action']!r}"))
            continue
        if v["bill"] != num or ("yes" not in v and not v["voice"]):
            odd.append((n, f"says {v['bill']}" if v["bill"] != num else "no totals"))
            continue
        listed = []
        if v["ok"]:
            for h, d, name, code in v["members"]:
                if code == "Y":
                    continue
                last = key(re.sub(r"\s+\w\.?$", "", name))
                mine = any(last in x for x in seats.get((h, d), []))
                if not mine:
                    odd.append((n, f"{h}:{d} isn't {name}"))
                listed.append([f"{h}:{d}" if mine else f"{h}?{name}", code])
        elif not v["voice"]:
            odd.append((n, "the names don't add up"))
        if v["voice"]:
            vote = [codes[m.group(5).upper()], v["date"], 0, 0, [], "VP" if v["voice"] == "Passed" and kind == "P" else "VF"]
        else:
            vote = [codes[m.group(5).upper()], v["date"], v["yes"], v["no"], listed,
                    "F" if kind == "F" or v["yes"] <= v["no"] else None]
        # (The same vote posted under two numbers counts once.)
        mark = (num, *vote[:4], json.dumps(sorted(listed)), vote[5])
        if mark not in seen:
            seen.add(mark)
            out.setdefault(num, []).append((int(m.group(6)), vote))
    _ODD[session] = odd
    return {b: [x for _, x in sorted(v, key=lambda t: (t[1][1], t[0]))] for b, v in out.items()}


if __name__ == "__main__":
    from states.ct import convert as C
    fetch([int(a) for a in sys.argv[1:]] or C.sessions(), minutes=60)
