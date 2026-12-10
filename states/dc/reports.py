#!/usr/bin/env python3
"""The District's committee votes, from the committees' reports (2026-12-02; notes/committee-votes-survey.md).

LIMS records no committee roll calls, but each committee report has a "Committee Action" section naming how each
Councilmember voted on reporting the bill. The reports are PDFs under lims.dccouncil.gov/downloads/, which LIMS's
robots.txt bars ("Disallow: /", as it bars the API). **The owner's decision (2026-12-02, her words): "Yes, read DC's
committee reports as discussed."**: only the reports the LIMS API itself links (each permanent bill's details,
`committeeMarkup[].committeeReport`, already downloaded by fetch_lims.py), nothing else under /downloads/; paced as the
API (one request every few seconds, the User-Agent naming statebilltracker.org); each report read once.

Each run, for each Council Period folder in data/dc/lims/: every report URL in the details not yet read (newest mark-ups
first) is downloaded once, turned to text (pdftotext -layout), and only its first page's top (the committee's name) and
its "Committee Action" section are kept, in data/dc/lims/<period>/reports.json ({url: {"bill", "day", "committee",
"head", "action", "read"}}); the PDF isn't kept (some are 15 MB with their attachments; the budget acts' run past 80 MB,
and are skipped). A download that fails is tried again on two later runs.

`votes(text)` reads a section's votes for convert.py (states/dc/convert.py's `committee_votes()`). Each committee writes
its own way; two kinds:
- lists: "the Committee voted 5-0 to approve the Committee Report and Print, with the members present voting as follows:
  YES: Chairperson Frumin and Councilmembers Parker, Henderson, White, and Felder. NO: PRESENT: ABSENT:" ("AYE:",
  "Committee members voting in favor:", "NO: [None.]", "ABSENT: (2) Councilmembers Silverman and Bonds"; the Housing
  Committee's section is headed "Vote on the Measure and Report");
- a sentence (the Committee of the Whole): "the vote on the Print was twelve to one (Chairman Mendelson and
  Councilmembers Allen, ... voting aye; Councilmember Pinto voting nay)", "the voice vote on the print was unanimous
  (Chairman Mendelson and Councilmembers ... voting aye; Councilmember Lewis George absent)".
Only votes on the bill itself count: the committee print, the report, or both en bloc; never amendments. Where the
print and the report are voted on separately, the print's vote (the bill's text) is the one kept. A vote whose stated
count ("voted 5-0") differs from the names read is left out.

Usage: python3 states/dc/reports.py [--minutes N] [period ...]
"""
import collections, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.dc import profile as P

ROOT = os.path.join(P.DATA, "lims")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 4.0
MAX_BYTES = 80 * 1024 * 1024
TRIES = 3
# Only the reports LIMS links, by their own path: /downloads/LIMS/<id>/Committee_Report/<B26-0164>-Committee_Report1.pdf
URL = re.compile(r"^https://lims\.dccouncil\.gov/downloads/LIMS/\d+/Committee_Report/[^/?#]+\.pdf(?:\?Id=\d+)?$", re.I)
BUDGET = 0.0
STARTED = time.time()
STATS = collections.Counter()
_last = [0.0]


def _load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path, obj):
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def linked(folder):
    """[(url, bill, mark-up day)] for every committee report the period's details link (each URL once)."""
    out, seen = [], set()
    ddir = os.path.join(folder, "details")
    for name in sorted(os.listdir(ddir)) if os.path.isdir(ddir) else []:
        d = _load(os.path.join(ddir, name)) or {}
        for mk in d.get("committeeMarkup") or []:
            u = (mk.get("committeeReport") or "").strip()
            if u and URL.match(u) and u not in seen:
                seen.add(u)
                out.append((u, d.get("legislationNumber") or name[:-5], (mk.get("committeeActionDate") or "")[:10]))
    return out


