"""Vermont's bills, in the shape build_data.py reads, from the Legislature's own sources since 2026-12-18 (profile.py's
SOURCE, "official"): each bill's history, sponsors, Act number, documents and roll-call tallies from its API
(states/vt/fetch_api.py, data/vt/api/<biennium>/, with the key its IT office gave the owner), each member's vote on a roll
call from the House and Senate Journals (states/vt/journals.py), the members from its lists and pages
(states/vt/members.py) and committee agendas from its committees' pages (states/vt/agendas.py). With VT_SOURCE=legiscan,
the fallback: LegiScan's last copy (data/vt/legiscan/<session_id>/, frozen 2026-12-18) for roll calls, hearings and
people, with the API's histories over it (`bills()`), as from 2026-11-30. Either way the records are LegiScan-shaped and
read by the shared states/legiscan_convert.py; this file says what's particular to Vermont.

- What's shown: House and Senate bills (H.1, S.1) of each biennium's regular session. Resolutions (joint, concurrent,
  simple) are left out. Constitutional amendments are "Proposals" (Prop. 1 ...), which LegiScan doesn't carry, so none
  are shown.
- The history is the two journals' wording, each line with the house that wrote it. A house's own lines decide; the
  other house's echoes ("Senate Message: Passed in concurrence ...", "House message: Governor approved bill ...") are
  kept as written and change nothing.
  - Referrals: "Read first time and referred to the Committee on X" (House), "Read 1st time & referred to Committee on
    X" (Senate), "Referred to Committee on Appropriations per Rule 35(a)" / "per Senate Rule 31" (bills that cost money or
    raise revenue go on to the money committees), "Committed/Recommitted to Committee on X".
  - Committee reports: the House's "Notice Calendar: Favorable with Amendment" (the committee reported it; it's on the
    notice calendar), "Pending entry on Notice Calendar, referred to Committee on Ways and Means" (reported, and sent on);
    the Senate's "Favorable report with proposal of amendment by Committee on X", "Reported without recommendation".
    Committees never vote bills down: a bill a committee doesn't take up just dies with the biennium. Committee bills
    ("Committee bill read first time and placed on Notice Calendar") start on the floor.
  - The floor: "Third Reading ordered" / "3rd reading ordered" is the second-reading vote (step "second": usually the
    decisive one, and where most roll calls are taken); "Read third time and passed" / "Read 3rd time & passed" the
    passage. The second house "passed in concurrence" (passed it unchanged) or "passed in concurrence with proposal of
    amendment" (changed it): then the first house "concurred in" the proposal (passed both houses), concurred "with
    further amendment" (back to the other house), or refused and asked for a Committee of Conference, whose report both
    houses have to adopt.
  - Roll calls: the Senate writes them on the question's own line ("3rd reading ordered on roll call ... Yeas = 19,
    Nays = 10"); the House on a line of their own, "Roll Call Results Passed -- ... Yeas = 98, Nays = 46" before the line
    that says what passed ("Third Reading ordered"), or "Which was agreed to on a Roll Call ..." after it.
    `classify()` reads a bill's lines together and puts each roll call's tally on its question, so the shared code ties
    the right roll call to it; roll calls on amendments and motions aren't the bill's.
  - The governor: "Delivered to the Governor on May 30, 2025", "Signed by Governor on June 5, 2025", "Allowed to become
    law without the signature of the Governor", "Vetoed by the Governor" / "Governor vetoed bill", "Veto of the Governor
    overriden by a vote of Yeas = 107, Nays = 42" (each house). The Act number isn't in the history: it's the name of
    the "As Enacted" text ("ACT044 As Enacted.pdf"; municipal acts, charters mostly, are "ACTM003"), added as the
    bill's last step. Acts are numbered through the biennium with no gaps (2023-24: 1-185 and M-1 to M-28; 2025-26:
    1-179 and M-1 to M-12).
- No summaries in LegiScan: its description is the official title ("An act relating to ..."). "What it does" is the
  Office of Legislative Counsel's act summary, vetoed bill summary or statement of purpose of the bill as introduced,
  read from the Legislature's PDFs by states/vt/texts.py (data/vt/texts_raw.json)."""
import glob, json, os, re, sys, urllib.parse
from datetime import date
HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import legiscan_convert as L
from states.vt import profile as P
from states.vt import texts as T

HOUSE = L.HOUSE
MESSAGE = re.compile(r"^(?:Senate|House) [Mm]essage\b")
TALLY = re.compile(r"Yeas\s*[=-]?\s*(\d+),?\s*Nays\s*[=-]?\s*(\d+)", re.I)
VOTE_KINDS = ("pass", "fail", "concur", "ccr", "override", "second")
# Lines between a question and its roll call that say nothing about the bill.
ASIDE = re.compile(r"^(?:Rep\.|Reps\.|Senator|Sen\.) .*(?:demanded yeas and nays|explained (?:his |her |their )?vote)|^Roll Call, [Rr]equested by [^,]*$|"
                   r"^Senator .* explained vote", re.I)


def comm(c):
    """"Appropriations per Senate Rule 31" -> "Appropriations"; "Judiciary on motion of Senator Hashim" -> "Judiciary"."""
    c = L.text(c)
    c = re.split(r"\s+(?:per |on motion of |with (?:the )?report |under suspension |, which was )|,\s*which was |,\s*on motion ", c)[0]
    c = re.sub(r"\s+", " ", c).strip(" .,;")
    return c


def tally_in(a):
    m = TALLY.search(a)
    return (int(m.group(1)), int(m.group(2))) if m else None


MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}


def text_date(a):
    """"Signed by Governor on June 13, 2024" -> "2024-06-13". The governor's lines are filed under the journal day the
    house learned of it, often weeks earlier or later (H.10 of 2023-24: delivered June 7 and signed June 13, both filed
    under May 10)."""
    m = re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) ?(\d{1,2}),\s*(\d{4})", a)
    if m:
        return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", a)
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else None


