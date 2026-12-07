#!/usr/bin/env python3
"""South Carolina's floor roll calls member by member, from the House and Senate Journals (2026-12-06, the owner's
decision; states/sc/NOTES.md).

Why. The roll calls were read from /votehistory (a list per chamber and a PDF per roll call) until robots.txt began
barring /query, /votehistory and /pdfvotehistory.php (about 2026-12-01; a request to the Legislative Services Agency is
pending: notes/data-requests.md). The Journals print the same roll calls with every member named, and robots.txt
(re-read 2026-12-06: "User-Agent:*" bars /images/, /jpeg/, /gif/, /dashboard/, /sys/, /query, /votehistory and
/pdfvotehistory.php; AhrefsBot and Riddler are barred from everything; no crawl delay) allows them. Roll calls saved from
/votehistory stay and are still built; the Journals fill the rest and everything from now on.

Where. One page a chamber a day: /sess126_2025-2026/hj25/20250212 (House Journal; .htm answers with a redirect to it),
/sess126_2025-2026/sj26/20260429 (Senate). The days (`days()`) are the ones the bills' histories link ("journal":
"/sess126_2025-2026/hj25/20250212.htm#p34", fetch.py's bills.json) and every other day a history has a House or Senate
line (some days are never linked): about 240 a General Assembly; a few prefiling links fall in the year before (sj24 in
the 126th) and answer 404. Pages are 100-500 KB of plain HTML
(ISO-8859-1), served with Last-Modified: journals are corrected after the day (the Senate's of 2026-04-29 was last changed
2026-07-24), so a page is asked for again with If-Modified-Since, less often as it ages (`due()`): 304 costs nothing.
DELAY seconds apart (5; the site sets no crawl delay), with fetch.py's User-Agent, a few minutes a run (`MINUTES`), on
GitHub only. Raw pages are kept gzipped (data/sc/<first year>/journals/<book>/<day>.htm.gz, about 35 KB each) so the
parser can change without reading them again; journals/state.json keeps each page's Last-Modified and when it was read
and checked.

What a roll call looks like.
  House:  <center> Yeas 105; Nays 0</center> / Those who voted in the affirmative are: / <pre>Alexander   Anderson ...
          G. M. Smith ...</pre> / <center><b>Total--105</b></center> / Those who voted in the negative are: / ... /
          "So, the Bill was read the second time and ordered to third reading."
  Senate: The question being the second reading of the Bill. / The "ayes" and "nays" were demanded and taken, resulting
          as follows: / <center><b>Ayes 42; Nays 1</b></center> / AYES / <pre>...</pre> / Total--42 / NAYS / ... /
          ABSTAIN / ... / "There being no further amendments, the Bill, as amended, was read the second time, passed and
          ordered to a third reading."
The bill is the item last taken up: a "<a href="/billsearch.php?billnumbers=3020&session=126...">H. 3020</a> (Word
version) --" paragraph, or one of the other forms in `parse()` (states/sc/NOTES.md lists them). Members are named by surname, with initials where two share it ("G. M.
Smith", "J. L. Johnson", "B. Newton"), in three columns. Members who didn't vote aren't named on the roll call: the
converter counts them from the members sitting that day (`sitting()`), "E" when the day's journal records a leave of
absence for them, else "B" (as the PDFs' NOT VOTING was read). What the vote was on comes from the sentence after the names ("So, the amendment was
tabled.") or the question before them (`motion()`); "own" marks the bill's own votes (second and third readings,
concurrence, conference reports, vetoes), the ones the site shows.

Into data/sc/<first year>/journal_votes.json (`build()`, run after the fetch and by `python3 -m states.sc.journals
build`): {"version", "days": {"hj25/20250212": {"date", "house", "mtime", "leave": [names], "abstain": [[bill, district,
signature]], "rc": [{"n", "bill", "joint", "motion", "own", "tally": {"Y", "N", "B"}, "names": {"Y": [...], "N": [...],
"B": [...]}, "totals": {...}, "q", "so"}]}}}.
`python3 -m states.sc.journals compare 2025` compares every journal roll call with the saved /votehistory ones.
"""
import gzip, html, json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.sc import profile as P

SITE = "https://www.scstatehouse.gov"
DELAY = 5.0  # seconds between the starts of two requests (robots.txt sets no crawl delay)
MINUTES = 12  # a run's share
VERSION = 27  # the parser's: build() parses every saved page again when it changes
TODAY = date.today()
LINK = re.compile(r"/sess(\d+)_(\d{4})-\d{4}/([hs]j\d\d)/(\d{8})(?:\.htm)?(?:#.*)?$")


