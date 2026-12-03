#!/usr/bin/env python3
"""The law sections a New York bill changes, read from its law code (2026-12-03, the owner; notes/statute-links.md).

The Senate's API gives every bill a `lawCode`, written by the Legislative Bill Drafting Commission: "Amd §§510.10 &
530.20, CP L; add §642-a, Exec L", "Add Art 25 §§2560 - 2563, Pub Health L", "Amd Work Comp L, generally",
"Amd §3, Chap 108 of 2016". parse() turns it into refs, one per section (or article, or range, or whole law):

    {"act": "amd" | "add" | "rpl" | "ren", "law": "CPL" (the Senate's law id, None for the NYC code, the NYC charter and
     session laws), "name": "Criminal Procedure Law", "sec": "510.10" (the Senate's location id: upper case, "A7S3" in
     the constitution) or None, "art": "25" or None, "to": "2563" (a range's end) or None, "all": True ("generally"),
     "prop": True (amends a chapter "as proposed in" another bill: the section may not be law yet)}

heads(): each section's heading from the Senate's law trees (data/ny/law_heads.json.gz, states/ny/law_heads.py), so a
ref reads "Education Law § 7210: certificates of authorization". for_page(): what an opened bill's shard carries.

Usage: python3 states/ny/law_refs.py <session> [--heads FILE]   (prints the measurements in notes/statute-links.md)
"""
import gzip, json, os, re, sys
from collections import Counter

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HEADS = os.path.join(HERE, "data", "ny", "law_heads.json.gz")

