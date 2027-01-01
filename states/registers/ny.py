#!/usr/bin/env python3
"""New York's proposed rules open for comment, from the State Register: data/ny/rules.json (the owner, 2026-12-31,
after a Howe Caverns email asked her to comment on PKR-48-26-00001-P: rules get pages of their own to share, with a
draft comment, on /rules/ beside the federal ones).

Source: the Department of State's weekly State Register (dos.ny.gov/state-register; robots.txt allows it): its page lists
the last nine issues, each issue's page links its PDF, about 70 pages. Each PDF is read once (pdftotext, reading order;
its text kept gzipped in data/ny/register/, so a run reads only a new issue: one page and one PDF a week). Each notice of
proposed rule making (I.D. numbers ending -P, -EP and -RP) has the same labels in the same order: the agency and kind
above it, then "I.D. No.", "Proposed Action:", "Statutory authority:", "Subject:", "Purpose:", "Substance of proposed rule"
or "Text of proposed rule", "Text of proposed rule and any required statements and analyses may be obtained from:"
(a person, an address, a phone, an email), "Data, views or arguments may be submitted to:" ("Same as above" or another
person), "Public comment will be received until:" (N days after publication, five days after the last hearing, or a
day). The agency is the one the issue's Action Pending Index files the I.D. number's agency code under.

A rule is open while its deadline hasn't passed: 60 days after the issue (45 for a revised rule making, -RP) unless the
notice says a day, or five days after its last public hearing when that's later. The Public Service Commission's notices
about one company (a building's electric submetering, a small water company's escrow, a utility's securities, a transfer
of facilities, a minor rate filing ...) and the Civil Service Department's moves of single job titles between classes
("Jurisdictional Classification") are kept but marked "narrow": the pages leave them out, as the federal pages leave
out technical rules (states/us/rules.py's TECHNICAL).

Usage: python3 states/registers/ny.py [--issues N]

(Here, not in states/ny/, whose files are in every state's build hash: state_hash.py; no page build reads this.)
"""
import gzip, html, json, os, re, subprocess, sys, tempfile, time, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
import issues  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("fed_rules", os.path.join(ROOT, "states", "us", "rules.py"))
FED = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FED)

OUT = os.path.join(ROOT, "data", "ny", "rules.json")
CACHE = os.path.join(ROOT, "data", "ny", "register")
UA = "statebilltracker.org"
SITE = "https://dos.ny.gov"
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
ISSUE_RE = re.compile(r'href="(/([a-z]+)-(\d{1,2})-(\d{4})vol-[ivxlc]+-issue-(\d+)(?:-\d)?)"')
ID_RE = re.compile(r"I\.D\. No\. ([A-Z]{3}-\d{2}-\d{2}-\d{5}-(?:P|EP|RP))\b")
KEEP_DAYS = 120  # (an issue's text is kept this long: a hearing can hold comments open past 60 days)
ONE_CO = re.compile(r"submeter|escrow|securities|indebtedness|transfer (?:of )?(?:facilities|ownership|control)|"
                    r"minor (?:\w+ )?rate filing|minor rate|transfer of \S+ (?:capital|stock|assets)|deferral of (?:\w+ )?expenses|easement|lightened regulatory|debt financing|waiver of the requirements|waiver of (?:\S+ )?tariff|"
                    r"\bfranchise\b|merger|acquisition of|issuance of (?:stock|bonds)", re.I)


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        b = r.read()
    time.sleep(1)
    return b if binary else b.decode("utf-8", "replace")


def issues_listed():
    """[(issue date, issue page path)] from the State Register's page, newest first."""
    page = get(f"{SITE}/state-register")
    seen = {}
    for path, mon, d, y, n in ISSUE_RE.findall(page):
        if mon not in MONTHS:
            continue
        when = date(int(y), MONTHS[mon], int(d))
        seen.setdefault(when, path)  # (the issue's own page, not an extra like "...-dissolution-proclamations")
    return sorted(seen.items(), reverse=True)


