#!/usr/bin/env python3
"""Maine's bills from Open States' public-domain CSV bulk files (the owner's decision of 2026-12-17: LegiScan's terms
bar reselling its data, and Open States' bulk files are public domain), turned into the folders LegiScan's downloads
make, so states/me/convert.py and states/legiscan_convert.py read them unchanged. LegiScan's copy (data/me/legiscan/)
is kept, never deleted, as the fallback: profile.py's SOURCE = "legiscan" (states/me/NOTES.md, "Open States as the
source").

Download (`python3 states/me/openstates_source.py [--minutes N]`, Maine's own job): once a day, one API request
(the jurisdiction's sessions and their bulk files' names, states/openstates_actions.py's sessions_of(); the owner's free
key, OPENSTATES_API_KEY or ~/.openstates_api_key, never printed); then each regular session in the window
(states/window.py) whose CSV file (data.openstates.org/csv/latest/, no API request) has a new name or "updated_at" is
downloaded. Open States rebuilds a file about 23:00 UTC on days its data changed, so the copy is up to a day behind the
Legislature. Kept in data/me/openstates/:
- tables_<session>.json.gz: the tables the records are made from (bills, actions, sponsorships, versions, roll calls and
  each member's vote), so a change here rebuilds the folders without a download;
- <session>.json.gz: the history lines alone, in states/openstates_actions.py's shape (what its merge() adds to
  LegiScan's records when SOURCE = "legiscan");
- people.json: who each Open States person id is (name, party, seat in each Legislature), from the Open States people
  repository on GitHub (github.com/openstates/people, public domain: data/me/legislature/ and data/me/retired/, one
  YAML file a person, read once and again only when GitHub's listing shows it changed; the listing at most weekly), else
  Open States' list of current legislators (data/me/openstates_people.csv, contacts.py's copy);
- <session>/: the LegiScan-shaped folder (meta.json, bill/LD1328.json, vote/<id>.json, people/<id>.json), rewritten
  only where a file changed.
Session keys are the Legislature's first year (the 132nd is 2025). A failed download keeps the last copy;
data/me/incomplete is written only while this year's or last year's session was never downloaded.

How Open States' records are made into LegiScan's shape (each checked against LegiScan's copy of 2023-24 and 2025-26:
states/me/NOTES.md, "Open States as the source"):
- the number "LD 1328" -> "LD1328"; the house it started in from the bill's chamber (organization_classification);
  only LDs (Open States' "SP 916" and "HP 85" are joint orders and papers with no LD, as LegiScan's HP/SP records);
- history: the floor's lines as written, each house from its organization; the joint committee's lines ("Work Session
  Held", "Reported Out - OTP-AM", dated with a time) with chamber "J", written "Reported Out: OTP-AM" as LegiScan writes
  them, and put before the floor's lines of the same day (Open States lists them after all the others); the House's
  roll call, which Open States splits in two lines ("ROLL CALL NO. 699", "(Yeas 73 - Nays 66 ...)"), joined in one as
  LegiScan has it; the governor's "Signed by Governor" (Open States' only executive line) kept with chamber "G", which
  convert.py's decode_bill() reads as the signing when laws.py hasn't read the law's page yet;
- texts: the printed bill ("LD 1328 HP 870") as "Introduced", the law ("Chapter 699", "ACTPS  Chapter 12") as
  "Chaptered", amendments ("Amendment C-A (H-917)") as LegiScan's amendments, each at the address texts.py reads
  (Open States' http://www.mainelegislature.org/ addresses written https://legislature.maine.gov/); no hashes (a
  summary read once is kept);
- sponsors: the primary sponsor, then cosponsors; names and parties from people.json;
- roll calls: one file each ("H-RC 699" is the House's roll call 699; desc the motion, "ACC MAJ OTP AS AMENDED REP";
  yes, no and other as Yea, Nay and Absent); a vote row with no person id takes the id another row of the same name in
  the same house has, else a made-up one from the name ("me:H:BAILEY of York");
- roll calls Open States' file doesn't have yet (it's up to a day behind): states/me/rollcalls.py reads them from the
  Legislature's PDFs the same evening, and build() adds them (`rollcalls.merge()`), each with its history line, until
  Open States' copy has the same roll call;
- no calendars (Open States has no hearings for Maine: committee meetings come from the Legislature's own calendar,
  states/me/meetings.py, since 2026-12-18), no LegiScan statuses (the stage comes from the history, as before).
"""
import csv, glob, gzip, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from datetime import date, datetime, timezone

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states.me import profile as P

BASE = os.path.join(P.DATA, "openstates")
CSV_URL = "https://data.openstates.org/csv/latest/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PEOPLE_CSV = os.path.join(P.DATA, "openstates_people.csv")
PEOPLE_URL = "https://data.openstates.org/people/current/me.csv"
GITHUB_LIST = "https://api.github.com/repos/openstates/people/contents/data/me/{}"
LIST_EVERY = 7 * 86400   # GitHub's listing of the people files at most weekly
# Bumped when the shape made here changes: every folder is made again from the saved tables.
VERSION = 1


def legislature(key):
    return P.legislature(key)


def key_of(ident):
    """Open States' session identifier ("132") -> our session key (2025), or None for a special session."""
    return 2025 + 2 * (int(ident) - 132) if re.fullmatch(r"\d+", ident or "") else None


def folder(key):
    return os.path.join(BASE, str(key))


def tables_path(key):
    return os.path.join(BASE, f"tables_{key}.json.gz")


