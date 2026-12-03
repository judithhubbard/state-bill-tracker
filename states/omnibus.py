"""Budget and omnibus bills: one bill carrying many separate measures (2026-11-30, the owner: "a budget or omnibus law
covers dozens of subjects; today it shows like any bill").

A record is marked `omnibus` from the state's own signs, precision first: its title calls it the budget or an omnibus
("Consolidated Appropriations Act, 2024", Minnesota's "Public safety finance and policy bill", New York's "Enacts into law
major components of legislation necessary to implement the state ... budget", "Budget Act of 2023"), or (Congress) its
summary runs to many sections. A converter's `budget` flag alone isn't enough: most states set it on any bill that
appropriates money, a grant to one town included.

The page tags it "Omnibus bill" (tracker.html's panelTags()) and lists, in its panel, the bills whose own records say they
went into it (states/part_of.py). build_data.py's rows carry it as flags & 32768. Counts and samples:
test/data_check.py's "omnibus" LOOK line.
"""
import re

# Words that say a bill is the budget, or carries many measures, in any state's titles.
GENERIC = re.compile(
    # ("Omnibus" naming the bill itself: Michigan's "omnibus appropriations", the District's "Secure DC Omnibus Amendment
    # Act", a title opening with it; not an older act it amends, "To amend the Omnibus Parks ... Act of 1996".)
    r"\bomnibus (?:appropriations?|budget|bill|amendment act|(?:[a-z0-9-]+ ){0,2}(?:finance|policy|trailer|budget) bill)\b|^omnibus\b"
    r"|^(?:implementing (?:the )?(?:\d{4}-\d{4} )?)?general appropriations?(?: act| bill|;)"
    # (A title that is the budget's implementing bill, "State budget implementation; 2024-2025", "FY24 Budget
    # Implementation"; not Pennsylvania's "The Fiscal Code: in general budget implementation, further providing for ...".)
    r"|^(?:\$?FY ?\d+ |state |[\d-]+; state )?budget implementation\b|\bbudget implementation(?: act)?\.?(?:;|$)"
    r"|;\s*omnibus\.?$|\blong (?:appropriations? )?bill\b"
    r"|\bexpenses of the executive, legislative,? and judicial departments\b"
    r"|\bexpenses? of the state government\b|\bFY ?'?\d+ budget bill\b"
    r"|^(?:the )?budget (?:act of \d{4}|bill)\b"
    r"|\bbudget (?:implementation|implementing|support|trailer) (?:act|bill)\b"
    r"|\b(?:state|biennial|operating) budget (?:act|bill)\b"
    r"|\bthe state budget for the biennium\b"
    r"|\bappropriations? for (?:multiple|various) (?:state )?(?:departments|agencies)\b"
    r"|\bmaking appropriations for the support of (?:the )?government\b"
    r"|\bnecessary to implement the state [a-z ,]+budget\b"
    r"|^(?:further )?consolidated appropriations act\b"
    r"|\breconciliation pursuant to\b", re.I)
# Words about another law the bill amends or names (a quoted rule's name, "To amend the National Defense Authorization Act
# for Fiscal Year 2000"): the title's words before them don't count.
QUOTED = re.compile(r"[\"“][^\"”]*[\"”]")

