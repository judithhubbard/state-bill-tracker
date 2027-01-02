#!/usr/bin/env python3
"""Our federal laws against Congress.gov's own list of them (2027-01-02, the owner's yes, after 178 bills signed or vetoed
on December 30-31 still showed "On the President's desk"). Daily in publish.yml's data checks.

The Congress.gov API's law/<congress>/pub and /priv list every bill that became a law, with its number: two or three
requests. FAIL when a bill on that list isn't a law here, isn't here at all, or has another law number. A law here that
the list doesn't have yet is usual: the number comes days to weeks after the signature, so it's a LOOK only after WAIT
days. The Congress just ended is read too until March 1, while its last laws get their numbers.

  python3 tools/law_check.py [congress ...]
The key: CONGRESS_API_KEY or ~/.congress_api_key. No key or no answer: says so, and fails only when run on GitHub."""
import os, re, sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from states.us import convert as C  # noqa: E402
from states.us import fetch as F  # noqa: E402
from states.us import meetings  # noqa: E402
from states.us import profile as P  # noqa: E402

WAIT = 45  # days a signed bill may go without a number on the list
# Bills checked by hand whose difference is the list's own, each with its reason: {(congress, "HR1"): "why"}.
KNOWN = {}


def listed(congress, k):
    """{"HR1": "119-21"} from Congress.gov's list, or None if it didn't answer."""
    out = {}
    for kind in ("pub", "priv"):
        rows = F.api_all(f"law/{congress}/{kind}", "bills", k)
        if rows is None:
            return None
        for b in rows:
            out[b["type"].upper() + str(b["number"])] = next((x["number"] for x in b.get("laws") or []), "")
    return out


def compare(congress, theirs, recs, today):
    """[(level, words)]"""
    ours = {n: r for r in recs for n in r["nums"]}
    out = []
    gone = [n for n in theirs if n not in ours]
    notlaw = [n for n in theirs if n in ours and ours[n]["stage"] != 5]
    other = [f"{n} ({ours[n]['chapter']} here, {num} there)" for n, num in theirs.items()
             if n in ours and ours[n]["stage"] == 5 and ours[n].get("chapter") and num
             and re.sub(r"\D*(\d+-\d+)$", r"\1", str(ours[n]["chapter"])) != num]
    for words, rows in (("aren't on the site", gone), ("aren't shown as laws here", notlaw), ("have another law number here", other)):
        rows = [x for x in rows if (congress, x.split(" ")[0]) not in KNOWN]
        if rows:
            out.append(("FAIL", f"{len(rows)} of Congress.gov's laws {words}: {', '.join(rows[:12])}"))
    late = []
    for r in recs:
        if r["stage"] == 5 and not any(n in theirs or (congress, n) in KNOWN for n in r["nums"]):
            day = str((r["keyDates"] + [""] * 7)[5] or "").split(";")[-1][:10]
            if not day or day < (today - timedelta(WAIT)).isoformat():
                late.append(f"{r['nums'][0]} ({day or 'no date'})")
    if late:
        out.append(("LOOK", f"{len(late)} laws here more than {WAIT} days old aren't on Congress.gov's list: {', '.join(late[:12])}"))
    return out


def main(args):
    k = meetings.key()
    github = bool(os.environ.get("GITHUB_ACTIONS"))
    if not k:
        print("No Congress.gov API key: not checked")
        return int(github)
    today, newest = date.today(), max(C.CONGRESSES)
    congresses = [int(a) for a in args] or ([newest - 1] if today < date(P.session_of_congress(newest), 3, 1) else []) + [newest]
    bad = 0
    for c in congresses:
        theirs = listed(c, k)
        if theirs is None:
            print(f"{c}th Congress: Congress.gov's list of laws didn't answer")
            bad += github
            continue
        session = P.session_of_congress(c)
        recs = C.load_session(session)[0] if session in C.sessions() else []
        laws = sum(r["stage"] == 5 for r in recs)
        print(f"{c}th Congress: {len(theirs)} laws on Congress.gov's list, {laws} here (the newest have no number yet)")
        for level, words in compare(c, theirs, recs, today):
            print(f"  {level} {words}")
            bad += level == "FAIL"
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