def read_json(path, default=None):
    try:
        if path.endswith(".gz"):
            with gzip.open(path, "rt", encoding="utf-8") as f:
                return json.load(f)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_gz(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def write_if_changed(path, obj):
    """Write obj as JSON only when the file's contents differ (the job saves its copy only when a file changed)."""
    body = json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=None, separators=(",", ":"))
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == body:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(body)
    os.replace(tmp, path)
    return True


# ---------------------------------------------------------------- the bulk file's tables

def tables_of(opener):
    """The tables this needs from a CSV export, compact. opener(suffix) -> a text stream or None."""
    import ast
    csv.field_size_limit(10 ** 9)

    def rows(suffix):
        f = opener(suffix)
        return csv.DictReader(f) if f else []

    def lst(x):
        try:
            return list(ast.literal_eval(x or "[]"))
        except (ValueError, SyntaxError):
            return []
    org = {}
    for o in rows("_organizations.csv"):
        org[o["id"]] = (o.get("classification") or "", o.get("parent_id") or "")

    def org_class(oid):
        c, parent = org.get(oid, ("", ""))
        if c == "committee":
            c = org.get(parent, ("", ""))[0] or "legislature"
        return c
    bills = {}
    for b in rows("_bills.csv"):
        bills[b["id"]] = {"identifier": b["identifier"], "title": b.get("title") or "", "classification": lst(b.get("classification")),
                          "subject": lst(b.get("subject")), "org": b.get("organization_classification") or "",
                          "session": b.get("session_identifier") or "", "actions": [], "sponsors": [], "versions": []}
    for a in rows("_bill_actions.csv"):
        b = bills.get(a["bill_id"])
        if b is not None:
            b["actions"].append([int(a.get("order") or 0), a.get("date") or "", org_class(a.get("organization_id")),
                                 a.get("description") or "", lst(a.get("classification"))])
    for b in bills.values():
        b["actions"].sort(key=lambda x: x[0])
    for i, s in enumerate(rows("_bill_sponsorships.csv")):
        b = bills.get(s["bill_id"])
        if b is not None:
            b["sponsors"].append([s.get("name") or "", s.get("person_id") or "", s.get("primary") == "True",
                                  s.get("classification") or ""])
    links = {}
    for l in rows("_bill_version_links.csv"):
        links.setdefault(l["version_id"], []).append(l.get("url") or "")
    for v in rows("_bill_versions.csv"):
        b = bills.get(v["bill_id"])
        if b is not None:
            b["versions"].append([v.get("note") or "", v.get("classification") or "", v.get("date") or "", links.get(v["id"], [])])
    votes = {}
    for v in rows("_votes.csv"):
        votes[v["id"]] = {"identifier": v.get("identifier") or "", "motion": v.get("motion_text") or "",
                          "date": (v.get("start_date") or "")[:10], "result": v.get("result") or "",
                          "org": org_class(v.get("organization_id")), "bill": v.get("bill_id") or "", "counts": {}, "people": []}
    for c in rows("_vote_counts.csv"):
        v = votes.get(c["vote_event_id"])
        if v is not None:
            v["counts"][c.get("option") or ""] = int(c.get("value") or 0)
    for p in rows("_vote_people.csv"):
        v = votes.get(p["vote_event_id"])
        if v is not None:
            v["people"].append([p.get("option") or "", p.get("voter_name") or "", p.get("voter_id") or ""])
    return {"bills": bills, "votes": votes}


def tables_from_zip(data):
    z = zipfile.ZipFile(io.BytesIO(data))

    def opener(suffix):
        n = next((x for x in z.namelist() if x.endswith(suffix)), None)
        return io.TextIOWrapper(z.open(n), encoding="utf-8", newline="") if n else None
    return tables_of(opener)


# ---------------------------------------------------------------- people

def people_db():
    return read_json(os.path.join(BASE, "people.json"), {}) or {}


def parse_yaml(text):
    """The fields used here from an Open States person file (flat YAML: name, given_name, family_name, party: [- name,
    start_date, end_date], roles: [- type, district, start_date, end_date]). No YAML library on the runner."""
    out = {"name": "", "given": "", "family": "", "party": [], "roles": [], "other_names": []}
    section, item = None, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            k, v = m.group(1), m.group(2).strip().strip("'\"")
            section, item = (k if not v else None), None
            if k == "name":
                out["name"] = v
            elif k == "given_name":
                out["given"] = v
            elif k == "family_name":
                out["family"] = v
            continue
        m = re.match(r"^(\s*)-\s+(\w+):\s*(.*)$", line) or re.match(r"^(\s+)(\w+):\s*(.*)$", line)
        if not m or section not in ("party", "roles", "other_names"):
            continue
        k, v = m.group(2), m.group(3).strip().strip("'\"")
        if "-" in line.split(k, 1)[0]:
            item = {}
            out[section].append(item)
        if item is not None:
            item[k] = v
    return out


def github_get(url):
    headers = {"User-Agent": AGENT}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read()