def decode(a, h, b, kind):
    """One history line -> [(house, kind, text shown, extra)], without its neighbors (classify() adds roll calls)."""
    low = a.lower()
    when = {"date": text_date(a)} if re.match(r"(?:Bill )?Delivered to|Signed by|Allowed to (?:become law|go into effect)|Vetoed by|Governor vetoed", a) and text_date(a) else {}
    if MESSAGE.match(a) or re.match(r"As passed by Senate and House|House proposal of amendment(?:; text)?$|Title (?:amended|revised)", a):
        return [(h, None, a, {})]
    # The governor.
    if re.match(r"(?:Bill )?Delivered to (?:the )?Governor\b", a):
        return [(h, "sent", "DELIVERED TO GOVERNOR", when)]
    if re.match(r"Signed by (?:the )?Governor\b", a):
        return [("G", "signed", "Signed by the governor", when)]
    if re.match(r"Allowed to (?:become law|go into effect) without (?:the )?signature", a, re.I):
        return [("G", "nosign", "Became law without the governor's signature", when)]
    if re.match(r"(?:Vetoed by (?:the )?Governor|Governor vetoed bill)\b", a):
        return [("G", "veto", "Vetoed by the governor", when)]
    if re.match(r"Veto of (?:the )?Governor overrid+en", a):
        return [(h, "override", f"{HOUSE[h]} overrode the veto" if h in HOUSE else a, {"tally": tally_in(a)})]
    # Referrals and committee reports.
    m = re.match(r"Pending entry on Notice Calendar, referred to (?:the )?Committee on (.+)$", a)
    if m:
        return [(h, "report", "REPORTED", {}), (h, "refer", f"REFERRED TO {comm(m.group(1)).upper()}", {"comm": comm(m.group(1))})]
    m = re.match(r"(?:Committee bill )?[Rr]ead (?:[Ff]irst|1st) [Tt]ime (?:and|&) [Rr]eferred to (?:the )?Committee on (.+)$", a) or \
        re.match(r"(?:Rules suspended (?:&|and) (?:bill )?)?(?:Re-?)?(?:[Rr]eferred|[Cc]ommitted|Recommitted) to (?:the )?Committee on (.+)$", a) or \
        re.match(r"(?:Rep|Sen)\.? .*?moved (?:to (?:re)?commit (?:the )?bill|that the bill be (?:re)?committed) to (?:the )?Committee on (.+?),? which was agreed to", a) or \
        re.match(r"(?:Rep|Sen)\.? .*?moved that the Committee on .+? be relieved of the bill and that the same be (?:re)?committed to (?:the )?Committee on (.+?),? which was agreed to", a)
    if m and not re.search(r"not agreed to|disagreed", a):
        c = comm(m.group(1))
        return [(h, "refer", f"REFERRED TO {c.upper()}", {"comm": c})]
    if re.match(r"Notice Calendar:\s*(?:Favorable|Unfavorable|Without recommendation)", a, re.I) or \
            re.match(r"(?:Favorable report|Reported favorably|Reported without recommendation|Read 2nd time, reported (?:favorably|without))", a):
        m = re.search(r"Committee on (.+?)(?: with (?:proposal|recommendation).*)?$", a)
        return [(h, "report", a, {"comm": comm(m.group(1))} if m else {})]
    if re.match(r"Committee bill read (?:the )?first time|Committee [Bb]ill for Second Reading|(?:New|Unfinished) Business/Committee Bill", a):
        return [(h, "floor", a, {})]
    # The floor.
    if re.match(r"(?:Third Reading ordered|3rd reading ordered)", a, re.I):
        return [(h, "second", a, {"tally": tally_in(a)})]
    if re.match(r"Read (?:3rd|[Tt]hird) time (?:&|and) (?:[Pp]assed|adopted)\b|Passed(?: in concurrence)?(?: with proposal(?:\(s\))? of amendment)?(?: on (?:roll call|division)\b.*)?$", a):
        amended = bool(re.search(r"in concurrence with proposal", a, re.I))
        m = re.search(r"on division (\d+)-(\d+)", a)
        t = tally_in(a) or ((int(m.group(1)), int(m.group(2))) if m else None)
        return [(h, "pass", f"PASSED {HOUSE[h].upper()}" + (" WITH CHANGES" if amended else ""), {"amended": amended, "tally": t})]
    # A Proposal of amendment to the Constitution: the Senate's "Proposed Constitutional Amendment agreed to on roll call,
    # Passed -- Needed 20 of 29 to Pass -- Yeas = 28, Nays = 0" and the House's "Adopted in concurrence" (its roll call on
    # the line before or after). Not "Recommendation of amendment ... agreed to", a committee's change.
    if b.get("bill_type") == "PR":
        if re.match(r"Proposed Constitutional Amendment agreed to\b", a):
            return [(h, "pass", f"PASSED {HOUSE[h].upper()}", {"tally": tally_in(a)})]
        if re.match(r"Adopted in concurrence$", a):
            return [(h, "pass", f"PASSED {HOUSE[h].upper()}", {})]
    if re.search(r"proposal of amendment\b.*\bconcurred in\b", a) and not re.search(r"not concurred|refuse|concurred in with|further", low) \
            and re.match(r"(?:House|Senate) proposal of amendment", a):
        return [(h, "concur", a, {"tally": tally_in(a)})]
    if re.match(r"Committee of Conference report adopted", a):
        return [(h, "ccr", a, {"tally": tally_in(a)})]
    return [(h, None, a, {})]


