#!/usr/bin/env python3
"""What the states built from Open States' public-domain CSV bulk files share (Maine's states/me/openstates_source.py
since 2026-12-17, Rhode Island's states/ri/openstates_source.py since 2026-12-27): reading a file's tables into a compact
dict, and who each Open States person id is.

- tables_of() / tables_from_zip(): {"bills": {ocd-bill id: {identifier, title, abstract, classification, subject, org,
  session, actions [[order, date, org class, description, classifications]], sponsors [[name, person id, primary,
  classification]], versions [[note, classification, date, [urls]]], related [[identifier, relation type]] where the file
  has them}}, "votes": {ocd-vote id: {identifier, motion, date,
  result, org, bill, counts {option: n}, people [[option, name, person id]]}}}. An action's or vote's org is its
  organization's classification ("lower", "upper", "executive"; a committee's is its parent's, else "legislature").
- people.json in the state's openstates folder: {"_meta": {"listing", "listed"}, "people": {id: {name, given, family,
  party [{name, start_date, end_date}], roles [{type, district, start_date, end_date}], sha, from}}}, from the Open
  States people repository on GitHub (github.com/openstates/people, public domain: data/<st>/legislature/ and
  data/<st>/retired/, one YAML file a person, read once and again only when GitHub's listing shows it changed; the
  listing at most weekly, sooner when an id is missing), else Open States' list of current legislators (a CSV copy).
"""
import ast, csv, gzip, io, json, os, re, time, urllib.error, urllib.request, zipfile

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
GITHUB_LIST = "https://api.github.com/repos/openstates/people/contents/data/{st}/{sub}"
LIST_EVERY = 7 * 86400   # GitHub's listing of the people files at most weekly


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
    """The tables a state needs from a CSV export, compact. opener(suffix) -> a text stream or None."""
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
    for a in rows("_bill_abstracts.csv"):
        b = bills.get(a["bill_id"])
        if b is not None and a.get("abstract") and not b.get("abstract"):
            b["abstract"] = a["abstract"]
    for r in rows("_bill_related_bills.csv"):
        b = bills.get(r["bill_id"])
        if b is not None:
            b.setdefault("related", []).append([r.get("identifier") or "", r.get("relation_type") or ""])
    for a in rows("_bill_actions.csv"):
        b = bills.get(a["bill_id"])
        if b is not None:
            b["actions"].append([int(a.get("order") or 0), a.get("date") or "", org_class(a.get("organization_id")),
                                 a.get("description") or "", lst(a.get("classification"))])
    for b in bills.values():
        b["actions"].sort(key=lambda x: x[0])
    for s in rows("_bill_sponsorships.csv"):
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


def wanted_ids(tables):
    """Every person id a session's roll calls and sponsorships name."""
    ids = set()
    for v in tables["votes"].values():
        ids.update(pid for _, _, pid in v["people"] if pid)
    for b in tables["bills"].values():
        ids.update(s[1] for s in b["sponsors"] if s[1])
    return ids


# ---------------------------------------------------------------- people

def people_db(base):
    return read_json(os.path.join(base, "people.json"), {}) or {}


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


def refresh_people(st, base, people_csv, wanted, deadline):
    """people.json for every id in `wanted`: a person's YAML from the Open States people repository when it's new or
    changed (GitHub's listing, read at most weekly while someone is missing or changed), else the current-legislators
    CSV (people_csv). Returns the database."""
    db = people_db(base)
    meta = db.setdefault("_meta", {})
    persons = db.setdefault("people", {})
    missing = [i for i in wanted if i.startswith("ocd-person/") and i not in persons]
    listing = meta.get("listing") or {}
    if (missing or time.time() - (meta.get("listed") or 0) > LIST_EVERY) and time.time() - (meta.get("listed") or 0) > 3600:
        got = {}
        try:
            for sub in ("legislature", "retired"):
                for f in json.loads(github_get(GITHUB_LIST.format(st=st, sub=sub))):
                    m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.yml$", f.get("name") or "")
                    if m:
                        got["ocd-person/" + m.group(1)] = [f["download_url"], f.get("sha") or ""]
            listing, meta["listing"], meta["listed"] = got, got, time.time()
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"{st} people: GitHub's listing didn't answer ({type(e).__name__}); kept the last", flush=True)
    n = 0
    for pid in sorted(set(wanted)):
        url, sha = (listing.get(pid) or [None, None])
        have = persons.get(pid) or {}
        if not url or (have.get("sha") == sha and have.get("from") == "yaml"):
            continue
        if time.time() > deadline:
            print(f"{st} people: out of time; the rest next run", flush=True)
            break
        try:
            p = parse_yaml(github_get(url).decode("utf-8", "replace"))
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"{st} people: {pid} didn't download ({type(e).__name__})", flush=True)
            continue
        p.update({"sha": sha, "from": "yaml"})
        persons[pid] = p
        n += 1
        time.sleep(0.2)
    # The current list for anyone GitHub's files don't give (a member added since the last listing).
    try:
        rows = list(csv.DictReader(open(people_csv, encoding="utf-8")))
    except OSError:
        rows = []
    for r in rows:
        if r.get("id") and r["id"] not in persons:
            persons[r["id"]] = {"name": r.get("name") or "", "given": r.get("given_name") or "", "family": r.get("family_name") or "",
                                "party": [{"name": r.get("current_party") or ""}], "from": "csv",
                                "roles": [{"type": r.get("current_chamber") or "", "district": r.get("current_district") or ""}]}
    if n or missing:
        print(f"{st} people: {n} read from the Open States people repository; {len([i for i in missing if i not in persons])} still unknown", flush=True)
    write_if_changed(os.path.join(base, "people.json"), db)
    return db


