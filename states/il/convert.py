"""Illinois: reads the bill status files from the General Assembly's file repository (data/il/<GA>/billstatus/*.xml,
from states/il/fetch.py) and turns them into the bill records build_data.py works with.

Every state's convert.py has the same functions: sessions(), load_session(session), agendas(session) and
parties(session, recs).

The actions are plain English. Every bill goes first to its house's gatekeeper, the House Rules Committee or the
Senate Assignments Committee, which assigns it to a committee ("Assigned to Executive Committee") or keeps it; bills
that miss a deadline go back there ("Rule 19(a) / Re-referred to Rules Committee"). Committee and floor votes are
tallies ("012-000-000": yes, no, present); the repository has no member-by-member roll calls. A bill keeps its number
through both houses. The governor can approve, veto, or send it back with changes (an amendatory veto), which both
houses can accept. House and Senate bills are shown, and joint resolutions proposing constitutional amendments (the
files' HC and SC, shown as HJRCA and SJRCA): those pass each house by three-fifths ("Be Adopted" in committee, "Adopted
Both Houses") and go to the voters, not the governor. Other resolutions are left out.
"""
import glob, json, os, re
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
import html as _html

from . import profile as P
from states.undated import settle
from states import rewrites as RW

CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
HOUSE = {"H": "House", "S": "Senate"}
GATE = {"H": "Rules", "S": "Assignments"}


def folder(session):
    return os.path.join(P.DATA, str(P.assembly_of(session)), "billstatus")


def sessions():
    out = []
    for d in glob.glob(os.path.join(P.DATA, "*", "billstatus")):
        ga = os.path.basename(os.path.dirname(d))
        if ga.isdigit() and glob.glob(os.path.join(d, "*.xml")):
            out.append(2 * int(ga) + 1817)
    return sorted(out)


