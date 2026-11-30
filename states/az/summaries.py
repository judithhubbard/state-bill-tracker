"""Arizona's House bill summaries and Senate fact sheets, read into "What it does" for bills that never passed (the owner's
decision 2026-11-30; states/az/NOTES.md, "Bill summaries"). The yearly Summary of Legislation (books.py) covers only
measures that passed the Legislature, about a quarter of the bills.

Both research staffs write a short document on a bill each time a committee or the floor takes it up: the House's
"bill summary" (www.azleg.gov/legtext/57leg/2R/summary/H.HB2375_031826_HOUSEENGROSSED.DOCX.htm: Overview, History,
Provisions) and the Senate's "fact sheet" (.../summary/S.1829JUDE_ASPASSEDCOW.DOCX.htm: Purpose, Background, Provisions,
amendments, the votes). robots.txt allows /legtext/ (Crawl-delay: 120), but its folder listing answers 403 and
/DocumentsForBill.asp is disallowed, so the file names come from Open States' records, whose "documents" list them
("HOUSE SUMMARY: 02/21/2024 House Engrossed", "SENATE FACT SHEET: 02/05/2024 GOV As Passed COW"):
- 2023 and 2024 from Open States' bulk files (BULK, the same files states/openstates_bulk.py reads; no API request);
- 2025 on from the Open States API (v3 /bills with include=documents, 20 bills a request, about 100 requests a session),
  called from states/az/fetch.py after its own requests, at most DAILY_MAX a day (the free tier's 250 are shared with
  Arizona's bill updates, Hawaii and Iowa). A first pass resumes from its page; then the current year's session asks only
  for bills updated since (once a day). apps.azleg.gov isn't used for documents (outside the webmaster's terms).
  The index: data/az/<year>/summary_docs.json, {"bills": {"HB2001": [[note, url], ...]}, "complete", "page", "since"}.

azleg.py's `summaries_step()` (last in its run, after the agendas and everything else, at the crawl delay) reads, per bill
without a Summary of Legislation entry, the latest document (`pick()`: the note's date, then the later version), the
current session first, the bills that went furthest first, the newest first, into data/az/azleg/summaries/<year>/<HB2001>.json
({"url", "note", "lines": the document's paragraphs as text, "read"}); again only when the picked link changes. A 404 is
kept in summaries_missing.json and the next document is picked. `what()` keeps the summary's own account of what the bill
does: the House's Overview or the Senate's Purpose, then each of the Provisions (sub-items joined to theirs), without the
history/background, fiscal notes, amendments, votes and the staff's initials; "Makes technical (and conforming) changes."
and the general effective date are left out.
"""
import glob, html, io, json, os, re, time, zipfile
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(ROOT, "data", "az")
SAVED = os.path.join(DATA, "azleg", "summaries")
MISSING = os.path.join(DATA, "azleg", "summaries_missing.json")
QUOTA = os.path.join(DATA, "openstates_docs_quota.json")
DAILY_MAX = int(os.environ.get("OPENSTATES_AZ_DOCS_DAILY") or 50)
# Years whose sessions Open States' bulk files hold whole (finished sessions): their documents cost no API request.
BULK = {2023: "AZ_56th-1st-regular_json_6rYfqrtJ5NJPNXevQf1EVI.zip", 2024: "AZ_56th-2nd-regular_json_1Ilk8v2cnJlUKLLsvlVw9V.zip"}
KEEP = re.compile(r"(HB|SB|HCR|SCR) ?\d+$")
NOTE = re.compile(r"(HOUSE SUMMARY|SENATE FACT SHEET):\s*(\d\d)/(\d\d)/(\d{4})\s*(.*)$")
LABEL = {"H": "House Majority Research Staff's bill summary", "S": "Senate Research Staff's fact sheet"}
MONTHS = "January February March April May June July August September October November December".split()


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def docs_of(documents):
    """An Open States record's documents -> [[note, url], ...]: the House summaries and Senate fact sheets on
    www.azleg.gov/legtext/, the HTML link preferred."""
    out = []
    for d in documents or []:
        note = re.sub(r"\s+", " ", d.get("note") or "").strip()
        if not NOTE.match(note):
            continue
        links = [x.get("url") or "" for x in d.get("links") or []]
        links = [u for u in links if re.match(r"https?://www\.azleg\.gov/legtext/", u)]
        url = next((u for u in links if u.lower().endswith((".htm", ".html"))), links[0] if links else "")
        if url and [note, url] not in out:
            out.append([note, url])
    return out


def index_path(year):
    return os.path.join(DATA, str(year), "summary_docs.json")