def refresh_people(wanted, deadline):
    """people.json for every id in `wanted`: a person's YAML from the Open States people repository when it's new or
    changed (GitHub's listing, read at most weekly while someone is missing or changed), else the current-legislators
    CSV. Returns the database."""
    db = people_db()
    meta = db.setdefault("_meta", {})
    persons = db.setdefault("people", {})
    missing = [i for i in wanted if i.startswith("ocd-person/") and i not in persons]
    listing = meta.get("listing") or {}
    if (missing or time.time() - (meta.get("listed") or 0) > LIST_EVERY) and time.time() - (meta.get("listed") or 0) > 3600:
        got = {}
        try:
            for sub in ("legislature", "retired"):
                for f in json.loads(github_get(GITHUB_LIST.format(sub))):
                    m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.yml$", f.get("name") or "")
                    if m:
                        got["ocd-person/" + m.group(1)] = [f["download_url"], f.get("sha") or ""]
            listing, meta["listing"], meta["listed"] = got, got, time.time()
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"me people: GitHub's listing didn't answer ({type(e).__name__}); kept the last", flush=True)
    n = 0
    for pid in sorted(set(wanted)):
        url, sha = (listing.get(pid) or [None, None])
        have = persons.get(pid) or {}
        if not url or (have.get("sha") == sha and have.get("from") == "yaml"):
            continue
        if time.time() > deadline:
            print("me people: out of time; the rest next run", flush=True)
            break
        try:
            p = parse_yaml(github_get(url).decode("utf-8", "replace"))
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"me people: {pid} didn't download ({type(e).__name__})", flush=True)
            continue
        p.update({"sha": sha, "from": "yaml"})
        persons[pid] = p
        n += 1
        time.sleep(0.2)
    # The current list for anyone GitHub's files don't give (a member added since the last listing).
    try:
        rows = list(csv.DictReader(open(PEOPLE_CSV, encoding="utf-8")))
    except OSError:
        rows = []
    for r in rows:
        if r.get("id") and r["id"] not in persons:
            persons[r["id"]] = {"name": r.get("name") or "", "given": r.get("given_name") or "", "family": r.get("family_name") or "",
                                "party": [{"name": r.get("current_party") or ""}], "from": "csv",
                                "roles": [{"type": r.get("current_chamber") or "", "district": r.get("current_district") or ""}]}
    if n or missing:
        print(f"me people: {n} read from the Open States people repository; {len([i for i in missing if i not in persons])} still unknown", flush=True)
    write_if_changed(os.path.join(BASE, "people.json"), db)
    return db


PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I", "Green": "G", "Libertarian": "L"}


def person_record(pid, p, key, house_hint):
    """LegiScan's person shape for one Open States person in the Legislature starting in `key`."""
    # (A Legislature sits from early December of the year before its key to early December two years later: the next
    # one's roles, starting 2024-12-03 for the 132nd, aren't this one's.)
    lo, hi = f"{key - 1}-12-01", f"{key + 1}-11-30"
    roles = [r for r in p.get("roles") or [] if r.get("type") in ("lower", "upper")]
    within = [r for r in roles if (r.get("start_date") or "0000") <= hi and (r.get("end_date") or "9999") >= lo]
    # (The house the member voted in first, where the files give two seats at once: Scott Cyrway's Senate seat 16 and House
    # seat 63, both 2022-12-07 to 2024-12, in the people repository; he sat in the House.)
    voted = {"H": "lower", "S": "upper"}.get(house_hint)
    within.sort(key=lambda r: (r.get("type") == voted, r.get("start_date") or ""))
    role = (within[-1:] or [r for r in roles if r.get("type") == voted][-1:] or roles[-1:] or [{}])[0]
    house = {"lower": "H", "upper": "S"}.get(role.get("type")) or house_hint or ""
    d = role.get("district") or ""
    district = f"{house}D-{int(d):03d}" if d.isdigit() and house else ""
    parties = [x for x in p.get("party") or [] if (x.get("start_date") or "0000") <= hi and (x.get("end_date") or "9999") >= lo] or (p.get("party") or [])[-1:]
    party = PARTY.get((parties[-1] if parties else {}).get("name") or "", "")
    name = re.sub(r"\s+", " ", p.get("name") or "").strip()
    first, last = p.get("given") or "", p.get("family") or ""
    if not last and name:
        last = name.split()[-1]
    if not first and name:
        first = name.split()[0]
    return {"people_id": pid, "name": name, "first_name": first, "middle_name": "", "last_name": last, "suffix": "",
            "nickname": "", "party": party, "role": {"H": "Rep", "S": "Sen"}.get(house, ""), "district": district}


def plain_name(name):
    """Open States' sponsor name "Teresa PIERCE" -> "Teresa Pierce" (for a sponsor with no person id)."""
    def fix(w):
        return "-".join(x[:1] + x[1:].lower() if x.isupper() and len(x) > 1 else x for x in w.split("-"))
    return " ".join(fix(w) for w in (name or "").split())


# ---------------------------------------------------------------- one session's folder

HOST = re.compile(r"^https?://(?:www\.)?(?:mainelegislature\.org|legislature\.maine\.gov)/", re.I)


def address(url):
    """The document's address as LegiScan's records (and data/me/summaries.json) write it."""
    return HOST.sub("https://legislature.maine.gov/", url or "")


ROLL_ALONE = re.compile(r"^ROLL CALL NO\.", re.I)
# Open States writes every word of a title capitalized ("An Act To Make Permanent The Affordable Housing ..."); the
# Legislature writes the small words lower case ("An Act to Make Permanent the ..."). Words LegiScan's copy of 2023-26
# keeps capitalized ("Regarding", "Under", "Through") stay; hyphenated words keep only their first part capitalized
# ("Long-term"), as the Legislature writes them; a few names and abbreviations are written as the Legislature does.
SMALL_WORDS = set("a an and as at but by for from in into nor of on or per than the to upon via with".split())
SPELLED = {w.lower(): w for w in ("MaineCare", "COVID", "COVID-19", "HIV", "ATV", "ATVs", "PFAS", "LLC", "MaineDOT",
                                  "MaineHousing", "FAME", "UMaine", "MacMillan", "McDonald", "McKinley", "PUC", "LD",
                                  "U.S.", "DHHS", "EMS", "OPEGA", "ADA", "IRS", "TIF", "PACE", "ASPIRE", "TANF",
                                  "SNAP", "WIC", "ACA", "ID", "GPS", "LGBTQ", "LGBTQ+", "DNA", "UPS", "IF&W", "AI")}