def iso(d):
    m = re.match(r"(\d+)/(\d+)/(\d{4})", d or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


LOST = {"fa\ufffdade": "façade", "prot\ufffdg\ufffd": "protégé", "caf\ufffd": "café", "r\ufffdsum\ufffd": "résumé",
        "na\ufffdve": "naïve", "pi\ufffdata": "piñata", "Pe\ufffda": "Peña"}


def text(x):
    t = re.sub(r"\s+", " ", _html.unescape(x or "")).strip()
    if "\ufffd" in t:
        # Characters already lost in the files ("fa\ufffdade", "police\ufffdinvolved", "21 \ufffd Inpatient").
        for k, v in LOST.items():
            t = t.replace(k, v)
        t = re.sub(r"(?<=\w)\ufffd(?=\w)", "-", t).replace(" \ufffd ", " – ").replace("\ufffd", "")
    return t


# Titles and degrees aren't part of a name: the member files began writing "Dr. Paul Jacobs" (2026-12; the
# sponsor lines too: "... Jason Plummer, Dr. Paul Jacobs and Steve McClure").
TITLE = re.compile(r"(?<![\w.])(?:Dr|Rev|Hon)\.\s+|,?\s+(?:M\.D\.|Ph\.D\.|Ed\.D\.|J\.D\.|Esq\.)(?=$|[,-]| and )")


def untitled(name):
    """"Dr. Paul Jacobs" -> "Paul Jacobs"."""
    return TITLE.sub("", name or "").strip()


def members(session):
    """(house letter, full name) for that Assembly's members, from its member lists."""
    ga, out = P.assembly_of(session), []
    for h, name in (("H", "House"), ("S", "Senate")):
        path = os.path.join(P.DATA, str(ga), f"{ga}{name}Members.xml")
        if os.path.exists(path):
            out += [(h, untitled(text(n))) for n in re.findall(r"<Name>([^<]+)</Name>", open(path, encoding="utf-8-sig").read())]
    return out


def split_sponsors(s, known):
    """"Rep. A-B-C, D, E-F and G" -> ([A, B, C], [D, E, F, G]): the chief sponsor and chief co-sponsors come first,
    joined by hyphens; later groups are separated by commas and can be hyphen-joined too. Names can have hyphens of
    their own, so groups are split against the member lists."""
    s = untitled(re.sub(r"^\(?(?:Rep|Sen)\.\s*", "", text(s).strip("() ")))
    if not s:
        return [], []
    # "Evans, Jr.-Nabeela Syed": a suffix stays with its name, whether a comma, "and", a hyphen or the end follows.
    parts = re.split(r",(?!\s*(?:Jr|Sr|II|III|IV)\.?(?:,|$| and|-))\s*|\s+and\s+", s)
    names = sorted(known, key=len, reverse=True)

    def chain(x):
        """"A-B-C" -> [A, B, C], against the member list (names can have hyphens of their own)."""
        out = []
        while x:
            hit = next((n for n in names if x == n or x.startswith(n + "-")), None)
            if not hit:
                # Someone not on the member lists (they left mid-session): the name runs to the next hyphen that
                # starts a full name ("Mary Edly-Allen-Mattie Hunter" -> "Mary Edly-Allen", then "Mattie Hunter").
                m = re.search(r"-(?=[A-Z][^-\s]*\s)", x)
                hit = x[:m.start()] if m else x
            out.append(hit)
            x = x[len(hit) + 1:]
        return out

    pieces = [chain(p.strip()) for p in parts if p.strip()]
    chiefs = pieces[0] if pieces else []
    rest = [n for ps in pieces[1:] for n in ps]
    # A name whose accented letter was lost in the file ("Guzm-n") is the member's own spelling ("Guzmán").
    lost = {re.sub(r"[^\x00-\x7f]", "-", n): n for n in known}
    fix = lambda n: n if n in known else lost.get(n, n)
    return [fix(n) for n in chiefs], [fix(r.strip()) for r in rest if r.strip()]


SMALL = {"of", "and", "in", "the", "for", "to", "on", "a", "an", "or", "by", "with", "at"}


def titled(short, lower_words):
    """"TANF-FAMILY VIOLENCE OPTION" -> "TANF-Family Violence Option": words, but not acronyms, in title case."""
    out = []
    # (Apostrophes stay inside a word: "CHILDREN'S" -> "Children's", not "Children'S"; 2026-12-02.)
    for k, w in enumerate(re.split(r"([^\w'\u2019]+)", short)):
        lw = w.lower()
        if not w or not w[0].isalpha():
            out.append(w)
        elif lw in SMALL and k:
            out.append(lw)
        elif lw in lower_words or len(w) > 5:
            out.append(w.capitalize())
        else:
            out.append(w)
    return "".join(out)


REWRITE = "Replaces everything after the enacting clause."


def synopsis(t):
    """The Legislative Reference Bureau's synopses: the bill as filed, then each adopted amendment's (the block also holds
    fiscal and other notes and the governor's veto messages, left out). More than half of the laws were rewritten by an
    amendment ("Replaces everything after the enacting clause", often a shell bill's), so what the bill does now starts
    from the last such amendment, and each later one follows as a paragraph of its own."""
    block = re.search(r"<synopsis>(.*?)</synopsis>", t, re.S)
    parts = re.findall(r"<synopsistitle>(.*?)</synopsistitle>(.*?)(?=<synopsistitle>|$)", block.group(1), re.S) if block else []
    secs = [(text(title), text(re.sub(r"<[^>]+>", " ", body.group(1))))
            for i, (title, rest) in enumerate(parts) if (body := re.search(r"<SynopsisText>(.*?)</SynopsisText>", rest, re.S))
            and (i == 0 or re.fullmatch(r"(?:House|Senate) (?:Floor|Committee) Amendment No\. \d+", text(title)))]
    if not secs:
        return {"synopsis": "", "filed": "", "what": "", "whatLabel": "", "secs": []}
    raw_secs = list(secs)  # (rewrite_of(): each version as the Bureau summed it up, rewrites marked)
    # "Replaces everything ... Reinserts the provisions of the introduced bill with the following changes" isn't a rewrite.
    secs = [(h, x.replace(REWRITE, "", 1).strip() if x.startswith(REWRITE + " Reinserts") else x) for h, x in secs]
    base = max((i for i, (_, x) in enumerate(secs) if x.startswith(REWRITE)), default=0)
    what = "\n".join([secs[base][1].replace(REWRITE, "", 1).strip()] + [f"Then changed by {h}: {x}" for h, x in secs[base + 1:]])
    # A later amendment that replaced the text and put it back with changes ("Replaces everything after the enacting
    # clause. Reinserts the provisions of the engrossed bill with the following changes."; 359 bills of 2023-24) leads, the
    # earlier versions after it (the page shows the first paragraph, the rest folded): HB 3773 of 2023 (Public Act
    # 103-0804) led with the bill as filed, on predictive analytics and credit scores, which the Senate's Amendment No. 3
    # replaced with a ban on employers' discriminatory use of AI (2026-12-09).
    k = max((i for i, (_, x) in enumerate(secs) if i > base and x.startswith("Reinserts")
             and re.match(r"Reinserts[^.]*\bchange", x)), default=None)
    if k:
        what = "\n".join([f"As changed by {secs[k][0]}: {secs[k][1]}"] + [f"Then changed by {h}: {x}" for h, x in secs[k + 1:]]
                         + [f"Before that, {'as filed' if not base else 'as ' + secs[base][0] + ' rewrote it'}: "
                            f"{secs[base][1].replace(REWRITE, '', 1).strip()}"]
                         + [f"Then changed by {h}: {x}" for h, x in secs[base + 1:k]])
    label = f"From the Legislative Reference Bureau's synopsis of {secs[base][0]}, which rewrote the bill." if base else \
        "From the Legislative Reference Bureau's synopsis."
    return {"synopsis": " ".join([secs[base][1].replace(REWRITE, "", 1).strip()] + [x for _, x in secs[base + 1:]]),
            "filed": secs[0][1], "what": what, "whatLabel": label, "secs": raw_secs}


# The Acts a synopsis says the bill amends or creates ("Amends the Nurse Practice Act", "Creates the Illinois Hemp Act").
# (A part of a larger code keeps its code's name: "the Educator Licensure Article of the School Code".)
ACTS = re.compile(r"(?:Amends|amends|Creates|creates|Further amends|Repeals|repeals) (?:the )?((?:[A-Z][A-Za-z0-9,'’\- ]*? )?"
                  r"(?:Act|Code|Law|Article|Division)(?: of (?:the )?(?:[A-Z][A-Za-z,\- ]+?(?:Code|Act)\b|\d{4}|[A-Z][a-z]+(?: [A-Z][a-z]+)?))?)")


def acts_of(t):
    return list(dict.fromkeys(a.strip() for a in ACTS.findall(t or "")))


def same_acts(xs, ys):
    """Whether two lists of Acts share one: the same name, or one inside the other ("School Code" and "the Educator
    Licensure Article of the School Code")."""
    return any(x == y or x in y or y in x for x in xs for y in ys)


def rewrite_of(b, steps, origin):
    """Its text replaced by the other house with another subject after its own house passed it ("gut and amend",
    states/rewrites.py; SB 1950 of 2025, a Sanitary Food Preparation Act bill when the Senate passed it 54-1, the End-of-Life
    Options Act since House Floor Amendment No. 2): the version the first house passed (as filed, or its own last amendment
    replacing everything after the enacting clause, adopted before), against a later amendment of the other house's that
    replaces everything, when they name no Act in common and share few words, and the bill now names none of the earlier
    Acts. Not one: an amendment that "Reinserts the provisions" (the same bill, changed), one that empties it into a shell
    ("Makes a technical change": re-shelled), or a placeholder passed to be filled later. [that house, the day, the earlier
    version, the committee the amendment was adopted in ("" on the floor), the first Act the earlier version named], and
    [the day the first house passed it, the Acts it named then] when the bill names none of them now (test/data_check.py's
    LOOK), else None."""
    secs, other = b.get("secs") or [], ("S" if origin == "H" else "H")
    passes = sorted(d for d, h, t, _ in steps if h == origin and t.startswith("PASSED") and d)
    if not secs or not passes:
        return None, None
    adopted = {}
    for d, h, t, a in steps:
        m = re.match(r"((?:House|Senate) (?:Committee|Floor) Amendment No\. \d+) Adopted(?: in (.+?))?\s*(?:;|$)", a)
        if m and m.group(1) not in adopted:
            adopted[m.group(1)] = (d, re.sub(r" Committee$", "", (m.group(2) or "").strip()))
    plain = lambda x: x.replace(REWRITE, "", 1).strip()
    old = secs[0][1]
    for t, x in secs[1:]:
        # (Its own house's rewrite before it passed; not one that "Reinserts the provisions of the introduced bill".)
        if t in adopted and adopted[t][0] <= passes[0] and t.startswith(HOUSE[origin]) and x.startswith(REWRITE) \
                and not re.match(r"Reinserts|with the provisions of", plain(x)):
            old = plain(x)
    old_acts = acts_of(old)
    if not old_acts or is_shell({"synopsis": old}):
        return None, None
    was = [passes[0], "; ".join(old_acts)] if not same_acts(old_acts, acts_of(b.get("synopsis"))) else None
    for t, x in secs[1:]:
        if not (t in adopted and adopted[t][0] > passes[0] and t.startswith(HOUSE[other]) and x.startswith(REWRITE)):
            continue
        new = plain(x)
        if re.search(r"Reinserts|with the provisions of", new[:300]) or is_shell({"synopsis": new}):
            continue
        new_acts = acts_of(new)
        a, b_ = RW.words(old[:600]), RW.words(new[:600])
        if not new_acts or same_acts(old_acts, new_acts) or same_acts(old_acts, acts_of(b.get("synopsis"))) \
                or (a and b_ and len(a & b_) / len(a | b_) >= 0.2):
            continue
        first = re.split(r"(?<=\.)\s+(?=[A-Z])", old)[0].rstrip(".")
        first = first if len(first) <= 160 else first[:160].rsplit(" ", 1)[0] + "…"
        return [other, adopted[t][0], f"a bill that {first[:1].lower()}{first[1:]}", adopted[t][1], old_acts[0]], was
    return None, was


def _named(name):
    """An Act's name as names are written: each word capitalized but the small ones, a year ("Criminal Code of 2012"); not
    a phrase the pattern caught ("Section 3 years after the effective date of the amendatory Act")."""
    small = {"of", "the", "and", "for", "on", "in", "to", "a", "an", "by", "with", "or"}
    words = name.split()
    return bool(words) and words[0] != "Section" and all(w[0].isupper() or w[0].isdigit() and len(w) == 4 or w in small for w in words)


def new_title(synopsis, short=""):
    """A rewritten bill's title from its synopsis now (the Legislative Reference Bureau's, official), since the files'
    short title never changes (SB 1950 of 2025 still reads "SANITARY FOOD PREPARATION"): the Act its lead sentence creates
    ("Creates the End-of-Life Options for Terminally Ill Patients Act") or names ("Provides that the Act may be referred to
    as the Bond Authorization Act of 2025"), else the Act it amends when it amends one or two; "" otherwise, and the bill
    keeps its short title. (2026-12-09, the owner: a bill about several things doesn't take one Act's name, which misled:
    HB 2755 of 2025, "REVENUE-VARIOUS", read "American Hostage Tax Liability Postponement Act", the fourth Act its synopsis
    named; nor does a short title that says so, "-VARIOUS" or "OMNIBUS".)"""
    if re.search(r"\bVARIOUS\b|\bOMNIBUS\b", short or "", re.I):
        return ""
    lead = re.split(r"(?<=\.)\s+(?=[A-Z])", (synopsis or "").strip())[0]
    m = re.match(r"(?:Creates the|Provides that the Act may be referred to as (?:the )?)\s*([A-Z][A-Za-z0-9,'’\- ]*?(?:Act|Code|Law)(?: of \d{4})?)\b", lead)
    if m and _named(m.group(1)):
        return m.group(1)
    acts = acts_of(synopsis)
    return acts[0] if 1 <= len(acts) <= 2 and _named(acts[0]) else ""


def is_shell(b):
    """A shell bill: a placeholder kept to be rewritten later ("Makes a technical change", or a $2 appropriation). Once an
    amendment rewrites it, its synopsis is the new one and it's a real bill."""
    syn = b["synopsis"]
    return bool(syn) and len(syn) < 250 and bool(re.search(r"technical change", syn) or re.match(r"Appropriates \$[12] ", syn))


def light_record(r):
    """A light history record (states/il/light.py): its files say no bill is a shell (4,520 of 2015's 10,186 summaries are
    "Makes a technical change ..."), so is_shell()'s rule is read again from the summary kept (2026-11-29: placeholders
    showed on the issue pages' earlier years, and counted in their statistics)."""
    if not r.get("shell") and is_shell({"synopsis": r.get("summary") or ""}):
        return {**r, "shell": True}
    return r


def bills(session):
    out = {}
    for f in glob.glob(os.path.join(folder(session), "*.xml")):
        m = re.search(r"\d{5}(HB|SB|HC|SC)0*(\d+)\.xml$", f)
        if not m:
            continue
        kind = {"HC": "HJRCA", "SC": "SJRCA"}.get(m.group(1), m.group(1))
        t = open(f, encoding="utf-8", errors="replace").read()
        if not t.rstrip().endswith("</xml>"):
            continue
        acts = [(iso(d), {"House": "H", "Senate": "S"}.get(text(ch), "G"), text(a))
                for d, ch, a in re.findall(r"<statusdate>([^<]*)</statusdate><chamber>([^<]*)</chamber><action>(.*?)</action>",
                                           (re.search(r"<actions>(.*?)</actions>", t, re.S) or re.search(r"(.*)", "")).group(1), re.S)]
        out[kind + m.group(2)] = {
            "short": text(re.search(r"<shortdesc>(.*?)</shortdesc>", t, re.S).group(1)) if "<shortdesc>" in t else "",
            "sponsors": text(re.search(r"<sponsors>(.*?)</sponsors>", t, re.S).group(1)) if "<sponsors>" in t else "",
            "alt": text(re.search(r"<altsponsors>(.*?)</altsponsors>", t, re.S).group(1)) if "<altsponsors>" in t else "",
            **synopsis(t),
            "refs": re.findall(r"<reference>([^<]+)</reference>", t),
            "actions": acts,
        }
    return out


PASS = re.compile(r"^(?:Third Reading(?: - Short Debate| - Consideration \w+)? - Passed|Third Reading - Passed)[;:]?\s*(\d{3})-(\d{3})-(\d{3})")
REPORT = re.compile(r"^(?:Do Pass|Recommends Do Pass|Do Pass as Amended|Reported Back To)\b(?: / (?:Short|Standard) Debate)?\s*(.*?)(?:;\s*(\d{3})-(\d{3})-(\d{3}))?$")


def decode(h, a):
    """One action in the site's shared wording (only the steps its rules use), else as written."""
    m = re.match(r"(?:Assigned|Re-assigned) to (.+?)(?: Committee)?$", a)
    if m:
        return f"REFERRED TO {m.group(1).upper()}"
    if re.match(r"(?:Referred to|Rule \S+ / Re-referred to) (Rules Committee|Assignments)", a):
        return f"REFERRED TO {GATE.get(h, 'RULES').upper()}"
    if re.match(r"(?:Do Pass|Recommends Do Pass|(?:Recommends )?Be Adopted)\b", a):
        return "REPORTED"
    if PASS.match(a) or re.match(r"Third Reading.* - Passed", a):
        return f"PASSED {HOUSE.get(h, 'HOUSE').upper()}"
    if a == "Sent to the Governor":
        return "DELIVERED TO GOVERNOR"
    if re.match(r"Governor Approved|Public Act\b|Governor Item/Reduction Veto PA|Governor Certifies Changes|Bill Overridden|Override", a):
        return "SIGNED"
    if re.match(r"Governor Vetoed|Total Veto Stands", a):
        return "VETOED"
    if a == "Governor Amendatory Veto":
        return "AMENDATORY VETO"
    return a


def stage_of(steps, live):
    texts = [t for _, _, t, _ in steps]
    raw = [x for _, _, _, x in steps]
    if "SIGNED" in texts:
        return 5
    if "VETOED" in texts:
        return 6
    if "AMENDATORY VETO" in texts:
        # Sent back with the governor's changes: both houses can accept them; a finished session's not accepted died.
        return 3 if live else 6
    if "DELIVERED TO GOVERNOR" in texts:
        return 4
    if "Passed Both Houses" in raw or "Adopted Both Houses" in raw:
        return 3
    if any(t.startswith("PASSED") for t in texts):
        return 2
    return 1 if where(steps)[1] == "floor" else 0


def where(steps):
    """(house, "committee"/"floor"/"desk", committee) the bill is in now."""
    house, place, comm = None, "desk", None
    for _, h, t, a in steps:
        if h not in HOUSE:
            continue
        if house is None:
            house = h
        if re.match(r"Arrived? in (House|Senate)", a):
            house, place, comm = h, "desk", None
        if t.startswith("REFERRED TO"):
            house, place = h, "committee"
            comm = GATE[h] if t == f"REFERRED TO {GATE[h].upper()}" else re.sub(r" Committee$", "", re.sub(r"^(?:Assigned|Re-assigned) to ", "", a))
        elif t == "REPORTED" or re.match(r"Placed on Calendar (Order of )?(2nd|3rd|Second|Third)", a) or re.match(r"Approved for Consideration", a):
            if not (t != "REPORTED" and place == "committee" and comm not in (GATE.get(h), None) and "Approved for Consideration" not in a and not re.match(r"Placed on Calendar", a)):
                place, comm = "floor", None
        elif t.startswith("PASSED"):
            place, comm = "desk", None
    return house, place, comm


def tally(a):
    m = re.search(r"(\d{3})-(\d{3})-(\d{3})", a)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


# ---- The same bill in earlier General Assemblies. Bills come back under new numbers, and the files don't link
# them, so: an earlier bill with the same short title ("MILITARY SERVICE-TECH") whose synopsis shares at least 60% of
# its words (40% with the same chief sponsor). Shell bills ("Makes a technical change", the $2 "-TECH" appropriations)
# never match: they're placeholders. Up to two General Assemblies back.
_EARLIER = {}
_SKIP = {"the", "and", "act", "amends", "creates", "provides", "that", "with", "for", "under", "section", "this"}


def _session(session):
    if session not in _EARLIER:
        out = {}
        for p, b in bills(session).items():
            syn = b["synopsis"]
            # Shells: "Makes a technical change", and the $2 placeholder appropriations ("$DEPT AGING-TECH").
            if not syn or (re.search(r"technical change|Effective immediately\.?$", syn) and len(syn) < 200) or \
                    re.search(r"-TECH$", b["short"]) or re.match(r"Appropriates \$[12] ", syn):
                continue
            words = set(re.findall(r"[a-z0-9]{3,}", syn.lower())) - _SKIP
            sponsor = re.split(r"[-,]| and ", re.sub(r"^\(?(?:Rep|Sen)\.\s*", "", b["sponsors"]))[0].strip()
            out[p] = (b["short"].upper(), words, sponsor)
        _EARLIER[session] = out
    return _EARLIER[session]


def earlier(session, bill):
    out = set()
    me = _session(session).get(bill)
    if not me or len(me[1]) < 8:
        return out
    for y in (session - 2, session - 4):
        if not os.path.isdir(folder(y)):
            continue
        best = None
        for other, (short, words, sponsor) in _session(y).items():
            if short != me[0]:
                continue
            j = len(me[1] & words) / max(1, len(me[1] | words))
            if j >= 0.6 or (j >= 0.4 and sponsor and sponsor == me[2]):
                if not best or j > best[0]:
                    best = (j, other)
        if best:
            out.add((y, best[1]))
    return out


def veto_message(session, p, steps):
    """The governor's message on a vetoed bill, from the repository's gms file (states/il/fetch.py's veto_messages(),
    data/il/<GA>/vetoes/HB2682.htm): {"year", "signer", "text", "kind"}, kind "conditional" for an amendatory veto (sent
    back with changes, as New Jersey's conditional veto), "line-item" for an item or reduction veto (signed, some spending
    cut), else a total veto. The text is the letter's paragraphs from the first after the salutation ("To the Honorable
    Members of ... General Assembly:") to before "Sincerely,", which name the bill ("I veto House Bill 2682 ...")."""
    path = os.path.join(P.DATA, str(P.assembly_of(session)), "vetoes", f"{p}.htm")
    if p[:2] not in ("HB", "SB") or not os.path.exists(path):
        return None
    raw = [a for _, _, _, a in steps]
    day = next((d for d, _, _, a in steps if re.match(r"Governor (?:Vetoed|Amendatory Veto|Item/Reduction Veto)", a) and d), "")
    if not day:
        return None
    kind = ("line-item" if any(a.startswith("Governor Item/Reduction Veto") for a in raw)
            else "conditional" if "Governor Amendatory Veto" in raw else None)
    page = open(path, "rb").read().decode("cp1252", "replace")
    page = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", "", page)
    page = re.sub(r"\s+", " ", page)
    paras = [_html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\xa0", " ") for x in re.split(r"(?i)</p>|<br[^>]*>", page)]
    paras = [re.sub(r"\s+", " ", x).strip() for x in paras]
    paras = [x for x in paras if x]
    start = next((i + 1 for i, x in enumerate(paras) if re.search(r"General Assembly:?$", x)), None)
    if start is None:
        start = next((i + 1 for i, x in enumerate(paras) if re.match(r"To the Honorable", x)), 0)
    end = next((i for i, x in enumerate(paras) if i >= start and re.match(r"Sincerely", x)), len(paras))
    body = "\n".join(paras[start:end]).strip()
    if not re.search(r"\b(?:veto|return)", body, re.I):
        return None
    out = {"year": int(day[:4]), "signer": P.governor_on(day), "text": body}
    if kind:
        out["kind"] = kind
    return out


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    live = session >= CURRENT
    data = bills(session)
    # Members of this and the other downloaded Assemblies: someone who left mid-session is in an earlier list.
    known = members(session) + [m for s in sessions() if s != session for m in members(s)]
    seat_of, party_of = seats(session)
    # Words the synopses write in lowercase: a title word that never is ("TANF", "AI") stays in capitals.
    lower_words = {w for b in data.values() for w in re.findall(r"\b[a-z]+\b", b["synopsis"])}
    by_name = {n: h for h, n in known}
    stamp = max((os.path.getmtime(f) for f in glob.glob(os.path.join(folder(session), "*.xml"))), default=0)
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    recs, index = [], {}
    for p, b in sorted(data.items(), key=lambda kv: (re.sub(r"\d", "", kv[0]), int(re.sub(r"\D", "", kv[0])))):
        amendment = "JRCA" in p
        origin, other = p[0], ("S" if p[0] == "H" else "H")
        # The files list a few actions out of order (a veto's outcome before "Sent to the Governor"): by date, keeping
        # the file's order within a day.
        steps = [(d, h, decode(h, a), a) for d, h, a in sorted(b["actions"], key=lambda x: x[0])]
        stage = stage_of(steps, live)
        if amendment:
            stage = min(stage, 3)  # never to the governor: after both houses, the voters
        texts = [t for _, _, t, _ in steps]
        passed = {h for _, h, t, _ in steps if t.startswith("PASSED")}
        if stage >= 3:
            passed = {"S", "H"}
        passed_in = HOUSE[max(((d, h) for d, h, t, _ in steps if t.startswith("PASSED")))[1]] if stage == 2 and passed else None
        # Passed both houses in different versions (2026-11-29, the shared "differ"): after the last passage the bill is on
        # the first house's concurrence calendar ("Placed on Calendar Order of Concurrence Senate Amendment(s) 1", the
        # Senate's "Secretary's Desk - Concurrence House Amendment(s) 2") and no house has concurred since ("House Concurs"
        # is followed by "Passed Both Houses", stage 3): "differ" is the house the amendments are from; "conf", a conference
        # committee asked for or reported since ("Refuses to Recede", "Requests Conference Committee", "Conference
        # Committee Report").
        # A bill the session ended on before it reached that calendar counts too when the second house adopted an amendment
        # of its own after the first passed it ("House Floor Amendment No. 1 Adopted", SB 2364 of 2021-22).
        differ, in_conf = None, False
        if stage == 2 and not amendment and passed >= {"S", "H"}:
            last = max(i for i, s_ in enumerate(steps) if s_[2].startswith("PASSED"))
            first = min(i for i, s_ in enumerate(steps) if s_[2].startswith("PASSED"))
            if steps[last][1] != steps[first][1] and any(
                    re.match(rf"{HOUSE[steps[last][1]]} (?:Committee|Floor) Amendment No\. \d+ Adopted", a_)
                    for _, _, _, a_ in steps[first + 1:last]):
                differ = steps[last][1]
            for d_, h_, t_, a_ in steps[last + 1:]:
                m = re.search(r"Concurrence (House|Senate) Amendment", a_)
                if m:
                    differ = m.group(1)[0]
                elif re.search(r"(?:House|Senate) Concurs\b", a_):
                    differ, in_conf = None, False
                elif differ and re.search(r"Conference Committee|Refuses to Recede", a_):
                    in_conf = True
            if differ:
                passed_in = HOUSE[differ]
        now_house, place, committee = where(steps)
        now_house = now_house or origin
        refs = [(h, re.sub(r" Committee$", "", re.sub(r"^(?:Assigned|Re-assigned) to ", "", a))) for _, h, t, a in steps
                if t.startswith("REFERRED TO") and not t.endswith(("RULES", "ASSIGNMENTS"))]
        comm_names = {c for _, c in refs}
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = titled(b["short"], lower_words) if b["short"].isupper() else b["short"]
        if amendment:
            # "CON AMEND-WORKERS' RIGHTS" -> "Constitutional amendment: Workers' Rights"
            title = "Constitutional amendment: " + (re.sub(r"^Con[\s-]*Amend(?:ment)?\.?\s*[-:]?\s*", "", title, flags=re.I) or title)
        synopsis = re.sub(r"^\s*(Amends|Creates)\b", r"\1", b["synopsis"])
        rewrite, subject_was = (None, None) if amendment or stage < 2 else rewrite_of(b, steps, origin)
        # A rewritten bill's title: its new subject (the Act its synopsis now creates or amends), its official short title
        # kept as the rewrite's sixth field (searched, and said in "More about the rewrite"). (2026-12-09, the owner.)
        if rewrite and new_title(b["synopsis"], b["short"]):
            rewrite = rewrite + [title]
            title = new_title(b["synopsis"], b["short"])
        # Its topics from the new text only: the committees from the rewrite on (and the one that rewrote it), and the
        # synopsis, not the short title, which the files keep from the bill as filed ("SANITARY FOOD PREPARATION" on SB
        # 1950, the End-of-Life Options Act).
        if rewrite:
            comm_names = {c for d_, h_, t_, a_ in steps if t_.startswith("REFERRED TO") and not t_.endswith(("RULES", "ASSIGNMENTS"))
                          and d_ >= rewrite[1] for c in [re.sub(r" Committee$", "", re.sub(r"^(?:Assigned|Re-assigned) to ", "", a_))]} \
                | ({rewrite[3]} if rewrite[3] else set())
        topics = [k for k, (label, cset, _, _) in P.TOPICS.items()
                  if comm_names & cset or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(("" if rewrite else b["short"] + " ") + synopsis[:300]))]
        if amendment:
            topics.insert(0, "const")
        own = [c for h, c in refs if h == origin]
        first_comms = []
        if own:
            i0 = next(i for i, (_, h, t, a) in enumerate(steps) if h == origin and t.startswith("REFERRED TO") and not t.endswith(("RULES", "ASSIGNMENTS")))
            left = any(h == origin and (t == "REPORTED" or t.startswith("PASSED")) for _, h, t, _ in steps[i0 + 1:])
            first_comms.append((origin, own[0], left))
        main_topic = topics[0] if topics else ""
        raw = [a for _, _, _, a in steps]
        fate = ("passed" if "REPORTED" in texts else
                "defeated" if any(re.match(r"Do Pass.*Failed|Motion Do Pass.*Lost|Failed", a) for a in raw) else
                "held" if own and any(re.match(r"Rule \S+ / Re-referred to", a) for a in raw) else "none")

        chiefs, co = split_sponsors(b["sponsors"], [n for h, n in known if h == origin])
        alt_chiefs, alt_co = split_sponsors(b["alt"], [n for h, n in known if h == other]) if b["alt"] else ([], [])
        sponsor = chiefs[0] if chiefs else "—"
        if stage == 0 and committee:
            desc = f"In {HOUSE[now_house]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[now_house]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {passed_in}", 3: "Passed both houses", 4: "On the governor's desk",
                    5: "Signed into law", 6: "Vetoed"}[stage]
            if stage == 3 and "AMENDATORY VETO" in texts:
                desc = "Sent back with the governor's changes"
        else:
            desc = next((a for a in reversed(raw) if not re.match(r"(Added|Removed|Remove) .*Sponsor", a)), "Filed")

        def dates(test, mode="last"):
            ds = sorted({d for d, h, t, a in steps if test(h, t, a) and d})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes, comm_now = [], {}
        for d, h, t, a in steps:
            if t.startswith("REFERRED TO"):
                comm_now[h] = re.sub(r" Committee$", "", re.sub(r"^(?:Assigned|Re-assigned) to ", "", a)) if not t.endswith(("RULES", "ASSIGNMENTS")) else GATE.get(h)
            v = tally(a)
            if v and h in HOUSE:
                if t == "REPORTED":
                    votes.append([h, "C", comm_now.get(h), d, v[0], v[1], []])
                elif t.startswith("PASSED") or re.match(r"(?:\w+ )*(?:House|Senate) Concurs|Accept Amendatory Veto|Override", a):
                    votes.append([h, "F", None, d, v[0], v[1], []])
        action_dates = [d for d, _, _, _ in steps if d]
        for n in chiefs + co:
            if (origin, n) in party_of:
                _PARTIES.setdefault(session, {})[(origin, n)] = party_of[(origin, n)]
        for n in alt_chiefs + alt_co:
            if (other, n) in party_of:
                _PARTIES.setdefault(session, {})[(other, n)] = party_of[(other, n)]
        pa = next((re.search(r"(\d+)-(\d+)", a).group(2) for a in raw if re.match(r"Public Act|Governor Item/Reduction Veto PA", a) and re.search(r"\d+-\d+", a)), None)
        vers = {"p": p, "sponsor": sponsor, "district": int((seat_of.get((origin, sponsor)) or "X:0")[2:]),
                "cosponsors": chiefs[1:] + co + alt_chiefs + alt_co, "primes": max(1, len(chiefs)),
                "cosp": len(chiefs[1:] + co + alt_chiefs + alt_co),
                "statusDesc": desc, "committee": committee if place == "committee" and stage in (0, 2) else None,
                "actions": [[d, t] for d, _, t, _ in steps]}
        rec = {
            "nums": [p], "base": [p], "prev": earlier(session, p),
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": main_topic, "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bBUDGET\b|APPROPRIATION", b["short"], re.I)), "shell": is_shell(b),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": passed_in, "differ": differ, "conf": in_conf, "rewrite": rewrite, "subjectWas": subject_was,
            "chapter": int(pa) if pa and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": veto_message(session, p, steps),
            "simText": synopsis,
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": vers["cosp"],
            # Key dates: on the floor, passed the Senate, passed the House, (New York's return to committee: none here),
            # sent to the governor, signed, vetoed.
            "keyDates": [
                dates(lambda h, t, a: h == origin and (t == "REPORTED" or bool(re.match(r"Placed on Calendar (Order of )?2nd", a))), "first"),
                dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t, a: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t, a: t == "SIGNED"),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": votes, "firstComms": first_comms, "vers": [vers],
        }
        index[p] = len(recs)
        recs.append(rec)
    recs, index = twins(session, recs, index, data)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical bills as one record (2026-12-01, the owner: as Wisconsin's, states/twins.py's same_words()). Members
