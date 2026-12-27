#!/usr/bin/env python3
"""What the states built from Open States' public-domain CSV bulk files share (Maine's states/me/openstates_source.py
since 2026-12-17, Rhode Island's states/ri/openstates_source.py since 2026-12-27): reading a file's tables into a compact
dict, and who each Open States person id is.

- tables_of() / tables_from_zip(): {"bills": {ocd-bill id: {identifier, title, abstract, classification, subject, org,
  session, actions [[order, date, org class, description, classifications]], sponsors [[name, person id, primary,
  classification]], versions [[note, classification, date, [urls]]]}}, "votes": {ocd-vote id: {identifier, motion, date,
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
