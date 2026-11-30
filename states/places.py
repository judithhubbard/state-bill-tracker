"""Which counties a bill is only about, from its title, for every state but New York (whose converter has its own,
states/ny/convert.py's place_counties()): the "places" of a record, which "Hide bills about other places" reads.

A place counts only when the title names it as a place: "Los Angeles County", "County of Fresno", "Fulton and DeKalb
counties", "City of Houston", "Town of Cary", "Atlanta, City of" (Georgia's local bills), "Abington Township", "Houston
Independent School District". A bare name never counts ("Washington", "Lincoln", "Jackson", "Orange", "Marion" are
people and things too), except city names ending in "City" (Kansas City, Salt Lake City). Each named city, town or
township is tied to the counties it's in (states/place_counties.json, from the Census Bureau: tools/place_counties.py),
since a visitor's place is a county (or a town, tied to its counties the same way, tracker.html's homes()).

Bills that reach beyond the places they name stay statewide (no places): "statewide", "each county", "other than ...",
"except ...", "including ..." (a list of examples), "certain counties", and any bill naming more than MAX_PLACES places.
A wrong hide is worse than a missed one, so when in doubt a bill has no places.

A local bill (narrow "place") whose title names its place without saying it's a place gets loose_places() (2026-11-29,
only in LOOSE_STATES, each read): Minnesota's "Woodbury" and "Vergas authorized to ...", Tennessee's private acts from
the summary's "relative to the Town of Viola.", Rhode Island's "Authorizes Cranston to ...", Georgia's new cities
("Mableton, City of; ..."), and a name opening or ending the title when the place is in the sponsor's district's counties
(district_counties()). Read on 2023-26 bills: MN 275 newly placed, TN 112, LA 21, GA 6, RI 3, AL 1; samples of 30 (all
where fewer) right. 2026-11-30: Alabama's synopsis opening "Relating to Chilton County;" and a class of municipality whose
title names its city ("Class 1 municipalities, (Birmingham)"; AL_RELATING, AL_CLASS): 20 more, all read right; and a title
opening with two places ("Minneapolis and St. Paul; ...", MN HF 3199 of 2025): 1.
"""
import functools, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "place_counties.json")
MAX_PLACES = 3     # more named places than this: a regional or statewide bill
MAX_COUNTIES = 6   # (a city in several counties counts once, but all its counties are kept)
COUNTY_WORDS = r"County|Parish|Borough|Census Area"
# Wording that makes a bill reach beyond the places it names (New York's REACHES_BEYOND, and Texas's "certain").
REACHES_BEYOND = re.compile(r"\b(statewide|state-wide|each county|every county|all counties|any county|any municipality|each municipality|"
                            r"all municipalities|certain (?:counties|municipalities|cities|political subdivisions)|counties and municipalities|"
                            r"outside(?! of the)|except|other than|excluding|including|such as|similar to)\b"
                            # (a court case's name: "Mendez v. Westminster School District of Orange County", a lesson
                            # for every school)
                            r"|\sv\.\s"
                            # (a state official's home there: "the secretary of state to maintain a residence in Travis
                            # County", TX 2025, 2026-11-29)
                            r"|\b(?:maintain|keep|have)s? an? (?:official )?residence in\b", re.I)
# A named place in a "like the City of X" aside, or one the bill only compares with: not what the bill is about.
ASIDE = re.compile(r"\b(?:including|such as|like|e\.g\.|for example)\b", re.I)


def _base_county(name):
    """("Los Angeles", "County") from "Los Angeles County"; Virginia's "Richmond city" is a city (kind "city")."""
    m = re.match(rf"^(.*?) ({COUNTY_WORDS}|City and Borough|Municipality)$", name)
    if m:
        return m.group(1), "county"
    if name.endswith(" city"):
        return name[:-5], "city"  # Virginia's, Maryland's and Missouri's independent cities: counties of their own
    return name, "city"  # Carson City, the District of Columbia


