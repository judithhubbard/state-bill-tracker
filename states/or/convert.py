"""Oregon's bills (downloaded by states/or/fetch.py from the Legislature's OData API) in the shape build_data.py reads.
One regular session a year (the API's "2025R1"); House and Senate bills, and the joint resolutions (HJR/SJR) that
propose constitutional amendments or revisions. Those go to the voters, never the governor (Oregon Constitution,
Art. XVII); other resolutions and memorials are left out.

The history lines carry their house; the steps the site's rules use are put in the shared wording, the rest kept as
written. A committee's recommendation that sends a bill on ("Do pass and be referred to Ways and Means") is a referral
to that committee. Floor votes (MeasureVotes) belong to a history action, so their house is certain; committee votes
(CommitteeVotes) are by member too. The package is named "or", a Python keyword, so it's loaded with importlib.
"""
import glob, importlib, json, os, re
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
from states.undated import settle
from states import letters as L
from states import special as SP
from states import floorcal

P = importlib.import_module("states.or.profile")

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = datetime.now(ZoneInfo(P.TIMEZONE)).year
VOTE_CODE = {"Nay": "N", "Excused": "E", "Absent": "A", "Excused for Business of the House": "E"}


def folder(session):
    return os.path.join(P.DATA, P.session_key(session))


def sessions():
    return sorted(int(os.path.basename(f)[:4]) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4 + "R1"))
                  if os.path.exists(os.path.join(f, "Measures.json")))


def specials(session):
    """The year's special sessions downloaded (fetch.py's special_sessions()): the API's "2025S1"."""
    codes = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(P.DATA, f"{int(session)}S[1-9]", "Measures.json")))
    return [SP.Special(session, int(c[-1]), c) for c in codes]


def table(session, name):
    try:
        return json.load(open(os.path.join(folder(session), f"{name}.json")))
    except (OSError, ValueError):
        return []


def is_amendment(m):
    """A joint resolution proposing a constitutional amendment or revision ("Proposing an amendment to the Oregon
    Constitution relating to fees.")."""
    return m.get("MeasurePrefix") in ("HJR", "SJR") and bool(
        re.match(r"proposing\s+(?:an?\s+)?(?:amendments?|revision)\b", text(m.get("RelatingTo")), re.I))


def wanted(m):
    return m.get("MeasurePrefix") in ("HB", "SB") or is_amendment(m)


def amendment_title(relating):
    """ "Proposing amendment to Oregon Constitution relating to a state property tax." -> "Constitutional amendment: a
    state property tax"; "... to exclude partial exemptions ..." -> "Constitutional amendment to exclude ..." """
    t = text(relating).rstrip(".")
    kind = "Constitutional revision" if re.match(r"proposing\s+revision", t, re.I) else "Constitutional amendment"
    t = re.sub(r"^proposing\s+(?:an?\s+)?(?:amendments?|revision)\s+(?:of|to)\s+(?:the\s+)?Oregon\s+Constitution\s*", "", t, flags=re.I)
    if re.match(r"relating to\s", t, re.I):
        t = re.sub(r"^relating to\s+", "", t, flags=re.I)
        return f"{kind}: {t}"
    return f"{kind} {t}".strip()


def stock(t):
    """An amendment's text without the wording every one shares, which made unrelated amendments look alike."""
    t = re.sub(r"^Constitutional (?:amendment|revision):?\s*", "", t)
    t = re.sub(r"(?:Proposes|Amends) (?:an )?(?:amendments?|revision) (?:to|of) the Oregon Constitution(?: to)?|Amends the Oregon Constitution(?: to)?|"
               r"Refers the proposed (?:amendments?|revision) to the (?:people|voters)[^.]*\.", " ", t, flags=re.I)
    return text(t)


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def titled(relating):
    """ "Relating to firearms; declaring an emergency." -> "Firearms" """
    t = re.sub(r"^relating to\s+", "", text(relating), flags=re.I)
    t = re.sub(r";\s*(?:and\s+)?(?:declaring an emergency|prescribing an effective date|providing for (?:criminal )?sentences?.*|"
               r"amending ORS.*|creating new provisions.*|repealing ORS.*|and declaring an emergency).*$", "", t, flags=re.I)
    t = t.rstrip(".;, ")
    return t[:1].upper() + t[1:]