# The law code's abbreviations -> the Senate's law ids (legislation.nysenate.gov/api/3/laws) and names. None: no page on
# the Senate's site (the New York City Administrative Code and Charter are the city's).
LAWS = {
    "Ab Prop L": "ABP", "ABC L": "ABC", "Ag & Mkts L": "AGM", "Al Co Gov L": "ACG", "Arts & Cul L": "ACA",
    "Bank L": "BNK", "BC L": "BSC", "Can L": "CAN", "Cannabis L": "CAN", "Civ Rts L": "CVR", "Civ Serv L": "CVS",
    "Civ Ser L": "CVS", "Cons Dists L": "SWC", "Const": "CNS", "Constn": "CNS", "Coop Corps L": "CCO", "Cor L": "COR",
    "County L": "CNT", "CP L": "CPL", "CPLR": "CVP", "Ct Claims Act": "CTC", "D & C L": "DCD", "Dom Rel L": "DOM",
    "Ec Dev L": "COM", "Ed L": "EDN", "EDP L": "EDP", "El L": "ELN", "Eld L": "ELD", "Emerg Hous Rent Cont L": "ERL",
    "Emerg Rent Cont L": "ERL", "Emerg Ten Prot Act of 1974": "ETP", "Emerg Prot Act of 1974": "ETP", "En Con L": "ENV",
    "Energy L": "ENG", "EPT L": "EPT", "Exec L": "EXC", "Fac Dev Corp Act": "FDC", "Fam Ct Act": "FCT",
    "Fam Ct L": "FCT", "Fin Serv L": "FIS", "Gen Assoc L": "GAS", "Gen Bus L": "GBS", "Gen City L": "GCT",
    "Gen Con L": "GCN", "Gen Muni L": "GMU", "Gen Ob L": "GOB", "Hway L": "HAY", "Indian L": "IND", "Ins L": "ISC",
    "Judy L": "JUD", "Lab L": "LAB", "Leg L": "LEG", "Lien L": "LIE", "Lim Lil L": "LLC", "Loc Fin L": "LFN",
    "Ment Hyg L": "MHY", "Mil L": "MIL", "Mult Dwell L": "MDW", "Mult Res L": "MRE", "Munic Home R L": "MHR",
    "N-PC L": "NPC", "Nav L": "NAV", "NYC Ad Cd": None, "NYC Chart": None, "NYC Civ Ct Act": "CCA",
    "NYC Health & Hosp Corp Act": "HHC", "NYS Med Care Fac Fin Ag Act": "MCF", "NYS Print L": "PPD", "Partn L": "PTR",
    "Pen L": "PEN", "Pers Prop L": "PEP", "Pks & Rec L": "PAR", "Priv Hous Fin L": "PVH", "Pub Auth L": "PBA",
    "Pub Bldg L": "PBB", "Pub Health L": "PBH", "Pub Hous L": "PBG", "Pub Lds L": "PBL", "Pub Lnds L": "PBL",
    "Pub Off L": "PBO", "Pub Serv L": "PBS", "R & SS L": "RSS", "Rail L": "RRD", "Rel Corp L": "RCO", "RP L": "RPP",
    "RPAP L": "RPA", "RPT L": "RPT", "RWB L": "PML", "SCPA": "SCP", "Sec Cl Cit L": "SCC", "Soc Serv L": "SOS",
    "St Ad Proc Act": "SAP", "St Fin L": "STF", "St Tech L": "STT", "State L": "STL", "Tax L": "TAX", "Town L": "TWN",
    "Transp Corps L": "TCP", "Transp L": "TRA", "UCCA": "UCT", "UDC Act": "UDA", "UDCA": "UDC", "UJCA": "UJC",
    "V & T L": "VAT", "Veterans' Services L": "VET", "Vil L": "VIL", "Vol Amb Wkr Ben L": "VAW", "Vol Ffs Ben L": "VOL",
    "Work Comp L": "WKC",
    # (Written short once or twice a session.)
    "UCC": "UCC", "En Con": "ENV", "RPT": "RPT", "Pub Health": "PBH", "EL L": "ELN",
}
# The names the page shows (the Senate's, with "Law" where the law's own title has it).
NAMES = {
    "ABC": "Alcoholic Beverage Control Law", "ABP": "Abandoned Property Law", "ACA": "Arts and Cultural Affairs Law",
    "ACG": "Alternative County Government Law", "AGM": "Agriculture and Markets Law", "BNK": "Banking Law",
    "BSC": "Business Corporation Law", "CAN": "Cannabis Law", "CCA": "New York City Civil Court Act",
    "CCO": "Cooperative Corporations Law", "CNS": "Constitution", "CNT": "County Law", "COM": "Economic Development Law",
    "COR": "Correction Law", "CPL": "Criminal Procedure Law", "CTC": "Court of Claims Act",
    "CVP": "Civil Practice Law and Rules", "CVR": "Civil Rights Law", "CVS": "Civil Service Law",
    "DCD": "Debtor and Creditor Law", "DOM": "Domestic Relations Law", "EDN": "Education Law",
    "EDP": "Eminent Domain Procedure Law", "ELD": "Elder Law", "ELN": "Election Law", "ENG": "Energy Law",
    "ENV": "Environmental Conservation Law", "EPT": "Estates, Powers and Trusts Law",
    "ERL": "Emergency Housing Rent Control Law", "ETP": "Emergency Tenant Protection Act", "EXC": "Executive Law",
    "FCT": "Family Court Act", "FDC": "Facilities Development Corporation Act", "FIS": "Financial Services Law",
    "GAS": "General Associations Law", "GBS": "General Business Law", "GCN": "General Construction Law",
    "GCT": "General City Law", "GMU": "General Municipal Law", "GOB": "General Obligations Law", "HAY": "Highway Law",
    "HHC": "Health and Hospitals Corporation Act", "IND": "Indian Law", "ISC": "Insurance Law", "JUD": "Judiciary Law",
    "LAB": "Labor Law", "LEG": "Legislative Law", "LFN": "Local Finance Law", "LIE": "Lien Law",
    "LLC": "Limited Liability Company Law", "MCF": "Medical Care Facilities Finance Agency Act",
    "MDW": "Multiple Dwelling Law", "MHR": "Municipal Home Rule Law", "MHY": "Mental Hygiene Law", "MIL": "Military Law",
    "MRE": "Multiple Residence Law", "NAV": "Navigation Law", "NPC": "Not-for-Profit Corporation Law",
    "PAR": "Parks, Recreation and Historic Preservation Law", "PBA": "Public Authorities Law",
    "PBB": "Public Buildings Law", "PBG": "Public Housing Law", "PBH": "Public Health Law", "PBL": "Public Lands Law",
    "PBO": "Public Officers Law", "PBS": "Public Service Law", "PEN": "Penal Law", "PEP": "Personal Property Law",
    "PML": "Racing, Pari-Mutuel Wagering and Breeding Law", "PPD": "State Printing and Public Documents Law",
    "PTR": "Partnership Law", "PVH": "Private Housing Finance Law", "RCO": "Religious Corporations Law",
    "RPA": "Real Property Actions and Proceedings Law", "RPP": "Real Property Law", "RPT": "Real Property Tax Law",
    "RRD": "Railroad Law", "RSS": "Retirement and Social Security Law", "SAP": "State Administrative Procedure Act",
    "SCC": "Second Class Cities Law", "SCP": "Surrogate's Court Procedure Act", "SOS": "Social Services Law",
    "STF": "State Finance Law", "STL": "State Law", "STT": "State Technology Law",
    "SWC": "Soil and Water Conservation Districts Law", "TAX": "Tax Law", "TCP": "Transportation Corporations Law",
    "TRA": "Transportation Law", "TWN": "Town Law", "UCC": "Uniform Commercial Code", "UCT": "Uniform City Court Act", "UDA": "Urban Development Corporation Act",
    "UDC": "Uniform District Court Act", "UJC": "Uniform Justice Court Act", "VAT": "Vehicle and Traffic Law",
    "VAW": "Volunteer Ambulance Workers' Benefit Law", "VET": "Veterans' Services Law", "VIL": "Village Law",
    "VOL": "Volunteer Firefighters' Benefit Law", "WKC": "Workers' Compensation Law",
}
OTHER_NAMES = {"NYC Ad Cd": "New York City Administrative Code", "NYC Chart": "New York City Charter"}
_ABBRS = sorted(LAWS, key=len, reverse=True)
ACTS = {"add": "add", "amd": "amd", "rpld": "rpl", "ren": "ren", "rpld & add": "rpl+add", "rpld & rpld": "rpl"}
_TOK = re.compile(r"(?i)(?P<act>\b(?:rpld & add|rpld|amd|add|ren)\b)|(?P<tobe>\bto be\b)|(?P<head>\bArt Head\b)"
                  r"|(?P<art>\bArts?\s+(?P<artn>[\dIVXLC]+[\w.-]*))|(?P<title>\b(?:Title|Part|Subpart)\s+[\w.-]+)"
                  r"|(?P<sub>\bsub(?:s|¶|§§?)?(?=[\s(]|$)|¶)|(?P<sec>§§?)|(?P<dash>\s-\s)|(?P<num>\b[RS]?\d[\w.-]*|\b[IVXL]+\b)|(?P<gen>\bgenerally\b)")