def session_of(year):
    return (year - 1773) // 2  # 2025 -> 126


def jdir(year):
    return os.path.join(P.DATA, str(year), "journals")


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def days(year, linked_only=False):
    """The journal pages to read: the ones the session's bill histories link ("journal":
    "/sess126_2025-2026/hj25/20250212.htm#p34"), and the day of every House or Senate line in them, linked or not (the
    histories had no link for the House's 2026-03-10, the budget's 62 roll calls, nor 2026-05-19, 08-11 and 08-25: the
    page is there all the same). A day with no session (a prefiling date) answers 404 and is asked again only for a while
    (`due()`). Returns {"hj25/20250212": True when linked}."""
    bills = load(os.path.join(P.DATA, str(year), "bills.json"), {}) or {}
    out = {}
    for b in bills.values():
        for h in b.get("history") or []:
            m = LINK.match(h.get("journal") or "")
            if m and int(m.group(1)) == session_of(year):
                out[f"{m.group(3)}/{m.group(4)}"] = True
            elif not linked_only and h.get("chamber") in ("House", "Senate"):
                d = re.match(r"(\d\d)/(\d\d)/(\d\d)$", h.get("date") or "")
                if d and int(d.group(3)) + 2000 in (year, year + 1):
                    out.setdefault(f"{h['chamber'][0].lower()}j{d.group(3)}/20{d.group(3)}{d.group(1)}{d.group(2)}", False)
    return out if not linked_only else {k: v for k, v in out.items() if v}


def day_of(key):
    d = key.split("/")[1]
    return date(int(d[:4]), int(d[4:6]), int(d[6:]))


def due(rec):
    """Ask for a page again (If-Modified-Since) when the time since the last check is a third of the page's age then
    (a day's journal is corrected in the days and weeks after; 2026-04-29's Senate Journal three months later), at least
    3 days and at most 180."""
    if not rec or not rec.get("checked"):
        return True
    if not rec.get("read"):  # not there (yet): daily for two weeks, then weekly, for two months unless a history links it
        age, since = (TODAY - date.fromisoformat(rec["day"])).days, (TODAY - date.fromisoformat(rec["checked"])).days
        return since >= 1 and (age <= 14 or (since >= 7 and (age <= 60 or rec.get("linked"))))
    checked = date.fromisoformat(rec["checked"])
    age = (checked - date.fromisoformat(rec["day"])).days
    return (TODAY - checked).days >= min(180, max(3, age // 3))


def get(F, path, since):
    """GET SITE + path with If-Modified-Since: (status, body bytes, Last-Modified). Paced with fetch.py's LAST; a refusal
    raises fetch.py's Refused (stops the run)."""
    for attempt in range(3):
        if F.out_of_time():
            return None, None, None
        wait = F.LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        F.LAST[0] = time.time()
        F.STATS["requests"] += 1
        F.STATS["journal requests"] += 1
        headers = {"User-Agent": F.AGENT, "Accept-Encoding": "gzip"}
        if since:
            headers["If-Modified-Since"] = since
        try:
            with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=headers), timeout=90) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                if b"challenge-platform" in body[:20000] or b"Just a moment..." in body[:3000]:
                    raise F.Refused(f"journal {path}: a challenge page")
                return r.status, body, r.headers.get("Last-Modified")
        except F.Refused:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return 304, None, since
            if e.code in (401, 403, 429):
                raise F.Refused(f"journal {path}: HTTP {e.code}")
            if e.code == 404:
                return 404, None, None
            F.FAILS[f"journal HTTP {e.code}"] += 1
        except Exception as e:  # noqa: BLE001
            F.FAILS[f"journal {type(e).__name__}"] += 1
        time.sleep(5 * (attempt + 1))
    return None, None, None