def act_of(b):
    """("44", False) for "ACT044 As Enacted.pdf", ("M-3", True) for a municipal act's "ACTM003", or None: from the API's
    documents (its "enacted" text) or Act number, else LegiScan's Chaptered text."""
    api = b.get("_api") or {}
    m = re.search(r"/ACTS/ACT(M?)0*(\d+)/", str((api.get("Documents") or {}).get("enacted") or ""))
    if m:
        return (f"M-{m.group(2)}" if m.group(1) else m.group(2)), bool(m.group(1))
    m = re.match(r"(M)?-?0*(\d+)$", str(api.get("ActNo") or "").strip())
    if m:
        return (f"M-{m.group(2)}" if m.group(1) else m.group(2)), bool(m.group(1))
    for t in b.get("texts") or []:
        m = re.search(r"/ACTS/ACT(M?)0*(\d+)/", t.get("state_link") or "")
        if t.get("type") == "Chaptered" and m:
            return (f"M-{m.group(2)}" if m.group(1) else m.group(2)), bool(m.group(1))
    return None


_CLASSIFIED = {}


def classify(b):
    """Every history line's steps, with each roll call's tally on the question it decided."""
    key = b.get("bill_id")
    if key in _CLASSIFIED:
        return _CLASSIFIED[key]
    hist = b.get("history") or []
    lines = [(L.text(a.get("action")), a.get("chamber") if a.get("chamber") in HOUSE else "") for a in hist]
    out = [decode(a, h, b, None) for a, h in lines]
    # Year slips in the governor's lines (H.289 of 2023-24: "Vetoed by the Governor on May 23, 2023", filed in May 2024
    # and messaged as May 23, 2024): a date well before the journal day it's filed under takes that day's year. And the
    # other way (H.790 of 2025-26: "Delivered to the Governor on February 27, 2027", filed in 2026, signed March 5, 2026):
    # a date in a later year, months after the day it's filed under, takes that day's year too.
    for i, steps in enumerate(out):
        filed = (hist[i].get("date") or "")[:10]
        for st in steps:
            d = st[3].get("date")
            if d and filed and d < filed and (int(filed[:4]) - int(d[:4])) * 365 > 45 and d[:4] < filed[:4]:
                st[3]["date"] = filed[:4] + d[4:]
            elif d and filed and d[:4] > filed[:4] and (date.fromisoformat(d) - date.fromisoformat(filed)).days > 180:
                st[3]["date"] = filed[:4] + d[4:]
    # The veto again with no day of its own, after the first: the heading of the veto's item on a house's calendar
    # (H.158 of 2023-24, vetoed June 29, 2023: "Governor vetoed bill" on the Senate's Action Calendar of January 10 and 23,
    # 2024), not a second veto. Read as one, it dated the veto January 23, 2024, after the House's override of January 4,
    # which the override road then left out (2026-12-18).
    # (Nor "Vetoed by Governor & placed on notice calendar for [June 20, 2023]", whose day is the calendar's: S.6 and
    # S.39 of 2023-24, vetoed June 1 and May 31, 2023.)
    cal = lambda i: bool(re.search(r"placed on notice calendar", lines[i][0], re.I))
    vetoes = [(st[3].get("date") or (hist[i].get("date") or "")[:10], i, k) for i, steps in enumerate(out)
              for k, st in enumerate(steps) if st[1] == "veto"]
    first = min((v for v in vetoes if not cal(v[1])), default=min(vetoes, default=("",)))[0]
    for d, i, k in vetoes:
        st = out[i][k]
        if d > first and (not st[3].get("date") or cal(i)):
            out[i][k] = (st[0], None, "Notice Calendar: Governor's veto" if cal(i) else "Action Calendar: Governor's veto", {})

    def vote_step(i):
        return next((s for s in out[i] if s[1] in VOTE_KINDS), None)
    for i, (a, h) in enumerate(lines):
        t = tally_in(a)
        if not t or vote_step(i) or MESSAGE.match(a):
            continue
        # A result line: "Roll Call Results ..." comes before the line saying what passed (the House); "Which was agreed
        # to on a Roll Call ..." and the Senate's "Roll Call, requested by Senator X, Passed -- ..." after the question.
        before = bool(re.match(r"Roll Call Results|Division results", a))
        ahead, back = range(i + 1, min(len(lines), i + 3)), range(i - 1, max(-1, i - 4), -1)
        # The Legislature's API doesn't always keep the journal's order within a day: H.955 of 2025-26 has "Which was
        # agreed to on a Roll Call ..." before "Third Reading ordered" (LegiScan's copy after it), right after an
        # amendment's roll call. When the line before is another roll call's result (so this one decided nothing
        # earlier), the next line is tried. (Not after a motion: "... moved to amend" then "Which was disagreed to on a
        # Roll Call" is that amendment's vote, and the next line's question isn't its; nor the Senate's "Recommendation of
        # amendment ... agreed to on roll call", S.285 of 2023-24: only the House's bare "Which was agreed to" lines.)
        for order in ((ahead,) if before else (back, ahead)):
            s, seen = None, None
            for j in order:
                if lines[j][1] != h or ASIDE.search(lines[j][0]):
                    continue
                seen = lines[j][0]
                s = vote_step(j)
                if s and not s[3].get("tally"):
                    s[3]["tally"] = t
                if s and s[3]["tally"] == t:
                    VOTE_LINES.add(vote_key(a))
                break
            if s or order is ahead or not (seen and tally_in(seen)) or not re.match(r"Which was agreed to on a Roll Call", a):
                break
    for i, (a, h) in enumerate(lines):
        s = vote_step(i)
        if s and s[3].get("tally") and re.search(r"roll call|overrid", a, re.I):
            VOTE_LINES.add(vote_key(a))
    # The Act number, after the last line.
    act = act_of(b)
    if act and out:
        num, municipal = act
        steps = [x for o in out for x in o]
        vetoed = any(x[1] == "veto" for x in steps)
        overridden = {x[0] for x in steps if x[1] == "override"} >= {"S", "H"}
        if vetoed and not overridden:
            # An Act number after a veto that stands in this history: the record stops early (H.890 of 2023-24, Act 185:
            # its history ends with the Senate sustaining a veto; the Legislature's status page says the governor approved
            # it June 28, 2024). The Act number decides: it's a law, dated by the enacted text.
            when = next((t.get("date") for t in b.get("texts") or [] if t.get("type") == "Chaptered"), None)
            out[-1] = out[-1] + [("G", "signed", f"Became Act {num} (the history LegiScan has stops before the governor's final action)",
                                  {"date": when} if when else {})]
        out[-1] = out[-1] + [("G", "chapter", f"Became Act {num}" + (" (a municipal act)" if municipal else ""),
                              {"num": num, "private": municipal})]
    _CLASSIFIED[key] = out
    return out