# often file the same bill in both houses, and the files name no companion (no such field or action). A pair is one House
# and one Senate bill of one kind whose short titles (the catchline, "DCFS-LUGGAGE FOR FOSTER KIDS") are the same and the
# only two that are, introduced within 60 days of each other (TW.same_words()), and
# - whose Legislative Reference Bureau synopses as filed are the same word for word (spacing, punctuation and the bill's
#   own number aside): 572 of 2023-24's 689 same-title pairs and 861 of 2025-26's 973; the rest are other drafts (HB 3 /
#   SB 1400 of 2025);
# - neither a placeholder: a shell (is_shell()), a "-TECH" bill or one that "Contains only a short title provision"
#   (HB 3167 / SB 2438 of 2023), or an appropriation with no amount ("$FY25 SUPPLEMENTAL": "Makes appropriations for the
#   ordinary and contingent expenses."; "$FY26 CAP"), the budget's vehicles; and
# - neither rewritten by an amendment ("Replaces everything after the enacting clause", synopsis()) unless both now read
#   the same: of the 165 same-synopsis pairs one of which was, about half became another bill (SB 2412 of 2023, a DCFS
#   bill, became an Election Code bill; HB 1697 of 2025, 9-1-1 CPR training, the Prescription Drug Affordability Act).
# A bill amended without a rewrite stays paired (the one that moved, amended in committee, leads). Then choose()'s rules:
# never two that reached the governor with different results, nor two laws whose words differ.
def _flat(t, p):
    """Words only, for comparing two synopses: the bill's own number ("House Bill 1234") left out."""
    t = (t or "").lower()
    n = re.sub(r"\D", "", p)
    t = re.sub(rf"\b(?:house|senate) bill (?:no\. )?{n}\b|\b[hs]b ?{n}\b", "#", t)
    return re.sub(r"[^a-z0-9#]", "", t)