def fetch(year, F, minutes=MINUTES):
    """New journal days first (newest first), then pages due a check. Returns the number of pages read or checked."""
    d = jdir(year)
    st_path = os.path.join(d, "state.json")
    st = load(st_path, {}) or {}
    linked = days(year)
    want = sorted(linked)
    for k, v in linked.items():
        if v and k in st:
            st[k]["linked"] = True
    new = [k for k in reversed(want) if k not in st or not st[k].get("read")]
    old = sorted((k for k in want if k in st and st[k].get("read") and due(st[k])), key=lambda k: st[k]["checked"])
    queue = [k for k in new if due(st.get(k))] + old
    stop = time.time() + minutes * 60
    n = Counter()
    session = session_of(year)
    for k in queue:
        if time.time() > stop or F.out_of_time():
            break
        rec = st.setdefault(k, {"day": day_of(k).isoformat(), "linked": linked[k]})
        status, body, lm = get(F, f"/sess{session}_{year}-{year + 1}/{k}", rec.get("lm"))
        if status is None:
            n["failed"] += 1
            continue
        rec["checked"] = TODAY.isoformat()
        if status == 304:
            n["unchanged"] += 1
        elif status == 404:
            n["not posted"] += 1
        elif body and b"Journal" in body[:3000]:
            path = os.path.join(d, k + ".htm.gz")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            changed = not os.path.exists(path) or gzip.open(path).read() != body
            if changed:
                with gzip.open(path + ".tmp", "wb") as f:
                    f.write(body)
                os.replace(path + ".tmp", path)
            n["new" if not rec.get("read") else ("changed" if changed else "same")] += 1
            rec["read"] = TODAY.isoformat()
            rec["lm"] = lm
        else:
            n["unexpected page"] += 1
        if sum(n.values()) % 20 == 0:
            save(st, st_path)
    save(st, st_path)
    left = len(queue) - sum(n.values())
    print(f"{year} journals: {len(want)} days in the histories ({sum(linked.values())} linked); {dict(n) or 'nothing due'}" + (f"; {left} left for later runs" if left > 0 else ""),
          flush=True)
    return sum(n.values())


# ---- parsing ----------------------------------------------------------------------------------------------------------

# The item taken up: a paragraph that opens with the bill's link and goes on to its sponsors ("H. 4025 (Word version) --
# Ways and Means Committee: A BILL ..."; an Act "(R. 38, S. 367 (Word version)) -- Senator Campsen: AN ACT ..."; the
# Senate's budget without the dashes). A link inside other text (a budget proviso's "(S. 367)", a member's statement
# "I inadvertently voted on H. 4300 ...") isn't one.
BILL = re.compile(r'\s*(?:\(R\. ?\d+, )?<a href="/billsearch(?:\.php)?\?billnumbers=(\d+)&(?:amp;)?session=(\d+)[^"]*">\s*'
                  r'([HS])\.\s*\d+\s*</a>\s*\(<a [^>]*>Word</a> version\)', re.I)
# The House's heading over each item, which is all the budget has ("H. 4300--GENERAL APPROPRIATION BILL"; "R. 276, H.
# 5126--ORDERED PRINTED IN THE JOURNAL").
BILL_TEXT = re.compile(r"\(?(?:R\.? ?\d+,\s*)?([HS])\s*\.?\s*(\d+)\s*\(\s*Word\s+version\s*\)\)?\s*--")
HEAD = re.compile(r"(?:R\. ?\d+, )?([HS])\. ?(\d+)\s*--")
SPONSORS = re.compile(r"(?:R\. ?\d+, )?[HS]\. ?\d+\s*--\s*(?:Reps?\.|Senators?|[A-Z][\w ,&]+Committee)")
TALLY = re.compile(r"^(Yeas|Ayes) (\d+); Nays (\d+)(?:; Abstain (\d+))?(?:; Present (\d+))?$")
TOTAL = re.compile(r"^Total--?(\d+)$")
LABEL = {"those who voted in the affirmative are:": "Y", "those who voted in the negative are:": "N", "ayes": "Y",
         "nays": "N", "abstain": "B", "those who abstained are:": "B", "those who voted present are:": "B",
         "present": "B", "yeas": "Y"}


def plain(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(t).replace("\xa0", " ")).strip()


def names_in(pre):
    """A <pre> block's names, three columns: split at two or more spaces."""
    out = []
    for line in html.unescape(re.sub(r"<[^>]+>", "", pre)).replace("\xa0", " ").split("\n"):
        out += [x.strip() for x in re.split(r"\s{2,}", line.strip()) if x.strip()]
    return out


