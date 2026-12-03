"""Idaho's committee roll calls, from the committees' minutes (2026-12-02; notes/committee-votes-survey.md).

Each standing committee's minutes for a session are one cumulative PDF, /wp-content/uploads/sessioninfo/<year>/
standingcommittees/<CODE>min.pdf (HJUDmin.pdf), linked from the committee page fetch.py already reads; robots.txt allows
/wp-content/uploads/. fetch.py's `minutes()` saves each as text (pdftotext -layout) in data/id/<year>/minutes/<CODE>.txt.
Committees decide most motions by voice vote (no names); a member can ask for a roll call, and the minutes then name how
each member voted: the contested bills.

The minutes are two columns: a label ("MOTION:", "SUBSTITUTE MOTION:", "ROLL CALL VOTE:", the bill being heard, "H 88:",
"S 1078", "RS 32303") and the text; the text column moves from page to page. Two wordings of a recorded vote:
- House: "Chairman Skaug requested a roll call vote. Substitute motion failed by a vote of 6 AYE, 8 NAY, and 1
  Absent/Excused. Voting in favor of the motion: Reps. Scott, Ehardt, .... Voting in opposition to the motion: Reps.
  Erickson, .... Rep. Alfieri was Absent/Excused." (read from the tally sentence on)
- Senate: "Chairman Guthrie called for a roll call vote on the substitute motion. Senators Shippy, Adams, Den Hartog,
  and Toews voted aye. Senators Ruchti, Harris, and Anthon, Vice Chairman Bernt, and Chairman Guthrie voted nay. Senator
  Den Hartog was absent and excused. The motion failed." (read back from the result sentence; no tally: the names are
  counted). A second vote can follow with no "roll call" of its own ("... voted aye. ... voted nay. The motion to send
  S 1233 to the floor with a do pass recommendation carried.").
A vote is on the motion it names ("substitute", "original", "amended substitute", "the motion to send ..."), else the
latest motion not yet decided (a motion decided by voice vote is decided). A motion made while another is open is a
substitute (the Senate's "moved to ..." never says). Only motions on a bill's own question count (never amendments,
printing an RS, rules, appointments or minutes):
- for the bill: "send H 7 to the floor with a DO PASS recommendation", "... to General Orders" / "to the 14th Order"
  (amended on the floor), "... to the Consent Calendar", "... without (or with no) recommendation" (the bill goes on);
- against it: "HOLD H 7 in committee", "hold ... for time certain", "do not pass", "file in committee", "lay ... on the
  table", "return to the sponsor": a vote on one is turned round (yeas against the bill as noes), and kept only when it
  carried; a substitute motion that failed is left out too (the vote that follows decides), and so is a failed motion
  for the bill that a later motion for it then carried (SLGT, March 10, 2026: "send S 1352 to the floor with a do pass
  recommendation" failed 4-5 on a roll call, then "send S 1352 to the 14th Order" passed by voice vote; the committee
  reported the bill, so the failed roll call isn't its decision).
The bill is the one the motion names, else the item's (its label); a motion naming the item's digits in another order is
the minutes' slip ("H 572" in the item H 752): the item's.
The result (vote[7]) is the minutes' "carried"/"failed", not the count. A vote keeps its names only when each is matched
to a member (by surname: the committee's members, then the house's, then the converter's resolver) and named once, and
(House) the counts match the tally; else the House's tally alone, and a Senate vote (counted from its names) is left out
unless every name is a member with a seat.
"""
import collections, re

STATS = collections.Counter()
BILL = re.compile(r"\b(HJR|SJR|H|S)\s?(\d{1,4})(?:a+)?\b")
MONTHS = "January February March April May June July August September October November December".split()


def _num(m):
    return f"{m.group(1)}{int(m.group(2)):04d}" if m.group(1) in ("H", "S") else f"{m.group(1)}{int(m.group(2)):03d}"


