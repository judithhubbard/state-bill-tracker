"""Virginia's budget amendments in the bill panel (2026-12-01, the owner: notes/budget-and-bills.md's recommendation 4).

Members file budget amendments to the governor's budget bill by a deadline early in the session (the House's: 5 p.m. on
the session's first Friday, set by the Appropriations chair; House Appropriations Committee, "Budget Process",
hac.virginia.gov/state-budget-overview/budget-process/); they're public about a week later on budget.lis.virginia.gov
(states/va/budget.py reads them). Each house's money committee (House Appropriations, Senate Finance and
Appropriations) reports its budget on one Sunday (the 26th day of a 46-day session, the 40th of a 60-day one: February
5, 2023, February 18, 2024, February 2, 2025, February 22, 2026), and a conference committee settles the final budget.

money_facts(recs, session) -> DATA.moneyFacts on the current session's page:
- "amend": the season's facts: "deadline" (the first Friday of the session), "report" (the expected report Sunday),
  "budgets" {budget bill: {"lists": {stage: amendments listed}, "public": the day members' amendments came out,
  "reported": the day its committee reported it, "report": that or the expected Sunday, "done": the day both houses
  agreed to its conference report or it was enrolled (none when the final budget came later, as 2026's HB 30 in Special
  Session I), "group": the budget it amends (even years: "29" the caboose bill, HB 29 and SB 29, "30" the new
  biennium's; odd years: "all")}}.
- "bills": {record index: {"a": [[stage, house, item, number, patron, first year, second year, address, how many
  bills the amendment names], ...],
  "c": the Department of Planning and Budget's "Items Impacted" when its newest statement says "Budget Amendment
  Necessary: Yes"}}: only an opened bill reads them, so they go in its shard (build_data.py).

An amendment is tied to a bill only when its title or text names the bill by number ("HB 180", "HB180", "House Bill
180", "SB 283", "HJ49"), a bill of this session, and not with another year beside it ("HB 1234 (2024)", "of the 2025
Session"); the title's bills when the title names any (its text then names a different one only by a slip); and a
member's request only when the member sponsors the bill or the two share at least two words (a wrong number: "HB 323:
Medicaid Payment for Designated Staff Support" of 2026, HB 323 being about data centers). tracker.html's budgetAmendStep()
says what fits the day.
"""
import json, os, re
from datetime import date, timedelta

from states.va import profile as P
from states.va import budget as B
from states.va import fis as F

REF = re.compile(r"\b(?:(?P<h>[HS])\.?\s?(?P<k>B|J|JR|J\.R)\.?\s?(?P<n>\d{1,4})"
                 r"|(?P<H>House|Senate)\s+(?P<K>Bill|Joint\s+Resolution)s?\s+(?:No\.?\s*)?(?P<N>\d{1,4}))(?![\d.,]*\d)(?!\s*#)", re.I)
# Another year attached to a bill number: a bill of another session ("HB 1234 (2024)", "SB 5 of the 2025 Session",
# "HB 12, 2025 Session", "the 2024 Session's HB 5", "2025 Acts of Assembly (HB 1234)").
YEAR_AFTER = re.compile(r"^\s*(?:\(\s*(?:Chapter\s+\d+,?\s*)?(20\d\d)\b|,?\s*(?:of\s+)?(?:the\s+)?(20\d\d)\s+(?:Session|Regular|Special|"
                        r"General Assembly|Acts))", re.I)
YEAR_BEFORE = re.compile(r"\b(20\d\d)(?:\s+(?:Regular\s+|Special\s+)?Session(?:'s)?|\s+General Assembly(?:'s)?|\s+Acts of Assembly)?"
                         r"\s*[(,]?\s*$", re.I)


def refs(text, session):
    """The bills of this session a text names: {"HB180", "SJ12"}."""
    out = set()
    for m in REF.finditer(text):
        if m["h"]:
            h, k, n = m["h"].upper(), m["k"].upper()[0], m["n"]
        else:
            h, k, n = m["H"][0].upper(), m["K"][0].upper(), m["N"]
        # (A year other than this session's just before or after it: an earlier session's bill.)
        a, b = YEAR_AFTER.match(text[m.end():m.end() + 40]), YEAR_BEFORE.search(text[max(0, m.start() - 40):m.start()])
        if any(y and int(y) != session for g in (a, b) if g for y in g.groups()):
            continue
        out.add(f"{h}{k}{int(n)}")
    return out