# What a vote was on, from the sentence after the names ("So, ...") or the question before them. The bill's own votes:
# (Checked in order: the first pattern found names the motion.)
MOTIONS = [("Free Conference Powers", False, r"free conference powers"), ("Reconsider", False, r"reconsider"),
           ("Override Veto", True, r"\bveto"),
           ("Conference Report", True, r"report of (?:the )?committee of (?:free )?conference|conference (?:committee )?report"),
           # (not "Concurrent Resolution"; the House "refused to agree to the Senate Amendments")
           ("Concur", True, r"\b(?:non-?)?concur(?!rent)|agree to the (?:senate|house) amendments|"
                            r"(?:senate|house) amendments were agreed"),
           ("Amendment", False, r"amendment|\bproviso"), ("Table", False, r"\btabl"),
           ("Rejected", True, r"\b(?:bill|joint resolution) was rejected"),
           ("2nd Reading", True, r"read (?:the )?second time|second reading"),
           ("3rd Reading", True, r"read (?:the )?third time|third reading"),
           ("Passage", True, r"\bpassage\b|\bwas passed\b|\bwere passed\b"),
           ("Commit", False, r"\b(?:re)?commit(?:s|ted)?\b"), ("Adjourn", False, r"adjourn"), ("Continue", False, r"continued|\bcontinue\b"),
           ("Special Order", False, r"special order"), ("Cloture", False, r"cloture"),
           ("Point of Order", False, r"point of order"), ("Previous Question", False, r"previous question"),
           ("Interrupt", False, r"interrupt"), ("Carry Over", False, r"carried over|carry over"),
           ("Recall", False, r"recall"), ("Rule", False, r"\brule\b"), ("Election", False, r"elected|election"),
           ("Adopt", False, r"adopted|adoption")]


def classify(text):
    t = (text or "").lower()
    # (not the motion: "There being no further amendments, the Bill, as amended, was read the second time")
    t = re.sub(r"there being no further amendments,?|,? as amended,?|\bamended,? read\b|\bwith (?:an )?amendments?\b", " ", t)
    return next(((lab, own) for lab, own, pat in MOTIONS if re.search(pat, t)), None)


def motion(so, q):
    """(label, own) from the question before the names (`q`: "The question being the second reading of the Bill.",
    "Rep. X moved to table the amendment.") and the result after them (`so`: "So, the Bill was read the second time
    ..."): a question that isn't the bill's own decides; else the result (more exact: "passage" -> second reading)."""
    if re.search(r"which (?:was|were) (?:not )?(?:agreed to|adopted|rejected)", q or ""):
        q = ""  # (a motion already settled by voice: "Rep. JOHNSON moved to table the amendment, which was agreed to.")
    kq, ks = classify(q), classify(so)
    if kq and kq[0] == "Amendment" and ks and ks[0] == "Concur":
        return ks  # (the Senate on the House's amendments: "the question then was the adoption of the amendment" ...
        # "The Senate nonconcurred in the House amendments")
    if kq and not kq[1]:
        return kq
    if kq and ks and ks[1]:
        return ks
    return kq or ks or ("Other", False)


def leaves(t):
    """Who a paragraph grants a leave of absence: the House's "The SPEAKER granted Rep. B. J. COX a leave of absence
    for the day" ("granted Rep. Bowers", "Reps. X and Y"), the Senate's "On motion of Senator RICE, at 1:58 P.M.,
    Senator REICHENBACH was granted a leave of absence for the balance of the day" (not the mover)."""
    out = []
    for m in re.finditer(r"granted (?:Reps?\.|Representatives?)\s+(.+?)\s+(?:a )?(?:temporary )?leaves? of absence", t):
        out.append(m.group(1))
    for m in re.finditer(r"Senators?\s+([A-Z][^:;]*?)\s+(?:was|were)\s+granted (?:a )?(?:temporary )?leaves? of absence", t):
        out.append(re.split(r",\s+(?:Senators?\s+)?(?=[A-Z][A-Za-z.'\- ]+$)|^.*\bSenators?\s+", m.group(1))[-1]
                   if re.search(r"\bSenators?\s", m.group(1)) else m.group(1))
    names = []
    for x in out:
        names += [n.strip() for n in re.split(r",\s*(?:and\s+)?|\s+and\s+", x) if n.strip()]
    return [n for n in names if len(n) < 40]


