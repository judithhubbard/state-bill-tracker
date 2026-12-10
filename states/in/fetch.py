#!/usr/bin/env python3
"""Download Indiana's bills from the General Assembly's API (MyIGA API 2.0, https://api.iga.in.gov; documented at
https://docs.api.iga.in.gov). Every request carries the key (header x-api-key, from the INDIANA_API_KEY environment
variable or ~/.indiana_api_key) and a User-Agent starting "iga-api-client-", as the API asks. The key is a header, never
part of an address, and no message prints headers. The API answers 403 both for a bad key ("Invalid API key") and for a
path that doesn't exist ("The resource you requested does not exist"): only the first stops the run.

- Sessions: the session list (GET /): one regular session a year (long in odd years, short in even ones); special
  sessions ("2022ss1") are left out (2015-22's are in the light files: states/in/light.py's specials()).
- Each regular session's bill list (/<year>/bills: every bill and resolution, one answer) into data/in/<year>/bills.json,
  every action of the session in one answer (/<year>/bill-actions: date, legislative day, sequence, chamber, the
  committee of a referral, description) into actions.json, and every roll call's tally (/<year>/rollcalls: chamber,
  number, the version, amendment or motion voted on, yeas and nays) into rollcalls.json.
- Each House and Senate bill and joint resolution (HB, SB, HJ, SJ; joint resolutions propose constitutional amendments,
  among other things; simple and concurrent resolutions are left out): its detail (/<year>/bills/<hb1001>: title,
  short description, authors, coauthors, sponsors and cosponsors with their legislator links, conferees and advisors,
  motions, every version with its digest, every roll call), with its actions from actions.json (as "actions", sorted by
  date and sequence), into data/in/<year>/bills/<HB1001>.json.
- The legislators (/<year>/legislators, then each one's detail: chamber, district, party, committees) into
  legislators.json, and the standing committees (each one's members, chair, vice chair, ranking minority member and
  assigned bills) into committees.json. The API has no emails, phones, offices or leadership posts.
- This year's and next year's committee agendas (agendas()) and the House's and Senate's daily calendars from today on
  (calendars(): /<year>/calendars?minDate=today, then each edition not yet read) into agendas.json and calendars.json.

Members' votes: the API's roll calls carry tallies only; each one's ?format=pdf answer redirects to
iga.in.gov/pdf-documents/..., which serves only the website's script page, not the PDF. So no member-by-member votes.

A bill's detail is read again when its fingerprint changes (its list entry, its actions and its roll calls; kept in
data/in/<year>/state.json) or the bill list's minUpdateDatetime filter names it. Sessions from last year on are checked
every run (three requests; a veto is overridden in the next year's session); an earlier one, once complete, is skipped.
Legislators and committees: this year's every run, an earlier year's once. One request at a time, 0.6 seconds apart.
FETCH_MINUTES (set by the workflow) stops the run five minutes before it with everything saved.
Usage: python3 states/in/fetch.py [first_year]   (default: the shared window's first year, states/window.py: this year and
the four before, not before 2023; through the newest listed session)
"""
import hashlib, json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

API = "https://api.iga.in.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "in"))
AGENT = "iga-api-client-statebilltracker (statebilltracker.org; contact via statebilltracker.org)"
YEAR = date.today().year
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else W.first_year()
KINDS = ("HB", "SB", "HJ", "SJ")
GAP = 0.6
START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
INCOMPLETE = set()
FAILS = Counter()
STATS = {"requests": 0, "last": 0.0}


class Refused(Exception):
    """The API turned the key away (401, 403 "Invalid API key") or asked us to slow down (429): stop the run."""


class OutOfTime(Exception):
    pass