# A state's own wording, where the generic words miss it or would mark the wrong bills.
STATE = {
    # Minnesota's omnibus bills are named by the Revisor "<area> finance and policy bill", "... policy bill", "... finance
    # bill", "... supplemental budget bill", "Bonding bill"; other bills are named by what they do.
    "mn": re.compile(r"\b(?:finance|policy|budget|bonding|omnibus)(?: and (?:policy|finance))? bill\b", re.I),
    # Congress: the appropriations packages, continuing resolutions that carry other measures, the defense authorization.
    "us": re.compile(r"\bcontinuing appropriations\b.*\b(?:and|extensions?)\b"
                     r"|^(?:[A-Z][\w.'’]* )*National Defense Authorization Act for Fiscal Year \d{4}$"),
    # Kansas's omnibus budget bills: "Making and concerning (supplemental) appropriations for fiscal years ..."
    "ks": re.compile(r"^(?:[^–]*– )?making and concerning (?:supplemental )?appropriations for fiscal years?\b", re.I),
    # Michigan's: the omnibus for several departments and the school aid, higher education and community colleges bill.
    "mi": re.compile(r"\bappropriations for multiple departments\b|\bappropriations for K-12 school aid, higher education\b", re.I),
    # Alabama's two budgets: the General Fund's and the Education Trust Fund's.
    "al": re.compile(r"^Appropriations from (?:the )?(?:State General Fund for executive, legislative, and judicial agencies"
                     r"|Education Trust Fund for the support, maintenance, and development of public education)", re.I),
    # Georgia's budget and its amended budget.
    "ga": re.compile(r"^(?:General|Supplemental) appropriations; State Fiscal Year", re.I),
    # Illinois's short titles: "$FY24 Appropriations", "$FY 2027 Budget".
    "il": re.compile(r"^\$FY ?\d+ (?:Appropriations|Budget)$", re.I),
    # New Jersey's annual appropriations act.
    "nj": re.compile(r"\bfor the State budget for fiscal year\b", re.I),
    # Ohio's operating budget (not the transportation or workers' compensation budgets).
    "oh": re.compile(r"^(?:Creates|Establishes|Makes?) (?:operating )?appropriations for (?:FY|fiscal years?) ", re.I),
    # Washington's operating budget and its supplementals (not the capital or transportation budgets).
    "wa": re.compile(r"^Operating budget\b", re.I),
    # Delaware's budget ("Fiscal Year 2027 Appropriations Act"; not its bond bill or grants-in-aid).
    "de": re.compile(r"^(?:Fiscal Year|FY) \d{4} Appropriations Act$", re.I),
    # Hawaii's executive budget and its supplemental.
    "hi": re.compile(r"\boperating and capital improvement budget of the Executive Branch\b"
                     r"|^Adjusts and requests appropriations for fiscal biennium", re.I),
    # Iowa's budget bills, one per appropriations subcommittee, each with "other related provisions".
    "ia": re.compile(r"^Relating to (?:and making )?appropriations (?:for|to|from) ", re.I),
    # Indiana's, Kentucky's (the executive branch budget) and Louisiana's (HB 1, the general appropriation bill).
    "in": re.compile(r"^State budget$", re.I),
    "ky": re.compile(r"^Appropriations measures providing funding and establishing conditions for the operations", re.I),
    "la": re.compile(r"^Provides for the ordinary operating expenses of state government\b", re.I),
    # Maine's General Fund budgets (2026-12-03): the biennial "Making Unified Appropriations and Allocations from the
    # General Fund ...", its supplementals, and the baseline budget "Making Certain Appropriations and Allocations and
    # Changing Certain Provisions of Law Necessary to the Proper Operations of State Government" (LD 424 of 2023, LD 609
    # of 2025); not the Highway Fund's.
    "me": re.compile(r"^(?:An Act )?(?:Making|To Make|Make) (?:Unified|Supplemental) Appropriations and Allocations "
                     r"(?:from the General Fund|for the Expenditures of State Government, General Fund)"
                     r"|^(?:An Act )?Making Certain (?:Supplemental )?Appropriations and Allocations and Changing Certain "
                     r"Provisions of (?:the )?Law Necessary to the Proper Operations of State Government", re.I),
    # Nebraska's mainline budget bill.
    "ne": re.compile(r"^Appropriate funds for the expenses of Nebraska State Government\b", re.I),
}
# Congress's records carry the CRS summary's sections (states/us/convert.py): this many is a package of many measures (the
# FAA reauthorization, a water resources act, the CHIPS act), whatever its title says.
MANY_SECTIONS = 60


# California's placeholder budget bills, dozens a session, all titled "Budget Act of 2023.", that never pass both houses
# (the budget and its "budget bill juniors" do).
PLACEHOLDER = {"ca": re.compile(r"^Budget Act of \d{4}\.?$")}
# Illinois's placeholders ("Budget Implementation-TECH") never are, whatever became of them.
NEVER = {"il": re.compile(r"-TECH$", re.I)}


def is_omnibus(r, state):
    """Whether the record is a budget or omnibus bill (above). Constitutional amendments, placeholder bills and bills for one
    place or person never are."""
    if "const" in (r.get("topics") or []) or r.get("narrow") or r.get("shell"):
        return False
    if state in NEVER and NEVER[state].search(r.get("title") or ""):
        return False
    if state in PLACEHOLDER and PLACEHOLDER[state].search(r.get("title") or "") and r.get("stage", 0) < 3:
        return False
    title = QUOTED.sub(" ", r.get("title") or "")
    if GENERIC.search(title) or (STATE.get(state) and STATE[state].search(title)):
        return True
    return len(r.get("sections") or []) >= MANY_SECTIONS


def find(recs, state):
    """{record index} of the session's budget and omnibus bills."""
    return {i for i, r in enumerate(recs) if is_omnibus(r, state)}