def parse(page):
    """A journal page's roll calls and leaves of absence."""
    page = re.sub(r"<a name=\"?p\d+\"?>\s*<p>\s*</a>", "<p>", page, flags=re.I)  # (the printed page's anchors)
    # (a <center> holding two lines: "Ayes 44; Nays 0<br>AYES", "Total--17<br>NAYS", "NAYS<br>Total--0")
    page = re.sub(r"<center>(.*?)</center>", lambda m: "<center>" + re.sub(r"<br\s*/?>", "</center><p><center>", m.group(1),
                                                                        flags=re.I) + "</center>", page, flags=re.S | re.I)
    page = re.sub(r"(</center>|</pre>)", r"\1<p>", page, flags=re.I)
    page = re.sub(r"(Total--\d+)\s*<br>\s*", r"\1<p>", page, flags=re.I)  # ("<center><b>Total--17<br>NAYS</b></center>")
    page = re.sub(r"<br>\s*(Total--\d+)", r"<p>\1", page, flags=re.I)  # ("<center><b>NAYS<br>Total--0</b></center>")
    paras = re.split(r"<p>|<P>", page)
    rcs, leave = [], []
    bill, ctx = None, []  # the item taken up, and the paragraphs since it (or since the last roll call)
    cur = group = None
    after = None  # the roll call still waiting for its result sentence
    in_pre = False
    in_joint = False  # in a Joint Assembly (both houses electing judges, trustees ...)
    abst, letter = [], None  # members' letters "ABSTENTION FROM VOTING" (S.C. Code 8-13-700): [bill, district, name]
    for raw in paras:
        t = plain(raw)
        if t == "ABSTENTION FROM VOTING":
            letter = {"bill": None}
            continue
        if letter is not None:
            lk = re.search(r'billnumbers=(\d+)&(?:amp;)?session=\d+[^"]*">\s*([HS])\.', raw)
            if lk and not letter["bill"]:
                letter["bill"] = f"{lk.group(2)}{int(lk.group(1))}"
            dist = re.search(r"(?:House|Senate) District (?:Number |No\.? )?(\d+)", t)
            if dist:
                who = [plain(x) for x in re.split(r"<br\s*/?>", raw, flags=re.I)]
                who = [x for x in who if x and not re.match(r"Sincerely|(?:House|Senate) District", x)]
                abst.append([letter["bill"], int(dist.group(1)), who[-1] if who else ""])
                letter = None
            elif re.fullmatch(r"[A-Z0-9 .,'&;:()\-]{4,}", t) and not t.startswith("COLUMBIA"):  # the next heading: no signature
                letter = None
            else:
                continue
        m = BILL.match(raw)
        if m and not cur:
            bill, ctx, after = f"{m.group(3).upper()}{int(m.group(1))}", [], None
            continue
        m = BILL_TEXT.match(t)  # (the Senate's veto items: "(R112, H.4902 (Word version)) -- Reps. Hiott ...")
        if m and not cur:
            bill, ctx, after = f"{m.group(1)}{int(m.group(2))}", [], None
            continue
        # (or, in the Senate, an item without a link: "H. &nbsp; 3309--Reps. G.M. Smith, Gatch ...: A BILL ...")
        m = HEAD.match(t) if "<center" in raw.lower() or SPONSORS.match(t) else None
        if m and not cur:
            bill, ctx, after = f"{m.group(1)}{int(m.group(2))}", [], None
            continue
        # A Senate amendment names its bill in its document name ("proposed the following amendment
        # (5100R024.JG.SS.DOCX)", "(SR-3309.CEM0012S)"): the Senate's budget debate goes back to H. 5100 after a
        # concurrent resolution with no new heading (2024-04-24). (Not the House's "Amendment No. 1 to H. 4609": the
        # House Journal of 2024-03-26 prints that under H. 5023, a slip; the House heads every item.)
        m = None if cur else re.search(r"\bamendment\s+\((?:[A-Z]{2,3}-)?(\d{1,4})(?:[A-Z]\d{3})?\.", t, re.I)
        if m:
            n = int(m.group(1))
            bill = f"{'H' if n >= 3001 else 'S'}{n}"
        # A veto taken up names its bill only in words: "the veto of the Governor regarding S. 238 be taken up", the
        # governor's letter "vetoing and returning without my approval R-127, S. 238".
        m = None if cur else re.search(r"\bveto(?:ing| of the governor)\b[^.]{0,120}?\b([HS])\. ?(\d{1,4})\b", t, re.I)
        if m and not re.search(r"informs your Honorable Body", t):
            bill = f"{m.group(1)}{int(m.group(2))}"
        if not cur and re.search(r"called the Joint Assembly to order|Joint Assembly (?:would )?proceed(?:ed)? to|"
                                 r"named (?:Senators|Representatives) voted", t):
            in_joint = True
        elif in_joint and re.search(r"having been accomplished|declared (?:it|the Joint Assembly) adjourned|"
                                    r"returned to its Chamber|called to order by the (?:SPEAKER|PRESIDENT)", t):
            in_joint = False
        if re.search(r"leave of absence", t, re.I) and not cur:
            leave += leaves(t)
        tm = TALLY.match(t)
        if tm:
            # A Joint Assembly's election (both houses voting, in each journal): not a bill's vote.
            joint = in_joint or any(re.search(r"Joint Assembly|named (?:Senators|Representatives) voted", c) for c in ctx[-3:])
            q = next((c for c in reversed(ctx[-3:]) if re.search(r"question|moved|motion", c, re.I)), "")
            # (its last sentence that says so: "So, the amendment was tabled. The question recurred to the passage ...")
            q = next((x for x in reversed(re.split(r"(?<=\.)\s+", q)) if re.search(r"question|moved|motion", x, re.I)), q)
            cur = {"n": len(rcs), "bill": None if joint else bill, "joint": joint, "tally": {"Y": int(tm.group(2)), "N": int(tm.group(3)),
                                                          "B": int(tm.group(4) or 0) + int(tm.group(5) or 0)},
                   "names": {}, "totals": {}, "q": q[:300], "so": ""}
            rcs.append(cur)
            group, ctx, after = None, [], None
            continue
        if cur is not None:
            lab = LABEL.get(t.lower())
            if lab:
                group = lab
                cur["names"].setdefault(lab, [])
                # (names may sit in the same paragraph, after the label)
                for pre in re.findall(r"<pre>(.*?)</pre>", raw, re.S | re.I):
                    cur["names"][lab] += names_in(pre)
                continue
            if group and in_pre and "<pre" not in raw.lower():  # (a <pre> with a <p> in each row: 2026-08-25's House)
                cur["names"][group] += names_in(raw.split("</pre>")[0].split("</PRE>")[0])
                in_pre = not re.search(r"</pre>", raw, re.I)
                continue
            if group and "<pre" in raw.lower():
                for pre in re.findall(r"<pre>(.*?)(?:</pre>|$)", raw, re.S | re.I):
                    cur["names"][group] += names_in(pre)
                in_pre = bool(re.search(r"<pre>(?:(?!</pre>).)*$", raw, re.S | re.I))
                tot = TOTAL.match(plain(re.sub(r"<pre>.*?</pre>", "", raw, flags=re.S | re.I)))
                if tot:
                    cur["totals"][group] = int(tot.group(1))
                continue
            tot = TOTAL.match(t)
            if tot and group:
                cur["totals"][group] = int(tot.group(1))
                continue
            if not t:
                continue
            # Names not in a <pre>, and sometimes with no label ("Bright &nbsp; Fernandez" after the ayes' total: the
            # nays of H. 5127, Senate, 2026-04-23): the group after the last one totaled.
            if re.fullmatch(r"(?:[A-Z][\w.'\-]*,?\s*)+", t) and not TALLY.match(t) and not t.isupper() \
                    and ("&nbsp;" in raw or len(t.split()) == 1):
                if group is None or group in cur["totals"]:
                    group = {"Y": "N", "N": "B"}.get(group, "Y") if group else "Y"
                cur["names"].setdefault(group, [])
                cur["names"][group] += [x.strip() for x in re.split(r"&nbsp;|<br\s*/?>|\s{2,}", raw) if plain(x)]
                cur["names"][group] = [plain(x) for x in cur["names"][group]]
                continue
            after, cur, group = rcs[-1], None, None
        if after is not None and t and not after["so"]:
            if not re.fullmatch(r"[A-Z0-9 .,'&;:()\-]+", t) or len(t) > 80:  # not a heading
                after["so"] = t[:300]
                after = None
        if t:
            ctx.append(t)
            ctx = ctx[-6:]
    for r in rcs:
        r["motion"], r["own"] = ("Election", False) if r["joint"] else motion(r["so"], r["q"])
    return {"rc": rcs, "leave": sorted(set(leave)), "abstain": abst}


