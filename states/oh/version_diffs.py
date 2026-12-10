#!/usr/bin/env python3
"""What each amendment changed in an Ohio bill (2026-12-10; notes/version-diffs.md section 9, states/oh/NOTES.md): the
bill panel's "What changed since it was introduced", as New York's and Illinois's.

Each bill's file (data/oh/<session>/bills/<HB479>.json) lists its versions: as introduced (00_IN), as reported by a
committee (01_RH, 03_RS), as passed (02_PH, 04_PS), as a conference committee reported it (CR), as concurred in (CH, CS),
as enrolled (EN). run() reads the HTML of each one's text from the Legislative Service Commission's API (the version's
download_html; its robots.txt allows everything) for the bills with more than the introduced one, once each (again when
the version's revno changes), a second apart, at most `minutes` a run, laws first. Not read: the enrolled bill (the last
version's words), and the ones that only note a referral (re-referred, recommitted, pending), whose changes the next
version shows. Never the legislature's, House's or Senate's own websites.

The days are the actions': a committee's reports, each house's passage, the concurrence, the conference report. A bill
whose actions lack one of them has no record.

Kept (in the Ohio job's Actions cache, data/oh, not git): data/oh/<session>/version_texts.json.gz and
data/oh/version_diffs_<session>.json.gz (states/version_common.py's work_out()).

Usage: python3 states/oh/version_diffs.py <year> --recompute [--only HB479,SB106]   (from the saved texts; the reading is
fetch.py's, on GitHub)
"""
import json, os, re, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.oh import profile as P  # noqa: E402
from states.oh import version_diff as T  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them on the current session's page and the one before)
RULES = 1        # raise when the reading of a saved text or the wording changes: the records are worked out again
MAX_WORDS = 60_000     # a longer bill (a budget) isn't compared
MAX_BYTES = 8_000_000  # nor read to its end (a section's HTML is mostly font tags)
MAX_TITLE = 5_000      # nor asked for, when its long title lists hundreds of sections (the budgets)
AGAIN = 7 * 86400      # a text that couldn't be read is asked for again after a week
GAP = 1.0
API = "https://search-prod.lis.state.oh.us"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
KEEP = ("IN", "RH", "RS", "RRH", "RRS", "PH", "PS", "AH", "AS", "RPH", "RPS", "CH", "CS", "CR")


