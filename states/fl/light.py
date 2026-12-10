"""Light history for FL (states/light.py, states/LIGHT.md): 2018-2022 regular sessions, from Open States' bulk session
files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/fl/light_bulk.json ({"2018": "FL_2018_json_<id>.zip", ...}). flsenate.gov is a page a bill; Open States has no
files for 2015-2017.

What the shared reader can't know about Florida's records of these years (2026-11-29):
- Appropriations project bills. In 2018-2022 the House filed each member's funding request as a bill, HB 2001-4999 and
  HB 9001 on (1,300-1,650 a year, each referred first to an appropriations subcommittee; none ever passed a house). From
  2023 they're "Appropriations Project Requests", not bills, so they're left out here, as the newer sessions have none.
  When the governor struck a project's line from the budget, Open States put "Vetoed by Governor; See HB 5001 (line item
  1234A)" on the project's own bill, which the shared reader took for a veto (490 "vetoes" in 2020): those lines, and a
  tabled companion's "Substituted CS/CS/HB 771 (Vetoed by Governor)", are about another bill and are dropped. A line's
  ", companion bill(s) passed, see CS/CS/HB 1149 Vetoed by Governor" is about the companion too and is cut off (HB 837 and
  HB 7063 of 2018 died and showed as vetoed); what comes before it is the bill's own ("Vetoed by Governor, companion
  bill(s) passed, see ..." is HB 7067 of 2019's own veto; "Chapter No. 2019-15, companion ...").
- Floor passages Open States left unclassified ("Passed; YEAS 113 NAYS 3", most of 2018's) are passages.
- Local bills (the House numbers them with general bills in these years; Open States' "local bills" subject is on general
  bills too): a title ending in a county or city (states/fl/convert.py's LOCAL_TITLE, the converter's own fallback) is
  narrow "place", as the converter marks them; claim bills ("Relief of ...") "person".
- Senate proposed bills (SPB, a committee's draft, filed again as an SB) and bills "Withdrawn prior to introduction" or
  "Filed in error" are left out, as the converter does.
- The Senate (and in these years the House) refers a bill to all its committees in one line, "Referred to Civil Justice
  Subcommittee; Justice Appropriations Subcommittee; Judiciary Committee": one referral each, named as the converter
  names them (comm_name()), so the first committee and the topics come from each committee's name.
- The law's chapter is its own "Chapter No. 2020-12" line (a string, as the converter's), not a companion's "(Ch. ...)".
- Companions as one record (2026-11-29, as the newer sessions': states/twins.py). Open States' actions carry the lines
  flsenate.gov's histories do ("Substituted for CS/SB 1346", "Substituted CS/HB 1195", "Laid on Table, companion bill(s)
  passed, see CS/SB 158 (Ch. 2024-110)"), so the pairs come from those lines, read before they're dropped or cut above,
  by the converter's own companion_links() and twins(). Checked on 2023's and 2024's bulk files against the converter's
  pairs from flsenate.gov (states/fl/NOTES.md). Never by title: most of these years' same-title House and Senate bills
  aren't companions ("Vessels", "Data Centers")."""
import json, os, re

from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# 2015-2017 from LegiScan's datasets (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States has no file for them.
# Their histories are flsenate.gov's lines, so the same rules apply: project bills (2017's HB 2001-4999, every one with
# "Vetoed by Governor; See SB 2500 (line item ...)" or dead in an appropriations subcommittee) left out, local and claim
# bills narrow, companions one record by the converter's own companion_links() and twins().
LEGISCAN = {2015, 2016, 2017}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE

NOT_THIS_BILL = re.compile(r"^\s*Vetoed by Governor\s*;\s*See\b|^\s*Substituted\b", re.I)
COMPANION = re.compile(r"\s*[,;-]\s*companion bill\(s\)", re.I)
LEFT_OUT = re.compile(r"\s*(?:Withdrawn prior to introduction|Filed in error)", re.I)
PASSAGE = re.compile(r"^\s*(?:CS\s+)?passed(?: as amended)?(?: by Conference Committee Report)?\s*;\s*YEAS\b", re.I)
REFERRAL = re.compile(r"^\s*Referred to (.+?)\s*$", re.I)
OWN_CHAPTER = re.compile(r"^\s*Chapter No\.\s*(\d{4}-\d+)", re.I)


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("fl", session, data)
    return O.fetch("fl", session, data)


