#!/usr/bin/env python3
"""Wyoming's possible identical House and Senate bills, read in full for convert.py's twins() (2026-12-02, as Ohio's
states/oh/twintext.py).

The API names no companion bills. A bill an interim committee sponsors in one house is often filed again, word for word,
by a member in the other (and the Joint Appropriations Committee's budget bill is filed in both): the Legislative Service
Office then gives the second its catch title with "-2" ("Behavioral health redesign amendments-2.", SF 115 of 2024, the
Labor committee's HB 5). Titles alone won't do: "Probate code revisions" (HB 330 / SF 104 of 2025) are two different
bills. So a House and a Senate bill of one kind whose catch titles (without the "-2") or official titles are the same
(`possible()`) have their introduced PDF (wyoleg.gov/2024/Introduced/HB0005.pdf, the path the bill file names) read once,
and kept as a hash of its words in data/wy/<year>/twins.json: {"HB5": {"path": "2024/Introduced/HB0005.pdf", "full":
"..."}}. The words are the bill's own from "A BILL for" (or "A JOINT RESOLUTION") on: the heading with its number, catch
title and sponsors left out, and the running heads (the bill's number, the LSO draft number, "CORRECTED COPY") and line
numbers dropped. Counted as a bag of words (`text_hash()`): pdftotext lays out the budget bills' tables differently from
one PDF to the next. About 30 PDFs a year, a second apart, at most `minutes` a run.

Usage: python3 states/wy/twintext.py [year]   (default: every year fetch.py keeps)
"""
import collections, glob, hashlib, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "wy"))
START = re.compile(r"\bA\s+(?:BILL\s+for|JOINT\s+RESOLUTION)\b")
# Running heads: the bill's number ("HB0005"), the LSO draft number ("24LSO-0345"), a reprint's stamp.
HEADS = re.compile(r"\b[HS][BFJ]\d{4}\b|\b\d{2}LSO-\d{4}\b|\bCORRECTED\s+COPY\b", re.I)


def folder(year):
    return os.path.join(DATA, str(year))


def path(year):
    return os.path.join(folder(year), "twins.json")


def load(year):
    try:
        return json.load(open(path(year)))
    except (OSError, ValueError):
        return {}


def number(d):
    """"HB0005" -> "HB5", as convert.py numbers bills."""
    return f"{d.get('billType')}{int(re.sub(r'[^0-9]', '', d['bill']))}"


def norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def catch_base(t):
    """A catch title without the LSO's "-2" for a second bill with it."""
    return norm(re.sub(r"-\s*\d+\s*\.?\s*$", "", (t or "").strip()))


def kind(n):
    """A House and a Senate bill of one kind: HB with SF, HJ with SJ."""
    return "J" if n[1] == "J" else "B"


def possible(year):
    """{bill: its introduced PDF's path} for House and Senate bills of one kind whose catch titles (without the "-2") or
    official titles are the same: possible twins, read for their texts."""
    files = {}
    for f in glob.glob(os.path.join(folder(year), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        if d.get("billType") in ("HB", "SF", "HJ", "SJ") and d.get("introduced"):
            files[number(d)] = d
    out = {}
    for key in (lambda d: catch_base(d.get("catchTitle")), lambda d: norm(d.get("billTitle"))):
        by = {}
        for n, d in files.items():
            if key(d):
                by.setdefault((kind(n), key(d)), []).append(n)
        for ns in by.values():
            if {n[0] for n in ns} == {"H", "S"}:
                out.update({n: files[n]["introduced"] for n in ns})
    return out


def text_hash(pdf):
    """A PDF's own words, hashed (None when its text has no "A BILL for", or under 50 words)."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        t = subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True,
                           errors="replace").stdout
    m = START.search(t)
    if not m:
        return None
    # Line and page numbers: bare numbers of one or two digits, wherever pdftotext puts them (a quoted block's lines
    # wrap differently in two printings of one text: HB 296 / SF 174 of 2025). Amounts, sections and dates keep their
    # punctuation and stay one word ("75,000,000.00", "9-2-1014").
    words = collections.Counter(w for w in re.findall(r"\d+(?:[.,:/-]\d+)*|[a-z0-9]+", HEADS.sub(" ", t[m.start():]).lower())
                                if not re.fullmatch(r"\d{1,2}", w))
    if sum(words.values()) < 50:
        return None
    return hashlib.sha1(" ".join(f"{w}:{c}" for w, c in sorted(words.items())).encode()).hexdigest()[:20]


def fetch(years, get_pdf, minutes=4):
    """Read the possible twins' introduced PDFs not read yet, for at most `minutes`. get_pdf: fetch.py's (bytes or
    None, a second apart). Never raises for one PDF."""
    until = time.time() + 60 * minutes
    for y in years:
        cache = load(y)
        todo = [(n, p) for n, p in sorted(possible(y).items()) if (cache.get(n) or {}).get("path") != p]
        got = 0
        for n, p in todo:
            if time.time() > until:
                break
            pdf = get_pdf("https://wyoleg.gov/" + p.lstrip("/"))
            if pdf is None:
                continue
            try:
                h = text_hash(pdf)
            except (OSError, subprocess.SubprocessError):
                continue
            cache[n] = {"path": p, "full": h}
            got += 1
        if got:
            tmp = path(y) + ".tmp"
            json.dump(cache, open(tmp, "w"), indent=0, sort_keys=True)
            os.replace(tmp, path(y))
        print(f"{y}: possible twins' texts: {got} read, {len(todo) - got} left ({len(cache)} kept)", flush=True)


if __name__ == "__main__":
    from states.wy import fetch as F
    years = [int(sys.argv[1])] if len(sys.argv) > 1 else sorted(
        (int(os.path.basename(d)) for d in glob.glob(os.path.join(DATA, "[0-9]" * 4))), reverse=True)
    fetch(years, F.get_pdf, minutes=30)