def download(url):
    """The PDF's bytes, DELAY seconds after the last request; "big" for one over MAX_BYTES; None on failure."""
    wait = _last[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=180) as r:
            if int(r.headers.get("Content-Length") or 0) > MAX_BYTES:
                return "big"
            b = r.read(MAX_BYTES + 1)
        if len(b) > MAX_BYTES:
            return "big"
        if not b.startswith(b"%PDF"):
            print(f"{url}: not a PDF", flush=True)
            return None
        return b
    except urllib.error.HTTPError as e:
        print(f"{url}: HTTP {e.code}", flush=True)
    except (OSError, ValueError) as e:
        print(f"{url}: {type(e).__name__}", flush=True)
    return None


def to_text(pdf):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "r.pdf")
        with open(p, "wb") as f:
            f.write(pdf)
        r = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, timeout=300)
        return r.stdout.decode("utf-8", "replace")


# The section's heading: "X. COMMITTEE ACTION", "IX.     COMMITTEE ACTION", "COMMITTEE ACTION" alone on its line (not the
# table of contents' "COMMITTEE ACTION ........ 19"; not "COMMITTEE ACTION AND REASONING", the discussion); the Housing
# Committee's reports have "Vote on the Measure and Report" instead.
HEAD = re.compile(r"^[ \t]*(?:[IVXL]+\.|[A-Z]\.|\d+\.)?[ \t]*(?:COMMITTEE\s+ACTION(?:\s+AND\s+VOTE|\s+&\s+VOTE|\s+ON\s+THE\s+BILL)?"
                  r"|Committee\s+Action(?:\s+and\s+Vote)?|Vote\s+on\s+the\s+Measure(?:\s+and\s+Report)?)[ \t]*:?[ \t]*$", re.M)
# Where it ends: the attachments' list.
NEXT = re.compile(r"^[ \t]*(?:[IVXL]+\.[ \t]*|[A-Z]\.[ \t]+|\([A-Z]\)[ \t]+)?(?:LIST OF ATTACHMENTS|ATTACHMENTS?|Attachments)[ \t]*:?[ \t]*$", re.M)
LIMIT = 20000


def section(text):
    """The "Committee Action" section's text, from its heading to the attachments' list, or "". The table of contents
    names it too ("IX. Committee Action" with no dots), and a chronology may have a "C. Committee Action": the last
    heading whose text speaks of a vote."""
    text = text.replace("\f", "\n")
    for h in reversed(list(HEAD.finditer(text))):
        body = text[h.end():]
        m = NEXT.search(body)
        body = (body[:m.start()] if m else body)[:LIMIT].strip()
        if re.search(r"\bvot(?:e|ed|es|ing)\b|^\s*(?:YES|AYES?)\s*:", body, re.I | re.M):
            return body
    return ""


def committee(head):
    """The committee's name from the top of the report's first page: "COMMITTEE ON HUMAN SERVICES" -> "Human Services";
    "Committee of the Whole"; "Transportation & the Environment" -> "Transportation and the Environment"."""
    head = head.replace("\f", "\n")
    m = re.search(r"^[ \t]*COMMITTEE\s+(?:ON\s+(?:THE\s+)?([A-Z][A-Za-z ,&'\-]+?)|(OF\s+THE\s+WHOLE))[ \t]*$", head, re.M | re.I)
    if not m:
        m = re.search(r"\bCommittee\s+(?:on\s+(?:the\s+)?([A-Z][A-Za-z ,&'\-]+?)|(of\s+the\s+Whole))\s*(?:\n|,|$)", head)
    if not m:
        return ""
    if m.group(2):
        return "Committee of the Whole"
    name = re.sub(r"\s+", " ", m.group(1)).strip(" ,")
    if name.isupper():
        name = " ".join(w if w in ("and", "of", "the") else w.capitalize() for w in name.lower().split())
    return name.replace("&", "and")