AMEND = re.compile(r'\b(?:Committee|House|Senate) Amendment "\w+" \(([HS])-(\d+)\)')


def title_case(t):
    """Open States' title as the Legislature writes it (`SMALL_WORDS` above). A bill page's own title, where laws.py has
    read it, replaces this in convert.py."""
    out = []
    for i, w in enumerate((t or "").split()):
        core = re.sub(r"^[\W_]+|[\W_]+$", "", w)
        low = core.lower()
        if low in SPELLED:
            w = w.replace(core, SPELLED[low])
        elif i and low in SMALL_WORDS and not (out and out[-1].endswith((":", "—", "("))):
            w = w.replace(core, low)
        elif "-" in core and core[:1].isalpha() and not core.isupper():
            parts = core.split("-")
            w = w.replace(core, "-".join([parts[0]] + [p.lower() if p[:1].isalpha() and p.lower() not in SPELLED else p for p in parts[1:]]))
        out.append(w)
    t = " ".join(out)
    t = re.sub(r"(\w)'S\b", r"\1's", t)
    return re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda m: m.group(1) + m.group(2).lower(), t)


def item_of(url):
    m = re.search(r"[?&]item=(\d+)", url or "")
    return int(m.group(1)) if m else 0


def documents(b):
    """(texts, amendments) in LegiScan's shape from Open States' versions. The 132nd's notes name each document ("LD 2116
    HP 1431" the bill as printed, "Amendment C-A (H-917)", "Chapter 699", "ACTPS  Chapter 12"); the 131st's name only
    the bill page's tabs ("Documents and Disposition" the bill as printed, "Adopted Amendments", "Chaptered Law", "Final
    Disposition"), so an amendment's number (H-917) comes from the history: the amendments adopted, in the order the
    history adopts them, are the adopted amendments' documents in the order they were printed (item=2, 3 ...), when
    there are as many of each (checked against LegiScan's copy of 2023-24: 853 bills, all right; 192 others left without
    numbers)."""
    texts, amendments, unnamed = [], [], []
    for note, cls, day, urls in b["versions"]:
        url = address(next((u for u in urls if u), ""))
        if not url:
            continue
        d = day or "0000-00-00"
        code = re.search(r"\(([HS])-(\d+)\)", note)
        if cls == "amendment" or note.startswith("Amendment") or note == "Adopted Amendments":
            a = {"amendment_id": url, "adopted": 1, "chamber": "", "date": d, "title": re.sub(r"^Amendment\s+", "", note),
                 "description": note, "state_link": url, "amendment_hash": ""}
            amendments.append(a)
            if not code:
                unnamed.append(a)
        elif re.search(r"\bChapter\s+\d+|^Chaptered Law$", note, re.I):
            texts.append({"date": d, "type": "Chaptered", "state_link": url, "text_hash": "", "note": note})
        elif re.match(r"LD\s*\d+|Documents and Disposition$", note) or (item_of(url) == 1 and not any(t["type"] == "Introduced" for t in texts)):
            texts.append({"date": d, "type": "Introduced", "state_link": url, "text_hash": "", "note": note})
        else:
            texts.append({"date": d, "type": "Other", "state_link": url, "text_hash": "", "note": note})
    if unnamed:
        adopted = []
        for _, _, _, desc, _ in b["actions"]:
            if re.search(r"\bADOPTED\b", desc) and not re.search(r"INDEFINITELY|FAILED|RECONSIDER", desc):
                m = AMEND.search(desc)  # (the one adopted is named first: 'House Amendment "A" (H-1) to Committee ...')
                if m and f"{m.group(1)}-{m.group(2)}" not in adopted:
                    adopted.append(f"{m.group(1)}-{m.group(2)}")
        unnamed.sort(key=lambda a: item_of(a["state_link"]))
        if len(unnamed) == len(adopted):
            for a, code in zip(unnamed, adopted):
                a["title"] = f"Adopted Amendment ({code})"
    texts.sort(key=lambda t: (t["type"] != "Introduced", t["type"] == "Chaptered"))
    amendments.sort(key=lambda a: item_of(a["state_link"]))
    return texts, amendments


def history(b):
    """The bill's lines in LegiScan's shape and order (the module's docstring)."""
    out = []
    for order, day, org, desc, cls in b["actions"]:
        t = re.sub(r"\s+", " ", desc or "").strip()
        if not t:
            continue
        ch = {"lower": "H", "upper": "S", "executive": "G"}.get(org, "J")
        if ch == "J":
            t = re.sub(r"^([A-Za-z/ ]+?) - ", r"\1: ", t, count=1)
        # (A roll call's number and its count are two lines in Open States' file, one in LegiScan's: "ROLL CALL NO. 12V"
        # with "93 having voted in the affirmative ...", "ROLL CALL NO. Committee Amendment "A" (H-5)" with "(Yeas ...)".)
        prev = out[-1]["action"] if out else ""
        if out and re.match(r"\(Yeas|\d+ having voted in the affirmative", t) and ROLL_ALONE.match(prev) \
                and not re.search(r"\(Yeas|having voted", prev) and out[-1]["chamber"] == ch \
                and out[-1]["date"] == day[:10]:
            out[-1]["action"] += " " + t
            continue
        out.append({"date": day[:10], "action": t, "chamber": ch, "chamber_id": 0, "importance": 0, "_order": order,
                    "_joint": ch == "J"})
    # (The committee's lines before the floor's of the same day: a report is read after it's made.)
    out.sort(key=lambda a: (a["date"], not a["_joint"], a["_order"]))
    for a in out:
        a.pop("_order"), a.pop("_joint")
    return out