# ---------------------------------------------------------------- LegiScan-shaped folders (Rhode Island, Tennessee)

PARTY = {"Democratic": "D", "Republican": "R", "Independent": "I", "Green": "G", "Libertarian": "L"}


def clean(t):
    return re.sub(r"\s+", " ", (t or "").replace("\xa0", " ")).strip()


def person_record(pid, p, lo, hi, house_hint):
    """LegiScan's person shape for one Open States person in the legislature sitting from day lo to day hi: the seat
    held then (the house voted in first, where the files give two), the party then."""
    roles = [r for r in p.get("roles") or [] if r.get("type") in ("lower", "upper")]
    within = [r for r in roles if (r.get("start_date") or "0000") <= hi and (r.get("end_date") or "9999") >= lo]
    voted = {"H": "lower", "S": "upper"}.get(house_hint)
    within.sort(key=lambda r: (r.get("type") == voted, r.get("start_date") or ""))
    role = (within[-1:] or [r for r in roles if r.get("type") == voted][-1:] or roles[-1:] or [{}])[0]
    house = {"lower": "H", "upper": "S"}.get(role.get("type")) or house_hint or ""
    d = role.get("district") or ""
    district = f"{house}D-{int(d):03d}" if d.isdigit() and house else ""
    parties = [x for x in p.get("party") or [] if (x.get("start_date") or "0000") <= hi and (x.get("end_date") or "9999") >= lo] or (p.get("party") or [])[-1:]
    party = PARTY.get((parties[-1] if parties else {}).get("name") or "", "")
    name = clean(p.get("name"))
    first, last = p.get("given") or "", p.get("family") or ""
    if not last and name:
        last = name.split()[-1]
    if not first and name:
        first = name.split()[0]
    return {"people_id": pid, "name": name, "first_name": first, "middle_name": "", "last_name": last, "suffix": "",
            "nickname": "", "party": party, "role": {"H": "Rep", "S": "Sen"}.get(house, ""), "district": district}


def sat_in(persons, lo, hi):
    """{person id: {"H", "S"}}: the houses each person held a seat in between days lo and hi."""
    return {pid: {{"lower": "H", "upper": "S"}[r["type"]] for r in p.get("roles") or [] if r.get("type") in ("lower", "upper")
                  and (r.get("start_date") or "0000") <= hi and (r.get("end_date") or "9999") >= lo} for pid, p in persons.items()}


def write_folder(out_dir, bills, vote_files, recs, session, meta_in, version):
    """The LegiScan-shaped folder (meta.json, bill/<number>.json, vote/<id>.json, people/<id>.json), each file written only
    when it changed, files no longer made removed. Returns the number of files written or removed."""
    from datetime import datetime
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
            "dataset_date": upd[:10], "masterlist_time": t, "bills": {}, "version": version}
    return n + write_if_changed(os.path.join(out_dir, "meta.json"), meta)


def folders(base):
    """{session: folder} of the built sessions under base, as legiscan_convert.folders() gives LegiScan's: at least 100
    bills, or any for a session starting this year or later."""
    from datetime import date
    out = {}
    this_year = date.today().year
    if not os.path.isdir(base):
        return out
    for name in os.listdir(base):
        f = os.path.join(base, name)
        if not (name.isdigit() and os.path.exists(os.path.join(f, "meta.json"))):
            continue
        n = len(os.listdir(os.path.join(f, "bill"))) if os.path.isdir(os.path.join(f, "bill")) else 0
        if n >= (1 if int(name) >= this_year else 100):
            out[int(name)] = f
    return dict(sorted(out.items()))


def tables_path(base, key):
    return os.path.join(base, f"tables_{key}.json.gz")


def lines_file(st, key, tables, session_name):
    """data/<st>/openstates/<key>.json.gz in states/openstates_actions.py's shape (its merge() reads it while LegiScan's
    copy is the source)."""
    from states import openstates_actions as OSA
    bills = {}
    for b in tables["bills"].values():
        bills[OSA.norm(st, b["identifier"])] = [[day[:10], {"lower": "H", "upper": "S", "executive": "G"}.get(org, ""), desc, ",".join(cls)]
                                                for _, day, org, desc, cls in b["actions"]]
    m = tables.get("_meta") or {}
    OSA.save(st, key, bills, {"file": m.get("file") or "", "updated_at": m.get("updated_at") or "", "read": m.get("read") or "",
                              "session": session_name})


