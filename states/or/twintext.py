#!/usr/bin/env python3
"""Oregon's possible identical House and Senate bills, read in full for convert.py's twins() (2026-12-02, as Ohio's
twintext.py: states/twins.py's same_words() on a hash of each text as introduced; states/or/NOTES.md).

The API names no companion. Committees and members file the same Legislative Counsel draft in both houses, but a House
and a Senate bill whose relating clause, catch line and summary are the same can still differ in their text: the
summaries leave out amounts (HB 2728 / SB 555 of 2023: $8,000,000 and $10,000,000; HB 2525 / SB 662 of 2025: a $500 and a
$2,000 credit) and some details (HJR 6 / SJR 30 of 2023). So each possible twin (`possible()`: a House and a Senate
measure of one kind whose relating clause, catch line and summary as they stand now only the two share, placeholders
left out) has its introduced text read once, the PDF the API's MeasureDocuments table names ("Introduced",
olis.oregonlegislature.gov/liz/<session>/Downloads/MeasureDocument/HB2164/Introduced; the measure page's own link), and
kept as a hash of its words from "Relating to" on (the heading with its number, sponsors and summary left out, and each
page's "HB 2164" head, the "LC 1553" draft number and the boldface note) in data/or/<session>/twins.json: {"HB2164":
{"full": "..."}}. About 130 measures a long session, 10 a short one; at most `minutes` a run, two seconds apart.

Usage: python3 states/or/twintext.py [minutes]   (every session fetch.py keeps, the newest first)
"""
import glob, hashlib, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "or"))
GAP = 2.0
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"  # fetch.py's
KINDS = ("HB", "SB", "HJR", "SJR")
# Placeholders: the interim committees' "Requires the X to study Y" bills, filed alike in both houses and later amended
# into unrelated bills (HB 2479 / SB 172 of 2025, "Requires the Oregon State Bar to study attorneys").
STUDY = re.compile(r"^(?:Requires|Directs)\b.{0,160}?\b(?:to study|to conduct a study|study and)\b", re.I)
norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())


def key_of(session):
    """A session's folder: "2025R1" for 2025 (the converter's sessions are years) or the key itself."""
    return f"{session}R1" if isinstance(session, int) or str(session).isdigit() else str(session)


def path(session):
    return os.path.join(DATA, key_of(session), "twins.json")


def load(session):
    try:
        return json.load(open(path(session)))
    except (OSError, ValueError):
        return {}


def _table(session, name):
    try:
        return json.load(open(os.path.join(DATA, key_of(session), f"{name}.json")))
    except (OSError, ValueError):
        return []


def key(m):
    """What a possible twin shares with the other: its kind, relating clause, catch line and summary as they stand."""
    catch = (m.get("CatchLine") or "").strip()
    if m.get("MeasurePrefix") not in KINDS or not catch or STUDY.search(catch) or not norm(m.get("MeasureSummary")):
        return None
    return (m["MeasurePrefix"][1:], norm(m.get("RelatingTo")), norm(catch), norm(m.get("MeasureSummary")))


def possible(session):
    """{measure: its introduced text's address} for the possible twins: one House and one Senate measure sharing key()."""
    by = {}
    for m in _table(session, "Measures"):
        k = key(m)
        if k:
            by.setdefault(k, []).append(f"{m['MeasurePrefix']}{m['MeasureNumber']}")
    want = {p for ps in by.values() if len(ps) == 2 and {ps[0][0], ps[1][0]} == {"H", "S"} for p in ps}
    return {f"{d['MeasurePrefix']}{d['MeasureNumber']}": d["DocumentUrl"] for d in _table(session, "MeasureDocuments")
            if d.get("VersionDescription") == "Introduced" and d.get("DocumentUrl")
            and f"{d['MeasurePrefix']}{d['MeasureNumber']}" in want}


HEAD = re.compile(r"^\s*(?:(?:HB|SB|HJR|SJR)\s*\d+|LC \d+|NOTE: Matter in boldfaced type.*|New sections are in boldfaced type\.|"
                  r"\[\d+\])\s*$")


def text_hash(pdf):
    """The hash of a measure's words as introduced, from "Relating to" on (pdftotext -layout; line numbers, page heads,
    the draft number and the boldface note left out): None when the PDF has no such text."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        try:
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True,
                               timeout=120).stdout
        except (OSError, subprocess.SubprocessError):
            return None
    i = t.find("Relating to")
    if i < 0:
        return None
    lines = [re.sub(r"^\s*\d{1,2}(?:\s|$)", "", l) for l in t[i:].splitlines()]
    words = norm(" ".join(l for l in lines if not HEAD.match(l)))
    return hashlib.sha1(words.encode()).hexdigest()[:20] if len(words) >= 200 else None


def get_pdf(url):
    """A PDF's bytes, None for a file that isn't one (kept as unreadable), False when the request failed (tried again
    on a later run). curl, a few tries: the server sometimes drops a TLS handshake. (45 s a try, 2 retries: a stalled
    server can overrun the run's budget by about 2.5 minutes at most.)"""
    time.sleep(GAP)
    try:
        r = subprocess.run(["curl", "-sS", "-m", "45", "--retry", "2", "--retry-all-errors", "--retry-delay", "5",
                            "-A", AGENT, "-o", "-", "-w", "\n%{http_code}", url], capture_output=True, timeout=160)
    except (OSError, subprocess.SubprocessError):
        return False
    body, _, code = r.stdout.rpartition(b"\n")
    if r.returncode or code != b"200":
        return None if code == b"404" else False
    return body if body[:5] == b"%PDF-" else None


def fetch(sessions, minutes=4):
    """Read the possible twins' introduced texts not read yet, the newest session first, for at most `minutes`."""
    until = time.time() + 60 * minutes
    left = 0
    for s in sessions:
        cache = load(s)
        todo = [(p, u) for p, u in sorted(possible(s).items()) if p not in cache]
        n = 0
        for p, u in todo:
            if time.time() > until:
                break
            body = get_pdf(u)
            if body is False:
                continue
            cache[p] = {"full": text_hash(body) if body else None}
            n += 1
        if n:
            tmp = path(s) + ".tmp"
            json.dump(cache, open(tmp, "w"))
            os.replace(tmp, path(s))
        left += len(todo) - n
        print(f"{s} possible twins' texts: {n} read, {len(todo) - n} left ({len(cache)} kept)", flush=True)
    return left


if __name__ == "__main__":
    keys = sorted((os.path.basename(d) for d in glob.glob(os.path.join(DATA, "[0-9]" * 4 + "R1"))), reverse=True)
    fetch(keys, float(sys.argv[1]) if len(sys.argv) > 1 else 4)