def build(key, tables=None, db=None, sine_die=None):
    """data/me/openstates/<key>/ from the saved tables. Returns the number of files written."""
    tables = tables or read_json(tables_path(key))
    if not tables:
        return 0
    db = db if db is not None else people_db()
    persons = db.get("people") or {}
    leg = legislature(key)
    out_dir = folder(key)
    meta_in = tables.get("_meta") or {}
    today = date.today().isoformat()
    end = meta_in.get("end_date") or ""
    if sine_die is None:
        # (Ended for good: the Legislature's second session over. Open States' end date for a Legislature in its first
        # year is that session's planned adjournment.)
        sine_die = bool(end) and end < today and int(end[:4]) > key
    session = {"session_id": f"os{leg}", "state_id": 19, "year_start": key, "year_end": key + 1, "prefile": 0,
               "sine_die": int(sine_die), "prior": 0, "special": 0, "session_tag": "Regular Session",
               "session_title": f"{key}-{key + 1} Regular Session", "session_name": f"{leg}th Legislature"}

    # People: every id the session's roll calls and sponsorships name; a name with no id takes the id the same name has
    # elsewhere in the same house, else a made-up one.
    house_of_vote = {"lower": "H", "upper": "S"}
    # (A voter given the id of a member who sat only in the other house that Legislature is matched again by name: the
    # 131st's House votes give Senator Rebecca Millett's id to Representative Sawin Millett, data_check 2026-12-17.)
    lo, hi = f"{key - 1}-12-01", f"{key + 1}-11-30"
    sat = {pid: {{"lower": "H", "upper": "S"}[r["type"]] for r in p.get("roles") or [] if r.get("type") in ("lower", "upper")
                 and (r.get("start_date") or "0000") <= hi and (r.get("end_date") or "9999") >= lo} for pid, p in persons.items()}
    tables = dict(tables, votes={vid: dict(v, people=[[opt, name, "" if pid and sat.get(pid) and house_of_vote.get(v["org"]) not in sat[pid] else pid]
                                                      for opt, name, pid in v["people"]]) for vid, v in tables["votes"].items()})
    # (One id given to two voters of one roll call is two members Open States matched to one: the 131st's "MILLETT of
    # Cape Elizabeth" (Rebecca) and "MILLETT of Waterford" (H. Sawin, who has no record there) are both Rebecca Millett.
    # Those names keep no id, in any roll call: each voter is then their own name.)
    torn = set()
    for v in tables["votes"].values():
        seen = {}
        for opt, name, pid in v["people"]:
            if pid and seen.setdefault(pid, name) != name:
                torn |= {(pid, seen[pid]), (pid, name)}
    if torn:
        tables = dict(tables, votes={vid: dict(v, people=[[opt, name, "" if (pid, name) in torn else pid] for opt, name, pid in v["people"]])
                                     for vid, v in tables["votes"].items()})
    torn_names = {name for _, name in torn}
    name_ids = {}
    for v in tables["votes"].values():
        h = house_of_vote.get(v["org"], "")
        for opt, name, pid in v["people"]:
            if pid:
                name_ids.setdefault((h, name), set()).add(pid)
    people, hint = {}, {}
    for v in tables["votes"].values():
        h = house_of_vote.get(v["org"], "")
        for opt, name, pid in v["people"]:
            if pid:
                hint.setdefault(pid, h)
    recs = {}

    def person(pid, h, fallback_name):
        if pid not in recs:
            p = persons.get(pid)
            if p:
                recs[pid] = person_record(pid, p, key, hint.get(pid) or h)
            else:
                nm = plain_name(fallback_name if fallback_name in torn_names else re.sub(r"\s+of\s+.+$", "", fallback_name or ""))
                rec = {"people_id": pid, "name": nm, "first_name": nm.split()[0] if len(nm.split()) > 1 else "",
                       "middle_name": "", "last_name": nm.split()[-1] if nm else "", "suffix": "", "nickname": "",
                       "party": "", "role": {"H": "Rep", "S": "Sen"}.get(h, ""), "district": ""}
                recs[pid] = rec
        return recs[pid]

    # The session's members with an id, for a name with none ("W. CROCKETT", a vote's "CROCKETT of Portland"): the one
    # member of that house (any house for a sponsor) with that last name, else with that first initial too.
    members_ = {}
    for pid in wanted_ids(tables):
        if pid in persons:
            r = person_record(pid, persons[pid], key, hint.get(pid))
            members_[pid] = (r["role"][:1].replace("R", "H"), {w for w in re.split(r"[- ]", (persons[pid].get("family") or r["last_name"]).lower()) if w},
                             (persons[pid].get("given") or r["first_name"] or "").lower()[:1])

    def match(name, h):
        nm = plain_name(re.sub(r"\s+of\s+.+$", "", name or ""))
        words = nm.lower().replace(".", " ").split()
        if not words:
            return None
        cands = [pid for pid, (house, fam, _) in members_.items() if set(words[-1].split("-")) & fam and (not h or house == h)]
        if len(cands) > 1 and len(words) > 1:
            cands = [pid for pid in cands if members_[pid][2] == words[0][:1]]
        return cands[0] if len(cands) == 1 else None

    # Each bill.
    bills, number = {}, {}
    for bid, b in tables["bills"].items():
        m = re.fullmatch(r"LD\s*0*(\d+)", b["identifier"].strip())
        if not m:
            continue
        number[bid] = f"LD{m.group(1)}"
    votes_of = {}
    vote_files = {}
    seq = sorted(tables["votes"].items(), key=lambda kv: (kv[1]["date"], kv[1]["org"], int(re.sub(r"\D", "", kv[1]["identifier"]) or 0)))
    for i, (vid, v) in enumerate(seq, 1):
        if v["bill"] not in number:
            continue
        h = house_of_vote.get(v["org"])
        if not h:
            continue
        rid = 1_000_000 * leg + i  # (an int, ordered by day, as LegiScan's roll_call_id)
        members = []
        for opt, name, pid in v["people"]:
            if not pid:
                ids = name_ids.get((h, name)) or set()
                pid = f"me:{h}:{name}" if name in torn_names else next(iter(ids)) if len(ids) == 1 else match(name, h) or f"me:{h}:{name}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"yes": 1, "no": 2}.get(opt, 3),
                            "vote_text": {"yes": "Yea", "no": "Nay"}.get(opt, "Absent")})
        c = v["counts"]
        rc = re.search(r"(\d+)", v["identifier"])
        desc = v["motion"] + (f" RC #{rc.group(1)}" if rc else "")
        roll = {"roll_call_id": rid, "bill_id": v["bill"], "date": v["date"], "desc": desc, "yea": c.get("yes", 0),
                "nay": c.get("no", 0), "nv": 0, "absent": c.get("other", 0),
                "total": c.get("yes", 0) + c.get("no", 0) + c.get("other", 0),
                "passed": 1 if v["result"] == "pass" else 0, "chamber": h, "chamber_id": 0, "identifier": v["identifier"]}
        vote_files[rid] = dict(roll, votes=members)
        votes_of.setdefault(v["bill"], []).append(roll)
    for bid, num in number.items():
        b = tables["bills"][bid]
        origin = {"lower": "H", "upper": "S"}.get(b["org"], "H")
        hist = history(b)
        texts, amendments = documents(b)
        sponsors = []
        # (Primaries first, then the cosponsors: Open States' file lists them in the reverse of the Legislature's order,
        # which LegiScan's copy keeps: 1,159 of 1,159 bills of 2025-26 with two or more, 850 of 850 of 2023-24.)
        sp = [s for s in b["sponsors"] if s[2]] + [s for s in b["sponsors"] if not s[2]][::-1]
        for k, (name, pid, primary, cls) in enumerate(sp, 1):
            if not pid:
                pid = match(name, "") or f"me:sponsor:{plain_name(name)}"
            p = person(pid, "", name)
            sponsors.append(dict(p, sponsor_type_id=1 if primary else 2, sponsor_order=k, committee_sponsor=0))
        last = max((a["date"] for a in hist), default="")
        rec = {"bill_id": bid, "change_hash": "", "session_id": session["session_id"], "session": session,
               "url": f"https://openstates.org/me/bills/{leg}/{num}/",
               "state_link": f"https://legislature.maine.gov/legis/bills/display_ps.asp?LD={num[2:]}&snum={leg}",
               "completed": 0, "status": 0, "status_date": last, "progress": [], "state": "ME", "state_id": 19,
               "bill_number": num, "bill_type": "B", "bill_type_id": "1", "body": origin, "body_id": 0,
               "current_body": next((a["chamber"] for a in reversed(hist) if a["chamber"] in ("H", "S")), origin),
               "current_body_id": 0, "title": title_case(b["title"]), "description": title_case(b["title"]), "pending_committee_id": 0,
               "committee": [], "referrals": [], "history": hist, "sponsors": sponsors, "sasts": [],
               "subjects": [{"subject_id": 0, "subject_name": s} for s in b["subject"]], "texts": texts,
               "votes": sorted(votes_of.get(bid, []), key=lambda r: r["roll_call_id"]), "amendments": amendments,
               "supplements": [], "calendar": [], "source": "openstates"}
        bills[num] = rec
    # Open States' Maine files leave out the citizens' initiatives (2023-24: LD 1610, 1611, 1677, 1772, 2232; 2025-26: LD
    # 1149, 1378, 2239): LegiScan's copy downloaded before the switch (data/me/legiscan/, kept) gives them, with their roll
    # calls and voters, as LegiScan's records. A later Legislature's initiatives are missing until another source is found
    # (states/me/NOTES.md).
    from states import legiscan_convert as L
    ls = L.folders(os.path.dirname(BASE)).get(key)
    for path in sorted(glob.glob(os.path.join(ls, "bill", "LD*.json"))) if ls else []:
        num = os.path.basename(path)[:-5]
        if num in bills:
            continue
        b = (read_json(path) or {}).get("bill") or {}
        if not b.get("history"):
            continue  # (an empty record: LegiScan's SLD 1223 of 2025, Open States' HLD 1223)
        bills[num] = dict(b, source="legiscan")
        for r in b.get("votes") or []:
            v = (read_json(os.path.join(ls, "vote", f"{r['roll_call_id']}.json")) or {}).get("roll_call")
            if not v:
                continue
            # (Each voter as the member Open States' records name, so a member is one person in the session's people:
            # two records for one senator left committee reports' signers unmatched, data_check 2026-12-17.)
            v = dict(v, votes=[dict(m) for m in v.get("votes") or []])
            vote_files[r["roll_call_id"]] = v
            for m in v["votes"]:
                p = (read_json(os.path.join(ls, "people", f"{m['people_id']}.json")) or {}).get("person")
                if not p:
                    continue
                same = match(p.get("name") or "", {"Sen": "S", "Rep": "H"}.get(p.get("role"), ""))
                if same:
                    m["people_id"] = same
                    person(same, {"Sen": "S", "Rep": "H"}.get(p.get("role"), ""), p.get("name") or "")
                elif str(m["people_id"]) not in recs:
                    recs[str(m["people_id"])] = p
    # The roll calls the Legislature's PDFs gave that Open States' file doesn't have yet (states/me/rollcalls.py, read the
    # same evening; Open States' copy wins once it has one: the same house and number, or day, LD and tally).
    from states.me import rollcalls as RC
    by_num, by_tally = set(), set()
    for v in tables["votes"].values():
        h = house_of_vote.get(v["org"])
        m = re.search(r"(\d+)", v["identifier"])
        if h and m:
            by_num.add((h, str(int(m.group(1)))))
        ld = re.fullmatch(r"LD\s*0*(\d+)", (tables["bills"].get(v["bill"]) or {}).get("identifier", "").strip())
        if h and ld:
            by_tally.add((h, v["date"], ld.group(1), v["counts"].get("yes", 0), v["counts"].get("no", 0)))
    # (Who sat in each house during the Legislature, by family and given name, as rollcalls.roster_match() reads them.)
    roster = [(pid, h, p.get("family") or (p.get("name") or "").split()[-1], p.get("given") or (p.get("name") or "").split()[0])
              for pid, p in persons.items() if (p.get("name") or "").split() for h in sorted(sat.get(pid) or ())]
    speaker = next((pid for pid, h, _, _ in roster if h == "H" and re.sub(r"\s+", " ", persons[pid].get("name") or "") == P.LEADERS["H"][0]), None)
    added = RC.merge(key, bills, vote_files, (by_num, by_tally), roster, speaker, person)
    if added:
        print(f"me {key}: {added} roll calls from the Legislature's PDFs that Open States' file doesn't have yet", flush=True)
    n = 0
    os.makedirs(out_dir, exist_ok=True)
    for kind, items in (("bill", {k: {"bill": v} for k, v in bills.items()}),
                        ("vote", {str(k): {"roll_call": v} for k, v in vote_files.items()}),
                        ("people", {re.sub(r"[^\w.-]", "_", pid.replace("ocd-person/", "")): {"person": p} for pid, p in recs.items()})):
        d = os.path.join(out_dir, kind)
        os.makedirs(d, exist_ok=True)
        keep = set()
        for name, obj in items.items():
            keep.add(f"{name}.json")
            n += write_if_changed(os.path.join(d, f"{name}.json"), obj)
        for f in os.listdir(d):
            if f.endswith(".json") and f not in keep:
                os.remove(os.path.join(d, f))
                n += 1
    upd = meta_in.get("updated_at") or ""
    try:
        t = datetime.fromisoformat(upd.replace("Z", "+00:00")).timestamp() if upd else 0
    except ValueError:
        t = 0
    meta = {"session": session, "source": "openstates", "file": meta_in.get("file") or "", "updated_at": upd,
            "dataset_date": upd[:10], "masterlist_time": t, "bills": {}, "version": VERSION}
    n += write_if_changed(os.path.join(out_dir, "meta.json"), meta)
    return n


