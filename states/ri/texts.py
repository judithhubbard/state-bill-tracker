#!/usr/bin/env python3
"""Rhode Island's "What it does" for the sessions the site shows in full (2026-11-30): the Legislative Council's
explanation at the end of each bill's text as introduced ("EXPLANATION BY THE LEGISLATIVE COUNCIL OF AN ACT RELATING TO
... *** This act would ..."), from the General Assembly's own file server (webserver.rilegislature.gov/BillText/
BillText<yy>/HouseText<yy>/H5100.pdf; no robots.txt). The same reader as the older years' (states/ri/light.py: url(),
explanation(), pdf_text(), get(), a request a second); before this, current bills showed LegiScan's one-line description.

Each bill is read once (its first number; the companion's only when the first has none), the newest session first and,
within it, the bills that went furthest and moved most recently. A bill with no explanation (local acts, solemnizations)
is kept as "" and not asked again; a file not there yet (a bill just filed) is asked again a week later. Into
data/ri/texts_raw.json: {"<session>": {"H5100": "This act would ...", ...}, "missing": {"2026:H7999": "2026-11-30"}}.
Usage: python3 states/ri/texts.py [--minutes N]   (default 5: it runs in the LegiScan job, which must stay quick)
"""
import json, os, re, sys, time
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.ri import profile as P
# (states/ri/light.py, the older years' reader, is imported only when downloading, in main(): convert.py imports this file
# for read(), and light.py brings legiscan.py, which Rhode Island's build doesn't otherwise read: state_hash.py.)

PATH = os.path.join(P.DATA, "texts_raw.json")
RETRY_DAYS = 7


class Stop(Exception):
    pass


def read():
    try:
        return json.load(open(PATH))
    except (OSError, ValueError):
        return {}


def queue(cache, today):
    """[(session, [numbers])] still to read, in order."""
    from states.ri import convert as C
    rows = []
    for session in sorted(C.sessions(), reverse=True):
        done = cache.get(str(session)) or {}
        recs = C.load_session(session)[0]
        for r in recs:
            nums = [n for n in r.get("nums") or [] if re.match(r"[HS]\d+$", n)]
            if not nums or any(n in done for n in nums):
                continue
            missed = cache.get("missing", {}).get(f"{session}:{nums[0]}")
            if missed and missed > (date.fromisoformat(today) - timedelta(days=RETRY_DAYS)).isoformat():
                continue
            rows.append(((-session, -int(r.get("stage") or 0), "".join(chr(0x10ffff - ord(c)) for c in r.get("last") or "")),
                         session, nums))
    rows.sort(key=lambda x: x[0])
    return [(s, n) for _, s, n in rows]


def main(argv):
    global RL
    from states.ri import light as RL
    minutes = 5.0
    if "--minutes" in argv:
        minutes = float(argv[argv.index("--minutes") + 1])
    import shutil
    if not shutil.which("pdftotext"):
        print("ri texts: no pdftotext; explanations not read", file=sys.stderr)
        return 0
    start, today = time.time(), date.today().isoformat()
    cache = read()
    todo = queue(cache, today)
    print(f"ri texts: {len(todo)} bills to read", file=sys.stderr)
    asked = found = failed = 0
    try:
        for session, nums in todo:
            if time.time() - start > minutes * 60:
                break
            done = cache.setdefault(str(session), {})
            for n in nums:
                u = RL.url(n, session)
                raw = RL.get(u) if u else None
                asked += 1
                if raw is False:
                    failed += 1
                    if failed >= 3:
                        print("ri texts: three failures; stopping here (the rest next run)", file=sys.stderr)
                        raise Stop
                    break
                if raw is None:  # not on the server (yet)
                    cache.setdefault("missing", {})[f"{session}:{nums[0]}"] = today
                    continue
                text = RL.explanation(RL.pdf_text(raw))
                done[n] = text
                if text:
                    found += 1
                    break
            if asked and asked % 50 == 0:
                json.dump(cache, open(PATH, "w"), ensure_ascii=False)
    except Stop:
        pass
    finally:
        json.dump(cache, open(PATH, "w"), ensure_ascii=False)
    print(f"ri texts: {asked} requests, {found} explanations, {failed} failed; "
          f"{max(0, len(todo) - asked)} or so left for later runs", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