@functools.lru_cache(maxsize=None)
def state_name(st):
    try:
        with open(TABLE) as f:
            return (json.load(f).get(st) or {}).get("n", "")
    except OSError:
        return ""


# Counties a state's own titles spell differently from the Census ("DeSoto Parish" in Louisiana's, "De Soto Parish" there).
COUNTY_ALIASES = {"la": {"DeSoto": "De Soto Parish"}}


@functools.lru_cache(maxsize=None)
def table(st):
    """(counties, county_by_base, places): the state's counties as the Census names them ("Alameda County"); each
    county's base name -> its label; each place's name -> [(kind, [county labels])]."""
    try:
        with open(TABLE) as f:
            d = json.load(f).get(st)
    except OSError:
        d = None
    if not d:
        return [], {}, {}
    cs = d["c"]
    county_by_base, places = {}, {}
    for c in cs:
        base, kind = _base_county(c)
        if kind == "county":
            county_by_base[base] = c
        else:
            places.setdefault(base, []).append(("city", [c]))
    for name, kinds, idx in d["p"]:
        for k in kinds.split("/"):
            places.setdefault(name, []).append((k, [cs[i] for i in idx]))
    for base, label in COUNTY_ALIASES.get(st, {}).items():
        if label in cs:
            county_by_base.setdefault(base, label)
    return cs, county_by_base, places


def _alt(names, fold=True):
    """One pattern for many names, as a trie ("Ab(?:erdeen|ington)|..."), which Python's re reads letter by letter (a
    plain list of 2,500 names took 3 ms a title). fold: for patterns that ignore case."""
    root = {}
    for n in ({n.lower() for n in names} if fold else set(names)):
        d = root
        for ch in n:
            d = d.setdefault(ch, {})
        d[""] = {}

    def emit(d):
        kids = sorted(k for k in d if k)
        if not kids:
            return ""
        alts = [re.escape(k) + emit(d[k]) for k in kids]
        body = alts[0] if len(alts) == 1 else "(?:" + "|".join(alts) + ")"
        return f"(?:{body})?" if "" in d else body
    return f"(?:{emit(root)})" if root else "(?!)"


@functools.lru_cache(maxsize=None)
def _patterns(st):
    """The state's patterns. They ignore case (North Carolina's titles are in capitals, Georgia writes "Dekalb County");
    in a title that isn't in capitals, places_of() keeps only names that start with a capital ("the city of commerce")."""
    cs, cb, places = table(st)
    C = _alt(cb)
    # (Census-designated places are only for tying a visitor's town to its county, never read in titles.)
    names = {n for n, ks in places.items() if any(k != "CDP" for k, _ in ks)}
    P = _alt(names)
    end = r"(?![\w'-])"
    LIST = rf"(?:{C})(?:(?:,\s*(?:and\s+|or\s+|&\s+)?|\s+(?:and|or|&)\s+)(?:{C}))*"
    cities = [n for n in names if n.endswith(" City") and n[:-5] not in cb]
    I = re.I
    return {
        # ("Atlantic, Cape May, Monmouth, or Ocean County": every name in the list)
        "county": re.compile(rf"\b({LIST}),? (?:{COUNTY_WORDS}){end}(?! of\b)", I),
        "county_of": re.compile(rf"\b(?:{COUNTY_WORDS}) of ({C}){end}", I),
        "counties": re.compile(rf"\b({LIST}),? (?:Counties|Parishes){end}", I),
        "counties_of": re.compile(rf"\b(?:Counties|Parishes) of ({LIST}){end}", I),
        "muni_of": re.compile(rf"\b(City|Town|Village|Borough|Township|Municipality|Plantation)s? of ({P}){end}", I),
        "muni_after": re.compile(rf"\b({P}) (Township|Borough|Village){end}", I),
        "comma_of": re.compile(rf"\b({P}), (City|Town|Village) of\b", I),
        "entity": re.compile(rf"\b({P}) (?:Independent |Unified |Consolidated |Community |Union |Area |City )?(?:School District|"
                             r"Hospital District|Water District|Municipal Utility District|Utility District|Port Authority|"
                             r"Housing Authority|Transit Authority|Airport Authority|Parking Authority|Sanitation District|"
                             rf"Community College District|Police Department|Fire Department){end}", I),
        # (names ending in "City" on their own: Kansas City, Salt Lake City; not "New Jersey City University")
        "bare_city": re.compile(rf"(?<!New )\b({_alt(cities)}){end}(?! (?:State )?(?:University|College))", I) if cities else None,
        "bare": re.compile(rf"\b({_alt(set(cb) | names, fold=False)}){end}"),
        "names": re.compile(rf"\b({C})\b", I),
        "indep": re.compile(rf"\b({_alt([c[:-5] for c in cs if c.endswith(' city')], fold=False)}) City{end}") if any(c.endswith(" city") for c in cs) else None,
        # (local bills only: a name opening the title, "Clearbrook;", "Brewton,", "Calhoun Co.,"; and "Mecklenburg Co")
        "lead": re.compile(rf"^(?:Constitutional amendment: )?({C}|{P})(?: ({COUNTY_WORDS}|Co\.?|Cty\.?))?\s*(?:[;,:]|\s[-–—]\s)", I),
        "abbrev": re.compile(rf"\b({C}) (?:Co|Cty)\b\.?", I),
    }