def fetch_files(st, base, key_of, wanted, deadline, skip=None, special_of=None):
    """Once a day, the jurisdiction's sessions (one API request) and each wanted regular session's CSV file when its name or
    "updated_at" changed: its tables saved (tables_<key>.json.gz) and the history-lines file written. key_of(identifier)
    -> our session key or None; wanted(key) -> bool; skip(identifier, all identifiers) -> bool, a file another one
    covers (Oklahoma's odd year's, once the even year's holds the whole Legislature); special_of(identifier) -> the
    regular session's key a special session belongs to, or None: its file saved as tables_<identifier>.json.gz when
    wanted(that key), with no history-lines file (saved_specials()). A failed download keeps the last copy."""
    import urllib.parse
    from datetime import date, datetime, timezone
    from states import openstates_actions as OSA
    today = date.today()
    sp = os.path.join(base, "source_state.json")
    state = read_json(sp, {}) or {}
    files = state.setdefault("files", {})
    tries = state.get("tries") or {}
    if state.get("checked") == today.isoformat() or (tries.get("day") == today.isoformat() and tries.get("n", 0) >= 3):
        print(f"{st}: Open States checked today already", flush=True)
        return
    if not OSA.api_key():
        print(f"{st}: no Open States API key (OPENSTATES_API_KEY): the last copy stays", flush=True)
        return
    state["tries"] = {"day": today.isoformat(), "n": (tries.get("n", 0) if tries.get("day") == today.isoformat() else 0) + 1}
    done = False
    try:
        sessions = OSA.sessions_of(st)
        done = True
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"{st}: Open States' session list didn't answer ({type(e).__name__}); the last copy stays", flush=True)
        sessions = []
    idents = {s.get("identifier") for s in sessions}
    for s in sessions:
        ident = s.get("identifier") or ""
        sp_of = special_of(ident) if special_of else None
        if sp_of is not None:
            if not wanted(sp_of) or not re.fullmatch(r"\w+", ident):
                continue
            key = ident  # (a special session: its file named by Open States' identifier)
        else:
            key = key_of(ident)
            if key is None or not wanted(key) or (s.get("classification") or "primary") != "primary":
                continue
            if skip and skip(ident, idents):
                continue
        dl = next((d for d in s.get("downloads") or [] if d.get("data_type") == "csv"), None)
        if not dl:
            continue
        name, upd = dl["url"].rsplit("/", 1)[-1], dl.get("updated_at") or ""
        have = files.get(str(key)) or {}
        if have.get("file") == name and have.get("updated_at") == upd and os.path.exists(tables_path(base, key)):
            print(f"{st} {key}: {name} unchanged", flush=True)
            continue
        if time.time() > deadline:
            print(f"{st} {key}: out of time; next run", flush=True)
            done = False
            break
        try:
            data = OSA.get("https://data.openstates.org/csv/latest/" + urllib.parse.quote(name), timeout=600)
            tables = tables_from_zip(data)
        except (urllib.error.URLError, OSError, ValueError, zipfile.BadZipFile) as e:
            print(f"{st} {key}: {name} didn't download ({type(e).__name__}); the last copy stays", flush=True)
            done = False
            continue
        if not tables["bills"]:
            print(f"{st} {key}: {name} has no bills; the last copy stays", flush=True)
            continue
        read = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tables["_meta"] = {"file": name, "updated_at": upd, "read": read, "end_date": s.get("end_date") or "",
                           "start_date": s.get("start_date") or ""}
        write_gz(tables_path(base, key), tables)
        if sp_of is None:
            lines_file(st, key, tables, s.get("identifier") or "")
        files[str(key)] = {"file": name, "updated_at": upd, "read": read}
        print(f"{st} {key}: {name} ({len(data) // 1_000_000} MB), {len(tables['bills'])} records, {len(tables['votes'])} roll calls", flush=True)
    if done and files:
        state["checked"] = today.isoformat()
    write_if_changed(sp, state)


def saved_specials(base):
    """{Open States' identifier: tables} of every saved special session (fetch_files()' special_of)."""
    keys = sorted(m.group(1) for f in (os.listdir(base) if os.path.isdir(base) else [])
                  if (m := re.fullmatch(r"tables_(\w*[A-Z]\w*)\.json\.gz", f)))
    return {k: read_json(tables_path(base, k)) for k in keys}


def special_folders(base):
    """[(session record, folder)] of the special sessions built under base/special/ (as legiscan_convert's
    special_folders() gives LegiScan's)."""
    out = []
    root = os.path.join(base, "special")
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        meta = read_json(os.path.join(root, name, "meta.json"), {}) or {}
        if meta.get("session") and os.path.isdir(os.path.join(root, name, "bill")) and os.listdir(os.path.join(root, name, "bill")):
            out.append((meta["session"], os.path.join(root, name)))
    return out


def saved_tables(base):
    """{key: tables} of every saved session."""
    keys = sorted(int(m.group(1)) for f in (os.listdir(base) if os.path.isdir(base) else [])
                  if (m := re.fullmatch(r"tables_(\d+)\.json\.gz", f)))
    return {k: read_json(tables_path(base, k)) for k in keys}