def period(folder):
    path = os.path.join(folder, "reports.json")
    done = _load(path, {}) or {}
    links = linked(folder)
    todo = [x for x in links if x[0] not in done or (not done[x[0]].get("read") and not done[x[0]].get("skip")
                                                      and done[x[0]].get("tries", 0) < TRIES)]
    todo.sort(key=lambda x: x[2], reverse=True)  # newest mark-ups first
    got = failed = 0
    for url, bill, day in todo:
        if BUDGET and time.time() - STARTED > BUDGET:
            break
        e = done.get(url) or {"bill": bill, "day": day, "tries": 0}
        pdf = download(url)
        if pdf == "big":
            e["skip"] = "over 80 MB"
            failed += 1
        elif pdf is None:
            e["tries"] = e.get("tries", 0) + 1
            failed += 1
        else:
            t = to_text(pdf)
            head = t.replace("\f", "\n")[:2500]
            e.update({"committee": committee(head), "head": head, "action": section(t), "read": int(time.time())})
            got += 1
        done[url] = e
        if (got + failed) % 10 == 0:
            _save(path, done)
    _save(path, done)
    read = sum(1 for e in done.values() if e.get("read"))
    found = sum(1 for e in done.values() if e.get("action"))
    print(f"{os.path.basename(folder)}: {len(links)} reports linked, {read} read ({found} with a Committee Action "
          f"section); {got} read now, {failed} failed or skipped, {max(0, len(todo) - got - failed)} left for the next run",
          flush=True)


# ---- reading a section's votes ------------------------------------------------------------------------------------------

WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen".split())}
NUM = r"(?:\d{1,2}|" + "|".join(WORDS) + r")"
# Titles before names: "Chairman Mendelson and Councilmembers Allen", "Committee Chair Robert White, Jr., Council Chair Phil
# Mendelson", "Ward 2 Councilmember Brooke Pinto", "At-Large Councilmember".
TITLES = re.compile(r"\b(?:(?:Committee|Council|Vice[- ])\s*)?(?:Chair(?:man|woman|person)?|Council\s*members?|Members?)\b\.?|"
                    r"\b(?:At[- ]Large|Ward\s+\d)\b", re.I)
SUFFIX = re.compile(r"^(?:Jr|Sr|II|III|IV)\.?$", re.I)
NONE = re.compile(r"^[\[(]?\s*(?:none|n/?a|0|zero|no one|_+|-+|–|—)?\s*\.?\s*[\])]?$", re.I)


def clean(text):
    """The section without the pages' furniture: page numbers ("4", "Page 12 of 14"), running heads ("Committee of the Whole
    June 3, 2025", "Report on Bill 26-53 Page 40 of 40")."""
    keep = []
    for line in text.replace("\r", "").replace("\f", "\n").split("\n"):
        x = line.strip()
        if re.fullmatch(r"(?:Page\s+)?\d{1,4}(?:\s+of\s+\d{1,4})?", x, re.I) or \
                re.search(r"\S\s{4,}(?:Page\s+\d+\s+of\s+\d+|[A-Z][a-z]+\.? \d{1,2}, \d{4})$", x) or \
                re.match(r"Report on (?:Bill|B)\s?\d", x) or \
                re.fullmatch(r"Committee\s*(?:on|of)\s*(?:the\s*)?[A-Z][A-Za-z ,&]+ [A-Z][a-z]+ \d{1,2}, \d{4}", x) or \
                re.match(r"\d{0,2}\s*https?://", x) or re.fullmatch(r"Committee (?:on|of) [A-Za-z ,&]+", x):
            continue
        keep.append(line)
    return "\n".join(keep)


