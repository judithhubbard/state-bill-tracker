"""Maine: the settings and wording that are particular to this state.

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py.
"""
import os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "me"))
SITE_DIR = "me"

STATE_NAME = "Maine"
SITE_NAME = "Maine Bill Tracker"
LEGISLATURE = "Maine Legislature"
TIMEZONE = "America/New_York"
PUBLIC_URL = "https://statebilltracker.org/me/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# A page is one two-year Legislature (the 132nd is 2025-26; decided 2026-11-08): LD numbers run through both years, bills
# carry over from the first session to the second, and LegiScan keeps a Legislature as one session. The first (long)
# session runs from December of the election year to June; the second (short) one from January to April. Each
# Legislature has one long and one short session, so pages compare like with like without a session_kind().
YEARS = 2
LOWER = "H"
LOWER_NAME = "House"
TITLES = {"S": "Sen.", "H": "Rep."}


def session_of(year):
    return year if year % 2 else year - 1


def legislature(session):
    """2025 -> 132."""
    return 132 + (session - 2025) // 2


def session_label(session):
    return f"{session}–{str(session + 1)[2:]}"


# Where the bills come from (states/me/NOTES.md, "The Legislature's own data services"): "official", the Legislature's
# own data services (states/me/official_source.py, since 2026-12-30, the owner's ok: Open States' files need Plural's paid
# subscription for commercial use, and are a day late), made into LegiScan's folder shape in data/me/official/<session>/;
# "openstates", Open States' public-domain CSV bulk files (states/me/openstates_source.py, the source from 2026-12-17 to
# 2026-12-30; its folders in data/me/openstates/ are kept, and used for a session the services haven't given); or
# "legiscan", LegiScan's copy (the copy kept in data/me/legiscan/ for 2023-26, never deleted, and, while this is on, the
# LegiScan job's download of later sessions into data/legiscan/me/, as Alabama's). ME_SOURCE in the environment
# overrides it (a test build, the comparison).
SOURCE = os.environ.get("ME_SOURCE") or "official"


# Finished Legislatures kept on LegiScan's copy whatever SOURCE says (convert.py's session_folders()).
LEGISCAN_KEPT = {2023}


def legiscan_on():
    return SOURCE == "legiscan"


# How's paragraph while Open States' files are the source (SOURCE = "openstates").
OPENSTATES_PARA = '      <p>Where the data comes from: <a href="https://openstates.org/me/" target="_blank" rel="noopener">Open States</a>, which copies the Maine Legislature\'s bills, histories, sponsors and roll-call votes from its website and publishes them in the public domain; its files are rebuilt each day the data changes, so this site can be a day behind the Legislature. Floor roll calls Open States doesn\'t have yet come from the House\'s and the Senate\'s roll-call records on the <a href="https://legislature.maine.gov/" target="_blank" rel="noopener">Legislature\'s website</a>, the day of the vote, and committees\' public hearings and work sessions from the Legislature\'s calendar. Laws\' signing dates and chapters, and a bill\'s new title when an amendment changes it, come from each bill\'s page on the <a href="https://legislature.maine.gov/" target="_blank" rel="noopener">Legislature\'s website</a>. The 2023–24 Legislature\'s bills, and the citizens\' initiatives of 2025–26, which Open States leaves out, come from <a href="https://legiscan.com/" target="_blank" rel="noopener">LegiScan</a> (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>). Who holds each seat now, with party, email and phone, comes from the Legislature\'s lists of members; towns, plantations, unorganized territories and counties by district from the Census Bureau\'s district relationship files.</p>'


def how_html(text):
    """How's "About this data" (states/me/how.html names the Legislature's own records): with Open States' files or
    LegiScan's copy the source, their paragraph instead (LegiScan's CC BY 4.0 license asks for the credit)."""
    if SOURCE == "official":
        return text
    at = text.find("      <p>Where the data comes from:")
    end = text.find("</p>", at) if at >= 0 else -1
    if end < 0:
        return text
    if not legiscan_on():
        return text[:at] + OPENSTATES_PARA + text[end + 4:]
    para = ("      <p>Where the data comes from: <a href=\"https://legiscan.com/\" target=\"_blank\" rel=\"noopener\">LegiScan</a>, "
            "which collects the Maine Legislature's bills, histories, sponsors, roll-call votes and legislators and publishes "
            "them under the <a href=\"https://creativecommons.org/licenses/by/4.0/\" target=\"_blank\" rel=\"noopener\">Creative "
            "Commons Attribution 4.0</a> license. Laws' signing dates and chapters come from each bill's page on the "
            "<a href=\"https://legislature.maine.gov/\" target=\"_blank\" rel=\"noopener\">Legislature's website</a>, and committees' "
            "public hearings and work sessions from the Legislature's calendar. Who holds "
            "each seat now, with party, email and phone, comes from the Legislature's lists of members; towns, plantations, "
            "unorganized territories and counties by district from the Census Bureau's district relationship files.</p>")
    return text[:at] + para + text[end + 4:]


CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""