def meetings(text):
    """[(day, [(label, body line)], ...)] for each meeting's minutes in a committee's cumulative file (agendas skipped)."""
    out = []
    text = text.replace("\f", "\n")
    for part in re.split(r"\n[ \t]*MINUTES[ \t]*\n", text)[1:]:
        m = re.search(r"^DATE:\s+\w+day,\s+(\w+)\s+(\d{1,2}),\s+(\d{4})", part, re.M)
        if not m or m.group(1) not in MONTHS:
            continue
        day = f"{m.group(3)}-{MONTHS.index(m.group(1)) + 1:02d}-{int(m.group(2)):02d}"
        # The meeting ends at the next agenda (the file runs agenda, minutes, agenda, minutes ...).
        end = re.search(r"\n[ \t]*(?:AMENDED )?AGENDA(?: #\d+)?[ \t]*\n", part)
        lines = []
        for line in (part[:end.start()] if end else part).split("\n"):
            if re.search(r"—\s*Minutes\s*—\s*Page \d+|^\s{12,}[A-Z ,&'.-]+COMMITTEE\s*$|^_{5,}", line):
                continue
            # A label starts at the line's first column and is followed by two spaces or more, or ends in a colon.
            line = line.rstrip()
            lm = re.match(r"([A-Z][A-Z0-9 ,/&.'()-]*?:)\s+(\S.*)$", line) or \
                re.match(r"([A-Z][A-Z0-9 ,/&.'()-]*?:?)(?:\s{2,}(\S.*))?$", line)
            if lm and not re.match(r"[A-Z][a-z]", line):
                lines.append((lm.group(1).strip(), (lm.group(2) or "").strip()))
            elif line.strip():
                lines.append(("", line.strip()))
        out.append((day, lines))
    return out


# Labels inside an item (the bill heard stays the same); any other label starts a new item ("H 88:", "RS 32303",
# "PRESENTATION:", "ADJOURN:"), which is a bill only when the label is its number.
INSIDE = re.compile(r"(?:(?:AMENDED )?(?:SUBSTITUTE |ORIGINAL )?MOTION|SUBSTITUTE|AMENDED|ORIGINAL|ROLL CALL|ROLL|CALL|VOTE|"
                    r"VOICE VOTE|VOTE ON|ON|DISCUSSION|TESTIMONY|NOTE|COMMENTS?|QUESTIONS?)(?: [A-Z ]*)?:?")


def items(lines):
    """A meeting's lines -> [(bill or None, the item's text)]."""
    out, bill, buf = [], None, []
    for label, body in lines:
        lab = label.rstrip(":").strip()
        if lab and not INSIDE.fullmatch(label.strip()):
            if buf:
                out.append((bill, " ".join(buf)))
            mb = BILL.fullmatch(lab)
            bill, buf = (_num(mb) if mb else None), []
        buf.append(body)
    if buf:
        out.append((bill, " ".join(buf)))
    clean = lambda t: re.sub(r"\b(Reps?|Sens?)\. ", r"\1 ", re.sub(r"\.(?=[A-Z][a-z])", ". ", re.sub(r"\s+", " ", t)))
    return [(b, clean(t)) for b, t in out]


PRO = re.compile(r"do pass|to the floor|general orders|14th order|amending order|consent calendar|(?:without|no) recommendation", re.I)
AGAINST = re.compile(r"\bhold\b|\bheld\b|do not pass|\bfile\b|on the table|return(?:ed)? (?:it )?to (?:the )?sponsor", re.I)
TITLES = re.compile(r"\b(?:Reps?\.?|Representatives?|Senators?|Sens?\.?|Vice Chair(?:man|woman)?|Chair(?:man|woman)?|Madam Chair)\s+", re.I)
EVENT = re.compile(
    r"(?P<motion>made an? (?P<kind>(?:amended )?substitute )?motion to (?P<what>[^.]*)|moved (?:to |that )(?P<what2>[^.]*))"
    r"|(?P<voice>voice vote)"
    r"|(?P<house>(?:(?P<hw>amended substitute|substitute|original) )?motion (?P<hr>carried|failed|passed) (?:by|with) a vote of)"
    r"|(?P<senate>The (?:(?P<sw>amended substitute|substitute|original) )?motion(?P<sto> to [^.]{0,250}?)? (?P<sr>carried|failed|passed)\b(?! by voice))",
    re.I)


def names(s):
    """"Reps Scott, Ehardt, and Garner" / "Senators Ruchti, Harris, and Anthon, Vice Chairman Bernt, and Chairman
    Guthrie" -> ["Scott", "Ehardt", "Garner"] ..."""
    s = s.replace("ROLL CALL VOTE:", " ")
    # ("Chairman Crane (13) Reps Scott, ...": a title starts another name even without a comma.)
    s = re.sub(r"(?<=[\w)])(?<!\band)(?<!Vice)\s+(?=(?:Reps?|Representatives?|Senators?|Vice Chair\w*|Chair\w*)\b)", ", ", s)
    s = TITLES.sub("", s)
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+", s)
    return [p.strip(" .:") for p in parts if p.strip(" .:") and p.strip(" .:").lower() != "none"]


