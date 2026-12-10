"""Texas laws' session-law chapters ("Acts 2025, 89th R.S., ch. 1065"), from the Legislative Reference Library's page for
each bill (lrl.texas.gov/legis/billSearch/BillDetails.cfm: its robots.txt allows these pages; the Texas contacts already
read the Library). The Legislature's bill-history files name no chapter (2026-11-28: 0% of Texas laws had one).

Only laws are read (an E020/E025/E030 action: signed, filed without signature, signed with line-item vetoes), each once:
data/tx/<code>/chapters.json {"HB2": 1065}; a page with no chapter yet ({"HB2": 0}) is asked again a week later.
Time-budgeted (a few minutes a run, one page a second): about 1,200 laws a regular session.
Usage: python3 states/tx/chapters.py [session] [minutes]
"""
import glob, json, os, re, sys, time
from datetime import datetime

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
from states.tx import profile as P  # noqa: E402
from states.tx.contacts import get, text  # noqa: E402

PAGE = "https://lrl.texas.gov/legis/billSearch/BillDetails.cfm?legSession={leg}&billtypeDetail={kind}&billnumberDetail={n}"
LAW = re.compile(r"<actionNumber>E0(?:20|25|30)</actionNumber>")
SENT, VETOED = "<actionNumber>E015</actionNumber>", "<actionNumber>E035</actionNumber>"
CHAPTER = re.compile(r"Session Law Chapter:\s*Acts \d{4}, \d+\w* (?:R\.S|\d\w+ C\.S)\., ch\. (\d+)")
RETRY = 7 * 86400


def laws(code):
    """The session's laws, "HB2", from the bill histories. A special session's bills sent to the governor and not vetoed
    too: the Legislature stopped updating the third of 2023's histories a day after sending two (both became law)."""
    law = lambda t: LAW.search(t) or (code[-1] != "R" and SENT in t and VETOED not in t)
    out = []
    for f in glob.glob(os.path.join(P.DATA, code, "billhistory", "*.xml")):
        name = os.path.basename(f)[:-4].replace(" ", "")
        if re.fullmatch(r"[HS]B\d+", name) and law(open(f, errors="replace").read()):
            out.append(name)
    return sorted(out, key=lambda n: (n[0], int(n[2:])))


def main(session, minutes=6):
    code = P.code_of(session)
    path = os.path.join(P.DATA, code, "chapters.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    tried = have.pop("_tried", {})
    now, until = time.time(), time.time() + 60 * minutes
    todo = [n for n in laws(code) if not have.get(n) and now - tried.get(n, 0) > RETRY]
    read = 0
    for n in todo:
        if time.time() > until:
            break
        try:
            page = text(get(PAGE.format(leg=f"{code[:2]}-{'0' if code[2] == 'R' else code[2]}", kind=n[:2], n=n[2:])))
        except Exception as e:
            print(f"chapters {code}: {n} unread ({e}); tried again next run", flush=True)
            break
        m = CHAPTER.search(page)
        have[n] = int(m.group(1)) if m else 0
        if not m:
            tried[n] = now
        read += 1
        time.sleep(1)
    found = sum(1 for k, v in have.items() if v)
    json.dump({**have, "_tried": tried}, open(path, "w"), sort_keys=True)
    print(f"chapters {code}: {read} read now, {found} laws with a chapter, {max(0, len(todo) - read)} left", flush=True)


def load(session):
    """{"HB2": 1065} for the session (laws read so far)."""
    try:
        d = json.load(open(os.path.join(P.DATA, P.code_of(session), "chapters.json")))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if k != "_tried" and v}


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now().year), float(sys.argv[2]) if len(sys.argv) > 2 else 6)
