"""County legislatures' resolutions on state bills, as suggestions to a list (2026-12-16, the owner: the Tompkins County
Legislature adopted Resolution 2026-260 urging the Governor to sign S10309 and S1004, and she forgot to add them to her
"Tompkins County 2026 recommended bills" list).

Once a week (.github/workflows/county-resolutions.yml) for each county below: the full Legislature's meetings held since
the last run (the county's iqm2 meeting portal, its calendar), each meeting's adopted items (all but budget adjustments,
contracts and appointments: a title needn't sound like legislation), and each such resolution's own page, whose
RESOLVED clauses name the bills ("S.1004-B (Brouk)/A.5567-B (Simon)"). A bill named there that isn't on the county's list
and wasn't suggested before goes to the list's author as a suggestion (the lists Worker's POST /lists/<slug>/suggest,
the same as a visitor's), with what the resolution asks (sign, veto, pass ...) and its link. She adds it with one click
on Your bills (suggest.js's "Add to the list") or deletes it. Nothing is added to a list here.

The portal's robots.txt asks for one request a minute (Crawl-delay: 60): PAUSE between every request. Requests name
statebilltracker.org only. What was read and suggested is kept in tools/county_resolutions.json (committed by the
workflow), so a meeting is read once and a bill suggested once.

  python3 tools/county_resolutions.py            # read and suggest
  python3 tools/county_resolutions.py --dry      # read and print what it would suggest; nothing sent or kept
  python3 tools/county_resolutions.py --since 2026-10-01 --dry
"""
import html, json, os, re, sys, time, urllib.request
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = os.path.join(HERE, "county_resolutions.json")
LISTS = os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev")
UA = "statebilltracker.org"
PAUSE = 61
# Each county: its meeting portal, the board whose meetings adopt resolutions, the list its suggestions go to, the state
# its bills are from, and the first day to read (a first run reads from there).
COUNTIES = [
    {"id": "tompkins", "name": "Tompkins County Legislature", "portal": "https://tompkinscountyny.iqm2.com",
     "board": "Tompkins County Legislature", "list": "", "state": "ny", "since": "2027-01-01"},
    # (The 2026 list is complete, the owner, 2026-12-16: no more meetings in 2026. It moved to Judith Hubbard's group code,
    # /by/judith-hubbard/tompkins2026; its old slug, bixerg7g7e, now forwards there, so it can't be the 2027 list. "list":
    # the 2027 list's slug once it's made, in January (notes/todo.md); until then nothing is read.)
]
# Items never about state legislation: budget adjustments, appointments and contracts.
NOT_ABOUT = re.compile(r"^(?:budget adjustment|authoriz\w+ to (?:accept|execute|enter)|appoint\w*|re-?appoint\w*|contract)", re.I)
# New York's bill numbers in a resolution: "S.1004-B", "A.11024", "S 10309", "Senate Bill S.1004".
# (Not a county budget's account code, "A1230.54400": 2026-12-16, Resolution 2026-8.)
NY_BILL = re.compile(r"\b([SA])\.?\s?(\d{1,5})(?:-?[A-Z])?\b(?!\.\d)")
FEDERAL = re.compile(r"\b(?:H\.\s?R\.|U\.S\.|Congress|federal)\b", re.I)


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(PAUSE)


class Portal:
    """One request a minute (the portal's Crawl-delay)."""
    def __init__(self, base):
        self.base, self.last = base, 0.0

    def page(self, path):
        wait = self.last + PAUSE - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            return get(self.base + path)
        finally:
            self.last = time.time()


def text(h):
    h = re.sub(r"<script.*?</script>|<style.*?</style>", " ", h, flags=re.S)
    return re.sub(r"[ \t\r\f\v]+", " ", html.unescape(re.sub(r"<[^>]+>", "\n", h)))


def meetings(cal, board):
    """[(id, day), ...] of the board's own meetings on the calendar page, oldest first."""
    out = []
    for m in re.finditer(r'href="/Citizens/Detail_Meeting\.aspx\?ID=(\d+)" title="([^"]*)"', cal):
        info = html.unescape(m.group(2))
        if f"Board:\t{board}" not in info.replace("&#09;", "\t"):
            continue
        when = re.match(r"\w+, (\w+ \d+, \d{4})", info)
        if when:
            out.append((m.group(1), datetime.strptime(when.group(1), "%B %d, %Y").date()))
    return sorted(set(out), key=lambda x: x[1])


def items(page):
    """[(file id, "2026-260", title, result), ...]: the meeting's resolutions and what was done with each."""
    out = []
    for m in re.finditer(r"Detail_LegiFile\.aspx\?(?:[^']*?&)?ID=(\d+)[^']*'>([^<]+)</a>(?:<span class = 'ItemVoteResult'>([^<]*)</span>)?", page):
        num, _, title = html.unescape(m.group(2)).partition(" : ")
        out.append((m.group(1), num.strip(), title.strip(), (m.group(3) or "").strip()))
    return out


def asks(clause):
    """What a RESOLVED clause asks about its bills: "sign", "veto", "pass", "oppose" or "support"."""
    c = clause.lower()
    for word, said in (("veto", "veto"), ("oppos", "oppose"), ("reject", "oppose"), ("sign", "sign"), ("pass", "pass"),
                       ("enact", "pass"), ("adopt", "pass"), ("support", "support")):
        if word in c:
            return said
    return "support"