def absent(t):
    out = []
    for m in re.finditer(r"((?:Reps?|Senators?|Vice Chair\w*|Chair\w*) [^.]*?) (?:was|were) (?:absent|excused)", t, re.I):
        out += [n for n in names(m.group(1)) if n not in out]
    return out


def house_vote(t):
    """The House's wording, from "... motion carried by a vote of ..." -> (ayes, nays, yes names, no names, absent) or
    None."""
    tally = re.search(r"vote of (\d+) AYES?,? (?:and )?(\d+) NAYS?", t)
    if not tally:
        return None
    side = r"(?:the )?(?:(?:amended )?substitute |original )?motion[:.]\s*(.*?)\.(?= |$)"
    yes = re.search(r"Voting (?:in favor|in support) of " + side, t)
    no = re.search(r"Voting in opposition (?:to|of) " + side, t)
    return (int(tally.group(1)), int(tally.group(2)), names(yes.group(1)) if yes else [], names(no.group(1)) if no else [],
            absent(t))


def senate_vote(t):
    """The Senate's wording, the sentences before its result -> (yes names, no names, absent) or None."""
    ys, ns = [], []
    for sent in re.split(r"(?<=\.) ", t):
        m = re.match(r"(.*?)\s+voted (aye|nay)\.?$", sent.strip(), re.I)
        if m:
            (ys if m.group(2).lower() == "aye" else ns).extend(names(re.sub(r"^.*?roll call vote(?: on [^.]*)?\.?\s*", "", m.group(1), flags=re.I)))
    return (ys, ns, absent(t)) if ys or ns else None


