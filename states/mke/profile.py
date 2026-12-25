"""Milwaukee: the settings and wording particular to the Common Council (2026-12-25, the fourth city; states/mke/NOTES.md).

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py. Its code is "mke" (three letters, as
New York City's "nyc", Chicago's "chi" and Seattle's "sea").

The Milwaukee Common Council has one house of fifteen members, one for each aldermanic district, elected without party
labels for four-year terms that begin the third Tuesday in April of presidential-election years (City Charter s. 2-03:
2020, 2024, 2028). The shared code names houses by letter; the Council's is "F" (its records are Common Council files,
"File 260700", kept as "F260700": the Clerk's numbers are digits alone). Seats are "F:1" to "F:15". The Mayor signs or
vetoes; an act the Mayor doesn't return within 7 days (Saturdays, Sundays and holidays excluded) takes effect as if
signed; two-thirds of the members (10 of 15) can override (City Charter s. 4-23).
"""
import json, os, re

from states.mke import terms as T

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "mke"))
SITE_DIR = "mke"

STATE_NAME = "Milwaukee"
STATE_NAME_IN = "Milwaukee"
REPS_WORD = "Alderperson"
MEMBERS_WORD = "Alderpersons"  # (build_data.py's members_word(): the members list's title and the footer's link)
SITE_NAME = "Milwaukee Common Council Bill Tracker"
LEGISLATURE = "Milwaukee Common Council"
TIMEZONE = "America/Chicago"
PUBLIC_URL = "https://statebilltracker.org/mke/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# A session is a Council term, four years from the third Tuesday in April (terms.py: 2020-24, 2024-28). Files are not
# renumbered by term and don't die at its end: the Council places old ones on file now and then, and some pass years
# later, so a file still open when a new term begins is shown in the new one (convert.py, as Seattle's).
YEARS = 5  # (a term touches five calendar years: April 2024 to April 2028; build_data.py's monthly tables)
LOWER = "F"  # ("F260700": a number's first letter is its house, as elsewhere)
LOWER_NAME = "Council"
TITLES = {"S": "Alderperson", "F": "Alderperson"}
STAT_CYCLE = False
# History lines that really come years after a term: files left open are placed on file, or passed, in the next term
# (2019's file 191677 placed on file 2026-12-15). test/data_check.py doesn't take them for typos in the year.
LATE_LINES = r"^(Placed on file|Passed the Council|Signed by the Mayor|Became law|Published|Recommended)"


def starts(until=None):
    return T.starts(until)


def session_of(year):
    """The term holding most of a year (a term starts in April): the one that started in or before it."""
    return max((s for s in starts(year) if s <= year), default=year)


def session_years(session):
    return 5


def session_end(session):
    return session + 4


# The Timing chart (build_data.py's month_counts()): a term from April through the next March, four years.
MONTH_START = 4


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

