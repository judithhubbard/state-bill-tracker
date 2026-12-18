#!/usr/bin/env python3
"""Hawaii's bills from the Legislature's own site, data.capitol.hawaii.gov: its "dedicated mirror and preferred location"
for automated access (the Legislature's IT, Travis Morita, 2026-12-01: "You are welcome to use data.capitol.hawaii.gov
for automated access and web scraping"; states/hi/NOTES.md). Open States' Hawaii records are a copy of the same pages, so
the history lines are the same text and convert.py reads them unchanged.

What is read (one request at a time, at least DELAY seconds apart, the User-Agent naming statebilltracker.org; a 403 or
429 stops the run at once):
- The year's bill lists: /advreports/advreport.aspx?year=<Y>&report=deadline&active=false&measuretype=hb (and sb), one
  row per bill: its number and current draft ("HB3 HD2 SD1 CD1"), report title, official title, description, the
  latest status line (house, date, text), introducers, current referral and companion. A second year's list (2024, 2026)
  has every bill of the two-year Legislature (2,665 House bills in 2024; 1,503 in 2025), and its pages each bill's whole
  history, as Open States' second-year records do. About 4-7 MB a list; read every run for the live year, weekly for a
  finished one.
- Each bill's status page, /session/measure_indiv.aspx?billtype=HB&billnumber=1&year=<Y> (a past year redirects to
  /session/archives/measure_indiv_Archives.aspx; one that doesn't exist to measurenotfound.aspx), read when its list row
  changes (`sig()`: every field of the row) or was never read: never-read bills first (newest status first), then changed
  ones. Saved parsed, in Open States' shape (identifier, title, abstracts, subject, sponsorships, actions with house,
  date and order, versions, sources) plus what Open States leaves out: the companion, the current referral, the package,
  the Act, the committee reports and the hearing notices (committee, day and time, room, agenda link).
into data/hi/capitol/<year>/: list.json (the list's rows), read.json (bill -> the row signature read), bills/<HB1>.json,
and complete (written once every listed bill has been read once; convert.py uses this copy for that year only then, Open
States' otherwise: HI_SOURCE=openstates keeps Open States everywhere, HI_SOURCE=capitol uses a partial copy for testing).

Years: from HI_CAPITOL_FROM (default 2023, the shared window's first year, since 2026-12-18; 2027 before, when 2023-24
and 2025-26 stayed Open States' copies) through this year; of a two-year Legislature only its latest listed year is read
(the second year's pages hold the whole history): 2024 and 2026 (about 5,500 pages each, archived pages), the newest
first, after this year's. A finished year's first copy fills over many runs (about 11,000 pages at 2.1 seconds: some 26
runs of 15 minutes), resuming from read.json; until a year's copy is whole, convert.py reads Open States' copy of it. `--year 2025` reads another year (for comparing), `--bills HB1,SB2` only those, `--limit N` at most N
pages. The run stops HI_CAPITOL_MINUTES (default 15) after it starts, or 5 minutes before FETCH_MINUTES, with its place
saved: so Hawaii's job stays in the quick lane while a first copy (about 3,000-5,500 pages, 3 seconds each) fills over
several runs. A failure here never marks Hawaii incomplete: Open States' copy is the fallback.
Usage: python3 states/hi/capitol.py [--year Y] [--bills HB1,SB2] [--limit N]
"""
import gzip, hashlib, html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states import window as W

HOST = "https://data.capitol.hawaii.gov"
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "hi", "capitol"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = float(os.environ.get("HI_CAPITOL_DELAY") or 2.0)
# From the shared window's first year (2023) since 2026-12-18 (the owner: Hawaii's 2023-26 from the Legislature's own pages
# too; 2027 on before). HI_CAPITOL_FROM=2027 goes back to reading only the 34th Legislature on.
FROM = int(os.environ.get("HI_CAPITOL_FROM") or 2023)
TODAY = date.today()
YEAR = TODAY.year
START = time.time()
_minutes = [float(os.environ.get("HI_CAPITOL_MINUTES") or 15)]
if os.environ.get("FETCH_MINUTES"):
    _minutes.append(float(os.environ["FETCH_MINUTES"]) - 5)
BUDGET = max(1.0, min(_minutes)) * 60
STATS = {"requests": 0, "pages": 0, "failures": 0, "not found": 0}
LAST = [0.0]
KEYS = re.compile(r"(HB|SB)(\d+)$")


class Stop(Exception):
    pass