PROPOSED = re.compile(r"\s*\(as proposed in [^)]*\)\s*$", re.I)
CHAPTER = re.compile(r"(?i)\bChap\s*(\d*)\s*(?:of|/)\s*(\d{4})\s*$")


def _law_of(part):
    """(abbreviation, the part without it) for a part of a law code; abbreviation None when it names no law we know."""
    for a in _ABBRS:
        if part.endswith(a) and (len(part) == len(a) or not part[-len(a) - 1].isalpha()):
            return a, part[: -len(a)].rstrip(" ,")
    m = CHAPTER.search(part)
    if m:
        return "chap", part[: m.start()].rstrip(" ,")
    return None, part


def loc(sec, law):
    """The Senate's location id for a section as the law code writes it: "7208-a" -> "7208-A"; the constitution's
    "A7S3"."""
    s = sec.upper().rstrip(".")
    # (The CPLR's rules, "R3403" in the law code, are "3403" to the Senate.)
    if law == "CVP" and re.match(r"^R\d", s):
        s = s[1:]
    return s


def parse(law_code):
    """The refs (above) in a law code, in its order, without repeats."""
    out, seen = [], set()
    for part in re.split(r";\s*", law_code or ""):
        part = part.strip()
        if not part:
            continue
        prop = bool(PROPOSED.search(part))
        part = PROPOSED.sub("", part)
        # "Amd Work Comp L, generally": many sections of the law.
        gen = re.search(r",\s*generally\s*$", part, re.I)
        if gen:
            part = part[: gen.start()]
        abbr, rest = _law_of(part)
        if abbr == "chap" or abbr is None:
            # A session law (a chapter of the laws of a year) or a law code we can't read: no section page.
            m = CHAPTER.search(part)
            out.append({"act": None, "law": None, "chap": f"{m[1]}/{m[2]}" if m else None, "raw": part, "prop": prop})
            continue
        law = LAWS[abbr]
        name = NAMES.get(law) or OTHER_NAMES.get(abbr) or abbr
        act, art, in_secs, prev, ren_to, pending_art = "amd", None, False, None, False, None
        refs = []

        def emit(**kw):
            r = {"act": act, "law": law, "name": name, "sec": None, "art": art, "to": None, "prop": prop}
            r.update(kw)
            refs.append(r)

        def flush_art():
            nonlocal pending_art
            if pending_art is not None:
                emit(sec=None, art=pending_art)
                pending_art = None

        for m in _TOK.finditer(rest):
            g = m.lastgroup
            if g == "act":
                flush_art()
                act, art, in_secs, prev, ren_to = ACTS.get(m[0].lower(), "amd"), None, False, None, False
            elif g == "tobe":
                ren_to = True
            elif g == "head":
                # "Art 14 Art Head": the article's heading.
                pending_art = None
                emit(sec=None, art=art, head=True)
            elif g == "art":
                flush_art()
                art, in_secs = m["artn"], False
                pending_art = art
            elif g == "title":
                pass
            elif g == "sec":
                pending_art = None
                in_secs, prev = True, None
            elif g == "sub":
                # "§28-b sub 3 ¶(a)": a subdivision or paragraph of the section just named, not a section (and
                # repealing a part of a section changes it).
                in_secs = False
                if refs and refs[-1]["sec"] and refs[-1]["act"] in ("rpl", "rpl+add"):
                    refs[-1]["act"] = "amd"
            elif g == "dash":
                prev = ("range", prev)
            elif g == "num":
                if not in_secs and not (law == "CVP" and m[0][:1] in "Rr" and m[0][1:2].isdigit()):
                    continue
                if ren_to:
                    # ("Ren §§1320 & 1321 to be §§1321 & 1322": the new numbers aren't refs of their own.)
                    continue
                n = loc(m[0], law)
                if isinstance(prev, tuple) and prev[0] == "range" and refs and refs[-1]["sec"] == prev[1]:
                    refs[-1]["to"] = n
                    prev = n
                    continue
                if law == "CNS" and art:
                    emit(sec=f"A{art.upper()}S{n}")
                else:
                    emit(sec=n)
                prev = n
            elif g == "gen":
                pending_art = None
                emit(sec=None, art=None, all=True)
        flush_art()
        if gen or not refs:
            emit(sec=None, art=None, all=True)
        for r in refs:
            k = (r["act"], r["law"], r.get("name"), r["sec"], r["art"], r.get("all"))
            if k not in seen:
                seen.add(k)
                out.append(r)
    return out