# The Common Council President, elected by the members, presides and assigns files to committees. From the Council's own
# pages (city.milwaukee.gov/CommonCouncil, "José G. Pérez, Common Council President").
LEADERS = {"F": ("José G. Pérez", "Common Council President", "his")}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see committee_topic()), official subjects (unused), words in the title). Milwaukee's
# titles are short and plain ("relating to the sale of chatbot toys"), so the title decides first; its committee only when
# the title names nothing. The shared 14 (test/data_check.py's TOPICS).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emissions?|pollut\w*|energy|electric\w*|solar|waste|garbage|recycl\w*|compost\w*|plastic\w*|trees?|stormwater|storm water|sewers?|downspouts?|lead service lines?|lead|water works|water quality|sustainab\w*|odor|litter\w*|dumping|benchmarking|floodplain|shoreland|wetlands?)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(neighborhood (?:plans?|strategic)|business improvement districts?|tax incremental districts?|neighborhood improvement districts?|aldermanic district|annexation|Neighborhood Plan)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue|budget|appropriat\w*|bonds?|levy|levies|fees?|fiscal|funds?|debt|financ\w*|assessment|assessor\w*|vehicle registration fee)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|guns?|police|courts?|Municipal Court|fire department|fire and police|fireworks|emergenc\w*|public safety|weapons?|penalt\w*|fines?|theft|stolen|curfew|nuisance|surveillance|reckless driving|community wellness and safety)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(human services|child care|veteran\w*|seniors?|disabilit\w*|Americans with Disabilities|homeless\w*|shelters?|immigra\w*|refugee\w*|civil rights|equal rights|discriminat\w*|tribal|youth)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|hospital\w*|mental|pharmac\w*|drug\w*|opioid\w*|overdose\w*|tobacco|vap\w*|smoking|cannabis|marijuana|tetrahydrocannabinol|COVID|communicable disease|face coverings|vermin|rodent|ambulance|food (?:dealer|establishment)s?)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(schools?|students?|teachers?|education\w*|college\w*|librar\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicles?|traffic|drivers?|transportation|transit|bus(?:es)?|streets?|parking|bicycl\w*|bikes?|pedestrian\w*|sidewalks?|taxi\w*|alleys?|bridges?|right[- ]of[- ]way|towed|towing|scooters?|streetcar|skywalk|Official Map)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wages?|employees?|employ\w*|workers?|labor|pensions?|retirement|collective bargaining|leave|City Service|salar\w*|rates of pay|positions|personnel|residency|prevailing wage)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlords?|tenan\w*|evictions?|rent\w*|zoning|land use|buildings?|apartments?|residential|historic preservation|historic designation|planned development|Comprehensive Plan|occupancy|deconstruction|demolition|property registration|code compliance|reclassification)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(animals?|dogs?|cats?|wildlife|parks?|lakefront|beaches?|gardens?|urban agricultur\w*|bees?|chickens?|rivers?|harbor)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(elections?|voters?|voting|ballots?|campaign\w*|ethics|lobby\w*|public records|procurement|purchasing|contract\w*|council|government|City Clerk|charter|department|commission|board|appointments?|Mayor|city attorney|comptroller|litigation|settlement)\b"),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumers?|business\w*|insurance|licens\w*|liquor|alcohol\w*|tavern\w*|vendors?|peddl\w*|food trucks?|restaurant\w*|retail\w*|stores?|economic development|delivery|franchise\w*|cable|toys?|sales?|selling|special events?|filling stations?|recyclers?)\b"),
    # The city has a charter, not a constitution; the tag exists because the shared list of topics has it.
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}
# The Council's committees (convert.comm_name(): "Finance and Personnel") -> topic.
_COMMITTEE_TOPICS = [
    (r"^Finance", "tax"), (r"^Zoning", "housing"), (r"^Public Safety", "safety"), (r"^Public Works", "transp"),
    (r"^Licenses", "biz"), (r"^Community and Economic", "biz"), (r"^Judiciary|^Steering", "gov"),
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

# Ordinances for one place, by their titles: a rezoning of one site ("the change in zoning from ... for the property
# located at ...", a planned development and its amendments, "correcting the mixed zoning of the parcel at"), an area
# plan's land-use change for one site, an air space lease for one skywalk, the Official Map's amendment for streets in
# one area, one business improvement or tax incremental district's plan.
_PLACE = re.compile(r"\b(?:change in zoning|(?:Detailed|General) Planned Development|planned development known as|mixed zoning of the parcel"
                    r"|located (?:at|on|in)|on land located|air space lease|skywalk over|amendment of the Official Map"
                    r"|amending land use recommendations|Business Improvement District (?:No\.|#)|tax incremental district No\.)", re.I)
_NAMING = re.compile(r"\b(?:honorary (?:street )?name|commemorative (?:street )?name|renaming (?:of )?(?:a |the )?(?:portion of )?(?:North|South|East|West|street|avenue))\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]
# (About a third of the non-routine ordinances are one site's zoning, 2020-26: data_check.py's limit for this place.)
PLACE_SHARE = 0.5


def narrow_kind(title):
    if _NAMING.search(title or ""):
        return "naming"
    if _PLACE.search(title or ""):
        return "place"
    return ""


# Mayors and the day each took office (the shared code's "governors": the Mayor signs or vetoes the Council's acts).
# Tom Barrett resigned on December 22, 2021, to become ambassador to Luxembourg; Cavalier Johnson, the Council President,
# was acting mayor from then, won the special election of April 5, 2022, and a full term in April 2024.
GOVERNORS = [("Barrett", "2004-04-20"), ("Johnson", "2021-12-22")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


TRENDS = []
WORDING = []

# "About this data"'s sentence on photos (build_data.py): every Alderperson's is the City's own.
PHOTO_CREDIT = "Alderpersons' photos are the Common Council's own, from city.milwaukee.gov."


def seat_line(house, district):
    """A member's seat on their page and in search: "District 4" (build_data.py)."""
    try:
        name = json.load(open(DISTRICT_NAMES_PATH)).get(house, {}).get(str(district))
    except (OSError, ValueError):
        name = None
    return name or f"District {district}"