def folder(year):
    return os.path.join(DATA, str(year))


def complete(year):
    return os.path.exists(os.path.join(folder(year), "complete"))


def available(year):
    return os.path.isdir(os.path.join(folder(year), "bills"))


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
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def get(path):
    """(final URL, text), or (None, None) after three tries. A 403 or 429 stops the run: the Legislature asked to be told
    of blocks, and we don't push past one."""
    url = HOST + path
    for attempt in range(3):
        if time.time() - START > BUDGET:
            raise Stop("the run's time limit")
        wait = LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        LAST[0] = time.time()
        STATS["requests"] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return r.geturl(), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            STATS["failures"] += 1
            if e.code in (403, 429):
                raise Stop(f"HTTP {e.code} from data.capitol.hawaii.gov")
            time.sleep(10 * (attempt + 1))
        except Exception:
            STATS["failures"] += 1
            time.sleep(10 * (attempt + 1))
    return None, None


# ---- Reading the pages ----

def clean(s):
    s = re.sub(r"<br\s*/?>", " ", s or "", flags=re.I)
    # Word's non-breaking hyphen comes through as U+001E ("section 378\x1e1, HRS": 378-1; Open States' copy dropped it,
    # "3781"), its optional hyphen as U+001F.
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").replace("\x1e", "-").replace("\x1f", "")
    return re.sub(r"\s+", " ", s).strip()


def iso(us):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", us or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def parse_list(text):
    """A bill list (advreport.aspx): bill -> its row."""
    out = {}
    for m in re.finditer(r'id="GridViewReports_HyperLink1_(\d+)"[^>]*>([^<]+)</a>', text):
        i = m.group(1)
        end = text.find(f'id="GridViewReports_HyperLink1_{int(i) + 1}"', m.end())
        row = text[m.end(): end if end > 0 else len(text)]

        def lab(n):
            x = re.search(rf'id="GridViewReports_Label{n}_{i}"[^>]*>(.*?)</span>', row, re.S)
            return clean(x.group(1)) if x else ""
        shown = clean(m.group(2))
        key = shown.split(" ")[0]
        if not KEYS.match(key):
            continue
        out[key] = {"shown": shown, "report": lab(1) + (" " + lab(41) if lab(41) else ""), "title": lab(7),
                    "desc": lab(2), "house": lab(3), "date": iso(lab(5)), "status": lab(4), "intro": lab(27),
                    "referral": lab(9), "companion": lab(6)}
    return out


def sig(row):
    return hashlib.sha1(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]


ORG = {"H": ("lower", "House"), "S": ("upper", "Senate")}


def sponsors(intro):
    """"SAYAMA, KILA, MARTEN, TODD, Lowen" -> introducers (capitals) and co-sponsors added later (mixed case), as Open
    States lists them; "LEE, M." stays split, as there (convert.py joins the initial back)."""
    intro = re.sub(r"\(.*?\)", "", intro or "")
    out = []
    for n in (x.strip() for x in intro.split(",")):
        if n:
            primary = n == n.upper()
            out.append({"name": n, "primary": primary, "classification": "primary" if primary else "cosponsor"})
    return out


def subjects(report, qual):
    """The report title's terms, as Open States keeps them: "State Budget ($)" (the qualifier on the last)."""
    out = [s.strip() for s in (report or "").split(";") if s.strip()]
    if qual and out:
        out[-1] = f"{out[-1]} {qual}"
    return out


