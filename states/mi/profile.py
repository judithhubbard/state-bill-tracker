"""Michigan: the settings and wording that are particular to this state.

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py.
"""
import os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "mi"))
SITE_DIR = "mi"
DIFF_GZ = 80_000   # about how big a diff piece is, gzipped ("What changed since it was introduced", build_data.py)

STATE_NAME = "Michigan"
SITE_NAME = "Michigan Bill Tracker"
LEGISLATURE = "Michigan Legislature"
TIMEZONE = "America/Detroit"
PUBLIC_URL = "https://statebilltracker.org/mi/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# Two-year Legislatures starting in odd years (the 103rd is 2025-26); a full-time Legislature that meets all year, and
# bills carry over from the first year to the second. Special sessions aren't shown.
YEARS = 2
LOWER = "H"
LOWER_NAME = "House"
TITLES = {"S": "Sen.", "H": "Rep."}


def session_of(year):
    return year if year % 2 else year - 1


def session_label(session):
    return f"{session}–{str(session + 1)[2:]}"


def part_of_number(text, session):
    """A bill a history line names ("FOR FINAL DISPOSITION OF BUDGET, SEE  S  848", states/part_of.py) as the records write
    it ("SB848"); Open States' 2017-18 lines and LegiScan's 2015-16 ("See  S 801") write a Senate bill as "S" (2026-12-01)."""
    m = re.match(r"([HS])\.?\s*(?:B\.?)?\s*(\d+)$", (text or "").strip(), re.I)
    return f"{m.group(1).upper()}B{int(m.group(2))}" if m else text



CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""

DELEGATION_NAMES = set()
# Who decides which bills reach each house's floor: the Speaker, and the Senate Majority Leader (the Lieutenant Governor
# presides but isn't a senator).
LEADERS = {"S": ("Winnie Brinks", "Senate Majority Leader", "her"),
           "H": ("Matt Hall", "Speaker of the House", "him")}
# Leaders already chosen for the next legislature, each in place from the day they take the post (governors.py's
# apply_leaders()); pronouns only where their own official biography gives them, else "them". Checked 2026-11-19.
LEADERS_NEXT = {
    "S": ("Darrin Camilleri", "Senate Majority Leader", "them", "2027-01-13"),
    "H": ("Ranjeev Puri", "Speaker of the House", "them", "2027-01-13"),
}


def delegation(session):
    return {}


# Topic: (label, committee names (unused; see COMMITTEE_TOPICS), official subjects (none), title words).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emission\w*|renewable|solar|pollut\w*|water|energy|utilit\w*)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(municipal\w*|county|counties|city of|township\w*|local government)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue|homestead exemption)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|police|court\w*|sentenc\w*|prison\w*|jail\w*|felony|misdemeanor|correction\w*|sheriff\w*)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(child care|foster|veteran\w*|senior\w*|aging|disabilit\w*|homeless\w*)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|medicaid|hospital\w*|mental|pharmac\w*|nurs\w*|physician\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(school\w*|student\w*|teacher\w*|education|college\w*|universit\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicle\w*|highway\w*|road\w*|traffic|transit|driver\w*|motor)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wage\w*|employ\w*|worker\w*|labor|pension\w*|retirement)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlord\w*|tenant\w*|rent|eviction\w*)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(agricultur\w*|farm\w*|livestock|fish\w*|wildlife|hunting|timber)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(election\w*|voter\w*|ballot\w*|state agenc\w*|ethics|open records)\b"),
    # House and Senate joint resolutions proposing constitutional amendments (tagged by convert.py, not by words).
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumer\w*|business\w*|insurance|bank\w*|licens\w*)\b"),
}
# Committee name words -> topic.
COMMITTEE_TOPICS = {"Natural Resources": "env", "Energy": "env", "Environment": "env", "Local Government": "local",
                    "Finance": "tax", "Tax": "tax", "Judiciary": "safety", "Public Safety": "safety", "Criminal": "safety",
                    "Civil Rights": "safety", "Families": "human", "Veterans": "human", "Housing and Human": "housing",
                    "Health": "health", "Insurance": "biz", "Education": "edu", "Transportation": "transp",
                    "Labor": "labor", "Workforce": "labor", "Agriculture": "ag", "Elections": "gov", "Election": "gov",
                    "Ethics": "gov", "Oversight": "gov", "Government Operations": "gov", "Regulatory": "biz",
                    "Economic": "biz", "Commerce": "biz", "Consumer": "biz"}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}

COUNTIES = []
DISTRICTS_PATH = os.path.join(DATA, "district_counties.json")
TOWNS_PATH = os.path.join(DATA, "district_towns.json")

_NAMING = re.compile(r"\b(?:dedicat\w*|designat\w*|nam\w*)\b.*\b(?:bridge|interchange|highway|route|road|memorial|building|park)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]


def narrow_kind(title):
    return "naming" if _NAMING.search(title) else ""


# Governors and the day each took office (January 1 after the election).
GOVERNORS = [("Snyder", "2011-01-01"), ("Whitmer", "2019-01-01"), ("Benson", "2027-01-01")]  # governor-elect: in office from that day (governors.py)
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


# ---- What's changing: subjects whose share of bills changed most between 2023-24 and 2025-26, picked by hand from an
# automatic phrase scan and checked against samples of the bills matched (notes/trends.md). Only two sessions are shown;
# the falling ones are mostly 2023's packages carrying out the 2022 ballot proposals. Matched on title and summary.
TRENDS = [
    ("rise", "Data centers", r"data cent(?:er|re)s?\b", True),
    ("rise", "Michigan Strategic Fund", r"strategic fund", True),
    ("rise", "Cryptocurrency", r"cryptocurrenc|virtual currenc|digital asset|blockchain|bitcoin|stablecoin|crypto", True),
    ("rise", "Drones", r"unmanned aircraft|\bdrones?\b|unmanned aerial", True),
    ("rise", "Carbon capture", r"carbon (?:capture|sequestration|dioxide (?:sequestration|storage|capture|pipeline))|geologic storage|\bCO2 pipeline|carbon storage", True),
    ("rise", "Earned wage access", r"earned wage", True),
    ("spike", "Abortion", r"abortion|unborn|pregnancy termination|termination of pregnanc", True),
    ("spike", "Juvenile justice", r"juvenile", True),
    ("spike", "Financial disclosure", r"financial disclosure", True),
    ("spike", "Absentee voting", r"absent voter|absentee", True),
]
WORDING = []
