#!/usr/bin/env python3
"""The Minnesota House committees' roll calls, member by member, from their minutes (2026-12-02; states/mn/NOTES.md,
"Committee votes by member").

House committees vote by voice unless a member asks for a roll call; then the minutes (HTML on www.house.mn.gov, which
robots.txt allows but for /Fiscal2/) print it by name:
  "Chair Torkelson renewed the motion that HF3393, as amended, be placed on the General Register and requested a roll
  call vote. The results were as follows: AYES: TORKELSON, Paul, GOP Chair / FRAZIER, Cedrick, DFL Chair / ... NAYS:
  ... On a vote of 28 ayes and 0 nays, THE MOTION PREVAILED."
Each committee's minutes are listed at /Committees/minutes/<committee id> (the Legislature's ids: 94024 is the 94th's
Ways and Means), each meeting's at /Committees/minutes/<committee id>/<meeting id>.

Requests (www.house.mn.gov, at fetch.py's pace, one a second after the last answer, robots.txt obeyed): for the current
Legislature each House committee's list once a day and each new meeting's minutes once; a past Legislature's lists once.
The committees are those in committees_house.json (fetch.py). At most --minutes a run (the first copy, about 800
meetings a Legislature, takes a few runs).

Writes data/mn/<first year>/minutes/<committee id>_<meeting id>.txt.gz (the minutes' text) and
data/mn/<first year>/minutes.json: {"lists": {committee id: day read}, "meetings": {"94024/101754": {"date",
"committee", "file"}}}. convert.py's committee_votes() reads the votes from the saved text with `votes()`.

Only a roll call on the bill's own question counts: the motion that the bill be placed on the General Register (or the
Consent Calendar), be recommended to pass, or be re-referred, made by the member who first moved the bill in that meeting
(or renewed); never an amendment, a motion to lay over, or a competing motion to send the bill elsewhere. A failed one is
kept with its result. Names must add up to the minutes' own count ("On a vote of 14 ayes and 13 nays"), else the vote is
left out.

Usage: python3 states/mn/minutes.py [--minutes N]      (a run)
       python3 states/mn/minutes.py --show <file.txt.gz>  (a file's text and the votes read from it)
"""
import gzip, html, json, os, re, sys, time
from datetime import date, datetime

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

HOUSE = "https://www.house.mn.gov"
FIRST = 2023  # the 93rd Legislature on


def page_text(body):
    """The minutes' text from a page: one line per paragraph or list line."""
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>|</p>|</div>|</li>|</tr>|</h\d>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")
    lines = [" ".join(ln.split()) for ln in s.split("\n")]
    lines = [ln for ln in lines if ln]
    start = next((i for i, ln in enumerate(lines) if re.search(r"\bcalled the meeting to order\b", ln, re.I)), None)
    if start is None:
        return ""
    head = max(0, start - 8)
    end = next((i for i in range(start, len(lines)) if re.match(r"(?:About the Legislature|Minnesota House of "
                                                                   r"Representatives \S+ \d{3})", lines[i])), len(lines))
    return "\n".join(lines[head:end])