def _seq(v):
    """An action's sequence number; 2015-17's records have some "NaN" (they sort by date, then last)."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return 10 ** 6

def out_of_time():
    return bool(BUDGET) and time.time() - START > BUDGET


def key():
    k = os.environ.get("INDIANA_API_KEY") or ""
    if not k:
        try:
            with open(os.path.expanduser("~/.indiana_api_key")) as f:
                k = f.read()
        except OSError:
            pass
    return k.strip()


def progress():
    n = STATS["requests"]
    if n % 100 == 0:
        print(f"{n} requests, {round((time.time() - START) / 60)} min"
              + (f"; failures {dict(FAILS)}" if FAILS else "; no failures"), flush=True)


def get(path):
    """One API answer as JSON (path like "/2026/bills"); None when it fails. At most 3 attempts, 30-second timeouts."""
    if out_of_time():
        raise OutOfTime()
    for attempt in range(3):
        wait = STATS["last"] + GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        STATS["requests"] += 1
        progress()
        cause = None
        try:
            req = urllib.request.Request(API + path, headers={"x-api-key": key(), "User-Agent": AGENT,
                                                             "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            STATS["last"] = time.time()
            return json.loads(body)
        except urllib.error.HTTPError as e:
            STATS["last"] = time.time()
            text = e.read()[:500].decode("utf-8", "replace")
            if e.code == 401 or (e.code == 403 and "invalid api key" in text.lower()):
                raise Refused(f"{path}: HTTP {e.code} (the key was refused)")
            if e.code == 429:
                raise Refused(f"{path}: HTTP 429 (too many requests)")
            if e.code in (403, 404):  # 403 "does not exist" is this API's not-found
                FAILS["not found"] += 1
                print(f"{path}: not found ({e.code})", flush=True)
                return None
            cause = f"HTTP {e.code}"
        except ValueError:
            STATS["last"] = time.time()
            cause = "not JSON"
        except (OSError, TimeoutError) as e:  # never str(e) with headers; urllib's messages don't carry them
            STATS["last"] = time.time()
            cause = type(e).__name__
        FAILS[cause] += 1
        print(f"{path}: {cause}" + ("; trying again" if attempt < 2 else "; giving up"), flush=True)
        if attempt < 2:
            time.sleep(5 * (attempt + 1))
    return None


def save(path, data):
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def sessions():
    """Regular session years listed by the API, e.g. [2009, ..., 2026]."""
    d = get("/")
    if not isinstance(d, dict):
        return []
    years = []
    for s in d.get("sessions") or []:
        name = (s.get("link") or "").strip("/")
        if name.isdigit():
            years.append(int(name))
    return sorted(years)


def fingerprint(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()


# Light history (states/in/light.py) sets this: a bill the API answers empty is built from the session's list and actions.
LIST_FALLBACK = False


def bills(year):
    """The session's lists, then each bill whose fingerprint changed. Returns True when every wanted bill is saved."""
    folder = os.path.join(DATA, str(year))
    os.makedirs(os.path.join(folder, "bills"), exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = load(state_path, {})
    if int(str(year)[:4]) < YEAR - 1 and state.get("complete"):  # (a special session's is "2022ss1")
        print(f"{year}: complete, skipped", flush=True)
        return True
    run_start = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    listing = get(f"/{year}/bills")
    actions = get(f"/{year}/bill-actions")
    rolls = get(f"/{year}/rollcalls")
    # Only data never read holds Indiana off the site: once a year's first copy is whole ("complete"), a failed
    # refresh keeps the last copies.
    if not (isinstance(listing, dict) and isinstance(listing.get("items"), list) and listing["items"]):
        print(f"{year}: bill list unreadable; kept the last copies", flush=True)
        if not state.get("complete"):
            INCOMPLETE.add(f"{year}:list")
        return False
    if not (isinstance(actions, dict) and isinstance(actions.get("items"), list)):
        print(f"{year}: actions unreadable; kept the last copies", flush=True)
        if not state.get("complete"):
            INCOMPLETE.add(f"{year}:actions")
        return False
    if not (isinstance(rolls, dict) and isinstance(rolls.get("items"), list)):
        print(f"{year}: roll calls unreadable; kept the last copies", flush=True)
        if not os.path.exists(os.path.join(folder, "rollcalls.json")):
            INCOMPLETE.add(f"{year}:rollcalls")
        rolls = load(os.path.join(folder, "rollcalls.json"), {"items": []})
    else:
        save(os.path.join(folder, "rollcalls.json"), rolls)
    save(os.path.join(folder, "bills.json"), listing)
    save(os.path.join(folder, "actions.json"), actions)
    if actions.get("total_count") not in (None, len(actions["items"])):
        print(f"{year}: actions say {actions['total_count']} but hold {len(actions['items'])}", flush=True)
        INCOMPLETE.add(f"{year}:actions")
    by_bill = defaultdict(list)
    for a in actions["items"]:
        by_bill[((a.get("billName") or {}).get("billName") or "").upper()].append(a)
    rolls_by_bill = defaultdict(list)
    for r in rolls.get("items") or []:
        rolls_by_bill[(r.get("target") or "").split(".")[0].upper()].append(r)
    # Bills the API itself says changed since the last run (a day's overlap); added to the fingerprint check.
    named = set()
    if state.get("lastRun"):
        since = (datetime.fromisoformat(state["lastRun"]) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")
        d = get(f"/{year}/bills?minUpdateDatetime={since}")
        if isinstance(d, dict):
            named = {(i.get("billName") or "").upper() for i in d.get("items") or []}
    prints = state.setdefault("prints", {})
    wanted = [i for i in listing["items"] if (i.get("billName") or "")[:2].upper() in KINDS]
    todo = []
    for i in wanted:
        name = i["billName"].upper()
        fp = fingerprint(i, sorted(by_bill.get(name, []), key=lambda a: a.get("link") or ""),
                         sorted(rolls_by_bill.get(name, []), key=lambda r: r.get("link") or ""))
        path = os.path.join(folder, "bills", f"{name}.json")
        if prints.get(name) != fp or name in named or not os.path.exists(path):
            todo.append((i, name, fp, path))
    got = 0
    try:
        for i, name, fp, path in todo:
            d = get(i.get("link") or f"/{year}/bills/{name.lower()}")
            if not (isinstance(d, dict) and d.get("billName")):
                FAILS["bill unreadable"] += 1
                if not LIST_FALLBACK:
                    continue
                # (Light history: the API answers an empty record for about 15% of 2015's bills, HB 1001 the budget among
                # them; the list's entry and the session's actions still give its number, title and every step.)
                d = {"billName": i.get("billName"), "displayName": i.get("displayName"), "number": i.get("number"),
                     "title": i.get("description") or "", "description": i.get("description") or "",
                     "originChamber": i.get("originChamber"), "type": i.get("type"), "fromList": True}
            d["actionsLink"] = (d.get("actions") or {}).get("link") if isinstance(d.get("actions"), dict) else None
            d["actions"] = sorted(by_bill.get(name, []), key=lambda a: (a.get("date") or "", _seq(a.get("sequence"))))
            d["listEntry"] = i
            save(path, d)
            prints[name] = fp
            got += 1
            if got % 50 == 0:
                save(state_path, state)
    finally:
        save(state_path, state)
        print(f"{year}: {got} of {len(todo)} bills read ({len(wanted)} bills and joint resolutions, "
              f"{len(listing['items'])} listed, {len(actions['items'])} actions, {len(rolls.get('items') or [])} roll calls)",
              flush=True)
    done = got == len(todo)
    if done:
        state["complete"] = True
        state["lastRun"] = run_start
        save(state_path, state)
    elif any(not os.path.exists(os.path.join(folder, "bills", f"{i['billName'].upper()}.json")) for i in wanted):
        INCOMPLETE.add(f"{year}:bills")  # a bill never read (one whose refresh failed keeps its last copy)
    return done


def people(year):
    """Legislators and standing committees: this year's (and a future session's) every run, an earlier year's once."""
    folder = os.path.join(DATA, str(year))
    os.makedirs(folder, exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = load(state_path, {})
    if year < YEAR and state.get("people"):
        return
    ok = True
    listing = get(f"/{year}/legislators")
    if not (isinstance(listing, dict) and listing.get("items")):
        # /2024/legislators answers HTTP 500 every time; each chamber's list works (and includes replacements)
        items = []
        for chamber in ("house", "senate"):
            d = get(f"/{year}/chambers/{chamber}/legislators")
            if isinstance(d, dict) and d.get("items"):
                items += d["items"]
            else:
                items = []
                break
        listing = {"items": items}
    if listing["items"]:
        out, failed = [], []
        for m in listing["items"]:
            d = get(m["link"]) if m.get("link") else None
            if isinstance(d, dict):
                out.append({**m, **{k: v for k, v in d.items() if k != "link"}, "link": m.get("link")})
            else:  # 2024's Mark Messmer answers HTTP 500 every time: keep his list entry, marked
                out.append({**m, "detailFailed": True})
                failed.append(m.get("link") or "?")
        save(os.path.join(folder, "legislators.json"), out)
        print(f"{year}: {len(out)} legislators" + (f"; no detail for {', '.join(failed)}" if failed else ""), flush=True)
        # A few records the server always fails on don't hold the copy incomplete: 2024's Mark Messmer, and 2023's five
        # members who left mid-term (Vermilion, Frye, Perfect, Sandlin, Ford; their replacements are listed and read).
        if len(failed) > max(2, len(out) // 20):
            ok = False
    else:
        ok = False
        print(f"{year}: legislators unreadable; kept the last copy", flush=True)
    listing = get(f"/{year}/committees?committee_type=standing")
    if isinstance(listing, dict) and listing.get("items"):
        out = []
        for c in listing["items"]:
            d = get(c["link"]) if c.get("link") else None
            if isinstance(d, dict):
                d.pop("meetings", None)
                out.append({**c, **d, "link": c.get("link"), "committeeType": c.get("committeeType")})
            else:
                out.append(c)
                ok = False
        save(os.path.join(folder, "committees.json"), out)
        print(f"{year}: {len(out)} standing committees", flush=True)
    else:
        ok = False
        print(f"{year}: committees unreadable; kept the last copy", flush=True)
    state = load(state_path, {})
    if ok:
        state["people"] = True
        save(state_path, state)
    elif not state.get("people") and year <= YEAR:  # read whole once: a failed refresh keeps the last copy
        # (A session not yet begun, listed in November with no members yet, mustn't hold Indiana off the site.)
        INCOMPLETE.add(f"{year}:people")


def agendas(year):
    """Bills on committee agendas from yesterday to three weeks ahead, into data/in/<year>/agendas.json: bill ->
    [["House Public Policy", "2026-01-13T08:30:00"], ...]. The API's meetings list (/<year>/meetings, filtered by date)
    names each meeting's committee, chamber, day, start and whether it's cancelled; each meeting's detail
    (/<year>/meetings/<id>) lists its agenda's bills ("billName": "HB1038"). A session's committees meet from December
    (the next session's bills, prefiled). A failure keeps the last file and never marks Indiana incomplete."""
    folder = os.path.join(DATA, str(year))
    os.makedirs(folder, exist_ok=True)
    first, last = (date.today() - timedelta(days=1)).isoformat(), (date.today() + timedelta(days=21)).isoformat()
    listing = get(f"/{year}/meetings?minDate={first}&maxDate={last}")
    if isinstance(listing, dict) and isinstance(listing.get("meetings"), dict):
        listing = listing["meetings"]  # no meetings: {"meetings": {"itemCount": 0, "items": [one blank item]}}
    if not (isinstance(listing, dict) and isinstance(listing.get("items"), list)):
        print(f"{year}: meetings unreadable; kept the last agendas", flush=True)
        return
    out, n = {}, 0
    for m in listing["items"]:
        day = m.get("meetingdate") or ""
        if str(m.get("cancelled")).lower() == "true" or not first <= day <= last or not m.get("link"):
            continue
        d = get(m["link"])
        if not isinstance(d, dict):
            print(f"{year}: a meeting unreadable; kept the last agendas", flush=True)
            return
        if str(d.get("cancelled")).lower() == "true":
            continue
        c = d.get("committee") or m.get("committee") or {}
        chamber = c.get("chamber") or ""
        name = (c.get("name") or "").strip()
        # Conference committees (named "Conference Committee for HB 1266", listed under one chamber) are joint.
        joint = chamber not in ("House", "Senate") or name.lower().startswith("conference committee")
        name = f"Joint {name}" if joint else f"{chamber} {name}"
        start = (d.get("starttime") or m.get("starttime") or "")[:8]
        stamp = f"{day}T{start if len(start) == 8 else '00:00:00'}"
        n += 1
        for a in d.get("agenda") or []:
            b = re.match(r"([HS])([BJ])\D*0*(\d+)", ((a.get("bill") or {}).get("billName") or "").upper())
            if not b:
                continue
            k = f"{b.group(1)}{b.group(2)}{int(b.group(3))}"
            if [name, stamp] not in out.setdefault(k, []):
                out[k].append([name, stamp])
    save(os.path.join(folder, "agendas.json"), out)
    print(f"{year}: agendas: {len(out)} bills on {n} meetings", flush=True)


# Floor calendars: a calendar's sections ("hb3head": {"heading": "HB on 3rd Reading", "bills": [{"name":
# "HB1019.02.COMH"}]}); resolutions' sections (hrhead, srhead) are left out.
CAL_SECTIONS = ("hb2head", "hb3head", "sb2head", "sb3head", "hjr2head", "hjr3head", "sjr2head", "sjr3head", "ccrhead",
                "senateccrhead", "concurhead", "vetohead")


def calendars(year):
    """The House's and Senate's daily calendars from today on, into data/in/<year>/calendars.json: {link: {"date",
    "chamber", "edition", "day", "sections": {"hb3head": ["HB1019", ...]}}}. One request for the list (/<year>/calendars,
    filtered by minDate), then one per calendar edition not yet read ("First", "Addendum 1" ...: each edition has its own
    link; an edition dated today or later is read again after AGAIN_CAL hours, in case it changed). Older entries are
    kept (convert.py reads only days from today on). A failure keeps the last file."""
    folder = os.path.join(DATA, str(year))
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "calendars.json")
    have = load(path, {}) or {}
    today = date.today().isoformat()
    listing = get(f"/{year}/calendars?minDate={today}")
    if not (isinstance(listing, dict) and isinstance(listing.get("items"), list)):
        print(f"{year}: calendars unreadable; kept the last file", flush=True)
        return
    n = 0
    now = time.time()
    for c in listing["items"]:
        link, day = c.get("link") or "", c.get("date") or ""
        if not link or day < today:
            continue
        old = have.get(link)
        if old and now - old.get("read", 0) < AGAIN_CAL * 3600:
            continue
        d = get(link)
        if not isinstance(d, dict):
            continue
        have[link] = {"date": day, "chamber": c.get("chamber") or d.get("chamber") or "", "edition": c.get("edition") or "",
                      "day": c.get("sessionday") or "", "sections": calendar_sections(d), "read": int(now)}
        n += 1
    save(path, have)
    print(f"{year}: calendars: {n} read, {len(listing['items'])} listed from {today}", flush=True)


def calendar_sections(d):
    """A calendar's bills by section: {"hb3head": ["HB1019", ...]} ("HB1019.02.COMH" -> "HB1019", "SJ0001..." -> "SJ1")."""
    sections = {}
    for s in CAL_SECTIONS:
        for b in ((d.get(s) or {}).get("bills") or []):
            m = re.match(r"([HS])([BJ])\D*0*(\d+)", (b.get("name") or "").upper())
            if m:
                k = f"{m.group(1)}{m.group(2)}{int(m.group(3))}"
                if k not in sections.setdefault(s, []):
                    sections[s].append(k)
    return sections


AGAIN_CAL = 3  # hours before an upcoming calendar edition is read again


def begun(year):
    """Whether a year's session has convened (by the second Monday of January). The next session, listed from November
    with its first bills and no members yet, is read when it's there but never holds Indiana off the site."""
    return date.today() >= date(year, 1, 1 + (0 - date(year, 1, 1).weekday()) % 7 + 7)


def finish():
    print(f"run: {round((time.time() - START) / 60)} min, {STATS['requests']} requests"
          + ("; stopped at the time limit" if out_of_time() else "")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures")
          + (f"; still to do: {' '.join(sorted(INCOMPLETE))}" if INCOMPLETE else ""), flush=True)
    marker = os.path.join(DATA, "incomplete")
    # A year the window added back (2023) marks only itself (states/window.py) until its first copy is whole: a run cut
    # off mid-year raises OutOfTime before bills() can say what's missing, so its state.json decides.
    older = [y for y in range(FIRST, YEAR + 1) if not W.recent(y)]
    for y in older:
        if not load(os.path.join(DATA, str(y), "state.json"), {}).get("complete"):
            INCOMPLETE.add(f"{y}:bills")
    undone = {g for g in INCOMPLETE if not g[:4].isdigit() or begun(int(g[:4]))}
    undone = set(W.settle(DATA, undone, older))
    if undone:
        with open(marker, "w") as f:
            f.write(" ".join(sorted(undone)) + "\n")
    elif os.path.exists(marker):
        os.remove(marker)


def main():
    if not key():
        raise SystemExit("No Indiana API key (INDIANA_API_KEY or ~/.indiana_api_key)")
    os.makedirs(DATA, exist_ok=True)
    whole = not os.path.exists(os.path.join(DATA, "incomplete"))  # the last run left nothing missing
    with open(os.path.join(DATA, "incomplete"), "w") as f:  # until this run finishes, the copy may be partial
        f.write("running\n")
    try:
        listed = sessions()
        if listed:
            save(os.path.join(DATA, "sessions.json"), listed)
        else:
            listed = load(os.path.join(DATA, "sessions.json"), []) or []  # a failed refresh: the last list
            if not listed:
                INCOMPLETE.add("sessions")
        years = [y for y in listed if y >= FIRST]
        for y in sorted(y for y in years if y >= YEAR):  # this year's and next year's committee agendas
            try:
                agendas(y)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:  # never breaks the run
                print(f"{y}: agendas failed ({type(e).__name__}); kept the last file", flush=True)
            try:
                calendars(y)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:  # never breaks the run
                print(f"{y}: calendars failed ({type(e).__name__}); kept the last file", flush=True)
        for y in sorted(years, reverse=True):  # the newest session first
            bills(y)
        for y in sorted(years, reverse=True):
            people(y)
    except OutOfTime:
        if not whole:  # once whole, a run cut short leaves the last copies
            INCOMPLETE.add("time")
    except Refused as e:
        print(f"Stopped: {e}", flush=True)
        if not whole:
            INCOMPLETE.add("refused")
    finish()


if __name__ == "__main__":
    main()