def issue_text(when, path):
    """The issue's text, from the cache or read once: (text with form feeds between pages, the PDF's address)."""
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, f"{when.isoformat()}.cols.json.gz")
    if os.path.exists(f):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            d = json.load(fh)
        return d["text"], d["pdf"]
    # (An issue's address sends the reader on to its PDF, /system/files/documents/2026/11/112526.pdf; an issue whose page
    # is a page links the PDF.)
    req = urllib.request.Request(SITE + path, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        body, pdf = r.read(), r.geturl()
    time.sleep(1)
    if not body.startswith(b"%PDF"):
        m = re.search(r'href="(https://dos\.ny\.gov/system/files/documents/[^"]+\.pdf)"', body.decode("utf-8", "replace"))
        if not m:
            raise ValueError(f"no PDF on {path}")
        pdf = m.group(1)
        body = get(pdf, binary=True)
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "r.pdf")
        open(p, "wb").write(body)
        text = by_columns(p)
    if len(text) < 20000 or "Rule Making Activities" not in text:
        raise ValueError(f"{pdf} doesn't read as a Register issue ({len(text)} characters)")
    with gzip.open(f, "wt", encoding="utf-8") as fh:
        json.dump({"pdf": pdf, "text": text}, fh)
    return text, pdf


def by_columns(pdf):
    """The PDF's text a column at a time: each page's left half, then its right half, pages apart by form feeds. Read
    whole, two notices starting side by side ran together (2026-12-31: the Office of Temporary and Disability Assistance's
    SNAP rule took the Public Service Commission's subject beside it)."""
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    w, h = (float(x) for x in re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info).groups())
    n = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    def half(page, x):
        return subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-x", str(int(x)), "-y", "0", "-W", str(int(w / 2)),
                               "-H", str(int(h)), pdf, "-"], capture_output=True, text=True, check=True).stdout
    return "\f".join((half(k, 0) + "\n" + half(k, w / 2)).replace("\f", "") for k in range(1, n + 1))


def agencies(text):
    """{agency code: name} from the Action Pending Index's headings ("PARKS, RECREATION AND HISTORIC PRESERVATION,
    OFFICE OF" over PKR-... numbers), as "Office of Parks, Recreation and Historic Preservation"."""
    i = text.rfind("Action Pending Index")
    out, head = {}, ""
    for line in text[i:].split("\n") if i >= 0 else []:
        s = line.strip()
        if re.fullmatch(r"[A-Z][A-Z ,.&'()/-]{5,}", s) and not re.search(r"\d", s):
            head = s if not head.endswith(",") else f"{head} {s}"
            continue
        m = re.match(r"\*?([A-Z]{3})-\d{2}-\d{2}-\d{5}-[A-Z]{1,2}\b", s)
        if m and head:
            out.setdefault(m.group(1), name(head))
        elif s and not m and not s.startswith("."):
            pass
    return out


SMALL = {"and", "of", "for", "the", "on", "in"}


def name(caps):
    """"PARKS, RECREATION AND HISTORIC PRESERVATION, OFFICE OF" -> "Office of Parks, Recreation and Historic Preservation"."""
    s = re.sub(r"\s+", " ", caps).strip().rstrip(",")
    m = re.match(r"(.*), (OFFICE OF|DEPARTMENT OF|DIVISION OF|OFFICE FOR|OFFICE OF THE|NEW YORK STATE|STATE)$", s)
    if m:
        s = f"{m.group(2)} {m.group(1)}"
    words = s.split()
    return " ".join(w.lower() if w.lower() in SMALL and i else ("New York" if w == "NEW" else w.capitalize()) for i, w in enumerate(words)).replace("New York York", "New York")


# (Words that keep their hyphen when a line ends after it: "self-insured", not "selfinsured".)
KEEP_HYPHEN = {"self", "cross", "well", "long", "short", "full", "part", "year", "high", "low", "small", "large", "state",
               "city", "county", "multi", "non"}


def unbreak(s):
    """A word a line's end split, "Commis- sion", "is- sued", joined again; not "low- or no-cost" or "Per- and
    Polyfluoroalkyl" (2026-12-31: the rule's page shows the whole summary)."""
    def join(m):
        return m[1] + ("-" if m[1].lower() in KEEP_HYPHEN else "") + m[2]
    return re.sub(r"\b([A-Za-z]{2,})- (?!(?:and|or|nor|to|through|but)\b)([a-z]{2,})", join, s)