def lines_file(key, tables):
    """data/me/openstates/<key>.json.gz in states/openstates_actions.py's shape (its merge() reads it when LegiScan's copy
    is the source)."""
    from states import openstates_actions as OSA
    bills = {}
    for b in tables["bills"].values():
        n = OSA.norm("me", b["identifier"])
        bills[n] = [[day[:10], {"lower": "H", "upper": "S", "executive": "G"}.get(org, ""), desc, ",".join(cls)]
                    for _, day, org, desc, cls in b["actions"]]
    m = tables.get("_meta") or {}
    OSA.save("me", key, bills, {"file": m.get("file") or "", "updated_at": m.get("updated_at") or "", "read": m.get("read") or "",
                                "session": str(legislature(key))})


def folders():
    """{session: folder} of the built sessions, as legiscan_convert.folders() gives LegiScan's: at least 100 bills, or any
    for a session starting this year or later."""
    out = {}
    this_year = date.today().year
    if not os.path.isdir(BASE):
        return out
    for name in os.listdir(BASE):
        f = os.path.join(BASE, name)
        if not (name.isdigit() and os.path.exists(os.path.join(f, "meta.json"))):
            continue
        n = len([x for x in os.listdir(os.path.join(f, "bill"))]) if os.path.isdir(os.path.join(f, "bill")) else 0
        if n >= (1 if int(name) >= this_year else 100):
            out[int(name)] = f
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- download