def texts_path(session):
    return os.path.join(P.DATA, str(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def key(bill, v):
    return f"{bill}/{v['formatted_version']}_{v['version_id']}:{v.get('revno')}"


def plan(session):
    """{bill: {"v": its versions to read, oldest first, "d": its file, "rank"}} for the bills with a later version."""
    out = {}
    folder = os.path.join(P.DATA, str(session), "bills")
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        if not re.fullmatch(r"(?:HB|SB|HJR|SJR)\d+\.json", f):
            continue
        try:
            d = json.load(open(os.path.join(folder, f)))
        except (OSError, ValueError):
            continue
        vs = sorted((v for v in d.get("versions") or [] if v.get("version_id") in KEEP and v.get("download_html")),
                    key=lambda v: v.get("formatted_version") or "")
        if len(vs) < 2 or vs[0]["version_id"] != "IN" or max(len(v.get("long_title") or "") for v in vs) > MAX_TITLE:
            continue
        law = any(v.get("version_id") == "EN" for v in d["versions"])
        out[f[:-5]] = {"v": vs, "d": d, "rank": (law, max((a.get("occurred") or "")[:10] for a in d["actions"]) if d.get("actions") else "")}
    return out


def days(vs, d):
    """Each version's day, from the bill's actions; None when one has none."""
    acts = sorted(((a.get("occurred") or "")[:10], a.get("chamber") or "", a.get("action") or "") for a in d.get("actions") or []
                  if a.get("occurred"))
    if not acts:
        return None
    H = {"H": "House", "S": "Senate"}
    find = lambda h, pat: [day for day, ch, a in acts if (not h or ch == h) and re.match(pat, a)]
    asked = {}
    out = []
    for v in vs:
        k = v["version_id"]
        if k == "IN":
            out.append(acts[0][0])
            continue
        h = H.get(k[-1])
        if k in ("RH", "RS", "RRH", "RRS"):
            group, got = ("R", h), find(h, r"Reported\b")
        elif k in ("PH", "PS", "AH", "AS", "RPH", "RPS"):
            group, got = ("P", h), find(h, r"(?:Passed|Adopted|Resolution for Immediate Adoption)\b")
        elif k == "CR":
            group, got = ("CR", ""), find("", r"Conference report agreed")[-1:]
        else:
            group, got = ("C", h), find("", r"Concurred\b")[-1:]
        total = sum(1 for x in vs if x["version_id"] == k)
        n = asked[group] = asked.get(group, 0) + 1
        # (A committee's second report: the second version, when there are as many; otherwise the first on or after the
        # version before it.)
        if len(got) >= n and (len(got) == total or group[0] == "R" and len(got) == sum(
                1 for x in vs if x["version_id"] in ("R" + k[-1], "RR" + k[-1]))):
            day = got[n - 1]
        else:
            day = next((x for x in got if x >= out[-1]), None)
        if not day or day < out[-1]:
            return None
        out.append(day)
    return out


def get(url):
    """A text's HTML (bytes), or None."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body = r.read(MAX_BYTES + 1)
    except (OSError, ValueError) as e:
        if isinstance(e, urllib.error.HTTPError) and e.code in (403, 429):
            raise PermissionError(f"HTTP {e.code}") from None
        return None
    return body


def run(session, minutes, stop=lambda: False):
    """fetch.py's step: read the texts still missing, then the records. Returns the number of texts left."""
    if session < FIRST:
        return 0
    pl = plan(session)
    saved = C.load_gz(texts_path(session), {"v": {}, "skip": {}})
    now = time.time()
    live = {key(b, v) for b, p in pl.items() for v in p["v"]}
    for k in [k for k in saved["v"] if k not in live]:   # (a version republished under a new revno)
        del saved["v"][k]
    want = [(key(b, v), v) for b in sorted(pl, key=lambda b: pl[b]["rank"], reverse=True) for v in pl[b]["v"]
            if key(b, v) not in saved["v"] and now - saved["skip"].get(key(b, v), 0) > AGAIN]
    read = done = 0
    try:
        for k, v in want:
            if time.time() - now > minutes * 60 or stop():
                break
            done += 1
            time.sleep(GAP)
            try:
                body = get(API + v["download_html"])
            except PermissionError as e:
                print(f"{session} version diffs: {e}: stopped", flush=True)
                break
            big = body and len(body) > MAX_BYTES
            d = T.read(body.decode("utf-8", "replace")) if body and not big else None
            if not big and (not d or not d["tokens"]):
                saved["skip"][k] = int(time.time())
                continue
            # (A budget's words aren't kept, only that it was read.)
            saved["v"][k] = C.pack(d if d and len(d["tokens"]) <= MAX_WORDS else C.doc("", [], []))
            saved["skip"].pop(k, None)
            read += 1
            if read % 60 == 0:
                C.save_gz(texts_path(session), saved)
    finally:
        C.save_gz(texts_path(session), saved)
    left = len(want) - done
    print(f"{session} version diffs: {len(pl)} bills with a later version; {read} texts read now, {left} left", flush=True)
    records(session, pl, saved)
    return left


def records(session, pl, saved, only=None):
    need, texts = {}, dict(saved["v"])
    for b, p in pl.items():
        when = days(p["v"], p["d"])
        ks = [key(b, v) for v in p["v"]]
        if not when or any(k in saved["v"] and not 0 < len(saved["v"][k][2]) <= MAX_WORDS for k in ks):
            continue
        # The titles: what each says the bill is for, when that's plain in all of them.
        ts = [T.purpose(v.get("long_title")) for v in p["v"]]
        for k, t in zip(ks, ts if all(ts) else [""] * len(ts)):
            if k in texts:
                texts[k] = [t] + texts[k][1:]
        need[b] = [("0" if i == 0 else f"{v['formatted_version']}_{v['version_id']}", day, k)
                   for i, (v, day, k) in enumerate(zip(p["v"], when, ks))]
    return C.work_out(diffs_path(session), need, texts, {}, T.eff, T.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" not in args:
        raise SystemExit("states/oh/fetch.py reads the texts (on GitHub, a second apart); here only --recompute works the "
                         "records out again from the saved texts")
    if os.path.exists(diffs_path(session)) and not only:
        os.remove(diffs_path(session))
    records(session, plan(session), C.load_gz(texts_path(session), {"v": {}, "skip": {}}), only)


if __name__ == "__main__":
    main()