def field(block, label, stops):
    """The text after "label:" up to the next of stops (labels), on one line."""
    block = re.sub(r"\s+", " ", block)  # (a label can wrap: "... analyses may be / obtained from:")
    i = block.find(label)
    if i < 0:
        return ""
    rest = block[i + len(label):]
    j = min([k for k in (rest.find(s) for s in stops) if k >= 0] or [len(rest)])
    return unbreak(re.sub(r"\s+", " ", rest[:j]).strip())


LABELS = ["Proposed Action:", "Statutory authority:", "Subject:", "Purpose:", "Substance of proposed rule", "Text of proposed rule",
          "Revised rule compared with proposed rule", "Filing No.", "Filing Date.", "Effective Date.",
          "Text of proposed rule and any required statements", "Data, views or arguments may be submitted to:",
          "Public comment will be received until:", "Public hearing(s) will be held", "Interpreter Service",
          "Accessibility", "Additional matter required by statute", "This rule was not under consideration", "This action was not under consideration",
          "Regulatory Impact Statement", "Revised Regulatory Impact Statement", "Regulatory Flexibility Analysis",
          "Consensus Rule Making Determination", "Job Impact Statement", "Rural Area Flexibility Analysis",
          "Changes made to the last published rule", "Assessment of Public Comment", "A regulatory agenda",
          "Summary of Regulatory Impact Statement", "Summary of Regulatory Flexibility Analysis"]
EMAIL_RE = re.compile(r"e-?mail:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,})", re.I)
WHEN_RE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.? (\d{1,2}), (\d{4})")  # ("Feb. 22, 2027" too)


def a_day(m):
    return date(int(m.group(3)), [k[:3] for k in MONTHS].index(m.group(1)[:3].lower()) + 1, int(m.group(2)))


def contact(s):
    """A person's line, "Alexi Howland, Director, ..., (518) 474-0445, email: boating@parks.ny.gov", as (mail, email)."""
    em = EMAIL_RE.search(s)
    mail = re.split(r",?\s*\(\d{3}\)\s*\d{3}-\d{4}|,?\s*e-?mail:", s)[0].strip().rstrip(",")
    return mail, (em.group(1).rstrip(".") if em else "")


HEADS = re.compile(r"^(?:(?:PROPOSED|EMERGENCY|REVISED|EMERGENCY/PROPOSED|EMERGENCY/REVISED)[A-Z /]*RULE MAKING|NOTICE OF [A-Z ]+)$")
ANY_ID = re.compile(r"I\.D\. No\. ([A-Z]{3}-\d{2}-\d{2}-\d{5}-[A-Z]{1,2})\b")


def heading(above):
    """The agency's name over a notice, when the notice starts an agency's part of the issue: the short lines just before
    "PROPOSED RULE MAKING" ("Office of Parks, Recreation and" / "Historic Preservation"); "" when the line before is the
    last notice's (it ends a sentence or runs the column's width)."""
    lines = [l.strip() for l in above.split("\n")]
    k = next((i for i in range(len(lines) - 1, -1, -1) if HEADS.match(lines[i]) or lines[i] == "RULE MAKING"), None)
    if k is None:
        return ""
    while k and re.fullmatch(r"[A-Z/ ]{4,40}", lines[k - 1]):  # ("EMERGENCY/PROPOSED" over "RULE MAKING")
        k -= 1
    got = []
    for l in reversed(lines[:k]):
        if l == "Rule Making Activities" or re.match(r"NYS Register/|\d+$", l):
            continue  # (the page's running head and number, between columns)
        if not l or l.endswith((".", ":", ";")) or len(l) > 48 or re.search(r"\d", l) or l.isupper():
            break
        got.insert(0, l)
    s = " ".join(got).strip()
    return s if 6 <= len(s) <= 90 and re.match(r"(?:Office|Department|Division|Commission|Board|State|New York|[A-Z][a-z]+)", s) else ""


END_RE = re.compile(r"\n(?:Revised |Summary of |Revised Summary of )?(?:Regulatory Impact Statement|Regulatory Flexibility Analysis|"
                    r"Rural Area Flexibility Analysis|Job Impact Statement|Consensus Rule Making Determination)\b|"
                    r"\nThis (?:rule|action) was not under consideration|\nInitial Review of Rule|\nAssessment of Public Comment|"
                    r"I\.D\.\s+No\.\s+[A-Z]{3}-")