def wanted_ids(tables):
    ids = set()
    for v in tables["votes"].values():
        ids.update(pid for _, _, pid in v["people"] if pid)
    for b in tables["bills"].values():
        ids.update(s[1] for s in b["sponsors"] if s[1])
    return ids


def mark_incomplete():
    """data/me/incomplete (build_site.sh leaves the state off the site while it's there) only when this year's or last
    year's session has begun and was never downloaded."""
    path = os.path.join(P.DATA, "incomplete")
    have = set(folders())
    today = date.today()
    missing = []
    for key in sorted({P.session_of(y) for y in W.years(today)}):
        opens = date(key - 1, 12, 1)
        if key in have or not W.recent(key + 1, today) or today < opens or W.opening(key, any(k < key for k in have), today):
            continue
        missing.append(str(key))
    if missing:
        with open(path, "w") as f:
            f.write(" ".join(missing) + "\n")
        print(f"ME: incomplete ({' '.join(missing)})", flush=True)
    elif os.path.exists(path):
        os.remove(path)


def fetch(minutes=8):
    from states import openstates_actions as OSA
    deadline = time.time() + minutes * 60
    today = date.today()
    # (Its own record of the day's check: state.json is states/openstates_actions.py's, which the LegiScan job wrote in
    # the same folder that morning, so Maine's first run skipped its download, 2026-12-18.)
    sp = os.path.join(BASE, "source_state_v2.json")
    state = read_json(sp, {}) or {}
    files = state.setdefault("files", {})
    tries = state.get("tries") or {}
    checked = state.get("checked") == today.isoformat() or (tries.get("day") == today.isoformat() and tries.get("n", 0) >= 3)
    changed = []
    if checked:
        print("me: Open States checked today already", flush=True)
    elif not OSA.api_key():
        print("me: no Open States API key (OPENSTATES_API_KEY): the last copy stays", flush=True)
    else:
        state["tries"] = {"day": today.isoformat(), "n": (tries.get("n", 0) if tries.get("day") == today.isoformat() else 0) + 1}
        done = False
        try:
            sessions = OSA.sessions_of("me")
            done = True
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"me: Open States' session list didn't answer ({type(e).__name__}); the last copy stays", flush=True)
            sessions = []
        for s in sessions:
            key = key_of(s.get("identifier"))
            # (Open States leaves "classification" blank for Maine's regular sessions: read as primary, 2026-12-18.)
            if key is None or key + 1 < W.first_year(today) or (s.get("classification") or "primary") != "primary":
                continue
            dl = next((d for d in s.get("downloads") or [] if d.get("data_type") == "csv"), None)
            if not dl:
                continue
            name, upd = dl["url"].rsplit("/", 1)[-1], dl.get("updated_at") or ""
            have = files.get(str(key)) or {}
            if have.get("file") == name and have.get("updated_at") == upd and os.path.exists(tables_path(key)):
                print(f"me {key}: {name} unchanged", flush=True)
                continue
            if time.time() > deadline:
                print(f"me {key}: out of time; next run", flush=True)
                done = False
                break
            try:
                data = OSA.get(CSV_URL + urllib.parse.quote(name), timeout=600)
                tables = tables_from_zip(data)
            except (urllib.error.URLError, OSError, ValueError, zipfile.BadZipFile) as e:
                print(f"me {key}: {name} didn't download ({type(e).__name__}); the last copy stays", flush=True)
                done = False
                continue
            if not tables["bills"]:
                print(f"me {key}: {name} has no bills; the last copy stays", flush=True)
                continue
            read = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            tables["_meta"] = {"file": name, "updated_at": upd, "read": read, "end_date": s.get("end_date") or "",
                               "start_date": s.get("start_date") or ""}
            write_gz(tables_path(key), tables)
            lines_file(key, tables)
            files[str(key)] = {"file": name, "updated_at": upd, "read": read}
            changed.append(key)
            print(f"me {key}: {name} ({len(data) // 1_000_000} MB), {len(tables['bills'])} records, {len(tables['votes'])} roll calls", flush=True)
        # (Only when a session was found: a run that read none, as on 2026-12-18 when blank classifications were
        # skipped, mustn't stop the day's later runs.)
        if done and files:
            state["checked"] = today.isoformat()
    write_if_changed(sp, state)
    # Every saved session's folder, made again from its tables (only changed files are written): new tables, a new
    # VERSION here, or people.json filled in.
    keys = sorted(int(m.group(1)) for f in (os.listdir(BASE) if os.path.isdir(BASE) else [])
                  if (m := re.fullmatch(r"tables_(\d+)\.json\.gz", f)))
    all_tables = {k: read_json(tables_path(k)) for k in keys}
    ids = set().union(*(wanted_ids(t) for t in all_tables.values() if t)) if all_tables else set()
    if not os.path.exists(PEOPLE_CSV):
        try:
            body = OSA.get(PEOPLE_URL)
            if body.startswith(b"id,"):
                with open(PEOPLE_CSV, "wb") as f:
                    f.write(body)
        except (urllib.error.URLError, OSError):
            pass
    db = refresh_people(ids, deadline + 120)
    for k, t in all_tables.items():
        if t:
            n = build(k, t, db)
            print(f"me {k}: folder {folder(k)}: {n} files written", flush=True)
    mark_incomplete()


