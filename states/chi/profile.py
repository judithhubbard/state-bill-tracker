"""Chicago: the settings and wording particular to the City Council (2026-12-21, the second city; states/chi/NOTES.md).

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py. Its code is "chi" (three letters, as
New York City's "nyc").

The Chicago City Council has one house of 50 members, one for each ward, "Alderperson". The shared code names houses by
letter; the Council's is "O" (its ordinances are "O2025-0017549": kept as "O20250017549", shown "O2025-0017549"). Seats
are "O:1" to "O:50". The Mayor presides over the Council and can veto an ordinance; two-thirds of all the members (34 of
50) can override (65 ILCS 20/21-16). Elections are nonpartisan: no party is shown.
"""
import json, os, re

from states.chi import terms as T

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "chi"))
SITE_DIR = "chi"

STATE_NAME = "Chicago"
STATE_NAME_IN = "Chicago"
REPS_WORD = "Alderperson"
MEMBERS_WORD = "Alderpersons"  # (build_data.py's members_word(): the members list's title and the footer's link)
SITE_NAME = "Chicago City Council Bill Tracker"
LEGISLATURE = "Chicago City Council"
TIMEZONE = "America/Chicago"
PUBLIC_URL = "https://statebilltracker.org/chi/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# A session is a Council term, four years from the inauguration in May after the city election (2019-23, 2023-27):
# terms.py. Ordinances not passed by the term's end are filed.
YEARS = 5  # (a term touches five calendar years: May 2023 to May 2027; build_data.py's monthly tables)
LOWER = "O"  # (Ordinances "O2025-...": a number's first letter is its house, as elsewhere)
LOWER_NAME = "Council"
TITLES = {"S": "Alderperson", "O": "Alderperson"}
STAT_CYCLE = False


def starts(until=None):
    return T.starts(until)


def session_of(year):
    """The term holding most of a year (a term starts in May): the one that started in or before it."""
    return max((s for s in starts(year) if s <= year), default=year)


def session_years(session):
    return 5


def session_end(session):
    return session + 4


# The Timing chart (build_data.py's month_counts()): a term from May (the new Council is sworn in in May) through the
# next April, four years; decisions in May of its last year fall in the months after it.
MONTH_START = 5

# The odds chart's two strands (build_data.py's insights(), sankey.js's o.strand; 2026-12-22, the owner): the Mayor's
# ordinances (the record's "program", the Office of the Mayor's members as sponsor) beside Alderpersons'. The Mayor's
# pass at about 93%, Alderpersons' policy ordinances at about 63%, nearly all the rest stopping in committee (2019-23).
# Past terms left out of each committee's figures (build_data.py, docs/data-traps.md, 2026-12-22): the 2019-23 records
# name the committee for 1,213 of the ordinances that got out of one but only 63 of the 561 that died there ("Referred"
# with no committee: the older system's), so every committee looked far more open than it was (92% for one whose
# ordinances got out about 71% of the time). The words are the page's note (tracker.html's Committees section).
COMM_UNNAMED = {2019: "2019–23 is left out: its records name the committee for few of the ordinances that died there."}

ODDS_SPLIT = {"names": ["The Mayor’s", "Alderpersons’"], "key": ["The Mayor’s ordinances", "Alderpersons’ ordinances"],
              "of": ["the Mayor’s", "Alderpersons’"]}


def session_months(session):
    return 48


def session_label(session):
    return f"{session}–{str(session + 4)[2:]}"


def previous_session(session):
    xs = starts(session)
    return xs[xs.index(session) - 1] if session in xs and xs.index(session) else None


CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""
DELEGATION_NAMES = set()