def legiscan_records(session, data, P):
    from states.fl.convert import LOCAL_TITLE, companion_links, twins
    lines = lambda b: [(h.get("action") or "").strip() for h in b.get("history") or []]

    def keep(b):
        num = LR.number("fl", b, session)
        # (Project bills from 2017 only: in 2015 and 2016 the House numbered claim bills 3001 on and local bills 4001 on.)
        return not (session >= 2017 and project_bill(num)) and not re.match(r"[HS]PB\b", num) and not any(LEFT_OUT.match(t) for t in lines(b))

    def narrow(title, b):
        return P.narrow_kind(title, "CLAIM" if b.get("bill_type") == "CL" else "") or \
            ("place" if LOCAL_TITLE.search(title or "") else "")

    links, n_acts = {}, {}
    for b in LR._bills(data):
        if keep(b):
            num = LR.number("fl", b, session)
            links[num] = companion_links({"actions": [(None, None, t) for t in lines(b)]})
            n_acts[num] = len(lines(b))
    recs, parties = LR.records("fl", session, data, P, keep=keep, narrow=narrow)
    for r in recs:
        if r.get("narrow") == "place":
            r["local"] = True
    index = {r["nums"][0]: i for i, r in enumerate(recs)}
    for r in recs:
        r["vers"][0]["actions"] = [None] * n_acts.get(r["nums"][0], 0)
    recs = twins(session, recs, index, {k: v for k, v in links.items() if k in index})[0]
    for r in recs:
        for v in r["vers"]:
            v.pop("actions", None)
    return recs, parties


def project_bill(num):
    m = re.fullmatch(r"HB\s*(\d+)", num or "")
    return bool(m) and (2001 <= int(m.group(1)) <= 4999 or int(m.group(1)) >= 9001)


def records(session, data, P):
    if session in LEGISCAN:
        return legiscan_records(session, data, P)
    from states.fl.convert import LOCAL_TITLE, comm_name, companion_links, twins
    path = os.path.join(data, "openstates_bills.json")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    kept, chapters, local, links, n_acts = [], {}, set(), {}, {}
    for b in d.get("bills") or []:
        num = b.get("identifier") or ""
        acts = b.get("actions") or []
        if project_bill(num) or re.match(r"[HS]PB\b", num) or any(LEFT_OUT.match(a.get("description") or "") for a in acts):
            continue
        key = re.sub(r"\s+", "", num)
        # (The companion lines, read before they're dropped or cut: the pairs, at the end.)
        links[key] = companion_links({"actions": [(None, None, (a.get("description") or "").strip()) for a in acts]})
        n_acts[key] = len(acts)
        b["actions"] = [dict(a, description=COMPANION.split(a.get("description") or "", 1)[0]) for a in acts
                        if not NOT_THIS_BILL.search(a.get("description") or "")]
        split = []
        for a in b["actions"]:
            m = REFERRAL.match(a.get("description") or "")
            if m:
                for c in m.group(1).split(";"):
                    if comm_name(c):
                        split.append(dict(a, description=f"Referred to {comm_name(c)}", related_entities=[]))
            else:
                split.append(a)
        b["actions"] = split
        for a in b["actions"]:
            if PASSAGE.match(a.get("description") or "") and "passage" not in (a.get("classification") or []):
                a["classification"] = list(a.get("classification") or []) + ["passage"]
        ch = [m.group(1) for a in b["actions"] if (m := OWN_CHAPTER.match(a.get("description") or ""))]
        if ch:
            chapters[key] = ch[-1]
        if LOCAL_TITLE.search(b.get("title") or ""):
            local.add(key)
        kept.append(b)
    print(f"fl {session}: {len(d.get('bills') or []) - len(kept)} records left out (project bills, proposed bills, "
          f"withdrawn), {len(local)} local bills", flush=True)
    d["bills"] = kept
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    recs, parties = O.records("fl", session, data, P)
    for r in recs:
        key = r["nums"][0]
        if key in local and r.get("narrow") != "person":
            r["narrow"] = "place"
        if r.get("narrow") == "place":
            r["local"] = True
        r["chapter"] = chapters.get(key) if r["stage"] == 5 else None
    # Companions as one record, by the converter's rule (twins(): the lead the one that got further, then the one with
    # more actions). A pair that both became law keeps its second law in "twinLaws" (states/light.py's KEEP).
    index = {r["nums"][0]: i for i, r in enumerate(recs)}
    for r in recs:
        r["vers"][0]["actions"] = [None] * n_acts.get(r["nums"][0], 0)
    recs = twins(session, recs, index, {k: v for k, v in links.items() if k in index})[0]
    for r in recs:
        for v in r["vers"]:
            v.pop("actions", None)
    return recs, parties