# The roll calls on a bill's own question (passage, third reading, concurrence, conference report, override), from
# classify(), by their result and tally ("Passed -- Needed 69 of 138 to Pass -- Yeas = 87, Nays = 51"): LegiScan's roll
# call carries a history line as its description, but not always the same one ("Roll Call Results Passed ..." for the
# history's "Which was agreed to on a Roll Call Passed ...", H.141 of 2025-26).
VOTE_LINES = set()


def vote_key(a):
    m = re.search(r"(?:Passed|Failed)?\s*--\s*Needed.*$|Yeas\s*=.*$", a or "")
    return re.sub(r"\s+", " ", m.group(0)).strip() if m else a


def short_title(b):
    """"An act relating to the role and structure of the Agency of Education" -> "The role and structure of the Agency
    of Education"."""
    t = L.text(b.get("title"))
    t = re.sub(r"^An act (?:relating to|to)\s+", "", t, flags=re.I).strip().rstrip(".")
    return t[:1].upper() + t[1:]


# ---- The Legislature's API (states/vt/fetch_api.py) ----

API_DIR = os.path.join(P.DATA, "api")
SITE = "https://legislature.vermont.gov"
CHAMBER = {"House": "H", "Senate": "S"}


def mdy(s):
    try:
        m, d, y = (int(x) for x in (s or "").split("/"))
        return f"{y:04d}-{m:02d}-{d:02d}"
    except ValueError:
        return ""


def api_number(num):
    """"H.141" -> "H0141" (LegiScan's bill_number), "PR.3" -> "PR0003" (a Proposal, only the API has), or None."""
    m = re.match(r"([HS]|PR)\.(\d+)$", num or "")
    return f"{m.group(1)}{int(m.group(2)):04d}" if m else None


def api_records(session):
    """{"H0141": the API's saved record of the bill} for the biennium that starts in session ("2026" is 2025-26)."""
    out = {}
    for f in glob.glob(os.path.join(API_DIR, str(session + 1), "bills", "*.json")):
        x = L.read_json(f) or {}
        rec = x.get("bill")
        n = api_number((rec or {}).get("BillNumber"))
        if n:
            out[n] = rec
    return out


def api_history(rec):
    """The API's StatusHistory as LegiScan's history lines. The API marks names, committees and dates with brackets
    ("Rep. [Scheu of Middlebury] spoke for the Committee on [Appropriations]"); LegiScan's copy has the same words
    without them."""
    out = []
    for x in rec.get("StatusHistory") or []:
        a = re.sub(r"\s+", " ", (x.get("FullStatus") or "").replace("[", "").replace("]", "")).strip()
        a = re.sub(r"\s+([,.;:])", r"\1", a)
        day = mdy(x.get("StatusDate"))
        if a and day:
            out.append({"date": day, "action": a, "chamber": CHAMBER.get(x.get("Chamber"), ""), "chamber_id": 0,
                        "importance": 0, "api": True})
    return out


def api_sponsors(rec, people):
    """The API's sponsors as LegiScan's sponsor entries, matched to LegiScan's people (ids, parties, districts) by name
    and house."""
    by = {}
    for p in people.values():
        by[(L.person_house(p), L.text(p.get("last_name")).lower(), L.text(p.get("first_name")).lower())] = p
        by.setdefault((L.person_house(p), L.text(p.get("last_name")).lower(), ""), p)
    out = []
    for i, s in enumerate(rec.get("Sponsors") or []):
        last, first = L.text(s.get("LastName")), L.text(s.get("FirstName"))
        if not last:
            continue
        h = s.get("ChamberCode") or ""
        p = by.get((h, last.lower(), first.lower())) or by.get((h, last.lower(), ""))
        lead = "lead" in (s.get("SponsorType") or "").lower()
        e = dict(p) if p else {"people_id": 0, "name": f"{first} {last}".strip(), "party": "", "district": "",
                                "role": "Rep" if h == "H" else "Sen"}
        e.update({"sponsor_type_id": 1 if lead else 2, "sponsor_order": i + 1})
        out.append(e)
    return out


def api_bill(session, n, rec, people):
    """A bill of the API's as a LegiScan-shaped record (bill_id "api:2025:H0141")."""
    link = f"{SITE}/bill/status/{session + 1}/{rec['BillNumber']}"
    today = date.today().isoformat()
    return {"bill_id": f"api:{session}:{n}", "change_hash": None, "bill_number": n,
            "bill_type": "PR" if n.startswith("PR") else "B",
            "body": n[0], "current_body": n[0], "title": L.text(rec.get("Title")),
            "description": L.text(rec.get("Title")), "status": 0, "state_link": link, "url": link,
            "history": [a for a in api_history(rec) if a["date"] <= today],
            "sponsors": api_sponsors(rec, people), "texts": [], "votes": [], "calendar": [], "_api": rec}


