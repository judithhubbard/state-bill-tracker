"""Bills whose contents became law inside a larger Missouri bill, as the Senate's own summary of that law says
(2026-12-03, notes/todo.md item 16).

Missouri passes much of its work in a few large bills: a substitute in the second house or a conference committee's adds
other bills' text, section by section. The Senate's summary of a Senate bill's truly agreed version (Senate Research,
data/mo/<year>/senate/bills/<SB4>.html, "CURRENT BILL SUMMARY") ends each provision with what it matches: "This provision
is identical to HB 141 (2025), HB 230 (2025), a provision in HB 1059 (2025), ... and similar to ...". Only a bill named
whole ("identical to HB 141 (2025)"), not "a provision in" or "provisions in" one (only part of it went in) nor "similar
to", of the law's own year, counts; and only when the summary is of the version that passed (its version line,
"CCS/HCS/SS/SCS/SB 68", is the page's Title, "CCS HCS SS SCS SB 68", and the LR number ends in T, truly agreed) and the
bill became law (signed, or law without the governor's signature). A cited bill whose own description shares no word
with the provision's paragraph is left out (a staff slip).

part_of_cited(session) (the profile's hook, read by states/part_of.py's fixed_for()): {the cited bill's number: [the
law's number, the summary's words, "cited"]}. House bills that became law have no Senate summary (the House's summaries
don't name the bills they match), so only Senate laws' contents are found this way.
"""
import html as H_, json, os, re
import xml.etree.ElementTree as ET

# The cross-reference sentence about a provision: "This provision is identical to ...", "These provisions are identical
# to ...", "Certain provisions of this act are identical to ...". What follows "identical to", up to "similar" (which isn't
# the same text) or the sentence's end.
XREF = re.compile(r"(?:^|(?<=[.\n]))\s*(?:Certain |Some |Part of )?(?:This|These|The|this) (?:provisions?|act|sections?|part)\b"
                  r"(?: of (?:this|the) act)?(?: (?:has|contains) provisions| (?:is|are))? identical to (.*?)(?=\bsimilar\b|\.\s|\.$|\n|$)", re.S)
# One item of the list: "HB 141 (2025)", "SCS/SB 186 (2025)", "HCS/HBs 35, 1081, 1038 & 1016 (2025)", "a provision in HB
# 1059 (2025)", "provisions in SB 214 (2025)", "the perfected SS/SCS/SB 735 (2024)".
ITEM = re.compile(r"((?:a |certain |some )?provisions? (?:contained )?(?:in|of) |parts? of )?(?:the )?(?:perfected |truly agreed (?:to )?(?:and finally passed )?)?"
                  r"(?:[A-Z]{1,4}(?:#\d)?/)*(HJR|SJR|HB|SB)s? ((?:\d+(?:, | & |, & | and ))*\d+) \((\d{4})\)")
COMMON = {"provi", "modif", "creat", "relat", "requi", "establ", "repea", "curre", "secti", "missouri", "state", "certa", "inclu",
          "chang", "autho", "allow", "prohi", "under", "other", "depar", "gener", "count", "publi", "speci", "addit", "regar", "makes"}
stems = lambda t: {w[:5] for w in re.findall(r"[a-z]{5,}", (t or "").lower())} - COMMON


def _text(fragment):
    return H_.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))


def summary(folder, n):
    """(the summary's version line, the page's Title field, its LR number, the summary's text, whether it became law) of a
    Senate bill's page, or None."""
    try:
        page = open(os.path.join(folder, "senate", "bills", f"{n}.html"), encoding="utf-8").read()
        acts = open(os.path.join(folder, "senate", "actions", f"{n}.html"), encoding="utf-8").read()
    except OSError:
        return None
    m = re.search(r"CURRENT BILL SUMMARY.*?text-content--preformatted[^>]*>(.*?)</div>", page, re.S)
    if not m:
        return None
    body = _text(m.group(1))

    def field(label):
        f = re.search(rf'detail-grid__label[^>]*>\s*{label}\s*</span>(.*?)</div>\s*</div>', page, re.S)
        return re.sub(r"\s+", " ", _text(f.group(1))).strip() if f else ""
    law = bool(re.search(r"Signed by Governor|Approved by Governor|Governor took no action", _text(acts)))
    return body.strip().split(" - ")[0].strip(), field("Title"), field("LR Number"), body, law


def describe(folder, n):
    """A bill's own description: a House bill's long and short titles, a Senate bill's brief description."""
    if n.startswith("H"):
        try:
            root = ET.parse(os.path.join(folder, "house", "bills", f"{n}.xml")).getroot()
        except (OSError, ET.ParseError):
            return ""
        return f"{root.findtext('.//LongTitle') or ''} {root.findtext('.//ShortTitle') or ''}"
    try:
        raw = json.load(open(os.path.join(folder, "senate", "list.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return next((r.get("briefDescription") or "" for r in raw if f"{r.get('billPrefix')}{r.get('billSuffix')}" == n
                 and r.get("session", "R") == "R"), "")


def cites(body, year):
    """[(a bill named whole, of the year, the words before the cross-reference)] in a summary's text. A bill the summary
    also calls a source of only some provisions anywhere isn't whole (SB 1421 of 2026: "a provision contained in HS/HCS/HB
    3068 (2026)", then "identical to HCS/HB 1990 (2026) and HS/HCS/HB 3068 & 3049 (2026)"), nor is a substitute for several
    bills ("HCS/HBs 35, 1081 & 1016"): those are bigger than the part."""
    whole, part = [], set()
    for m in XREF.finditer(body):
        partial = False
        for it in ITEM.finditer(m.group(1)):
            # (Once the list says "provisions in", the bills after it are parts too: "identical to HCS/HB 720 (2025) and
            # provisions in SS#2/HB 419 (2025), SCS/HCS/HB 943 (2025), HCS/SS/SB 7 (2025)", SB 150 of 2025.)
            partial = partial or bool(it.group(1))
            nums = [f"{it.group(2)}{n}" for n in re.findall(r"\d+", it.group(3))]
            if partial or len(nums) > 1:
                part.update(nums)
            elif it.group(4) == str(year):
                whole.append((nums[0], body[max(0, m.start() - 1500):m.start()]))
    return [(c, around) for c, around in whole if c not in part]


def part_of_cited(folder, year):
    """{a cited bill's number: [the law's number, where it's said, "cited"]} for a session's folder."""
    found, desc = {}, {}
    d = os.path.join(folder, "senate", "bills")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        n = f[:-5]
        if not re.fullmatch(r"SB\d+", n):
            continue
        s = summary(folder, n)
        if not s or not s[4]:
            continue
        ver, title, lr, body, _ = s
        # (Only a summary of the version that passed: the truly agreed one.)
        if not lr.endswith("T") or re.sub(r"[/\s]+", " ", ver) != re.sub(r"[/\s]+", " ", title):
            continue
        for c, around in cites(body, year):
            if c == n or c in found:
                continue
            if c not in desc:
                desc[c] = describe(folder, c)
            # (The cited bill's own description must share a word with the provision it's named after.)
            if not (stems(desc[c]) & stems(around)):
                continue
            said = f"The Senate's summary of {ver} says a provision is identical to {re.sub(r'(?<=[A-Z])(?=\d)', ' ', c)} ({year})"
            found[c] = [n, said, "cited"]
    return found