def bulk_index(fetch_zip):
    """The bulk years' documents, once per file (fetch_zip: openstates_bulk.fetch). A failure is tried again next run."""
    for year, name in BULK.items():
        path = index_path(year)
        if _load(path, {}).get("bulk") == name:
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(fetch_zip(name)))
            bills = json.loads(z.read(next(n for n in z.namelist() if n.endswith("_bills.json"))))
        except Exception as e:
            print(f"az summaries: {name} unreadable ({type(e).__name__}: {e}); tried again next run", flush=True)
            continue
        out = {b["identifier"].replace(" ", ""): docs_of(b.get("documents")) for b in bills if KEEP.match(b.get("identifier") or "")}
        _save({"bulk": name, "complete": True, "bills": out}, path)
        print(f"az summaries: {year}: {sum(1 for v in out.values() if v)} of {len(out)} bills have summaries ({name})", flush=True)


class Stop(Exception):
    pass


def used_today():
    q = _load(QUOTA, {})
    return q.get("used", 0) if q.get("day") == date.today().isoformat() else 0


def count():
    _save({"day": date.today().isoformat(), "used": used_today() + 1}, QUOTA)


def api_index(get, sessions):
    """The API years' documents (get: fetch.py's get(), which waits 6 seconds and raises QuotaUsed at the daily limit;
    sessions: {year: Open States session id}). The current session first. Stops at DAILY_MAX requests a day."""
    today = date.today()
    for year, sid in sorted(sessions.items(), reverse=True):
        if year in BULK or (year > today.year and not os.path.isdir(os.path.join(DATA, str(year), "bills"))):
            continue
        path = index_path(year)
        st = _load(path, {})
        st.setdefault("bills", {})
        if st.get("complete") and (year < today.year or st.get("checked") == today.isoformat()):
            continue  # (a finished session's documents don't change; the current one is asked once a day)
        params = {"jurisdiction": "az", "session": sid, "per_page": 20, "sort": "updated_asc", "include": "documents"}
        started = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
        if st.get("complete") and st.get("since"):
            params["updated_since"] = (datetime.fromisoformat(st["since"]) - timedelta(hours=6)).isoformat(timespec="seconds")
        page = 1 if st.get("complete") else st.get("page", 1)
        got = 0
        while True:
            if used_today() >= DAILY_MAX:
                _save(st, path)
                raise Stop(f"the daily share for summaries' file names ({DAILY_MAX} requests)")
            count()
            d = get("/bills", dict(params, page=page))
            if d is None:
                break
            for b in d.get("results") or []:
                if KEEP.match(b.get("identifier") or ""):
                    st["bills"][b["identifier"].replace(" ", "")] = docs_of(b.get("documents"))
                    got += 1
            if page >= (d.get("pagination") or {}).get("max_page", 1):
                st.update(complete=True, since=st.pop("first_started", None) or started, page=1, checked=today.isoformat())
                _save(st, path)
                break
            if not st.get("complete"):
                st.setdefault("first_started", started)
                st["page"] = page + 1
            _save(st, path)
            page += 1
        print(f"az summaries: {year}: {got} bills' documents listed" + ("" if st.get("complete") else f", page {st.get('page')} next"), flush=True)


# The versions, latest last: a committee's, the floor's, a house's engrossed bill, the bill sent on or decided.
def rank(note):
    v = NOTE.match(note)[5].lower().replace("_", " ")
    if re.search(r"transmitted|signed|vetoed|enacted|chaptered|as passed (?:house|senate)|final", v):
        return 4
    if re.search(r"engrossed", v):
        return 3
    if re.search(r"cow|caucus", v):
        return 2
    if re.search(r"as passed committee", v):
        return 1
    return 0


def day(note):
    m = NOTE.match(note)
    return f"{m[4]}-{m[2]}-{m[3]}"


def pick(docs, missing=()):
    """The latest of a bill's documents: the note's date, then the later version; links that answered 404 left out."""
    docs = [d for d in docs if d[1] not in missing]
    return max(docs, key=lambda d: (day(d[0]), rank(d[0]), d[0].startswith("SENATE"))) if docs else None


def saved_path(year, num):
    return os.path.join(SAVED, str(year), f"{num}.json")