DELEGATION_NAMES = set()
# Who decides which bills reach each house's floor: the President of the Senate and the Speaker of the House, each
# elected by their house when a Legislature convenes (the 133rd convenes in December 2026 and elects new ones: change
# these then).
LEADERS = {"S": ("Mattie Daughtry", "President of the Senate", "her"),
           "H": ("Ryan Fecteau", "Speaker of the House", "him")}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see COMMITTEE_TOPICS), official subjects (unused), title words).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emission\w*|renewable|solar|pollut\w*|energy|utilit\w*|electric\w*|solid waste|landfill\w*|PFAS)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(municipal\w*|county|counties|cities|city of|town of|towns|local government\w*|charter|water district|sewer district|unorganized territory|plantation)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|police|court\w*|sentenc\w*|prison\w*|jail\w*|felony|correction\w*|offense\w*|law enforcement)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(child care|foster|veteran\w*|senior\w*|elderly|disabilit\w*|homeless\w*|general assistance)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|mainecare|medicaid|hospital\w*|mental|pharmac\w*|nurs\w*|physician\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(school\w*|student\w*|teacher\w*|education|college\w*|universit\w*|tuition)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicle\w*|highway\w*|road\w*|traffic|transit|driver\w*|driving|motor|bridge\w*)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wage\w*|employ\w*|worker\w*|labor|pension\w*|retirement)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlord\w*|tenant\w*|rent|eviction\w*|zoning)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(agricultur\w*|farm\w*|livestock|fish\w*|wildlife|hunting|forest\w*|lobster\w*|marine resources)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(election\w*|voter\w*|voting|ballot\w*|state agenc\w*|ethics|freedom of access|campaign\w*)\b"),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumer\w*|business\w*|insurance|bank\w*|licens\w*|corporat\w*|economic development|alcohol\w*|liquor|cannabis|gaming|gambling)\b"),
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}

# The joint standing committees (as convert.py writes their names) -> topic, for committees with one subject.
# Appropriations and Financial Affairs, Judiciary, and State and Local Government give none (many subjects), except
# where the subject is plain.
COMMITTEE_TOPICS = {
    "Agriculture, Conservation and Forestry": "ag", "Inland Fisheries and Wildlife": "ag", "Marine Resources": "ag",
    "Criminal Justice and Public Safety": "safety",
    "Education and Cultural Affairs": "edu",
    "Energy, Utilities and Technology": "env", "Environment and Natural Resources": "env",
    "Health and Human Services": "health", "Health Coverage, Insurance and Financial Services": "health",
    "Housing": "housing", "Housing and Economic Development": "housing",
    "Innovation, Development, Economic Advancement and Business": "biz",
    "Labor": "labor", "Labor and Housing": "labor",
    "Taxation": "tax", "Transportation": "transp",
    "Veterans and Legal Affairs": "gov",
    # (Older Legislatures' names, for the light history: the 127th-129th.)
    "Insurance and Financial Services": "biz", "Labor, Commerce, Research and Economic Development": "labor",
    "Marijuana Legalization Implementation": "biz",
}

COUNTIES = []
DISTRICTS_PATH = os.path.join(DATA, "district_counties.json")
TOWNS_PATH = os.path.join(DATA, "district_towns.json")

_NAMING = re.compile(r"\b(?:designat\w*|nam\w*|renam\w*)\b.*\b(?:bridge|interchange|highway|route|memorial|building|park|road)\b|\bmemorial (?:highway|bridge|interchange)\b", re.I)
_PLACE = re.compile(r"\b(?:charter of the (?:city|town)|(?:water|sewer|sanitary|school|utility|lighting|fire|village) (?:district|corporation)|"
                    r"\bthe (?:City|Town|Village|Plantation) of [A-Z]\w+|deorganiz\w*|\b[A-Z]\w+ Plantation\b)", re.I)
_PERSON = re.compile(r"\bAuthorizing [A-Z][\w.'-]*(?: [A-Z][\w.'-]*){0,3} to (?:Sue|Bring)\b|\bto Sue the State\b", re.I)
NARROW_KINDS = ["", "place", "person", "org", "naming"]


def narrow_kind(title):
    if _NAMING.search(title):
        return "naming"
    if _PERSON.search(title):
        return "person"
    if _PLACE.search(title):
        return "place"
    return ""


# Governors and the day each took office. Janet Mills is term-limited: the governor elected in November 2026 takes office
# in January 2027; add them here (and in states/legislatures.json) then.
GOVERNORS = [("LePage", "2011-01-05"), ("Mills", "2019-01-02"), ("Pingree", "2027-01-06")]  # governor-elect: in office from that day (governors.py)
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


# ---- What's changing: subjects whose share of bills changed most between 2023-24 and 2025-26, picked by hand from an
# automatic phrase scan and checked against samples of the bills matched (notes/trends.md). Only two sessions are shown,
# so only the two clearest shifts. Matched on title and summary.
TRENDS = [
    ("rise", "Artificial intelligence", r"(?i:artificial intelligence|automated decision|algorithmic|deepfake|deep fake|synthetic media|chatbot)|\bAI\b", False),
    ("rise", "Paid family and medical leave", r"paid family|family and medical leave|earned paid leave|paid leave", True),
    # (Added 2026-11-29 with the 2015-on history: notes/trends.md.)
    ("rise", "Housing", r"\bhousing\b", True),
    ("spike", "PFAS", r"\bPFAS\b|perfluoro|polyfluoro", True),
]
WORDING = []