def build(year, quiet=False):
    """Parse every saved page whose copy changed (all of them when VERSION changes) into journal_votes.json."""
    d = jdir(year)
    out_path = os.path.join(P.DATA, str(year), "journal_votes.json")
    out = load(out_path, {}) or {}
    if out.get("version") != VERSION:
        out = {"version": VERSION, "days": {}}
    st = load(os.path.join(d, "state.json"), {}) or {}
    n = 0
    for k, rec in sorted(st.items()):
        path = os.path.join(d, k + ".htm.gz")
        if not rec.get("read") or not os.path.exists(path):
            continue
        mtime = int(os.path.getmtime(path))
        if out["days"].get(k, {}).get("mtime") == mtime:
            continue
        page = gzip.open(path).read().decode("latin-1")
        got = parse(page)
        out["days"][k] = {"date": day_of(k).isoformat(), "house": "H" if k.startswith("h") else "S", "mtime": mtime, **got}
        n += 1
    if n or not os.path.exists(out_path):
        save(out, out_path)
    if not quiet:
        rc = sum(len(v["rc"]) for v in out["days"].values())
        print(f"{year} journals: {len(out['days'])} days parsed ({n} now), {rc} roll calls", flush=True)
    return out


PDF_GROUP = {"YEAS": "Y", "AYES": "Y", "NAYS": "N", "ABSTAIN": "B", "PRESENT": "B", "EXCUSED ABSENCE": "E",
             "NOT VOTING": "B"}  # (as convert.py's floor_votes() reads them)


