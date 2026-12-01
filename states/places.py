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
2026-12-01 (2023-26 bills, every newly placed title read but Minnesota's, read in full once, 158): a record's own county
field (field_places(): Alabama's subject, South Carolina's county delegation); a city and township of one name in one
county, and in Minnesota a bare name as the city (CITY_FIRST); bodies opening a title ("Warner Robins Convention and
Visitors Bureau Authority Act"), "of"/"in" their city ("Housing Authority of New Orleans"); Georgia's judicial circuits
(GA_CIRCUITS) and official titles; Tennessee's private acts' formal titles before the short title; Delaware's charter
acts; aliases (COUNTY_ALIASES, PLACE_ALIASES) and cities since 2020 (NEW_PLACES); Delaware, Maine, Mississippi, Vermont
and Florida added to LOOSE_STATES. MN +160, GA +35, DE +25, SC +17, TN +16, AL +10, LA +9, ME +9, MS +7, RI +4, VT +4,
FL +2, VA +1; none wrong.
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
# (2026-12-01: Georgia's HB 169 of 2023 "Carrol County" (its official title: "Board of Education of Carroll County");
# Florida's "Miami Dade County"; Virginia's "King & Queen County".)
COUNTY_ALIASES = {"la": {"DeSoto": "De Soto Parish"}, "ga": {"Carrol": "Carroll County"},
                  "fl": {"Miami Dade": "Miami-Dade County"}, "va": {"King & Queen": "King and Queen County"},
                  # (Mississippi's typos: "Chicksaw County", "Lincolon County", "Grenda County")
                  "ms": {"Chicksaw": "Chickasaw County", "Lincolon": "Lincoln County", "Grenda": "Grenada County"}}
# Places a state's titles spell differently from the Census ("St. Mary's, City of": the Census's "St. Marys city", Camden
# County), as name -> the Census's name.
PLACE_ALIASES = {"ga": {"St. Mary's": "St. Marys"}, "mn": {"Taylor Falls": "Taylors Falls"}}
# Cities incorporated since the 2020 census and not in the Census table even as a Census-designated place, from the
# state's own record: Georgia's Mulberry, incorporated by Ga. L. 2024, p. 3518 (SB 333 of 2023, whose official title
# transfers "functions and responsibilities from Gwinnett County" to the new city).
# And Vermont's Essex Junction, a village in the Census table, a city since July 1, 2022 (its charter, approved by the
# Legislature in 2022: "the City of Essex Junction", H 516 of 2023).
NEW_PLACES = {"ga": {"Mulberry": ("city", ["Gwinnett County"])}, "vt": {"Essex Junction": ("city", ["Chittenden County"])}}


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
    for name, census in PLACE_ALIASES.get(st, {}).items():
        if census in places and name not in places:
            places[name] = list(places[census])
    for name, (kind, labels) in NEW_PLACES.get(st, {}).items():
        if all(c in cs for c in labels) and (kind, list(labels)) not in places.get(name, []):
            places.setdefault(name, []).append((kind, list(labels)))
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
        "muni_after": re.compile(rf"\b({P}) (Township|Borough|Village|Plantation){end}", I),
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
LOOSE_STATES = {"mn", "tn", "la", "al", "ga", "ri", "de", "me", "ms", "vt", "fl"}
# The kinds of local body a title names after its city (loose_places()'s "body"; 2026-11-30, Louisiana's).
BODY = (r"(?i:Downtown|Sewerage|Port Commission|Port\b|Public Housing Authority|Housing Authority|Planning Commission|Exhibition (?:Hall|Authority)|City Park|"
        r"Convention|Hospitality|Metropolitan|Economic Development|Development (?:District|Authority)|Fire Protection District|"
        r"Police Jury|Crime Prevention|Levee District|Recreation|Airport|Harbor|Transit|"
        # (Rhode Island's: "the Warwick City Charter", "the North Tiverton fire district", "the Burrillville Land Trust")
        r"(?:City|Town) Charter|Fire District|Water District|Sewer District|Sanitary District|(?:Regional )?School District|Public Schools|Land Trust|"
        # (Georgia's, 2026-12-01: "Macon Water Authority Act", "Warner Robins Convention and Visitors Bureau Authority",
        # "Dalton Independent School System", "Atlanta Board of Education", "Savannah Music Commission")
        r"Water Authority|Water and Sewer(?:age)? Authority|Public Facilities Authority|Board of Education|"
        r"(?:Independent )?School System|School Building Authority|Music Commission|Conference Center|"
        r"Community Improvement Districts?|Inner City Authority|Unification Commission|Authority for the Homeless|"
        # (Tennessee's and Mississippi's utilities, "the Bolivar Energy Authority", "the Greenwood Utilities Commission";
        # Rhode Island's "the Warwick schools district")
        r"Energy Authority|Utilities (?:Authority|Commission)|Power, Water and Sewerage|Convention Commission|Schools? District)\b")
# A direction before a district's town: "the North Tiverton fire district", "the Western Coventry Fire District".
DIRECTION = r"(?:(?:North|South|East|West|Western|Eastern|Northern|Southern) )?"
STRONG_AFTER = re.compile(r"^\s*(?:authorized|authorization|local (?:sales|option|lodging|food)|lodging tax|sales tax)\b", re.I)
NOT_AFTER = re.compile(r"^\s*(?:,|&|and\b|or\b|/|-\s*[A-Z])|^\s*(?:State )?(?:University|College|Community and Technical College|"
                       r"Technical (?:and Community )?College|Community College)\b"
                       # (a road between two places: "Luverne to Pipestone; Trunk Highway 75 reconstruction ...")
                       r"|^\s*to\s+[A-Z]"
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


CITY_FIRST = {"mn"}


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
    # (A city and a township of one name in the same county are one place either way: Minnesota's Rochester and
    # Rochester Township, both Olmsted's. 2026-12-01.)
    if ks and len({frozenset(c) for c in ks} | ({frozenset([county])} if county else set())) == 1:
        return sorted(ks[0])
    # (In Minnesota's titles a bare name is the city: its townships are written "Duluth Township" and its counties
    # "Ramsey County", so "Duluth; Spirit Mountain ..." is the city, not Duluth Township.)
    kinds = [(k, cs) for k, cs in places.get(key, []) if k != "CDP"]
    cities = [cs for k, cs in kinds if k == "city"]
    if st in CITY_FIRST and not county and len(cities) == 1 and all(k in ("city", "township") for k, _ in kinds):
        return sorted(set(cities[0])) or None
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
        "body": re.compile(rf"(?:\b[Tt]he |\b(?:for|of) |-|^\"?){DIRECTION}({N}) (?:(?:North|South|East|West|Area) )?{BODY}"),
        # (two places joined: "the Shreveport-Bossier Convention and Tourist Bureau", "the Foster-Glocester regional
        # school district", "The Exeter -- West Greenwich School District")
        "body_pair": re.compile(rf"\b({N})(?:- ?|/| -- | and )({N}) (?:(?:North|South|East|West|Parishes|Counties) )?{BODY}"),
        # (a body "of"/"in" its city ending the title: "Membership of the Housing Authority of New Orleans", "Parish
        # hospital service district in New Orleans"; 2026-12-01)
        "body_in": re.compile(rf"\b(?i:District|Authority|Commission|Board) (?:in|of) (?:the (?:City|Town) of )?({N})\s*\.?\s*$"),
        # (Rhode Island's titles: "Tiverton's New Construction Projects Act")
        "possessive": re.compile(rf"\b({N})'s\b"),
        "county_names": re.compile(rf"\b({_alt(cb, fold=False)})(?![\w'])"),
        # (a district "of" its town: "Amends charter of the Union Fire District of South Kingstown by ...")
        "body_of": re.compile(rf"\b(?:Fire|Water|Sewer|School) District of ({N}){end}"),
    }


# Alabama's local bills (2026-11-30): the synopsis opens with the place it's about, "Relating to Chilton County; to
# authorize the sheriff ..." (the title only "Sheriff, to authorize use of credit card or debit card"), and a class of
# municipality the title names with its city in parentheses, "Class 1 municipalities, (Birmingham), vacant property ...",
# "Class 3 municipality organized under Act 618 ... (Montgomery)". A class the title doesn't name a city for ("Class 2
# municipalities; ...") stays unplaced: the classes are population brackets, and which city is in one isn't the record's.
AL_RELATING = re.compile(r"^(?:SYNOPSIS:.{0,60}?\bAN ACT\s+)?Relating to ((?:the )?[A-Z][\w.' -]{1,40}? County)\s*[;,]", re.S)
AL_CLASS = re.compile(r"^Class \d+ municipalit(?:y|ies)\b[^;]{0,120}?\(([A-Z][\w.' -]{2,30})\)")
# Georgia's judicial circuits and their counties, from O.C.G.A. § 15-6-1 (the Code as of March 28, 2024; read
# 2026-12-01). A local bill naming one ("Rockdale Judicial Circuit; Superior Court judges; ...") is about its counties;
# circuits of more than MAX_COUNTIES counties (Ocmulgee, Pataula) aren't listed.
GA_CIRCUITS = {
    "Alapaha": "Atkinson Berrien Clinch Cook Lanier", "Alcovy": "Newton Walton", "Appalachian": "Fannin Gilmer Pickens",
    "Atlanta": "Fulton", "Atlantic": "Bryan Liberty McIntosh Tattnall Evans Long", "Augusta": "Burke Richmond",
    "Bell-Forsyth": "Forsyth", "Blue Ridge": "Cherokee", "Brunswick": "Appling Camden Glynn Wayne Jeff_Davis",
    "Chattahoochee": "Chattahoochee Harris Marion Muscogee Talbot Taylor", "Cherokee": "Bartow Gordon",
    "Clayton": "Clayton", "Cobb": "Cobb", "Columbia": "Columbia", "Conasauga": "Murray Whitfield",
    "Cordele": "Dooly Wilcox Crisp Ben_Hill", "Coweta": "Carroll Coweta Heard Meriwether Troup", "Dougherty": "Dougherty",
    "Douglas": "Douglas", "Dublin": "Laurens Johnson Twiggs Treutlen", "Eastern": "Chatham",
    "Enotah": "Towns Union Lumpkin White", "Flint": "Henry", "Griffin": "Spalding Pike Upson Fayette",
    "Gwinnett": "Gwinnett", "Houston": "Houston", "Lookout Mountain": "Catoosa Dade Chattooga Walker",
    "Macon": "Bibb Crawford Peach", "Middle": "Emanuel Jefferson Washington Toombs Candler",
    "Mountain": "Habersham Rabun Stephens", "Northeastern": "Hall Dawson",
    "Northern": "Elbert Hart Madison Oglethorpe Franklin", "Oconee": "Dodge Montgomery Pulaski Telfair Bleckley Wheeler",
    "Ogeechee": "Bulloch Effingham Jenkins Screven", "Paulding": "Paulding", "Piedmont": "Barrow Jackson Banks",
    "Rockdale": "Rockdale", "Rome": "Floyd", "South Georgia": "Baker Calhoun Decatur Grady Mitchell",
    "Southern": "Brooks Colquitt Echols Lowndes Thomas", "Southwestern": "Lee Macon Schley Stewart Sumter Webster",
    "Stone Mountain": "DeKalb", "Tallapoosa": "Haralson Polk", "Tifton": "Tift Irwin Worth Turner",
    "Toombs": "Glascock Lincoln McDuffie Taliaferro Warren Wilkes", "Towaliga": "Butts Monroe Lamar",
    "Waycross": "Pierce Coffee Charlton Ware Bacon Brantley", "Western": "Clarke Oconee"}
GA_CIRCUIT = re.compile(r"\b(" + "|".join(sorted(map(re.escape, GA_CIRCUITS), key=len, reverse=True)) + r") Judicial Circuit\b")
# Georgia's official titles (the record's "officialTitle"): the act's first clause, "A BILL to be entitled an Act to amend
# an Act providing for the compensation ... of the Board of Education of Carroll County, approved ...".
GA_ACT = re.compile(r"^A BILL to be entitled an Act (to [^;]{5,400})", re.I)
# Local bodies a title names without their place, whose territory a statute sets (2026-12-01): Louisiana's Capital Area
# Transit System, whose authority "shall extend to all of East Baton Rouge Parish and to all of the territory of such
# additional participating parishes as may elect to participate" (R.S. 48:1454; none has).
# Rhode Island's Chariho Regional School District, of "the towns of Charlestown, Richmond and Hopkinton" (its bond
# bills' own titles, H 8001 of 2024), all three in Washington County.
NAMED_BODIES = {"la": {"Capital Area Transit System": (r"\bCapital Area Transit System\b", ["East Baton Rouge Parish"])},
                "ri": {"Chariho": (r"\bChariho Regional School District\b", ["Washington County"])}}
TN_IN = re.compile(r"\bin ((?:the (?:City|Town) of )?[A-Z][\w.' ]{2,40}?(?: County)?)\.\s*$")
TN_PRIVATE = re.compile(r"^AN ACT to amend the private acts of ([A-Z][\w.' ]{2,30}? County)\b", re.I)
DE_CHARTER = re.compile(r"^An act to amend the charter of (the (?:city|town|village) of [\w.' -]{2,40}?) relating to\b", re.I)


def loose_places(st, r):
    """A local bill's counties where its title names its place without saying it's a place (above), or []; never when the
    title names another county as one ("Port St. Joe Port Authority, Franklin, Gadsden, Gulf, and Liberty Counties", a
    port authority growing into three more counties; 2026-12-01)."""
    got = _loose_places(st, r)
    if got:
        pats, title = _patterns(st), r.get("title") or ""
        named = {_county(st, n.group(1)) for k in ("county", "counties", "county_of", "counties_of")
                 for m in pats[k].finditer(title) for n in pats["names"].finditer(m.group(1))}
        if named - set(got) - {None}:
            return []
    return got


def _loose_places(st, r):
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
    if st == "de":
        # (Delaware's charter acts: the title is the subject alone, "Elections"; the long title names the town, "An act to
        # amend the Charter of the Town of Selbyville relating to elections.", 2026-12-01.)
        m = DE_CHARTER.match((r.get("summary") or "").strip())
        if m:
            return places_of(st, m.group(1), True)
    if st == "tn":
        # (A private act's formal title, the summary, ends with what it's about: "... relative to the Henry County Hospital
        # District.", "... litter abatement and control in Tipton County.", "AN ACT to amend the private acts of Weakley
        # County, ...", "... relative to the Bolivar Energy Authority."; read before the short title's own wording,
        # "outside of the ordinary course of business, including ...", 2026-12-01.)
        summ = (r.get("summary") or "").strip()
        for m in (L["relative"].search(summ), TN_IN.search(summ), TN_PRIVATE.search(summ)):
            if m and not REACHES_BEYOND.search(m.group(1)):
                got = places_of(st, m.group(1), True)
                if not got:
                    b = L["body"].search(m.group(1))
                    got = _one_place(st, b.group(1)) if b and b.group(1) not in WORDISH else None
                if got:
                    return got
    if not title or REACHES_BEYOND.search(title):
        return []
    if st == "ga":
        m = GA_CIRCUIT.search(title)
        if m:
            got = sorted({c for c in (county_label(st, x.replace("_", " ")) for x in GA_CIRCUITS[m.group(1)].split()) if c})
            return got if len(got) <= MAX_COUNTIES else []
        m = GA_ACT.match(re.sub(r"\s+", " ", r.get("officialTitle") or "").strip())
        if m:
            got = places_of(st, m.group(1))
            if got:
                return got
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
    # (Two places joined before a body, ahead of the lead's checks: "Cochran/Bleckley Airport Authority".)
    m = L["body_pair"].search(title) or (L["body_pair"].search(r.get("summary") or "") if st == "ri" else None)
    if m:
        a, b = _one_place(st, m.group(1)), _one_place(st, m.group(2))
        if a and b and len(set(a) | set(b)) <= MAX_COUNTIES:
            return sorted(set(a) | set(b))
    for name, (rx, labels) in NAMED_BODIES.get(st, {}).items():
        if re.search(rx, title):
            return list(labels)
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
            # (else a body named for the place may still say so: "Warner Robins Convention and Visitors Bureau
            # Authority Act; enact", Georgia's records naming no sponsor district)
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
    m = L["body_of"].search(title)
    if m and m.group(1) not in WORDISH:
        got = _one_place(st, m.group(1))
        if got:
            return got
    m = L["body_in"].search(title)
    if m and m.group(1) not in WORDISH:
        got = _one_place(st, m.group(1))
        if got:
            return got
    m = L["tail"].search(title)
    if m:
        got, mine = _one_place(st, m.group(1)), _sponsor_counties(st, r)
        if got and mine and set(got) & mine and m.group(1) not in WORDISH:
            return got
    return []


def field_places(st, r):
    """A local bill's counties from the record's own field, "placeField" (2026-12-01): the converter's copy of what the
    legislature's record says the bill is about, Alabama's subject ("Henry County"), South Carolina's referral to a
    county's legislative delegation. Read after the title (which names a city's every county: "City of Tallassee in Elmore
    and Tallapoosa Counties", whose subject says Elmore) and before loose_places()."""
    got = sorted({c for c in (county_label(st, x) for x in r.get("placeField") or []) if c})
    # (Not when the title names another of the state's counties: "Florence-Darlington Technical College", sent to
    # Darlington's delegation, serves Florence County too.)
    named = {_county(st, m.group(1)) for m in _loose_patterns(st)["county_names"].finditer(r.get("title") or "")}
    if named - set(got) - {None}:
        return []
    return got if got and len(got) <= MAX_PLACES else []


def fill(st, recs):
    """Fill each record's "places" from its title where the converter left none, and for a local bill (narrow "place")
    whose title the patterns don't place, from loose_places(). Returns how many were filled."""
    if st in ("ny", "us", "dc") or not table(st)[0]:
        return 0
    n = 0
    for r in recs:
        if not r.get("places"):
            local = r.get("narrow") == "place"
            got = places_of(st, r.get("title") or "", local)
            if not got and local:
                # (The field names the county; a city the title names may reach into the next one too: Birmingham's
                # bills, subject "Jefferson County", are Jefferson's and Shelby's.)
                field, loose = field_places(st, r), (loose_places(st, r) if st in LOOSE_STATES else [])
                got = loose if loose and set(field) <= set(loose) else field or loose
            if got:
                r["places"] = got
                n += 1
    return n