def _kind_fits(word, kind):
    word = word.lower()
    if word in ("municipality",):
        return kind in ("city", "town", "village", "borough", "township")
    if word in ("city", "town"):
        return kind in ("city", "town")
    return kind == word


def _counties_of(st, name, word=None):
    """The counties of a named place (word: the kind the title gives it), or None when the name isn't one."""
    _, cb, places = table(st)
    key = _key(st, name)
    hits = [c for k, cs in places.get(key, []) if k != "CDP" and (word is None or _kind_fits(word, k)) for c in cs]
    return sorted(set(hits)) or None


@functools.lru_cache(maxsize=None)
def _keys(st):
    _, cb, places = table(st)
    return {n.lower(): n for n in places}, {n.lower(): n for n in cb}


def _key(st, name):
    return _keys(st)[0].get(name.lower(), name)


def _county(st, name):
    return table(st)[1].get(_keys(st)[1].get(name.lower(), name))


def county_label(st, name):
    """A county's label ("McDowell County") from its name in any case, with or without "County"; None if it isn't one."""
    return _county(st, re.sub(rf"(?i)\s+(?:{COUNTY_WORDS})$", "", name.strip()))


def places_of(st, title, local=False):
    """The counties a bill's title says it's only about (sorted labels), or []. local: the record says it's a local bill
    (narrow "place": Georgia's, Minnesota's, Alabama's ...), so a place's name at the title's start counts on its own
    ("Clearbrook; water infrastructure ...", "Brewton, annexation", "Calhoun Co., license commissioner"), and names
    written without capitals ("the town of clayton")."""
    if not title or not table(st)[0]:
        return []
    upper = local or sum(ch.isupper() for ch in title) > 0.6 * max(1, sum(ch.isalpha() for ch in title))
    t = title
    if REACHES_BEYOND.search(t):
        return []
    pats = _patterns(st)
    named = {}  # place -> its counties

    def add(key, counties, at):
        if counties and (upper or key[1][:1].isupper()) and not ASIDE.search(t[max(0, at - 40):at]):
            named.setdefault((key[0], key[1].lower()), set()).update(counties)

    for m in pats["county_of"].finditer(t):
        add(("county", m.group(1)), [_county(st, m.group(1))], m.start())
    own = state_name(st).lower()
    for name in ("county", "counties", "counties_of"):
        for m in pats[name].finditer(t):
            for n in pats["names"].finditer(m.group(1)):
                # A county named like the state counts only as "County of Oklahoma": Oklahoma's titles name the state's
                # own laws "Oklahoma Counties and County Officers Act", "Oklahoma County Roads and Bridges Act" (shells),
                # and the Oklahoma County Clerk files financing statements for the whole state.
                if n.group(1).lower() == own:
                    continue
                add(("county", n.group(1)), [_county(st, n.group(1))], m.start())
    for m in pats["muni_of"].finditer(t):
        add(("place", m.group(2)), _counties_of(st, m.group(2), m.group(1)), m.start())
    for m in pats["muni_after"].finditer(t):
        add(("place", m.group(1)), _counties_of(st, m.group(1), m.group(2)), m.start())
    for m in pats["comma_of"].finditer(t):
        add(("place", m.group(1)), _counties_of(st, m.group(1), m.group(2)), m.start())
    for m in pats["entity"].finditer(t):
        # (a county's name before "School District" is the county's: "Fulton County School District" matched above)
        add(("place", m.group(1)), _counties_of(st, m.group(1)), m.start())
    if pats["bare_city"]:
        for m in pats["bare_city"].finditer(t):
            add(("place", m.group(1)), _counties_of(st, m.group(1)), m.start())
    # Virginia's, Maryland's and Missouri's independent cities: "Baltimore City - Alcoholic Beverages"
    if pats["indep"]:
        for m in pats["indep"].finditer(t):
            add(("place", m.group(1)), [f"{_keys(st)[0].get(m.group(1).lower(), m.group(1))} city"], m.start())
    if local:
        m = pats["lead"].match(t)
        if m:
            if m.group(2):
                add(("county", m.group(1)), [_county(st, m.group(1))], 0)
            else:
                add(("place", m.group(1)), _counties_of(st, m.group(1)) or [_county(st, m.group(1))], 0)
        for m in pats["abbrev"].finditer(t):
            add(("county", m.group(1)), [_county(st, m.group(1))], m.start())
    named = {k: {c for c in v if c} for k, v in named.items()}
    named = {k: v for k, v in named.items() if v}
    if not named:
        return []
    # Other places the title names without saying they're places ("urban enterprise zones in Garfield, Harrison, Keansburg,
    # ... and Buena Vista Township"): with them, a bill naming more than MAX_PLACES places isn't about one or a few.
    # (Some are people's names or words; they only ever take a bill's places away.)
    if not upper:
        bare = {m.group(1).lower() for m in pats["bare"].finditer(t)} - {k[1] for k in named}
        if len(named) + len(bare) > MAX_PLACES:
            return []
    # A county named beside a place ("Rush Township, Centre County": Pennsylvania has five Rush Townships) says which
    # one it is; and it's the same place, not another one.
    places = [k for k in named if k[0] == "place"]
    counties = set().union(*(named[k] for k in named if k[0] == "county")) if named else set()
    for p in places:
        if named[p] & counties:
            named[p] &= counties
    for k in [k for k in named if k[0] == "county"]:
        if any(named[k] <= named[p] for p in places):
            del named[k]
    if not named or len(named) > MAX_PLACES:
        return []
    out = sorted(set().union(*named.values()))
    return out if len(out) <= MAX_COUNTIES else []