def names(s):
    """"Chairman Mendelson and Councilmembers Allen, Bonds, R. White, and Lewis-George" -> ["Mendelson", "Allen", "Bonds",
    "R. White", "Lewis-George"]; "None", "[None.]", "_", "(0)" -> []; None when it isn't a list of names."""
    s = re.sub(r"\(\d+\)", " ", s or "")
    s = re.sub(r"\s+", " ", s).strip(" .;:")
    if NONE.match(s):
        return []
    s = TITLES.sub(",", s)
    out = []
    for part in re.split(r",|;|\band\b|&", s):
        part = part.strip(" .:")
        if not part or SUFFIX.match(part) or NONE.match(part):
            continue
        part = re.sub(r"\s+(?:Jr|Sr|II|III|IV)\.?$", "", part)
        if not re.fullmatch(r"(?:[A-Z]\.\s?)?[A-Z][A-Za-z'’\-]+(?: [A-Z]\.)?(?: [A-Z][A-Za-z'’\-]+){0,2}", part):
            return None
        out.append(part)
    return out


def _count(w):
    w = (w or "").lower().strip()
    return int(w) if w.isdigit() else WORDS.get(w)


def what(s):
    """What a motion was on: "print", "report", "both", "amendment", or ""."""
    s = s.lower()
    if re.search(r"\bamendments?\b", s):
        return "amendment"
    p = bool(re.search(r"\bprint\b|\bmeasure\b|\bbill\b", s))
    r = bool(re.search(r"\breport\b", s))
    return "both" if p and r else "print" if p else "report" if r else ""


def tally(s):
    """The count a sentence states: "voted 5-0", "three to zero", "was twelve to one", "11-2" -> (5, 0); else None."""
    m = re.search(rf"\b({NUM})\s*(?:-|–|to)\s*({NUM})\b", s, re.I)
    return (_count(m.group(1)), _count(m.group(2))) if m else None


LABEL = re.compile(r"(?:^|\n)[ \t]*(?:Committee\s+)?(?:(?:Members?|Councilmembers?)\s+)?(?:(?P<Y>YES|YEAS?|AYES?|(?:voting\s+)?in\s+favor"
                   r"|voting\s+(?:yes|aye))|(?P<N>NO|NAYS?|NOES|(?:voting\s+)?(?:against|opposed)|voting\s+(?:no|nay))|"
                   r"(?P<B>(?:voting\s+)?present|ABSTAIN(?:ED|ING|S)?|ABSTENTIONS?)|(?P<A>absent|EXCUSED|NOT\s+PRESENT|NOT\s+VOTING))"
                   r"[ \t]*(?:\(\d+\))?[ \t]*:", re.I)


def _listed(t):
    """The labelled lists ("YES: ... NO: ... PRESENT: ... ABSENT: ..."): [(start, {"Y", "N", "B", "A": [names]})]."""
    marks = list(LABEL.finditer(t))
    out, i = [], 0
    while i < len(marks):
        if marks[i].lastgroup != "Y":
            i += 1
            continue
        lists, start, j, ok = {"Y": [], "N": [], "B": [], "A": []}, marks[i].start(), i, True
        while j < len(marks) and (j == i or marks[j].lastgroup != "Y"):
            end = marks[j + 1].start() if j + 1 < len(marks) else len(t)
            # (A list ends at a blank line before a sentence: "Following the vote, the meeting was adjourned.")
            chunk = re.split(r"\n[ \t]*\n(?=\s*[A-Z][a-z]+\s+[a-z])", t[marks[j].end():end])[0]
            # (Or "NO: The meeting was adjourned at 3:03 PM.", "ABSENT: None The meeting adjourned at 1:15 p.m.")
            got = names(re.split(r"\bThe\s+(?:meeting|Committee)\b", chunk)[0])
            if got is None:
                ok = False
            else:
                lists[marks[j].lastgroup] += got
            j += 1
        if ok:
            out.append((start, lists))
        else:
            STATS["lists not read"] += 1
        i = j
    return out


SAY = {"aye": "Y", "ayes": "Y", "yes": "Y", "in favor": "Y", "in support": "Y", "nay": "N", "no": "N", "against": "N",
       "opposed": "N", "present": "B", "abstaining": "B", "abstained": "B", "absent": "A", "not present": "A", "excused": "A"}