def bills(session, folder):
    """The biennium's bills. From the Legislature's own sources (OFFICIAL): every bill the API has, its roll calls
    member by member from the journals (`official_votes()`), sponsors tied to the Legislature's members. With the
    LegiScan fallback: LegiScan's records with the API's history, sponsors (where LegiScan has none) and documents put in
    (`_api`), and the bills only the API has yet as records of their own; LegiScan's history is kept where it has a later
    day than the API's copy (a run that couldn't reach the API)."""
    recs = api_records(session)
    if OFFICIAL:
        people = official_people(session)
        CHECKS.pop(session, None)
        out = []
        for n, rec in sorted(recs.items()):
            b = api_bill(session, n, rec, people)
            b["votes"] = official_votes(session, n, rec)
            out.append(b)
        return out
    people = L.people(folder) if folder else {}
    out = []
    for b in L.bills(folder) if folder else []:
        rec = recs.pop(b.get("bill_number"), None)
        if rec:
            hist = api_history(rec)
            latest = lambda h: max(((a.get("date") or "")[:10] for a in h), default="")
            if hist and latest(hist) >= latest(b.get("history") or []):
                b["history"] = hist
            b["_api"] = rec
        out.append(b)
    for n, rec in sorted(recs.items()):
        out.append(api_bill(session, n, rec, people))
    return out


# ---- The Legislature's own sources (OFFICIAL, since 2026-12-18): members, journal roll calls, agendas ----

OFFICIAL = not P.legiscan_on()
_PEOPLE, _BY_ID, _LSMAP = {}, {}, {}


def api_sessions():
    """{first year: data/vt/api/<biennium>} for each biennium the API's copy has bills for (fetch_api.py)."""
    out = {}
    for f in glob.glob(os.path.join(API_DIR, "*", "list.json")):
        folder = os.path.dirname(f)
        bi = os.path.basename(folder)
        if bi.isdigit() and glob.glob(os.path.join(folder, "bills", "*.json")):
            out[int(bi) - 1] = folder
    return dict(sorted(out.items()))


def members_of(session):
    """The biennium's members (states/vt/members.py), everyone who served in it."""
    if session not in _PEOPLE:
        from states.vt import members as M
        _PEOPLE[session] = M.members(session + 1)
        _BY_ID[session] = {m["id"]: m for m in _PEOPLE[session]}
    return _PEOPLE[session]


def official_people(session):
    """The members as LegiScan-shaped people (for api_sponsors()): people_id "P37362", the Legislature's PersonID."""
    out = {}
    for m in members_of(session):
        code = "D" if "Democrat" in m["party"] else "R" if "Republican" in m["party"] else "I" if m["party"] else ""
        out["P" + m["id"]] = {"people_id": "P" + m["id"], "name": m["name"], "first_name": m["first"], "last_name": m["last"],
                              "party": code, "district": "", "role": "Rep" if m["house"] == "H" else "Sen"}
    return out


def official_parties(session):
    """{(house, name): "D"/"R"} for the biennium's members, as the sponsors' names are written (api_sponsors())."""
    out = {}
    for m in members_of(session):
        code = "D" if "Democrat" in m["party"] else "R" if "Republican" in m["party"] else None
        if code:
            out[(m["house"], m["name"])] = code
    return out


def _legiscan_map(session):
    """LegiScan's people_id -> "P<PersonID>" for the biennium's members (by house, surname and first name or initial),
    for roll calls taken from LegiScan's saved copy while a journal isn't read yet."""
    if session not in _LSMAP:
        folder = L.folders(P.DATA).get(session)
        out = {}
        ms = members_of(session)
        for pid, p in (L.people(folder) if folder else {}).items():
            h = L.person_house(p)
            last = re.sub(r"[^a-z]", "", L.text(p.get("last_name")).lower())
            first = L.text(p.get("first_name")).lower()
            pool = [m for m in ms if m["house"] == h and re.sub(r"[^a-z]", "", m["last"].lower()) == last]
            if len(pool) > 1:
                pool = [m for m in pool if m["first"].lower().strip('"').startswith(first[:1])] or pool
            if len(pool) > 1:
                pool = [m for m in pool if first and first in m["first"].lower()] or pool
            out[pid] = ("P" + pool[0]["id"]) if len(pool) == 1 else None
        _LSMAP[session] = out
    return _LSMAP[session]


_LS_CALLS = {}


def legiscan_calls(session):
    """{(house, day, yeas, nays): LegiScan's roll call} from LegiScan's saved copy of the biennium (frozen since
    2026-12-18), for a roll call whose journal isn't read yet."""
    if session not in _LS_CALLS:
        out = {}
        folder = L.folders(P.DATA).get(session)
        for f in glob.glob(os.path.join(folder, "vote", "*.json")) if folder else []:
            r = (L.read_json(f) or {}).get("roll_call")
            if r and r.get("chamber") in HOUSE:
                out.setdefault((r["chamber"], r.get("date") or "", int(r.get("yea") or 0), int(r.get("nay") or 0)), r)
        _LS_CALLS[session] = out
    return _LS_CALLS[session]


VOTE_TEXT = {"yes": "Yea", "no": "Nay", "absent": "Absent"}
CHECKS = {}  # session -> counts of where the roll calls' names came from (data_check's LOOK lines)


