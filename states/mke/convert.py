"""The Milwaukee Common Council's ordinances in the shape build_data.py reads (2026-12-25; the fourth city, modeled on
Seattle's states/sea/convert.py). A page per four-year Council term (2024 is 2024-28; terms.py).

Source: the Council's Legistar Web API, downloaded by states/mke/fetch.py into data/mke/legistar/<term>/ (matters.json
and details/<MatterId>.json: histories, sponsors, member votes). states/mke/NOTES.md has the fields, the action names and
the traps.

Ordinances only: types Ordinance and Charter Ordinance (a charter ordinance amends the City Charter the same way; its title
says so). Resolutions, motions, communications, appointments and licenses are left out (the shared "bills only" rule),
and so are the routine ordinances (ROUTINE): the batches of traffic and parking controls (stop signs, parking limits at
named places, about 25 a year) and the amendments to the year's salary and positions ordinances (about 30 a year). The
year's base salary and positions ordinances, adopted with the budget, are kept. The City Charter itself sets these kinds
apart: s. 4-23's list of ordinances that don't need the City Attorney's review names "general salary, prevailing wage and
positions ordinances", "specific locations of stopping ordinances and parking ordinances" and "ordinances designating
specific locations of certain traffic regulations".

Numbers: the Clerk's file numbers are digits ("260700"; the first two are the Council's April-to-April year): kept as
"F260700" (house letter "F", P.LOWER), shown "File 260700".

The steps, as Legistar writes them (history rows, sorted by their time: the API returns them out of order). Each motion's
row has a flag, "Pass" (the motion prevailed) or "Fail": the flag, not the action's name, says what happened.
- "ASSIGNED TO" (the Council President assigns a new file to a committee: introduced), "DRAFT SUBMITTED", "HEARING
  NOTICES SENT" (paperwork: not shown), "REFERRED TO" (a committee sends it to the City Plan Commission for its review,
  or back), "SUBSTITUTED", "AMENDED" (in committee or the full Council), "HELD TO CALL OF THE CHAIR", "HELD IN COMMITTEE".
- "RECOMMENDED FOR PASSAGE" (the committee's recommendation, with a roll call), "RECOMMENDED FOR PLACING ON FILE",
  "REFERRED WITHOUT RECOMMENDATION AND ASSIGNED TO" (to the full Council or another committee).
- "PASSED" (the full Council, with 15 names), "PLACED ON FILE" (closes it), "HELD IN COUNCIL", "TAKEN FROM COMMITTEE".
- The Mayor: "SIGNED", "RETURNED NOT SIGNED" (law after 7 days without a signature), "VETOED"; then the Council's vote on
  the veto. "PUBLISHED" (the City Clerk: an ordinance takes effect once published).
There's no "sent to the Mayor" line: the Charter (s. 4-23) has the Clerk present every passed act within 5 days, so a
passed ordinance is "With the Mayor" (stage 4) from its passage.

Files don't die when a term ends: some pass years later, and the Council places old ones on file now and then. A file
still open (not law, vetoed or placed on file) when a new term begins is shown in the newest term, where it is still
alive, and left out of its own (load_session()), as Seattle's.
"""
import json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

from states.mke import profile as P
from states.mke import seats as S
from states.mke import terms as T
from states import window as W

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
_LOADED = {}
UNKNOWN = Counter()
ROUTINE = re.compile(r"^\s*(?:an?\s+)?(?:substitute\s+)?ordinance\s+(?:relating\s+to\s+(?:traffic|parking)\s+controls\.?\s*$"
                     r"|to\s+further\s+amend\s+the\s+\d{4}\s+(?:rates\s+of\s+pay\s+of\s+)?(?:certain\s+)?offices\s+and\s+positions\s+in\s+the\s+city\s+service\b)", re.I)