def parse_measure(text, year, key):
    """A bill's status page in Open States' shape, with the page's other parts; None when the page has no bill."""
    def label(name):
        x = re.search(rf'id="MainContent_ListView1_{name}_0"[^>]*>(.*?)</span>', text, re.S)
        return clean(x.group(1)) if x else ""
    title = label("measure_titleLabel")
    shown = re.search(r'id="MainContent_LinkButtonMeasure"[^>]*>(.*?)</a>', text, re.S)
    if not title and not shown:
        return None
    report = label("report_titleLabel")
    qual = label("Label41")
    desc = label("descriptionLabel")
    act = re.search(r"aria-label='Act (\d+) PDF'", text)
    hist = text[text.find("Measure Status History"):]
    rows = re.findall(r'<tr[^>]*>\s*<td><font color="Black">([^<]*)</font></td>\s*<td><font color="Black">([^<]*)</font></td>'
                      r'\s*<td><font color="Black">(.*?)</font></td>\s*</tr>', hist, re.S)
    actions = []
    for order, (d, ch, t) in enumerate(rows):
        org = ORG.get(clean(ch).upper())
        actions.append({"description": clean(t), "date": iso(clean(d)), "order": order, "chamber": clean(ch),
                        "organization": {"classification": org[0], "name": org[1]} if org else
                        {"classification": "", "name": "Hawaii State Legislature"}})
    versions = []
    for m in re.finditer(r'id="MainContent_RepeaterVersions_VersionsLink_\d+"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', text):
        href, name = m.group(1), clean(m.group(2))
        pdf = re.search(rf'aria-label="Link to {re.escape(name)} \.PDF file" href="([^"]+)"', text)
        links = [{"url": HOST + href, "media_type": "text/html"}]
        if pdf:
            links.insert(0, {"url": HOST + pdf.group(1), "media_type": "application/pdf"})
        versions.append({"note": name, "date": "", "links": links})
    reports = [{"name": clean(m.group(2)).rstrip("_"), "url": HOST + m.group(1)}
               for m in re.finditer(r'id="MainContent_RepeaterCommRpt_CategoryLink_\d+"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', text)]
    hearings = []
    hn = text.find(">Hearing Notices<")
    if hn > 0:
        for m in re.finditer(r'<strong>\s*([^<]+?)\s*</strong>\s*</div>\s*<div class="flex-even[^"]*"[^>]*>\s*([^<]+?)<br\s*/?>\s*([^<]*?)\s*</div>'
                             r'.*?href="([^"]+)">Agenda</a>', text[hn:], re.S):
            hearings.append({"committee": clean(m.group(1)), "when": clean(m.group(2)), "room": clean(m.group(3)),
                             "agenda": HOST + "/" + re.sub(r"^(\.\./)+", "", m.group(4)).lstrip("/")})
    comp = re.findall(r'aria-label="Link to view companion ([A-Z]+\d+)"', text)
    return {
        "identifier": re.sub(r"(\D+)(\d+)", r"\1 \2", key), "title": title, "session": str(year),
        "classification": ["bill"],
        "subject": subjects(report, qual),
        "abstracts": [{"abstract": desc, "note": "description"}] if desc else [],
        "sponsorships": sponsors(label("introducerLabel")),
        "actions": actions, "versions": versions,
        "sources": [{"url": f"{HOST}/session/measure_indiv.aspx?billtype={key[:2]}&billnumber={key[2:]}&year={year}"}],
        "capitol": {"shown": clean(shown.group(1)) if shown else key, "report_title": report, "qualifier": qual,
                    "companion": comp, "package": label("package_acroLabel"), "referral": label("current_referralLabel"),
                    "introducers": label("introducerLabel"), "act": act.group(1) if act else "",
                    "committee_reports": reports, "hearings": hearings},
    }


def from_row(year, key, row):
    """A record from the bill list's row alone (its page unreadable): the latest line only."""
    h = ORG.get(row.get("house", "").upper())
    report = row.get("report", "")
    qual = "($)" if report.endswith("($)") else ""
    return {
        "identifier": re.sub(r"(\D+)(\d+)", r"\1 \2", key), "title": row.get("title", ""), "session": str(year),
        "classification": ["bill"], "subject": subjects(report[:-3].strip() if qual else report, qual),
        "abstracts": [{"abstract": row["desc"], "note": "description"}] if row.get("desc") else [],
        "sponsorships": sponsors(row.get("intro")),
        "actions": [{"description": row.get("status", ""), "date": row.get("date", ""), "order": 0,
                     "chamber": row.get("house", ""),
                     "organization": {"classification": h[0], "name": h[1]} if h else
                     {"classification": "", "name": "Hawaii State Legislature"}}] if row.get("status") else [],
        "versions": [],
        "sources": [{"url": f"{HOST}/session/measure_indiv.aspx?billtype={key[:2]}&billnumber={key[2:]}&year={year}"}],
        "capitol": {"shown": row.get("shown", key), "from_list_only": True, "referral": row.get("referral", ""),
                    "introducers": row.get("intro", ""), "companion": re.findall(r"[HS]B\d+", row.get("companion", ""))},
    }


# ---- The members (2026-12-18) ----

LEGISLATORS = os.path.join(os.path.dirname(DATA), "legislators.json")
SUFFIX = re.compile(r"^(?:Jr|Sr|II|III|IV)\.?$", re.I)


