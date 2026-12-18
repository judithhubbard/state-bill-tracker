#!/usr/bin/env python3
"""Vermont's legislators from the Legislature's own site (2026-12-18, replacing Open States' people CSV and LegiScan's
people records).

- /people/loadAll/<biennium>/House and /Senate (JSON, "data": every member who served in the biennium, those who left
  with a TerminationReason, "Resigned March 16, 2026"): PersonID, Title, FirstName, LastName, NameSuffix, Town (where
  they live: the journals name members "Scheu of Middlebury"), District ("Chittenden-2", "Chittenden-Central District"),
  Party ("Democrat", "Republican", "Independent", "Progressive/Democrat", "Republican/Democrat"), addresses and the
  member's own email and phone where given. Read daily for a running biennium, once for a finished one; the next
  biennium's answers 404 until the General Assembly convenes (January of an odd year).
- /people/single/<biennium>/<PersonID> (HTML): the member's legislative email (aarsenault@leg.state.vt.us), the phone
  the Legislature lists (often the State House's message line), the mailing address and committees ("House Committee on
  Judiciary", ", Chair"). Read for the newest biennium's sitting members, each once and again after 30 days.
One request every 30.5 seconds (states/vt/site.py), within --minutes; the pages come over several runs (about 180, 90
minutes in all, so about 18 runs of 5 minutes for a new General Assembly).

Into data/vt/members/<biennium>/: House.json and Senate.json (the lists as given), pages/<PersonID>.json (what a page
says: {"email", "phone", "address", "committees": [[name, role]]}) and file_times.json (when each was read; the build
skips this file's changes).

members(biennium) -> [{"id", "house", "first", "last", "name", "town", "district", "party", "left", "email", "phone",
"address", "committees", "url"}], the people the converter, the journals and contacts.py read.
Usage: python3 states/vt/members.py [--minutes 5]
"""
import html, json, os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.vt import profile as P
from states.vt import site as SITE

FOLDER = os.path.join(P.DATA, "members")
DAY = 86400
HOUSES = (("H", "House"), ("S", "Senate"))


def _read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(tmp, path)


def party(p):
    """The Legislature's party as the pages write parties: "Democrat" -> "Democratic"; a Progressive elected on both lines
    ("Progressive/Democrat", "Democrat/Progressive") -> "Democratic/Progressive", counted with the Democrats as Open
    States' list had them; "Republican/Democrat" (three House Republicans who won both nominations in 2024) -> "Republican",
    their caucus (build_data.py's party_letter() would read any "Democrat" as D)."""
    words = [w.strip() for w in (p or "").split("/") if w.strip()]
    if "Progressive" in words and "Democrat" in words:
        return "Democratic/Progressive"
    first = words[0] if words else ""
    return {"Democrat": "Democratic"}.get(first, first)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip()