def placeholder(b):
    """A bill kept to be filled in later: never paired."""
    return (is_shell(b) or is_shell({"synopsis": b["filed"]}) or re.search(r"-TECH$", b["short"])
            or "Contains only a short title provision" in b["filed"]
            or (b["short"].startswith("$") and not re.search(r"\$\s?\d", b["filed"])))


def twins(session, recs, index, data):
    from states import twins as TW
    words = TW.words_of(recs, index)  # (each bill's own, before any pair is joined)
    rewritten = lambda p: data[p]["whatLabel"].endswith("rewrote the bill.")

    def same(h, s):
        a, b = data[h], data[s]
        if _flat(a["filed"], h) != _flat(b["filed"], s):
            return False
        return not (rewritten(h) or rewritten(s)) or _flat(a["synopsis"], h) == _flat(b["synopsis"], s)
    texts = {p: (None if placeholder(b) or not b["filed"] else b["short"]) for p, b in data.items()}
    recs, index = TW.same_words("il", session, recs, index, texts, check=same)
    # (Pairs whose synopses now share almost no words, an amendment having taken one far from the other: a sign the
    # rule is wrong. Their titles are the same, so only the synopses are compared.)
    st = TW.STATS.setdefault(("il", session), {})
    unlike = [f"{r['nums'][0]}/{r['nums'][1]}" for r in recs if len(r["nums"]) == 2
              and TW.alike(("", words[r["nums"][0]][1]), ("", words[r["nums"][1]][1])) < TW.UNLIKE_LOOK]
    if unlike:
        st["unlike"] = f"{len(unlike)}, e.g. {', '.join(unlike[:4])}"
    return recs, index