# "TORKELSON, Paul, GOP Chair", "ANDERSON, Paul (GOP Co-Chair)", "COULTER, Nathan (ABSENT)", "JORDAN, Sydney".
NAME_LINE = re.compile(r"^([A-ZÀ-Ý][A-Za-zÀ-ÿ'’\- ]+?)[,.]\s*([A-Za-zÀ-ÿ][\w'’.\- ]*?)\s*(?:,\s*[\w\- ]*Chair\w*|\(([^)]*)\))?\s*$")
# A surname alone, as some committees print their roll calls ("Stephenson", "Kotyza-Witthuhn").
LONE = re.compile(r"^((?:[A-Z][a-zà-ÿ]|[A-Z]{2})[A-Za-zÀ-ÿ'’.\-]*(?: [A-Z][A-Za-zÀ-ÿ'’.\-]+)?)$")
MANY = re.compile(r"([A-ZÀ-Ý][A-ZÀ-Ý'’\-]+(?: [A-ZÀ-Ý][A-ZÀ-Ý'’\-]+)?),\s*([A-Z][a-zà-ÿ'’\-]+)[ ,]*")
BILL = re.compile(r"\b([HS])\.?\s?F\.?\s?0*(\d{1,4})\b")
# The tally under the names: "On a vote of 14 ayes and 13 nays, THE MOTION PREVAILED.", "There being 15 ayes and 13
# nays, THE MOTION PREVAILED.", "With seven ayes and seven nays, the MOTION DOES NOT PREVAIL." (sometimes over two lines)
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
COUNT = r"(\d+|" + "|".join(WORDS) + ")"
# ("On a vote of 11 Nays and 12 Ayes THE MOTION PREVAILED." too.)
RESULT = re.compile(r"(?:On a vote of|There being|There were|The vote was|With) " + COUNT + r" (ayes?|nay(?:e)?s?|noes?),? (?:and )?" +
                    COUNT + r" (ayes?|nay(?:e)?s?|noes?),?\s*THE (?:MOTION|AMENDMENT)\s+(PREVAILED|PREVAILS|DID NOT PREVAIL|"
                    r"DOES NOT PREVAIL|FAILED|WAS ADOPTED|WAS NOT ADOPTED)", re.I)


def count(word):
    return int(word) if word.isdigit() else WORDS.index(word.lower())


def tally(m):
    """A RESULT match -> (ayes, nays, "P" | "F")."""
    a, b = count(m.group(1)), count(m.group(3))
    yes, no = (a, b) if m.group(2).lower().startswith("aye") else (b, a)
    return yes, no, "P" if re.match(r"PREVAIL(?:ED|S)|WAS ADOPTED", m.group(5), re.I) else "F"
# Where a motion sends the bill: "be placed on the General Register", "be re-referred to the Committee on Ways and
# Means", "to re-refer HF3, as amended, to the General Register", "be recommended to pass".
DEST = re.compile(r"\bbe\s+(?:re-?referred|referred|placed|sent|recommended)\s+(?:to\s+|on\s+)?(.*)$|"
                  r"\bto re-?refer\b.*?\bto\s+(.*)$", re.I)
MOTION = re.compile(r"\bmoved\b|\brenewed (?:the|his|her|their) motion|requested a roll call (?:vote )?on (?:the motion|[HS]\.?\s?F)", re.I)
RENEWED = re.compile(r"\brenewed (?:the|his|her|their) motion", re.I)


def destination(line):
    """A motion's destination, folded ("general register", "ways means", "pass"), or ""."""
    m = DEST.search(line)
    if not m:
        return ""
    d = (m.group(1) or m.group(2) or "").lower()
    d = re.split(r"\.(?:\s|$)| and requested| the results| and (?:representative|chair|co-chair|vice)\b", d)[0]
    d = re.sub(r"\b(?:the|committee|on|of|and|finance|policy)\b|[^a-z ]", " ", d)
    return " ".join(d.split())


def names(lines):
    """[(Last, First or "", note in brackets or "")] from name lines."""
    out = []
    for ln in lines:
        ln = re.sub(r"^Rep(?:resentative)?\.?\s+", "", ln.strip())
        many = list(MANY.finditer(ln))
        if len(many) > 1 and not MANY.sub("", ln).strip(" ,"):
            # (A whole list on one line: "KOZNICK, Jon MYERS, Andrew ANDERSON, Patti ...")
            out += [(x.group(1).title(), x.group(2), "") for x in many]
            continue
        m = NAME_LINE.match(ln)
        if m:
            out.append((m.group(1).strip().title(), m.group(2).strip(), m.group(3) or ""))
        elif LONE.match(ln):
            out.append((ln.strip().title() if ln.strip().isupper() else ln.strip(), "", ""))
    return out


