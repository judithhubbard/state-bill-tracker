"""Arizona's bills from the Legislature's own data service (apps.azleg.gov, read by states/az/fetch_azleg.py into
data/az/azleg_api/<year>/) in the shape convert.py reads from Open States' files: identifier, title, classification,
actions (each with its house and, here, the converter's own wording already decided: "_house", "_text"), sponsorships,
votes (member by member) and sources.

What the service gives that Open States' copy didn't:
- Every committee a bill was assigned to, by name, the day it was assigned, and each committee's action with its tally
  ("DP" 10-2, "DPA/SE" 4-3, Rules' "C&P"/"PFC"), so a bill held in committee says which one.
- The Committee of the Whole's action as what it is (its own line, never a passage: Open States listed its voice vote as
  "PASSED", the trap in CLAUDE.md), and the third-reading and final votes with each member's vote.
- The governor's action with its date and the chapter number.
A bill assigned to several committees in a house goes to them in order (DisplayOrder): the next one's referral is dated
when the one before reported it, so the page says which committee it's in now.
"""
import collections, json, os, re

from states.az import profile as P

APPS = os.path.join(P.DATA, "azleg_api")
# The same records as built from the Legislature's web service (states/az/fetch_service.py, data/az/legservice/,
# 2026-12-05): the fallback when apps.azleg.gov's copy of a session isn't whole or has stopped being read (convert.py's
# source(), 2026-12-18). AZ_BILLS=service reads the service's copy wherever it's whole (for comparing).
SERVICE = os.path.join(P.DATA, "legservice")
ROOT = SERVICE if os.environ.get("AZ_BILLS") == "service" else APPS
HOUSE = {"H": "House", "S": "Senate"}
ORG = {"H": "lower", "S": "upper", "G": "executive"}
# Action codes read only as their bare code (none of the cases below knew them), by kind: the data check lists them, so
# the first conference committee or veto override in this data is looked at, not quietly misread (convert.source_checks()).
UNKNOWN = collections.Counter()
FLOOR = {"COW", "ADDCOW", "THIRD", "FINAL", "CONCUR", "RECON", "RECON_3RD", "RECON_FNL", "MOTIONRETURN", "OVERRIDE", "CONF", "CC",
         "REFUSE"}
PASS_CODE = re.compile(r"^(DP|DPA|C&P|PFC|PFCA|DPA/SE|DP/SE|DPA/SO|DPAA)\b", re.I)


def folder(year, root=None):
    return os.path.join(root or ROOT, str(year))


def complete(year, root=None):
    return os.path.exists(os.path.join(folder(year, root), "complete"))


def available(year, root=None):
    return os.path.isdir(os.path.join(folder(year, root), "bills"))


def last_read(year, root=None):
    """When the copy's source last answered for the session (seconds since the epoch, or 0): apps.azleg.gov's bill list
    (fetch_azleg.py's state.json "list"), the web service's change list (fetch_service.py's state.json "updated")."""
    from datetime import datetime
    try:
        with open(os.path.join(folder(year, root), "state.json"), encoding="utf-8") as fh:
            st = json.load(fh)
        return datetime.fromisoformat(st.get("updated" if (root or ROOT) == SERVICE else "list")).timestamp()
    except (OSError, ValueError, TypeError):
        return 0


def day(s):
    return (s or "")[:10]


def full(s):
    return (s or "")[:19]


