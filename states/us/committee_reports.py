"""The roll calls Senate committee reports print on ordering a bill reported (2026-12-02).

Senate Rule XXVI(7)(b)-(c) has a committee's report state the vote on ordering the measure reported, and each member's
vote when it was a roll call. fetch.py's committee_reports() saves each report on a bill (S. Rept. 119-109) from GovInfo's
HTML (one <pre> of text) into data/us/<congress>/committee_votes/srpt<n>.htm; `votes(path)` reads it.

Most reports say "by voice vote" (Energy and Natural Resources' and Indian Affairs' land bills, Commerce, EPW): nothing to
record. Those with a roll call write it in one of a few ways, each committee its own:
- two columns under "YEAS  NAYS" (Energy and Natural Resources, Appropriations): "Mr. Manchin   Mr. Barrasso", "*" or
  "(by proxy)" for a proxy, counted in the tally;
- labelled lists, "Ayes: Wyden, Stabenow, Menendez (proxy), ... Nays: None." (Finance), "YEAS--Mr. ...", "(yeas: Boozman,
  ...)" (EPW), "Voting in favor were Senators ... Voting against were Senators ..." (EPW);
- prose: "by roll call vote of 12 yeas to 1 nay, with Senators Peters, ... voting in the affirmative, and Senator Scott
  voting in the negative. Senators Carper and Johnson voted yea by proxy, for the record only." (Homeland Security and
  Governmental Affairs: proxies "for the record only" aren't in the tally: a proxy can't count toward reporting a
  measure, Rule XXVI(7)(a)(3));
- "Chairman Warner--aye; Senator Wyden--aye; ..." (Intelligence, "in person or by proxy", counted).
Only the vote on reporting the bill is kept, never an amendment's or another Congress's or the House's. Names are kept only
when they add up to the tally the report gives; else the tally alone.
"""
import html, re
from datetime import datetime