def load_heads(path=HEADS):
    """{law id: {location id: heading}} (states/ny/law_heads.py); {} when not downloaded."""
    try:
        d = json.load(gzip.open(path, "rt"))
    except (OSError, ValueError):
        return {}
    if "laws" not in d:  # (the first, flat copy)
        d.pop("_asked", None)
        return d
    out = {k: dict(v) for k, v in d["laws"].items()}
    # (The sections the laws' trees leave out, asked one at a time.)
    for k, h in d.get("one", {}).items():
        law, loc = k.split("/", 1)
        if h and law in out:
            out[law][loc] = h
    return out


def heading(heads, law, locid):
    t = (heads.get(law) or {}).get(locid)
    return re.sub(r"\s+", " ", t).strip().rstrip(".") if t else None


# A bill's rows, in a law piece (tracker.html's lawsBody()): per ref [act, law id, location, heading, range end, flags],
# the law's name looked up on the page (DATA.lawNames, from names()). Flags: "a" an article,
# "g" generally, "p" as proposed in another bill, "h" an article's heading.
RANK = {"add": 4, "rpl+add": 3, "rpl": 2, "amd": 1, "ren": 0}


def compact(refs, heads, is_law=False):
    """A bill's refs for its shard. A section the bill adds gets no heading unless the bill is law: 15% of the sections
    2025-26's other bills add have a number some other section already has in the Senate's copy (an earlier law took
    it, or the drafters reused it: A5736 adds § 837-y on police officers fired for misconduct, but § 837-y is now the
    office of gun violence prevention)."""
    out, at = [], {}
    for r in refs:
        if not r.get("law"):
            continue
        if r["sec"]:
            locid, flag = r["sec"], ""
        elif r.get("all"):
            locid, flag = "", "g"
        else:
            locid, flag = "A" + (r["art"] or ""), "a" + ("h" if r.get("head") else "")
        if r.get("prop"):
            flag += "p"
        h = heading(heads, r["law"], locid) if locid and (is_law or r["act"] != "add") else None
        row = [r["act"], r["law"], locid, h or "", r.get("to") or "", flag]
        # A section named twice ("ren §1320 ..., add §1320"): once, by what matters most (a new section, then a repeal).
        k = (r["law"], locid, flag)
        if locid and k in at:
            if RANK.get(r["act"], 0) > RANK.get(at[k][0], 0):
                at[k][0] = r["act"]
                if r["act"] == "add" and not is_law:
                    at[k][3] = ""
            continue
        at[k] = row
        out.append(row)
    for row in out:
        while row and row[-1] == "":
            row.pop()
    return out


