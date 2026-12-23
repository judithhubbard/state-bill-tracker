"""Seattle: the settings and wording particular to the City Council (2026-12-23, the third city; states/sea/NOTES.md).

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py. Its code is "sea" (three letters, as
New York City's "nyc" and Chicago's "chi").

The Seattle City Council has one house of nine members: seven elected by district (Districts 1 to 7) and two citywide
(Positions 8 and 9), without party labels. The shared code names houses by letter; the Council's is "C" (its bills are
"Council Bill 121276", "CB 121276": kept as "CB121276"). Seats are "C:1" to "C:7" and "C:8", "C:9" for the citywide
positions (profile.js's atLarge: everyone has them). The Mayor signs or vetoes; two-thirds of all the members (6 of 9)
can override; a bill the Mayor neither signs nor returns within 10 days becomes law (City Charter, Art. IV, sec. 12).
"""
import json, os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "sea"))
SITE_DIR = "sea"

STATE_NAME = "Seattle"
STATE_NAME_IN = "Seattle"
REPS_WORD = "Councilmember"
MEMBERS_WORD = "Councilmembers"  # (build_data.py's members_word(): the members list's title and the footer's link)
SITE_NAME = "Seattle City Council Bill Tracker"
LEGISLATURE = "Seattle City Council"
TIMEZONE = "America/Los_Angeles"
PUBLIC_URL = "https://statebilltracker.org/sea/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# A session is a two-year Council period, from January of an even year: members elected in the odd-year November
# elections take office then (districts in 2023, 2027; the citywide positions in 2025, 2029), and the members elect a
# Council President and set up new committees. Bills are not renumbered and don't die at the period's end (the Clerk
# retires stale ones now and then): a bill still open when a new period begins is shown in the new one (convert.py).
FIRST = 2022
YEARS = 2
LOWER = "C"  # ("CB 121276": a number's first letter is its house, as elsewhere)
LOWER_NAME = "Council"
TITLES = {"S": "Councilmember", "C": "Councilmember"}
STAT_CYCLE = False
# The citywide positions' seats (C:8, C:9): they represent everyone (profile.js's atLarge).
AT_LARGE = (8, 9)
# History lines that really come years after a period: the City Clerk retires bills left open (2026-06-09 retired two
# levy bills of 2023). test/data_check.py doesn't take them for typos in the year.
LATE_LINES = r"Retired by the City Clerk"


def starts(until=None):
    """Every session's first year (even years from 2022) through the one holding `until` (default: this year)."""
    import datetime
    until = until or datetime.date.today().year
    return list(range(FIRST, until + 1, 2))


def session_of(year):
    return year - (year % 2)


def session_years(session):
    return 2


def session_end(session):
    return session + 1


def session_label(session):
    return f"{session}–{str(session + 1)[2:]}"


def previous_session(session):
    return session - 2 if session - 2 >= FIRST else None


CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""
DELEGATION_NAMES = set()