# Issues a rule matched by a passing mention, by its I.D. number (as states/us/rules.py's NOT_ISSUE): one notice's words
# are no reason to narrow the matching every bill shares.
NOT_ISSUE = {
    "DFS-44-26-00002-P": ["firearms"],    # (surprise medical bills: "the second amendment to Part 400")
    "ELG-50-26-00001-EP": ["coverage"],   # (ethics training: who it excludes, those without "health insurance")
    "EDU-51-26-00008-P": ["vouchers"],    # (charter schools' tuition rates, not vouchers)
    "HLT-52-26-00012-P": ["pfas"],        # (lead and copper: the part's shared definitions name PFOA and PFOS)
}


def short(s, n):
    """The purpose as the cards' one line: ended with a period, cut at a sentence past n characters."""
    s = re.sub(r"\s+", " ", s or "").strip().rstrip(".")
    if len(s) > n:
        k = s[:n].rfind(". ")
        s = s[:k] if k > n // 3 else s[:n].rsplit(" ", 1)[0] + " \u2026"
    return s + "." if s and not s.endswith("\u2026") else s


def issues_on(head, body, rid=""):
    """The issues a rule is on: the bills' matching (issues.issues_of()) and the federal rules' own patterns
    (states/us/rules.py's RULE_PATTERNS, for the words agencies use that bills don't)."""
    got = {g if isinstance(g, str) else g[0] for g in issues.issues_of(head, body)}
    text = f"{head} {body}"
    for iid, pats in FED.RULE_PATTERNS.items():
        if any(re.search(p, text) for p in pats):
            got.add(iid)
    known, bad = {i["id"] for i in issues.ISSUES}, NOT_ISSUE.get(rid, [])
    return sorted(i for i in got if i in known and i not in bad)