# A law of this session named by its chapter, as amendments written after the bills became law do (2026's conference
# report, adopted in June in Special Session I: "the fiscal impact of Chapter 426, which directs ...", "Boys and Men
# Advisory Commission Chapter 749, 2026 Acts of Assembly"); never a chapter of the Code ("Chapter 6 of Title 4.1") or of
# another year ("Chapter 2, 2018 Special Session I").
CHAPTER = re.compile(r"\bChapters?\s+(\d{1,4})((?:(?:,\s*|,?\s+and\s+)\d{1,4}\b(?!\.))*)(?!\s*of\s+(?:Title|the Code|this))(?![\d.-])", re.I)


def chapters(text, session):
    out = set()
    for m in CHAPTER.finditer(text):
        after = text[m.end():m.end() + 45]
        if re.match(r"\s*(?:of|,)?\s*(?:Title|Article)\b", after, re.I):
            continue
        years = re.findall(r"\b(20\d\d)\b", after) + re.findall(r"\b(20\d\d)\s*$", text[max(0, m.start() - 12):m.start()])
        if any(int(y) != session for y in years[:1]):
            continue
        out |= {int(m[1])} | {int(x) for x in re.findall(r"\d+", m[2] or "")}
    return out


def opens(year):
    """The session's first day: the second Wednesday of January (profile.js's opens())."""
    d = date(year, 1, 1)
    d += timedelta(days=(2 - d.weekday()) % 7 + 7)
    return d


def season(session):
    """The deadline and the expected report day, from the calendar."""
    o = opens(session)
    friday = o + timedelta(days=(4 - o.weekday()) % 7)
    n = 25 if session % 2 else 39  # the 26th or the 40th day
    sunday = o + timedelta(days=n)
    sunday += timedelta(days=(6 - sunday.weekday()) % 7)
    return friday.isoformat(), sunday.isoformat()


def patron_name(last, house, people):
    """A list's patron ("Anthony", "Cole J.", "Williams Graves") as the member's full name, when one member fits."""
    if not last:
        return ""
    m = re.match(r"(.+?)(?:\s+([A-Z])\.)?$", last.strip())
    surname, initial = m[1], m[2]
    fits = [p["name"] for k, p in people.items() if k.startswith(house + ":") and p.get("name")
            and re.search(rf"\b{re.escape(surname)}(?:,?\s+(?:Jr\.|Sr\.|II|III|IV))?$", p["name"], re.I)
            and (not initial or p["name"].startswith(initial))]
    return fits[0] if len(fits) == 1 else last

STOP = set("the a an of and or to for in on by with from at as is be this that which its their each year years fiscal general "
           "fund funds funding amendment amendments provides provide house bill bills senate placeholder implementation "
           "implement costs cost associated support pursuant virginia department state program session assembly first second "
           "biennium nongeneral appropriation additional effective date report established provisions health services".split())


def words(t):
    return {w for w in re.findall(r"[a-z]{4,}", (t or "").lower()) if w not in STOP}


def explanation(text):
    m = re.search(r"Explanation\n(.*)", text or "", re.S)
    return m[1] if m else ""


def sponsors_it(rec, patron):
    """The amendment's patron (a list's "Anthony", "Cole J.") is a patron or co-patron of the bill."""
    if not patron:
        return False
    last = re.sub(r"\s+[A-Z]\.$", "", patron.strip()).lower()
    names = [v.get("sponsor") or "" for v in rec["vers"]] + [c for v in rec["vers"] for c in v.get("cosponsors", [])]
    return any(re.search(rf"\b{re.escape(last)}(?:,?\s+(?:jr\.|sr\.|ii|iii|iv))?$", n.lower()) for n in names if n)