def digest(summary):
    """The measure summary's plain-language digest, without its readability score."""
    s = text(re.sub(r"<[^>]+>", " ", summary or ""))  # <b>...</b> marks what an amendment added
    s = re.sub(r"\s+([.,;:])", r"\1", s)
    s = re.sub(r"^Digest:\s*", "", s)
    s = re.sub(r"\s*\(Flesch Readability Score:[^)]*\)\.?", "", s)
    return s


def committees(session):
    """Name as the history writes it ("Judiciary", "Ways and Means") and code -> (house "H"/"S"/"J", name, code)."""
    out = {}
    for c in table(session, "Committees"):
        h, name, code = c.get("HouseOfAction"), text(c.get("CommitteeName")), c.get("CommitteeCode")
        out[code] = (h, name, code)
        out.setdefault((h, name.lower()), (h, name, code))
    return out


def find_committee(name, house, comms):
    # "Ways and Means by prior reference"; "Education, then Ways and Means" (the first now, the second after it).
    name = re.sub(r"\s+(?:by order of|by prior reference|with subsequent|and then).*$|,\s*then\s.*$", "", name.strip().rstrip("."), flags=re.I)
    name = re.sub(r"^the\s+", "", name, flags=re.I)
    for h in (house, "J"):
        if (h, name.lower()) in comms:
            return comms[(h, name.lower())]
    return None


def decode(line, house, comms):
    t = text(line)
    m = re.search(r"\b(?:be |and be |subsequent )?referred to ([^.;]+?)(?:\s+by order of[^.]*)?\.?\s*(?:\(Printed [^)]*\))?\.?$", t, re.I)
    if m and not re.search(r"Speaker's desk|President's desk", m.group(1), re.I):
        hit = find_committee(m.group(1), house, comms)
        if hit:
            return f"REFERRED TO {hit[1].upper()}", hit
    # Resolutions: "Recommendation: Be adopted." / "Do adopt"; "Final reading. Carried by X. Adopted."
    if re.match(r"(?:Recommendation:\s*)?(?:Do pass|Without recommendation|Be adopted|Do adopt)", t, re.I):
        return "REPORTED", None
    if re.match(r"Second reading", t, re.I):
        return "PLACED ON FLOOR", None
    # "Passed." alone follows motions made after the third reading ("Motion to refer to Rules failed."); consent-calendar
    # bills pass in one line.
    if re.search(r"\b(?:Third reading|third time)\b.*\bPassed\.?$", t, re.I) or re.fullmatch(r"Passed\.?", t) or \
            re.search(r"concurred in (?:House|Senate) amendments and repassed", t, re.I) or \
            re.search(r"\b(?:Third|Final) reading\b.*\bAdopted\.?$|^(?:Rules suspended\.\s*)?Read\..*\bAdopted\.?$|^Adopted\.?$", t, re.I) or \
            re.search(r"concurred in (?:House|Senate) amendments and readopted", t, re.I):
        return f"PASSED {HOUSE[house].upper()}", None
    if re.search(r"\b(?:Third|Final) reading\b.*\bFailed\.?$", t, re.I):
        return "FAILED", None
    if re.match(r"(?:Speaker|President) signed", t, re.I):
        return "ENROLLED", None
    # (Not "Chapter 65, (2026 Laws): Effective date ...", the chapter's own line days later: it was read as a second
    # signing and its day shown as the law's, HB 4137 of 2026, 2026-12-06. The stage reads ChapterNumber.)
    if re.match(r"Governor signed|Filed (?:with Secretary of State )?without Governor's signature", t, re.I):
        return "SIGNED", None
    if re.match(r"Governor vetoed|Vetoed by Governor", t, re.I):
        return "VETOED", None
    return t, None


# ---- The same bill in earlier sessions. Bills come back under new numbers each year and the data doesn't link them, so:
# an earlier bill with the same short title whose digest shares at least 60% of its words (40% with the same chief
# sponsor). Up to two years back. Broad titles ("Elections") need the digest to agree.
_EARLIER = {}
_SKIP = {"the", "and", "that", "with", "for", "under", "this", "certain", "act", "takes", "effect", "declares", "emergency",
         "bill", "requires", "allows", "directs", "makes"}


