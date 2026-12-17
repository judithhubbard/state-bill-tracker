"""Veto override votes straight from the House Clerk and the Senate, before Congress.gov lists them (2026-12-17, the
owner: the House overrode the veto of H.R. 185, 415-5, roll call 379, hours before Congress.gov had the action).

The House Clerk posts each roll call as clerk.house.gov/evs/<year>/roll<NNN>.xml within minutes; the Senate lists its
votes in www.senate.gov/legislative/LIS/roll_call_lists/vote_menu_<congress>_<session>.xml and posts each as
roll_call_votes/vote<congress><session>/vote_<congress>_<session>_<NNNNN>.xml. Neither site has a robots.txt (fetch.py's
notes). Each run reads the roll calls after the last one it knows (the House: a few, until one isn't there yet; the
Senate: the menu, then the new ones), one a second, saves them where fetch.py's votes() would (data/us/<congress>/votes/),
and keeps the last 10 days' in data/us/<congress>/fastvotes.json: {"votes": [{h, roll, url, session, date, bill, question,
result, yes, no}], "house": {year: last roll}, "senate": {session: last vote}}.

convert.py's fast_votes() adds a veto override vote to its bill as the action Congress.gov will later add itself, while
the bill's actions don't name that roll call yet. Only override votes ("Passage, Objections of the President To The
Contrary Notwithstanding"; the Senate's "On Overriding the Veto"), so nothing else can be counted twice. Never holds the
run back.
"""
import json, os, re, time, urllib.request
from datetime import date, datetime, timedelta

HOUSE = "https://clerk.house.gov/evs/{y}/roll{n:03d}.xml"
SEN_MENU = "https://www.senate.gov/legislative/LIS/roll_call_lists/vote_menu_{c}_{s}.xml"
SEN_VOTE = "https://www.senate.gov/legislative/LIS/roll_call_votes/vote{c}{s}/vote_{c}_{s}_{n:05d}.xml"
OVERRIDE = re.compile(r"objections of the president|overrid(?:e|ing) the veto|over(?:ride)? (?:the )?veto", re.I)
KEEP_DAYS = 10


def _get(url, agent):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": agent})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None


def bill_num(text):
    """"H R 185", "H.R. 185", "S. 12", "H J RES 5" -> "HR185", "S12", "HJRES5"."""
    m = re.match(r"\s*(H\.?\s*J\.?\s*RES\.?|S\.?\s*J\.?\s*RES\.?|H\.?\s*R\.?|S\.?)\s*(\d+)\s*$", text or "", re.I)
    return re.sub(r"[\s.]", "", m.group(1)).upper() + m.group(2) if m else ""


def _tag(x, t):
    m = re.search(rf"<{t}>(.*?)</{t}>", x, re.S)
    return m.group(1).strip() if m else ""


def house(congress, folder, st, agent, year):
    known = [int(m.group(1)) for f in os.listdir(folder) for m in [re.match(rf"house_{year}_(\d+)\.xml$", f)] if m] if os.path.isdir(folder) else []
    last = max([st.get(str(year), 0)] + known[-1:] + sorted(known)[-1:])
    out = []
    for n in range(last + 1, last + 30):
        url = HOUSE.format(y=year, n=n)
        x = _get(url, agent)
        time.sleep(1)
        if not x or "<legis-num>" not in x:
            break
        open(os.path.join(folder, f"house_{year}_{n}.xml"), "w").write(x)
        st[str(year)] = n
        try:
            day = datetime.strptime(_tag(x, "action-date"), "%d-%b-%Y").date().isoformat()
        except ValueError:
            continue
        tot = re.search(r"<totals-by-vote>.*?<yea-total>(\d+)</yea-total>.*?<nay-total>(\d+)</nay-total>", x, re.S)
        out.append({"h": "H", "roll": n, "url": url, "session": "1" if year % 2 else "2", "date": day,
                    "bill": bill_num(_tag(x, "legis-num")), "question": _tag(x, "vote-question"),
                    "result": _tag(x, "vote-result"), "yes": int(tot.group(1)) if tot else 0, "no": int(tot.group(2)) if tot else 0})
    return out


def senate(congress, folder, st, agent, session):
    menu = _get(SEN_MENU.format(c=congress, s=session), agent)
    if not menu:
        return []
    known = [int(m.group(1)) for f in os.listdir(folder) for m in [re.match(rf"senate_{session}_(\d+)\.xml$", f)] if m] if os.path.isdir(folder) else []
    last = max([st.get(str(session), 0)] + sorted(known)[-1:])
    out = []
    for v in re.findall(r"<vote>(.*?)</vote>", menu, re.S):
        n = int(_tag(v, "vote_number") or 0)
        if n <= last or n > last + 30:
            continue
        url = SEN_VOTE.format(c=congress, s=session, n=n)
        time.sleep(1)
        x = _get(url, agent)
        if not x or "<roll_call_vote>" not in x:
            continue
        open(os.path.join(folder, f"senate_{session}_{n}.xml"), "w").write(x)
        st[str(session)] = max(st.get(str(session), 0), n)
        try:
            day = datetime.strptime(re.sub(r",?\s+\d{1,2}:\d\d.*$", "", _tag(x, "vote_date")).strip(), "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        doc = re.search(r"<document>.*?<document_type>(.*?)</document_type>.*?<document_number>(.*?)</document_number>", x, re.S)
        out.append({"h": "S", "roll": n, "url": url, "session": str(session), "date": day,
                    "bill": bill_num(f"{doc.group(1)} {doc.group(2)}") if doc else bill_num(_tag(v, "issue")),
                    "question": _tag(x, "vote_question_text") or _tag(v, "question"), "result": _tag(x, "vote_result"),
                    "yes": int(_tag(x, "yeas") or 0), "no": int(_tag(x, "nays") or 0)})
    return out


def fetch(congress, folder_of, agent):
    folder = folder_of(congress)
    vf = os.path.join(folder, "votes")
    os.makedirs(vf, exist_ok=True)
    path = os.path.join(folder, "fastvotes.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    year = date.today().year
    session = 1 if year % 2 else 2
    new = house(congress, vf, have.setdefault("house", {}), agent, year) + senate(congress, vf, have.setdefault("senate", {}), agent, session)
    cut = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
    have["votes"] = [v for v in have.get("votes", []) + new if v["date"] >= cut]
    tmp = path + ".tmp"
    json.dump(have, open(tmp, "w"), indent=1)
    os.replace(tmp, path)
    over = [v for v in have["votes"] if OVERRIDE.search(v["question"])]
    print(f"Newest roll calls: {len(new)} read; {len(over)} veto override votes in the last {KEEP_DAYS} days"
          + "".join(f"\n  {v['h']} roll {v['roll']}, {v['bill']}, {v['date']}: {v['result']} {v['yes']}-{v['no']}" for v in over))