def town_counties(st, towns):
    """For "Find your legislators": each town's counties, {townKey ("name|county"): [labels]}, from the towns list's
    own county (New Jersey's, New Hampshire's, Vermont's), a "(Wood County)" in its name (Wisconsin's, Michigan's,
    Pennsylvania's townships), or the Census table (by the town's name and kind: "Atlanta city", "Ann Arbor charter
    township", "Nashville-Davidson metropolitan government"). Maine's unorganized territories ("Argyle UT") aren't
    tied: their residents can look up their address."""
    cs, cb, places = table(st)
    if not cs:
        return {}
    labels = {c.lower(): c for c in cs}
    out = {}
    for t in towns:
        name, cty = t[0], t[1] if len(t) > 1 else ""
        got = []
        par = re.search(r"\(([^()]+)\)$", name)
        if name.lower() in labels:
            got = [labels[name.lower()]]  # (a county, or Virginia's "Alexandria City")
        elif cty and (f"{cty} County".lower() in labels or cty.lower() in labels):
            got = [labels.get(f"{cty} County".lower()) or labels[cty.lower()]]
        elif par and par.group(1).lower() in labels:
            got = [labels[par.group(1).lower()]]
        else:
            bare = re.sub(r"\s*\([^()]*\)$", "", name)
            bare = re.sub(r"\s+(?:unified|consolidated|metropolitan|metro) government$", "", bare)
            bare = re.sub(r" charter township$", " township", bare)
            m = re.match(r"^(.*?) (city and borough|city|town|village|borough|township|plantation|municipality|corporation|CDP)$", bare)
            base, kind = (m.group(1), m.group(2)) if m else (bare, None)
            kind = {"city and borough": "city", "municipality": "city", "corporation": "city"}.get(kind, kind)
            for b in (base, f"{base} City", re.split(r"[-/,]", base)[0].strip()):
                hits = [c for k, cs2 in places.get(b, []) if kind is None or k == kind
                        or (kind in ("city", "town") and k in ("city", "town")) for c in cs2]
                if hits:
                    got = sorted(set(hits))
                    break
        if got:
            out[f"{t[0]}|{cty}"] = got
    return out