def line(rows):
    """What the fold's line needs, in the bill's shard: [sections, [law ids in order]], plus the one section's location
    and flags when there's one (tracker.html's lawsFold())."""
    laws = list(dict.fromkeys(r[1] for r in rows))
    out = [len(rows), laws]
    if len(rows) == 1:
        out += [rows[0][2], rows[0][5] if len(rows[0]) > 5 else ""]
        while out[-1] == "":
            out.pop()
    return out


def for_page(recs, heads=None):
    """{record index: {"rows": compact refs, "line": line()}} for a session's records (the build's; their lawCode)."""
    heads = load_heads() if heads is None else heads
    out = {}
    for i, r in enumerate(recs):
        c = compact(parse(r.get("lawCode") or ""), heads, r.get("stage") == 5)
        if c:
            out[str(i)] = {"rows": c, "line": line(c)}
    return out


def checks(recs, heads=None):
    """test/data_check.py's checks of a session's records: [(level, message)]. docs/data-traps.md, "A section a bill
    adds reuses a number"."""
    heads = load_heads() if heads is None else heads
    out = []
    coded = [r for r in recs if r.get("lawCode")]
    parsed = [(r, parse(r["lawCode"])) for r in coded]
    ok = lambda x: x.get("law") or x.get("chap") or x.get("name")
    whole = sum(1 for _, refs in parsed if refs and all(ok(x) for x in refs))
    linked = sum(1 for _, refs in parsed if any(x.get("law") for x in refs))
    share = whole / max(1, len(coded))
    unread = [r["lawCode"][:60] for r, refs in parsed if any(not ok(x) for x in refs)]
    out.append(("FAIL" if coded and share < 0.8 else "LOOK",
                f"law sections: {len(coded)} of {len(recs)} bills have a law code; {whole} ({100 * share:.1f}%) read whole, "
                f"{linked} name a section on the Senate's site" + (f"; unread, e.g. {unread[:3]}" if unread else "")))
    if not heads:
        out.append(("LOOK", "law sections: no headings downloaded (data/ny/law_heads.json.gz): the fold lists bare numbers"))
        return out
    changed = [(x["law"], x["sec"]) for _, refs in parsed for x in refs if x.get("law") in heads and x["sec"]
               and x["act"] != "add"]
    without = [f"{a} {b}" for a, b in changed if not heading(heads, a, b)]
    hshare = 1 - len(without) / max(1, len(changed))
    out.append(("FAIL" if len(heads) >= 50 and hshare < 0.95 else "LOOK",
                f"law sections: {len(changed) - len(without)} of {len(changed)} amended or repealed sections in {len(heads)} "
                f"laws have a heading ({100 * hshare:.1f}%)" + (f"; without, e.g. {without[:4]}" if without else "")))
    # The trap: a section a bill adds whose number an existing section already has. Its heading would be the other
    # section's, so compact() gives it none unless the bill is law.
    reused, wrong = [], []
    for r, refs in parsed:
        law_now = r.get("stage") == 5
        if law_now:
            continue
        reused += [f"{r['nums'][0]} {x['law']} {x['sec']}" for x in refs
                   if x["act"] == "add" and x.get("law") in heads and x["sec"] and heading(heads, x["law"], x["sec"])]
        wrong += [f"{r['nums'][0]} {row[1]} {row[2]}" for row in compact(refs, heads) if row[0] == "add" and len(row) > 3 and row[3]]
    out.append(("LOOK", f"law sections: {len(reused)} sections added by bills not yet law reuse a number the law already has "
                        f"(shown without heading or link), e.g. {reused[:3]}"))
    if wrong:
        out.append(("FAIL", f"law sections: {len(wrong)} sections added by bills not yet law shown with an existing section's "
                            f"heading, e.g. {wrong[:4]}"))
    return out