def official_votes(session, n, rec):
    """The bill's roll calls (the API's RollCallVotes: tallies only) as LegiScan-shaped roll calls with each member's
    vote from that day's journal (states/vt/journals.py), else from LegiScan's saved copy where it has the same roll call
    (same house, day and tally), else with no names (shown as the tally)."""
    from states.vt import journals as J
    out = []
    bi = session + 1
    names = J.Names(bi) if (bi not in _NAMES) else _NAMES[bi]
    _NAMES[bi] = names
    count = CHECKS.setdefault(session, {"roll calls": 0, "from the journals": 0, "from LegiScan's saved copy": 0,
                                         "tally only": 0, "journal names not matched": 0})
    for i, r in enumerate(rec.get("RollCallVotes") or []):
        h = CHAMBER.get(r.get("Chamber"))
        day = mdy(r.get("StatusDate"))
        full = re.sub(r"\s+", " ", (r.get("FullStatus") or "").replace("[", "").replace("]", "")).strip()
        full = re.sub(r"\s+([,.;:])", r"\1", full)
        t = TALLY.search(full)
        if not h or not day or not t:
            continue
        y, no = int(t.group(1)), int(t.group(2))
        votes = []
        j = J.find(bi, rec.get("BillNumber"), h, day, y, no)
        if j and j["ok"]:
            for kind in ("yes", "no", "absent"):
                for printed in j[kind]:
                    m = names(h, printed)
                    if not m:
                        count["journal names not matched"] += 1
                    votes.append({"people_id": ("P" + m["id"]) if m else "X:" + printed, "vote_text": VOTE_TEXT[kind]})
            count["from the journals"] += 1
        else:
            ls = legiscan_calls(session).get((h, day, y, no))
            if ls:
                mp = _legiscan_map(session)
                votes = [{"people_id": mp.get(v["people_id"]) or f"L:{v['people_id']}", "vote_text": v.get("vote_text")}
                         for v in ls.get("votes") or []]
                count["from LegiScan's saved copy"] += 1
            else:
                count["tally only"] += 1
        count["roll calls"] += 1
        passed = 0 if re.search(r"\bFailed\b|disagreed", full) else 1 if re.search(r"\bPassed\b|agreed to", full) else None
        out.append({"roll_call_id": f"vt:{bi}:{n}:{i}", "chamber": h, "date": day, "desc": full, "yea": y, "nay": no,
                    "passed": passed, "votes": votes})
    return out


_NAMES = {}


def member_name(session, pid):
    """A member's name by the Legislature's PersonID, or LegiScan's people_id ("L:2602") from its saved copy."""
    if pid.startswith("P"):
        members_of(session)
        m = _BY_ID[session].get(pid[1:])
        return m["name"] if m else pid
    if pid.startswith("L:"):
        if ("L", session) not in _PEOPLE:
            folder = L.folders(P.DATA).get(session)
            _PEOPLE[("L", session)] = L.people(folder) if folder else {}
        p = _PEOPLE[("L", session)].get(int(pid[2:])) or {}
        return L.text(p.get("name")) or pid
    return pid[2:] if pid.startswith("X:") else pid


def fetched_official(session):
    """When the API's copy of the biennium was last checked, in Vermont's time ("YYYY-MM-DD HH:MM")."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    t = L.read_json(os.path.join(API_DIR, str(session + 1), "last_checked"), 0) or 0
    if not t:
        try:
            t = os.path.getmtime(os.path.join(API_DIR, str(session + 1), "list.json"))
        except OSError:
            return ""
    return datetime.fromtimestamp(t, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")


def documents(b):
    """{"Introduced": url, "summary": url, ...}: the bill's documents as the API lists them, as full addresses written
    as LegiScan writes them (spaces as %20), or None when the API has no record of the bill."""
    api = b.get("_api")
    if not api:
        return None
    return {k: SITE + urllib.parse.quote(v) for k, v in (api.get("Documents") or {}).items() if isinstance(v, str) and v}


class Vermont(L.Rules):
    data_dir = P.DATA
    timezone = P.TIMEZONE
    lower = "H"
    gates = set()
    vote_kinds = ("second",)

    def include(self, b):
        n = b.get("bill_number") or ""
        if re.match(r"PR0*\d+$", n) and b.get("bill_type") == "PR":
            return "amendment"  # a Proposal of amendment to the Vermont Constitution
        return "bill" if re.match(r"[HS]0*\d+$", n) and b.get("bill_type") == "B" else None

    def bills(self, session, folder):
        return bills(session, folder)

    def number(self, b):
        # A Proposal starts in the Senate (Vermont Constitution, Ch. II, Sec. 72), and the record's number has to start with
        # the house: PR.3 is "SPR3" (shown "PR 3"), as Maine's LD 1328 is "HLD1328".
        n = L.number(b["bill_number"])
        return "S" + n if n.startswith("PR") else n

    def decode(self, action, chamber, b, kind):
        return decode(action, chamber, b, kind)

    def decode_line(self, i, action, chamber, b, kind):
        steps = classify(b)
        return steps[i] if i < len(steps) else decode(action, chamber, b, kind)

    def committee_vote(self, desc):
        return None  # LegiScan has no committee roll calls for Vermont

    def floor_vote(self, desc):
        return vote_key(L.text(desc)) in VOTE_LINES

    def keeps_vote(self, step, steps, tally):
        """Not a roll call on a motion about the bill (2026-12-10): H. 847 of 2023-24's only House roll call, 39-94, was on
        "moved to commit the bill to the Committee on Human Services", and H. 612's 56-85 on "moved to concur in the Senate
        proposal of amendment with a further amendment". The journal's "Roll Call Results" line has the tally, and the
        motion is one of the few lines before it."""
        if tally[0] > tally[1]:
            return True  # (a vote carried is nearly always "Shall the bill be read a third time?", after amendments agreed to)
        day = [s["text"] for s in steps if s["date"] == step["date"] and s["ver"] == step["ver"]]
        for i, line in enumerate(day):
            if not re.search(rf"\bYeas = {tally[0]}, Nays = {tally[1]}\b", line):
                continue
            for x in reversed(day[max(0, i - 4):i]):
                if re.search(r"Roll Call Results|[Rr]ead (?:a )?(?:third|3rd|second|2nd) time", x):
                    break
                if re.search(r"\bmoved\b", x):
                    return not re.search(r"moved to (?:re)?commit|moved to amend|moved to postpone|further (?:proposal of )?amendment|moved to table", x)
        return True

    def title(self, b):
        # A Proposal's title is its subject ("Declaration of Rights; right to collectively bargain").
        return ("Constitutional amendment: " if b.get("bill_type") == "PR" else "") + short_title(b)

    def summary(self, b):
        return L.text(b.get("title"))

    def what(self, b):
        """Legislative Counsel's act summary, vetoed bill summary or statement of purpose, as read by states/vt/texts.py."""
        global _TEXTS
        if _TEXTS is None:
            _TEXTS = T.read()
        return T.what(b, _TEXTS)

    def topics(self, b, comms, title):
        return ([P.COMMITTEE_TOPICS[c] for c in comms if c in P.COMMITTEE_TOPICS] +
                [k for k, rx in P.TOPIC_WORDS.items() if rx.search(title)])

    def narrow(self, b, title):
        act = act_of(b)
        if act and act[1]:
            return "place"
        return P.narrow_kind(L.text(b.get("title")))

    def link(self, b):
        return b.get("state_link") or b.get("url") or ""

    def seat(self, session, pid, house, name):
        """A member's seat ("H:37a") while they hold it in the current session, else "H?Name". The journals' roll calls
        name members by the Legislature's PersonID ("P37362"), or as printed ("X:Scheu of Middlebury") when no member
        matched; LegiScan's (the fallback, or a roll call whose journal isn't read yet) by its people_id."""
        if isinstance(pid, str):
            sid = _seats(session).get(pid[1:]) if pid.startswith("P") else None
            return sid or f"{house}?{member_name(session, pid)}"
        return _seats(session).get(pid)

    def session_folders(self):
        """{session: folder}: the API's bienniums (data/vt/api/<biennium>/) from the Legislature's own sources, else
        LegiScan's saved copy (data/vt/legiscan/<session_id>/)."""
        return api_sessions() if OFFICIAL else L.folders(P.DATA)

    def veto_memo(self, session, rec):
        """The governor's letter, as the House or Senate Calendar printed it when the veto came back (states/vt/vetoes.py)."""
        from states.vt import vetoes as V
        if session not in self._vetoes:
            self._vetoes[session] = V.messages(session + 1)
        m = self._vetoes[session].get(rec["nums"][0])
        day = rec["keyDates"][6] or (m or {}).get("day") or ""
        return {"year": int(day[:4]), "signer": P.governor_on(day), "text": m["text"]} if m and day else None

    _vetoes = {}

    def earlier_key(self, b, kind):
        t = re.sub(r"^an act relating to\s+", "", L.text(b.get("title")).lower())
        return t if len(t.split()) >= 3 and not P._PLACE.search(t) and not re.search(r"miscellaneous|appropriations|fees|technical corrections", t) else None


