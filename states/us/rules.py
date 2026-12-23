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


# ---- After the comments close (the owner, 2026-12-23: "Comments closed", kept a year, with what became of each) ----
# Every rule once listed is kept in "closed" for a year after its deadline. Once a day each, the Federal Register's
# documents with the same regulation number (RIN) published after it say what happened: a final rule (type "Rule": its
# preamble answers the significant comments), a withdrawal, a revised proposal, or the comments reopened.
KEEP_DAYS = 365
CHECKS_A_RUN = 60


def outcome(r, today):
    """{"out": "final"|"withdrawn"|"revised"|"reopened"|"", "date", "url", "until"} from the documents after r."""
    seen, found = set(), []
    for rin in r.get("rins") or []:
        q = [("per_page", "50"), ("order", "oldest"), ("conditions[regulation_id_number]", rin),
             ("conditions[publication_date][gte]", r.get("published") or "2000-01-01")] + \
            [("fields[]", f) for f in ("document_number", "type", "action", "publication_date", "html_url", "comments_close_on", "title")]
        d = get(API + "?" + urllib.parse.urlencode(q))
        time.sleep(1)
        for x in d.get("results") or []:
            if x["document_number"] == r["doc"] or x["document_number"] in seen or (x.get("publication_date") or "") > today.isoformat():
                continue
            seen.add(x["document_number"])
            found.append(x)
    best = {"out": ""}
    rank = {"final": 4, "withdrawn": 3, "revised": 2, "reopened": 1}
    for x in found:
        act = (x.get("action") or "").lower()
        if "correct" in act:
            continue
        if x.get("type") == "Rule":
            kind = "final"
        elif "withdraw" in act:
            kind = "withdrawn"
        elif x.get("type") == "Proposed Rule" and re.search(r"reopen|extension|extend", act):
            kind = "reopened"
        elif x.get("type") == "Proposed Rule" and re.search(r"supplemental|revised|proposed rule", act):
            kind = "revised"
        else:
            continue
        if rank[kind] >= rank.get(best["out"], 0):
            best = {"out": kind, "date": x.get("publication_date"), "url": x.get("html_url"),
                    "until": x.get("comments_close_on") or ""}
    return best


def closed_rules(prev, open_docs, today):
    """The rules listed before whose comments have closed, kept a year, each checked once a day for an outcome."""
    keep = {}
    for x in (prev.get("closed") or []) + (prev.get("rules") or []):
        if x["doc"] in open_docs or not x.get("due") or x["due"] >= today.isoformat():
            continue
        if (today - date.fromisoformat(x["due"])).days > KEEP_DAYS:
            continue
        keep.setdefault(x["doc"], x)
    n = 0
    for x in sorted(keep.values(), key=lambda x: x.get("checked", "")):
        if x.get("checked") == today.isoformat() or x.get("out") == "final" or n >= CHECKS_A_RUN:
            continue
        n += 1
        try:
            x.update(outcome(x, today))
            x["checked"] = today.isoformat()
        except Exception as e:
            print(f"rules: {x['doc']}'s outcome wasn't read ({type(e).__name__}); next run")
    return sorted(keep.values(), key=lambda x: x["due"], reverse=True)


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
            "rins": r.get("regulation_id_numbers") or [],
        })
    out.sort(key=lambda x: (x["due"] or "9999", x["title"]))
    waiting = [x["doc"] for x in out if not x["line"]]
    if waiting:
        print(f"rules: LOOK {len(waiting)} without a plain line yet (states/us/rule_lines.json): {', '.join(waiting)}")
    try:
        prev = json.load(open(OUT))
    except (OSError, ValueError):
        prev = {}
    closed = closed_rules(prev, {x["doc"] for x in out}, today)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"fetched": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M"),
               "open": len(rules), "technical": skipped, "rules": out, "closed": closed}, open(OUT, "w"), indent=1, ensure_ascii=False)
    if closed:
        outs = {}
        for x in closed:
            outs[x.get("out") or "none yet"] = outs.get(x.get("out") or "none yet", 0) + 1
        print("rules: comments closed on " + ", ".join(f"{n} {k}" for k, n in outs.items()))
    per = {}
    for x in out:
        for i in x["issues"]:
            per[i] = per.get(i, 0) + 1
    print(f"rules: {len(rules)} proposed rules open for comment, {skipped} technical, {len(out)} on an issue: "
          + ", ".join(f"{i} {n}" for i, n in sorted(per.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
