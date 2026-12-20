"""New York City: the settings and wording particular to the City Council (2026-12-20; notes/nyc-council-survey.md).

build_data.py reads these as P.<name>, with the same names as states/ny/profile.py. The first city on the site: its code
is "nyc" (three letters; the shared code takes two or three since 2026-12-20).

The New York City Council has one house of 51 members, one for each council district, "Council Member". The shared code
names houses by letter; the Council's is "I" (its local law bills are "Int 1252-2026": kept as "INT1252", shown "Int 1252"
on the 2026-27 session's page). Seats are "I:1" to "I:51". The Mayor signs or vetoes; the Council can override with two-thirds
(34 of 51) within 30 days; a bill the Mayor neither signs nor vetoes within 30 days becomes law ("City Charter Rule
Adopted").
"""
import os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "nyc"))
SITE_DIR = "nyc"

STATE_NAME = "New York City"
STATE_NAME_IN = "New York City"
REPS_WORD = "Council Member"
SITE_NAME = "New York City Council Bill Tracker"
LEGISLATURE = "New York City Council"
TIMEZONE = "America/New_York"
PUBLIC_URL = "https://statebilltracker.org/nyc/"
SITE_URL = os.environ.get("SITE_URL", PUBLIC_URL)

# Two-year sessions from January 1 of the even year (2026 is 2026-27; the four-year term 2026-29 holds two). Bills are
# numbered afresh each session and die on December 31 of the odd year.
YEARS = 2
LOWER = "I"  # ("Int": a number's first letter is its house, as elsewhere)
LOWER_NAME = "Council"
TITLES = {"S": "Council Member", "I": "Council Member"}


def session_of(year):
    return year if year % 2 == 0 else year - 1


def session_label(session):
    return f"{session}–{str(session + 1)[2:]}"


CF_ANALYTICS_TOKEN = ""
GOATCOUNTER_CODE = ""
DELEGATION_NAMES = set()

# The Speaker, elected by the members, refers bills to committees and sets the Stated Meetings' agendas (Legistar's office
# records: "The Speaker", from 2026-01-01).
LEADERS = {"I": ("Julie Menin", "Speaker of the Council", "her")}


def delegation(session):
    return {}


