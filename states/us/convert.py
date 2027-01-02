"""Congress's bills (downloaded by states/us/fetch.py from GovInfo's BILLSTATUS bulk data) in the shape build_data.py
reads: House and Senate bills (HR, S) and joint resolutions (HJRES, SJRES) of each two-year Congress, one record each.
Joint resolutions proposing an amendment to the Constitution of the United States are tagged "const"; other joint
resolutions (continuing appropriations, disapprovals of agency rules under the Congressional Review Act, ...) go to
the President like bills. Simple and concurrent resolutions (H.Res., S.Con.Res. ...) aren't downloaded. Companion
bills (the same bill introduced in each house, marked "Identical bill" by the Congressional Research Service) are one
record with both numbers, as New York's identical bills are (pair_identical()).

Each bill's actions come three times over: the House's own lines (sourceSystem "House floor actions" / "House committee
actions", with codes like H11100 and times), the Senate's (no codes), and the Library of Congress's summary lines (codes
1000 introduced in the House, 10000 in the Senate, 5000/14000 reported, 5500/14500 committee discharged, 8000 passed the
House, 9000 failed in the House, 17000 passed the Senate, 18000 failed there, 19500/20500 resolving differences, 21000/
23000 conference report agreed to, 28000 presented to the President, 31000 vetoed, 33000/35000 failed over a veto,
36000 became law), which repeat a House or Senate line with a prefix ("Passed/agreed to in House: On motion to suspend
the rules and pass the bill, as amended Agreed to by voice vote."). The history shows each line once (the Library's
wording where it names the house), and the Library's codes decide the milestones.

How a bill moves: introduced and referred to one or more committees (the House often refers a bill to several, "and
in addition to"); a committee marks it up and reports it, or is discharged (often to let a bill pass under suspension);
it goes on a calendar (the House's Union or House Calendar, the Senate's Legislative Calendar). The House passes most
bills "under suspension of the rules" (40 minutes of debate, no amendments, two-thirds of those voting), the rest
under a rule from the Rules Committee. The Senate passes most bills by unanimous consent; others need cloture (60
votes) to end debate. When the second house passes a bill "with an amendment", the first has to agree, or agree with a
further amendment, or go to conference; when both houses have agreed to the same text it's enrolled and presented to
the President, who has 10 days (Sundays excepted) to sign or veto it; a bill not returned becomes law without the
signature, unless Congress has adjourned, which makes it a pocket veto. Overriding a veto takes two-thirds of each
house. A bill can also pass as part of another ("Senate incorporated this measure in H.R. 2670 as an amendment").

Floor votes are the roll calls on the bill's own questions (own_vote()): passage, suspension, agreeing to the other
house's amendment, conference reports, overrides, and the Senate's cloture votes and motions to proceed; member by
member from the House Clerk's and the Senate's XML where fetch.py has read them (data/us/<congress>/votes/), else the
tally from the action's wording. Committee votes are tallies from the House committees' markup lines ("Ordered to be
Reported (Amended) by the Yeas and Nays: 29 - 20."), no names.

"What it does" is the Congressional Research Service's latest summary (in the BILLSTATUS file), labelled with the
version it describes; a Congressional Review Act resolution the CRS hasn't summarized yet gets the site's own line on
what such resolutions do (CRA_LINE), labelled as the site's.
"""
import glob, html, io, json, os, re, unicodedata, xml.etree.ElementTree as ET, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from states.us import committee_reports as CR
from states.us import profile as P
from states.undated import settle
from states import twins as TW

# The 117th Congress (2021-22) onward, to the current one (the 120th from January 3, 2027). The 117th is older than the
# shared window's 2023 (states/window.py) but was kept from the start, as California's and Illinois's 2021 are: it gives
# the 118th its earlier versions and the statistics a second finished Congress.
# (A Congress runs to January 3 at noon: on January 1, 2027 the 119th was taken for over, and four members who had left it
# were listed again, its committees gone.)
CONGRESSES = list(range(117, P.congress_of(P.session_of((date.today() - timedelta(days=2)).year)) + 1))
TYPES = ("hr", "s", "hjres", "sjres")
HOUSE = {"S": "Senate", "H": "House"}
OTHER = {"S": "H", "H": "S"}
PREFIX = {"HR": "HR", "S": "S", "HJRES": "HJRES", "SJRES": "SJRES"}
_CACHE, _PARTIES, _MEMBERS = {}, {}, {}
STATS = defaultdict(Counter)  # (each Congress's committee reports' roll calls read: load_session() prints them)


def folder(congress):
    return os.path.join(P.DATA, str(congress))


def sessions():
    # A new Congress from its first House or Senate bill, read from the sitemap before its first zips (fetch.py).
    return sorted(P.session_of_congress(c) for c in CONGRESSES
                  if glob.glob(os.path.join(folder(c), "BILLSTATUS-*-hr.zip"))
                  or glob.glob(os.path.join(folder(c), "updates", f"BILLSTATUS-{c}hr*.xml"))
                  or glob.glob(os.path.join(folder(c), "updates", f"BILLSTATUS-{c}s[0-9]*.xml")))


def text(x):
    return re.sub(r"\s+", " ", html.unescape(x or "")).strip()


# ---- reading the files --------------------------------------------------------------------------------------------

def bill_files(congress):
    """{"BILLSTATUS-118hr815.xml": (zip path or None, file path or name)}: the zips' files, with fetch.py's newer copies
    (updates/) in their place."""
    out = {}
    for t in TYPES:
        path = os.path.join(folder(congress), f"BILLSTATUS-{congress}-{t}.zip")
        if not os.path.exists(path):
            continue
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith(".xml"):
                    out[n] = (path, n)
    for p in glob.glob(os.path.join(folder(congress), "updates", f"BILLSTATUS-{congress}*.xml")):
        out[os.path.basename(p)] = (None, p)
    return out


def raw_bills(congress):
    """(number, <bill> element) for each bill, one at a time (the parsed files would take gigabytes together)."""
    files = bill_files(congress)
    zips = {}
    try:
        for n in sorted(files):
            zp, name = files[n]
            if zp:
                if zp not in zips:
                    zips[zp] = zipfile.ZipFile(zp)
                data = zips[zp].read(name)
            else:
                data = open(name, "rb").read()
            try:
                b = ET.fromstring(data).find("bill")
            except ET.ParseError:
                continue
            if b is None or b.findtext("type") not in PREFIX:
                continue
            newer_parts(congress, n, b)
            white_house(congress, PREFIX[b.findtext("type")] + b.findtext("number"), b)
            fast_votes(congress, PREFIX[b.findtext("type")] + b.findtext("number"), b)
            yield PREFIX[b.findtext("type")] + b.findtext("number"), b
    finally:
        for z in zips.values():
            z.close()


_WH = {}


def wh_note(text):
    """Where a White House action comes from; a batch statement may not say which day it was done, only announce it."""
    return (" (announced by the White House this day; Congress's record doesn't show it yet)" if text.endswith("Announced this day.")
            else " (the White House's statement; Congress's record doesn't show it yet)")


def white_house(congress, num, b):
    """The White House's statement of a signing or veto (states/us/whitehouse.py: data/us/<congress>/whitehouse.json),
    added as the President's action while Congress's record doesn't have one yet, for a bill presented to the President
    (2026-12-17: H.R. 185 of the 119th, vetoed Dec 16, still "Presented to President" on Congress.gov the next day). Its
    source is "White House", so the step says where it's from; once Congress's record has its own line this adds nothing."""
    if congress not in _WH:
        try:
            _WH[congress] = json.load(open(os.path.join(folder(congress), "whitehouse.json")))
        except (OSError, ValueError):
            _WH[congress] = {}
    w = _WH[congress].get(num)
    acts = b.find("actions")
    if not w or acts is None:
        return
    texts = [a.findtext("text") or "" for a in acts]
    # (Sent to the President by the day of the statement: bill numbers start over with each Congress, and a statement
    # doesn't say which Congress its bills are from.)
    sent = [a.findtext("actionDate") or "" for a in acts if (a.findtext("text") or "").startswith("Presented to President")]
    if not sent or min(sent) > w["date"]:
        return
    if any(re.match(r"(?:Signed by President|Vetoed by President|Pocket Vetoed by President|Became (?:Public|Private) Law)", t) for t in texts):
        return
    it = ET.Element("item")
    for tag, val in (("actionDate", w["date"]), ("actionCode", ""), ("type", "President"),
                     ("text", ("Vetoed by President." if w["what"] == "vetoed" else "Signed by President.")
                      + (" Announced this day." if w.get("posted") else ""))):
        ET.SubElement(it, tag).text = val
    ET.SubElement(ET.SubElement(it, "sourceSystem"), "name").text = "White House"
    acts.insert(0, it)  # (newest first, as the file lists them)


_FAST = {}


def fast_votes(congress, num, b):
    """A veto override vote from the House Clerk's or the Senate's own roll call (states/us/fastvotes.py:
    data/us/<congress>/fastvotes.json), added as the action Congress.gov will list, while the bill's actions don't name that
    roll call yet (2026-12-17: H.R. 185's House override, 415-5, roll call 379, hours before Congress.gov had it). The
    member-by-member votes come from the saved roll call, as for every vote (_vote())."""
    if congress not in _FAST:
        try:
            _FAST[congress] = [v for v in json.load(open(os.path.join(folder(congress), "fastvotes.json"))).get("votes", [])]
        except (OSError, ValueError):
            _FAST[congress] = []
        from states.us import fastvotes
        _FAST[congress] = [v for v in _FAST[congress] if fastvotes.OVERRIDE.search(v.get("question") or "")]
    mine = [v for v in _FAST[congress] if v.get("bill") == num]
    acts = b.find("actions")
    if not mine or acts is None:
        return
    named = {(rv.findtext("chamber") or "")[:1] + (rv.findtext("rollNumber") or "").lstrip("0") for rv in acts.iter("recordedVote")}
    for v in mine:
        if f"{v['h']}{v['roll']}" in named:
            continue
        ok = bool(re.match(r"(?:Passed|Agreed|Veto Overridden|Bill Passed)", v.get("result") or "", re.I))
        where = "House" if v["h"] == "H" else "Senate"
        it = ET.Element("item")
        # (Each house's own wording, as Congress.gov writes it later.)
        text = (f"On passage, the objections of the President to the contrary notwithstanding {'Passed' if ok else 'Failed'} "
                f"by the Yeas and Nays: (2/3 required): {v['yes']} - {v['no']} (Roll no. {v['roll']}). "
                "(From the House Clerk's roll call; Congress.gov doesn't list it yet.)") if v["h"] == "H" else (
                f"{'Passed Senate over veto' if ok else 'Failed of passage in Senate over veto'} by Yea-Nay Vote. "
                f"{v['yes']} - {v['no']}. Record Vote Number: {v['roll']}. (From the Senate's roll call; Congress.gov doesn't list it yet.)")
        for tag, val in (("actionDate", v["date"]), ("actionCode", ""), ("type", "Veto"), ("text", text)):
            ET.SubElement(it, tag).text = val
        ET.SubElement(ET.SubElement(it, "sourceSystem"), "name").text = "House floor actions" if v["h"] == "H" else "Senate"
        rv = ET.SubElement(ET.SubElement(it, "recordedVotes"), "recordedVote")
        for tag, val in (("chamber", where), ("rollNumber", str(v["roll"])), ("url", v["url"]), ("sessionNumber", v["session"]), ("date", v["date"])):
            ET.SubElement(rv, tag).text = val
        acts.insert(0, it)


def newer_parts(congress, name, b):
    """Puts in the Congress.gov API's newer copies (fetch.py's recent(): data/us/<congress>/api/<file>.json), the same
    records in the same fields, where GovInfo's file is behind (2026-12-02: it shows a day's changes a day or more late):
    the actions while they reach a later day than the file's; the cosponsors and CRS summaries while the API's copy is
    newer than the file's own updateDate. The file's own parts come back once GovInfo catches up."""
    path = os.path.join(folder(congress), "api", name[:-4] + ".json")
    if not os.path.exists(path):
        return
    try:
        rec = json.load(open(path))
    except (OSError, ValueError):
        return

    def swap(tag, new):
        old = b.find(tag)
        if old is not None:
            b.remove(old)
        b.append(new)

    api = rec.get("actions") or []
    acts = b.find("actions")
    ours = max((a.findtext("actionDate") or "" for a in (acts if acts is not None else [])), default="")
    if api and max(a.get("actionDate") or "" for a in api) > ours:
        new = ET.Element("actions")
        for a in api:  # newest first, as the file lists them
            it = ET.SubElement(new, "item")
            for tag, val in (("actionDate", a.get("actionDate")), ("actionTime", a.get("actionTime")),
                             ("actionCode", a.get("actionCode")), ("type", a.get("type")), ("text", a.get("text"))):
                if val is not None:
                    ET.SubElement(it, tag).text = str(val)
            ss = ET.SubElement(it, "sourceSystem")
            ET.SubElement(ss, "name").text = (a.get("sourceSystem") or {}).get("name") or ""
            if a.get("committees"):
                cs = ET.SubElement(it, "committees")
                for c in a["committees"]:
                    ET.SubElement(ET.SubElement(cs, "item"), "name").text = c.get("name") or ""
            if a.get("recordedVotes"):
                rv = ET.SubElement(it, "recordedVotes")
                for v in a["recordedVotes"]:
                    e = ET.SubElement(rv, "recordedVote")
                    for tag in ("chamber", "rollNumber", "url", "sessionNumber", "date"):
                        ET.SubElement(e, tag).text = str(v.get(tag) or "")
        swap("actions", new)

    # Cosponsors and summaries: only when the API's copy is newer than the whole file.
    if not rec.get("updateDate") or rec["updateDate"] <= (b.findtext("updateDate") or ""):
        return
    if "cosponsors" in rec:
        new = ET.Element("cosponsors")
        for c in rec["cosponsors"]:
            it = ET.SubElement(new, "item")
            for tag in ("bioguideId", "fullName", "firstName", "middleName", "lastName", "party", "state", "district",
                        "sponsorshipDate", "isOriginalCosponsor", "sponsorshipWithdrawnDate"):
                v = c.get(tag)
                if v is not None:
                    ET.SubElement(it, tag).text = ("True" if v else "False") if isinstance(v, bool) else str(v)
        swap("cosponsors", new)
    if rec.get("summaries"):
        new = ET.Element("summaries")
        for x in rec["summaries"]:
            it = ET.SubElement(new, "summary")
            for tag in ("versionCode", "actionDate", "actionDesc", "updateDate", "text"):
                if x.get(tag) is not None:
                    ET.SubElement(it, tag).text = str(x[tag])
        swap("summaries", new)