@functools.lru_cache(maxsize=None)
def district_counties(st):
    """{("H" | "S", district): {county labels}} from the state's data/<st>/district_towns.json (each town and the districts
    covering it: [name, county, senate [[d, %]], house [[d, %]]]), the towns tied to counties as town_counties() ties
    them. Districts with no town listed (rural ones in some states) are missing: a bill of theirs isn't checked, so
    isn't tied."""
    path = os.path.join(HERE, "..", "data", st, "district_towns.json")
    try:
        with open(path) as f:
            towns = json.load(f)
    except (OSError, ValueError):
        return {}
    tied = town_counties(st, [t[:2] for t in towns if isinstance(t, list) and t])
    out = {}
    for t in towns:
        if not isinstance(t, list) or len(t) < 3:
            continue
        cs = tied.get(f"{t[0]}|{t[1] if len(t) > 1 else ''}") or []
        for h, i in (("S", 2), ("H", 3)):
            for x in (t[i] if len(t) > i and isinstance(t[i], list) else []):
                if isinstance(x, list) and x and x[0]:
                    out.setdefault((h, int(x[0])), set()).update(cs)
    return out


def _sponsor_counties(st, r):
    """The counties of the sponsor's district (the first version's), or None when that isn't known."""
    v = (r.get("vers") or [{}])[0]
    d, num = v.get("district"), (v.get("p") or (r.get("nums") or [""])[0] or "")
    if not d or not isinstance(d, int) or not num:
        return None
    return district_counties(st).get(("S" if num[:1] == "S" else "H", d)) or None


# A local bill's title that names its place on its own, after the patterns above found none (2026-11-29):
# - the title is the place's name alone ("Woodbury", "Taconite and Pengilly": Minnesota's House titles), or the name then
#   "authorized" or a local tax ("Vergas authorized to impose local sales and use tax", "St. Paul local sales tax
#   extended"), or "Authorizes Cranston to ..." (Rhode Island);
# - Tennessee's private acts, "Subject to local approval, ...": the record's summary is the act's formal title, which ends
#   "relative to the charter of Ashland City." / "relative to Madison County.";
# - a name opening the title before other words ("Duluth International Airport ...", "New Orleans Sewerage and Water
#   Board"), or ending it ("... District in New Orleans"), only when the place is in the sponsor's district's counties
#   (district_counties()): "Walker West Music Academy funding" (St. Paul's) isn't about Walker, Cass County.
# A name the Census table has as more than one place (two Rush Townships) isn't taken here.
# The states whose newly placed bills were read (2026-11-29: 30 a state, or all where fewer, all right); another state is
# added once its own sample has been read.
LOOSE_STATES = {"mn", "tn", "la", "al", "ga", "ri"}
# The kinds of local body a title names after its city (loose_places()'s "body"; 2026-11-30, Louisiana's).
BODY = (r"(?i:Downtown|Sewerage|Port Commission|Port\b|Housing Authority|Planning Commission|Exhibition Hall|City Park|"
        r"Convention|Hospitality|Metropolitan|Economic Development|Development (?:District|Authority)|Fire Protection District|"
        r"Police Jury|Crime Prevention|Levee District|Recreation|Airport|Harbor|Transit|"
        # (Rhode Island's: "the Warwick City Charter", "the North Tiverton fire district", "the Burrillville Land Trust")
        r"(?:City|Town) Charter|Fire District|Water District|(?:Regional )?School District|Public Schools|Land Trust)\b")