# The Mayor presides over the Council; there's no Speaker who refers bills. (The Council's President Pro Tempore and Vice
# Mayor are ceremonial posts here, left out: NOTES.md.)
LEADERS = {}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see committee_topic()), official subjects (unused), words in the title, used when no
# committee or category gives one). The shared 14 (test/data_check.py's TOPICS).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emissions?|pollut\w*|energy|electric\w*|solar|waste|recycl\w*|plastic\w*|trees?|stormwater|open space)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(wards?|special service areas?|tax increment|TIF)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue|budget|appropriation\w*|bonds?|levy|levies|fees?)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|guns?|police|CPD|courts?|curfew|fire department|emergency|public safety)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(child care|veteran\w*|seniors?|disabilit\w*|homeless\w*|shelters?|immigrant\w*|refugee\w*|food)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|hospital\w*|mental|pharmac\w*|drug\w*|opioid\w*|overdose\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(schools?|students?|teachers?|education\w*|college\w*|librar\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicles?|traffic|drivers?|transportation|transit|bus(?:es)?|streets?|parking|bicycl\w*|bikes?|pedestrian\w*|sidewalks?|taxi\w*|alleys?|airports?|O'Hare|Midway)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wages?|employees?|employ\w*|workers?|labor|pensions?|retirement|collective bargaining|leave)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlords?|tenants?|evictions?|rent\w*|zoning|buildings?|apartments?|landmark\w*)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(animals?|wildlife|parks?|lake ?front|beaches?|gardens?)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(elections?|voters?|voting|ballots?|campaign\w*|ethics|inspector general|public records|procurement|contract\w*|council|government)\b"),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumers?|business\w*|insurance|licens\w*|liquor|vendors?|peddl\w*|restaurant\w*|retail\w*|economic development|delivery)\b"),
    # The city has no constitution; the tag exists because the shared list of topics has it.
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}
# The Council's committees ("Committee on Finance" -> convert.comm_name(): "Finance") -> topic, by their words.
_COMMITTEE_TOPICS = [
    (r"^Finance|Budget", "tax"), (r"Housing|Zoning|Landmarks|Building", "housing"), (r"Environment|Energy", "env"),
    (r"Health", "health"), (r"Education|Child", "edu"),
    (r"Transportation|Pedestrian|Traffic|Aviation", "transp"), (r"Workforce", "labor"),
    (r"Public Safety|Police|Fire", "safety"), (r"Immigrant|Refugee|Human Relations", "human"),
    (r"License|Consumer|Economic|Special Events|Cultural", "biz"),
    (r"Ethics|Rules|Committees|Contracting|Government Operations", "gov"),
]
# The Clerk's categories (matterCategory's first part) -> topic, used before the committee's.
CATEGORY_TOPICS = {
    "BUDGET & APPROPRIATIONS": "tax", "BONDS & BOND ISSUES": "tax", "TAXES/TAX LEVIES": "tax", "TAX INCENTIVES": "tax",
    "FINANCE FUNDS": "tax", "TAX INCREMENT FINANCING DISTRICTS": "local", "SPECIAL SERVICE AREAS": "local",
    "BUSINESS IMPROVEMENT DISTRICT": "local", "ALLEY": "transp", "STREETS": "transp", "PARKING": "transp",
    "PUBLIC TRANSPORTATION": "transp", "PUBLIC WAY USAGE": "transp", "RESTRICTED RESIDENTIAL ZONES": "transp",
    "HISTORICAL LANDMARKS": "housing", "PROPERTY": "housing", "ENERGY/ENVIRONMENTAL ISSUES": "env",
    "VETERAN AFFAIRS": "human", "CITY COUNCIL": "gov", "CITY DEPARTMENTS/AGENCIES": "gov",
    "PERMITS/LICENSE/FEE EXEMPTIONS": "biz",
}


def committee_topic(name):
    for rx, tp in _COMMITTEE_TOPICS:
        if re.search(rx, name or ""):
            return tp
    return ""


COMMITTEE_TOPICS = {}
COUNTIES = []
DISTRICTS_PATH = os.path.join(DATA, "district_counties.json")
TOWNS_PATH = os.path.join(DATA, "district_towns.json")
DISTRICT_NAMES_PATH = os.path.join(DATA, "district_names.json")

# Ordinances for one place, by the Clerk's category: alleys, streets, parking and residential permit zones, special
# service areas and TIF districts, property, landmarks, the package-goods license limits on single blocks; honorary street
# names. (The category, not the title: convert.py passes it.)
_PLACE_CATS = re.compile(r"^(ALLEY|STREETS|PARKING|RESTRICTED RESIDENTIAL ZONES|SPECIAL SERVICE AREAS|TAX INCREMENT FINANCING"
                         r"|PROPERTY|HISTORICAL LANDMARKS|BUSINESS IMPROVEMENT DISTRICT|PUBLIC WAY USAGE|ENTERPRISE ZONES)"
                         r"|4-60-02[23]|Open Space Impact Fees|Class (?:6\(b\)|7\([a-d]\)|C|L|8)", re.I)
_NAMING = re.compile(r"Honorary Designation|\bhonorary\b.*\b(?:street|way|avenue)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]
# (Over half the non-routine ordinances are about one place by the Clerk's categories, 2026-12-21: 472 of 893 in
# 2023-27; data_check.py's limit for this place.)
PLACE_SHARE = 0.65


def narrow_kind(title, category=""):
    if _NAMING.search(category or "") or _NAMING.search(title or ""):
        return "naming"
    return "place" if _PLACE_CATS.search(category or "") else ""


# Mayors and the day each took office (the shared code's "governors": the Mayor can veto the Council's ordinances).
GOVERNORS = [("Emanuel", "2011-05-16"), ("Lightfoot", "2019-05-20"), ("Johnson", "2023-05-15")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


TRENDS = []
WORDING = []

# "About this data"'s sentence on photos (build_data.py): every Alderperson's is the City Clerk's own.
PHOTO_CREDIT = "Alderpersons' photos are the City Clerk's own, from its legislative records."


def seat_line(house, district):
    """A member's seat on their page and in search: "Ward 5" (build_data.py)."""
    return f"Ward {district}"
