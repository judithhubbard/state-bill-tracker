"""Shared wording for the fiscal note line in a bill's panel (2026-12-03, notes/fiscal-notes-survey.md; tracker.html's
fiscalNote()). Each state's fiscal.py reads its own notes and returns, per bill number, note(url, by, ...):
{"u": the note's address, "by": who wrote it, "c": its headline or "", "v": which version it's on, "t": a tip, "k": the
link's words when it isn't "Fiscal note"}.

A headline is written only from a figure or statement the note itself gives plainly (a state's own reader decides that);
everything else gets the link alone. The words are short and plain: "No cost to the state", "Costs the state about
$2.4 million a year", "Saves the state about $310,000 over two years", "Raises the state's revenue by about $12 million
a year", "Lowers the state's revenue by about $5 million a year".
"""
import json, math, os, subprocess, sys, tempfile, time, urllib.request


def dollars(n):
    """$2.4 million, $310,000, $8.5 billion, $4,200: two significant figures, written the way people say them."""
    n = abs(float(n))
    if n >= 1e9:
        return f"${_sig(n / 1e9)} billion"
    if n >= 1e6:
        return f"${_sig(n / 1e6)} million"
    if n >= 1000:
        r = _round2(n)
        return f"${r:,.0f}"
    return f"${n:,.0f}"


def _round2(x):
    if x <= 0:
        return 0
    k = 10 ** (int(math.floor(math.log10(x))) - 1)
    return int(x / k + 0.5) * k


def _sig(x):
    if x >= 100:  # ($193 million, not $190 million)
        return f"{round(x):,}"
    r = _round2(x)
    s = f"{r:.1f}" if r < 10 else f"{r:.0f}"
    return s[:-2] if s.endswith(".0") else s


# What a note says, in the panel's words. period: "a year", "over two years", "in 2026" (as the note gives it).
def line(kind, amount=None, period=""):
    p = f" {period}" if period else ""
    if kind == "none":
        return "No cost to the state"
    if kind == "minimal":
        return "No significant cost to the state"
    if kind == "unknown":
        return "The cost can't be estimated yet"
    d = dollars(amount) if amount is not None else ""
    return {"cost": f"Costs the state about {d}{p}",
            "saves": f"Saves the state about {d}{p}",
            "gain": f"Raises the state's revenue by about {d}{p}",
            "loss": f"Lowers the state's revenue by about {d}{p}"}[kind]


def load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def reread(path, version, which):
    """After a change to a reader: once, drops the kept results which(value) picks from the file at path, so the next
    run reads those notes again ("_v" marks the version of the reader that did it)."""
    have = load(path)
    if have and have.get("_v") != version:
        _save(path, {**{k: v for k, v in have.items() if k != "_v" and not which(v)}, "_v": version})


def read_pdfs(urls, path, reader, minutes=5, delay=2.0, label="fiscal notes"):
    """Downloads each note not read yet (a note at an address doesn't change), turns it into text (pdftotext -layout)
    and keeps reader(text) in the JSON file at path, {address: result}, so each note is read once. For the download
    jobs on GitHub (each state's fetch.py), never the owner's computer; delay: the site's crawl delay."""
    have = load(path)
    todo = [u for u in dict.fromkeys(urls) if u not in have]
    stop, done = time.time() + minutes * 60, 0
    for url in todo:
        if time.time() > stop:
            break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
            with urllib.request.urlopen(req, timeout=60) as r:
                pdf = r.read()
            with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
                tmp.write(pdf)
                tmp.flush()
                text = subprocess.run(["pdftotext", "-layout", tmp.name, "-"], capture_output=True, text=True,
                                      timeout=60).stdout
            have[url] = reader(text)
        except Exception as e:  # noqa: BLE001  (a note not up yet, a dropped connection: the next run tries again)
            print(f"  {url}: {type(e).__name__}", file=sys.stderr)
        done += 1
        if done % 50 == 0:
            _save(path, have)
        time.sleep(delay)
    _save(path, have)
    print(f"{label}: {done} read now, {len(todo) - done} left; "
          f"{sum(1 for k, v in have.items() if v and k != '_v')} of {len(have) - ('_v' in have)} with a headline")


def _save(path, have):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(have, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)


def note(url, by, headline="", version="", tip="", kind=""):
    """kind: the link's words when the document isn't called a fiscal note ("Cost estimate", "Staff analysis")."""
    out = {"u": url, "by": by}
    if kind:
        out["k"] = kind
    if headline:
        out["c"] = headline
    if version:
        out["v"] = version
    if tip:
        out["t"] = tip
    return out