def _actions(d):
    """The record's history as Open States-shaped actions, with the converter's wording in "_text"."""
    num = d["Number"]
    origin = num[0]
    out = []

    def add(when, h, text, desc=None, **extra):
        if when:
            out.append({"date": full(when), "_house": h, "_text": text, "description": desc or text,
                        "organization": {"classification": ORG.get(h, "executive")}, **extra})
    add(d.get("PreFileDate"), origin, "Prefiled")
    for h in ("H", "S"):
        add(d.get(f"{HOUSE[h]}1stRead"), h, f"{HOUSE[h]} first reading")
        add(d.get(f"{HOUSE[h]}2ndRead"), h, f"{HOUSE[h]} second reading")
        add(d.get(f"{HOUSE[h]}ConsentCalendarDate"), h, f"Placed on the {HOUSE[h]} consent calendar")
    acts = d.get("BillStatusAction") or []
    # Committees, in each house in order: the first referral on its assignment day, each next one when the one before
    # reported the bill.
    for h in ("H", "S"):
        comms = sorted([a for a in acts if (a.get("Committee") or {}).get("LegislativeBody") == h
                        and (a.get("Committee") or {}).get("CommitteeShortName") not in FLOOR
                        and (a.get("Committee") or {}).get("TypeName") != "Floor"],
                       key=lambda a: (a.get("ReferralNumber") or 0, a.get("DisplayOrder") or 0))
        prev_report = None
        for i, a in enumerate(comms):
            c = a["Committee"]
            name = c.get("CommitteeName") or c.get("CommitteeShortName")
            when = a.get("AssignedDate") if i == 0 or (a.get("ReferralNumber") or 0) != (comms[i - 1].get("ReferralNumber") or 0) else prev_report
            if when is None and i > 0:
                # (The committee before hasn't reported it: it's still there.)
                break
            add(when, h, f"REFERRED TO {name.upper()}", f"Assigned to {name}")
            code = (a.get("Action") or "").strip()
            done = a.get("ReportDate") or a.get("ActionDatetime")
            tally = f" ({a['Ayes']}-{a['Nays']})" if (a.get("Ayes") or a.get("Nays")) else ""
            if not code or code.lower() == "none" or not done:
                prev_report = None
                continue
            if PASS_CODE.match(code):
                add(done, h, f"REPORTED|{name}|{code}", f"{code}{tally}",
                    related_entities=[{"entity_type": "organization", "name": name}])
                prev_report = done
            elif code.upper() == "W/D":
                # Taken out of the committee's hands: on to the next committee, or the floor (convert.py's place).
                add(done, h, f"Withdrawn from {name}", "W/D")
                prev_report = done
            else:
                word = {"HELD": "Held", "FAILED": "Failed", "FAIL": "Failed",
                        "S/E": "Strike-everything amendment in"}.get(code.upper(), code)
                if word == code:
                    UNKNOWN[f"committee {code}"] += 1
                add(done, h, f"{word} {name}{tally}" if word != code else f"{name}: {code}{tally}")
                prev_report = None
    # The floor: the Committee of the Whole (no roll call), the third reading and final votes, concurrence.
    for a in acts:
        c = a.get("Committee") or {}
        short, h = c.get("CommitteeShortName"), c.get("LegislativeBody")
        if short not in FLOOR or h not in HOUSE:
            continue
        code = (a.get("Action") or "").strip()
        when = a.get("ReportDate") or a.get("ActionDatetime") or a.get("AssignedDate")
        tally = f" ({a['Ayes']}-{a['Nays']})" if (a.get("Ayes") or a.get("Nays")) else ""
        if short in ("THIRD", "FINAL", "RECON", "OVERRIDE") and re.match(r"pass", code, re.I):
            add(when, h, f"PASSED {HOUSE[h].upper()}", f"{c.get('CommitteeName')}: passed{tally}", _id=a.get("BillStatusActionID"))
        elif short in ("THIRD", "FINAL", "RECON", "OVERRIDE") and re.match(r"fail", code, re.I):
            add(when, h, "FAILED", f"{c.get('CommitteeName')}: failed{tally}")
        elif short in ("COW", "ADDCOW"):
            # ("ADDCOW", an additional Committee of the Whole: a second round of floor amendments, HB 2010 of 2026's in the
            # Senate, which then passed it amended.)
            words = {"DP": "do pass", "DPA": "do pass amended", "FAILED": "failed", "RETAINED": "retained on the calendar",
                     "RET ON CAL": "retained on the calendar"}
            # (The code as the description: a floor amendment in the second house ("DPA") means the first has to agree
            # again, convert.py's amended_by_other, as Open States' "DPA" lines did.)
            if code.upper() not in words:
                UNKNOWN[f"COW {code}"] += 1
            add(when, h, f"Committee of the Whole: {words.get(code.upper(), code)}", code)
        elif short == "CONCUR":
            them = HOUSE["S" if h == "H" else "H"]
            word = f"concurred in the {them}'s amendments" if re.match(r"pass|concur", code, re.I) else \
                   f"refused to concur in the {them}'s amendments" if re.match(r"refus", code, re.I) else f"concurrence: {code}"
            if word.startswith("concurrence:"):
                UNKNOWN[f"CONCUR {code}"] += 1
            add(when, h, f"{HOUSE[h]} {word}")
        elif short == "CONF":
            # Conference committees (code "None"): each house's conferees named (AssignedDate), the committee's report
            # (ReportDate, the same in both houses' rows); then each house's "Final Reading" adopts it and passes the bill.
            add(a.get("AssignedDate"), h, f"{HOUSE[h]} conferees appointed", "Conference committee")
            if a.get("ReportDate") and not any(x["_text"] == "Conference committee reported" and x["date"] == full(a["ReportDate"]) for x in out):
                add(a["ReportDate"], origin, "Conference committee reported", "Conference committee report")
        elif short in ("RECON_3RD", "RECON_FNL"):
            # A motion to reconsider the third reading (or the final vote on the other house's changes or a conference
            # report) that carries sets the vote aside until it's taken again: HB 2192 of 2026 passed the Senate, which
            # then reconsidered and never voted again ("Held in Senate").
            which = "third reading" if short == "RECON_3RD" else "final vote"
            if re.match(r"pass", code, re.I):
                add(when, h, f"{HOUSE[h]} reconsidered the {which}", f"{c.get('CommitteeName')}: passed")
            elif code and code.lower() != "none":
                add(when, h, f"{HOUSE[h]} motion to reconsider the {which}: {code.lower()}", code)
        elif short == "MOTIONRETURN":
            # A house asking for a bill it passed back from the other house. Granted and not sent again, the passage no longer
            # stands (SB 1530 of 2025, SB 1175 of 2026: "Held in House"); sent again later, it does (HB 2448 of 2025).
            if re.match(r"pass", code, re.I):
                them = "S" if h == "H" else "H"
                again = any(t.get("LegislativeBody") == them and (t.get("TransmitDate") or "") > (when or "")
                            for t in d.get("BodyTransmittedTo") or [])
                add(when, h, f"The {HOUSE[h]} asked the {HOUSE[them]} to return the bill" if again else
                    f"Returned to the {HOUSE[h]} at its request", f"{c.get('CommitteeName')}: passed")
        elif code and code.lower() != "none":
            UNKNOWN[f"{short} {code}"] += 1
            add(when, h, f"{c.get('CommitteeName')}: {code}{tally}")
    for t in d.get("BodyTransmittedTo") or []:
        to = t.get("LegislativeBody")
        when = t.get("TransmitDate")
        if to == "G":
            add(when, "G", "DELIVERED TO GOVERNOR", "Transmitted to the Governor")
        elif to in HOUSE:
            add(when, "H" if to == "S" else "S", f"Transmitted to the {HOUSE[to]}")
        elif to:
            add(when, "G", "Transmitted to the Secretary of State, for the next general election ballot")
    gov = (d.get("GovernorAction") or "").strip()
    chap = f" (Chapter {d['ChapterNumber']})" if d.get("ChapterNumber") else ""
    if re.match(r"sign", gov, re.I):
        add(d.get("GovernorActionDate"), "G", "SIGNED", f"Signed by the Governor{chap}")
    elif re.match(r"veto", gov, re.I):
        add(d.get("GovernorActionDate"), "G", "VETOED", "Vetoed by the Governor")
    elif gov:
        UNKNOWN[f"governor {gov}"] += 1
        add(d.get("GovernorActionDate"), "G", f"Governor: {gov}{chap}")
    out.sort(key=lambda a: a["date"])
    for i, a in enumerate(out):
        a["order"] = i
    return out