# Where a journal roll call and the same one saved from /votehistory differ, member by member (`compare()`, checked
# 2026-12-06 on 2023-26; states/sc/NOTES.md):
# - Who didn't vote, and why, is told differently. The journals name only yeas, nays and (in the Senate) abstentions;
#   the rest are the members sitting that day, "E" when the journal records a leave of absence, else "B". The PDFs had
#   "EXCUSED ABSENCE" for Senate absences the journal never mentions (Larry Grooms on 2026-04-23, 114 roll calls), the
#   House's ABSTAIN and NOT VOTING for members present, and the Senate's PDFs left out members present who didn't vote
#   (Tom Fernandez, 86 roll calls of 2025-26). Any difference between "E", "B" and not listed is this.
# - KNOWN: roll calls whose yeas or nays name different members: the House Journal of 2024-04-09, 04-10 and 04-16
#   prints a blank in place of Tiffany Spann-Wilder, sworn in on April 9 (its yeas one name short of the tally), and
#   two Senate conference reports name different senators as not voting (S. 399 of 2023, S. 688 of 2026).
KNOWN = {2023: {24392, 24393, 24394, 24395, 24396, 24397, 24398, 24399, 24400, 24401, 24402, 24403, 24405, 24406, 24409,
                24410, 24411, 23230},
         2025: {27873}}
# Journal roll calls whose names don't add up to the tally, the journal's own (the blanks above).
SHORT_OK = {"hj24/20240409", "hj24/20240410", "hj24/20240416"}
# Saved roll calls the journals don't give back (`compare()`'s "unmatched", 2026-12-06): 14 of 4,207. The journal
# puts the vote under another bill (the House's S. 408 of 2024-05-01 and H. 4559 of 2024-03-27, debated after
# another item with no new heading; Senate roll calls taken on bills read together, S. 1021 / S. 859 ...), prints
# another tally (S. 581 of 2023: 35-5, the PDF 36-5; H. 4624's cloture: 23-16 against 26-13), or has no such roll call
# (H. 4247 of 2025-05-07).
UNMATCHED_OK = {2023: {24291, 24292, 24675, 24676, 24677, 22626, 23879, 24150, 24707},
                2025: {25108, 26134, 26231, 26726, 27565}}
NOT_VOTING = (None, "E", "B")


def explained(year, x):
    """A difference `compare()` lists that is explained above."""
    return x[1] in KNOWN.get(year, ()) or (not x[4] and all(a in NOT_VOTING and b in NOT_VOTING for _, a, b in x[5]))