def actions(b):
    """Each action, oldest first: {date, time, code, type, src ("L" Library, "H" House, "S" Senate), text, comm, votes}.
    The file lists them newest first."""
    out = []
    acts = b.find("actions")
    for a in reversed(list(acts) if acts is not None else []):
        src = a.findtext("sourceSystem/name") or ""
        out.append({
            "date": a.findtext("actionDate") or "", "time": a.findtext("actionTime") or "",
            "code": a.findtext("actionCode") or "", "type": a.findtext("type") or "",
            "src": "L" if src.startswith("Library") else "H" if src.startswith("House") else "W" if src == "White House" else "S",
            "text": text(a.findtext("text")),
            "comm": [text(c.findtext("name")) for c in a.findall("committees/item")],
            "votes": [(v.findtext("chamber") or "", v.findtext("rollNumber") or "", v.findtext("url") or "",
                       v.findtext("sessionNumber") or "", v.findtext("date") or "") for v in a.iter("recordedVote")],
        })
    out.sort(key=lambda a: a["date"])  # by day, keeping the file's order within a day
    return out


LOC_PREFIX = re.compile(r"^(?:Passed/agreed to in (?:House|Senate):|Failed of passage/not agreed to in (?:House|Senate):?|"
                        r"Resolving differences -- (?:House|Senate) actions:|Conference report agreed to in (?:House|Senate):|"
                        r"Failed of passage in (?:House|Senate) over veto:?|Passed (?:House|Senate) over veto:|"
                        r"Conference report filed in House:)\s*")


CR_REF = re.compile(r"\s*\((?:text(?: of [^:)]*)?|consideration|CR)\b[^)]*\)(?:\s*;\s*\((?:text|consideration)[^)]*\))*")


def norm(t):
    return re.sub(r"[^a-z0-9]", "", LOC_PREFIX.sub("", t).lower())


# ---- members and seats --------------------------------------------------------------------------------------------

def congress_dates(congress):
    s = P.session_of_congress(congress)
    return f"{s}-01-03", f"{s + 2}-01-03"


def legislators():
    if "all" not in _MEMBERS:
        ms = []
        for name in ("legislators-historical", "legislators-current"):
            path = os.path.join(P.DATA, "members", f"{name}.json")
            if os.path.exists(path):
                ms += json.load(open(path))
        _MEMBERS["all"] = ms
    return _MEMBERS["all"]


def senate_letters():
    """Each state's two Senate classes: the lower is seat "a", the higher "b"."""
    if "letters" not in _MEMBERS:
        classes = defaultdict(set)
        for m in legislators():
            for t in m["terms"]:
                if t["type"] == "sen" and t.get("class") and t["start"] >= "1990":
                    classes[t["state"]].add(t["class"])
        _MEMBERS["letters"] = {st: {c: "ab"[i] for i, c in enumerate(sorted(cs)[:2])} for st, cs in classes.items()}
    return _MEMBERS["letters"]


# A name's suffix ("Jr.", "Sr.", "II", "III", "IV"), after a comma or not.
SUFFIX = r"(?:Jr|Sr)\.?|II|III|IV|V"


def plain_name(n):
    """A member's name as the site writes it: "Donald S. Beyer Jr." (the official "Donald S. Beyer, Jr.": no comma before
    the suffix), and Congress.gov's "Beyer, Donald S., Jr." turned round to the same. Before 2026-12-09 the comma made
    "Jr. Donald S. Beyer"."""
    n = re.sub(r"\s+", " ", str(n or "")).strip()
    suf = ""
    m = re.search(rf",?\s+({SUFFIX})$", n)
    if m and "," in n[:m.start()] or m and m.group(0).startswith(","):
        suf, n = m.group(1), n[:m.start()].strip()
    if "," in n:
        last, first = n.split(",", 1)
        n = f"{first.strip()} {last.strip()}"
    return f"{n} {suf}" if suf else n


def full_name(m):
    n = m["name"]
    return plain_name(n.get("official_full") or " ".join(x for x in (n.get("first"), n.get("middle") if False else None, n.get("last"), n.get("suffix")) if x))


PARTY = {"Democrat": "Democratic", "Republican": "Republican", "Independent": "Independent",
         "Libertarian": "Libertarian", "Popular Democrat": "Popular Democratic", "New Progressive": "New Progressive"}


def members(congress):
    """Every member who served in this Congress: bioguide -> {name, last, lis, seats: {house: seat id}, party, end}.
    A member who served in both houses (Adam Schiff in the 118th) has a seat in each."""
    key = ("members", congress)
    if key in _MEMBERS:
        return _MEMBERS[key]
    start, end = congress_dates(congress)
    out = {}
    letters = senate_letters()
    for m in legislators():
        ts = [t for t in m["terms"] if t["start"] < end and t["end"] > start]
        if not ts:
            continue
        seats, last = {}, None
        for t in ts:
            st = t["state"]
            if st not in P.STATES:
                continue
            if t["type"] == "sen":
                letter = letters.get(st, {}).get(t.get("class"), "a")
                seats["S"] = f"S:{P.STATES[st][1]}{letter}"
            else:
                seats["H"] = f"H:{P.house_seat(st, t.get('district') or 0)}"
            last = t
        if not seats:
            continue
        out[m["id"]["bioguide"]] = {
            "name": full_name(m), "last": m["name"]["last"], "lis": m["id"].get("lis"), "seats": seats,
            "party": PARTY.get(last.get("party"), last.get("party") or ""), "end": max(t["end"] for t in ts),
            "start": min(t["start"] for t in ts), "term": last, "terms": ts, "bio": m,
        }
    _MEMBERS[key] = out
    return out


def by_lis(congress):
    return {v["lis"]: k for k, v in members(congress).items() if v.get("lis")}


def seat_of(congress, bioguide, house):
    m = members(congress).get(bioguide)
    return (m or {}).get("seats", {}).get(house)


# ---- roll calls ---------------------------------------------------------------------------------------------------

CLOTURE = re.compile(r"\bcloture\b.*\b(?:not )?invoked\b|\bMotion to proceed to (?:consideration of )?(?:the )?measure (?:agreed to|rejected|not agreed to)", re.I)


def vote_file(chamber, url):
    """The name fetch.py saves a roll call under, from its address."""
    m = re.search(r"/evs/(\d{4})/roll(\d+)\.xml", url)
    if m:
        return f"house_{m.group(1)}_{int(m.group(2))}.xml"
    m = re.search(r"vote_(\d+)_(\d+)_(\d+)\.xml", url)
    if m:
        return f"senate_{m.group(2)}_{int(m.group(3))}.xml"
    return None


def wanted_votes(congress):
    """{(chamber, roll file name): (file name, address)} for every roll call on a bill's own question."""
    out = {}
    for p, b in raw_bills(congress):
        for a in actions(b):
            if not a["votes"] or not own_vote(a):
                continue
            for chamber, roll, url, _, _ in a["votes"]:
                name = vote_file(chamber, url)
                if name:
                    out[(chamber, name)] = (name, url)
    return out


VETO_DOC = re.compile(r"veto message (?:would|will|was ordered to) be printed as a House [Dd]ocument \((\d+)-(\d+)\)")


def veto_docs(congress):
    """{House document number: bill} for each veto message the House had printed as a document ("... the veto message
    would be printed as a House document (118-26)"); a Senate bill's message is printed only in the Congressional
    Record. Read from the raw files, which are parsed only when they name one."""
    out = {}
    files = bill_files(congress)
    zips = {}
    try:
        for n in sorted(files):
            zp, name = files[n]
            if zp:
                if zp not in zips:
                    zips[zp] = zipfile.ZipFile(zp)
                data = zips[zp].read(name)
            else:
                data = open(name, "rb").read()
            if b"printed as a House" not in data:
                continue
            for m in VETO_DOC.finditer(text(data.decode("utf-8", "replace"))):
                if int(m.group(1)) == congress:
                    out[int(m.group(2))] = n
    finally:
        for z in zips.values():
            z.close()
    return out


def veto_file(congress, n):
    return os.path.join(folder(congress), "vetoes", f"hdoc{n}.htm")


def veto_message(congress, b):
    """The President's veto message ({year, signer, text}) from the House document fetch.py saved, or None; until the
    House prints it, the White House's statement of the veto (states/us/whitehouse.py, 2026-12-17)."""
    got = _veto_doc(congress, b)
    if got:
        return got
    num = PREFIX.get(b.findtext("type") or "", "") + (b.findtext("number") or "")
    page = os.path.join(folder(congress), "whitehouse", f"{num}.html")
    if os.path.exists(page):
        from states.us import whitehouse
        m = whitehouse.message(open(page, encoding="utf-8", errors="replace").read())
        if m:
            signer, day, paras = m
            return {"year": int(day[:4]), "signer": P.governor_on(day), "text": "\n".join(paras)}
    return None


def _veto_doc(congress, b):
    for a in actions(b):
        m = VETO_DOC.search(a["text"])
        if not m or int(m.group(1)) != congress:
            continue
        path = veto_file(congress, int(m.group(2)))
        if not os.path.exists(path):
            return None
        return veto_text(open(path, encoding="utf-8", errors="replace").read())
    return None


def veto_text(page):
    """A House document's veto message -> {year, signer, text}: the letter from "To the House of Representatives:" to
    the signature, a paragraph at each indented line."""
    t = html.unescape(re.sub(r"<[^>]+>", "", page)).replace("``", "\u201c").replace("\'\'", "\u201d")
    m = re.search(r"To the House of Representatives:\s*\n(.*?)\n\s{20,}\S[^\n]*\n\s*The White House,\s*([A-Z][a-z]+ \d+, (\d{4}))", t, re.S)
    if not m:
        return None
    paras, cur = [], []
    for ln in m.group(1).split("\n"):
        if re.match(r"\s{3,}\S", ln) and cur:
            paras.append(" ".join(cur))
            cur = []
        if ln.strip():
            cur.append(ln.strip())
    if cur:
        paras.append(" ".join(cur))
    body = "\n".join(re.sub(r"(\w)- (\w)", r"\1-\2", re.sub(r"\s+", " ", x)).replace("--", "\u2014") for x in paras)
    day = datetime.strptime(m.group(2), "%B %d, %Y").date().isoformat()
    return {"year": int(m.group(3)), "signer": P.governor_on(day), "text": body}


# ---- Senate committee reports' roll calls ---------------------------------------------------------------------------

SRPT = re.compile(r"^S\. Rept\. (\d+)-(\d+)$")


def senate_reports(congress):
    """{report number: [bill, ...]} for each Senate committee report on a bill (BILLSTATUS's committeeReports, "S. Rept.
    119-109"; an "Errata" citation left out)."""
    out = {}
    for p, b in raw_bills(congress):
        for r in b.findall("committeeReports/committeeReport"):
            m = SRPT.match((r.findtext("citation") or "").strip())
            if m and int(m.group(1)) == congress:
                out.setdefault(int(m.group(2)), []).append(p)
    return out


def report_file(congress, n):
    return os.path.join(folder(congress), "committee_votes", f"srpt{n}.htm")


HRPT = re.compile(r"^H\. Rept\. (\d+)-(\d+)(?:,Part (\d+))?$")


def house_report_key(citation, congress):
    """"H. Rept. 119-108,Part 1" -> "108-pt1" (GovInfo's CRPT-119hrpt108-pt1), "H. Rept. 119-7" -> "7"; else None."""
    m = HRPT.match(citation.strip())
    if not m or int(m.group(1)) != congress:
        return None
    return m.group(2) + (f"-pt{m.group(3)}" if m.group(3) else "")


def house_reports(congress):
    """{report key: [bill, ...]} for each House committee report on a bill ("H. Rept. 119-7", a part "108-pt1")."""
    out = {}
    for p, b in raw_bills(congress):
        for r in b.findall("committeeReports/committeeReport"):
            k = house_report_key(r.findtext("citation") or "", congress)
            if k:
                out.setdefault(k, []).append(p)
    return out


def house_report_file(congress, key):
    return os.path.join(folder(congress), "committee_votes", f"hrpt{key}.htm")