def money_facts(recs, session):
    d = B.load(session)
    lists, texts = d.get("lists", {}), d.get("texts", {})
    try:
        people = json.load(open(os.path.join(P.DATA, f"contacts_{session}.json"))).get("people", {})
    except (OSError, ValueError):
        people = {}
    budget_bills = sorted({k.split("/")[0] for k in lists})
    idx = {n: i for i, r in enumerate(recs) for n in r["nums"]}
    law = {c: r["nums"][0] for r in recs if r["stage"] == 5 for c in (r.get("chapter"), r.get("chapter2")) if c}
    by = {}
    for lst, rows in lists.items():
        bill, version, kind = lst.split("/")
        house = "C" if kind == "CR" else bill[0]
        t = d.get("index", {}).get(lst, 1)
        for r in rows:
            text = texts.get(f"{lst}/{r['item']}/{r['num']}", "")
            # (The title's bills when it names any: a text that names another, "HB 760" under the title "HB 780", is a slip.)
            named = (refs(r["title"], session) or refs(text, session)) - set(budget_bills)
            # (A law named by its chapter, when the amendment names no bill: checked by shared words, as a member's request.)
            by_chapter = set() if named else {law[c] for c in chapters(r["title"] + "\n" + text, session) if c in law}
            named |= by_chapter
            for n in named:
                if n not in idx:
                    continue
                pat = patron_name(r.get("patron"), house, people) if kind in ("MR", "FR") else ""
                # A member's request for a bill they don't sponsor, about something else: a wrong number ("HB 323:
                # Medicaid Payment for Designated Staff Support", HB 323 of 2026 being about data centers' waste heat).
                alike = len(words(r["title"] + " " + explanation(text)) & words(recs[idx[n]]["title"] + " " + (recs[idx[n]].get("summary") or "")[:1500])) >= 2
                if (kind in ("MR", "FR") and not sponsors_it(recs[idx[n]], r.get("patron")) or n in by_chapter) and not alike:
                    continue
                # (An amendment naming several bills, as the corrections fund's deposit for all of a year's new penalties: the
                # amount is theirs together, so the count goes with it.)
                e = [kind, house, r["item"], r["num"], pat, r["fy1"], r["fy2"], f"{session}/{t}/{lst}/{r['item']}/{r['num']}", len(named)]
                a = by.setdefault(str(idx[n]), {}).setdefault("a", [])
                if e not in a:
                    a.append(e)
    # The Department of Planning and Budget's word on each bill's cost.
    for n, s in F.needs(session).items():
        if s.get("need") == "Yes" and n in idx:
            by.setdefault(str(idx[n]), {})["c"] = s.get("items") or "yes"
    # The season's days, from each budget bill's own history (even years have two: the caboose bill amending the current
    # budget, HB 29 in 2026, decided early in February, and the new biennium's, HB 30).
    deadline, sunday = season(session)
    per = {b: {"lists": {}, "group": re.sub(r"\D", "", b) if session % 2 == 0 else "all"} for b in budget_bills}
    for lst, rows in lists.items():
        bill, _, kind = lst.split("/")
        per[bill]["lists"][kind] = len(rows)
    for r in recs:
        own = [n for n in r["nums"] if n in per]
        if not own:
            continue
        e, fin = per[own[0]], {}
        for v in r["vers"]:
            for day, t in v["actions"]:
                if re.match(r"Budget amendments? available", t):
                    e["public"] = min(e.get("public", day), day)
                elif t.startswith("REPORTED") and "reported" not in e:
                    e["reported"] = day
                m = re.match(r"Conference report agreed to by (House|Senate)", t)
                if m:
                    fin[m[1]] = max(fin.get(m[1], ""), day)
                elif t.startswith("Enrolled") or t == "ENROLLED":
                    fin.setdefault("enrolled", day)
        if len(fin) >= 2 or "enrolled" in fin:
            e["done"] = fin.get("enrolled") or max(fin.values())
    for b, e in per.items():
        e["report"] = e.get("reported") or sunday
    return {"amend": {"session": session, "deadline": deadline, "report": sunday, "budgets": per}, "bills": by}