HEARING = re.compile(r"(.+?)(?: Committee)? Hearing (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* +(\d{1,2}) +(\d{4})"
                     r"(?: +(\d{1,2}):(\d\d) *([AP]M))?")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def agendas(session):
    """Bills with an upcoming committee hearing: {"HB5562": [["House Judiciary - Criminal", "2026-04-17T10:30:00"]]}.
    The repository has no hearing schedules of its own (and www.ilga.gov turns automated requests away), but each bill's
    status file names the hearings it's posted for (<committeehearing>: "Judiciary - Criminal Committee Hearing Apr 17
    2026 10:30AM Capitol Building Room 114 Springfield, IL"; "Transportation: Vehicles & Safety Hearing ..." for a
    subcommittee; "** Canceled **" in a red span once called off; " - House Floor Amendment 2" when the hearing is on an
    amendment, left out here). The house is the one whose last "Assigned to" action names that committee, else the
    house of the bill's last action. The files are synchronized nightly, so a hearing posted today shows tomorrow.
    Only hearings today or later."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}
    for f in glob.glob(os.path.join(folder(session), "*.xml")):
        m = re.search(r"\d{5}(HB|SB|HC|SC)0*(\d+)\.xml$", f)
        if not m:
            continue
        t = open(f, encoding="utf-8", errors="replace").read()
        if "<committeehearing>" not in t:
            continue
        key = {"HC": "HJRCA", "SC": "SJRCA"}.get(m.group(1), m.group(1)) + m.group(2)
        acts = [(text(ch), text(a)) for ch, a in re.findall(r"<chamber>([^<]*)</chamber><action>(.*?)</action>", t, re.S)]
        for raw in re.findall(r"<committeehearing>(.*?)</committeehearing>", t, re.S):
            line = text(re.sub(r"<[^>]+>", " ", _html.unescape(raw)))
            if re.search(r"Cancel", line, re.I) or re.search(r" - (?:House|Senate) (?:Floor |Committee )?Amendment", line):
                continue
            h = HEARING.match(line)
            if not h:
                continue
            name = h.group(1).strip()
            when = f"{h.group(4)}-{MONTHS.index(h.group(2)) + 1:02d}-{int(h.group(3)):02d}"
            if when < today:
                continue
            if h.group(5):
                hour = int(h.group(5)) % 12 + (12 if h.group(7) == "PM" else 0)
                when += f"T{hour:02d}:{h.group(6)}:00"
            else:
                when += "T00:00:00"
            house = next((ch for ch, a in reversed(acts) if ch in ("House", "Senate")
                          and re.match(rf"(?:Assigned|Re-assigned|Re-referred) to {re.escape(name)}\b", a)),
                         next((ch for ch, a in reversed(acts) if ch in ("House", "Senate")), "House"))
            entry = [f"{house} {name}", when]
            if entry not in out.setdefault(key, []):
                out[key].append(entry)
    with_hearing_ids(out, session, today)
    return {k: sorted(v, key=lambda x: x[1]) for k, v in out.items()}


def _comm(x):
    """A committee's name for matching: "Senate Judiciary - Criminal Committee" -> "judiciarycriminal"."""
    x = re.sub(r"^(?:(?:House|Senate)\s+)+|\s+Committee$", "", x.strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]", "", x.lower().replace("&", "and"))