def todo(skip):
    """[(year, num, note, url)] to read, in order: the current session first, the bills that went furthest (their latest
    document's version), the newest. skip: {year: bill numbers with a Summary of Legislation entry}."""
    missing = _load(MISSING, {})
    out = []
    for path in glob.glob(os.path.join(DATA, "[0-9]" * 4, "summary_docs.json")):
        year = int(path.split(os.sep)[-2])
        for num, docs in (_load(path, {}).get("bills") or {}).items():
            if num in skip.get(year, ()):
                continue
            best = pick(docs, missing)
            if not best or (_load(saved_path(year, num), {}).get("url") == best[1]):
                continue
            out.append((-year, -rank(best[0]), day(best[0]), num, best))
    out.sort(key=lambda x: (x[0], x[1], -int(x[2].replace("-", "")), x[3]))
    return [(-y, num, best[0], best[1]) for y, _, _, num, best in out]


def lines_of(body):
    """A summary's HTML (Word's, windows-1252) -> its paragraphs as text, one a line ("2. Exempts ...", "a) the rules ...")."""
    t = body.decode("cp1252", "replace") if isinstance(body, bytes) else body
    m = re.search(r"charset=([\w-]+)", t[:3000], re.I)
    if isinstance(body, bytes) and m and m.group(1).lower() in ("utf-8", "utf8"):
        t = body.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(style|head|script)\b[^>]*>.*?</\1>", "", t)
    out = []
    for p in re.findall(r"(?is)<(?:p|h\d|li)\b[^>]*>(.*?)</(?:p|h\d|li)>", t):
        s = re.sub(r"[\s\xa0]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p))).strip()
        s = re.sub(r" ([,.;:)])", r"\1", re.sub(r"\( ", "(", s))
        if s:
            out.append(s)
    return out


ITEM = re.compile(r"^(\d{1,2})\.\s+(.*)$")
SUB = re.compile(r"^(?:[a-z]|[ivx]+)[).]\s+(.*)$")
HEADS = re.compile(r"^(Overview|Purpose|History|Background|Provisions|Amendments?\b.*|House Action|Senate Action|"
                   r"Prepared by\b.*|Fiscal\b.*|Current Law|Summary of the Strike Everything.*|Strike[- ]Everything.*)$", re.I)
DROP_ITEM = re.compile(r"^(?:Makes (?:technical|conforming)(?: and (?:technical|conforming))? changes|"
                       r"Becomes effective on the general effective date|Contains technical and conforming changes|Defines (?:key )?terms)\.?$", re.I)


def what(lines):
    """The summary's own account of what the bill does: the Overview (House) or Purpose (Senate), then the Provisions,
    each a "• " line with its sub-items joined to it ("... if: a) ...; b) ..."). "" when neither is found."""
    sec, lead, items = None, [], []
    for ln in lines:
        if "DOCUMENT FOOTER" in ln:
            break
        h = HEADS.match(ln)
        if h:
            sec = h.group(1).split()[0].lower()
            continue
        if sec in ("overview", "purpose"):
            lead.append(ln)
        elif sec == "provisions":
            m = ITEM.match(ln)
            s = SUB.match(ln)
            if m:
                items.append(m.group(2))
            elif s and items:
                items[-1] += " " + ln
            elif ln.startswith(("·", "•", "-")) and items:
                items[-1] += " " + ln.lstrip("·•- ")
            elif len(ln) < 70 and not re.search(r"[.,;:)]$", ln):
                continue  # a subheading within the provisions ("Alternative Program Proposals", "Miscellaneous")
            elif items and not re.match(r"^\d{1,2}\.$", ln):
                items[-1] += " " + ln
    tidy = lambda s: re.sub(r"\s+", " ", re.sub(r"\s*\((?:Sec|Secs)\.\s*[\d,\s&and-]+\)", "", s)).strip()
    items = [tidy(x) for x in items]
    items = [x for x in items if x and not DROP_ITEM.match(x)]
    head = tidy(" ".join(lead))
    if not head and not items:
        return ""
    return "\n".join(([head] if head else []) + [f"• {x}" for x in items])


def label(rec):
    m = NOTE.match(rec["note"])
    house = "H" if m[1].startswith("HOUSE") else "S"
    what_ = LABEL[house]
    # (The House's summary of a strike-everything amendment describes the new contents, not the bill as filed.)
    if any(re.match(r"Summary of (?:the )?Strike[- ]Everything Amendment", x, re.I) for x in rec.get("lines") or []):
        what_ = "House Majority Research Staff's summary of the amendment that replaced the bill's text"
    return f"From the {what_}, {MONTHS[int(m[2]) - 1]} {int(m[3])}, {m[4]}."


def texts(year):
    """{bill: {"statement", "label"}} from the saved summaries of a year."""
    out = {}
    for f in glob.glob(os.path.join(SAVED, str(year), "*.json")):
        rec = _load(f, {})
        s = what(rec.get("lines") or [])
        if s:
            out[os.path.basename(f)[:-5]] = {"statement": s, "label": label(rec)}
    return out
