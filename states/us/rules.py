#!/usr/bin/env python3
"""Federal rules open for comment, matched to the national issues: data/us/rules.json (the owner's decisions of
2026-12-22 and 2026-12-23, notes/todo.md "Rules open for comment").

Source: the Federal Register's API (federalregister.gov/api/v1, open, no key): every proposed rule (type PRORULE) whose
comment period hasn't closed. Each is matched to the issues with issues.py's own matcher on its title and summary, plus
RULE_PATTERNS below (rules are worded unlike bills: "the PERM immigrant visa program", "gender ideology"); TECHNICAL
rules (airworthiness directives, drawbridges, fishing seasons, state air plans ...) are left out before matching, and
NOT_ISSUE drops a match found wrong by reading. Rules a reader of the issue would care about are few at a time (about
25 of 219 open on 2026-12-23), so most issues have none.

Regulations.gov's plain-language summaries (REGULATIONS_GOV_KEY, ~/.regulations_gov_key) come later.
Usage: python3 states/us/rules.py
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
import issues  # noqa: E402

OUT = os.path.join(ROOT, "data", "us", "rules.json")
UA = "statebilltracker.org"
API = "https://www.federalregister.gov/api/v1/documents.json"
FIELDS = ["document_number", "title", "abstract", "agencies", "comments_close_on", "regulations_dot_gov_info",
          "html_url", "publication_date", "action", "docket_ids", "regulation_id_numbers", "significant"]

# Rules about places, vessels, aircraft and crops, or a state's own plan: not what an issue's reader is after.
TECHNICAL = re.compile(r"airworthiness|safety zones?\b|security zones?\b|drawbridge|special local regulation|"
                       r"regulated navigation|anchorage|\bairspace\b|area navigation routes|jet routes?\b|"
                       r"instrument (?:approach|flight)|approval and promulgation|air plan|air quality plan|"
                       r"implementation plan|designation of areas for air quality|reclassification of areas|"
                       r"\bfisher(?:y|ies)\b|magnuson|marine mammals?|incidental take|endangered and threatened|"
                       r"\bviticultural area\b|grown in [A-Z]|marketing order|grade standards|tolerances? (?:for|exemption)|"
                       r"pesticide|significant new use|coal combustion residuals permit program|"
                       r"\bauction\b|spectrum|\bdocket clerk\b|incorporation by reference|documents incorporated by reference|"
                       r"correction$|; correction\b|petition for rulemaking|filing of [\w ]*petition", re.I)

# Rule wording the bill matcher misses (issue id: patterns on title and summary). Grown by reading what's open.
RULE_PATTERNS = {
    "immigration": [r"\bPERM\b", r"immigrant visa", r"\bnonimmigrant", r"\bUSCIS\b", r"premium processing",
                    r"\brefugee", r"\basylum\b", r"citizenship (?:and|or) immigration status", r"\bnoncitizens?\b",
                    r"\bH-1B\b|\bH-2[AB]\b", r"public charge"],
    "transgender": [r"gender ideology", r"gender identity", r"\btransgender"],
    "coverage": [r"\b(?:health insurance |Health Insurance )?Marketplaces?\b(?! barriers)(?=.{0,200}\b(?:health|insurance|enrollees?|premium)s?\b)|\bExchanges? under the Affordable", r"\bACA\b|affordable care act", r"\bpremium tax credit", r"health (?:insurance|plans?)\b"],
    "medicaidwork": [r"\bMedicaid\b.{0,80}\b(?:work|community engagement)"],
    "childcare": [r"\bHead Start\b", r"child care and development"],
    "unions": [r"collective bargaining", r"labor (?:organization|union)s?\b", r"\barbitrat"],
    "vouchers": [r"\bcharter schools?\b"],
}
# Matches found wrong by reading: "<document number>": [issue ids], or "*" for every issue.
NOT_ISSUE = {
    "2026-23614": ["immigration"],  # FinCEN's customer due diligence: about beneficial owners, not immigration
    "2026-24009": ["*"],  # a color additive in nail polish: not food
}
LINES = os.path.join(HERE, "rule_lines.json")


def plain_line(r):
    """The rule in one line: rule_lines.json's, written from the agency's summary and checked. None yet: "" (the page
    shows the title alone; a summary's first sentence made plain by rule read badly too often: cut off, "Would amend
    its regulations ...", 2026-12-23), and main() lists the rules waiting for one."""
    try:
        mine = json.load(open(LINES)).get(r["document_number"])
    except (OSError, ValueError):
        mine = None
    return (mine["line"], mine.get("from", "summary")) if mine else ("", "")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def open_rules(today):
    q = [("per_page", "1000"), ("order", "newest"), ("conditions[type][]", "PRORULE"),
         ("conditions[comment_date][gte]", today.isoformat())] + [("fields[]", f) for f in FIELDS]
    url, out = API + "?" + urllib.parse.urlencode(q), []
    while url:
        d = get(url)
        out += d.get("results") or []
        url = d.get("next_page_url")
        if url:
            time.sleep(1)
    return out


def agency(r):
    """The office that wrote it, short: "Administration for Children and Families", "Homeland Security"."""
    ags = [a for a in r.get("agencies") or [] if a.get("name") or a.get("raw_name")]
    if not ags:
        return ""
    a = (ags[-1].get("name") or ags[-1].get("raw_name") or "").strip()
    a = re.sub(r" Department$", "", a)
    return {"Children and Families Administration": "Administration for Children and Families"}.get(a, a)


def issues_of(r):
    head, body = r.get("title") or "", r.get("abstract") or ""
    got = {g if isinstance(g, str) else g[0] for g in issues.issues_of(head, body)}
    text = f"{head} {body}"
    for iid, pats in RULE_PATTERNS.items():
        if any(re.search(p, text) for p in pats):
            got.add(iid)
    known = {i["id"] for i in issues.ISSUES}
    bad = NOT_ISSUE.get(r["document_number"], [])
    return sorted(i for i in got if i in known and i not in bad and "*" not in bad)


def main():
    today = datetime.now(ZoneInfo("America/New_York")).date()
    try:
        rules = open_rules(today)
    except Exception as e:
        print(f"rules: the Federal Register didn't answer ({type(e).__name__}: {e}); kept the last copy")
        return
    out, skipped = [], 0
    for r in rules:
        if TECHNICAL.search(r.get("title") or ""):
            skipped += 1
            continue
        ids = issues_of(r)
        if not ids:
            continue
        info = r.get("regulations_dot_gov_info") or {}
        line, src = plain_line(r)
        out.append({
            "doc": r["document_number"], "title": (r.get("title") or "").strip(), "agency": agency(r),
            "summary": (r.get("abstract") or "").strip(), "line": line, "from": src, "due": r.get("comments_close_on"),
            "published": r.get("publication_date"), "url": r.get("html_url"),
            "regdoc": info.get("document_id") or "", "docket": info.get("docket_id") or "",
            "comments": info.get("comments_count"), "issues": ids,
        })
    out.sort(key=lambda x: (x["due"] or "9999", x["title"]))
    waiting = [x["doc"] for x in out if not x["line"]]
    if waiting:
        print(f"rules: LOOK {len(waiting)} without a plain line yet (states/us/rule_lines.json): {', '.join(waiting)}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"fetched": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M"),
               "open": len(rules), "technical": skipped, "rules": out}, open(OUT, "w"), indent=1, ensure_ascii=False)
    per = {}
    for x in out:
        for i in x["issues"]:
            per[i] = per.get(i, 0) + 1
    print(f"rules: {len(rules)} proposed rules open for comment, {skipped} technical, {len(out)} on an issue: "
          + ", ".join(f"{i} {n}" for i, n in sorted(per.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