def notices(text, issued, pdf, codes, seen, fates=None):
    """Each proposed rule in an issue: one record. seen: {agency code: name}, the headings found so far, every issue's.
    fates: {the number without its ending: (outcome, day, notice)}, filled from the issue's notices of adoption (-A),
    withdrawal (-W) and revised rule making (-RP), which keep the proposal's number."""
    # (The pages' running heads and numbers, which fall between a column's lines: "Rule Making Activities",
    # "NYS Register/December 9, 2026", "19".)
    text = re.sub(r"\n(?:Rule Making Activities|NYS Register/[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,3})(?=\n)", "", text)
    # (And a page's head right after its form feed, where a column's sentence goes on: "the regula- / \f NYS
    # Register/November 4, 2026 / tions", which the summary read as "regula- NYS Register/November 4, 2026 tions".
    # 2026-12-31.)
    text = re.sub(r"\f(?:Rule Making Activities|NYS Register/[A-Z][a-z]+ \d{1,2}, \d{4})(?=\n)", "\f", text)
    flat = text
    out = []
    for m in ANY_ID.finditer(flat):  # (every notice, to learn its agency's heading; only proposals become records)
        i = m.start()
        pi = flat.count("\f", 0, i)
        # (The notice's own part only: up to its impact statements, which follow the comment line, or the next notice. A
        # contact found past it would be the next agency's: 2026-12-31, "may be obtained from" without its colon sent
        # the reader on to the next notice's person.)
        end = END_RE.search(flat, i + 10, i + 60000)
        block = flat[i: end.start() if end else i + 30000]
        above = flat[max(0, i - 400): i]
        rid = m.group(1)
        if not re.match(r"I\.D\. No\. \S+\s+(?:PURSUANT|Filing No\.)", block):
            continue  # (a mention, "... published in the September 9, 2026 issue of the Register, I.D. No. PSC-36-26-00003-P.")
        code, kind = rid[:3], rid.rsplit("-", 1)[1]
        head = heading(above)
        if head:
            seen[code] = head
        if fates is not None and kind in ("A", "W", "RP"):
            fates[rid.rsplit("-", 1)[0]] = ({"A": "adopted", "W": "withdrawn", "RP": "revised"}[kind], issued.isoformat(), f"{pdf}#page={pi + 1}", rid)
        if kind not in ("P", "EP", "RP"):
            continue
        # (An emergency or revised notice names its text "Text of emergency/proposed rule:", "Substance of revised rule"
        # ...: one label for all, so its text doesn't run into the purpose. 2026-12-31: the Niagara Falls Water Board's.)
        block = re.sub(r"\b(Substance|Text) of (?:emergency/proposed|emergency/revised|revised proposed|revised|emergency) rule",
                       r"\1 of proposed rule", re.sub(r"\s+", " ", block))
        stops = [s for s in LABELS]
        subject = field(block, "Subject:", stops).rstrip(".")
        if not subject:
            continue
        purpose = field(block, "Purpose:", stops)
        sub_lab = "Substance of proposed rule" if "Substance of proposed rule" in block else "Text of proposed rule:"
        substance = field(block, sub_lab, [s for s in stops if s not in ("Substance of proposed rule", "Text of proposed rule")])
        full = ""
        # ("(Full text is posted at the following State website: https://parks.ny.gov/activities/boating): ...", the address
        # sometimes broken over two lines.)
        u = re.match(r"\s*\(Full text is (?:posted|available) at the following (?:State )?website:\s*(.+?)\):\s*", substance)
        if u:
            full = u.group(1).replace(" ", "")
            full = full if re.match(r"https?://", full) else "https://" + full if re.match(r"www\.", full) else ""
            substance = substance[u.end():]
        substance = re.sub(r"^\(Full text is not posted on a State website\):\s*", "", substance)
        got = field(re.sub(r"may be obtained from:?\s", "may be obtained from: ", re.sub(r"\s+", " ", block)), "may be obtained from:", stops)
        sent = field(block, "Data, views or arguments may be submitted to:", stops)
        if not sent or sent.lower().startswith("same as above"):
            sent = got
        mail, email = contact(sent)
        until = field(block, "Public comment will be received until:", stops)
        days = re.search(r"(\d+) days after publication", until)
        hearing = field(block, "Public hearing(s) will be held", stops) if "Public hearing(s) will be held" in block else ""
        hdays = [a_day(x) for x in WHEN_RE.finditer(hearing)]
        on = WHEN_RE.search(until)
        if on:
            due = a_day(on)
        else:
            due = issued + timedelta(days=int(days.group(1)) if days else 45 if kind == "RP" else 60)
        if hdays and re.search(r"after the last|after the public hearing", until, re.I):
            due = max(due, max(hdays) + timedelta(days=5))
        statute = field(block, "Statutory authority:", stops)
        agency = head or seen.get(code) or codes.get(code) or code
        heard = "NO HEARING(S) SCHEDULED" not in above[-200:]
        # (The title printed over the I.D. number, "Vessel Operation Underground", and the notice's "Subject:" are the same
        # words; when they aren't, the columns were misread and the rule waits: "check".)
        top = re.split(r"HEARING\(S\) SCHEDULED", above)[-1] if "SCHEDULED" in above else ""
        top_w = set(re.findall(r"[a-z]{4,}", top.lower()))
        subj_w = set(re.findall(r"[a-z]{4,}", subject.lower()))
        check = "title differs" if top_w and subj_w and len(top_w & subj_w) < 0.5 * min(len(top_w), len(subj_w)) else ""
        out.append({
            "check": check,
            "doc": rid, "kind": kind, "title": re.sub(r"\s+", " ", subject).strip(), "agency": agency, "code": code,
            "line": short(purpose, 320), "summary": substance[:3000].strip(),
            "statute": statute, "action": field(block, "Proposed Action:", stops),
            "published": issued.isoformat(), "due": due.isoformat(), "until": until,
            "email": email, "mail": mail, "full": full, "notice": f"{pdf}#page={pi + 1}",
            "hearing": re.sub(r"^\s*at:\s*", "", hearing)[:600] if heard and hearing else "",
            "narrow": "one company" if code == "PSC" and ONE_CO.search(f"{subject} {purpose}")
                      else "positions" if code == "CVS" and re.match(r"Jurisdictional Classification", subject, re.I) else "",
            "issues": issues_on(subject, f"{purpose} {substance[:800]}", rid),
        })
    return out