# A direction before a district's town: "the North Tiverton fire district", "the Western Coventry Fire District".
DIRECTION = r"(?:(?:North|South|East|West|Western|Eastern|Northern|Southern) )?"
STRONG_AFTER = re.compile(r"^\s*(?:authorized|authorization|local (?:sales|option|lodging|food)|lodging tax|sales tax)\b", re.I)
NOT_AFTER = re.compile(r"^\s*(?:,|&|and\b|or\b|/|-\s*[A-Z])|^\s*(?:State )?(?:University|College|Community and Technical College|"
                       r"Technical College|Community College)\b"
                       # (an area or region named for its city: "Baton Rouge Area Chamber of Commerce")
                       r"|^\s*(?i:area|regional|region)\b")
# Place names that are also words a title opens with ("Delta Agriculture Research and Sustainability District",
# Louisiana's village of Delta): taken only as a whole title or before a strong word.
WORDISH = {"Delta", "Central", "Gulf", "Coastal", "Union", "Liberty", "Commerce", "Independence", "Enterprise", "Unity",
           "Harmony", "Friendship", "Industry", "Energy", "Progress", "Victory", "Welcome", "Hope", "Plain", "Plains",
           "Prairie", "Mountain", "Valley", "Bay", "Lake", "River", "Springs", "Island", "North", "South", "East", "West",
           "Northeast", "Northwest", "Southeast", "Southwest", "Midway", "Grant", "Justice", "Security", "Opportunity",
           "Promise", "Success", "Freedom", "Pleasant", "Fairview", "Center", "Lincoln", "Washington", "Jackson",
           "Jefferson", "Franklin", "Madison", "Marion", "Monroe", "Clay", "Hamilton", "Lee", "Grant", "Wayne"}


def _one_place(st, name):
    """The counties of a name that is one place in the state (a city, town or county), else None."""
    _, cb, places = table(st)
    key = _key(st, name)
    ks = [cs for k, cs in places.get(key, []) if k != "CDP"]
    county = _county(st, name)
    if len(ks) == 1 and not county:
        return sorted(set(ks[0])) or None
    if not ks and county:
        return [county]
    # (A city inside the county of its name is one place either way: Louisiana's Lafayette, in Lafayette Parish.)
    if len(ks) == 1 and county and set(ks[0]) == {county}:
        return [county]
    return None