def members(lines):
    """The committee's voting members as the minutes list them: "Members present:" and "Members excused:" (or
    "absent"), not the non-voting ones."""
    out, take = [], False
    for ln in lines[:200]:
        if re.search(r"\bmoved\b|testif|presented|\b[HS]\.?F\.? ?\d", ln, re.I):
            break
        if re.match(r"^(?:Members?\s+(?:present|excused|absent)|Excused|Absent)\b", ln, re.I):
            take = True
        elif re.match(r"^Non-?voting", ln, re.I):
            take = False
        elif take:
            out += [(a, b) for a, b, _ in names([ln])]
    return out


def block(lines, k):
    """The roll call starting at lines[k] ("AYES" or "AYES:"): (ayes, nays, passed, absent, result match, next index)."""
    ay, ny, pas, ab = [], [], [], []
    group, res, n = ay, None, k + 1
    while n < len(lines) and n < k + 200:
        t = lines[n].strip()
        if re.match(r"^NAYS\b", t, re.I):
            group = ny
        elif re.match(r"^(?:PASS|ABSTAIN|PRESENT)\b", t, re.I):
            group = pas
        elif re.match(r"^[A-Z][A-Z ]{3,}:$", t) or re.match(r"^(?:ABSENT|EXCUSED|NOT VOTING|ABESENT)\b", t):
            group = ab  # ("ABSENT:", "EXCUSED:", "NOT VOTING:", and "ABESENT:" as typed once)
        elif RESULT.search(t) or (re.search(r"On a vote of|There being|^With ", t, re.I) and n + 1 < len(lines)
                                  and RESULT.search(t + " " + lines[n + 1])):
            res = RESULT.search(t) or RESULT.search(t + " " + lines[n + 1])
            break
        elif names([t]):
            for last, first, note in names([t]):
                (ab if re.search(r"absent|excused", note, re.I) else group).append((last, first))
        else:
            break
        n += 1
    return ay, ny, pas, ab, res, n + 1


def votes(text):
    """[{"bill": "HF3393", "motion", "yes", "no", "ayes": [(Last, First)], "nays", "passed" (PASS or PRESENT), "absent",
    "members" (present or excused at the meeting's start), "result": "P" | "F"}] for each roll call on a bill's own
    question in a meeting's minutes."""
    lines = text.split("\n")
    roster = members(lines)
    # Each bill's own motion: where its last "renewed the motion" sends it (the motion the meeting ends on for the bill).
    main = {}
    for ln in lines:
        bm = BILL.search(ln)
        if bm and RENEWED.search(ln) and destination(ln):
            main[f"{bm.group(1)}F{int(bm.group(2))}"] = destination(ln)
    out, k = [], 0
    while k < len(lines):
        if not re.match(r"^AYES\b\s*:?\s*$", lines[k].strip(), re.I):
            k += 1
            continue
        ay, ny, pas, ab, res, nxt = block(lines, k)
        # The motion voted on: the nearest line before the roll call that moves or renews one, or asks for the roll call
        # on a bill ("Co-Chair West requested a roll call on HF3603 as amended be re-referred to the General Register").
        j = k - 1
        while j >= 0 and k - j < 8 and not MOTION.search(lines[j]):
            j -= 1
        motion = lines[j] if j >= 0 and k - j < 8 else ""
        k = nxt
        bm = BILL.search(motion)
        if not res or not bm:
            continue
        b = f"{bm.group(1)}F{int(bm.group(2))}"
        dest = destination(motion)
        if not dest or re.search(r"\bamendment\b|\blaid over\b|\blay\b.*\bover\b|\btable\b|reconsider", motion, re.I):
            continue
        if not RENEWED.search(motion) and b in main and main[b] != dest:
            # A competing motion: the bill's own motion (renewed later) sends it elsewhere; "Representative Acomb moved
            # that HF1218, as amended, be re-referred to the Environment ... Committee" while the chair's is the General
            # Register.
            continue
        yes, no, result = tally(res)
        if (len(ay), len(ny)) != (yes, no):
            continue
        out.append({"bill": b, "motion": motion, "yes": yes, "no": no, "ayes": ay, "nays": ny, "passed": pas,
                    "absent": ab, "members": roster,
                    "result": result})
    return out