def with_hearing_ids(out, session, today):
    """Each upcoming hearing's ids, {"hid": <hearing id>, "cid": <committee id>}, for the witness slip link (profile.js's
    `testify`), from Open States' events (fetch.py's hearings(): data/il/hearings.json). www.ilga.gov, which has the
    hearings, turns programs away, and the repository has none. A status file's hearing is matched by house, day and
    committee name (and the time, when both give one), or by house, day and the event listing the bill; a bill an event
    lists that the status files don't post yet (they're synchronized nightly) gets the event's own entry."""
    try:
        events = json.load(open(os.path.join(P.DATA, "hearings.json")))
    except (OSError, ValueError):
        return
    ga = str(P.assembly_of(session))
    for e in events:
        if (e.get("when") or "")[:10] < today or not e.get("hid") or not e.get("cid"):
            continue
        if e.get("sessions") and not any(re.match(r"\d+", s) and re.match(r"\d+", s).group() == ga for s in e["sessions"]):
            continue
        ids, house, names = {"hid": e["hid"], "cid": e["cid"]}, e["house"], {_comm(e.get("committee") or ""), _comm(e.get("name") or "")} - {""}
        bills = {re.sub(r"\s+", "", b).upper() for b in e.get("bills") or []}

        def same(entry, key):
            c, w = entry[0], entry[1]
            if not c.startswith(house + " ") or w[:10] != e["when"][:10]:
                return False
            if _comm(c) in names:
                return w.endswith("T00:00:00") or w[11:16] == e["when"][11:16]
            return key in bills
        for key, entries in out.items():
            for i, entry in enumerate(entries):
                if len(entry) == 2 and same(entry, key):
                    entries[i] = entry + [ids]
        for key in bills:
            if not re.fullmatch(r"(?:HB|SB|HJRCA|SJRCA)\d+", key):
                continue
            entries = out.setdefault(key, [])
            if not any(len(x) > 2 and x[2] == ids for x in entries):
                name = e.get("committee") or re.sub(r"^(?:(?:House|Senate)\s+)+", "", e.get("name") or "")
                if name:
                    entries.append([f"{house} {name}", e["when"], ids])
    for key in [k for k, v in out.items() if not v]:
        del out[key]


_PARTIES = {}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def seats(session):
    """(house, full name) -> seat id and party letter, from that Assembly's member lists (district and party)."""
    ga, seat_of, party_of = P.assembly_of(session), {}, {}
    for h, name in (("H", "House"), ("S", "Senate")):
        path = os.path.join(P.DATA, str(ga), f"{ga}{name}Members.xml")
        if not os.path.exists(path):
            continue
        for m in re.findall(r"<Member>(.*?)</Member>", open(path, encoding="utf-8-sig").read(), re.S):
            n = re.search(r"<Name>([^<]+)</Name>", m)
            d = re.search(r"<District>(\d+)</District>", m)
            party = re.search(r"<Party>([^<]*)</Party>", m)
            if n and d:
                seat_of[(h, untitled(text(n.group(1))))] = f"{h}:{int(d.group(1))}"
                party_of[(h, untitled(text(n.group(1))))] = (party.group(1) if party else "")[:1]
    return seat_of, party_of