def _session(session):
    if session not in _EARLIER:
        chief = {}
        for s in table(session, "MeasureSponsors"):
            if s.get("SponsorLevel") == "Chief" and s.get("LegislatoreCode"):
                chief.setdefault((s["MeasurePrefix"], s["MeasureNumber"]), s["LegislatoreCode"])
        out = {}
        for m in table(session, "Measures"):
            if not wanted(m):
                continue
            words = set(re.findall(r"[a-z0-9]{3,}", digest(m.get("MeasureSummary")).lower())) - _SKIP
            short = amendment_title(m.get("RelatingTo")) if is_amendment(m) else titled(m.get("RelatingTo"))
            out[f"{m['MeasurePrefix']}{m['MeasureNumber']}"] = (short.upper(), words,
                                                                 chief.get((m["MeasurePrefix"], m["MeasureNumber"])))
        _EARLIER[session] = out
    return _EARLIER[session]


def earlier(session, bill):
    out = set()
    me = _session(session).get(bill)
    if not me or len(me[1]) < 5:
        return out
    for y in (session - 1, session - 2):
        if not os.path.exists(os.path.join(folder(y), "Measures.json")):
            continue
        best = None
        for other, (title, words, who) in _session(y).items():
            if title != me[0]:
                continue
            j = len(me[1] & words) / max(1, len(me[1] | words))
            if j >= 0.6 or (j >= 0.4 and who and who == me[2]):
                if not best or j > best[0]:
                    best = (j, other)
        if best:
            out.add((y, best[1]))
    return out


# What OCR adds to these letters: specks in the margin read as marks at a line's start (". HB 2079 ...", "- . such as").
_SPECKS = re.compile(r"(?m)^[ \t]*[-.,‘’'`·•~_|]{1,3}(?:[ \t]+[-.,‘’'`·•~_|]{1,3})*[ \t]+(?=\S)")
_BILL_WORD = {"HB": "House Bill", "SB": "Senate Bill", "HJR": "House Joint Resolution", "SJR": "Senate Joint Resolution"}


def _letters(raw):
    """A compilation of letters (pages separated by "\f") -> [(the letter's head, its pages)]: a page with a salutation
    ("Dear Secretary Griffin-Valade:") starts a letter, and the pages after it, until the next, are its own. The head is
    the page down to the salutation and the first lines after it, where the bill is named ("Re: House Bill 2079" (OCR
    sometimes drops the colon or reads the "Re" line badly), "I am returning Enrolled House Bill 2079")."""
    out = []
    for page in raw.split("\f"):
        lines = page.split("\n")
        dear = next((i for i, x in enumerate(lines[:45]) if re.match(r"\s*Dear\b", x)), None)
        if dear is not None or not out:
            out.append(["\n".join(lines[:(dear or 0) + 6]), [page]])
        else:
            out[-1][1].append(page)
    return out


def tidy(paras):
    """What OCR leaves in these letters after states/letters.py: a bullet read as "e" ("e More families ..."), a contraction
    split ("They’ ve"), and a sentence split at a page break or gap (a paragraph ending in a comma)."""
    out = []
    for t in paras:
        t = re.sub(r"^[eo«©]\s+(?=[A-Z])", "• ", t)
        t = re.sub(r"(?<=\w)([’'])\s(?=(?:s|t|ve|re|ll|d|m)\b)", r"\1", t)
        if out and out[-1].endswith(","):
            out[-1] += " " + t
        else:
            out.append(t)
    return out