def legislature(year):
    return 94 + (year - 2025) // 2


def run(minutes):
    from states.mn import fetch as F  # (here, so convert.py can read votes() without the download's setup)
    deadline = time.time() + minutes * 60
    today = date.today()
    for year in sorted((int(f) for f in os.listdir(F.DATA) if re.fullmatch(r"\d{4}", f) and int(f) >= FIRST),
                       reverse=True):
        folder = os.path.join(F.DATA, str(year))
        comms = F.load(os.path.join(folder, "committees_house.json"), {}) or {}
        if not comms:
            continue
        ls = legislature(year)
        live = today.year <= year + 1
        idx_path = os.path.join(folder, "minutes.json")
        idx = F.load(idx_path, {}) or {}
        lists, meetings = idx.setdefault("lists", {}), idx.setdefault("meetings", {})
        os.makedirs(os.path.join(folder, "minutes"), exist_ok=True)
        new = 0
        for cid in sorted(comms):
            if not cid.startswith(str(ls)) or time.time() > deadline:
                continue
            read = lists.get(cid)
            if read and (not live or read >= today.isoformat()):
                continue  # (the current Legislature's lists once a day, a past one's once)
            page = F.text_of(F.request(f"{HOUSE}/Committees/minutes/{cid}", f"House committee {cid} minutes list"))
            if page is None:
                continue
            for mid, when in re.findall(rf'/Committees/minutes/{cid}/(\d+)"[^>]*>[^<]*</a>\s*-\s*(\d{{1,2}}/\d{{1,2}}/\d{{4}})',
                                        page, re.I):
                key = f"{cid}/{mid}"
                if key not in meetings:
                    meetings[key] = {"date": datetime.strptime(when, "%m/%d/%Y").date().isoformat(),
                                     "committee": comms[cid].get("name", ""), "file": None}
            lists[cid] = today.isoformat()
        F.save(idx, idx_path)
        for key in sorted(meetings, key=lambda k: meetings[k]["date"], reverse=True):
            m = meetings[key]
            if m.get("file") or m.get("tries", 0) >= 3:
                continue
            if time.time() > deadline:
                break
            body = F.text_of(F.request(f"{HOUSE}/Committees/minutes/{key}", f"House minutes {key}"))
            t = page_text(body) if body else ""
            if not t:
                m["tries"] = m.get("tries", 0) + 1
                continue
            name = key.replace("/", "_") + ".txt.gz"
            with gzip.open(os.path.join(folder, "minutes", name), "wt", encoding="utf-8") as f:
                f.write(t)
            m["file"] = name
            new += 1
            if new % 25 == 0:
                F.save(idx, idx_path)
        F.save(idx, idx_path)
        have = sum(1 for m in meetings.values() if m.get("file"))
        print(f"{year}: House committee minutes {have} of {len(meetings)} read ({new} this run)", flush=True)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--show"]:
        t = gzip.open(args[1], "rt", encoding="utf-8").read() if args[1].endswith(".gz") else open(args[1]).read()
        if "<html" in t[:2000].lower():
            t = page_text(t)
        print(t)
        print("----")
        for v in votes(t):
            print(v["bill"], v["yes"], v["no"], v["result"], "|", v["motion"][:160])
            print("   nays:", ", ".join(f"{a} {b}" for a, b in v["nays"]), "| absent:", ", ".join(a for a, _ in v["absent"]))
        return
    minutes = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 15
    from states.mn import fetch as F
    try:
        run(minutes)
    except F.Refused as e:
        print(f"House minutes: refused ({e}); stopped", flush=True)


if __name__ == "__main__":
    main()
