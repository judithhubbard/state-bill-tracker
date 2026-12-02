#!/usr/bin/env python3
"""A South Carolina legislator's party from the State Election Commission's candidate records, for members the
Legislature's own pages give none (scstatehouse.gov shows party only for sitting members and members-elect: a former
member's page says "Home County: ..."; states/sc/NOTES.md).

Source: the Election Commission's Candidate Tracking (https://vrems.scvotes.sc.gov/Candidate/, linked from each election
on scvotes.gov; no robots.txt, answering 404 on 2026-12-01): for each statewide general election and each special
election, every candidate for the State House and State Senate with party and status ("Elected", "Defeated in Election"
...). Read: the election lists (/Candidate/GetElections?electionType=General|Special&year=2024, JSON), each election's
offices (the search page's office menu) and the candidates elected to the House or the Senate (a POST of the page's own
search form, by office). A few older special elections never had their winner marked "Elected" (House District 97 of
2022: both general-election candidates still "Active"); for a seat with no one elected, its "Active" candidates are kept,
and the member's last name picks among them. One request at a time, a second apart. Primaries, presidential preference
primaries and local elections are left out.

What's read is kept: states/sc/elections.json (in git: every general election from 2018 and special election from 2019,
read 2026-12-01) and data/sc/elections.json (what later runs read, in the download's cache). An election is read again
only until 30 days after its day (results are certified within days); the lists of elections at most weekly, and only
when a member is still without a party.

party(house, district, name, by=None): the party ("Republican", "Democratic", ...) of the winner of the latest election
for that seat, on or before the day `by` ("2024-12-31"), whose last name is the member's; None when no such winner. A seat
alone never decides: a member who left mid-term and the winner of the special election after them share the seat.
lookup(wants): the same for a list of (house, district, name, by), asking the Election Commission for elections not yet
read when one of them has no answer (contacts.py calls it).
Usage: python3 states/sc/elections.py [first year]   (reads every election from that year, default 2018, into the seed)
"""
import html, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(HERE, "elections.json")
CACHE = os.path.normpath(os.path.join(HERE, "..", "..", "data", "sc", "elections.json"))
SITE = "https://vrems.scvotes.sc.gov/Candidate/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
DELAY = 1.0
OFFICES = {"State House of Representatives": "H", "State Senate": "S"}
SKIP = re.compile(r"primary|\bPPP\b|runoff", re.I)
PARTIES = {"Democratic": "Democratic", "Republican": "Republican", "Libertarian": "Libertarian",
           "Petition": "Independent", "Nonpartisan": "Independent"}
SUFFIX = re.compile(r",?\s+(Jr\.?|Sr\.?|II|III|IV|V)$", re.I)
LAST = [0.0]
TODAY = date.today()


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def saved():
    """The seed and the cache together: {"elections": {id: {...}}, "lists": {"General:2024": day}}."""
    out = {"elections": {}, "lists": {}}
    for d in (load(SEED), load(CACHE)):
        out["elections"].update(d.get("elections") or {})
        out["lists"].update(d.get("lists") or {})
    return out


def last_name(name):
    n = unicodedata.normalize("NFKD", html.unescape(name or "")).encode("ascii", "ignore").decode()
    n = re.sub(r'"[^"]*"|\([^)]*\)', " ", n)
    n = re.sub(r"^(?:Representative|Senator|Rep\.|Sen\.|Dr\.)\s+", "", n.strip())
    n = SUFFIX.sub("", n.strip()).strip(" ,")
    words = n.replace(",", " ").split()
    return re.sub(r"[^a-z]", "", words[-1].lower()) if words else ""


def party(house, district, name, by=None, data=None):
    data = data or saved()
    want, seat = last_name(name), f"{house}:{int(district)}" if str(district).isdigit() else None
    if not want or not seat:
        return None
    for eid, e in sorted(data["elections"].items(), key=lambda kv: kv[1].get("date") or "", reverse=True):
        if by and (e.get("date") or "") > by:
            continue
        for who, p in (e.get("winners") or {}).get(seat, []):
            if last_name(who) == want:
                return PARTIES.get(p, p) or None
    return None