NUM = {"zero": 0, "no": 0, "none": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
N = r"(\d+|zero|none|no)"
# "by a roll call vote of 12 yeas to 1 nay", "by a recorded vote of 26-1", "The roll call vote on reporting the measure was
# 10 yeas and 9 nays", "by a roll call vote with 8 yeas to 1 nay", "by a roll call of 10 yeas to 1 nay", "VOTE: Passed by
# roll call vote 22-3"
TALLY = re.compile(
    r"(?:(?:roll ?call|recorded|unanimous(?: roll ?call)?)\s+)?(?:vote|roll ?call)\s+(?:(?:of|was|with|on reporting the "
    r"measure was)\s+)?(\d+|zero)(?:\s*(?:yeas?|ayes?|in favor))?\s*(?:,|to|and|-|–)\s*" + N +
    r"(?:\s*(?:nays?|noes?|opposed))?", re.I)
TITLE = re.compile(r"^(?:Mr\.|Mrs\.|Ms\.|Dr\.|Chair(?:man|woman)?|Vice Chair(?:man|woman)?|Ranking Member|Senators?|"
                   r"Sen\.)\s+", re.I)
PROXY = re.compile(r"\s*(?:\*+|\((?:by )?proxy\)|\bby proxy\b)\s*", re.I)


def page_text(page):
    t = re.sub(r"</?[A-Za-z][^<>]*>", "", page)  # (only tags: the NDAA's tables print "<$5M")
    return html.unescape(t).replace("\r", "")


def num(x):
    x = x.lower()
    return NUM[x] if x in NUM else int(x)


def split_names(s):
    """"Wyden, Stabenow, Menendez (proxy), and Blackburn (proxy)" -> ["Wyden", "Stabenow", "Menendez (proxy)", ...]."""
    s = re.sub(r"\s+", " ", s).strip(" .;:")
    if not s or re.fullmatch(r"none\.?", s, re.I):
        return []
    parts = re.split(r";\s*|,\s*(?:and\s+)?|\s+and\s+", s)
    return [p.strip(" .") for p in parts if p.strip(" .")]


def clean(name):
    """A name as printed -> (surname words, state hint, proxy?): "Mr. Scott of Florida" -> ("Scott", "Florida", False)."""
    proxy = bool(PROXY.search(name))
    n = PROXY.sub(" ", name).strip(" .,;*")
    for _ in range(2):
        n = TITLE.sub("", n).strip()
    hint = ""
    m = re.search(r"\s+(?:of|\()\s*([A-Z][\w .]+?)\)?$", n)
    if m:
        hint, n = m.group(1).strip(), n[:m.start()].strip()
    return n, hint, proxy


def columns(lines, i):
    """A two- (or three-) column list under a "YEAS   NAYS" header at lines[i]: [(name, column label)]."""
    head = lines[i]
    labels = [(m.start(), m.group(0).lower()) for m in re.finditer(r"\b(?:YEAS|NAYS|Yeas|Nays|AYES|NOES|Ayes|Noes)\b", head)]
    out, blank = [], 0
    for ln in lines[i + 1:]:
        if not ln.strip():
            blank += 1
            if blank > 1 or out:
                # (One blank line may sit under the header; a blank after names ends the table.)
                break
            continue
        if re.match(r"\s*\*|\s*[A-Z]{4,}(?:\s+[A-Z]{2,})+\s*$", ln) or len(ln.strip()) > 60 and "  " not in ln.strip():
            break
        for m in re.finditer(r"\S(?:.*?\S)?(?=\s{2,}|\s*$)", ln):
            pos = m.start()
            col = labels[0][1]
            for p, lab in labels:
                if pos >= p - 14:
                    col = lab
            out.append((m.group(0), col))
    return out


def paragraph_after(flat, start, limit=2500):
    """The text after a tally up to the next section (a heading in capitals, or the regulatory impact statement)."""
    t = flat[start:start + limit]
    m = re.search(r"\s[A-Z]{3,}(?: [A-Z&,\-]{2,}){1,}\s|\b(?:Regulatory Impact|Evaluation of Regulatory|Section-by-Section|"
                  r"Committee Amendment|Budgetary Impact|Congressional Budget Office|Cost Estimate|Changes in Existing Law)\b", t)
    return t[:m.start()] if m else t


def groups(after, raw_after):
    """[(printed name, "Y" | "N" | "B" present | "A" not voting)] from the words after a tally, or None. A proxy keeps
    "(proxy)" or "*" in its name, for reconcile()."""
    out = []
    # Columns under a header.
    lines = raw_after.split("\n")[:40]
    for i, ln in enumerate(lines[:8]):
        if re.match(r"^\s*(?:YEAS|Yeas|AYES|Ayes)\b.*\s{3,}(?:NAYS|Nays|NOES|Noes)\b", ln):
            for name, col in columns(lines, i):
                out.append((name, "Y" if col in ("yeas", "ayes") else "N"))
            return out
    # Intelligence: "Chairman Warner--aye; Senator Wyden--aye; ...".
    pairs = re.findall(r"(?:^|;\s*|:\s*)((?:Chairman|Vice Chairman|Chair|Vice Chair|Senator)\s+[A-Z][\w'’ .\-]+?)\s*--\s*(aye|no|nay|yea|not voting)",
                       after, re.I)
    if pairs:
        return [(n, "Y" if v.lower() in ("aye", "yea") else "N" if v.lower() in ("no", "nay") else "A") for n, v in pairs]
    # Labelled lists: "Ayes: Crapo, ..., and Welch. Nay: Warren." (Finance), "In favor: Senators Shaheen, ... Opposed:
    # Senator Reed, Warren, and Cotton" (Armed Services), "YEAS--Mr. ...". A list ends at a full stop (not "Mr.") or the
    # next label or numbered motion.
    label = re.compile(r"\b(Yeas?|Ayes?|YEAS?|AYES?|In favor|Nays?|Noes?|NAYS?|NOES?|Opposed|Voting Present|Present|"
                       r"Not Voting)\s*(?:\(\d+\))?\s*(?::|--|—)\s*")
    first = label.search(after)
    if first and re.match(r"(?i)yeas?|ayes?|in favor", first.group(1)):
        labs = []
        for x in label.finditer(after, first.start()):
            if labs and re.search(r"\.\s+(?!(?:Nays?|Noes?|NAYS?|NOES?|Opposed|Voting Present|Present|Not Voting)\b)[A-Z]|\b\d+\. MOTION",
                                  re.sub(r"\b(?:Mr|Ms|Mrs|Dr)\.", "Mr", after[labs[-1].end():x.start()])):
                break
            if any(re.match(r"(?i)yeas?|ayes?|in favor", y.group(1)) for y in labs) and re.match(r"(?i)yeas?|ayes?|in favor", x.group(1)):
                break  # (the next motion's list)
            labs.append(x)
        for i, x in enumerate(labs):
            seg = after[x.end():labs[i + 1].start() if i + 1 < len(labs) else len(after)]
            seg = re.split(r"(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)\.(?:\s|$)|\s\d+\. MOTION", seg)[0]
            kind = x.group(1).lower()
            code = "Y" if kind in ("yea", "yeas", "aye", "ayes", "in favor") else "N" if kind in (
                "nay", "nays", "no", "noes", "opposed") else "B" if "present" in kind else "A"
            out += [(n, code) for n in split_names(re.sub(r"^Senators?\s+", "", seg.strip()))]
        return out
    m = re.search(r"\(yeas?:\s*(.*?)\)", after, re.I)
    if m:
        nos = re.search(r"\(nays?:\s*(.*?)\)", after, re.I)
        return [(n, "Y") for n in split_names(m.group(1))] + [(n, "N") for n in split_names(nos.group(1) if nos else "")]
    m = re.search(r"Voting in favor were (.*?)\.(?:\s+Voting against were (.*?)\.)?(?:\s|$)", after, re.I)
    if m:
        return [(n, "Y") for n in split_names(re.sub(r"^Senators? ", "", m.group(1)))] + \
               [(n, "N") for n in split_names(re.sub(r"^Senators? ", "", m.group(2) or ""))]
    # Prose: "with Senators A, B, and C voting in the affirmative, and Senator D voting in the negative. Senators E and F
    # voted yea by proxy, for the record only."
    found = False
    # ("Senators voting aye were Peters, ... Senators voting aye by proxy, for the record only, were Carper, ...")
    for m in re.finditer(r"Senators? voting (aye|yea|nay|no|in the affirmative|in the negative)((?:\s+by proxy)?)[^.]*? were ([^.]*)",
                         after):
        code = "Y" if m.group(1).lower() in ("aye", "yea", "in the affirmative") else "N"
        out += [(n + (" (proxy)" if m.group(2).strip() else ""), code) for n in split_names(m.group(3))]
        found = True
    if found:
        return out
    for m in re.finditer(r"(?:Senators?|Chairman|Chair|Ranking Member|with)\s+([^;.]*?)\s+"
                         r"(?:(?:voting|voted|votes|recorded as)\s+(in the affirmative|in the negative|against|yea|nay|aye|no|"
                         r"``Present''|\"Present\"|present)|(in the affirmative|in the negative))"
                         r"((?:\s+by proxy)?)", after):
        names = split_names(re.sub(r"^(?:and\s+)?(?:with\s+)?", "", m.group(1)))
        names = [re.sub(r"^(?:and |with )?(?:Senators?|Chairman|Chair|Ranking Member) ", "", n) for n in names]
        how = (m.group(2) or m.group(3)).lower().strip("`'\"")
        code = "Y" if how in ("in the affirmative", "yea", "aye") else "B" if how == "present" else "N"
        out += [(n + (" (proxy)" if m.group(4).strip() else ""), code) for n in names]
        found = True
    return out if found else None


def reconcile(names, yes, no):
    """Names that add up to the tally, or None. Proxies count in most committees' tallies; in Homeland Security's they're
    "for the record only" and outside it: then each proxy is "A" (it didn't count)."""
    if names is None:
        return None
    if sum(1 for _, c in names if c == "Y") < yes or sum(1 for _, c in names if c == "N") < no:
        # (A comma left out: S. Rept. 119-39's "King, Peters Duckworth, Rosen". Two surnames that aren't one name.)
        split = []
        for n, c in names:
            m = re.fullmatch(r"([A-Z][a-z]+) ([A-Z][a-z]+)", n)
            if m and n.lower() not in ("van hollen", "cortez masto", "blunt rochester", "hyde smith") and \
                    not re.match(r"(?:Ben|Rick|Tim|Ron|Mike|Chris|Jim|Jon)\b", n):
                split += [(m.group(1), c), (m.group(2), c)]
            else:
                split.append((n, c))
        names = split
    rows = [(n, c, bool(PROXY.search(n))) for n, c in names]

    def count(proxies):
        return (sum(1 for _, c, p in rows if c == "Y" and (proxies or not p)),
                sum(1 for _, c, p in rows if c == "N" and (proxies or not p)))
    if count(True) == (yes, no):
        return [(n, c) for n, c, _ in rows]
    if count(False) == (yes, no):
        return [(n, "A" if p and c in "YN" else c) for n, c, p in rows]
    return None


def votes(page):
    """[{"yes", "no", "names": [(printed name, code)] or None, "text": the sentence, "day": "YYYY-MM-DD" or ""}] for each
    roll call on reporting the bill the report prints."""
    raw = page_text(page)
    # A flat copy with an index back into the raw text (for the column tables).
    flat_chars, back = [], []
    prev_space = False
    for i, ch in enumerate(raw):
        if ch.isspace():
            if prev_space:
                continue
            flat_chars.append(" ")
            back.append(i)
            prev_space = True
        else:
            flat_chars.append(ch)
            back.append(i)
            prev_space = False
    flat = "".join(flat_chars)
    out = []
    for m in TALLY.finditer(flat):
        # The sentence the tally is in: from the last full stop before it (not "Mr." or "S.").
        head = flat[max(0, m.start() - 1200):m.start()]
        cut = [x.end() for x in re.finditer(r"(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)(?<!\bS)(?<!\bR)(?<!\bH)(?<!\bNo)(?<!\bSt)\.\s+(?=[A-Z])", head)]
        sent = head[cut[-1]:] if cut else head
        if len(sent) < 40 and len(cut) > 1:  # ("28. MOTION: To favorably report ... VOTE: Passed by roll call vote 22-3")
            sent = head[cut[-2]:]
        tail = flat[m.end():m.end() + 200].split(". ")[0]
        whole = f"{sent}{m.group(0)}{tail}"
        if not re.search(r"report|ordered (?:the bill )?favorably", whole, re.I):
            continue
        if re.search(r"\bamendments?\b[^.]*\b(?:adopted|agreed to|not adopted|rejected|failed|withdrawn)\b|\b(?:adopt|adopted|reject|rejected)\b[^.]*\bamendment",
                     sent, re.I) and not re.search(r"ordered|report", sent.split("amendment")[-1], re.I):
            continue
        if re.search(r"MOTION: To (?!(?:favorably )?report)", sent):
            continue  # (Armed Services' motions to include or strike a provision)
        if re.search(r"\bHouse\b(?! companion)|Representatives?\b|\b\d+(?:st|nd|rd|th) Congress|failed to report|subcommittee (?:ordered|reported|approved|voted|forwarded)", whole, re.I):
            continue
        yes, no = num(m.group(1)), num(m.group(2))
        if yes + no == 0 or yes + no > 30:  # (the largest Senate committee, Appropriations, has 29)
            continue
        after = paragraph_after(flat, m.end())
        raw_after = raw[back[m.end()] if m.end() < len(back) else len(raw):][:6000]
        found = groups(after, raw_after)
        names = reconcile(found, yes, no)
        day = ""
        d = re.search(r"(?<!ending )(?<!ended )\b(January|February|March|April|May|June|July|August|September|October|November|December) "
                      r"(\d{1,2}), (\d{4})", sent + m.group(0) + tail)
        told = ""
        # (The same tally told elsewhere with its day, for a bill with no "Ordered to be reported" line: "On June 13,
        # 2024, the Senate Armed Services Committee voted 22-3 to advance the National Defense Authorization Act ...")
        for t in re.finditer(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) "
                             rf"(\d{{1,2}}), (\d{{4}}),? ([^.]{{0,120}}?)\b{yes}[- ](?:to )?{no}\b(?! percent)", flat):
            if not re.search(r"House|Representative|that Committee", t.group(4)):
                told = datetime.strptime(f"{t.group(1)} {t.group(2)} {t.group(3)}", "%B %d %Y").strftime("%Y-%m-%d")
                break
        if d:
            day = datetime.strptime(f"{d.group(1)} {d.group(2)} {d.group(3)}", "%B %d %Y").strftime("%Y-%m-%d")
        out.append({"yes": yes, "no": no, "names": names, "found": found, "text": whole.strip(), "day": day, "told": told})
    # The same roll call printed twice (a summary line and the "Rollcall votes" section): one.
    seen, uniq = set(), []
    for v in out:
        k = (v["yes"], v["no"])
        if k in seen:
            prev = next(u for u in uniq if (u["yes"], u["no"]) == k)
            if not prev["names"] and v["names"]:
                prev["names"] = v["names"]
            prev["day"] = prev["day"] or v["day"]
            prev["told"] = prev["told"] or v["told"]
            continue
        seen.add(k)
        uniq.append(v)
    # A report is on one bill, reported once: a second tally is another bill's in the background (S. Rept. 119-105: "The
    # Committee ... ordered S. 4753 reported ... The roll call vote on reporting the measure was 15 yeas and 4 nays."),
    # printed without names. Keep the named one, else the last (the "Rollcall votes" section comes after the history).
    named = [v for v in uniq if v["names"]]
    return (named or uniq)[-1:]