def parse_legislators(text):
    """The Legislature's list of legislators (/legislature/legislators.aspx?chamber=all): one card per member who served
    in the Legislature now sitting, with the name as "Last, First (P)" ("Alcos III, David (R)", 'Richards, III, Herbert
    M. "Tim" (D)'), the post ("Asst. Minority Leader"), "House District 41", the Capitol room, phone and fax, email, the
    member's page (memberpage.aspx?member=249), and for one whose term ended early "Term of Office Ended: 02/13/2026"
    (Daniel Holt, House 28, beside his successor Cov Ratcliffe). [{house, district, listed, last, first, party, post,
    room, phone, fax, email, member, ended}]."""
    out = []
    for card in re.split(r'<div id="MainContent_MembersActive_RepeaterActive_memberDiv_\d+"', text)[1:]:
        nm = re.search(r'<h2 class="namecard"><strong>(.*?)</strong></h2>(.*?)</a>', card, re.S)
        d = re.search(r"(House|Senate) District (\d+)", card)
        if not nm or not d:
            continue
        listed = clean(nm.group(1))
        party = re.search(r"\((\w)\)\s*$", listed)
        listed = re.sub(r"\s*\(\w\)\s*$", "", listed)
        parts = [x.strip() for x in listed.split(",")]
        last = re.sub(r"\s+(?:Jr|Sr|II|III|IV)\.?$", "", parts[0], flags=re.I)
        first = " ".join(x for x in parts[1:] if not SUFFIX.match(x))
        addr = re.search(r"<address>(.*?)</address>", card, re.S)
        a = clean(addr.group(1)) if addr else ""
        room = re.search(r"\bRoom (\w+)", a)
        phone = re.search(r"Phone(?:/Fax)?:\s*([\d() .-]{10,})", a)
        fax = re.search(r"\bFax:\s*([\d() .-]{10,})", a)
        email = re.search(r"mailto:([^'\"\s]+@[^'\"\s]+)", card)
        member = re.search(r"memberpage\.aspx\?member=(\d+)", card)
        ended = re.search(r"Term of Office Ended:\s*(\d{1,2}/\d{1,2}/\d{4})", card)
        out.append({"house": d.group(1)[0], "district": int(d.group(2)), "listed": listed, "last": last, "first": first,
                    "party": party.group(1) if party else "", "post": clean(nm.group(2)),
                    "room": room.group(1) if room else "", "phone": re.sub(r"\D", "", phone.group(1))[-10:] if phone else "",
                    "fax": re.sub(r"\D", "", fax.group(1))[-10:] if fax else "",
                    "email": email.group(1).strip().lower() if email else "", "member": member.group(1) if member else "",
                    "ended": iso(ended.group(1)) if ended else ""})
    return out


def given(first):
    """The name a member goes by, from the list's first names: a quoted nickname ('Herbert M. "Tim"' -> "Tim"), else the
    first that isn't an initial ("M. Cov" -> "Cov", "Andrew Takuya" -> "Andrew")."""
    q = re.search(r'["“]([^"”]+)["”]', first or "")
    if q:
        return q.group(1).strip()
    words = [w for w in (first or "").split() if not re.fullmatch(r"(?:[A-Z]\.)+[A-Z]?\.?|[A-Z]", w)]
    return words[0] if words else (first or "").split()[0] if first else ""


def read_legislators():
    """The list of legislators, once a day (one request, at the run's pace), into data/hi/legislators.json ({"read",
    "members"}); a failure, or an answer with fewer than 70 members serving, keeps the last copy."""
    saved = load(LEGISLATORS, {})
    if saved.get("read", "")[:10] == TODAY.isoformat() and saved.get("members"):
        return
    url, text = get("/legislature/legislators.aspx?chamber=all")
    got = parse_legislators(text or "")
    serving = [m for m in got if not m["ended"]]
    if len(serving) < 70:
        print(f"legislators: {len(serving)} members serving on the list; kept the last copy", flush=True)
        return
    save({"read": datetime.now().isoformat(timespec="seconds"), "members": got}, LEGISLATORS)
    print(f"legislators: {len(serving)} serving ({len(got) - len(serving)} whose term ended)", flush=True)


def legislators():
    """The members serving now, from the saved list ([] when it was never read)."""
    return [m for m in load(LEGISLATORS, {}).get("members") or [] if not m.get("ended") or m["ended"] > TODAY.isoformat()]


# ---- The download ----

