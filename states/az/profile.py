"""Arizona: the settings and wording that are particular to this state.

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py.
"""
import os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "az"))
SITE_DIR = "az"

STATE_NAME = "Arizona"
SITE_NAME = "Arizona Bill Tracker"
LEGISLATURE = "Arizona Legislature"
TIMEZONE = "America/Phoenix"
PUBLIC_URL = "https://statebilltracker.org/az/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# A regular session each year, from the second Monday of January until it adjourns sine die (spring or early summer);
# bills don't carry over from one regular session to the next. Special sessions aren't shown. Bills come from Open States
# (the owner's decision, 2026-10-31; see the az-open-states memory).
YEARS = 1
LOWER = "H"
LOWER_NAME = "House"
TITLES = {"S": "Sen.", "H": "Rep."}


def session_of(year):
    return year


def session_label(session):
    return str(session)



CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""

DELEGATION_NAMES = set()
# Who decides which bills reach each house's floor: the Speaker and the Senate President.
LEADERS = {"S": ("Warren Petersen", "President of the Senate", "him"),
           "H": ("Steve Montenegro", "Speaker of the House", "him")}
# Committee chairs the Legislature's web service doesn't name (contacts.py's build()): House Appropriations, which its
# CommitteeMembers refuses ("Invalid Committee ID value"), so the money step's asks went to the Speaker. From the
# committee's own agenda ("Representative Livingston, Chairman": www.azleg.gov/agendas/0331012139130.pdf, read 2026-12-05).
# Each until the next Legislature convenes: add the new chair each January.
HAND_CHAIRS = {("H", "Appropriations"): ("David Livingston", "2027-01-11")}
# Leaders already chosen for the next legislature, each in place from the day they take the post (governors.py's
# apply_leaders()); pronouns only where their own official biography gives them, else "them". Checked 2026-11-19.
LEADERS_NEXT = {
    "S": ("Priya Sundareshan", "President of the Senate", "them", "2027-01-11"),
    "H": ("Oscar De Los Santos", "Speaker of the House", "them", "2027-01-11"),
}
# Seats whose member died or resigned, until Open States' list drops them (build_data.py's vacate()). House seats are
# "H:<district><a|b>", a and b in the alphabetical order of the district's two members' names (contacts.py's build()):
# re-check the letter if a district's names change. House District 21, Stephanie Stahl Hamilton (resigned 2026-11-28,
# no reason given, per azleg.gov's House member roster and the Legislature's MembersBySessionID; Consuelo Hernandez is
# H:21a). Checked 2026-12-05: no successor appointed yet (Pima County's Board of Supervisors picks a Democrat).
VACANT = {"H:21b": "2026-11-28"}
VACANT_WHO = {"H:21b": "Stephanie Stahl Hamilton"}  # (test/vacant_check.py)


def delegation(session):
    return {}