RULES = Vermont()
_TEXTS = None
_SEATS, _LOADED = {}, {}


def _seats(session):
    """id -> seat for the members holding a seat now (contacts_<session>.json, built by contacts.py), in the current
    session, or an earlier one's own file when it was written in its time (L.own_contacts()); otherwise its voters
    keep their names (seats then may have been others'). The Legislature's
    PersonID ("37362", contacts' "id" since 2026-12-18) from its own sources; LegiScan's people_id (int, contacts'
    "legiscanId", or "id" in a file written before then) with the fallback."""
    if session not in _SEATS:
        out = {}
        c = L.own_contacts(P.DATA, session, session == max(sessions() or [session]), getattr(P, "YEARS", 2))
        if c:
            people = (c.get("people") or {}).items()
            mine = c.get("ids") == "legislature"
            if OFFICIAL:
                out = {str(p["id"]): sid for sid, p in people if mine and p.get("id")}
            else:
                key = lambda p: p.get("legiscanId") if mine else p.get("id")
                out = {int(key(p)): sid for sid, p in people if str(key(p) or "").isdigit()}
        _SEATS[session] = out
    return _SEATS[session]


def sessions():
    return list(RULES.session_folders())


BUDGET = re.compile(r"\bappropriations for the support of government\b|\bmaking (?:supplemental |additional )?appropriations\b|\bcapital construction\b|\bTransportation Program\b", re.I)


def load_session(session):
    """(records, number -> record index, fetched time, delegation), with earlier sessions' versions linked."""
    if session not in _LOADED:
        recs, index, fetched = L.load_session(RULES, session)
        if OFFICIAL:
            RULES.parties_[session] = official_parties(session)
            fetched = fetched_official(session) or fetched
        for r in recs:
            r["budget"] = bool(BUDGET.search(r["summary"]))
            # (A law passed over the veto keeps the governor's reasons; the shared code asks only for vetoes that stand.)
            if r["stage"] == 5 and r["keyDates"][6] and not r.get("vetoMemo"):
                r["vetoMemo"] = RULES.veto_memo(session, r)
        recs, index = twins(session, recs, index)
        # Committee tallies from the calendars (2026-12-02; states/vt/calendars.py): each report's "(Committee Vote:
        # 5-3-1)", no names; an unfavorable report's is a vote against the bill, turned round.
        from states.vt import calendars as K
        cal = K.votes(session + 1)
        for r in recs:
            have = {(v[0], v[2], v[3]) for v in r["votes"] if v[1] == "C"}
            for n in r["nums"]:
                for h, c, day, y, no, fav in cal.get(n, []):
                    if (h, c, day) not in have:
                        r["votes"].append([h, "C", c, day, y, no, [], "P"] if fav else [h, "C", c, day, no, y, [], "F"])
                        have.add((h, c, day))
            r["votes"].sort(key=lambda v: v[3] or "")
        older ={s: load_session(s)[0] for s in sessions() if session - 4 <= s < session}
        L.link_earlier(RULES, session, recs, older)
        _LOADED[session] = (recs, index, fetched)
    recs, index, fetched = _LOADED[session]
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-12-02, as Michigan's: states/twins.py's same_words()).
# Members sometimes introduce the same bill in both houses (H.7 and S.13 of 2025, termination of parental rights in an
# adoption, drafted twice by Legislative Counsel), and neither LegiScan nor the Legislature's API names a companion. Titles
# alone won't do: "An act relating to miscellaneous agricultural subjects" is many different bills. A pair is one House and
# one Senate bill whose texts as introduced are the same in full (texts.py's "full": a hash of the PDF's words from the
# title on, without line numbers, running heads and drafting numbers), the only two of the biennium that are, introduced
# within 60 days of each other; their titles the same now (an amended title is a rewritten bill); never two that both
# passed both houses when either was amended on the way; no appropriation bills (the budget, the capital and
# transportation bills, each house's own); then choose()'s rules (never two that reached the governor with different
# results). Only bills whose title one bill of the other house shares are read for their text (texts.py's
# possible_twins()), one PDF every 30 seconds with the statements.
AMENDED = re.compile(r"proposal of amendment|recommendation of amendment|amendment .{0,80}\b(?:agreed to|adopted)\b|"
                     r"\bstrike out all after the enacting clause", re.I)