@functools.lru_cache(maxsize=None)
def _loose_patterns(st):
    cs, cb, places = table(st)
    names = {n for n, ks in places.items() if any(k != "CDP" for k, _ in ks)} | set(cb)
    N = _alt(names, fold=False)
    end = r"(?![\w'-])"
    # (A city incorporated since the 2020 census is a Census-designated place in the table: "Mableton, City of", 2022.)
    cdp = {n for n, ks in places.items() if all(k == "CDP" for k, _ in ks)}
    D = _alt(cdp, fold=False)
    return {
        # (and "Hampton City of; ...", Georgia's form with its comma left out)
        "new_city": re.compile(rf"^(?:({D}|{N}),? (?:City|Town) of\b|(?:City|Town) of ({D}){end})"),
        "lead": re.compile(rf"^(?:The )?({N})(?: ({COUNTY_WORDS}))?{end}(.*)$", re.S),
        "pair": re.compile(rf"^\s*(?:and|&)\s+({N})\s*\.?\s*$"),
        "authorizes": re.compile(rf"^Authorizes (?:the (?:City|Town) of )?({N}) to\b"),
        "tail": re.compile(rf"\b(?:in|of) (?:the (?:City|Town) of )?({N})\s*\.?\s*$"),
        "relative": re.compile(r"\brelative to ((?:(?!\brelative to\b).){3,120}?)\.?\s*$", re.I | re.S),
        # (a list of two opening the title: "Minneapolis and St. Paul; transportation management organizations ...")
        "pair_lead": re.compile(rf"^\s*(?:and|&)\s+({N})\s*;"),
        # A local body named for its city, inside the title: "... of the Shreveport Downtown Development District",
        # "Employees of the New Orleans Sewerage and Water Board", "Ernest N. Morial-New Orleans Exhibition Hall".
        "body": re.compile(rf"(?:\b[Tt]he |-){DIRECTION}({N}) (?:(?:North|South|East|West) )?{BODY}"),
        # (two places joined: "the Shreveport-Bossier Convention and Tourist Bureau", "the Foster-Glocester regional
        # school district", "The Exeter -- West Greenwich School District")
        "body_pair": re.compile(rf"\b({N})(?:-| -- | and )({N}) (?:(?:North|South|East|West) )?{BODY}"),
        # (Rhode Island's titles: "Tiverton's New Construction Projects Act")
        "possessive": re.compile(rf"\b({N})'s\b"),
    }


# Alabama's local bills (2026-11-30): the synopsis opens with the place it's about, "Relating to Chilton County; to
# authorize the sheriff ..." (the title only "Sheriff, to authorize use of credit card or debit card"), and a class of
# municipality the title names with its city in parentheses, "Class 1 municipalities, (Birmingham), vacant property ...",
# "Class 3 municipality organized under Act 618 ... (Montgomery)". A class the title doesn't name a city for ("Class 2
# municipalities; ...") stays unplaced: the classes are population brackets, and which city is in one isn't the record's.
AL_RELATING = re.compile(r"^(?:SYNOPSIS:.{0,60}?\bAN ACT\s+)?Relating to ((?:the )?[A-Z][\w.' -]{1,40}? County)\s*[;,]", re.S)
AL_CLASS = re.compile(r"^Class \d+ municipalit(?:y|ies)\b[^;]{0,120}?\(([A-Z][\w.' -]{2,30})\)")