# Topic: (label, committee names (unused; see COMMITTEE_TOPICS), official subjects (none), title words).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(groundwater|state waters|well drilling|irrigation|active management area|greenhouse|ama\b|corporation commission|environment\w*|climate|emission\w*|renewable|solar|pollut\w*|water|energy|utilit\w*)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(municipal\w*|county|counties|city of|cities|towns|local government)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tpt|transaction privilege|property exemption|appropriations?|tax\w*|revenue|homestead exemption)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(immigration|law enforcement|victims?|incarceration|silent witness|crim\w*|firearm\w*|police|court\w*|sentenc\w*|prison\w*|jail\w*|felony|misdemeanor|correction\w*|sheriff\w*)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(dcs\b|snap\b|tanf\b|child neglect|guardianship|juveniles?|parenting time|national guard|child care|foster|veteran\w*|senior\w*|aging|disabilit\w*|homeless\w*)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(ahcccs|altcs|abortion|contracept\w*|dental|prescription|medical|pharmac\w*|health|medical|medicaid|hospital\w*|mental|pharmac\w*|nurs\w*|physician\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(esas?\b|empowerment scholarship|charter|school\w*|student\w*|teacher\w*|education|college\w*|universit\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicle\w*|highway\w*|road\w*|traffic|transit|driver\w*|motor)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wage\w*|employ\w*|worker\w*|labor|pension\w*|retirement)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(homeowners?'? associations?|condominiums?|vacation rentals?|short-term rentals?|accessory dwelling|real estate|land division|planning|housing|landlord\w*|tenant\w*|rent|eviction\w*)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(agricultur\w*|farm\w*|livestock|fish\w*|wildlife|hunting|timber)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(campaign finance|early voting|voting centers?|auditor general|continuation|governor|asrs|eorp|election\w*|voter\w*|ballot\w*|state agenc\w*|ethics|open records)\b"),
    # Concurrent resolutions proposing constitutional amendments (tagged by convert.py, not by words).
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(marijuana|pesticides|liquified petroleum|apprenticeship|consumer\w*|business\w*|insurance|bank\w*|licens\w*)\b"),
}
# Committee name words -> topic.
COMMITTEE_TOPICS = {"Natural Resources": "env", "Energy": "env", "Environment": "env", "Water": "env", "Land": "env",
                    "Finance": "tax", "Ways and Means": "tax", "Judiciary": "safety", "Public Safety": "safety",
                    "Military Affairs": "safety", "Health": "health", "Human Services": "human", "Education": "edu",
                    "Transportation": "transp", "Technology": "biz", "Commerce": "biz", "Regulatory": "biz",
                    "Government": "gov", "Elections": "gov", "Federalism": "gov", "Agriculture": "ag", "Appropriations": "tax",
                    "Housing": "housing"}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}

COUNTIES = []
DISTRICTS_PATH = os.path.join(DATA, "district_counties.json")
TOWNS_PATH = os.path.join(DATA, "district_towns.json")

_NAMING = re.compile(r"\b(?:dedicat\w*|designat\w*|nam\w*)\b.*\b(?:bridge|interchange|highway|route|road|memorial|building|park)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]


def narrow_kind(title):
    return "naming" if _NAMING.search(title) else ""


# Governors and the day each took office (the first Monday of January after the election).
# Short titles a strike-everything amendment replaced where the source still has the old one (2026-12-02): Open States'
# records of 2023-24 keep a resolution's first short title, while apps.azleg.gov's NOWTitle (2025 on) follows the
# rewrite. SCR 1040 of 2024 began as "permanent school fund; distribution; uses" and went to the voters as Proposition 138,
# "tipped workers; wages" (the Legislative Council's analysis, https://azleg.gov/alispdfs/Council/2024BallotMeasures/
# adopted%20analysis%20Proposition%20138%20SCR1040%20-%202024.pdf; its official title: "relating to wages"). Only
# SCR 1040 among 2023-24's amendments that reached the voters: the others' titles match their propositions.
TITLE_FIX = {(2024, "SCR1040"): "tipped workers; wages"}
# Resolutions whose official title, read as filed, isn't what passed (convert.py's resolution_titles()): (session, number)
# -> (kind, title). SCR 1021 of 2024 was filed as a constitutional amendment and became a law sent to the voters on the
# Senate floor (its text as sent to the Secretary of State, azleg.gov/legtext/56leg/2R/laws/scr1021.htm: "Under the power
# of the referendum ... the following measure, relating to sentencing, is enacted"; Proposition 313).
RESOLUTION_FIX = {(2024, "SCR1021"): ("measure", "A concurrent resolution enacting and ordering the submission to the people of a measure relating to sentencing.")}

GOVERNORS = [("Ducey", "2015-01-05"), ("Hobbs", "2023-01-02")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


# ---- What's changing: subjects whose share of bills changed most across the sessions shown, picked by hand from an
# automatic phrase scan and checked against samples of the bills matched (notes/trends.md). Open States' records here
# carry short titles and almost no summaries, so only the clearest shifts.
TRENDS = [
    ("rise", "Data centers", r"data cent(?:er|re)s?\b", True),
    ("rise", "Landlords and tenants", r"landlord|tenant", True),
    ("rise", "Abortion", r"abortion|unborn", True),
]
WORDING = []