def page_facts(body):
    """What a member's page says: email, phone, mailing address and committees ([[name, role or ""]])."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out = {"email": None, "phone": None, "address": None, "committees": []}
    for dt, dd in re.findall(r"(?is)<dt>\s*(.*?)\s*</dt>\s*<dd>(.*?)</dd>", t):
        dt = clean(re.sub(r"<[^>]+>", " ", dt)).lower()
        if dt == "email address":
            m = re.search(r"mailto:([^\"'?\s>]+)", dd)
            out["email"] = m.group(1).strip() if m else None
        elif dt == "phone":
            out["phone"] = clean(re.sub(r"<[^>]+>", " ", dd)) or None
        elif dt == "mailing address":
            out["address"] = clean(re.sub(r"<[^>]+>", " ", dd)) or None
        elif dt == "committees":
            for name, after in re.findall(r"(?is)<a [^>]*href=\"/committee/detail/[^\"]+\"[^>]*>(.*?)</a>([^<]*)", dd):
                role = clean(after).strip(", ")
                out["committees"].append([clean(name), role])
    return out


def raw(biennium, house_word):
    """The saved list for a house ("House" or "Senate"), or []."""
    return (_read(os.path.join(FOLDER, str(biennium), f"{house_word}.json"), {}) or {}).get("data") or []


def members(biennium):
    """Everyone who served in the biennium, from the saved lists and pages (see the module's docstring)."""
    out = []
    for h, word in HOUSES:
        for p in raw(biennium, word):
            pid = str(p.get("PersonID") or "").strip()
            if not pid:
                continue
            first, last = clean(p.get("FirstName")), clean(p.get("LastName"))
            suffix = clean(p.get("NameSuffix"))
            page = _read(os.path.join(FOLDER, str(biennium), "pages", f"{pid}.json"), {}) or {}
            own_email = next((e for e in (clean(p.get("Email")), clean(p.get("WorkEmail")), clean(p.get("HomeEmail"))) if "@" in e), None)
            out.append({
                "id": pid, "house": h, "first": first, "last": last,
                # ('Sarah "Sarita" Austin' -> "Sarita Austin" isn't guessed: the name as the Legislature writes it, the
                # nickname's quotes kept.)
                "name": clean(f"{first} {last}" + (f" {suffix}" if suffix else "")),
                "town": clean(p.get("Town") or p.get("vTown")), "district": clean(p.get("District")),
                "party": party(p.get("Party")), "partyAsGiven": clean(p.get("Party")),
                "left": clean(p.get("TerminationReason")),
                "email": page.get("email") or None, "ownEmail": own_email,
                "phone": page.get("phone") or clean(p.get("HomePhone")) or None,
                # (The list's own number for the member, where the page gives only the State House's message line: Anne
                # Donahue's and Michael Marcotte's, 2026-12-18; contacts.py keeps both.)
                "homePhone": clean(p.get("HomePhone")) or None, "suffix": suffix,
                "address": page.get("address"), "committees": page.get("committees") or [],
                "url": f"{SITE.SITE}/people/single/{biennium}/{pid}",
            })
    return out


def bienniums():
    """The bienniums the members are read for, newest first: the API's (states/vt/fetch_api.py's bienniums())."""
    from states.vt import fetch_api as F
    return [b for b, _ in F.bienniums()]


def newest():
    """The newest biennium whose lists are saved, or None."""
    have = [b for b in bienniums() if raw(b, "House") and raw(b, "Senate")]
    return have[0] if have else None


def fetch(minutes=5):
    stop = time.time() + minutes * 60
    now = time.time()
    lists = pages = 0
    try:
        for bien in bienniums():
            folder = os.path.join(FOLDER, bien)
            times = _read(os.path.join(folder, "file_times.json"), {}) or {}
            running = int(bien) >= int(time.strftime("%Y"))
            for h, word in HOUSES:
                saved = raw(bien, word)
                last = times.get(word) or 0
                # (A biennium not convened yet answers 404: asked again daily.)
                if saved and (not running or now - last < DAY):
                    continue
                if not saved and now - (times.get(word + ":miss") or 0) < DAY:
                    continue
                if not SITE.left(stop):
                    raise TimeoutError
                status, body, _ = SITE.get(f"/people/loadAll/{bien}/{word}")
                try:
                    data = json.loads(body.decode("utf-8")) if status == 200 and body else None
                except ValueError:
                    data = None
                if data and isinstance(data.get("data"), list) and data["data"]:
                    if data != _read(os.path.join(folder, f"{word}.json")):
                        _write(os.path.join(folder, f"{word}.json"), data)
                    times[word] = int(time.time())
                    lists += 1
                else:
                    times[word + ":miss"] = int(time.time())
                    print(f"vt members {bien} {word}: not read (HTTP {status})", file=sys.stderr)
                _write(os.path.join(folder, "file_times.json"), times)
        bien = newest()
        if bien:
            folder = os.path.join(FOLDER, bien)
            times = _read(os.path.join(folder, "file_times.json"), {}) or {}
            sitting = [m for m in members(bien) if not m["left"]]
            # Never read first, then the oldest read.
            todo = sorted((times.get("page:" + m["id"]) or 0, m["id"]) for m in sitting
                          if now - (times.get("page:" + m["id"]) or 0) > 30 * DAY)
            for _, pid in todo:
                if not SITE.left(stop):
                    raise TimeoutError
                status, body, _ = SITE.get(f"/people/single/{bien}/{pid}")
                if status == 200 and body:
                    facts = page_facts(body)
                    path = os.path.join(folder, "pages", f"{pid}.json")
                    if facts != _read(path):
                        _write(path, facts)
                    pages += 1
                times["page:" + pid] = int(time.time())
                _write(os.path.join(folder, "file_times.json"), times)
    except TimeoutError:
        pass
    except SITE.Refused as e:
        print(f"vt members: {e}; stopping for this run", file=sys.stderr)
    print(f"vt members: {lists} lists and {pages} member pages read", file=sys.stderr)


if __name__ == "__main__":
    args = sys.argv[1:]
    fetch(float(args[args.index("--minutes") + 1]) if "--minutes" in args else 5)