def veto_message(session, p, stage, day, kind=None):
    """The governor's veto letter -> the record's vetoMemo {year, signer, text, ocr, url(, kind)}, or None: from
    vetoes/<SB302>.json (fetch.py's OCR of the letter), or the session's compilation (vetoes/_letters.json), the letter
    whose "Re:" line names the bill ("Re: House Bill 2079")."""
    if stage != 6 and kind != "line-item":  # (the compilation also holds letters sent with signed bills)
        return None
    vdir = os.path.join(folder(session), "vetoes")
    got = None
    try:
        got = json.load(open(os.path.join(vdir, f"{p}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        try:
            whole = json.load(open(os.path.join(vdir, "_letters.json"), encoding="utf-8"))
        except (OSError, ValueError):
            return None
        m = re.fullmatch(r"([A-Z]+)(\d+)", p)
        name = re.compile(rf"\b{_BILL_WORD.get(m.group(1), m.group(1))}\s+{m.group(2)}\b", re.I)
        pages = next((pg for head, pg in _letters(whole.get("raw") or "") if name.search(head)), None)
        if pages:
            got = dict(whole, raw="\f".join(pages))
    if not got or not got.get("raw"):
        return None
    day = day or f"{session}-08-01"
    gov = P.governor_on(day)
    # (The salutation, where OCR ran the "Re" line into it: "Re House Bill 2079 Dear Secretary Griffin-Valade:".)
    text_ = L.cut(tidy(L.ocr_letter(_SPECKS.sub("", got["raw"]), gov, start=r"\bDear [^,:]{2,60}[,:]$")))
    if len(text_) < 100:
        return None
    out = {"year": int(day[:4]), "signer": gov, "text": text_, "ocr": bool(got.get("ocr")), "url": got["url"]}
    if kind:
        out["kind"] = kind
    return out


def load_session(session):
    """A year's bills, its special sessions' with them (states/special.py)."""
    return SP.together(_load_session, session, specials(session), _PARTIES)


def _load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    live = session >= CURRENT
    comms = committees(session)
    measures = [m for m in table(session, "Measures") if wanted(m)]
    hist, votes, cvotes, spons = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for h in table(session, "MeasureHistoryActions"):
        hist[(h["MeasurePrefix"], h["MeasureNumber"])].append(h)
    for v in table(session, "MeasureVotes"):
        votes[v.get("MeasureHistoryId")].append(v)
    for v in table(session, "CommitteeVotes"):
        cvotes[(v["MeasurePrefix"], v["MeasureNumber"])].append(v)
    for s in table(session, "MeasureSponsors"):
        spons[(s["MeasurePrefix"], s["MeasureNumber"])].append(s)
    legs = {l["LegislatorCode"]: l for l in table(session, "Legislators")}
    # Members who left or changed houses mid-session ("Rep Neron" became "Sen Neron Misslin") are only in other years'
    # lists: their names from there.
    others = {l["LegislatorCode"]: l for y in sessions() if y != session for l in table(y, "Legislators")}
    seat_of = seats(session)
    stamp = os.path.getmtime(os.path.join(folder(session), "Measures.json"))
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    def member(code):
        return seat_of.get(code) or f"{'S' if code.startswith('Sen') else 'H'}?{code.split(' ', 1)[-1]}"

    def person(code):
        l = legs.get(code) or others.get(code)
        return f"{l['FirstName']} {l['LastName']}" if l else code.split(" ", 1)[-1]

    recs, index = [], {}
    for m in sorted(measures, key=lambda m: (m["MeasurePrefix"], m["MeasureNumber"])):
        p = f"{m['MeasurePrefix']}{m['MeasureNumber']}"
        origin = p[0]
        rows = sorted(hist[(m["MeasurePrefix"], m["MeasureNumber"])], key=lambda h: (h.get("ActionDate") or "", h.get("MeasureHistoryId") or 0))
        steps, refs, house = [], [], origin
        for h in rows:
            hh = h.get("Chamber") if h.get("Chamber") in HOUSE else house
            t, hit = decode(h.get("ActionText"), hh, comms)
            if hit:
                refs.append((hh if hit[0] == "J" else hit[0] if hit[0] in HOUSE else hh, hit[1], hit[2]))
            steps.append(((h.get("ActionDate") or "")[:10], hh, t, text(h.get("ActionText")), h.get("MeasureHistoryId")))
            house = hh
        texts = [s[2] for s in steps]
        passed = {s[1] for s in steps if s[2].startswith("PASSED")}
        amend = is_amendment(m)
        if amend:
            # Never to the governor: passing both houses (and being filed with the Secretary of State) sends it to the
            # voters, which is stage 3 here.
            stage = 3 if "ENROLLED" in texts or {"S", "H"} <= passed or any(re.match(r"Filed with Secretary of State", s[3], re.I) for s in steps) \
                else 2 if passed else None
        elif "SIGNED" in texts or m.get("ChapterNumber"):
            stage = 5
        elif "VETOED" in texts or m.get("Vetoed"):
            stage = 6
        elif "ENROLLED" in texts:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, committee = origin, "desk", None
        for dd, hh, t, a, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, committee = hh, "committee", t[len("REFERRED TO "):]
            elif t in ("PLACED ON FLOOR",):
                where_h, place, committee = hh, "floor", None
            elif t == "REPORTED" and place == "committee":
                place, committee = "floor", None
            elif t.startswith("PASSED"):
                place, committee = "desk", None
                where_h = "S" if hh == "H" else "H"
        if stage is None:
            stage = 1 if place == "floor" else 0
        proper = {c[1].upper(): c[1] for c in comms.values() if isinstance(c, tuple)}
        committee = proper.get(committee, committee.title() if committee else None)
        last_pass = max(((s[0], s[1]) for s in steps if s[2].startswith("PASSED")), default=None)
        passed_in = HOUSE[last_pass[1]] if stage == 2 and last_pass else None
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the second house amended it after the
        # first passed it (its committee's "Do pass with amendments to the A-Eng. bill. (Printed B-Eng.)", HB 4023 of 2024)
        # and passed it, and the first hasn't "concurred in Senate amendments and repassed bill" (then the presiding
        # officers sign it: stage 3): "differ" is the second house; "conf", "refused to concur", conferees or a conference
        # committee's report since ("House refused to concur in Senate amendments.", HB 2870 of 2023).
        differ, in_conf = None, False
        if stage == 2 and not amend and passed >= {"S", "H"}:
            mark, change = None, None
            for i, s_ in enumerate(steps):
                if not s_[2].startswith("PASSED"):
                    continue
                if re.search(r"concurred in (?:House|Senate) amendments", s_[3], re.I):
                    change = None
                elif mark is not None and s_[1] != steps[mark][1] and any(
                        x[1] == s_[1] and re.search(r"with amendments|amendments? .*\badopted\b", x[3], re.I) for x in steps[mark + 1:i]):
                    change = (i, s_[1])
                mark = i
            if change:
                differ = change[1]
                passed_in = HOUSE[differ]
                in_conf = any(re.search(r"refused to concur|conferees|Conference Committee", x[3], re.I) for x in steps[change[0] + 1:])
        # The Joint Committee on Ways and Means named behind a policy committee ("Referred to Education with subsequent
        # referral to Ways and Means.", "Referred to Health Care, then Ways and Means."; the presiding officer's referral,
        # states/or/NOTES.md "The money step"), in each house: [house, "Ways and Means", day named, reached it, still named]
        # (a referral "rescinded by order of the Speaker" or in a committee's recommendation no longer counts), as Florida's
        # and Hawaii's rec["moneyRef"]; and the Ways and Means subcommittee a bill was last assigned to ("Assigned to
        # Subcommittee On Education."), [name, day] (states/or/money.py).
        named, wm_sub = {}, None
        for dd, hh, t, a, _ in steps:
            if hh not in named and re.match(r"Referred to .+(?:with subsequent referral to|,\s*then) Ways and Means\b", a, re.I):
                named[hh] = [dd, False, True]
            # (The Senate's line names no committee: "Subsequent referral rescinded by order of the President.")
            elif hh in named and re.search(r"referral to Ways and Means (?:be |was )?rescinded|^Subsequent referral rescinded", a, re.I):
                named[hh][2] = False
            elif hh in named and t == "REFERRED TO WAYS AND MEANS":
                named[hh][1] = True
            m_ = re.match(r"Assigned to Subcommittee On (.+?)\.?$", a, re.I)
            if m_:
                wm_sub = [m_.group(1), dd]
        money_ref = [[h_, "Ways and Means", d_, got, still and not got] for h_, (d_, got, still) in named.items()]
        comm_list = sorted({f"{h} · {n}" for h, n, _ in refs})
        codes = {c for _, _, c in refs}
        title = (amendment_title(m.get("RelatingTo")) if amend else titled(m.get("RelatingTo"))) or text(m.get("CatchLine"))
        about = digest(m.get("MeasureSummary")) or text(m.get("CatchLine"))
        topics = [k for k, (label, cset, _, _) in P.TOPICS.items()
                  if codes & cset or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title + " " + about[:400]))]
        if amend:
            topics = ["const"] + [k for k in topics if k != "const"]
        own = [(h, n) for h, n, _ in refs if h == origin]
        first_comms = []
        if own:
            k0 = next(i for i, s in enumerate(steps) if s[2].startswith("REFERRED TO"))
            left = any(s[2] in ("REPORTED", "PLACED ON FLOOR") or s[2].startswith("PASSED") for s in steps[k0 + 1:])
            first_comms.append((origin, own[0][1], left))
        fate = "passed" if "REPORTED" in texts else "none"
        sp = sorted(spons[(m["MeasurePrefix"], m["MeasureNumber"])], key=lambda s: (s.get("SponsorLevel") != "Chief", int(s.get("PrintOrder") or 0)))
        names = []
        for s in sp:
            if s.get("LegislatoreCode"):
                n = person(s["LegislatoreCode"])
                l = legs.get(s["LegislatoreCode"])
                if l and (l.get("Party") or "")[:1] in ("D", "R"):
                    _PARTIES.setdefault(session, {})[(l["Chamber"], n)] = l["Party"][:1]
            elif s.get("CommitteeCode") and s["CommitteeCode"] in comms:
                c = comms[s["CommitteeCode"]]
                n = f"{ {'H': 'House', 'S': 'Senate', 'J': 'Joint'}.get(c[0], '')} {c[1]} Committee".strip()
            else:
                continue
            if n not in names:
                names.append(n)
        # Bills filed before the session "by order of the President" name who asked for them instead ("at the request of
        # Senate Interim Committee on Rules ...", an agency, the governor).
        if not names and m.get("AtTheRequestOf"):
            names = [re.sub(r"^\(?at the request of\s+", "", text(m["AtTheRequestOf"]), flags=re.I).rstrip(")")]
        sponsor = names[0] if names else "—"
        chief = next((legs.get(s.get("LegislatoreCode")) for s in sp if s.get("LegislatoreCode") in legs), None)
        if stage == 0 and committee:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {passed_in}", 3: "Goes to the voters" if amend else "Passed both houses", 4: "On the governor's desk",
                    5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = steps[-1][3] if steps else "Introduced"

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2], s[3]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        out_votes = []
        for dd, hh, t, a, hid in steps:
            vs = votes.get(hid)
            if vs and t.startswith("PASSED") or (vs and t in ("FAILED",)):
                yes = sum(1 for v in vs if v.get("Vote") == "Aye")
                no = sum(1 for v in vs if v.get("Vote") == "Nay")
                out_votes.append([hh, "F", None, dd, yes, no, [[member(v["VoteName"]), VOTE_CODE.get(v.get("Vote"), "A")] for v in vs if v.get("Vote") != "Aye"]])
        by_report = defaultdict(list)
        for v in cvotes[(m["MeasurePrefix"], m["MeasureNumber"])]:
            by_report[(v.get("CommitteeReportId"), v.get("CommitteeCode"), (v.get("MeetingDate") or "")[:10])].append(v)
        for (_, code, dd), vs in sorted(by_report.items(), key=lambda kv: kv[0][2]):
            c = comms.get(code, ("", code, code))
            hh = c[0] if c[0] in HOUSE else origin
            yes = sum(1 for v in vs if v.get("Meaning") == "Aye")
            no = sum(1 for v in vs if v.get("Meaning") == "Nay")
            out_votes.append([hh, "C", c[1], dd, yes, no, [[member(v["VoteName"]), VOTE_CODE.get(v.get("Meaning"), "A")] for v in vs if v.get("Meaning") != "Aye"]])
        out_votes.sort(key=lambda v: v[3])
        action_dates = [s[0] for s in steps if s[0]]
        chapter = m.get("ChapterNumber")
        ver = {"p": p, "sponsor": sponsor, "district": int((chief or {}).get("DistrictNumber") or 0) if chief and person(chief["LegislatorCode"]) == sponsor else 0,
               "cosponsors": names[1:], "primes": 1, "cosp": len(names[1:]), "statusDesc": desc,
               "committee": committee if place == "committee" and stage in (0, 2) else None,
               "actions": [[s[0], s[2]] for s in steps]}
        if SP.is_special(session):
            ver["link"] = f"https://olis.oregonlegislature.gov/liz/{session.code}/Measures/Overview/{p}"
        rec = {
            "nums": [p], "base": [p], "prev": set() if SP.is_special(session) else earlier(session, p),
            # The official short title ("Elections") is often broad; the catch line says what the bill does in a sentence.
            "title": title, "summary": text(m.get("CatchLine")), "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bbudget\b|appropriations", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": passed_in, "differ": differ, "conf": in_conf,
            "chapter": int(re.sub(r"\D", "", str(chapter)) or 0) if chapter and stage == 5 else None,
            "veto": None, "memo": "",
            "vetoMemo": veto_message(session, p, stage, dates(lambda h, t, a: t in ("VETOED", "SIGNED") or re.match(r"Governor", a)),
                                     "line-item" if stage == 5 and any(re.search(r"line-item veto", s[3], re.I) for s in steps) else None),
            "simText": stock(f"{title}. {about}") if amend else f"{title}. {about}",
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(names[1:]),
            "keyDates": [
                dates(lambda h, t, a: t in ("REPORTED", "PLACED ON FLOOR") and h == origin, "first"),
                dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                "",
                "",
                dates(lambda h, t, a: t == "SIGNED") or (dates(lambda h, t, a: bool(re.match(r"Chapter \d+", a))) if stage == 5 else ""),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": out_votes, "firstComms": first_comms, "vers": [ver],
            **({"moneyRef": money_ref} if money_ref else {}), **({"wmSub": wm_sub} if wm_sub else {}),
        }
        index[p] = len(recs)
        recs.append(rec)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    if not SP.is_special(session):
        recs, index = twins(session, recs, index, measures)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-12-02; states/twins.py's same_words(), states/or/NOTES.md).
# Committees and members file the same Legislative Counsel draft in both houses before the session (the Senate's
# "by order of the President", the House's "pursuant to House Rule 12.00"), and the API names no companion. A pair is
# one House and one Senate measure of one kind whose texts as introduced are the same in full (states/or/twintext.py's
# hash, read for the possible twins: relating clause, catch line and summary as they stand now the same, only the two,
# placeholder "study" bills left out), the only two with it, introduced within 60 days, and both still alike now (the
# possible-twin key: a bill amended since, its summary the amended version's, no longer pairs). Summaries alone aren't
# enough: they leave out amounts (HB 2728 / SB 555 of 2023, $8,000,000 and $10,000,000).


def twins(session, recs, index, measures):
    from states import twins as TW
    T = importlib.import_module("states.or.twintext")
    hashes = T.load(session)
    keys = {f"{m['MeasurePrefix']}{m['MeasureNumber']}": T.key(m) for m in measures}
    texts = {p: (hashes.get(p) or {}).get("full") for p in keys if keys[p]}
    return TW.same_words("or", session, recs, index, texts, check=lambda h, s: keys.get(h) == keys.get(s))


def testimony_codes(session):
    """Committee name as agendas() writes it ("House Judiciary") -> code ("HJUD"): the written testimony form's address,
    olis.oregonlegislature.gov/liz/<session>R1/Testimony/<code> (profile.js's testify)."""
    out = {}
    for c in [c for sp in specials(session) for c in table(sp, "Committees")] + table(session, "Committees"):
        name = f"{ {'H': 'House', 'S': 'Senate', 'J': 'Joint'}.get(c.get('HouseOfAction'), '')} {text(c.get('CommitteeName'))}".strip()
        if c.get("CommitteeCode"):
            out[name] = c["CommitteeCode"]
    return out


def agendas(session):
    """_agendas(), and the year's special sessions' bills' under their own numbers ("HBXA3991")."""
    out = _agendas(session)
    for sp in specials(session):
        out.update({SP.number(b, sp.k): v for b, v in _agendas(sp).items()})
    return out


def _agendas(session):
    """Bills on committee agendas from today on: bill -> [["House Judiciary", "2026-02-03T13:00:00"], ...], and floor
    calendars (states/floorcal.py)."""
    comms = committees(session)
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    out = {}
    for a in table(session, "CommitteeAgendaItems"):
        if not a.get("MeasurePrefix") in ("HB", "SB", "HJR", "SJR") or (a.get("MeetingDate") or "") < today:
            continue
        c = comms.get(a.get("CommitteCode"), ("", a.get("CommitteCode"), ""))
        name = f"{ {'H': 'House', 'S': 'Senate', 'J': 'Joint'}.get(c[0], '')} {c[1]}".strip()
        entry = [name, a["MeetingDate"]]
        b = f"{a['MeasurePrefix']}{a['MeasureNumber']}"
        if entry not in out.setdefault(b, []):
            out[b].append(entry)
    # Floor calendars (FloorSessionAgendaItems: each house's order of business for a day, from today on): bills on third
    # reading are set for a vote that day; "Possible Consideration Of ... Amendments" (concurrence) may or may not come
    # up: "listed". First and second readings aren't votes. (Times aren't given: the day only.)
    for a in table(session, "FloorSessionAgendaItems"):
        order = a.get("OrderOfBusiness") or ""
        day = (a.get("ScheduleDate") or "")[:10]
        if a.get("MeasurePrefix") not in ("HB", "SB", "HJR", "SJR") or day < floorcal.since(P.TIMEZONE) or a.get("Chamber") not in HOUSE:
            continue
        if re.match(r"Third Reading|Special Orders? Of Business", order, re.I):
            listed = False
        elif re.match(r"Possible Consideration Of (?:House|Senate) Amendments", order, re.I):
            listed = True
        else:
            continue
        floorcal.add(out, f"{a['MeasurePrefix']}{a['MeasureNumber']}", floorcal.entry(HOUSE[a["Chamber"]], f"{day}T00:00:00", listed))
    return out


_PARTIES = {}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def seats(session):
    """Legislator code ("Rep Andersen") -> seat id ("H:19"), from data/or/contacts_<session>.json (states/or/contacts.py),
    else from that session's legislator table."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if os.path.exists(path):
        return {p["id"]: sid for sid, p in json.load(open(path))["people"].items() if p.get("id")}
    return {l["LegislatorCode"]: f"{l['Chamber']}:{int(l['DistrictNumber'])}" for l in table(session, "Legislators")
            if str(l.get("DistrictNumber", "")).isdigit()}


def videos(session):
    """Recordings of the committee meetings that heard a bill, from videos.json (states/or/videos.py: each meeting's OLIS
    page links its recording, liz/mediaplayer/?clientID=...&eventID=...): bill -> [["2025-03-25", "House Commerce and
    Consumer Protection", "https://olis.oregonlegislature.gov/liz/mediaplayer/?clientID=4879615486&eventID=2025031340"],
    ...]. A bill's meetings are its CommitteeAgendaItems rows whose Action says it was heard ("Heard", "Heard and
    Reported Out ..."; not "Not Heard")."""
    try:
        have = json.load(open(os.path.join(folder(session), "videos.json")))
    except (OSError, ValueError):
        return {}
    comms = committees(session)
    out = {}
    for a in table(session, "CommitteeAgendaItems"):
        when, code = a.get("MeetingDate") or "", a.get("CommitteCode")
        if a.get("MeasurePrefix") not in ("HB", "SB", "HJR", "SJR") or not (a.get("Action") or "").startswith("Heard") \
                or not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", when):
            continue
        url = have.get(f"{code}/{when[:10]}-{when[11:13]}-{when[14:16]}")
        if not url:
            continue
        c = comms.get(code, ("", code, ""))
        name = f"{ {'H': 'House', 'S': 'Senate', 'J': 'Joint'}.get(c[0], '')} {c[1]}".strip()
        e = [when[:10], name, url]
        b = f"{a['MeasurePrefix']}{a['MeasureNumber']}"
        if e not in out.setdefault(b, []):
            out[b].append(e)
    return {k: sorted(v) for k, v in out.items()}