# Topic: (label, committees (unused; see committee_topic()), official subjects (unused), words in the title, used when no
# committee gives one). The shared 14 (test/data_check.py's TOPICS).
NO_SUBJECTS = re.compile(r"(?!)")
TOPICS = {
    "env": ("Environment and energy", set(), NO_SUBJECTS, r"\b(environment\w*|climate|emissions?|pollut\w*|energy|electric\w*|solar|waste|recycl\w*|compost\w*|plastic\w*|trees?|stormwater|sanitation)\b"),
    "local": ("Local government", set(), NO_SUBJECTS, r"\b(community boards?|borough presidents?|community districts?)\b"),
    "tax": ("Taxes", set(), NO_SUBJECTS, r"\b(tax\w*|revenue|abatement\w*|exemption\w*|budget)\b"),
    "safety": ("Public safety and courts", set(), NO_SUBJECTS, r"\b(crim\w*|firearm\w*|guns?|police|NYPD|courts?|prison\w*|jails?|Rikers|correction\w*|fire department|FDNY|emergency management|public safety)\b"),
    "human": ("Social services", set(), NO_SUBJECTS, r"\b(child care|foster|veteran\w*|seniors?|older adults?|disabilit\w*|homeless\w*|shelters?|public assistance|immigrant\w*|food)\b"),
    "health": ("Health", set(), NO_SUBJECTS, r"\b(health|medical|hospital\w*|mental|pharmac\w*|drug\w*|opioid\w*|overdose\w*)\b"),
    "edu": ("Education", set(), NO_SUBJECTS, r"\b(schools?|students?|teachers?|education\w*|college\w*|CUNY|universit\w*)\b"),
    "transp": ("Transportation", set(), NO_SUBJECTS, r"\b(vehicles?|traffic|drivers?|transportation|transit|bus(?:es)?|streets?|parking|bicycl\w*|bikes?|pedestrian\w*|sidewalks?|for-hire|taxi\w*)\b"),
    "labor": ("Jobs and workers", set(), NO_SUBJECTS, r"\b(wages?|employees?|employ\w*|workers?|labor|pensions?|retirement|collective bargaining|leave)\b"),
    "housing": ("Housing", set(), NO_SUBJECTS, r"\b(housing|landlords?|tenants?|evictions?|rent\w*|zoning|buildings?|apartments?|NYCHA)\b"),
    "ag": ("Agriculture and natural resources", set(), NO_SUBJECTS, r"\b(animals?|wildlife|parks?|waterfronts?|beaches?|gardens?)\b"),
    "gov": ("Elections and government", set(), NO_SUBJECTS, r"\b(elections?|voters?|voting|ballots?|campaign\w*|ethics|open meetings|public records|agenc\w*|procurement|contract\w*|council|government)\b"),
    "biz": ("Business and consumers", set(), NO_SUBJECTS, r"\b(consumers?|business\w*|insurance|licens\w*|vendors?|restaurant\w*|retail\w*|economic development|delivery)\b"),
    # The city has a charter, not a constitution; the tag exists because the shared list of topics has it.
    "const": ("Constitutional amendments", set(), NO_SUBJECTS, ""),
}
TOPIC_WORDS = {k: re.compile(v[3], re.I) for k, v in TOPICS.items() if v[3]}
# The Council's committees (convert.comm_name(): "Housing and Buildings") -> topic, by their words, so that the 2022-25
# names ("Environmental Protection, Resiliency and Waterfronts", "Mental Health, Disabilities and Addiction") fit too.
# Finance (the budget and taxes) is "tax"; Oversight and Investigations, Rules and Contracts are "gov".
_COMMITTEE_TOPICS = [
    (r"^Finance", "tax"), (r"Housing|Buildings|Zoning|Land Use|Landmarks", "housing"), (r"Environment|Sanitation|Resiliency", "env"),
    (r"Parks|Waterfront", "ag"), (r"Health|Hospitals|Mental", "health"), (r"Education|Higher Education|Early Childhood", "edu"),
    (r"Transportation", "transp"), (r"Labor|Workforce|Civil Service", "labor"),
    (r"Public Safety|Criminal Justice|Fire|Emergency", "safety"),
    (r"Aging|Senior|Children|Youth|General Welfare|Veterans|Disabilit|Women|Immigration|Civil and Human Rights", "human"),
    (r"Consumer|Small Business|Economic Development|Technology", "biz"),
    (r"Governmental|Rules|Oversight|Contracts|Cultural", "gov"),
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

# Bills for one place or one group: street co-namings ("co-naming of thoroughfares"), and bills about one building, site or
# organization.
_NAMING = re.compile(r"\b(?:co-?nam\w*|renam\w*|nam(?:es|ing))\b.*\b(?:street|way|avenue|place|plaza|park|playground|school|building|corner|square|boulevard|thoroughfares?)\b|\bthoroughfares? and public places\b", re.I)
_PLACE = re.compile(r"\b(?:block \d+|lot \d+|disposition of|landmark designation)\b", re.I)
NARROW_KINDS = ["", "person", "org", "naming"]


def narrow_kind(title):
    return "naming" if _NAMING.search(title) else "place" if _PLACE.search(title) else ""


# Mayors and the day each took office (the shared code's "governors": the Mayor signs or vetoes the Council's bills).
GOVERNORS = [("de Blasio", "2014-01-01"), ("Adams", "2022-01-01"), ("Mamdani", "2026-01-01")]
GOV_SINCE = GOVERNORS[-1][1]


def governor_on(day):
    who = GOVERNORS[0][0]
    for name, start in GOVERNORS:
        if day >= start:
            who = name
    return who


TRENDS = []
WORDING = []

# "About this data"'s sentence on photos (build_data.py): every Council Member's is the Council's own.
PHOTO_CREDIT = "Council Members' photos are the Council's own, from its districts page."
