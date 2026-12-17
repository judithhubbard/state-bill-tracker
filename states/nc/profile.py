"""North Carolina: the settings and wording that are particular to this state.

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py.
"""
import os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "nc"))
SITE_DIR = "nc"
DIFF_GZ = 80_000   # about how big a diff piece is, gzipped ("What changed since it was introduced", build_data.py)

STATE_NAME = "North Carolina"
SITE_NAME = "North Carolina Bill Tracker"
LEGISLATURE = "North Carolina General Assembly"
TIMEZONE = "America/New_York"
PUBLIC_URL = "https://statebilltracker.org/nc/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# Two-year sessions: a long session from January of the odd year, a short session in the even year; bills stay alive
# through both (subject to crossover deadlines). Extra sessions are separate and not shown.
YEARS = 2
LOWER = "H"
LOWER_NAME = "House"
TITLES = {"S": "Sen.", "H": "Rep."}


def session_of(year):
    return year if year % 2 else year - 1


def session_label(session):
    return f"{session}–{str(session + 1)[2:]}"


CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""

DELEGATION_NAMES = set()
# Who decides which bills reach each house's floor: the Speaker, and in the Senate the President Pro Tempore (the
# Lieutenant Governor presides but isn't a senator), through each house's Rules Committee.
LEADERS = {"S": ("Phil Berger", "President Pro Tempore of the Senate", "him"),
           "H": ("Destin Hall", "Speaker of the House", "him")}
# Leaders already chosen for the next legislature, each in place from the day they take the post (governors.py's
# apply_leaders()); pronouns only where their own official biography gives them, else "them". Checked 2026-12-02:
# Senate Republicans chose Todd Johnson (Union County) as their leader on 2026-12-02, to succeed Phil Berger (who leaves
# the Senate January 1); the Senate elects its President Pro Tempore when it convenes on January 13 (WUNC, 2026-12-02,
# https://www.wunc.org/politics/2026-12-02/senate-republicans-pick-sen-todd-johnson-as-chambers-new-leader).
LEADERS_NEXT = {
    "S": ("Todd Johnson", "President Pro Tempore of the Senate", "them", "2027-01-13"),
    "H": ("Robert Reives", "Speaker of the House", "them", "2027-01-13"),
}
# Seats whose member died or resigned (balance.in_office(); "Find your legislators" says "vacant"). Senate District 4:
# Buck Newton resigned December 16, 2026 (his ncleg.gov page, /Members/Biography/S/443: "Resigned 12/16/26"; the member
# list keeps him with that note and contacts.py drops him). Jess Rivera, elected in November, takes the seat January 1,
# 2027 (the next session's members); checked 2026-12-17.
VACANT = {"S:4": "2026-12-16"}
VACANT_WHO = {"S:4": "Buck Newton"}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see COMMITTEE_TOPICS), official subjects (none used), title words).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emission\w*|renewable|solar|wind|pollut\w*|water|energy|utilit\w*|oil and gas)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(municipal\w*|county|counties|borough\w*|township\w*|local government|city of)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|police|court\w*|sentenc\w*|prison\w*|jail\w*|felony|misdemeanor|correction\w*)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(child care|foster|veteran\w*|senior\w*|older adult\w*|aging|disabilit\w*|homeless\w*)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|medicaid|hospital\w*|mental|pharmac\w*|nurs\w*|physician\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(school\w*|student\w*|teacher\w*|education|college\w*|universit\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicle\w*|highway\w*|road\w*|traffic|transit|driver\w*|motor)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wage\w*|employ\w*|worker\w*|labor|pension\w*|retirement)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlord\w*|tenant\w*|rent|eviction\w*)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(agricultur\w*|farm\w*|livestock|hunting|fish\w*|game|wildlife)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(election\w*|voter\w*|ballot\w*|state agenc\w*|ethics|public records)\b"),
    # Joint resolutions proposing constitutional amendments (tagged by convert.py, not by words).
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumer\w*|business\w*|insurance|bank\w*|licens\w*)\b"),
}
# Committee name words -> topic.
COMMITTEE_TOPICS = {"Environment": "env", "Energy": "env", "Local Government": "local", "State and Local": "local",
                    "Finance": "tax", "Judiciary": "safety", "Justice": "safety", "Homeland Security": "safety",
                    "Families": "human", "Aging": "human", "Health": "health", "Insurance": "biz", "Education": "edu",
                    "Universities": "edu", "Transportation": "transp", "Commerce": "biz", "Regulatory": "biz",
                    "Pensions": "labor", "Election": "gov", "State Government": "gov", "Agriculture": "ag",
                    "Wildlife": "ag", "Marine": "ag", "Housing": "housing", "Banking": "biz", "Alcoholic": "biz"}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}

COUNTIES = []
DISTRICTS_PATH = os.path.join(DATA, "district_counties.json")
TOWNS_PATH = os.path.join(DATA, "district_towns.json")

_NAMING = re.compile(r"\b(?:designat\w*|nam\w*)\b.*\b(?:bridge|interchange|highway|route|memorial|building|park)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]


def narrow_kind(title):
    return "naming" if _NAMING.search(title) else ""


# Governors and the day each took office (January 1 after the election).
GOVERNORS = [("Cooper", "2017-01-01"), ("Stein", "2025-01-01")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


# ---- What's changing: subjects whose share of bills changed most between 2023-24 and 2025-26, picked by hand from an
# automatic phrase scan and checked against samples of the bills matched (notes/trends.md). Only two sessions are shown
# and the records have short titles only, so only the clearest shifts. Matched on title and summary.
TRENDS = [
    ("rise", "Down-zoning", r"down-?zoning", True),
    ("rise", "Medicaid", r"medicaid", True),
    # (Added 2026-11-29 with the 2015-on history: notes/trends.md.)
    ("rise", "Child care", r"child ?care", True),
    ("rise", "Housing", r"\bhousing\b", True),
]
WORDING = []

# Legislator pages whose address changed (build_data.py writes a forwarding page at the old one): until 2026-11-30 a degree
# after the name ("Grant L. Campbell, MD") was read as the last name, so these were the pages' addresses, and /md/ chose
# between the two "MD"s.
MOVED_PAGES = {"grant-md": "campbell", "timothy-md": "reeder", "phd": "frances-jackson", "md": ["campbell", "reeder"]}