def read_list(year, force=False):
    """The year's bill list (House and Senate), read again when older than the year's interval."""
    path = os.path.join(folder(year), "list.json")
    saved = load(path, {})
    live = year == YEAR or (year == YEAR - 1 and TODAY.month <= 1)
    every = timedelta(hours=1) if live else timedelta(days=7)
    if not force and saved.get("read") and datetime.fromisoformat(saved["read"]) > datetime.now() - every:
        return saved.get("bills", {})
    bills = {}
    for kind in ("hb", "sb"):
        url, text = get(f"/advreports/advreport.aspx?year={year}&report=deadline&active=false&rpt_type=&measuretype={kind}")
        if text is None:
            print(f"{year} {kind.upper()} list: unreadable; kept the last copy", flush=True)
            return saved.get("bills", {})
        got = parse_list(text)
        n = re.search(r"([\d,]+) records returned", text)
        if n and int(n.group(1).replace(",", "")) != len(got):
            print(f"{year} {kind.upper()} list: {len(got)} rows read of {n.group(1)} listed; kept the last copy", flush=True)
            return saved.get("bills", {})
        bills.update(got)
    if bills or not saved:
        save({"read": datetime.now().isoformat(timespec="seconds"), "bills": bills}, path)
    return bills if bills else saved.get("bills", {})


def years():
    """The years to read: each Legislature's latest listed year, from FROM (or the shared window's first) on."""
    first = max(FROM, W.first_session())
    return [y for y in range(first, YEAR + 1)]


def read_year(year, only=None, limit=None):
    bills = read_list(year)
    if not bills:
        print(f"{year}: no bills listed yet", flush=True)
        return
    os.makedirs(os.path.join(folder(year), "bills"), exist_ok=True)
    read_path = os.path.join(folder(year), "read.json")
    done = load(read_path, {})
    todo = [k for k in bills if (only and k in only) or (not only and done.get(k) != sig(bills[k]))]
    # Never-read bills first, then changed ones; within each, the newest status first.
    todo.sort(key=lambda k: (k in done, "".join(chr(255 - ord(c)) for c in bills[k]["date"])))
    if limit:
        todo = todo[:limit]
    got = 0
    try:
        for k in todo:
            url, text = get(f"/session/measure_indiv.aspx?billtype={k[:2]}&billnumber={k[2:]}&year={year}")
            if text is None:
                continue
            rec = None if "measurenotfound" in (url or "") else parse_measure(text, year, k)
            if not rec or not rec["actions"]:
                # A listed bill whose page answers "not found" or shows no history: its list row (title, description,
                # introducers, latest line) stands in, marked, and the page is asked for again when the row changes.
                STATS["not found"] += 1
                rec = from_row(year, k, bills[k])
            save(rec, os.path.join(folder(year), "bills", f"{k}.json"))
            done[k] = sig(bills[k])
            got += 1
            STATS["pages"] += 1
            if got % 25 == 0:
                save(done, read_path)
    finally:
        save(done, read_path)
        whole = all(k in done for k in bills)  # each listed bill read once; changed ones are read again as they come
        if whole and not complete(year) and not only:
            open(os.path.join(folder(year), "complete"), "w").write(datetime.now().isoformat(timespec="seconds") + "\n")
        left = sum(1 for k in bills if done.get(k) != sig(bills[k]))
        print(f"{year}: {len(bills)} bills listed, {got} pages read this run, {left} to read"
              + ("" if complete(year) else "; first copy not whole yet"), flush=True)


def main():
    args = sys.argv[1:]
    year = int(args[args.index("--year") + 1]) if "--year" in args else None
    only = set(args[args.index("--bills") + 1].split(",")) if "--bills" in args else None
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    stopped = ""
    try:
        if not year and not only:
            read_legislators()  # (the contacts' members, 2026-12-18: once a day, before the bills)
        for y in ([year] if year else sorted(years(), reverse=True)):
            # A Legislature's first year is read only until its second year's list has bills (which hold everything).
            if not year and y % 2 == 1 and y + 1 <= YEAR and load(os.path.join(folder(y + 1), "list.json"), {}).get("bills"):
                continue
            read_year(y, only, limit)
    except Stop as e:
        stopped = str(e)
    print(f"capitol: {STATS['requests']} requests, {STATS['pages']} bill pages, {round((time.time() - START) / 60, 1)} min"
          + (f"; stopped at {stopped}" if stopped else "")
          + (f"; {STATS['failures']} failures" if STATS["failures"] else "")
          + (f"; {STATS['not found']} pages not found" if STATS["not found"] else ""), flush=True)


if __name__ == "__main__":
    main()