def names():
    """{law id: the page's name for it}."""
    return dict(NAMES)


def _measure(session, heads_path):
    p = os.path.join(HERE, "data", f"bills_{session}.json")
    d = json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p + ".gz", "rt"))
    bills = [b for b in d["bills"] if not b.get("resolution")]
    heads = load_heads(heads_path)
    c = Counter()
    per_bill, secs, uniq = [], Counter(), set()
    for b in bills:
        lc = b.get("lawCode") or ""
        c["bills"] += 1
        if not lc:
            c["no law code"] += 1
            continue
        refs = parse(lc)
        linked = [r for r in refs if r.get("law")]
        if any(r.get("law") for r in refs):
            c["some linkable ref"] += 1
        if refs and all(r.get("law") for r in refs):
            c["every part linkable"] += 1
        if any(r.get("law") is None and not r.get("chap") and r.get("raw") for r in refs):
            c["unread part"] += 1
        if any(r.get("chap") for r in refs):
            c["names a session law"] += 1
        if any(r.get("law") is None and r.get("name") for r in refs):
            pass
        n = sum(1 for r in linked if r["sec"])
        per_bill.append(n)
        for r in linked:
            kind = "section" if r["sec"] and not r.get("to") else "range" if r.get("to") else "all" if r.get("all") else "article"
            c["ref " + kind] += 1
            c["act " + str(r["act"])] += 1
            if r["sec"]:
                uniq.add((r["law"], r["sec"]))
                secs[r["law"]] += 1
                if heads.get(r["law"]):
                    c["sec, law tree here"] += 1
                    if heading(heads, r["law"], r["sec"]):
                        c["sec, heading found"] += 1
                    elif r["act"] in ("add",):
                        c["sec, new (no heading, expected)"] += 1
                    else:
                        c["sec, heading missing"] += 1
                        if c["sec, heading missing"] <= 25:
                            print("  missing:", b["printNo"], r["act"], r["law"], r["sec"], "|", lc[:100])
    for k, v in sorted(c.items()):
        print(f"{k:40} {v}")
    per_bill.sort()
    print("sections per bill with any: median", per_bill[len(per_bill) // 2], "max", per_bill[-1])
    print("distinct sections", len(uniq))
    print("by law:", secs.most_common(20))


if __name__ == "__main__":
    a = sys.argv[1:]
    _measure(a[0], a[a.index("--heads") + 1] if "--heads" in a else HEADS)