def main():
    n_issues = int(sys.argv[sys.argv.index("--issues") + 1]) if "--issues" in sys.argv else 12
    today = datetime.now(ZoneInfo("America/New_York")).date()
    try:
        listed = issues_listed()[:n_issues]
    except Exception as e:
        print(f"register: the State Register's page didn't answer ({type(e).__name__}: {e}); kept the last copy")
        return
    rules, codes, failed = {}, {}, []
    texts = []
    for when, path in listed:
        try:
            text, pdf = issue_text(when, path)
        except Exception as e:
            failed.append(when.isoformat())
            print(f"register: the {when} issue wasn't read ({type(e).__name__}: {e})")
            continue
        texts.append((when, text, pdf))
        for c, a in agencies(text).items():
            codes.setdefault(c, a)
    seen = {}
    for when, text, pdf in sorted(texts):  # (once over to learn every agency's heading, then for the notices)
        notices(text, when, pdf, codes, seen)
    fates = {}
    for when, text, pdf in sorted(texts):
        for r in notices(text, when, pdf, codes, seen, fates):
            rules[r["doc"]] = r
    try:
        prev = json.load(open(OUT))
    except (OSError, ValueError):
        prev = {}
    # What became of each proposal (the federal pages' "Final rule published", rules.py's outcome()): adopted, withdrawn,
    # or replaced by a revised proposal (whose own record then takes its place), once a later issue says so. Kept on the
    # record: a closed rule is only read again from the saved file.
    def fate(r):
        f = fates.get(r["doc"].rsplit("-", 1)[0])
        if f and f[3] != r["doc"] and f[1] > r["published"] and not r.get("out"):
            r.update(out=f[0], date=f[1], url=f[2])
        return r
    for r in list(rules.values()):
        fate(r)
        if r.get("out") in ("withdrawn", "revised"):
            r["due"] = min(r["due"], r["date"])  # (no longer open, whatever its deadline said)
    # (An address outside the agency's usual domain, the one most of its notices give, is dropped: the page then says to
    # see the notice. A wrong address would send someone's comment to the wrong office.)
    doms = {}
    for r in rules.values():
        if r["email"]:
            doms.setdefault(r["code"], []).append(r["email"].split("@")[1].lower())
    usual = {c: max(set(v), key=v.count) for c, v in doms.items() if len(v) >= 2}
    odd = []
    for r in rules.values():
        if r["email"] and r["code"] in usual and r["email"].split("@")[1].lower() != usual[r["code"]]:
            odd.append(f"{r['doc']} {r['email']}")
            r["email"], r["check"] = "", r["check"] or "email domain"
    open_ = sorted((r for r in rules.values() if r["due"] >= today.isoformat()), key=lambda r: (r["due"], r["title"]))
    shown = [r for r in open_ if not r["narrow"] and r["check"] != "title differs"]
    held = [r["doc"] for r in open_ if r["check"] == "title differs"]
    closed = {x["doc"]: fate(x) for x in (prev.get("closed") or []) + (prev.get("rules") or [])
              if x["due"] < today.isoformat() or fate(x).get("out") in ("withdrawn", "revised")}
    for r in rules.values():
        if r["due"] < today.isoformat():
            closed[r["doc"]] = r
        else:
            # (A rule read again as open isn't closed, whatever the last copy said: a page's head in its deadline, "60
            # days after publication of this notice. NYS Register/December 30, 2026", once closed two open rules.)
            closed.pop(r["doc"], None)
    closed = sorted((x for x in closed.values() if (today - date.fromisoformat(x["due"])).days <= 365), key=lambda x: x["due"], reverse=True)
    if failed and not texts:
        print("register: no issue was read; kept the last copy")
        return
    for f in os.listdir(CACHE):  # (texts of issues older than any open rule's)
        try:
            if (today - date.fromisoformat(f[:10])).days > KEEP_DAYS:
                os.remove(os.path.join(CACHE, f))
        except ValueError:
            pass
    no_mail = [r["doc"] for r in shown if not r["email"]]
    json.dump({"fetched": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M"),
               "issues": [w.isoformat() for w, _, _ in texts], "rules": open_, "closed": closed},
              open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"register: {len(texts)} issues read ({texts[0][0] if texts else '-'} newest); {len(open_)} proposed rules open for "
          f"comment, {len(open_) - len(shown)} about one company left off the pages, {sum(1 for r in shown if r['issues'])} on an issue"
          + (f"; LOOK no email for {', '.join(no_mail)}" if no_mail else "") + (f"; LOOK not read: {', '.join(failed)}" if failed else "")
          + (f"; LOOK held back, title and subject differ: {', '.join(held)}" if held else "")
          + (f"; LOOK address outside the agency's domain, dropped: {', '.join(odd)}" if odd else ""))


if __name__ == "__main__":
    main()