KIND = {
    "assigned to": "refer", "referred to": "refer", "draft submitted": "", "hearing notices sent": "", "sponsor added": "",
    "disapproved": "atty", "recommended for adoption": "commpass", "published": "published",
    "substituted": "subst", "amended": "amend", "held to call of the chair": "held", "held in committee": "held",
    "held in council": "councilheld", "taken from committee": "taken", "not acted on": "notacted",
    "recommended for passage": "commpass", "recommended for passage and assigned": "planpass", "approved conditionally": "planpass",
    "recommended for placing on file": "commfile", "recommended for placing on file and assigned to": "commfile",
    "not approved by city attorney": "atty", "not returned by city attorney": "atty", "referred without recommendation and assigned to": "norec",
    "recommended for disallowance & indef. postponement": "commfile",
    "passed": "passed", "placed on file": "filed", "signed": "signed", "returned not signed": "unsigned",
    "vetoed": "veto", "returned unsigned": "unsigned", "disallowed and indefinitely postponed": "filed",
    "reconsidered": "reconsider", "passed over veto": "override", "veto overridden": "override", "veto sustained": "sustained",
    "failed to pass over veto": "sustained",
}


def sessions():
    out = []
    try:
        names = os.listdir(ROOT)
    except OSError:
        return out
    for n in names:
        if n.isdigit() and os.path.exists(os.path.join(ROOT, n, "matters.json")):
            out.append(int(n))
    return sorted(out)


def number(file):
    """"260700" -> "F260700"."""
    m = re.match(r"\s*(\d{6})\s*$", file or "")
    return f"F{m.group(1)}" if m else None


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def title_case(s):
    small = {"and", "of", "the", "for", "on", "in", "to"}
    words = clean(s).replace("&", "and").split(" ")
    return " ".join(w.lower() if i and w.lower() in small else (w[:1].upper() + w[1:].lower()) for i, w in enumerate(words))


# The Council's standing committees, the ones files are assigned to (Legistar's bodies of type "Committee" that hold
# hearings on files; Public Safety became Public Safety and Health, Utilities and Licenses became Licenses).
STANDING = {"FINANCE & PERSONNEL COMMITTEE", "JUDICIARY & LEGISLATION COMMITTEE", "PUBLIC WORKS COMMITTEE", "PUBLIC SAFETY COMMITTEE",
            "PUBLIC SAFETY AND HEALTH COMMITTEE", "STEERING & RULES COMMITTEE", "LICENSES COMMITTEE", "UTILITIES AND LICENSES COMMITTEE",
            "ZONING, NEIGHBORHOODS & DEVELOPMENT COMMITTEE", "COMMUNITY & ECONOMIC DEVELOPMENT COMMITTEE"}


def comm_name(body):
    """"ZONING, NEIGHBORHOODS & DEVELOPMENT COMMITTEE" -> "Zoning, Neighborhoods and Development"; the full Council, the
    Clerk, the Mayor and other bodies (the City Plan Commission, advisory committees: not the Council's own) -> ""."""
    b = clean(body)
    if b.upper() not in STANDING:
        return ""
    return title_case(re.sub(r"\s+COMMITTEE$", "", b, flags=re.I))


def body_name(body):
    """Any body, as a reader would say it: "the City Plan Commission"."""
    b = clean(body)
    return title_case(b) if b else ""


def fmt(day):
    y, m, d = day[:10].split("-")
    return f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(m) - 1]} {int(d)}, {y}"


def _load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


_PEOPLE = None


def people():
    """{person id: "First Last"} from fetch.py's persons.json ("Robert Bauman", "Mark Chambers Jr.")."""
    global _PEOPLE
    if _PEOPLE is None:
        _PEOPLE = {}
        for p in _load(os.path.join(ROOT, "persons.json"), []):
            first, last = clean(p.get("PersonFirstName")), clean(p.get("PersonLastName"))
            if last and last != "VACANCY":
                _PEOPLE[p["PersonId"]] = clean(f"{first} {last}")
        _PEOPLE.update(S.NAMES)
    return _PEOPLE


def seat(pid, name):
    s = S.seat_of(pid)
    return f"{H}:{s}" if s else f"{H}?{clean(name)}"