def _said(t):
    """The sentence form: "the voice vote on the print was unanimous (Chairman Mendelson and Councilmembers Allen, ...
    voting aye; Councilmember Gray absent)", "the roll call vote on the print 11-2 (... vote aye; Councilmembers Gray and
    Henderson no)": [(start, lists, the words before)]."""
    out = []
    for m in re.finditer(r"\(([^()]{8,1500})\)", t):
        inside = re.sub(r"\s+", " ", m.group(1)).strip()
        before = re.sub(r"\s+", " ", t[max(0, m.start() - 500):m.start()])
        if not re.search(r"\bvot(?:e|es|ed|ing)\b|\bunanimous|roll\s+call", before[-200:], re.I):
            continue
        lists = {"Y": [], "N": [], "B": [], "A": []}
        ok, verb = True, False
        for part in inside.split(";"):
            part = part.strip()
            pm = re.match(r"(.+?)\s+(?:(?:were|was)\s+)?(?:voting|voted|vote|votes)?\s*(aye|ayes|yes|in favor|in support|nay|no|against|"
                          r"opposed|present|abstaining|abstained|absent|not present|excused)\.?$", part, re.I)
            if pm:
                got, code, verb = names(pm.group(1)), SAY[pm.group(2).lower()], True
            else:
                # (A unanimous voice vote may name who was there with no verb: "(Chairman Mendelson and Councilmembers
                # Allen, ... ; Councilmember Gray absent)".)
                got, code = names(part), "Y"
            if got is None:
                ok = False
                break
            lists[code] += got
        if not ok or not lists["Y"] or not (verb or re.search(r"unanimous", before[-200:], re.I)):
            continue
        out.append((m.start(), lists, before))
    return out


def votes(text):
    """[{"on": "print"|"report"|"both"|"", "yes", "no", "Y", "N", "B", "A": [names]}] for each vote on the bill a section
    names member by member, in order. A vote whose stated count ("voted 5-0") differs from its names is left out."""
    t = clean(text)
    found = []
    for start, lists in _listed(t):
        before = re.sub(r"\s+", " ", t[max(0, start - 700):start]).strip()
        # (The sentence that says what was voted on: "the Committee voted 5-0 to approve the Committee Report and Print".)
        sents = re.split(r"(?<=[a-z0-9)”\"])\.\s+(?=[A-Z])", before)
        motion = next((x for x in reversed(sents) if re.search(r"vot|approv|moved|adopt", x, re.I)), "")
        found.append((start, lists, motion))
    for start, lists, before in _said(t):
        # (Only this sentence: the words since the last full stop or closing parenthesis.)
        motion = re.split(r"\)|(?<=[a-z0-9”\"])\.\s+(?=[A-Z])", before)[-1]
        found.append((start, lists, motion))
    out = []
    for start, lists, motion in sorted(found, key=lambda x: x[0]):
        on = what(motion)
        if on == "amendment":
            continue
        v = {"on": on, **lists, "yes": len(lists["Y"]), "no": len(lists["N"])}
        said = tally(motion)
        if said and None not in said and said != (v["yes"], v["no"]):
            STATS["count differs from the names"] += 1
            continue
        out.append(v)
    return out


def decision(text):
    """The vote on the bill a section records: the print's (or the print and report together), else the report's, else
    the only vote; None when none is named member by member."""
    vs = votes(text)
    for want in (("both", "print"), ("report",), ("",)):
        hit = [v for v in vs if v["on"] in want]
        if hit:
            return hit[-1]
    return None


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--minutes" in args:
        i = args.index("--minutes")
        BUDGET = float(args[i + 1]) * 60
        del args[i:i + 2]
    if not os.path.isdir(ROOT):
        raise SystemExit("no LIMS folder: run states/dc/fetch_lims.py first")
    for name in sorted(os.listdir(ROOT), reverse=True):
        if name.isdigit() and (not args or name in args):
            period(os.path.join(ROOT, name))