def main(argv):
    minutes = 8
    if "--minutes" in argv:
        minutes = float(argv[argv.index("--minutes") + 1])
    if "--from-zip" in argv:
        # Local test: python3 states/me/openstates_source.py --from-zip 2025 /path/ME_132_csv_....zip [end_date]
        i = argv.index("--from-zip")
        key, path = int(argv[i + 1]), argv[i + 2]
        end = argv[i + 3] if len(argv) > i + 3 and re.fullmatch(r"\d{4}-\d\d-\d\d", argv[i + 3]) else ""
        tables = tables_from_zip(open(path, "rb").read())
        tables["_meta"] = {"file": os.path.basename(path), "updated_at": "", "read": "local", "end_date": end}
        write_gz(tables_path(key), tables)
        lines_file(key, tables)
        print(f"me {key}: {len(tables['bills'])} records from {path}")
        return
    if "--build" in argv:
        keys = sorted(int(m.group(1)) for f in os.listdir(BASE) if (m := re.fullmatch(r"tables_(\d+)\.json\.gz", f)))
        tables = {k: read_json(tables_path(k)) for k in keys}
        db = refresh_people(set().union(*(wanted_ids(t) for t in tables.values())), time.time() + minutes * 60) \
            if "--people" in argv else people_db()
        for k in keys:
            print(f"me {k}: {build(k, tables[k], db)} files written")
        return
    fetch(minutes)


if __name__ == "__main__":
    main(sys.argv[1:])