def what(session, scratch):
    """"What it does" for 2018-2022 (Open States' files have no abstracts): LegiScan's description, the Senate's one-line
    summary that 2015-17's records and the full sessions show (states/legiscan_records.py's whats(); one getDataset a
    year, on GitHub; 2026-12-02). 2015-17 already have it and ask for nothing."""
    return LR.whats("fl", session, scratch, LEGISCAN)


# Special sessions (2026-12-10): flsenate.gov's lists and bill pages ("2022D"), ten seconds apart (its crawl delay);
# votes and analyses left out. The letters run on through a two-year term and some are organization sessions ("O").
SPECIALS = [2015, 2017, 2021, 2022]
SPECIALS_SOURCE = "flsenate.gov bill pages (Florida Senate)"


def specials(session, data):
    import sys
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.fl import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    page = F.request(F.SENATE, f"/Session/Bills/{F.YEAR}?chamber=senate&PageNumber=1", "the list of sessions", "<option value=")
    codes = sorted(set(re.findall(rf'<option value="({session}[A-NP-Z])"', page))) if isinstance(page, str) else []
    # (The letters start again with the Legislature elected in November: December 2022's is "2022A", after April's C and May's D.)
    if session == 2022:
        codes = [c for c in codes if c[4:] >= "C"] + [c for c in codes if c[4:] < "C"]
    out = []
    for k, code in enumerate(codes, 1):
        sp, folder = SP.Special(session, k, code), os.path.join(data, code)
        os.makedirs(folder, exist_ok=True)
        state = F.load(os.path.join(folder, "state.json"), {})
        listing = F.lists(sp, folder, state)
        if not listing:
            if "list_read" in state:
                continue  # (no bills filed)
            return None
        F.bills(sp, folder, state, listing)
        F.save(state, os.path.join(folder, "state.json"))
        if any(not os.path.exists(os.path.join(folder, "bills", f"{b}.html")) and b not in state.get("absent", {}) for b in listing["bills"]):
            return None
        out.append(sp)
    return out if codes else None


def correct_special(sp, recs):
    """Sponsors. The converter's member list doesn't reach back to these years, so it reads a member as a committee ("House
    Corcoran Committee"): the member's name as the file's own records have it, or the last name alone."""
    from states import light as L
    body = L.read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "fl"), int(sp)) or {}
    names = {}
    for r in body.get("bills") or []:
        if not r.get("xs"):
            for v in r.get("vers") or []:
                names.setdefault((r["nums"][0][0], (v.get("sponsor") or "").split(" ")[-1]), set()).add(v.get("sponsor"))
    for r in recs:
        for v in r.get("vers") or []:
            m = re.match(r"(?:House|Senate) (.+?) Committee$", v.get("sponsor") or "")
            if not m:
                continue
            who = m.group(1)
            if re.search(r"Appropriations|Finance|Health|Reapportionment|Commerce|Gaming|Committee", who):
                v["sponsor"] = who if "ommittee" in who else f"{who} Committee"
            else:
                last = who.split(",")[0]
                have = {n for n in names.get((v["p"][0], last), ()) if n}
                v["sponsor"] = have.pop() if len(have) == 1 else last