def _votes(rec):
    """The roll calls, as Open States' votes: third readings and final votes, each member's vote."""
    d = rec["detail"]
    out = []
    heads = {str(h.get("BillStatusActionId")): h for h in d.get("FloorHeaders") or []}
    for aid, rows in (rec.get("votes") or {}).items():
        x = rows[0] if isinstance(rows, list) and rows else rows if isinstance(rows, dict) else None
        if not x:
            continue
        h = (heads.get(aid) or {}).get("LegislativeBody")
        if h not in HOUSE:
            continue
        passed = bool(re.match(r"pass", x.get("Action") or "", re.I))
        # ("V": a vacant seat, not a member who didn't vote: convert.py's code "vacant". 2026-12-11.)
        opt = {"Y": "yes", "N": "no", "NV": "not voting", "E": "excused", "A": "absent", "P": "present", "V": "vacant"}
        out.append({"organization": {"classification": ORG[h]}, "motion_classification": ["passage"],
                    "motion_text": "Passed" if passed else "Failed", "result": "pass" if passed else "fail",
                    "start_date": full(x.get("ReportDate") or (heads.get(aid) or {}).get("ActionDate")),
                    "counts": [{"option": "yes", "value": x.get("Ayes") or 0}, {"option": "no", "value": x.get("Nays") or 0},
                               {"option": "not voting", "value": x.get("NotVoting") or 0},
                               {"option": "excused", "value": x.get("Excused") or 0}],
                    "votes": [{"option": opt.get(v.get("Vote"), "other"), "voter_name": (v.get("Legislator") or {}).get("FullName") or "",
                               "voter": {}} for v in x.get("Votes") or []]})
    return out


# A committee member's vote (BillStatusStandingAction): "Y" yes, "N" no, "NV" not voting, "AB" absent, "E" excused, "V" a
# vacant seat (no member: left out).
CODE = {"N": "N", "E": "E", "NV": "A", "AB": "A", "A": "A", "P": "A"}