def get(path, form=None):
    wait = LAST[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    LAST[0] = time.time()
    data, headers = None, {"User-Agent": AGENT}
    if form is not None:
        bnd = "----statebilltracker" + str(int(time.time() * 1000))
        data = ("".join(f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in form.items())
                + f"--{bnd}--\r\n").encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={bnd}"
    req = urllib.request.Request(SITE + path, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read().decode("utf-8", "replace")


def cells(row):
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]


def read_election(eid):
    """{"H:98": [["Greg Ford", "Republican"]], ...}: the House and Senate candidates the election shows as elected (else,
    for a seat with none, as "Active")."""
    page = get(f"CandidateSearch?electionId={eid}")
    menu = re.search(r'id="SelectedOffice".*?</select>', page, re.S)
    offices = [(v, OFFICES[t.strip()]) for v, t in re.findall(r'<option value="(\d+)">([^<]*)', menu.group(0) if menu else "")
               if t.strip() in OFFICES]
    out, active = {}, {}
    for value, house in offices:
        res = get("CandidateSearch/", {"ElectionId": eid, "SelectedOffice": value, "SelectedCandidateStatus": "All",
                                       "CandidateFirstName": "", "CandidateLastName": "", "SelectedPoliticalParty": "All",
                                       "SelectedFilingLocation": "All"})
        if 'id="gridCandidateSearch"' not in res:
            raise ValueError(f"election {eid}: no candidate table")
        for row in re.findall(r"<tr data-index.*?</tr>", res, re.S):
            c = cells(row)
            d = re.search(r"District (\d+)", c[0]) if c else None
            if d and len(c) >= 7 and c[6] in ("Elected", "Active"):
                (out if c[6] == "Elected" else active).setdefault(f"{house}:{int(d.group(1))}", []).append([c[2], c[4]])
    for seat, rows in active.items():
        out.setdefault(seat, rows)
    return out


def refresh(first_year, data, force=False, write=True):
    """Read the lists of elections from first_year and every House or Senate election not yet read (or read within 30
    days of its day). Returns the number of elections read; data (as saved()) is updated and the cache written."""
    cache = load(CACHE) or {}
    cache.setdefault("elections", {})
    cache.setdefault("lists", {})
    todo, read = [], 0
    for kind in ("General", "Special"):
        try:
            years = [y["electionYear"] for y in json.loads(get(f"GetYearsByElectionType?electionType={kind}"))]
        except (OSError, ValueError, KeyError, urllib.error.URLError) as e:
            print(f"elections: {kind} years: {e}", flush=True)
            continue
        for y in sorted(int(y) for y in years if int(y) >= first_year):
            key = f"{kind}:{y}"
            try:
                items = json.loads(get(f"GetElections?electionType={kind}&year={y}"))
            except (OSError, ValueError, urllib.error.URLError) as e:
                print(f"elections: {key}: {e}", flush=True)
                continue
            cache["lists"][key] = data["lists"][key] = TODAY.isoformat()
            for e in items:
                name, day = e.get("electionName") or "", (e.get("electionDate") or "")[:10]
                if SKIP.search(name) or not day or day > TODAY.isoformat():
                    continue
                if kind == "Special" and not re.search(r"House|Senate", name, re.I):
                    continue
                old = data["elections"].get(str(e["electionId"]))
                if old and not force and old.get("read", "") > (date.fromisoformat(day) + timedelta(days=30)).isoformat():
                    continue
                todo.append((str(e["electionId"]), name, day))
    for eid, name, day in todo:
        try:
            winners = read_election(eid)
        except (OSError, ValueError, urllib.error.URLError) as e:
            print(f"elections: {eid} {name}: {e}", flush=True)
            continue
        rec = {"name": name, "date": day, "read": TODAY.isoformat(), "winners": winners}
        cache["elections"][eid] = data["elections"][eid] = rec
        read += 1
        print(f"elections: {day} {name}: {sum(len(v) for v in winners.values())} elected", flush=True)
    if write and os.path.isdir(os.path.dirname(CACHE)):
        tmp = CACHE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=0, sort_keys=True)
        os.replace(tmp, CACHE)
    return read


def lookup(wants, first_year):
    """[(house, district, name, by)] -> {same tuple: party or None}. Asks the Election Commission only when one has no
    answer from what's saved, and then at most weekly (the lists' read days)."""
    data = saved()
    out = {w: party(*w, data=data) for w in wants}
    missing = [w for w, p in out.items() if not p]
    lists = [d for k, d in data["lists"].items() if int(k.split(":")[1]) >= first_year]
    if missing and (not lists or min(lists) <= (TODAY - timedelta(days=7)).isoformat()):
        try:
            refresh(first_year, data)
        except Exception as e:  # never hold the contacts back
            print(f"elections: {type(e).__name__}: {e}", flush=True)
        out.update({w: party(*w, data=data) for w in missing})
    return out


if __name__ == "__main__":
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 2018
    seed = load(SEED) or {}
    data = {"elections": dict(seed.get("elections") or {}), "lists": dict(seed.get("lists") or {})}
    n = refresh(first, data, write=False)
    seed = {"_note": "states/sc/elections.py: the State Election Commission's candidate records (vrems.scvotes.sc.gov), "
                     "the House and Senate candidates each general and special election shows as elected. Used by "
                     "contacts.py and convert.py for members scstatehouse.gov gives no party.",
            "elections": data["elections"], "lists": data["lists"]}
    with open(SEED, "w", encoding="utf-8") as f:
        json.dump(seed, f, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"{SEED}: {len(data['elections'])} elections ({n} read now)")