# The Council President (elected by the members for two years) presides and refers bills to committees. From the
# Council's own records (Legistar's office records and seattle.gov/council): Joy Hollingsworth from January 2026.
LEADERS = {"C": ("Joy Hollingsworth", "Council President", "her")}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see committee_topic()), official subjects (unused), words in the title). Seattle's
# committees join unrelated subjects ("Parks and City Light", "Finance, Native Communities, and Tribal Governments"), so
# the title decides first: its "relating to ..." clause, then the whole title; the committee only when neither names one.
# The shared 14 (test/data_check.py's TOPICS).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emissions?|pollut\w*|energy|electric\w*|City Light|solar|solid waste|garbage|recycl\w*|compost\w*|plastic\w*|trees?|stormwater|drainage|wastewater|sewer\w*|Seattle Public Utilities|water system|water rates?|utilit(?:y|ies)|sustainab\w*|watersheds?)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(neighborhoods?|Department of Neighborhoods|community councils?|annexation)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue|budget|appropriat\w*|bonds?|levy|levies|fees?|fiscal|funds?|debt|financ\w*)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|guns?|police|SPD|courts?|Municipal Court|jails?|fire department|Seattle Fire|emergency|public safety|traffic code|Criminal Code|weapons?|surveillance|crisis respon\w*|Community Assisted Response)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(human services|child care|veteran\w*|seniors?|older adults?|disabilit\w*|homeless\w*|shelters?|immigra\w*|refugee\w*|food|civil rights|human rights|discriminat\w*|Native|tribal)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|hospital\w*|mental|pharmac\w*|drug\w*|opioid\w*|overdose\w*|tobacco|cannabis)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(schools?|students?|teachers?|education\w*|preschool|college\w*|librar\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicles?|traffic|drivers?|transportation|transit|bus(?:es)?|streets?|parking|bicycl\w*|bikes?|pedestrian\w*|sidewalks?|taxi\w*|alleys?|bridges?|SDOT|light rail|ferr(?:y|ies)|skybridges?|right-of-way|rights-of-way)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wages?|employees?|employ\w*|workers?|labor|pensions?|retirement|collective bargaining|leave|civil service|compensation|personnel|app-based)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlords?|tenan\w*|evictions?|rent\w*|zoning|land use|buildings?|apartments?|landmarks?|historic preservation|Comprehensive Plan|construction codes?|residential|development standards)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(animals?|wildlife|parks?|Parks and Recreation|waterfronts?|beaches?|gardens?|salmon|creeks?|shoreline\w*|open space)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(elections?|voters?|voting|ballots?|campaign\w*|ethics|public records|procurement|contract\w*|council|government|City Clerk|Charter|Finance and Administrative Services|Seattle IT|information technology|real property|surplus|lease\w*|legal representation|recall|Mayor)\b"),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumers?|business\w*|insurance|licens\w*|liquor|vendors?|restaurant\w*|retail\w*|economic development|delivery|franchise\w*|cable|nightlife|Seattle Center|arts?|cultur\w*)\b"),
    # The city has a charter, not a constitution; the tag exists because the shared list of topics has it.
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}
# The Council's committees (convert.comm_name(): "Land Use and Sustainability") -> topic, by their first subject.
_COMMITTEE_TOPICS = [
    (r"^(?:Select )?Budget|^Finance", "tax"), (r"^Land Use|^Housing|Comprehensive Plan|Housing Levy|Renters", "housing"),
    (r"^Sustainability|^Economic Development, Technology, and City Light|^Parks and City Light", "env"),
    (r"^Parks", "ag"), (r"^Public Safety", "safety"), (r"^Human Services|^Public Assets and Homelessness", "human"),
    (r"^Transportation|Transportation Levy|Transportation Benefit", "transp"), (r"Labor", "labor"),
    (r"^Libraries|^Neighborhoods, Education|Preschool|Library Levy", "edu"), (r"^Governance", "gov"),
    (r"^Economic Development", "biz"),
]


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

# Ordinances for one place, by their titles: a street or alley vacation, a skybridge or other structure in the street
# by one owner's permission, a landmark's controls, one property bought, sold, leased, declared surplus or given an
# easement, a rezone of one site (a "contract rezone", "located at"), a deed accepted for a street.
_PLACE = re.compile(r"\b(?:vacat(?:e|ing|ion) (?:of )?(?:a |the |portions? of |a portion of )?(?:the )?(?:alley|street|right-of-way)"
                    r"|granting .{0,120}?permission to|skybridge|imposing controls upon|landmark designat\w*|a landmark"
                    r"|located at|contract rezone|rezone (?:of )?(?:land|property|a site)|accepting .{0,40}?(?:deeds?|easements?)"
                    r"|laying off,? opening|acqui\w* .{0,60}?real property|real property rights|surplus|easements?\b"
                    r"|(?:lease|sale|transfer|conveyance) of .{0,80}?(?:property|parcel|land)\b)", re.I)
_PERSON = re.compile(r"\b(?:claim of|settlement of the claim|on behalf of [A-Z][a-z]+ [A-Z][a-z]+)\b")
_ORG = re.compile(r"\bcollective bargaining agreement\b|\bfranchise (?:to|with|agreement)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]


def narrow_kind(title):
    if _PLACE.search(title or ""):
        return "place"
    if _PERSON.search(title or ""):
        return "person"
    if _ORG.search(title or ""):
        return "org"
    return ""


# Mayors and the day each took office (the shared code's "governors": the Mayor signs or vetoes the Council's bills).
GOVERNORS = [("Durkan", "2017-11-28"), ("Harrell", "2022-01-01"), ("Wilson", "2026-01-01")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


TRENDS = []
WORDING = []

# "About this data"'s sentence on photos (build_data.py): every Councilmember's is the Council's own.
PHOTO_CREDIT = "Councilmembers' photos are the Council's own, from seattle.gov."


def seat_line(house, district):
    """A member's seat on their page and in search: "District 1 (West Seattle, South Park ...)", "Position 8 (citywide)"
    (build_data.py)."""
    try:
        name = json.load(open(DISTRICT_NAMES_PATH)).get(house, {}).get(str(district))
    except (OSError, ValueError):
        name = None
    return name or (f"Position {district} (citywide)" if district in AT_LARGE else f"District {district}")