def _committee_votes(rec):
    """Each committee's roll call on the bill (2026-12-02): [house, committee, day, ayes, nays, result, [[name, code], ...]
    or None]. Every committee action with a tally is a vote on the bill itself, its recommendation ("DP", "DPA", "DPA/SE",
    Rules' "C&P"/"PFC"; "... ON RECON" the vote taken again), never an amendment's: the result is the action's ("P" a
    recommendation, "F" "FAILED"), not the count's (a committee needs a majority of its members). Names come from the roll
    call (fetch_azleg.py's committee_votes()) when it was read and its names add up to the tally; else the tally alone."""
    d = rec["detail"]
    rolls = rec.get("committee") or []
    out = []
    for a in d.get("BillStatusAction") or []:
        code = (a.get("Action") or "").strip().upper()
        roll = next((r for r in rolls if r.get("CommitteeId") == a.get("CommitteeId") and day(r.get("ReportDate")) == day(a.get("ReportDate"))
                     and (r.get("Action") or "").strip().upper() == code), None)
        v = _cvote(a, roll)
        if v:
            out.append(v)
    return out


def _cvote(a, roll):
    """One committee action (and its roll call, if read) -> a committee vote, or None when it isn't a vote on the bill."""
    c = a.get("Committee") or {}
    h, code = c.get("LegislativeBody"), (a.get("Action") or "").strip().upper()
    if h not in HOUSE or c.get("TypeName") == "Floor" or c.get("CommitteeShortName") in FLOOR:
        return None
    ayes, nays = a.get("Ayes") or 0, a.get("Nays") or 0
    if ayes + nays == 0 or not a.get("ReportDate"):
        return None
    if PASS_CODE.match(code):
        result = "P"
    elif code.startswith("FAIL"):
        result = "F"
    else:
        return None  # ("W/D" with a count: a withdrawal, not a vote on the bill)
    names = None
    if roll and roll.get("Votes"):
        vs = [v for v in roll["Votes"] if v.get("Vote") != "V"]
        if sum(v.get("Vote") == "Y" for v in vs) == ayes and sum(v.get("Vote") == "N" for v in vs) == nays:
            names = [[v.get("FullName") or "", CODE.get(v.get("Vote"), "A")] for v in vs if v.get("Vote") != "Y"]
    return [h, c.get("CommitteeName") or c.get("CommitteeShortName"), day(a["ReportDate"]), ayes, nays, result, names]


def older_cvotes(year):
    """Bill number ("HB2001") -> its committee votes, for a session built from Open States' records (2023-24, which have
    none): fetch_azleg.py's older_committee_votes() keeps each bill's BillStatusStandingAction answer in
    azleg_api/<year>/committee/; each row is both the committee's action (code, tally, day) and its roll call."""
    out = {}
    base = os.path.join(APPS, str(year), "committee")  # (apps.azleg.gov's, whichever ROOT)
    for f in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        try:
            with open(os.path.join(base, f), encoding="utf-8") as fh:
                rows = json.load(fh).get("rows")
        except (OSError, ValueError):
            continue
        if rows:
            out[f[:-5]] = sorted((v for v in (_cvote(r, r) for r in rows) if v), key=lambda v: v[2])
    return out


def bill(rec, year):
    """One saved record -> an Open States-shaped bill."""
    d = rec["detail"]
    num = d["Number"]
    party = {"R": "Republican", "D": "Democratic", "I": "Independent"}
    spons = []
    for s in sorted(rec.get("sponsors") or [], key=lambda s: (s.get("SponsorType") != "Prime", s.get("DisplayOrder") or 0)):
        lg = s.get("Legislator") or {}
        spons.append({"name": lg.get("FullName") or "", "primary": s.get("SponsorType") == "Prime",
                      "person": {"party": party.get(lg.get("Party"), ""),
                                 "current_role": {"org_classification": ORG.get(lg.get("Body"), "")}}})
    title = (d.get("NOWTitle") or d.get("ShortTitle") or "").strip()
    return {"identifier": num, "title": title, "short_title": d.get("ShortTitle") or "",
            "classification": ["bill"] if num[:2] in ("HB", "SB") else ["concurrent resolution"],
            "actions": _actions(d), "sponsorships": spons, "votes": _votes(rec),
            "sources": [{"url": f"https://apps.azleg.gov/BillStatus/BillOverview/{d['BillId']}?SessionId={d.get('SessionId')}"}],
            "chapter": d.get("ChapterNumber"), "_azleg": True, "_cvotes": _committee_votes(rec), "_disposition": (d.get("FinalDisposition") or "").strip()}


def bills(year, root=None):
    """Every saved record of a session, Open States-shaped."""
    out = []
    base = os.path.join(folder(year, root), "bills")
    for f in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if f.endswith(".json"):
            try:
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    out.append(bill(json.load(fh), year))
            except (OSError, ValueError, KeyError):
                continue
    return out


def fetched_mtime(year, root=None):
    base = os.path.join(folder(year, root), "bills")
    ts = [os.path.getmtime(os.path.join(base, f)) for f in os.listdir(base)] if os.path.isdir(base) else []
    return max(ts, default=None)