def bills_in(page):
    """[(number, what it asks, the clause), ...] from a resolution's RESOLVED clauses: one per bill, its first number
    (a "S.1004-B/A.5567-B" pair is one bill: the Senate's and the Assembly's numbers for it)."""
    t = re.sub(r"\s+", " ", text(page))
    out, seen = [], set()
    for clause in re.findall(r"RESOLVED,?(.*?)(?=RESOLVED|\* \* \*|SEQR|$)", t):
        if FEDERAL.search(clause) and not re.search(r"\b(?:state|Albany|Governor|Hochul)\b", clause):
            continue
        # (Pairs: numbers joined by "/" or "and" with only names between them.)
        nums = [(f"{m.group(1)}{m.group(2)}", m.start(), m.end()) for m in NY_BILL.finditer(clause)]
        i = 0
        while i < len(nums):
            n, a, z = nums[i]
            j = i + 1
            while j < len(nums) and re.fullmatch(r"\s*(?:\([^)]*\))?\s*(?:/|and|&)\s*", clause[z:nums[j][1]]) and nums[j][0][0] != n[0]:
                z = nums[j][2]
                j += 1
            if n not in seen:
                seen.add(n)
                out.append((n, [x[0] for x in nums[i:j]], asks(clause), clause.strip()))
            i = j
    return out


def list_bills(slug):
    """The list's bills as bare numbers ("S10309"), its Worker copy (read as the site's own script: not counted)."""
    req = urllib.request.Request(f"{LISTS}/lists/{slug}", headers={"User-Agent": "statebilltracker-admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    return {re.sub(r"(\d)[A-Z]$", r"\1", c.split(":")[-1]) for c in d.get("bills") or []}


WORDS = {"sign": "urges the Governor to sign", "veto": "urges the Governor to veto", "pass": "urges the Legislature to pass",
         "oppose": "opposes", "support": "supports"}


def suggest(county, bill, nums, said, res, day, title, link):
    pair = "/".join(re.sub(r"^([SA])", r"\1 ", n) for n in nums)
    msg = (f"{county['name']} Resolution {res} (adopted {day:%b} {day.day}, {day.year}) {WORDS[said]} {pair}. "
           f"“{title}” {link}")[:1000]
    # (Every number the resolution gives it, "A11024 S10309": the site files a pair under one of them.)
    body = json.dumps({"message": msg, "state": county["state"], "bill": " ".join(nums)[:20], "name": "County resolutions check"}).encode()
    req = urllib.request.Request(f"{LISTS}/lists/{county['list']}/suggest", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "statebilltracker-admin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    dry = "--dry" in sys.argv
    since_arg = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else None
    try:
        seen = json.load(open(SEEN))
    except (OSError, ValueError):
        seen = {}
    sent = 0
    for c in COUNTIES:
        s = seen.setdefault(c["id"], {"meetings": [], "suggested": []})
        if not c["list"]:
            print(f"{c['name']}: no list to suggest to yet; nothing read")
            continue
        since = date.fromisoformat(since_arg or c["since"])
        p = Portal(c["portal"])
        todo = [(i, d) for i, d in meetings(p.page("/Citizens/Calendar.aspx"), c["board"])
                if d >= since and d <= date.today() and i not in s["meetings"]]
        print(f"{c['name']}: {len(todo)} meeting(s) to read since {since}")
        on = list_bills(c["list"])
        for mid, day in todo:
            got = items(p.page(f"/Citizens/Detail_Meeting.aspx?ID={mid}"))
            # (Votes not posted yet: read again next week.)
            done = any(x[3] for x in got)
            # (Every adopted resolution but budget adjustments, contracts and appointments is opened, not only those whose
            # titles sound like legislation: a title such as "Responsible Data Center Development" names no bill or
            # request, 2026-12-16. About 20 pages a week at one a minute.)
            found = [x for x in got if x[3].lower().startswith("adopted") and not NOT_ABOUT.search(x[2])]
            print(f"  {day} (meeting {mid}): {len(found)} resolution(s) about legislation{'' if done else '; no votes posted yet'}")
            for fid, res, title, result in found:
                link = f"{c['portal']}/Citizens/Detail_LegiFile.aspx?ID={fid}"
                for bill, nums, said, clause in bills_in(p.page(f"/Citizens/Detail_LegiFile.aspx?ID={fid}")):
                    why = "on the list" if any(n in on for n in nums) else "suggested before" if bill in s["suggested"] else ""
                    print(f"    {res} {bill} ({'/'.join(nums)}): {said}{' - ' + why if why else ''}")
                    if why or dry:
                        continue
                    if sent >= 5:  # (the Worker takes 5 suggestions a day from one address: the rest next week)
                        done = False
                        continue
                    suggest(c, bill, nums, said, res, day, title, link)
                    s["suggested"].append(bill)
                    sent += 1
            if done and not dry:
                s["meetings"].append(mid)
    if not dry:
        json.dump(seen, open(SEEN, "w"), indent=1)
        print(f"{sent} suggestion(s) sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