def _one_off(a, b):
    """Whether two words differ by one letter left out, added or changed."""
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def _fold(s):
    return re.sub(r"[^a-z ]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("-", " ")).strip()


# A surname two senators shared, where the report doesn't say which (it never does) and the committee's members aren't
# known (the 118th: congress-legislators keeps only the current Congress's committees): who sat on that committee.
SAME_NAME = {("Scott", "Homeland Security and Governmental Affairs"): "S001217",  # Rick Scott (Florida)
             ("Scott", "Finance"): "S001184", ("Scott", "Banking, Housing, and Urban Affairs"): "S001184",  # Tim Scott
             ("Scott", "Armed Services"): "S001217", ("Scott", "Commerce, Science, and Transportation"): "S001217",
             ("Scott", "Budget"): "S001217", ("Scott", "Aging"): "S001217",
             ("Scott", "Health, Education, Labor, and Pensions"): "S001184"}


def senate_roster(committee):
    """The current Congress's members of a Senate committee (congress-legislators' committee-membership-current), as
    bioguide ids, or None. Ex officio members (Intelligence's: the party leaders, Armed Services' chair and ranking
    member) don't vote: left out."""
    if "roster" not in _MEMBERS:
        ids, out = {}, {}
        try:
            for c in json.load(open(os.path.join(P.DATA, "members", "committees-current.json"))):
                if c.get("type") == "senate":
                    ids[c["thomas_id"]] = committee_name(re.sub(r"^Senate (?:Select |Special )?Committee on (?:the )?", "", c["name"]))
            for tid, ms in json.load(open(os.path.join(P.DATA, "members", "committee-membership-current.json"))).items():
                if tid in ids:
                    out[ids[tid]] = {m["bioguide"] for m in ms if m.get("bioguide") and m.get("title") != "Ex Officio"}
        except (OSError, ValueError, KeyError):
            pass
        _MEMBERS["roster"] = out
    return _MEMBERS["roster"].get(committee)


def senator_named(congress, printed, day, committee, roster):
    """A senator's bioguide id from a report's "Mr. Cortez Masto" / "Scott (proxy)" / "Rick Scott (R-FL)", serving on
    `day`, or None."""
    n, hint, _ = CR.clean(printed)
    words = _fold(n)
    if not words:
        return None
    cands, near = [], []
    for bid, m in members(congress).items():
        if "S" not in m["seats"] or not any(t["type"] == "sen" and t["start"] <= day <= t["end"] for t in m["terms"]):
            continue
        last = _fold(m["last"])
        if words == last or words.endswith(" " + last) and _fold(m["bio"]["name"].get("first", "")) in words:
            cands.append(bid)
        elif len(words) > 4 and _one_off(words, last):
            near.append(bid)  # (a slip: S. Rept. 118-289's "Marshal" for Marshall)
    if not cands and len(near) == 1:
        cands = near
    if len(cands) > 1 and hint:
        st = re.search(r"\b([A-Z]{2})\)?$", hint)
        cands = [b for b in cands if (st and members(congress)[b]["term"]["state"] == st.group(1))
                 or _fold(hint) == _fold(P.STATES.get(members(congress)[b]["term"]["state"], ("",))[0])] or cands
    if len(cands) > 1 and roster:
        cands = [b for b in cands if b in roster] or cands
    if len(cands) > 1:
        fix = SAME_NAME.get((n.split()[-1], committee))
        cands = [fix] if fix in cands else cands
    return cands[0] if len(cands) == 1 else None


def report_votes(congress, b, lines):
    """The Senate committee's roll call on ordering the bill reported, from its written report (committee_reports.py):
    [["S", "C", committee, day, yeas, nays, [[seat, code], ...], "P"]], or []. Its day and committee are the bill's own
    "Ordered to be reported" line in the Senate: the day the report gives, else the last such line (a tally whose day
    has no such line is another bill's or an earlier Congress's: left out). Each member not voting yes is listed ("N",
    "A" absent or a proxy that didn't count, "B" present); with the committee's current members known (the current
    Congress) and every named senator among them, its members the report doesn't name are absent ("A")."""
    senate = [a for a in lines if a["src"] != "H" and a["comm"] and not re.search(r"\bin House\b|House Committee", a["text"])]
    orders = [a for a in senate if re.search(r"Ordered to be reported", a["text"])]
    # (An original measure, the committee's own bill, has no such line, only "Original measure reported to Senate by
    # Senator Reed. With written report No. 118-188.": the report's own day then, else this line's.)
    reported = [a for a in senate if re.search(r"Original measure reported|Reported by Senator", a["text"])]
    stats = STATS[congress]
    out = []
    for r in b.findall("committeeReports/committeeReport"):
        m = SRPT.match((r.findtext("citation") or "").strip())
        if not m or int(m.group(1)) != congress:
            continue
        path = report_file(congress, int(m.group(2)))
        if not os.path.exists(path) or not (orders or reported):
            continue
        for v in CR.votes(open(path, encoding="utf-8", errors="replace").read()):
            at = [a for a in orders if a["date"] == v["day"]] if v["day"] else orders[-1:]
            day = at[-1]["date"] if at else None
            if not at and not orders and reported and (not v["day"] or v["day"] <= reported[-1]["date"]):
                at, day = reported[-1:], v["day"] or v["told"] or reported[-1]["date"]
            if not at:
                stats["report votes on another day"] += 1
                continue
            a = at[-1]
            comm = committee_name(a["comm"][0])
            roster = senate_roster(comm) if congress == max(CONGRESSES) else None
            listed, named, ok = [], set(), v["names"] is not None
            for printed, code in v["names"] or []:
                bid = senator_named(congress, printed, day, comm, roster)
                if bid:
                    named.add(bid)
                else:
                    stats["report names not matched"] += 1
                    ok = False
                if code != "Y":
                    sid = seat_of(congress, bid, "S") if bid else None
                    listed.append([sid or f"S?{CR.clean(printed)[0]}", code])
            if v["names"] is not None and not ok:
                listed = []  # (a name not matched: the tally alone, rather than a list that misses someone)
            elif ok and roster and named <= roster:
                listed += [[seat_of(congress, bid, "S"), "A"] for bid in sorted(roster - named) if seat_of(congress, bid, "S")]
            stats["report votes"] += 1
            stats["report votes named"] += bool(ok and v["names"])
            out.append(["S", "C", comm, day, v["yes"], v["no"], listed, "P"])
    return out


def house_roster(committee):
    """The current Congress's members of a House committee (congress-legislators' committee-membership-current), as
    bioguide ids, or None."""
    if "hroster" not in _MEMBERS:
        ids, out = {}, {}
        try:
            for c in json.load(open(os.path.join(P.DATA, "members", "committees-current.json"))):
                if c.get("type") == "house":
                    ids[c["thomas_id"]] = committee_name(re.sub(r"^House (?:Permanent Select |Select )?Committee on (?:the )?", "", c["name"]))
            for tid, ms in json.load(open(os.path.join(P.DATA, "members", "committee-membership-current.json"))).items():
                if tid in ids:
                    out[ids[tid]] = {m["bioguide"] for m in ms if m.get("bioguide")}
        except (OSError, ValueError, KeyError):
            pass
        _MEMBERS["hroster"] = out
    return _MEMBERS["hroster"].get(committee)


def representative_named(congress, printed, day, roster=None, side=None):
    """A Representative's bioguide id from a House report's table ("Mr. Smith (MO)", "Mr. Graves of MO", "Ms. Foxx,
    Chairwoman", "Mr. Austin Scott"), serving on `day`, or None. Two of one surname: the state hint, then the committee's
    members (`roster`; the current Congress's, used for the last one too when it leaves one), the table's half (`side`:
    "majority" on the left, Republicans in the 118th and 119th), then "Mr." or "Ms."/"Mrs." (congress-legislators'
    gender)."""
    printed = re.sub(r"(\S)\((\w\w)\)$", r"\1 (\2)", printed.strip())  # ("Mr. Smith(NE)")
    title = re.match(r"(Mr|Mrs|Ms|Miss)\.", printed)
    n, hint, _ = CR.clean(re.sub(r",\s*(?:Chair(?:man|woman)?|Ranking Member|Vice Chair(?:man|woman)?)\s*$", "", printed))
    words = _fold(n)
    if not words:
        return None
    cands = []
    for bid, m in members(congress).items():
        if "H" not in m["seats"]:
            continue
        terms = [t for t in m["terms"] if t["type"] == "rep" and t["start"] <= day <= t["end"]]
        if not terms:
            continue
        last = _fold(m["last"])
        first = _fold(m["bio"]["name"].get("first", ""))
        nick = _fold(m["bio"]["name"].get("nickname", ""))
        if words == last or words.endswith(" " + last) and (first in words or nick and nick in words):
            if hint:
                st = terms[-1]["state"]
                if not (hint.upper() == st or _fold(hint) == _fold(P.STATES.get(st, ("",))[0])):
                    continue
            cands.append(bid)
    if len(cands) > 1 and side:
        maj = "Republican" if congress >= 118 else "Democratic"
        cands = [b for b in cands if (members(congress)[b]["party"] == maj) == (side == "majority")] or cands
    if len(cands) > 1 and title:
        g = "M" if title.group(1) == "Mr" else "F"
        cands = [b for b in cands if (members(congress)[b]["bio"].get("bio") or {}).get("gender") == g] or cands
    if len(cands) > 1 and roster:
        cands = [b for b in cands if b in roster] or cands
    if len(cands) > 1 and title:
        g = "M" if title.group(1) == "Mr" else "F"
        cands = [b for b in cands if (members(congress)[b]["bio"].get("bio") or {}).get("gender") == g] or cands
    return cands[0] if len(cands) == 1 else None


def house_report_votes(congress, b, comm_votes):
    """Names for the House committees' tallies from their written reports (2026-12-02; committee_reports.house_votes()):
    each House committee vote whose committee and yeas-nays match a roll call the report prints as a table on reporting
    the bill gets its members not voting yes ("N", "B" present, "A" not voting). A name that can't be tied to a
    Representative leaves the tally alone."""
    stats = STATS[congress]
    for r in b.findall("committeeReports/committeeReport"):
        key = house_report_key(r.findtext("citation") or "", congress)
        path = house_report_file(congress, key) if key else None
        if not path or not os.path.exists(path):
            continue
        page = open(path, encoding="utf-8", errors="replace").read()
        comm = committee_name(CR.house_committee(page))
        for v in CR.house_votes(page):
            stats["house report votes"] += 1
            at = [cv for cv in comm_votes if cv[0] == "H" and cv[1] == "C" and cv[2] == comm and (cv[4], cv[5]) ==
                  (v["yes"], v["no"]) and not cv[6]]
            if not at:
                stats["house report votes matching no tally"] += 1
                continue
            if v["names"] is None:
                stats["house report votes not adding up"] += 1
                continue
            cv = at[-1]
            listed, ok = [], True
            # (The current Congress's committee list, used for the one before too: it only breaks a tie between
            # Representatives of one surname, side and sex, as Mike and Trent Kelly in the 118th's Ways and Means.)
            roster = house_roster(comm) if congress >= max(CONGRESSES) - 1 else None
            for printed, code, side in v["names"]:
                bid = representative_named(congress, printed, cv[3], roster, side)
                sid = seat_of(congress, bid, "H") if bid else None
                if not sid:
                    stats["house report names not matched"] += 1
                    ok = False
                    break
                if code != "Y":
                    listed.append([sid, code])
            if ok:
                cv[6] = listed
                stats["house report votes named"] += 1
    return comm_votes


PASS_CODES = {"8000", "9000", "17000", "18000", "19500", "20500", "21000", "23000", "32000", "33000", "34000", "35000"}
OWN = re.compile(r"suspend the rules and (?:pass|agree)|^On passage|\bpass(?:ed)? (?:the )?(?:bill|joint resolution|Senate|House)|"
                 r"agree (?:with an amendment )?to the (?:Senate|House) amendment|agreed to the (?:House|Senate) amendment|"
                 r"concur|conference report|over veto|objections of the President|Passed Senate|Failed of passage", re.I)
NOT_OWN = re.compile(r"\(SA ?\d+\)|suspend the operation of Rule|Rule XXV|recommit|\bto reconsider\b|to table|motion to instruct|instruct (?:the )?conferees|close portions|amendment No\.|"
                     r"amendment SA \d|point of order|budgetary discipline|waive|to refer|previous question|"
                     r"amendments? (?:en bloc )?(?:offered|numbered)|appeal the ruling", re.I)


def own_vote(a):
    """Whether an action's roll call is on the bill's own question (not an amendment or a procedural motion)."""
    t = a["text"]
    if NOT_OWN.search(t) and not re.search(r"^Cloture on the motion to concur", t):
        return False
    return bool(a["code"] in PASS_CODES or OWN.search(t) or (a["src"] == "S" and CLOTURE.search(t)))


VOTE_CODE = {"Nay": "N", "No": "N", "Not Voting": "A", "Present": "B", "Present, Giving Live Pair": "B"}


def roll(congress, name):
    """(yes, no, [[seat or "H?Name", code], ...]) from a downloaded roll call, or None."""
    path = os.path.join(folder(congress), "votes", name)
    if not os.path.exists(path):
        return None
    try:
        r = ET.parse(path).getroot()
    except ET.ParseError:
        return None
    listed, yes, no = [], 0, 0
    if r.tag == "rollcall-vote":
        for rv in r.iter("recorded-vote"):
            leg = rv.find("legislator")
            v = (rv.findtext("vote") or "").strip()
            if v in ("Yea", "Aye"):
                yes += 1
                continue
            if v in ("Nay", "No"):
                no += 1
            code = VOTE_CODE.get(v, "A")
            sid = seat_of(congress, leg.get("name-id"), "H")
            listed.append([sid or f"H?{text(leg.text)}", code])
    else:
        if (r.findtext("tie_breaker/by_whom") or "").strip():
            listed.append(["TIE", "VP"])  # (taken off by _vote(): the Vice President broke a tie)
        lis = by_lis(congress)
        for m in r.iter("member"):
            v = (m.findtext("vote_cast") or "").strip()
            if v in ("Yea", "Guilty"):
                yes += 1
                continue
            if v in ("Nay", "Not Guilty"):
                no += 1
            sid = seat_of(congress, lis.get(m.findtext("lis_member_id")), "S")
            listed.append([sid or f"S?{text(m.findtext('last_name'))}", VOTE_CODE.get(v, "A")])
    return yes, no, listed


TALLY = re.compile(r"(?:Yeas and Nays|recorded vote|Yea-Nay Vote)[:.]?\s*:?\s*(\d+)\s*-\s*(\d+)", re.I)


# ---- titles, summaries, topics --------------------------------------------------------------------------------------

OFFICIAL_STYLE = re.compile(r"^(?:To |A bill |An act |An Act |Making |Providing |Proposing |Relating |Disapproving |Authorizing |For the relief )")
SHORT_ORDER = ["Short Titles as Enacted", "Short Title(s) as Passed Senate", "Short Titles as Passed Senate",
               "Short Title(s) as Passed House", "Short Titles as Passed House", "Short Title(s) as Reported to Senate",
               "Short Title(s) as Reported to House", "Short Title(s) as Introduced", "Short Titles as Introduced"]


# How far along a version is, for comparing an official title's version with the CRS summary's: introduced 0, reported 1,
# passed its own house 2, passed or amended by the other 3, agreed by both or enacted 4.
def version_rank(words, origin):
    if re.search(r"Enacted|Enrolled|Agreed to by House and Senate|agreed to (?:Senate|House) amendment|Public Law|Private Law|"
                 r"^Conference report|Passed Senate amended", words, re.I):
        return 4
    if re.search(r"Amended by", words):
        return 3
    m = re.search(r"Engrossed in (House|Senate)|^Passed (House|Senate)|as Passed (House|Senate)", words)
    if m:
        return 2 if (m.group(1) or m.group(2) or m.group(3))[0] == origin else 3
    if re.search(r"Reported", words):
        return 1
    return 0


def titles_kind(b):
    """The kind of the latest official title titles() picks ("Official Title as Introduced", ...)."""
    return next((t.findtext("titleType") or "" for t in b.findall("titles/item") if (t.findtext("titleType") or "").startswith("Official Title")), "")


def title_changed(b):
    """Whether the bill's title changed between versions: two versions' own short titles (not those for portions) with
    none in common, or official titles that differ (H.R. 2347 of the 119th: "Survivor Justice Tax Prevention Act" as
    passed by the House, "Bipartisan American Affordability and Jobs Act of 2026" from the Senate's amendment). A year
    added or dropped ("Midnight Rules Relief Act of 2023", "... Act") isn't a change; nor is a version adding a title."""
    norm = lambda t: re.sub(r"\s+of (?:19|20)\d\d$", "", re.sub(r"[^a-z0-9]+", " ", t.lower()).strip())
    official, short = set(), {}
    for t in b.findall("titles/item"):
        kind, words = t.findtext("titleType") or "", norm(text(t.findtext("title")))
        if not words:
            continue
        if kind.startswith("Official Title"):
            official.add(words)
        elif kind.startswith("Short Title") and "portion" not in kind.lower():
            short.setdefault(re.sub(r"^Short Titles?(?:\(s\))? ", "", kind), set()).add(words)
    vs = list(short.values())
    return len(official) > 1 or any(not (a & c) for i, a in enumerate(vs) for c in vs[i + 1:])


def titles(b):
    """(title, summary line): congress.gov's display title, or, when that's an official title ("To amend ..."), the bill's
    own short title ("One Big Beautiful Bill Act" for H.R. 1 of the 119th, whose display title is "An act to provide for
    reconciliation ..."), never one for a portion of the bill; and its latest official title."""
    disp, official, short = text(b.findtext("title")), "", {}
    for t in b.findall("titles/item"):
        kind = t.findtext("titleType") or ""
        if kind == "Display Title":
            disp = text(t.findtext("title")) or disp
        elif kind.startswith("Official Title") and not official:
            official = text(t.findtext("title"))
        elif kind in SHORT_ORDER and kind not in short:
            short[kind] = text(t.findtext("title"))
    if OFFICIAL_STYLE.match(disp):
        best = next((short[k] for k in SHORT_ORDER if k in short), "")
        if best:
            if not official:
                official = disp
            disp = best
    return disp, official


VERSION_WORDS = [
    (r"^Public Law|^Became Private Law|^Private Law", "of the law as enacted"),
    (r"Passed Senate amended|Senate agreed to House amendment|House agreed to Senate amendment|^Conference report", "of the version both houses agreed to"),
    (r"^Passed Senate", "as passed by the Senate"), (r"^Passed House", "as passed by the House"),
    (r"^Reported to Senate", "as reported to the Senate"), (r"^Reported to House", "as reported to the House"),
    (r"^Introduced", "as introduced"),
]


def crs_paragraphs(b):
    """The latest CRS summary as plain paragraphs, and the summary's element (None when there's none)."""
    best = None
    for s in b.findall("summaries/summary"):
        key = (s.findtext("actionDate") or "", s.findtext("updateDate") or "")
        if best is None or key > best[0]:
            best = (key, s)
    if best is None:
        return [], None
    s = best[1]
    raw = s.findtext("cdata/text") or s.findtext("text") or ""
    raw = re.sub(r"\s+", " ", raw)
    raw = re.sub(r"</(?:p|li|ul|ol|h\d|div)>|<br\s*/?>", "\n", raw, flags=re.I)
    raw = re.sub(r"<li[^>]*>", "\n- ", raw, flags=re.I)
    paras = [text(re.sub(r"<[^>]+>", "", x)) for x in raw.split("\n")]
    paras = [x for x in paras if x]
    # A vehicle bill (its text replaced by another's) can carry two analyses in one summary: "Two analyses are included
    # below. The first, updated analysis ...", then the old bill's after "The analysis below is based on the bill text as
    # originally introduced." Only the first, about the bill as it now stands (2026-12-17, the owner: H.R. 185 of the
    # 119th, the Epstein Files Transparency Act II, also described the "Responsible Legislating Act" it replaced).
    if paras and re.match(r"(?:Two|Three) analyses are included below", paras[0], re.I):
        paras = paras[1:]
        cut = next((i for i, x in enumerate(paras) if re.match(r"The (?:second |next )?analysis below is based on (?:the )?bill text as (?:originally )?introduced", x, re.I)), None)
        if cut:
            paras = paras[:cut]
    # The first paragraph is often the bill's short title alone ("<b>Removing Extraneous ... Act</b>").
    if paras and len(paras) > 1 and not re.search(r"[.:;]$", paras[0]) and len(paras[0]) < 300:
        paras = paras[1:]
    return paras, s


def crs_sections(b, limit=4000):
    """A large bill's sections for the national issues (issues.py's part_issues()): the opening of each "(Sec. N)"
    paragraph of the full CRS summary, when the summary shown ("What it does") is cut at `limit`; else []."""
    import issues
    paras, _ = crs_paragraphs(b)
    if sum(len(x) for x in paras) <= limit:
        return []
    return [issues.opening(x) for x in paras if x.startswith("(Sec")]


def crs_summary(b, limit=4000):
    """The latest CRS summary as plain paragraphs (cut at a paragraph near the limit), and its label."""
    paras, s = crs_paragraphs(b)
    if s is None:
        return "", ""
    out, n = [], 0
    for x in paras:
        if n + len(x) > limit and out:
            break
        out.append(x)
        n += len(x)
    if not out:
        return "", ""
    what = s.findtext("actionDesc") or ""
    words = next((w for pat, w in VERSION_WORDS if re.search(pat, what)), "")
    label = f"From the Congressional Research Service's summary{' ' + words if words else ''}."
    more = len(out) < len(paras)
    return "\n".join(out) + ("\n(The summary goes on; the full text is on congress.gov.)" if more else ""), label


def subjects(b):
    return [text(x.findtext("name")) for x in b.findall("subjects/legislativeSubjects/item")]


# A bill whose text the second house replaced (2026-11-29, the owner: H.R. 2347 of the 119th, a small tax bill the House
# passed in April 2026, which the Senate passed in November as its permitting-reform package under a new title): a
# "vehicle". The record shows it in the titles: the second house's version has its own short title (or official title),
# about something else than every title the bill had before; and in the CRS summaries, when the second house's is in: most
# of its words aren't in the earlier one's. A substitute that rewrites the bill on the same subject (the Senate's Respect
# for Marriage Act, H.R. 8404 of the 117th) keeps its title and isn't one.
_TITLE_STOP = set("""act acts the and for of to in on a an by with from other purposes certain united states amend amends
amendment amendments bill law code title section year fiscal provide provides require requires make makes making
reauthorization reauthorize improvement improvements improve""".split())


def _content(t):
    words = {w for w in re.findall(r"[a-z][a-z’']+", (t or "").lower().replace("’", "'")) if len(w) > 2 and w not in _TITLE_STOP}
    # (And the initials of runs of capitalized words, so "FAA Reauthorization Act" meets "the Federal Aviation
    # Administration": H.R. 3935 of the 118th, the same subject under a new name.)
    for run in re.findall(r"(?:[A-Z][a-z]+ ){1,4}[A-Z][a-z]+", t or ""):
        words.add("".join(w[0] for w in run.split()).lower())
    return words


def _overlap(a, b):
    a, b = _content(a), _content(b)
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def _summary_words(s):
    raw = re.sub(r"<[^>]+>", " ", s.findtext("cdata/text") or s.findtext("text") or "")
    return _content(raw)


def rewrite_of(b, origin):
    """(True or False, the earlier version's description, why) for a bill the other house passed with changes."""
    other = HOUSE[OTHER[origin]]
    new_t, old_t, old_short = [], [], []
    for t in b.findall("titles/item"):
        kind, title = t.findtext("titleType") or "", text(t.findtext("title"))
        if not title or "portions" in kind or re.search(r"Enacted|ENR|Display|Popular|Conference", kind):
            continue
        if re.search(rf"Engrossed Amendment {other}|as Passed {other}|as Amended by {other}", kind):
            new_t.append(title)
        # (The first house's own versions only: not a title it gave the bill later, agreeing with a further amendment, nor
        # the "Short Titles as Passed House" kind, without "(s)", which can be the final bill's: H.R. 2872 of the 118th.)
        elif not re.search(rf"{other}|Amended by|Engrossed Amendment|Agreed to|Other|Short Titles", kind):
            old_t.append(title)
            if kind.startswith("Short"):
                old_short.append(title)
    if not new_t or not old_t:
        return False, "", "no titles"
    t_over = max(_overlap(n, o) for n in new_t for o in old_t)
    # The CRS summaries of the first house's version and the second's (when the CRS has written it).
    sums = sorted(b.findall("summaries/summary"), key=lambda s: s.findtext("actionDate") or "")
    later = [s for s in sums if re.search(rf"^Passed {other}", s.findtext("actionDesc") or "")]
    earlier = [s for s in sums if not re.search(other, s.findtext("actionDesc") or "") and
               re.search(r"^(?:Introduced|Reported|Passed)", s.findtext("actionDesc") or "")]
    s_share = None
    if later and earlier:
        nw, ow = _summary_words(later[-1]), _summary_words(earlier[-1])
        s_share = len(nw & ow) / len(nw) if nw else None
    why = f"titles {t_over:.2f}, summary {'-' if s_share is None else f'{s_share:.2f}'}"
    yes = t_over < 0.4 and (s_share is None or s_share < 0.45)
    # With no short title before (only "To amend ..."), a new short title is often a name for the same bill (PRRADA, H.R.
    # 1192 of the 117th): then the summaries must say so.
    if yes and not old_short and s_share is None:
        yes = False
    desc = ""
    if yes:
        desc = earlier_words(b, earlier[-1] if earlier else None, old_short)
    return yes, desc, why


def differ_how(congress, b, differ, origin, rewrite):
    """states/us/differ.py's comparison of the two houses' versions, for a bill passed in different versions, or None."""
    if not differ:
        return None
    from states.us import differ as DF
    how = DF.of_bill(congress, b, differ, origin)
    if how is None:
        return None
    how = {k: v for k, v in how.items() if k != "keep"}
    if rewrite and rewrite[0] == differ:
        how["lv"] = "rewrote"
    return how


def earlier_words(b, summ, old_short):
    """The earlier version in a few plain words: its short title and what its CRS summary's first sentence says it does
    ("the Survivor Justice Tax Prevention Act, which excludes from gross income certain damages ..."), else its title."""
    name = old_short[0] if old_short else ""
    does = ""
    if summ is not None:
        raw = html.unescape(re.sub(r"<[^>]+>", " ", summ.findtext("cdata/text") or summ.findtext("text") or ""))
        raw = re.sub(r"\s+", " ", raw.replace("\xa0", " ")).strip()
        if name and raw.startswith(name):
            raw = raw[len(name):].strip()
        m = re.search(r"\bThis (?:bill|joint resolution) (.+?)(?<![ (][A-Z])(?:\.\s|\.$)", raw)
        if m:
            does = m.group(1)
            # Cut a long sentence at a clause: "excludes from gross income certain damages received by an individual due to
            # any sexual act or sexual contact and establishes ..." -> before " and establishes".
            if len(does) > 120:
                cut = re.search(r"^(.{40,120}?)(?:,| and (?=[a-z]+s\b)| including\b| if\b| unless\b)", does)
                does = cut.group(1) if cut else does[:117].rsplit(" ", 1)[0] + "…"
    if name and does:
        return f"the {name}, which {does}" if not re.match(r"the\b", name, re.I) else f"{name}, which {does}"
    if does:
        return f"a bill that {does}"
    if name:
        return f"the {name}" if not re.match(r"the\b", name, re.I) else name
    off = next((text(t.findtext("title")) for t in b.findall("titles/item") if (t.findtext("titleType") or "").startswith("Official Title as Introduced")), "")
    off = re.sub(r"^(?:A bill|An act|An Act)?\s*to\s+", "", off, flags=re.I).rstrip(".")
    off = re.sub(r",? and for other purposes$", "", off)
    return f"a bill to {off[:117].rsplit(' ', 1)[0] + '…' if len(off) > 120 else off}" if off else ""


def committee_name(n):
    """"Veterans' Affairs Committee", "House Committee on Veterans' Affairs" -> "Veterans' Affairs"; the House's own
    "House Administration Committee" keeps its "House"."""
    n = text(n)
    n = re.sub(r"^(?:House |Senate )?Committee on (?:the )?", "", n)
    n = re.sub(r" Committee$", "", n)
    return re.sub(r" \((?:Permanent )?Select\)$", "", n)  # "Intelligence (Permanent Select)"


BUDGET = re.compile(r"^(?:Making (?:further )?(?:continuing |consolidated |emergency supplemental |supplemental |)appropriations|"
                    r"Making appropriations)|\bAppropriations Act, \d{4}|Continuing Appropriations|"
                    r"provide for reconciliation pursuant to", re.I)
AMENDMENT = re.compile(r"Proposing an amendment to the Constitution of the United States", re.I)


# ---- one bill ------------------------------------------------------------------------------------------------------

ROUTINE_LINE = re.compile(
    r"^(?:Motions? to reconsider laid on the table|DEBATE - |Considered under (?:suspension|the provisions of rule)|"
    r"Consideration by House|.*moved to suspend the rules|At the conclusion of debate|POSTPONED PROCEEDINGS|"
    r"The previous question was ordered|Considered as unfinished business|Message on (?:Senate|House) action sent|"
    r"Considered by Senate\.|Measure laid before Senate|Motion to proceed to (?:consideration of )?measure (?:made|considered)|"
    r"Cloture motion (?:on .*?)?presented|Cloture motion on the measure presented|Under the order of .* the motion to proceed was withdrawn|"
    r"The House (?:resolved|rose)|House resolved itself|The Speaker designated|The House rose from|Committee of the Whole House .* rises|"
    r"GENERAL DEBATE|The Chair (?:announced|laid before)|Pursuant to clause|UNFINISHED BUSINESS|"
    r"Sponsor introductory remarks|Rule provides for|Rules Committee Resolution|Mr\.|Ms\.|Mrs\.)", re.I)
AMEND_MSG = re.compile(r"(?:House|Senate) amendments? to (?:the )?(?:Senate|House) (?:bill|joint resolution|amendments?)|"
                       r"concur in the (?:House|Senate) amendment|(?:House|Senate) message to accompany|"
                       r"with (?:the|an) (?:House|Senate) amendment|agree(?:d)? (?:with an amendment )?to the (?:House|Senate) amendment", re.I)
# Paperwork and debate that come with a real step: left out of the history.
NOISE_CODES = {"H38310", "H30000", "H37220", "H37210", "H35000", "H32700", "H32050", "H32341", "H32020", "H32600", "H8A000",
               "H30300", "H41931", "H41400", "H40142", "H40140", "H40150", "H42831", "H40200", "H1L210", "H8B000"}
NOISE = re.compile(
    r"^(?:DEBATE - |GENERAL DEBATE|POSTPONED PROCEEDINGS|UNFINISHED BUSINESS|ORDER OF BUSINESS|Rule provides for|"
    r"Message on (?:Senate|House) action|Considered by Senate|Measure laid before Senate|Motion to proceed to measure considered|"
    r"Motion to proceed to consideration of measure made|Cloture motion .*presented|Star Print ordered|"
    r"Motion by Senator .* made in Senate|Motions? to reconsider laid on the table|Considered as unfinished business|"
    r"The previous question was ordered|Pursuant to a previous order of the House|The House resolved|House resolved itself|"
    r"The House rose|Committee of the Whole House on the state of the Union rises|On motion that the committee rise|"
    r"At the conclusion of debate|Considered under (?:suspension|the provisions of rule)|Consideration by House|"
    r"(?:Mr|Ms|Mrs)\. .{2,40}? (?:moved|asked unanimous consent)|Conference papers:|Under the order of .* withdrawn|"
    r"Cloture motion on .* withdrawn|The Speaker designated|The Chair announced|MODIFICATION TO CONFEREES|POSTPONED CONSIDERATION|"
    r"The Chair directed the Clerk|Conference report considered in Senate|The committee substitute withdrawn)", re.I)
# Placed on a calendar: on the floor.
CAL = re.compile(r"^Placed on (?:the )?(?:Union|House|Senate Legislative|Private) Calendar|Placed on Senate Legislative Calendar|"
                 r"Read the second time\. Placed on Senate Legislative Calendar|Placed on the Corrections Calendar|"
                 r"Placed on the Discharge Calendar", re.I)


def record(congress, p, b):
    session = P.session_of_congress(congress)
    btype = b.findtext("type")
    origin = "S" if btype in ("S", "SJRES") else "H"
    other = OTHER[origin]
    title, official = titles(b)
    amendment = btype in ("HJRES", "SJRES") and bool(AMENDMENT.search(f"{official} {title}"))
    acts = actions(b)

    # One line per event: a Library of Congress line and the House's or Senate's own line saying the same thing are one.
    seen, lines = {}, []
    for a in acts:
        if not a["text"]:
            continue
        # (Congress.gov's wording doubles "the" before some subcommittees: "Referred to the The Subcommittee on ...".)
        a["text"] = re.sub(r"\b([Tt]he)\s+The\b", r"\1", CR_REF.sub("", a["text"]).strip())
        k = (a["date"], norm(a["text"]))
        # (The Library's copy of a line sometimes leaves off the end of the Senate's: "Passed Senate with an amendment by
        # Voice Vote." and "... by Voice Vote. (text of amendment ...)". The longer one names the same event.)
        if k not in seen and len(k[1]) >= 25:
            k = next((x for x in seen if x[0] == a["date"] and isinstance(x[1], str) and len(x[1]) >= 25
                      and (x[1].startswith(k[1]) or k[1].startswith(x[1]))), k)
        # (The same roll call on two lines, the Library's and the House's own: one event.)
        rk = (a["date"], tuple(sorted((v[0], v[1]) for v in a["votes"]))) if a["votes"] else None
        if k not in seen and rk and rk in seen:
            k = rk
        if k in seen:
            first = seen[k]
            first["codes"].add(a["code"])
            if a["src"] == "L" and LOC_PREFIX.match(a["text"]):
                first["text"] = a["text"]  # the Library's wording names the house
            first["votes"] = first["votes"] or a["votes"]
            first["comm"] = first["comm"] or a["comm"]
            if a["src"] != "L":
                first["src"] = a["src"]
            continue
        a = dict(a, codes={a["code"]})
        seen[k] = a
        if rk:
            seen.setdefault(rk, a)
        lines.append(a)

    steps = []  # (date, house or "G", wording, kind)
    passed, failed = {}, set()
    pending = {"S": set(), "H": set()}  # committees the bill is in, by house
    refs, first_ref, reported, discharged = [], None, False, False
    place, where_h = "committee", origin
    presented = signed = vetoed = law = pocket = no_sign = False
    law_no, law_kind = "", ""
    both = amended_by = None
    second_change = None  # (the second house, the day) when it passed the bill with changes
    agree = set()       # houses that agreed to the same text after the second house changed it
    conf = set()        # houses that adopted the conference report
    overrides, sustained = set(), False
    votes, comm_votes = [], []
    into = None         # passed as part of another bill
    topic_comms = set()

    def add(d, h, w, k):
        # (Congress.gov doubles "the" before some subcommittees, in every copy of the line: "Referred to the The
        # Subcommittee on ...".)
        steps.append((d, h, re.sub(r"\b([Tt]he)\s+The\b", r"\1", w), k))

    for a in lines:
        d, t, codes = a["date"], a["text"], a["codes"]
        if (codes & NOISE_CODES or NOISE.search(t)) and not codes & PASS_CODES:
            continue
        if t.startswith("The Speaker appointed conferees"):
            if steps and steps[-1][2] == "The Speaker named the House's conferees" and steps[-1][0] == d:
                continue
            t = a["text"] = "The Speaker named the House's conferees"
        h = "H" if a["src"] == "H" else "S" if a["src"] == "S" else ("H" if re.search(r"\bin House\b|House actions|^Introduced in House", t) else "S" if re.search(r"\bin Senate\b|Senate actions|^Introduced in Senate", t) else origin)
        H = HOUSE[h]
        body = LOC_PREFIX.sub("", t).strip()
        kind = "other"
        if codes & {"1000", "Intro-H"} or codes & {"10000", "Intro-S"}:
            add(d, h, f"Introduced in the {H}", "intro")
            continue
        if re.match(r"(?:Received in the (?:Senate|House)|Received in the Senate and)", t) and not re.search(r"referred", t, re.I):
            # (Its place on the calendar kept in the line: build_data.py's second_reports() reads it, "c", so H.R. 755 of the
            # 119th, "Received in the Senate. Read twice. Placed on Senate Legislative Calendar under General Orders.",
            # isn't read as held at the desk, "Next: the Senate sends it to a committee"; 2026-12-07.)
            add(d, h, f"Received in the {H}" + (" and read twice" if "read twice" in t.lower() else "")
                + ("; placed on the calendar" if CAL.search(t) else ""), "received")
            if passed.get(OTHER[h]) is not None:
                where_h = h
            if CAL.search(t):
                place = "floor"
            continue
        # Referrals: the committees the action names.
        if re.search(r"\breferred to\b|\breferred jointly\b|\bsequentially referred\b", t, re.I) and not re.search(r"Subcommittee", t) \
                and not re.match(r"Motion|Motion by|.*with instructions", t):
            names = [committee_name(c) for c in a["comm"] if not re.search(r"Subcommittee", c)] or \
                    [committee_name(m) for m in re.findall(r"Committee on ([A-Z][\w,'’ ]+?)(?:[,.;]| and in addition| for a period|$)", t)]
            for c in names:
                if c and c not in pending[h]:
                    pending[h].add(c)
                    refs.append((h, c))
                    if first_ref is None and h == origin:
                        first_ref = c
            if names:
                place, where_h = "committee", h
            add(d, h, t, "ref")
            continue
        if re.match(r"Referred to the Subcommittee", t):
            add(d, h, t, "subref")
            continue
        m = re.search(r"Ordered to be Reported.*?(?:Yeas and Nays|recorded vote)[:.]?\s*:?\s*(\d+)\s*-\s*(\d+)", t, re.I)
        if m and a["comm"]:
            comm_votes.append([h, "C", committee_name(a["comm"][0]), d, int(m.group(1)), int(m.group(2)), []])
        # (A full committee's markup by voice, "Ordered to be Reported (Amended) by Voice Vote.", about 230 a Congress, was in
        # no vote and so not in History: a voice vote, "VP". Subcommittees' "Forwarded ... by Voice Vote" stay lines.)
        elif re.match(r"Ordered to be Reported\b.*\bby Voice Vote\b", t, re.I) and a["comm"]:
            comm_votes.append([h, "C", committee_name(a["comm"][0]), d, 0, 0, [], "VP"])
        # A committee that voted to report the bill ("Ordered to be Reported", the markup's last step) is done with it,
        # though its written report may come months later or never (2026-12-04, the owner: H.R. 3168 of the 119th read
        # "In committee" on the issue pages while its status said "Committee voted to approve it"; 163 such bills in the
        # 119th). The bill leaves that committee here (the House's "Ordered to be Reported ...", the Senate's "Committee on X.
        # Ordered to be reported ..."); the report line, when it comes, changes nothing more.
        if re.search(r"\bOrdered to be Reported\b", t, re.I) and not re.match(r"Motion", t):
            names = [committee_name(c) for c in a["comm"] or [] if not re.search(r"Subcommittee", c)]
            for c in names:
                pending[h].discard(c)
                topic_comms.add(c)
            if names:
                reported = True
                if not pending[h] and place == "committee" and where_h == h:
                    place, where_h = "floor", h
        if codes & {"5000", "14000", "14900", "H12200", "H12300"} or re.match(r"(?:Reported (?:\(Amended\) |with amendments? |without amendment )?by|Committee on .*\. Reported by)", t):
            reported = True
            for c in a["comm"] or []:
                pending[h].discard(committee_name(c))
                topic_comms.add(committee_name(c))
            if not a["comm"]:
                pending[h].clear()
            if not pending[h]:
                place, where_h = "floor", h
            add(d, h, t, "report")
            continue
        if codes & {"5500", "14500"} or re.search(r"\bdischarged\b", t) and re.search(r"Committee", t) and not re.match(r"Motion", t):
            if re.search(r"Subcommittee", t) and not re.search(r"Committee on .* discharged", t):
                add(d, h, t, "subref")
                continue
            discharged = True
            for c in a["comm"] or []:
                pending[h].discard(committee_name(c))
            if not a["comm"]:
                pending[h].clear()
            if not pending[h]:
                place, where_h = "floor", h
            add(d, h, t, "discharge")
            continue
        if CAL.search(t):
            if not (passed.get(h) is not None):
                place, where_h = "floor", h
                pending[h].clear()
            add(d, h, t, "calendar")
            continue
        # Passage and failure, by the Library's codes.
        if codes & {"8000", "17000"}:
            ph = "H" if "8000" in codes else "S"
            passed[ph] = d
            failed.discard(ph)
            changed = bool(re.search(r"with (?:an )?amendments?|, as amended|in the nature of a substitute", body, re.I)) and \
                not re.search(r"without amendment", body, re.I)
            # The House's passage line doesn't always say it amended the bill; the messages after it do ("House amendment
            # to Senate bill", "motion to concur in the House amendment": S. 1383 of the 119th).
            if ph != origin and not changed:
                changed = any(x["date"] >= d and AMEND_MSG.search(x["text"]) for x in lines if x is not a)
            add(d, ph, f"PASSED {HOUSE[ph].upper()}: {body}", "pass")
            if ph != origin and passed.get(origin) is not None:
                if changed:
                    amended_by = ph
                    where_h, place = origin, "desk"
                    second_change = second_change or (ph, d)
                else:
                    both = True
                    amended_by = None
            elif ph == origin:
                where_h, place = other, "committee"
            _vote(a, ph, votes, congress, "Passage")
            continue
        if codes & {"9000", "18000"}:
            fh = "H" if "9000" in codes else "S"
            failed.add(fh)
            add(d, fh, f"FAILED IN THE {HOUSE[fh].upper()}: {body}", "fail")
            _vote(a, fh, votes, congress, "Passage (failed)")
            continue
        # Resolving differences between the houses.
        if a["type"] == "ResolvingDifferences" or codes & {"19500", "20500", "21000", "23000"}:
            if re.search(r"conference report", body, re.I) and re.search(r"Agreed to|agreed to conference report|Senate agreed to conference", body) \
                    and not re.search(r"instruct|close portions|motion to recommit", body, re.I):
                conf.add(h)
                add(d, h, f"The {H} agreed to the conference report: {body}" if not body.startswith(("Conference report agreed", "Senate agreed")) else body, "ccr")
                _vote(a, h, votes, congress, "Conference report")
                if conf >= {"S", "H"}:
                    both = True
                    amended_by = None
                continue
            if re.search(r"disagree|request a conference|appointed conferees|\binsists?\b|instruct", body, re.I):
                add(d, h, body, "conf")
                continue
            if re.search(r"\b(?:agree|agreed|concur|concurred) (?:in |to )?(?:with an amendment )?(?:to )?the (?:Senate|House) [Aa]mendment", body) \
                    and re.search(r"Agreed to|Senate agreed|Senate concurred|agreed to in Senate|without objection|by voice vote|by Unanimous Consent|by Yea-Nay", body) \
                    and not re.search(r"\bFailed\b|\brejected\b|not agreed", body):
                with_more = bool(re.search(r"with an amendment|with amendments?|with a further amendment", body))
                add(d, h, body, "concur" if not with_more else "amendback")
                _vote(a, h, votes, congress, "Agreeing to the other house's changes")
                if with_more:
                    amended_by = h
                    where_h, place = OTHER[h], "desk"
                else:
                    both = True
                    amended_by = None
                continue
            if re.search(r"disagree|request a conference|appointed conferees|insist", body, re.I):
                add(d, h, body, "conf")
                continue
            if ROUTINE_LINE.search(body):
                continue
            add(d, h, body, "other")
            continue
        if "28000" in codes or "E20000" in codes or t.startswith("Presented to President"):
            presented = True
            both = True
            add(d, "G", "Presented to the President", "sent")
            continue
        if t.startswith("Signed by President"):
            signed = True
            if a["src"] == "W":
                # (The White House's statement, white_house(): a law, its number not yet known.)
                law, law_kind = True, law_kind or "Public"
                add(d, "G", "SIGNED BY THE PRESIDENT" + wh_note(t), "signed")
            else:
                add(d, "G", "SIGNED BY THE PRESIDENT", "signed")
            continue
        m = re.match(r"Became (Public|Private) Law No: (\d+-\d+)", t)
        if m:
            law, law_kind, law_no = True, m.group(1), m.group(2)
            if re.search(r"without (?:the )?(?:President's )?signature", t, re.I):
                no_sign = True
            add(d, "G", f"Became {m.group(1)} Law {m.group(2)}" + (" without the President's signature" if no_sign else ""), "law")
            continue
        if re.match(r"Pocket Vetoed by President", t):
            pocket = vetoed = True
            add(d, "G", "Pocket vetoed by the President (Congress had adjourned)", "vetoed")
            continue
        if t.startswith("Vetoed by President"):
            vetoed = True
            add(d, "G", "VETOED by the President" + (wh_note(t) if a["src"] == "W" else ""), "vetoed")
            continue
        if a["type"] == "Veto" or codes & {"32000", "33000", "34000", "35000"}:
            # (The vote's own count decides, where the line gives one: two-thirds of those voting carries it. 2026-12-18,
            # H.R. 185: the House's 415-5 override, written "... notwithstanding. Passed by the Yeas and Nays: (2/3
            # required): 415 - 5", was shown as a failed override, and the bill as "Veto stands" though both houses had
            # overridden it.)
            tally = re.search(r"\(2/3 required\):\s*(\d+)\s*-\s*(\d+)|Yea-Nay Vote\.\s*(\d+)\s*-\s*(\d+)", body)
            carried = None
            if tally:
                y, nn = (int(x) for x in (tally.group(1) or tally.group(3), tally.group(2) or tally.group(4)))
                carried = y > 0 and 3 * y >= 2 * (y + nn)
            if carried is True or carried is None and re.search(
                    r"objections of the President to the contrary notwithstanding\.? (?:Passed|Agreed)|Passed (?:House|Senate) over veto", body) \
                    and not re.search(r"Failed", body):
                overrides.add(h)
                add(d, h, f"The {H} voted to override the veto: {body}", "override")
                _vote(a, h, votes, congress, "Veto override")
            elif carried is False or carried is None and re.search(
                    r"Failed of passage .* over veto|objections of the President to the contrary notwithstanding\.? Failed|over veto.*Failed|Failed.*over veto", t):
                sustained = True
                add(d, h, f"The {H} failed to override the veto: {body}", "sustain")
                _vote(a, h, votes, congress, "Veto override (failed)")
            elif re.search(r"refer the bill and (?:the )?accompanying veto message|veto message .* referred", body, re.I) and re.search(r"Agreed|agreed", body):
                sustained = True
                add(d, h, f"The {H} sent the veto message to committee: {body}", "sustain")
                _vote(a, h, votes, congress, "Referring the veto")
            elif not ROUTINE_LINE.search(body):
                add(d, h, body, "other")
            continue
        mm = re.match(r"Senate incorporated this measure in ((?:H\.R\.|S\.|H\.J\.Res\.|S\.J\.Res\.) ?\d+)", t)
        if mm:
            into = re.sub(r"[ .]", "", mm.group(1)).upper()
            add(d, h, t, "into")
            continue
        # The Senate's cloture votes and motions to proceed; other floor lines as written.
        if a["votes"] and own_vote(a):
            label = "Cloture (ending debate)" if re.search(r"cloture", t, re.I) else "Motion to proceed" if re.search(r"motion to proceed", t, re.I) else "Floor vote"
            add(d, h, t, "cloture" if label.startswith("Cloture") else "other")
            _vote(a, h, votes, congress, label)
            continue
        if ROUTINE_LINE.search(t):
            continue
        add(d, h, t, kind)

    # The 115th Congress's records (2017-18) have no "Became Public Law No:" line, only "Signed by President." and the
    # law in <laws> (HR 1, the Tax Cuts and Jobs Act: 115-97): 113 laws read as only presented. The law is the record's
    # <laws> item, dated by the signature (else the override, else the bill's last step). Only for a bill that itself went
    # to the President: a bill whose text another bill enacted names that law too (HR 766 of the 119th, the SEWER Act, never
    # out of committee: "119-120").
    if not law and (signed or presented or overrides):
        it = next((x for x in b.findall("laws/item") if (x.findtext("number") or "").strip()), None)
        if it is not None:
            law, law_no = True, it.findtext("number").strip()
            law_kind = "Private" if "private" in (it.findtext("type") or "").lower() else "Public"
            day = max([s[0] for s in steps if s[3] == "signed"] or [s[0] for s in steps if s[3] == "override"]
                      or [s[0] for s in steps] or [""])
            add(day, "G", f"Became {law_kind} Law {law_no}", "law")

    # Signed, and the record gives no law number yet (days to weeks later): it's law that day (2027-01-02: 106 bills signed
    # in late December still showed "On the President's desk").
    if signed and not law and not vetoed:
        law = True
        law_kind = "Private" if re.match(r"(?:An act )?for the relief of\b", b.findtext("title") or "", re.I) else "Public"
    # "Presented to President" on a bill neither house ever passed is a clerk's slip (2027-01-02, H.R. 2280 of the 119th,
    # never out of committee: GovInfo's file said so after Congress.gov had taken the line down).
    if presented and not passed and not (signed or vetoed or law):
        presented = both = False
        steps[:] = [x for x in steps if not (x[1] == "G" and x[3] == "sent")]
    # Laws and vetoes. A veto stands unless both houses overrode it.
    overridden = vetoed and overrides >= {"S", "H"}
    if law and vetoed and not overridden:
        overridden = True  # the record names the law; the override lines may be missing
    # Both houses overrode it: it's law that day, before the record names a law number (2026-12-17, H.R. 185: the House
    # overrode 415-5 and the Senate 98-1 the same day; "Became Public Law" comes days later).
    fresh = overridden and not law
    if fresh:
        law = True
        day = max(s[0] for s in steps if s[3] == "override")
        add(day, "G", "Became law over the President's veto (Congress.gov hasn't given it a law number yet)", "law")
    both = bool(both or presented or law or vetoed) and not (amended_by and not presented and not law and not vetoed)
    if amendment:
        stage = 3 if (both or (passed.get("S") and passed.get("H"))) else 2 if passed else None
    elif law:
        stage = 5
    elif vetoed:
        stage = 6
    elif presented:
        stage = 4
    elif both:
        stage = 3
    elif passed:
        stage = 2
    else:
        stage = None
    passed_h = set(passed)
    if stage is not None and stage >= 3:
        passed_h = {"S", "H"}
    if stage is None:
        stage = 1 if (place == "floor" and where_h == origin) or origin in failed else 0
    # Passed both houses in different versions (2026-11-29, HR 2347 of the 119th: the House passed it in April, the Senate
    # with its own text in November): the house whose changes the other must still agree to, and whether a conference
    # committee has been asked for since. Still stage 2 (the shared stages, the odds), with this beside it.
    differ = amended_by if stage == 2 and amended_by and len(passed) == 2 else None
    last_pass = max([s[0] for s in steps if s[3] in ("pass", "amendback")] or [""])
    in_conf = bool(differ) and any(s[3] == "conf" and s[0] >= last_pass for s in steps)
    # Its text replaced by the second house (a "vehicle", rewrite_of()): [that house, the day, the earlier version in a few
    # words]. Kept once the first house agrees (stage 3 and on); never on a bill that passed one house only.
    rewrite = None
    if second_change and not amendment and (differ or stage >= 3):
        yes, was, _ = rewrite_of(b, origin)
        if yes:
            rewrite = [second_change[0], second_change[1], was]

    narrow = P.narrow_kind(f"{official} {title}", text(b.findtext("policyArea/name")))
    policy = text(b.findtext("policyArea/name"))
    subj = subjects(b)
    # Words in the titles, and in the CRS's subject terms; an omnibus bill's dozens of terms count for a topic only when
    # three of them name it.
    words = f"{title} {official} {' '.join(subj) if len(subj) <= 8 else ''}"
    many = len(subj) > 8
    topics = list(dict.fromkeys((["const"] if amendment else []) + ([P.POLICY_TOPICS[policy]] if policy in P.POLICY_TOPICS else []) +
                                [k for k, rx in P.TOPIC_WORDS.items() if rx.search(words) or (many and sum(1 for x in subj if rx.search(x)) >= 3)]))
    if amendment and not title.lower().startswith(("proposing", "constitutional amendment")):
        title = f"Constitutional amendment: {title[:1].lower() + title[1:]}" if title else "Constitutional amendment"
    budget = bool(BUDGET.search(f"{official} {title}"))

    # Sponsor and cosponsors (withdrawn cosponsors left out).
    ms = members(congress)
    sp = b.find("sponsors/item")
    sponsor, district, sp_id = "—", 0, None
    if sp is not None:
        sp_id = sp.findtext("bioguideId")
        sponsor = plain_name((ms.get(sp_id) or {}).get("name") or re.sub(r"^(?:Rep\.|Sen\.|Del\.|Resident Commissioner) ", "", re.sub(r"\s*\[.*\]$", "", text(sp.findtext("fullName")))))
        seat = seat_of(congress, sp_id, origin)
        district = int(re.sub(r"\D", "", seat.split(":")[1])) if seat else 0
        party = (sp.findtext("party") or "")[:1]
        if party in ("D", "R"):
            _PARTIES.setdefault(congress, {})[(origin, sponsor)] = party
    cos = []
    for c in b.findall("cosponsors/item"):
        if c.findtext("sponsorshipWithdrawnDate"):
            continue
        cid = c.findtext("bioguideId")
        n = (ms.get(cid) or {}).get("name")
        if not n:
            n = plain_name(re.sub(r"^(?:Rep\.|Sen\.|Del\.|Resident Commissioner) ", "", re.sub(r"\s*\[.*\]$", "", text(c.findtext("fullName")))))
        party = (c.findtext("party") or "")[:1]
        if party in ("D", "R"):
            _PARTIES.setdefault(congress, {})[(origin, n)] = party
        cos.append(n)

    # Every committee that had the bill (referred, reported an original measure, discharged), from the committees list.
    for c in b.findall("committees/item"):
        ch = {"House": "H", "Senate": "S"}.get(c.findtext("chamber") or "")
        acts_ = {(x.findtext("name") or "").lower() for x in c.findall("activities/item")}
        if not acts_ & {"referred to", "reported by", "reported original measure", "discharged from", "markup by"}:
            continue  # (a committee named only in a motion to commit, or only in a hearing)
        if ch and (c.findtext("type") or "") != "Joint":
            refs.append((ch, committee_name(c.findtext("name"))))
            if first_ref is None and ch == origin:
                first_ref = committee_name(c.findtext("name"))
    where = HOUSE.get(where_h, HOUSE[origin])
    comm_now = sorted(pending[where_h])[0] if stage in (0, 2) and place == "committee" and pending.get(where_h) else None
    if stage == 0:
        desc = f"In the {where} {comm_now} Committee" if comm_now else f"In {where} committee"
    elif stage == 1:
        desc = f"Failed in the {HOUSE[origin]}" if origin in failed else f"On the {where} calendar"
    else:
        desc = {2: (f"Passed the {HOUSE[origin] if origin in passed_h else HOUSE[other]}"
                    + (f"; failed in the {HOUSE[other]}" if other in failed else "")
                    + (f"; changed by the {HOUSE[amended_by]}, back in the {HOUSE[OTHER[amended_by]]}" if amended_by and len(passed_h) == 2 else "")),
                3: "Passed both houses" + ("; goes to the states for ratification" if amendment else ""),
                4: "Presented to the President", 5: f"Became {law_kind or 'Public'} Law {law_no}".strip(),
                6: "Vetoed" + (" (pocket veto)" if pocket else "")}[stage]
    if into and stage < 3:
        desc = f"Passed as part of {into}"
        steps.append((steps[-1][0] if steps else "", "G", f"Its text went into {into}, which carried it forward", "into"))

    def dates(test, mode="last"):
        ds = sorted({s[0] for s in steps if test(s) and s[0]})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    action_dates = [s[0] for s in steps if s[0]]
    # The Senate committee's roll call on reporting it, from its written report (2026-12-02), in place of a tally the
    # actions gave for the same committee and day.
    for rv in report_votes(congress, b, lines):
        comm_votes = [v for v in comm_votes if (v[0], v[2], v[3]) != (rv[0], rv[2], rv[3])] + [rv]
    # The House committee's roll call on reporting it, named from its written report's table (2026-12-02).
    comm_votes = house_report_votes(congress, b, comm_votes)
    what = crs_summary(b)
    # An official title older than the CRS summary shown in "What it does" is dropped (2026-11-29, the owner): HR 2347 of the
    # 119th kept the House's "To amend the Internal Revenue Code of 1986 to exclude from gross income any damages ..." while
    # the Senate replaced its text with permitting reform, which the summary as passed by the Senate describes. The summary
    # says what the bill does now; a title of an earlier version can say something else. Only when the title itself changed
    # between versions, or the second house replaced the text (`rewrite`): a later summary alone isn't a reason (it dropped
    # accurate titles from about 1,100 bills, the owner, 2026-11-29).
    _, crs = crs_paragraphs(b)
    stale = bool(what[0]) and crs is not None and official and (rewrite or title_changed(b)) and \
        version_rank(crs.findtext("actionDesc") or "", origin) > version_rank(titles_kind(b), origin)
    url = text(b.findtext("legislationUrl"))
    rec = {
        "nums": [p], "base": [p], "prev": set(),
        "title": title or official or p, "summary": official if official and official != title and not stale else (title or official),
        "act": "", "lawCode": "", "law": None, "laws": [],
        "comms": sorted({f"{h} · {c}" for h, c in refs}), "topics": topics, "places": [], "narrow": narrow,
        "commFate": "passed" if reported or discharged or passed else "none", "mainTopic": topics[0] if topics else "",
        "local": "local" in topics, "senDeleg": False, "asmDeleg": False, "budget": budget,
        # A large bill's sections, for the national issues (issues.py's part_issues()): not shown, not published.
        "sections": crs_sections(b),
        "passedS": "S" in passed_h, "passedA": "H" in passed_h, "program": None,
        # (Both houses passed it, but the second changed it: it's "passed" by that house, waiting on the first.)
        "stage": stage, "passedIn": (HOUSE[amended_by] if amended_by and len(passed_h) == 2 else HOUSE[origin] if origin in passed_h else HOUSE[other]) if stage == 2 else None,
        "chapter": law_no if stage == 5 and law_no and law_kind == "Public" else None,  # (private laws: their status says so)
        "veto": None, "memo": "", "vetoMemo": veto_message(congress, b) if stage == 6 else None,
        "simText": f"{title} {official} {' '.join(subj[:12])}",
        "comm": comm_now if stage == 0 else None,
        "first": min(action_dates, default=text(b.findtext("introducedDate")) or f"{session}-01-03"),
        "last": max(action_dates, default=text(b.findtext("introducedDate")) or f"{session}-01-03"),
        "cosp": len(cos),
        "keyDates": [
            dates(lambda s: s[3] in ("report", "discharge"), "first"),
            dates(lambda s: s[3] in ("pass", "concur", "ccr") and s[1] == "S", "all"),
            dates(lambda s: s[3] in ("pass", "concur", "ccr") and s[1] == "H", "all"),
            "",
            dates(lambda s: s[3] == "sent"),
            dates(lambda s: s[3] in ("law", "signed")) if stage == 5 else "",
            dates(lambda s: s[3] == "vetoed"),
        ],
        "votes": comm_votes + [v for i, v in enumerate(votes) if not any(w[0] == v[0] and w[3] == v[3] and w[4:6] == v[4:6] for w in votes[:i])],
        "firstComms": [(origin, first_ref, bool(reported or discharged or passed))] if first_ref else [],
        "vers": [{"p": p, "sponsor": sponsor, "district": district, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                  "statusDesc": desc, "committee": comm_now, "link": url,
                  "actions": [[s[0], s[2]] for s in steps]}],
        "differ": differ, "conf": in_conf, "rewrite": rewrite,
        # How different the two houses' versions are (states/us/differ.py, 2026-12-05): from the two texts, once fetch.py
        # has read them; a bill whose text the second house replaced (rewrite) "rewrote" whatever the words say.
        "differHow": differ_how(congress, b, differ, origin, rewrite),
        "_sponsor": sp_id, "_official": official, "_into": into, "_ident": identical(congress, b),
    }
    if law_kind == "Private" and not narrow:
        rec["narrow"] = "person"
    if stage == 5 and law_kind == "Private":
        rec["vers"][0]["statusDesc"] = f"Became Private Law {law_no}"
    if overridden and stage == 5 and not fresh:
        steps.append((max(s[0] for s in steps if s[3] == "override") if any(s[3] == "override" for s in steps) else rec["last"], "G", "Became law over the President's veto", "lawnote"))
        rec["vers"][0]["actions"] = [[s[0], s[2]] for s in steps]
    return rec, what


def _vote(a, h, votes, congress, label):
    """The action's roll call: member by member when downloaded, else its tally from the wording; none for a voice vote.
    A Senate tie the Vice President broke (H.R. 1 of the 119th, 51-50) is shown as the senators' 50-50, with a note: the
    Vice President isn't a senator, and a tally above the Senate's 100 seats would be a misreading."""
    tally = None
    for chamber, rollno, url, _, _ in a["votes"]:
        if ("H" if chamber.startswith("House") else "S") != h:
            continue
        name = vote_file(chamber, url)
        r = roll(congress, name) if name else None
        if r:
            tally = r
            break
        m = TALLY.search(a["text"])
        if m:
            tally = (int(m.group(1)), int(m.group(2)), [])
            break
    if tally is None and not a["votes"]:
        m = TALLY.search(a["text"])
        if m:
            tally = (int(m.group(1)), int(m.group(2)), [])
    if tally is None:
        return
    yes, no, listed = tally[:3]
    tie = ["TIE", "VP"] in listed
    listed = [x for x in listed if x != ["TIE", "VP"]]
    if h == "S" and (tie or yes + no > 100):
        yes = min(yes, 100 - no)
        label += " (the Vice President broke a tie)"
    votes.append([h, "F", label, a["date"], yes, no, listed])


# ---- a Congress -----------------------------------------------------------------------------------------------------

ORDER = {"HR": 0, "HJRES": 1, "S": 2, "SJRES": 3}


# Congressional Review Act resolutions: "providing for congressional disapproval under chapter 8 of title 5".
CRA = re.compile(r"congressional disapproval under chapter 8 of title 5", re.I)
CRA_LINE = ("A Congressional Review Act resolution: if both houses pass it and the President signs it, the rule named in its "
            "title is voided, and the agency can't issue a substantially similar rule without new authority from Congress.")


def load_session(session):
    """One Congress's bills: (records, number -> index, fetched time, delegation)."""
    if session in _CACHE:
        return _CACHE[session]
    congress = P.congress_of(session)
    recs, texts = [], {}
    for p, b in raw_bills(congress):
        rec, what = record(congress, p, b)
        recs.append(rec)
        if what and what[0]:
            texts[p] = {"statement": what[0], "label": what[1]}
        elif CRA.search(f"{rec['title']} {rec.get('_official') or ''}"):
            # (A Congressional Review Act resolution the CRS hasn't summarized yet: what any such resolution does, in the
            # site's own words. 2026-12-05, the owner: S.J.Res. 204 of the 119th had no "What it does".)
            texts[p] = {"statement": CRA_LINE, "label": "From the site's own explanation of Congressional Review Act resolutions (the Congressional Research Service hasn't summarized this one yet)."}
    recs.sort(key=lambda r: (ORDER[re.match(r"[A-Z]+", r["nums"][0]).group()], int(re.sub(r"\D", "", r["nums"][0]))))
    index = {r["nums"][0]: i for i, r in enumerate(recs)}
    link_into(recs, index)
    recs, texts = pair_identical(recs, texts)
    index = {n: i for i, r in enumerate(recs) for n in r["nums"]}
    link_earlier(session, recs)
    for r in recs:
        for k in ("_sponsor", "_official", "_into", "_ident"):
            r.pop(k, None)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    paths = glob.glob(os.path.join(folder(congress), "*.zip")) + glob.glob(os.path.join(folder(congress), "updates", "*.xml"))
    newest = max((os.path.getmtime(p) for p in paths), default=0)
    fetched = datetime.fromtimestamp(newest, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M") if newest else ""
    settle(recs, folder(congress))  # bills with no history yet: never dated in the future (states/undated.py)
    st = STATS.pop(congress, None)
    if st:
        print(f"  {congress}th Congress: Senate committee roll calls from reports: {st['report votes']} "
              f"({st['report votes named']} named; {st['report names not matched']} names not matched, "
              f"{st['report votes on another day']} tallies of another day left out)")
        print(f"  {congress}th Congress: House committee roll calls in reports' tables: {st['house report votes']} "
              f"({st['house report votes named']} named; {st['house report votes matching no tally']} matching no tally, "
              f"{st['house report votes not adding up']} whose marks don't add up, "
              f"{st['house report names not matched']} with a name not matched)")
    # (A vote the record says failed with more yeas than nays, short of what the question needs: states/vote_result.py.)
    from states import vote_result
    for r in recs:
        vote_result.mark(r, "us")
    out =(recs, index, fetched, {"SENATE": [], "ASSEMBLY": []})
    _CACHE[session] = out
    return out


def identical(congress, b):
    """The bills in the other house that the Congressional Research Service marks as identical to this one (relatedBills,
    relationshipDetails "Identical bill"), in the same Congress. (Identical bills in the same house, mostly a bill
    introduced again, aren't companions: left out.)"""
    mine = "S" if b.findtext("type") in ("S", "SJRES") else "H"
    out = []
    for it in b.findall("relatedBills/item"):
        if "Identical bill" not in {x.findtext("type") for x in it.findall("relationshipDetails/item")}:
            continue
        t = it.findtext("type") or ""
        if it.findtext("congress") != str(congress) or t not in PREFIX:
            continue
        if ("S" if t in ("S", "SJRES") else "H") != mine:
            out.append(PREFIX[t] + (it.findtext("number") or ""))
    return out


RANK = {5: 7, 6: 6}  # (a law beats a veto)


def pair_identical(recs, texts):
    """Companion bills, the same bill introduced in each house, as one record, as New York's identical Senate and
    Assembly bills are: those the Congressional Research Service marks "Identical bill" (in either bill's file: about one
    pair in fifteen is marked on one side only). The lead is the number that got further (stage, then the latest
    action); each number keeps its own sponsor, history and status as a version, and its floor votes say which number
    they were on. A group with more than one bill that reached the President stays apart (none in 2021-26), so no law
    or veto is lost."""
    by = {r["nums"][0]: r for r in recs}
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in recs:
        for o in r["_ident"]:
            if o in by and o != r["nums"][0]:
                parent[find(r["nums"][0])] = find(o)
    groups = defaultdict(list)
    for n in parent:
        groups[find(n)].append(by[n])
    merged = {}
    for g in groups.values():
        if len(g) < 2 or sum(1 for r in g if r["stage"] >= 4) > 1:
            continue
        g.sort(key=lambda r: (RANK.get(r["stage"], r["stage"]), r["last"]), reverse=True)
        lead, rest = g[0], g[1:]
        # Each bill's own passages, kept on its versions; passed both houses only where one bill did (the owner,
        # 2026-12-05): the lead's own flags stay, and a House bill the House passed with a Senate one the Senate passed,
        # neither taken up by the other chamber, is marked "stalledPair" (states/twins.py's stalled()).
        from states import twins as TW
        for r in g:
            for v, p in zip(r["vers"], TW.passes(r)):
                v["passes"] = p
        if TW.stalled(lead, {"vers": [v for r in rest for v in r["vers"]]}):
            from states import roadfacts as RF
            lead["stalledPair"] = [RF.copy_facts(lead), RF.copy_facts(next(r for r in rest if any(TW.passes(r))))]
        for r in rest:
            p = r["nums"][0]
            # (Each of its votes says whose it is: vote[9], states/twins.py's of_bill(); the floor's once said it in its
            # motion, "on passage of S 123", and committee votes not at all.)
            lead["votes"] += [TW.of_bill(v, p) for v in r["votes"]]
            lead["vers"] += r["vers"]
            lead["nums"].append(p)
            lead["comms"] = sorted(set(lead["comms"]) | set(r["comms"]))
            lead["topics"] += [t for t in r["topics"] if t not in lead["topics"]]
            lead["first"] = min(lead["first"], r["first"])
            lead["last"] = max(lead["last"], r["last"])
            lead["cosp"] = max(lead["cosp"], r["cosp"])
            if lead["nums"][0] not in texts and p in texts:
                texts[lead["nums"][0]] = texts[p]
            texts.pop(p, None)
            merged[p] = lead
        lead["base"] = lead["nums"]
    return [r for r in recs if r["nums"][0] not in merged], texts


def link_into(recs, index):
    """A bill whose text went into another ("Senate incorporated this measure in H.R. 2670"): the host gets a line naming
    it. (The Senate's "struck all after the Enacting Clause and substituted the language of S. 2226" says the same on
    the host's side.)"""
    for r in recs:
        host = r.get("_into")
        if host and host in index:
            h = recs[index[host]]
            when = r["last"]
            h["vers"][0]["actions"].append([when, f"Carries the text of {r['nums'][0]}, which the Senate put into it"])
            h["vers"][0]["actions"].sort(key=lambda a: a[0])


_KEYS = {}


def _key(title):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\b(?:of|act)\s+\d{4}\b", "", (title or "").lower()))).strip()


def link_earlier(session, recs):
    """The same bill in the Congress before: the same title (four words or more, the year in "Act of 2023" aside) and
    the same sponsor, or the same title when only one bill in each Congress has it. Never laws, appropriations or
    naming bills (the same post office can be named twice; budget bills share titles every year)."""
    prev = session - 2
    if prev not in sessions():
        return
    old = load_session(prev)[0]
    by = defaultdict(list)
    for r in old:
        if r["stage"] == 5 or r["budget"] or r["narrow"]:
            continue
        by[_key(r["title"])].append(r)
    count = Counter(_key(r["title"]) for r in recs)
    for r in recs:
        if r["budget"] or r["narrow"]:
            continue
        k = _key(r["title"])
        if len(k.split()) < 4 or k not in by:
            continue
        hits = by[k]
        mine = {v["sponsor"] for v in r["vers"]}  # (companions: either number's sponsor)
        same = [o for o in hits if mine & {v["sponsor"] for v in o["vers"]}]
        if same:
            r["prev"].add((prev, same[0]["nums"][0]))
        elif len(hits) == 1 and count[k] == 1:
            r["prev"].add((prev, hits[0]["nums"][0]))


def meeting_kind(t):
    """The API's meeting type in the page's words: "markup" for a vote on bills (the House's "Markup", the Senate's
    "Business Meeting" or "Executive Session"), "hearing", or "" (another kind of meeting)."""
    return "markup" if re.search(r"markup|business meeting|executive session", t, re.I) else \
        "hearing" if re.search(r"hearing", t, re.I) else ""


def meeting_name(n):
    """"Senate Aging (Special)" -> "Senate Aging Committee"; "House Natural Resources Subcommittee on Indian and Insular
    Affairs" as written."""
    n = re.sub(r"\s*\((?:Special|Select|Permanent Select|Joint)\)", "", text(n))
    # "Committee on House Administration" (its own name, as Congress.gov writes it) -> "House Administration Committee",
    # like every other: the page reads the house from the first word.
    n = re.sub(r"^Committee on ((?:House|Senate) .+)$", r"\1 Committee", n)
    return n if re.search(r"committee\b", n, re.I) else f"{n} Committee"


def _comm_key(n):
    """A committee's name without the words the two sources write differently: "Senate Aging (Special)" and "Senate
    Aging" -> "aging"."""
    return " ".join(w for w in re.findall(r"[a-z]+", n.lower())
                    if w not in ("senate", "house", "committee", "special", "select", "permanent", "joint", "on", "the", "and", "of"))


FLOOR_NUM = {"H.R.": "HR", "S.": "S", "H.J.Res.": "HJRES", "S.J.Res.": "SJRES"}


def house_floor(session, out):
    """The House floor schedule (data/us/floor.json, from states/us/fetch.py's floor()): bills that "may be considered"
    in a week, under suspension of the rules or a rule. The schedule names the week, not the day, so each bill is
    "listed" on every weekday of its week still to come (states/floorcal.py): ["House floor", day, "floor", "listed"].
    House resolutions (rules, H. Res.) aren't records; items taken off the schedule are left out."""
    from datetime import date, timedelta
    from states import floorcal
    try:
        weeks = json.load(open(os.path.join(P.DATA, "floor.json"))).get("weeks", {})
    except (OSError, ValueError):
        weeks = {}
    if session != max(sessions()):
        return
    since = floorcal.since(P.TIMEZONE)
    for wk, items in weeks.items():
        days = [(date.fromisoformat(wk) + timedelta(days=i)).isoformat() for i in range(5)]
        for it in items:
            m = re.fullmatch(r"(H\.R\.|S\.|H\.J\.Res\.|S\.J\.Res\.) ?(\d+)", it.get("num", ""))
            if not m or it.get("removed"):
                continue
            for d in days:
                if d >= since:
                    floorcal.add(out, FLOOR_NUM[m[1]] + m[2], floorcal.entry("House", f"{d}T00:00:00", listed=True))
    # The Senate's unanimous-consent orders naming a day for a vote (fetch.py's senate_orders(), senate_floor.json): a
    # vote set for that day.
    try:
        orders = json.load(open(os.path.join(P.DATA, "senate_floor.json"))).get("orders") or {}
    except (OSError, ValueError):
        orders = {}
    for num, d in orders.items():
        if d >= since:
            floorcal.add(out, num, floorcal.entry("Senate", f"{d}T00:00:00"))


def agendas(session):
    """Bills on upcoming committee meetings (data/us/meetings.json, from states/us/meetings.py): bill -> [[committee,
    "2026-12-02T10:00:00" (Eastern time, as the page shows it), "markup" | "hearing" | ""], ...]. Canceled and postponed
    meetings are left out; the current Congress only."""
    out = defaultdict(list)
    house_floor(session, out)
    path = os.path.join(P.DATA, "meetings.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    meets = dict(d.get("meetings") or {}) if d.get("congress") == P.congress_of(session) else {}
    # The Senate's own schedule (senate.gov's hearings.xml, states/us/meetings.py's senate_schedule()) adds the Senate
    # meetings the API hasn't got yet: the same meeting is the same identifier (Congress.gov uses the Senate's) or the
    # same committee at the same time.
    spath = os.path.join(P.DATA, "senate_hearings.json")
    if P.congress_of(session) == CONGRESSES[-1]:
        same = lambda m: (m["date"][:16], _comm_key(" ".join(m.get("committees") or [])))
        have = {same(m) for m in meets.values()}
        for i, m in (json.load(open(spath)).get("meetings") or {}).items() if os.path.exists(spath) else []:
            if i not in meets and same(m) not in have:
                meets[i] = m
    for m in meets.values():
        if not m.get("bills") or not m.get("date") or re.search(r"cancel|postpon", m.get("status", ""), re.I):
            continue
        when = datetime.fromisoformat(m["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        # (A meeting whose committee Congress.gov sends without a name, 7 House markups of 2026-05-14, is named by its house
        # when the record has it ("House committee meeting" would read oddly: "House Committee"), else left out: an entry
        # named " Committee" failed data_check, 2026-12-09.)
        names = [meeting_name(c) for c in m.get("committees") or [] if text(c).strip()]
        name = " and ".join(names) or (f"{m['chamber'].title()} Committee" if (m.get("chamber") or "").lower() in ("house", "senate") else "")
        if not name:
            continue
        entry = [name, when.strftime("%Y-%m-%dT%H:%M:%S"), meeting_kind(m.get("type", ""))]
        # (Its video, where Congress.gov lists one before the meeting: the House's YouTube stream. "Livestream" on the page.)
        if m.get("videos") and when.date() >= datetime.now(ZoneInfo("America/New_York")).date():
            entry.append({"live": m["videos"][0]})
        for b in m["bills"]:
            if entry not in out[b]:
                out[b].append(entry)
    return dict(out)


def videos(session):
    """Recordings of past committee meetings, from Congress.gov's own record of each (meetings.json's `videos`: the House's
    YouTube, the Senate's senate.gov player): bill -> [["2026-04-29", "Senate Small Business Committee", "https://..."]].
    (Kept since 2026-12-03, so the bills of meetings before then have none.)"""
    path = os.path.join(P.DATA, "meetings.json")
    d = json.load(open(path)) if os.path.exists(path) else {}
    if d.get("congress") != P.congress_of(session):
        return {}
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    out = defaultdict(list)
    for m in (d.get("meetings") or {}).values():
        if not m.get("videos") or not m.get("bills") or not m.get("date") or re.search(r"cancel|postpon", m.get("status", ""), re.I):
            continue
        day = datetime.fromisoformat(m["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).date().isoformat()
        name = " and ".join(meeting_name(c) for c in m["committees"] if text(c).strip())
        if day >= today or not re.match(r"(House|Senate|Joint) ", name):
            continue
        for b in m["bills"]:
            e = [day, name, m["videos"][0]]
            if e not in out[b]:
                out[b].append(e)
    return dict(out)


def parties(session, recs):
    if P.congress_of(session) not in _PARTIES:
        load_session(session)
    return dict(_PARTIES.get(P.congress_of(session), {}))


def show(congress, nums):
    """Print bills' records (python3 -m states.us.convert show 118 HR4521 S2226)."""
    for p, b in raw_bills(congress):
        if p in nums:
            rec, what = record(congress, p, b)
            print(p, rec["title"], "| stage", rec["stage"], "|", rec["vers"][0]["statusDesc"], "| comms", rec["comms"], "| topics", rec["topics"], rec["narrow"])
            for a in rec["vers"][0]["actions"]:
                print("   ", a[0], a[1][:180])
            for v in rec["votes"]:
                print("    vote", v[:6], len(v[6]), "listed")
            print("    keyDates", rec["keyDates"])


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["show"]:
        show(int(sys.argv[2]), set(sys.argv[3:]))
        sys.exit()
    # Laws, vetoes and stages per Congress, to compare with the official counts.
    for s in sessions():
        recs, index, _, _ = load_session(s)
        c = P.congress_of(s)
        st = Counter(r["stage"] for r in recs)
        laws = [r for r in recs if r["stage"] == 5]
        print(f"{c}th Congress ({s}-{s + 1}): {len(recs)} bills and joint resolutions; stages {sorted(st.items())}")
        print("  public laws:", sum(1 for r in laws if r["narrow"] != "person" or not str(r['vers'][0]['statusDesc']).startswith('Became Private')),
              " private laws:", sum(1 for r in laws if r['vers'][0]['statusDesc'].startswith('Became Private')))
        print("  vetoed (veto stands):", [r["nums"][0] for r in recs if r["stage"] == 6])
        print("  overridden:", [r["nums"][0] for r in recs if r["stage"] == 5 and r["keyDates"][6]])
        print("  presented, no action:", [r["nums"][0] for r in recs if r["stage"] == 4])
        print("  passed both, not presented:", [r["nums"][0] for r in recs if r["stage"] == 3 and "const" not in r["topics"]][:40])