def compare(year):
    """Every roll call saved from /votehistory (list entry and PDF) beside the journal's of the same day, house and
    tally (and bill, when the list names one), in order. Returns {"saved", "matched", "same", "unmatched": [...],
    "differ": [...], "motion": Counter, "excused": [agree, total]}: "same" when every member's yea, nay, abstain or
    not voting agrees ("A": the PDF's excused absence and not voting, the journal's members sitting and not named)."""
    from states.sc import convert as C
    days_ = C.journal(year)
    by_page = {}
    for h in "HS":
        for e in load(os.path.join(P.DATA, str(year), f"votes_{h}.json"), []) or []:
            m = re.match(r"(\d\d)/(\d\d)/(\d{4})", e.get("time") or "")
            if not m:
                continue
            k = f"{h.lower()}j{m.group(3)[2:]}/{m.group(3)}{m.group(1)}{m.group(2)}"
            by_page.setdefault(k, []).append(e)
    res = {"saved": 0, "matched": 0, "same": 0, "unmatched": [], "differ": [], "motion": Counter(),
           "excused": [0, 0], "no_page": 0, "journal_only": 0}
    from states.sc.convert import BILL_MOTION
    used = set()
    book = sorted(days_)
    for k, entries in sorted(by_page.items()):
        entries.sort(key=lambda e: e["key"])
        # The PDF's time is the calendar day; a sitting past midnight is the day before's journal (the House's
        # 2023-05-16 on the heartbeat bill, S. 474: 92 roll calls timed 05/17).
        before = [x for x in book if x[:4] == k[:4] and x < k][-1:]
        pages = [x for x in [k] + before if x in days_]
        for e in entries:
            r = C.roll(year, e["key"])
            if not r or not r.get("groups"):
                continue
            res["saved"] += 1
            if not pages:
                res["no_page"] += 1
                res["unmatched"].append((k, e["key"], e.get("bill"), e["motion"], "no journal page"))
                continue
            c = e["counts"]
            fit = [(x, i) for x in pages for i, rc in enumerate(days_[x]["rc"]) if (x, i) not in used
                   and rc["tally"]["Y"] == c["yeas"] and rc["tally"]["N"] == c["nays"]
                   and (not e.get("bill") or rc["bill"] == e["bill"])]
            # (two roll calls of one day and tally, an amendment's and the bill's: the one whose kind agrees first)
            own = bool(BILL_MOTION.match(C.text(e["motion"])))
            fit.sort(key=lambda xi: days_[xi[0]]["rc"][xi[1]]["own"] != own or (not e.get("bill") and bool(days_[xi[0]]["rc"][xi[1]]["bill"])))
            # (a budget's sections, many 42-1 in a day: the one naming the same yeas and nays)
            if len(fit) > 1:
                yn = {C.roll_code(year, k[0].upper(), n): PDF_GROUP.get(g) for g, _, names in r["groups"]
                      if g in ("YEAS", "AYES", "NAYS") for n in names}
                fit.sort(key=lambda xi: sum(1 for cd, g in C.journal_votes(year, days_[xi[0]], days_[xi[0]]["rc"][xi[1]])[0].items()
                                            if g in "YN" and yn.get(cd) != g))
            if not fit and k not in days_:  # (its day not read yet: only the day before's was there to try)
                res["no_page"] += 1
                res["unmatched"].append((k, e["key"], e.get("bill"), e["motion"], "no journal page"))
                continue
            if not fit:
                res["unmatched"].append((k, e["key"], e.get("bill"), e["motion"], f"{c['yeas']}-{c['nays']}",
                                         [(rc["bill"], rc["tally"]["Y"], rc["tally"]["N"]) for i, rc
                                          in enumerate(days_[k]["rc"]) if (k, i) not in used] if k in days_ else []))
                continue
            x, i = fit[0]
            used.add((x, i))
            pg, rc = days_[x], days_[x]["rc"][i]
            res["matched"] += 1
            res["motion"][(bool(BILL_MOTION.match(C.text(e["motion"]))), rc["own"])] += 1
            h = pg["house"]
            pdf = {}
            for g, _, names in r["groups"]:
                for n in names:
                    code = C.roll_code(year, h, n)
                    pdf[code or f"?{n}"] = PDF_GROUP.get(g, g)
            how, loose = C.journal_votes(year, pg, rc)
            exc = {C.roll_code(year, h, n) for g, _, names in r["groups"] if g == "EXCUSED ABSENCE" for n in names}
            jx = {cd for cd, g in how.items() if g == "E"}
            res["excused"][0] += len(exc & jx)
            res["excused"][1] += len(exc | jx)
            jn = how
            diff = sorted((cd, pdf.get(cd), jn.get(cd)) for cd in set(pdf) | set(jn) if pdf.get(cd) != jn.get(cd))
            if not diff and not loose:
                res["same"] += 1
            else:
                res["differ"].append((x, e["key"], e.get("bill"), e["motion"], loose, diff))
    res["journal_only"] = sum(len(pg["rc"]) for pg in days_.values()) - len(used)
    return res


def run(found, F):
    """fetch.py's end: the newest two General Assemblies' journals, newest first; never holds the run."""
    for session in found[:2]:
        year = 2 * session + 1773
        if F.out_of_time():
            break
        try:
            minutes = float(os.environ.get("SC_JOURNAL_MINUTES") or (40 if os.environ.get("BRANCH_RUN") else MINUTES))
            fetch(year, F, minutes=minutes if session == found[0] else minutes / 2)
        except F.Refused:
            raise
        except Exception as e:  # noqa: BLE001
            print(f"{year} journals: failed ({type(e).__name__}: {e})", flush=True)
        try:
            build(year)
        except Exception as e:  # noqa: BLE001
            print(f"{year} journals: parsing failed ({type(e).__name__}: {e})", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "build":
        build(int(sys.argv[2]))
    elif len(sys.argv) > 2 and sys.argv[1] == "compare":
        res = compare(int(sys.argv[2]))
        print({k: v for k, v in res.items() if k not in ("unmatched", "differ")})
        for x in res["unmatched"]:
            print("  not in the journal:", x)
        for x in res["differ"]:
            print("  differ:", x[:4], x[4], x[5][:8], len(x[5]))
    else:
        print(__doc__.split("\n\n")[0])