def twins(session, recs, index):
    from states import twins as TW
    folder = RULES.session_folders().get(session)
    cache = T.read()
    norm = lambda t: re.sub(r"[^a-z0-9]", "", L.text(t).lower())
    texts, meta = {}, {}
    for b in bills(session, folder) if folder else []:
        p = RULES.number(b) if RULES.include(b) else None
        if p not in index or len(recs[index[p]]["nums"]) != 1:
            continue
        url = next((u for k, u in T.docs_for(b) if k == "intro"), None)
        texts[p] = (cache.get(url) or {}).get("full") if url else None
        r = recs[index[p]]
        meta[p] = {"title": norm(b.get("title")), "both": r["stage"] >= 3, "budget": r["budget"],
                   "amended": any(AMENDED.search(L.text(a.get("action"))) for a in b.get("history") or [])}
        if meta[p]["budget"]:
            texts[p] = None

    def check(h, s):
        a, c = meta[h], meta[s]
        if a["both"] and c["both"] and (a["amended"] or c["amended"]):
            return False
        return a["title"] == c["title"]
    words = TW.words_of(recs, index)
    recs, index = TW.same_words("vt", session, recs, index, texts, check=check)
    st = TW.STATS.setdefault(("vt", session), {})
    st["hashed"] = sum(1 for t in texts.values() if t)
    unlike = [f"{r['nums'][0]}/{r['nums'][1]}" for r in recs if len(r["nums"]) == 2
              and TW.alike(words[r["nums"][0]], words[r["nums"][1]]) < TW.UNLIKE_LOOK]
    if unlike:
        st["unlike"] = f"{len(unlike)}, e.g. {', '.join(unlike[:4])}"
    return recs, index


def agendas(session):
    """Bills on upcoming committee meetings, from the committees' own agendas (states/vt/agendas.py; with the LegiScan
    fallback, LegiScan's calendar of each bill, legiscan_convert.agendas()), and the House's Action Calendar days the
    histories name (floor_read())."""
    if OFFICIAL:
        from states.vt import agendas as A
        out = A.for_bills(session + 1, lambda num: RULES.number({"bill_number": api_number(num) or ""}) if api_number(num) else None)
    else:
        out = L.agendas(RULES, session)
    # Each committee's testimony address, from its own page (states/committee_emails.py; 2026-12-03, the owner).
    from states import committee_emails
    committee_emails.match("vt", out)
    from states import floorcal
    since, cut = floorcal.since(P.TIMEZONE), floorcal.replay()
    folder = RULES.session_folders().get(session)
    for b in bills(session, folder) if folder else []:
        if not RULES.include(b):
            continue
        lines = []
        for x in b.get("history") or []:
            a, day = L.text(x.get("action")), (x.get("date") or "")[:10]
            got = floor_read(a, x.get("chamber") or "", day) if day else None
            if got:
                lines.append((day,) + got + (a,))
        if any(r[2] for r in lines):
            floorcal.named(out, RULES.number(b), lines, since, cut)
    return out


# Floor calendars (states/floorcal.py): the House's history lines "Action Calendar: Third Reading" (or "Favorable with
# Amendment", "Senate Proposal of Amendment" ...) put the bill on that day's Action Calendar, and "Action Calendar: Action
# postponed until March 12, 2026" (or "3/12/2026") names the day it comes back: that day is a set vote, the Action
# Calendar's day "listed" (the House acts on most of its bills that day but postpones some, and whether the line reaches
# the API before the day is unverified). Notice Calendar lines aren't used (the action comes on a later day the line
# doesn't name). The Senate's lines name no day. Measured: states/vt/NOTES.md.
POSTPONED = re.compile(r"Action Calendar: Action postponed until (.+?)\.?$", re.I)


def named_day(text, day):
    """"March 12, 2026", "3/12/2026", "Jan. 6, 2026" -> ISO, or ""."""
    from datetime import datetime
    t = re.sub(r"\.", "", text.strip())
    for f in ("%B %d, %Y", "%b %d, %Y", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(t, f).date().isoformat()
        except ValueError:
            pass
    return ""


def floor_read(a, chamber, day):
    """(house, floor day or "" or (day, listed), off) for floorcal.named(), or None for a line of no house."""
    house = HOUSE.get(chamber)
    if not house:
        return None
    m = POSTPONED.match(a)
    if m:
        d = named_day(m.group(1), day)
        return (house, (d, False), False) if d and d >= day else (house, "", False)
    if house == "House" and a.startswith("Action Calendar:"):
        return house, (day, True), False
    if re.search(r"Calendar", a):
        return house, "", False
    return house, "", True


def parties(session, recs):
    return RULES.parties_.get(session, {})


if __name__ == "__main__":
    import collections
    for s in sessions():
        recs = load_session(s)[0]
        print(s, len(recs), "records;", sorted(collections.Counter(r["stage"] for r in recs).items()), RULES.checks.get(s))