def vote_of(rows, day, label, kind):
    """A roll call in the shared shape: [house, "F" or "C", label, day, yes, no, [[seat, "N"/"A"/"B"], ...](, "P"/"F")]."""
    if not rows:
        return None
    yes = sum(1 for v in rows if v.get("VoteValueName") == "Aye")
    no = sum(1 for v in rows if v.get("VoteValueName") == "No")
    names = []
    rows = [v for v in rows if "VACANCY" not in (v.get("VotePersonName") or "").upper()]
    for v in rows:
        val = v.get("VoteValueName") or ""
        if val == "Aye":
            continue
        names.append([seat(v.get("VotePersonId"), v.get("VotePersonName")), "N" if val == "No" else "B" if val in ("Abstain", "Recused", "Present") else "A"])
    v = [H, kind, label, day, yes, no, sorted(names)]
    if kind == "C":
        v.append("P" if yes > no else "F")
    return v


def need(rows):
    """Votes needed to override: two-thirds of the members in office at the vote (City Charter s. 4-23), 10 of 15 with
    no vacancy; the roll call lists every member in office."""
    n = sum(1 for v in rows if "VACANCY" not in (v.get("VotePersonName") or "").upper())
    return -(-2 * n // 3)


def to_body(text):
    """The body a referral names: "... ASSIGNED TO to the ZONING, NEIGHBORHOODS & DEVELOPMENT COMMITTEE" -> the committee's
    name; "to the COMMON COUNCIL" -> "Council"; another body (the City Plan Commission) -> ("", its name)."""
    m = re.search(r"\bto the ([A-Z][A-Z ,&'.\-]+?)\s*\.?\s*(?:This motion|$)", clean(text))
    if not m:
        return "", ""
    t = m.group(1).strip()
    if t == "COMMON COUNCIL":
        return "Council", ""
    return comm_name(t), ("" if comm_name(t) else body_name(t))


def full_title(m):
    """The title without its kind: "Relating to the sale of chatbot toys"; a charter ordinance says so: "Charter ordinance
    relating to installment payments of real property taxes"."""
    t = clean(m.get("MatterTitle")).rstrip(".")
    charter = re.match(r"^(?:an?\s+)?(?:substitute\s+)?charter\s+ordinance\s+", t, re.I)
    t = re.sub(r"^(?:an?\s+)?(?:substitute\s+)?(?:charter\s+)?ordinance\s+", "", t, flags=re.I)
    if charter:
        return "Charter ordinance " + t
    return (t[:1].upper() + t[1:]) if t else ""


def cut(t, most=170):
    """A title kept to about two lines in the list: cut at the last word before `most` characters, with "…"."""
    if len(t) <= most + 20:
        return t
    return t[:most].rsplit(" ", 1)[0].rstrip(",;") + "…"


def record(session, m, d):
    n = number(m["MatterFile"])
    hist = d.get("histories") or []
    votes_of = d.get("votes") or {}
    today = date.today().isoformat()
    steps, votes = [], []   # steps: (day, kind, text, extra)
    referred = False
    comm_cur = ""
    for h in hist:
        day = (h.get("MatterHistoryActionDate") or "")[:10]
        if not day or day > today:
            continue
        name = clean(h.get("MatterHistoryActionName"))
        low = name.lower()
        k = KIND.get(low)
        if k is None:
            UNKNOWN[name] += 1
            k = "other"
        if not k:
            continue
        flag = h.get("MatterHistoryPassedFlagName")
        body = clean(h.get("MatterHistoryActionBodyName"))
        atext_u = clean(h.get("MatterHistoryActionText")).upper()
        # (The text's "This motion PREVAILED" / "FAILED" over the flag: File 211024's override vote of 2021-12-14, 8-7,
        # short of the 10 needed, is flagged "Pass" beside "This motion FAILED". docs/data-traps.md.)
        failed = "FAILED" in atext_u if ("PREVAILED" in atext_u or "FAILED" in atext_u) else flag == "Fail"
        # (A motion's row with no body is a stray copy of the Council's own row beside it: File 211137's two "PASSED"
        # rows of 2021-11-23.)
        if not body and flag is None and k in ("passed", "filed", "commpass", "override", "sustained"):
            continue
        council = body == "COMMON COUNCIL"
        comm = comm_name(body)
        atext = clean(h.get("MatterHistoryActionText"))
        rc = votes_of.get(str(h.get("MatterHistoryId")))
        tally = ""
        extra = {"comm": comm}
        # (After a veto, the Council's vote is on overriding it: a "PASSED" that prevails overrides it; one that fails
        # leaves the veto standing.)
        if k in ("passed", "override") and any(s[1] == "veto" for s in steps):
            k = "sustained" if failed or (rc and sum(1 for v in rc if v.get("VoteValueName") == "Aye") < need(rc)) else "override"
            failed = False
        if k in ("commpass", "commfile") and rc and comm:
            v = vote_of(rc, day, comm, "C")
            if v:
                # (A recommendation to place it on file carries against the file: its result "F", and what it did, so
                # the panel doesn't say "Approved by" for it.)
                if k == "commfile":
                    v[7:] = ["F", "Recommended to be placed on file"]
                elif failed:
                    v[7] = "F"
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k == "passed" and council and rc:
            v = vote_of(rc, day, "Council vote", "F")
            if v:
                if failed:
                    v.append("F")
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k in ("override", "sustained") and rc:
            v = vote_of(rc, day, "Veto override", "F")
            if v:
                v.append("P" if k == "override" else "F")
                votes.append(v)
                tally = f", {v[4]}-{v[5]} ({need(rc)} needed)"
        the = f"the {comm} Committee" if comm else "the full Council" if council else f"the {body_name(body)}" if body else "committee"
        if k == "refer":
            to_c, other = to_body(atext)
            if council and not referred and to_c and to_c != "Council":
                text, comm_cur = f"Introduced and assigned to the {to_c} Committee", to_c
                extra = {"comm": to_c, "refer": True}
                referred = True
            elif to_c == "Council":
                text, extra = "Sent to the full Council", {"comm": "", "refer": True, "floor": True}
            elif to_c:
                text, comm_cur = f"Assigned to the {to_c} Committee", to_c
                extra = {"comm": to_c, "refer": True}
                referred = True
            elif other:
                text, extra = f"Sent to the {other} for its review", {"comm": comm}
            else:
                text = "Introduced" if not referred else "Referred"
                referred = True
        elif k == "norec":
            to_c, other = to_body(atext)
            if failed:
                continue
            if to_c == "Council":
                text, extra = f"Sent to the full Council without a recommendation by {the}{tally}", {"comm": comm, "floor": True}
                k = "commnorec"
            else:
                text, comm_cur = f"Sent without a recommendation to the {to_c or other} Committee", to_c
                extra = {"comm": to_c, "refer": True}
                k = "refer"
        elif failed:
            # (A motion that failed: the file stays where it was.)
            what = {"commpass": "to recommend passage", "commfile": "to recommend placing it on file", "passed": "to pass it",
                    "filed": "to place it on file", "held": "to hold it", "subst": "to substitute it", "amend": "to amend it",
                    "planpass": "to recommend it", "taken": "to take it from committee", "councilheld": "to hold it"}.get(k, f"({name.lower()})")
            text = f"Failed in the full Council{tally}" if k == "passed" and council else f"A motion {what} failed in {the}{tally}"
            k = {"passed": "failed", "commpass": "commfail"}.get(k, "motionfail")
        else:
            text = {
                "subst": f"Substituted in {the}", "amend": f"Amended in {the}", "held": f"Held in {the}",
                "councilheld": "Held by the full Council", "atty": "Not returned by the City Attorney" if "returned" in low else "Not approved by the City Attorney", "taken": "Taken from committee by the full Council",
                "notacted": "Not acted on by the full Council",
                "commpass": f"Approved by {the}{tally}", "commfile": f"Recommended to be placed on file by {the}{tally}",
                "planpass": f"Recommended by the {body_name(body)}",
                "passed": f"Passed the Council{tally}", "filed": f"Placed on file by the full Council{tally}" if council else f"Placed on file by {the}",
                "signed": "Signed by the Mayor", "unsigned": "Returned unsigned by the Mayor: law without the signature",
                "veto": "Vetoed by the Mayor", "override": f"Veto overridden by the Council{tally}",
                "sustained": f"Veto upheld: the Council's vote to override fell short{tally}",
                "published": "Published: in effect" if any(x[1] in ("signed", "unsigned", "override") for x in steps) else "Published by the City Clerk", "reconsider": "Reconsidered by the full Council",
            }.get(k, name[:1].upper() + name[1:].lower())
        steps.append((day, k, text, extra))

    kinds = [k for _, k, _, _ in steps]
    # (A passage the Council then reconsidered isn't one: File 200720, passed, reconsidered and placed on file at one meeting
    # of 2020-11-06.)
    last_pass = max([i for i, k in enumerate(kinds) if k == "passed"] or [-1])
    passed = last_pass >= 0 and "reconsider" not in kinds[last_pass + 1:]
    voted_down = "failed" in kinds and not passed
    vetoed = "veto" in kinds and "override" not in kinds
    law_day = ""
    # (Law: the Mayor's signature, no return in time, or an override; else a passage the Clerk published after it. A
    # "PUBLISHED" before passage is a notice: File 211137's of 2021-11-08.)
    after_pass = kinds[last_pass + 1:] if passed else []
    enacted = not vetoed and (bool(set(kinds) & {"signed", "unsigned", "override"}) or "published" in after_pass)
    if enacted:
        law_day = max([x for x, k, _, _ in steps if k in ("signed", "unsigned", "override")] or [""]) or \
            min([x for x, k, _, _ in steps if k == "published"] or [today])
        stage = 5
    elif vetoed:
        stage = 6
    elif passed:
        stage = 4
    else:
        # (Recommended by a committee, or sent on to the full Council, after its last assignment: a new assignment starts
        # the committee step over.)
        last_ref = max([i for i, (_, k, _, e) in enumerate(steps) if k == "refer" and e.get("refer") and not e.get("floor")] or [-1])
        # (A committee's hold after its recommendation takes it back: File 211674, recommended in 2022, not acted on by the
        # Council, held in committee in 2025.)
        after = steps[last_ref + 1:]
        rec = max([i for i, (_, k, _, e) in enumerate(after) if k in ("commpass", "commnorec") or e.get("floor")] or [-1])
        stage = 1 if rec >= 0 and not any(k == "held" for _, k, _, _ in after[rec + 1:]) else 0
    passed_day = max([x for x, k, _, _ in steps if k == "passed"] or [""])

    refs = list(dict.fromkeys(e["comm"] for _, k, _, e in steps if k in ("refer", "held", "subst", "amend", "commpass", "commfile", "commfail", "commnorec") and e.get("comm")))
    ended = ("filed" in kinds or voted_down) and stage < 5
    comm_now = (comm_cur or comm_name(m.get("MatterBodyName")) or (refs[-1] if refs else None)) if stage == 0 and not ended else None
    full = full_title(m)
    title = cut(full)
    topics = []
    lead = re.match(r"(?:charter ordinance )?relating to (.+)", full, re.I)
    for text in ([lead.group(1)] if lead else []) + [full]:
        for tp, rx in P.TOPIC_WORDS.items():
            if rx.search(text) and tp not in topics:
                topics.append(tp)
        if topics:
            break
    if not topics:
        for c in refs:
            tp = P.committee_topic(c)
            if tp and tp not in topics:
                topics.append(tp)

    sp = d.get("sponsors") or []
    ver = max([s.get("MatterSponsorMatterVersion") or "" for s in sp] or [""], key=lambda x: (len(x), x))
    sp = sorted([s for s in sp if (s.get("MatterSponsorMatterVersion") or "") == ver], key=lambda s: s.get("MatterSponsorSequence") or 0)
    names, sp_ids = [], []
    for s in sp:
        pid = s.get("MatterSponsorNameId")
        nm = people().get(pid) or ("The Chair" if clean(s.get("MatterSponsorName")).upper() == "THE CHAIR" else title_case(re.sub(r"^ALD\.\s*", "", clean(s.get("MatterSponsorName")))))
        if nm and nm not in names:
            names.append(nm)
            sp_ids.append(pid)
    sponsor = names[0] if names else "—"
    district = (S.seat_of(sp_ids[0]) or 0) if names else 0
    dsc = ("In committee" if comm_now else "Introduced") if stage == 0 else \
        {1: "Recommended by committee", 4: "With the Mayor", 5: "Became law", 6: "Vetoed"}[stage]
    if stage < 4 and ended:
        dsc = "Placed on file" if "filed" in kinds else "Failed in the full Council"

    def dates(test, mode="last"):
        ds = sorted({x for x, k, _, _ in steps if test(k) and x})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    days = [x for x, _, _, _ in steps if x]
    intro = (m.get("MatterIntroDate") or "")[:10]
    votes.sort(key=lambda v: v[3])
    # (Legistar's forwarding address: the API's MatterId isn't the web page's ID; gateway.aspx?M=L&ID=<MatterId> sends to
    # the file's page, as Seattle's and New York City's: docs/data-traps.md.)
    link = f"https://milwaukee.legistar.com/gateway.aspx?M=L&ID={m['MatterId']}"
    floor_day = dates(lambda k: k in ("commpass", "commnorec"), "first") or \
        min([x for x, k, _, e in steps if e.get("floor")] or [""]) or dates(lambda k: k in ("passed", "failed"), "first")
    return {
        "nums": [n], "base": [n], "prev": set(),
        "title": title, "summary": full, "act": "", "lawCode": "", "law": None, "laws": [],
        "comms": sorted({f"{H} · {c}" for c in refs}), "topics": topics, "places": [],
        "narrow": P.narrow_kind(full), "shell": False,
        "commFate": "passed" if stage >= 1 else "defeated" if {"commfile", "commfail"} & set(kinds) else "held" if "held" in kinds else "none", "mainTopic": topics[0] if topics else "",
        "local": False, "senDeleg": False, "asmDeleg": False, "budget": False,
        "passedS": stage >= 3, "passedA": stage >= 3, "program": None,
        "stage": stage, "passedIn": None, "chapter": None,
        "veto": None, "memo": "", "vetoMemo": None, "simText": title, "comm": comm_now,
        "first": min(days + ([intro] if intro else []), default=f"{session}-04-21"),
        "last": max(days, default=intro or f"{session}-04-21"),
        "cosp": max(0, len(names) - 1),
        "keyDates": [floor_day, "", dates(lambda k: k == "passed", "all"), "",
                     passed_day if stage >= 4 else "",
                     dates(lambda k: k in ("signed", "unsigned", "override")) or (law_day if stage == 5 else ""),
                     dates(lambda k: k == "veto")],
        "votes": votes, "firstComms": [(H, refs[0], stage >= 1)] if refs else [],
        "vers": [{"p": n, "sponsor": sponsor, "district": district, "cosponsors": names[1:], "primes": 1,
                  "cosp": max(0, len(names) - 1), "statusDesc": dsc, "committee": comm_now,
                  "actions": [[x, t] for x, _, t, _ in steps], "link": link}],
        "_id": m["MatterId"], "_sponsorIds": sp_ids,
    }


def is_open(rec):
    """Still alive: not law, vetoed or placed on file."""
    if rec["stage"] in (5, 6):
        return False
    return rec["vers"][0]["statusDesc"] not in ("Placed on file", "Failed in the full Council")


def _records(folder, session):
    today = date.today().isoformat()
    ms = [m for m in _load(os.path.join(folder, "matters.json"), []) if number(m.get("MatterFile"))]
    out = []
    for m in sorted(ms, key=lambda m: m["MatterFile"]):
        if not clean(m.get("MatterTitle")) or ROUTINE.search(clean(m.get("MatterTitle"))):
            continue
        if (m.get("MatterIntroDate") or "")[:10] > today:
            continue
        d = _load(os.path.join(folder, "details", f"{m['MatterId']}.json"), {})
        out.append(record(session, m, d))
    return out


def load_session(session):
    """(records, number -> record index, fetched time, delegation). The newest term also holds the earlier terms' files
    still open (and those of the term before the window, fetch.py's older/); the earlier terms leave them out."""
    if session in _LOADED:
        return _LOADED[session]
    newest = max(sessions() or [session])
    own = _records(os.path.join(ROOT, str(session)), session)
    if session == newest:
        older = [r for s in sessions() if s < session for r in _records(os.path.join(ROOT, str(s)), s) if is_open(r)]
        # (The term before the window's files still open come in only with a step inside the window: 33 files
        # sitting in committee since 2016-20 (2026-12-25) aren't news, and the Council places such files on file in
        # batches.)
        since = f"{W.first_year()}-01-01"
        older += [r for r in _records(os.path.join(ROOT, "older"), session) if is_open(r) and r["vers"][0]["actions"][-1][0] >= since]
        recs = older + own
    else:
        recs = [r for r in own if not is_open(r)]
    out, index, texts = [], {}, {}
    for rec in recs:
        if rec["nums"][0] in index:
            continue
        index[rec["nums"][0]] = len(out)
        out.append(rec)
        # (The whole title, where the list shows a shorter one.)
        if rec["summary"] != rec["title"]:
            texts[rec["nums"][0]] = {"statement": rec["summary"] + ".", "label": "From the file's full title."}
    os.makedirs(P.DATA, exist_ok=True)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    fetched = ""
    try:
        fetched = open(os.path.join(P.DATA, "last_checked")).read().strip()
    except OSError:
        pass
    try:
        from zoneinfo import ZoneInfo
        w = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
        fetched = (w if w.tzinfo else w.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        fetched = fetched[:16].replace("T", " ")
    _LOADED[session] = (out, index, fetched, {"SENATE": [], "ASSEMBLY": []})
    return _LOADED[session]


def agendas(session):
    """Files on upcoming meetings (fetch.py's events.json): {"F261344": [["Council Public Safety and Health",
    "2027-01-06T09:00:00", "hearing"]]}. A committee meeting is a hearing; the Common Council's meeting a vote."""
    if session != max(sessions() or [0]):
        return {}
    # (Only the term's records, the ordinances on the site: agendas also carry resolutions, appointments, communications
    # and old files being placed on file in a batch; data_check failed on 13 of 14 such numbers, 2026-12-28.)
    mine = {n for r in load_session(session)[0] for n in r["nums"]}
    out = defaultdict(list)
    for e in _load(os.path.join(ROOT, "events.json"), []):
        if e.get("EventAgendaStatusName") == "Deferred" or "cancel" in (e.get("EventAgendaStatusName") or "").lower():
            continue
        body = clean(e.get("EventBodyName"))
        when = (e.get("EventDate") or "")[:10] + "T" + _time(e.get("EventTime"))
        comm = comm_name(body)
        what = "hearing" if comm else "floor" if body == "COMMON COUNCIL" else ""
        if not what:
            continue
        for i in e.get("_items") or []:
            n = number(i.get("EventItemMatterFile"))
            e_ = [f"Council {comm}" if comm else "Council floor", when, what]
            if n and n in mine and e_ not in out[n]:
                out[n].append(e_)
    return dict(out)


def _time(t):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([AP]M)", t or "", re.I)
    if not m:
        return "00:00:00"
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return f"{h:02d}:{m.group(2)}:00"


def parties(session, recs):
    """Milwaukee's Alderpersons are elected without party labels (nonpartisan): none."""
    return {}


def checks(session):
    recs = load_session(session)[0]
    c = Counter(r["stage"] for r in recs)
    # (The zoning files name the district they're in, and their sponsor is nearly always its Alderperson: a check on
    # seats.py's table.)
    off = []
    for r in recs:
        mm = re.search(r"in the (\d+)(?:st|nd|rd|th) Aldermanic District", r["summary"])
        if mm and r["_sponsorIds"] and r["_sponsorIds"][0] and S.seat_of(r["_sponsorIds"][0]) != int(mm.group(1)):
            off.append((r["nums"][0], r["vers"][0]["sponsor"], int(mm.group(1))))
    named = sum(1 for r in recs if re.search(r"in the \d+(?:st|nd|rd|th) Aldermanic District", r["summary"]))
    return {"records": len(recs), "by stage": dict(sorted(c.items())),
            "placed on file before law": sum(1 for r in recs if r["vers"][0]["statusDesc"] == "Placed on file"),
            "carried in": sum(1 for r in recs if r["first"] < T.inauguration(session)),
            "votes": sum(len(r["votes"]) for r in recs),
            "names not tied to a seat": sum(1 for r in recs for v in r["votes"] for s, _ in v[6] if "?" in s),
            "district named in title": named, "sponsor's seat not that district": off[:10]}


if __name__ == "__main__":
    for s in sessions():
        print(s, checks(s))
    if UNKNOWN:
        print("action names not known:", dict(UNKNOWN))