def loose_places(st, r):
    """A local bill's counties where its title names its place without saying it's a place (above), or []."""
    title = (r.get("title") or "").strip()
    L = _loose_patterns(st)
    if st == "ri":
        # (Rhode Island's bond and charter acts name their one place first in the official title, the summary field:
        # "Authorizing the City of Pawtucket to Provide for ... Public Recreational Facilities, Including ...", whose
        # "including" lists projects, not places.)
        m = re.match(r"Authorizing the (?:City|Town) of ([A-Z][\w.' -]{2,30}?) to\b", (r.get("summary") or "").strip(), re.I)
        if m:
            got = _one_place(st, m.group(1).title() if m.group(1).isupper() else m.group(1))
            if got:
                return got
        # ("Towns and Cities -- Tiverton's New Construction Projects Act", whose description lists "including" deadlines)
        m = L["possessive"].search(r.get("summary") or "")
        if m and m.group(1) not in WORDISH and not REACHES_BEYOND.search(r.get("summary") or ""):
            got = _one_place(st, m.group(1))
            if got:
                return got
    if not title or REACHES_BEYOND.search(title):
        return []
    if st == "al":
        m = AL_RELATING.match((r.get("summary") or "").strip())
        if m and not REACHES_BEYOND.search(m.group(1)):
            got = places_of(st, m.group(1))
            if got:
                return got
        m = AL_CLASS.match(title)
        if m:
            # (the city, also where a county has its name: "(Montgomery)")
            ks = [cs for k, cs in table(st)[2].get(_key(st, m.group(1)), []) if k != "CDP"]
            if len(ks) == 1 and ks[0]:
                return sorted(set(ks[0]))
    m = L["relative"].search(r.get("summary") or "")
    if m and re.match(r"^Subject to local approval\b", title) and not REACHES_BEYOND.search(m.group(1)):
        got = places_of(st, m.group(1))
        if got:
            return got
    m = L["authorizes"].match(title)
    if m:
        return _one_place(st, m.group(1)) or []
    m = L["new_city"].match(title)
    if m:
        name = m.group(1) or m.group(2)
        got = _one_place(st, name)
        if got:
            return got
        ks = table(st)[2].get(name) or []
        return sorted(ks[0][1]) if len(ks) == 1 and ks[0][0] == "CDP" and len(ks[0][1]) <= MAX_COUNTIES else []
    m = L["lead"].match(title)
    if m:
        name = m.group(1) + (f" {m.group(2)}" if m.group(2) else "")
        got, rest = _one_place(st, name), m.group(3)
        if got:
            if not rest.strip(" .") or STRONG_AFTER.match(rest):
                return got
            p = L["pair"].match(rest) or L["pair_lead"].match(rest)
            if p:
                other = _one_place(st, p.group(1))
                return sorted(set(got) | set(other)) if other and len(set(got) | set(other)) <= MAX_COUNTIES else []
            # (Not "Minneapolis and St. Paul; ...", a list read as its first name, nor a state college or university
            # named for its city: "St. Cloud State University campus improvement".)
            if NOT_AFTER.match(rest) or (m.group(1) in WORDISH and not m.group(2)):
                return []
            mine = _sponsor_counties(st, r)
            if mine and set(got) & mine:
                return got
            return []
    m = L["body_pair"].search(title) or (L["body_pair"].search(r.get("summary") or "") if st == "ri" else None)
    if m:
        a, b = _one_place(st, m.group(1)), _one_place(st, m.group(2))
        if a and b and len(set(a) | set(b)) <= MAX_COUNTIES:
            return sorted(set(a) | set(b))
    if st == "ri":
        # (Rhode Island's summary field is the bill's official title: "Authorizing the City of Warwick to Issue ...")
        got = places_of(st, (r.get("summary") or "").strip())
        if got:
            return got
    m = L["body"].search(title) or (L["body"].search(r.get("summary") or "") if st == "ri" else None)
    if not m and st == "ri":
        m = L["possessive"].search(title)
    if m and m.group(1) not in WORDISH:
        # (A body named for its city is about that city, whoever sponsors it; a city incorporated since 2020 is a
        # Census-designated place in the table: Louisiana's St. George, 2024.)
        got = _one_place(st, m.group(1))
        if not got:
            ks = table(st)[2].get(m.group(1)) or []
            got = sorted(ks[0][1]) if len(ks) == 1 and ks[0][0] == "CDP" and len(ks[0][1]) <= MAX_COUNTIES else None
        if got:
            return got
    m = L["tail"].search(title)
    if m:
        got, mine = _one_place(st, m.group(1)), _sponsor_counties(st, r)
        if got and mine and set(got) & mine and m.group(1) not in WORDISH:
            return got
    return []


def fill(st, recs):
    """Fill each record's "places" from its title where the converter left none, and for a local bill (narrow "place")
    whose title the patterns don't place, from loose_places(). Returns how many were filled."""
    if st in ("ny", "us", "dc") or not table(st)[0]:
        return 0
    n = 0
    for r in recs:
        if not r.get("places"):
            local = r.get("narrow") == "place"
            got = places_of(st, r.get("title") or "", local) or (loose_places(st, r) if local and st in LOOSE_STATES else [])
            if got:
                r["places"] = got
                n += 1
    return n