def _one_off(a, b):
    """Whether two words differ by one letter left out, added or changed."""
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def committee_votes(text, members, house=None, find=None):
    """A committee's minutes text and its members ({surname key: seat}) -> [(bill, day, ayes, nays, result,
    [[seat, code], ...] or None)] for the recorded votes on a bill's own question. A name not on the committee is looked
    up among the whole house's members (`house`, the same form), for a member sitting in for another, then by `find` (the
    converter's resolver for roll-call names: members who have left since, "H?Stone" when no seat is theirs now)."""
    out = []

    def seat_of(n):
        # "Crane (13)": two members share the surname; the district says which (members are keyed "crane13" too).
        k = re.sub(r"[^a-z0-9]", "", n.lower())
        hit = members.get(k) or (house or {}).get(k)
        if hit:
            return hit
        if re.search(r"\d", k):
            return None
        # A misspelling of a member's surname ("Binham" for Bingham): the one member of the committee it's one letter from.
        close = [m for m in members if not re.search(r"\d", m) and len(m) > 4 and _one_off(k, m)]
        if len(close) == 1:
            STATS["misspelled surnames read as the committee's member"] += 1
            return members[close[0]]
        return find(n) if find and re.fullmatch(r"[A-Z][A-Za-z' -]+", n) else None

    for day, lines in meetings(text):
        for bill, t in items(lines):
            motions, mine = [], []
            evs = list(EVENT.finditer(t))
            for e_i, ev in enumerate(evs):
                if ev.group("motion"):
                    what = ev.group("what") if ev.group("what") is not None else ev.group("what2") or ""
                    if re.search(r"\b(?:introduce|print|approve the minutes|adjourn|reconsider|confirm|appointment)\b", what, re.I):
                        continue
                    mbill = BILL.search(re.sub(r"\b(?:RS|HCR|SCR|HR|SR|HJM|SJM)\s?\d+", "", what))
                    side = "against" if AGAINST.search(what) and not re.search(r"do pass", what, re.I) else "for" if PRO.search(what) else None
                    open_ = sum(1 for x in motions if not x["voted"])
                    kind = "amsub" if re.search(r"amended substitute", ev.group(0), re.I) else \
                        "sub" if re.search(r"substitute", ev.group(0), re.I) else ("orig", "sub", "amsub")[min(open_, 2)]
                    # The bill the motion names, unless it's the minutes' slip, the item's digits in another order
                    # ("H 572" in the item H 752, "S 1239" in S 1293); a later item whose label the layout lost ("send
                    # S 1232aa to the floor" in the item H 764) is the motion's.
                    named = _num(mbill) if mbill else None
                    if bill and named and named != bill:
                        slip = sorted(re.sub(r"\D", "", named).lstrip("0")) == sorted(re.sub(r"\D", "", bill).lstrip("0"))
                        STATS["motions naming another bill than the item's (a slip: the item's)" if slip else
                              "motions naming another bill than the item's (the motion's)"] += 1
                        named = bill if slip else named
                    motions.append({"bill": named or bill, "side": side, "kind": kind,
                                    "what": what.lower(), "voted": False})
                    continue
                if ev.group("voice"):
                    pick = next((x for x in reversed(motions) if not x["voted"]), None)
                    if pick:
                        pick["voted"] = True
                        pick["carried"] = not re.search(r"fail\w*\W+(?:\w+\W+){0,2}$", t[max(0, ev.start() - 40):ev.start()], re.I)
                    continue
                prev_end = evs[e_i - 1].end() if e_i else 0
                nxt = evs[e_i + 1].start() if e_i + 1 < len(evs) else len(t)
                if ev.group("house"):
                    got = house_vote(t[ev.start():nxt])
                    which, carried = (ev.group("hw") or "").lower(), ev.group("hr").lower() != "failed"
                    if not got:
                        continue
                    ayes, nays, ys, ns, ab = got
                    tally = (ayes, nays)
                else:
                    got = senate_vote(t[prev_end:ev.start()])
                    if not got:
                        # (A result with no names before it: a voice vote worded "The motion carried.")
                        pick = next((x for x in reversed(motions) if not x["voted"]), None)
                        if pick:
                            pick["voted"] = True
                            pick["carried"] = ev.group("sr").lower() != "failed"
                        continue
                    which, carried = (ev.group("sw") or "").lower(), ev.group("sr").lower() != "failed"
                    ys, ns, ab = got
                    tally = None
                STATS["recorded votes"] += 1
                which = {"amended substitute": "amsub", "substitute": "sub", "original": "orig"}.get(which, "")
                to = (ev.group("sto") or "").strip().lower() if ev.group("senate") else ""
                pick = None
                if to:
                    pick = next((x for x in reversed(motions) if x["what"][:20] and to[3:].startswith(x["what"][:20])), None)
                if not pick and which:
                    pick = next((x for x in reversed(motions) if x["kind"] == which), None)
                if not pick:
                    pick = next((x for x in reversed(motions) if not x["voted"]), None)
                if not pick or not pick["bill"] or not pick["side"]:
                    STATS["recorded votes not on a bill's own question"] += 1
                    continue
                pick["voted"], pick["carried"] = True, carried
                if not carried and (pick["side"] == "against" or pick["kind"] != "orig"):
                    STATS["failed substitute motions, or motions against a bill (left out)"] += 1
                    continue
                seats = [seat_of(n) for n in ys + ns + ab]
                ok = bool(ys or ns) and all(seats) and len(set(seats)) == len(seats)
                if tally and ok and (len(ys), len(ns)) != tally:
                    ok = False
                if not tally and any("?" in x for x in seats if x):
                    ok = False  # (no tally to check a name the committee doesn't have against)
                if not ok and not tally:
                    STATS["Senate votes whose names don't all match a member (left out)"] += 1
                    continue
                ayes, nays = tally if tally else (len(ys), len(ns))
                listed = None
                if ok:
                    against = ys if pick["side"] == "against" else ns
                    listed = [[seat_of(n), "N"] for n in against] + [[seat_of(n), "A"] for n in ab]
                if pick["side"] == "against":
                    ayes, nays = nays, ayes
                result = "P" if pick["side"] == "for" and carried else "F"
                STATS["votes named" if listed is not None else "votes (tally only)"] += 1
                mine.append((pick, (pick["bill"], day, ayes, nays, result, listed)))
            for i, (m, vote) in enumerate(mine):
                if vote[4] == "F" and m["side"] == "for" and any(
                        x is not m and x["bill"] == m["bill"] and x["side"] == "for" and x.get("carried")
                        for x in motions[motions.index(m) + 1:]):
                    STATS["failed motions for a bill that a later motion for it carried (left out)"] += 1
                    continue
                out.append(vote)
    return out


if __name__ == "__main__":
    import json, sys
    # python3 -m states.id.minutes <minutes.txt> [members.json]: the votes found (for checking by hand).
    members = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else collections.defaultdict(lambda: "?")
    for v in committee_votes(open(sys.argv[1], encoding="utf-8").read(), members):
        print(v)
    print(dict(STATS))
